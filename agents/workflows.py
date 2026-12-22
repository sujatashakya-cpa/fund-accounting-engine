"""Five review-only workflows. Providers request tools and select a bound draft."""

import json
import re
from pathlib import Path

from api.tools import same_request

from . import drafts
from .llm import ToolCall, get_provider
from .loop import run_loop
from .terms import render_terms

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
            raise ValueError("Unexpected tool order.")
        if name == "explain":
            if not any(
                line["line_id"] == args.get("line_id") for line in steps[0]["result"]["lines"]
            ):
                raise ValueError("Select a line from this partner's statement.")
        elif steps and name == "run_tieouts":
            if args != _review(steps).arguments:
                raise ValueError("Check the exact preview returned for this run.")
        elif not same_request(name, first.arguments, args):
            raise ValueError("The tool request differs from the supplied instruction.")

    def render(reply, steps):
        results = [s["result"] for s in steps if "result" in s]
        if results and "error" in results[-1]:
            error = results[-1]["error"]
            return f"**{error['code']}** — {error['message']} No draft was created."
        if len(results) != len(names) or reply.strip() != action:
            raise ValueError("The required tools and review template must be used.")
        if "tieouts" in results[-1]:
            report = drafts.controls(results[-1])
            if agent == "tie_out" or any(c["status"] == "FAIL" for c in results[-1]["tieouts"]):
                return report
            return f"## Controller review\n\n{report}\n\n{template(results[0])}"
        return template(*results)

    run = run_loop(
        provider,
        (_PROMPTS / f"{agent}.md").read_text(),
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
    """Offline script for the sample wording. Copy amounts and units verbatim."""
    text = instruction.replace(",", "").replace("$", "")

    def amount(pattern):
        match = re.search(pattern, text, re.IGNORECASE)
        return match[1].upper() if match else None

    number = r"(\d+(?:\.\d+)?M?)\b"
    total = amount(r"\bcall\s+" + number)
    parts = {
        "INV02-B": amount(r"Copperleaf(?: follow-on)?\s+" + number),
        "INV06-S": amount(r"Fernwick\s+" + number),
        "fund_expenses": amount(number + r"\s+(?:fund )?expenses"),
        "total": total,
    }
    parts = {key: value for key, value in parts.items() if value}
    if (
        total
        and set(parts) == {"total"}
        and (" for " not in text.lower() or re.search(r"\bfor investments?\b", text, re.IGNORECASE))
    ):
        parts["investments"] = total
    dates = re.findall(r"\d{4}-\d{2}-\d{2}", text)
    due = dates[-1] if dates else ""
    notice = dates[0] if len(dates) > 1 else {"2026-03-02": "2026-02-16"}.get(due, due)
    return ToolCall(
        "preview_capital_call",
        {
            "fund_id": _FUND,
            "call_date": notice,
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
