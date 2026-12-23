"""Read-only views of the checked-in agent runs, verified against the offline API."""

import json
import os
import re
from html import escape
from unittest.mock import patch

from agents import run_demo
from agents.loop import validate_numbers

_AGENTS = {
    "lp_inquiry": (
        "LP inquiry",
        "Explains a fee credit and its rounding adjustment using the partner’s statement.",
        "Use another partner’s records or send the reply.",
    ),
    "capital_call": (
        "Capital call",
        "Checks the call and drafts partner notices with a breakdown by purpose.",
        "Issue a notice or bypass a failed control.",
    ),
    "closing": (
        "Second close",
        "Combines payments due and amounts receivable in a single notice per partner.",
        "Change commitments or release settlement instructions.",
    ),
    "tie_out": (
        "Tie-out review",
        "Flags a proposed expense above the fund’s cap and suggests what to investigate.",
        "Waive a failure or approve the preview.",
    ),
    "terms": (
        "Terms review",
        "Compares the agreement with the active terms and flags assumptions for review.",
        "Fill in unsupported terms or edit the terms file.",
    ),
}


def _tools(run):
    return [step["tool"] for step in run["steps"] if "tool" in step]


def _verified_runs():
    # Replay offline even if a hosted provider is configured on the build machine.
    with patch.dict(os.environ, LLM_PROVIDER="fake"):
        live = {run["agent"]: run for run in run_demo.scenarios()}

    for name in _AGENTS:
        saved = json.loads((run_demo.OUTPUT / f"{name}.json").read_text(encoding="utf-8"))
        current = live[name]
        # Preview and event IDs are process-specific. Compare the resulting drafts,
        # and preserve the recorded IDs throughout each call and response.
        if (
            _tools(saved) != _tools(current)
            or saved["final_draft"] != current["final_draft"]
            or saved["approval_status"] != current["approval_status"]
            or current["error"]
        ):
            raise ValueError(f"Review the {name} transcript against the latest offline run.")
        results = [s["result"] for s in saved["steps"] if "result" in s]
        validate_numbers(saved["final_draft"], results)
        yield saved


def _json_block(value):
    text = json.dumps(value, indent=2, ensure_ascii=False)
    return f'<pre tabindex="0">{escape(text, quote=False)}</pre>'


def _step(step):
    tool = escape(step["tool"])
    result = ""
    if "result" in step:
        result = (
            f'<details><summary aria-label="Tool result for {tool}">Tool result</summary>'
            f"{_json_block(step['result'])}</details>"
        )
    note = f"<p>{escape(step['text'])}</p>" if step.get("text") else ""
    return (
        f"<li>{note}<code>{tool}</code>"
        f"<p>Arguments</p>{_json_block(step['arguments'])}{result}</li>"
    )


def _blocks(text):
    """Render the small Markdown subset emitted by the review templates."""
    for block in text.strip().split("\n\n"):
        if block.startswith("```json\n"):
            yield _json_block(json.loads(block.removeprefix("```json\n").removesuffix("\n```")))
            continue
        block = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escape(block))
        block = re.sub(r"`([^`]+)`", r"<code>\1</code>", block)
        if block.startswith(("## ", "### ")):
            yield f"<h4>{block.lstrip('# ')}</h4>"
        elif block.startswith("- "):
            yield "<ul>" + "".join(f"<li>{line[2:]}</li>" for line in block.splitlines()) + "</ul>"
        elif block:
            yield f"<p>{block}</p>"


def _draft(run):
    text = run["final_draft"]
    if run["agent"] not in {"capital_call", "closing"}:
        return "".join(_blocks(text))
    # Show individual notice totals in the disclosure labels for a quick scan.
    intro, *notices = text.split("\n### ")
    parts = list(_blocks(intro))
    for notice in notices:
        title, _, body = notice.partition("\n")
        total = re.search(r"\*\*(.+?)\*\*", body)
        label = escape(title)
        if total:
            label += f" · {escape(total[1])}"
        parts.append(f"<details><summary>{label}</summary>")
        parts.extend(_blocks(body.strip().removesuffix("---")))
        parts.append("</details>")
    return "".join(parts)


def _card(run):
    name = run["agent"]
    title, purpose, restriction = _AGENTS[name]
    tools = " ".join(f"<code>{escape(tool)}</code>" for tool in _tools(run))
    status = f"Approval {escape(run['approval_status'])}"
    calls = "".join(_step(step) for step in run["steps"] if "tool" in step)
    reply = "".join(
        f"<p>Provider reply · <code>{escape(s['reply'])}</code></p>"
        for s in run["steps"]
        if "reply" in s
    )
    return f"""
    <article class="agent-card" id="{name}">
      <div class="agent-info">
        <div><h2>{title}</h2><p>{purpose}</p></div>
        <div><strong>Allowed tools</strong><p>{tools}</p></div>
        <div><strong>Never</strong><p>{restriction}</p></div>
      </div>
      <details class="transcript">
        <summary aria-label="View transcript for {title}. {status}">
          View transcript <span class="status">{status}</span>
        </summary>
        <h3>Instruction</h3>
        <p>{escape(run["instruction"])}</p>
        <details><summary>System prompt</summary><p>{escape(run["system"])}</p></details>
        <h3>Tool calls</h3>
        <ol class="tool-calls">{calls}</ol>
        {reply}
        <h3>Final draft</h3>
        <div class="draft">{_draft(run)}</div>
      </details>
    </article>"""


def render() -> str:
    rules = """
    <section class="agent-rules">
      <h2>Safety rules</h2>
      <ul>
        <li>Agents never compute amounts.</li>
        <li>Every number in a draft must appear in a tool result.</li>
        <li>Nothing posts without a named human approver.</li>
      </ul>
    </section>"""
    fixtures = "".join(_card(run) for run in _verified_runs())
    return rules + live_section() + f"<section><h2>Scripted test fixtures</h2>{fixtures}</section>"


LIVE = run_demo.OUTPUT / "live"


def _summary():
    path = LIVE / "eval_summary.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def live_stat():
    summary = _summary()
    if not summary:
        return "not yet run"
    passed = sum(int(row["passed_number_check"]) for row in summary.values())
    total = sum(int(row["runs"]) for row in summary.values())
    return f"{passed} of {total}"


def live_section():
    summary = _summary()
    parts = ['<section id="live"><h2>Live run</h2>']
    if not summary:
        parts.append("<p>OpenAI evaluation · not yet run</p>")
    for name, row in summary.items():
        # Prefer a failure when selecting the transcript for review.
        failures = row["failures"]
        filename = failures[0]["file"] if failures else row["transcripts"][0]
        if not re.fullmatch(r"[\w-]+\.json", filename):
            raise ValueError("Invalid live transcript filename")
        run = json.loads((LIVE / filename).read_text(encoding="utf-8"))
        reasons = "".join(
            f"<p><strong>Run {row['transcripts'].index(item['file']) + 1} failed</strong>"
            f" · {escape(item['code'])} · {escape(item['message'])}</p>"
            for item in failures
        )
        parts.append(f"""
        <article class="agent-card">
          <div class="agent-info">
            <h3>{_AGENTS[name][0]}</h3>
            <p>{escape(row["model"])} · {escape(row["utc"][:10])} UTC</p>
            <p>{int(row["passed_number_check"])} of {int(row["runs"])} passed the number check</p>
          </div>
          <div class="live-errors">{reasons}</div>
          <details class="transcript">
            <summary>Live transcript · run {row["transcripts"].index(filename) + 1}</summary>
            {_json_block(run)}
          </details>
        </article>""")
    return "".join(parts) + "</section>"
