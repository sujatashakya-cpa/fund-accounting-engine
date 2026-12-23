"""Five review-only workflows. Providers request tools and select a bound draft."""

import json
import re
import string
from decimal import DecimalException
from pathlib import Path

from api.errors import APIError
from api.previews import dollars
from api.tools import same_request

from . import drafts
from .llm import ToolCall, get_provider
from .loop import run_loop
from .terms import render_terms
from .tools import service_arguments

_PROMPTS = Path(__file__).with_name("prompts")
_FUND = "FUND-I"


def _review(steps):
    preview = steps[0]["result"]
    return ToolCall("run_tieouts", {k: preview[k] for k in ("fund_id", "as_of", "preview_id")})


def _run(agent, instruction, provider, first, action, template, followup=None):
    """Require the prescribed tool sequence and validate cross-call references."""

    names = [first.name]
    if followup:
        names.append(followup)

    def next_turn(steps):
        if "error" in steps[-1]["result"]:
            return "EXPLAIN_ERROR"
        if len(steps) == len(names):
            return action
        return _review(steps) if followup == "run_tieouts" else _select_line(steps, instruction)

    if provider is None:
        provider = get_provider([first, next_turn, next_turn])

    def check_call(name, args, steps):
        if len(steps) >= len(names) or name != names[len(steps)]:
            raise ValueError(f"Call these tools once each in order: {', '.join(names)}.")
        if name == "explain":
            if not any(
                line["line_id"] == args.get("line_id") for line in steps[0]["result"]["lines"]
            ):
                raise ValueError("Select a line from this partner's statement.")
        elif steps and name == "run_tieouts":
            if args != _review(steps).arguments:
                raise ValueError("Check the exact preview returned for this run.")
        elif not same_request(name, service_arguments(name, first.arguments), args):
            if name == "preview_capital_call":
                raise ValueError(
                    "Check notice_date, due_date and each dollar amount against the instruction."
                )
            raise ValueError("The tool request differs from the supplied instruction.")

    def render(reply, steps):
        results = [s["result"] for s in steps if "result" in s]
        if results and "error" in results[-1]:
            error = results[-1]["error"]
            return f"**{error['code']}** — {error['message']} No draft was created."
        if len(results) != len(names):
            raise ValueError("Missing required tools: " + ", ".join(names[len(results):]))
        if reply.strip(string.whitespace + string.punctuation + "“”‘’") != action:
            raise ValueError(f"Reply with {action} alone, with no explanation or draft text.")
        if "tieouts" in results[-1]:
            report = drafts.controls(results[-1])
            if agent == "tie_out" or any(c["status"] == "FAIL" for c in results[-1]["tieouts"]):
                return report
            return f"## Controller review\n\n{report}\n\n{template(results[0])}"
        return template(*results)

    system = (_PROMPTS / f"{agent}.md").read_text() + (
        f"\nRequired tools in order (once each): {', '.join(names)}. "
        f"After the last successful tool, your entire response must be exactly {action}. "
        "Do not include a heading, explanation, numbers or draft text. "
        "On tool error stop and reply only EXPLAIN_ERROR."
    )
    run = run_loop(
        provider,
        system,
        instruction,
        names,
        check_call=check_call,
        render=render,
    )
    if not run["error"] and any(
        r["status"] == "FAIL" for s in run["steps"] for r in s.get("result", {}).get("tieouts", [])
    ):
        run.update(
            approval_status="blocked",
            error={"code": "TIEOUT_FAILED", "message": "Resolve failed controls before approval."},
        )
    return {"agent": agent, **run}


def extract_terms(instruction="Propose current LPA terms for controller review.", provider=None):
    return _run(
        "terms",
        instruction,
        provider,
        ToolCall("get_fund_terms", {"fund_id": _FUND}),
        "DRAFT_TERMS",
        render_terms,
    )


def _call_request(instruction):
    """Parse stated amounts with the same dollar parser as the service."""
    text = instruction.replace(",", "").replace("$", "")

    def amount(pattern):
        match = re.search(pattern, text, re.IGNORECASE)
        if not match:
            return None
        token = match[1].upper()
        try:
            value = dollars(token)
        except (APIError, DecimalException):
            return token  # Let service validation report invalid amounts without rounding.
        return int(value) if value == int(value) else str(value)

    number = r"(\d+(?:\.\d+)?M?)\b"
    total = amount(r"\bcall\s+" + number)
    parts = {
        "INV02-B": amount(r"Copperleaf(?: follow-on)?\s+" + number),
        "INV06-S": amount(r"Fernwick\s+" + number),
        "fund_expenses": amount(number + r"\s+(?:fund )?expenses"),
        "total": total,
    }
    parts = {key: value for key, value in parts.items() if value is not None}
    if (
        total
        and set(parts) == {"total"}
        and (" for " not in text.lower() or re.search(r"\bfor investments?\b", text, re.IGNORECASE))
    ):
        parts["investments"] = total
    dates = re.findall(r"\d{4}-\d{2}-\d{2}", text)
    due = dates[-1] if dates else ""
    notice = dates[0] if dates else ""
    return ToolCall(
        "preview_capital_call",
        {
            "fund_id": _FUND,
            "notice_date": notice,
            "due_date": due,
            "amounts_by_purpose": parts,
        },
    )


def capital_call(instruction, provider=None):
    return _run(
        "capital_call",
        instruction,
        provider,
        _call_request(instruction),
        "DRAFT_CALL",
        drafts.call_notices,
        followup="run_tieouts",
    )


def closing(closing_date, new_commitments, provider=None):
    request = {"fund_id": _FUND, "closing_date": closing_date, "new_commitments": new_commitments}
    instruction = "Draft the subsequent closing notices from these increases. " + json.dumps(
        request
    )
    return _run(
        "closing",
        instruction,
        provider,
        ToolCall("preview_closing", request),
        "DRAFT_CLOSING",
        drafts.closing_notices,
        followup="run_tieouts",
    )


def tie_out(preview, provider=None):
    request = {k: preview[k] for k in ("fund_id", "as_of", "preview_id")}
    instruction = "Review the controls on this preview. " + json.dumps(request)
    return _run(
        "tie_out",
        instruction,
        provider,
        ToolCall("run_tieouts", request),
        "REPORT_CHECKS",
        drafts.controls,
    )


def _select_line(steps, question):
    lines = steps[0]["result"]["lines"]
    for line in lines:
        if line["event_id"] in question:
            return ToolCall("explain", {"line_id": line["line_id"]})
    if "fee" in question.lower():
        quarter = re.search(r"Q([1-4]) (\d{4})", question, re.IGNORECASE)
        if quarter:
            lines = [row for row in lines if row["quarter"].lower() == quarter[0].lower()]
        for component in ("fee_offset", "mgmt_fee", "fee_catch_up"):
            for row in reversed(lines):
                if row["component"] == component:
                    return ToolCall("explain", {"line_id": row["line_id"]})
        return ToolCall("explain", {"line_id": ""})
    return ToolCall("explain", {"line_id": lines[-1]["line_id"]})


def lp_inquiry(partner_id, as_of, question, provider=None):
    request = {"partner_id": partner_id, "as_of": as_of}
    instruction = f"{question}\nStatement scope — {json.dumps(request)}"
    return _run(
        "lp_inquiry",
        instruction,
        provider,
        ToolCall("get_capital_account", request),
        "DRAFT_REPLY",
        drafts.inquiry_reply,
        followup="explain",
    )
