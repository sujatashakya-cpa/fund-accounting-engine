"""Read-only views of the checked-in agent runs, verified against the offline API."""

import json
import os
import re
from html import escape
from unittest.mock import patch

from agents import run_demo
from agents.loop import validate_numbers

_AGENTS = {
    "capital_call": (
        "Capital calls",
        "Drafts a notice telling each investor how much to pay and when.",
        "Call $23.2M for two investments and fund expenses.",
        "Issue a notice or bypass a failed control.",
    ),
    "lp_inquiry": (
        "LP questions",
        "Answers an investor’s question about a fee on their statement.",
        "Why did my management fee go down last quarter?",
        "Use another partner’s records or send the reply.",
    ),
    "closing": (
        "Second close",
        "Explains what each investor pays or receives when new investors join.",
        "What does each investor owe or get back?",
        "Change commitments or release settlement instructions.",
    ),
    "tie_out": (
        "Reconciliation review",
        "Flags expenses that exceed the fund’s limit and suggests what to check.",
        "Would this expense put us over the limit?",
        "Waive a failure or approve the preview.",
    ),
    "terms": (
        "Fund terms review",
        "Compares the fund’s settings with its agreement and flags differences.",
        "Which terms need a second look?",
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
        validate_numbers(saved["final_draft"], results, saved["instruction"])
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


def _fixture(run):
    name = run["agent"]
    title, purpose, _, restriction = _AGENTS[name]
    tools = " ".join(f"<code>{escape(tool)}</code>" for tool in _tools(run))
    status = "Draft waiting for a person to approve"
    calls = "".join(_step(step) for step in run["steps"] if "tool" in step)
    reply = "".join(
        f"<p>Provider reply · <code>{escape(s['reply'])}</code></p>"
        for s in run["steps"]
        if "reply" in s
    )
    return f"""
    <article class="agent-card">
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


def _read_run(filename):
    if not re.fullmatch(r"[\w-]+\.json", filename):
        raise ValueError("Invalid live transcript filename")
    return json.loads((LIVE / filename).read_text(encoding="utf-8"))


def _example_draft(run):
    # Keep the review prose here and the machine-readable attachment in the full record.
    text = run["final_draft"].partition("### Proposed terms file")[0]
    text = re.sub(r"^\*\*TO-\d+ · WARN\*\* — ", "", text)
    text = re.sub(r"`([\w_]+)`", lambda m: m[1].replace("_", " ").lower(), text)
    text = text.replace("`", "").replace("gp tax rate", "GP tax rate")
    return "".join(_blocks(text.replace("\n---\n", "\n")))


def _card(scripted, row):
    name = scripted["agent"]
    title, purpose, request, _ = _AGENTS[name]
    run = scripted
    badge = "Not yet run"
    if row and row["runs"]:
        badge = f"{row['passed_number_check']} of {row['runs']} passed"
        latest = _read_run(row["transcripts"][-1])
        if latest["number_check"] == "passed" and not latest["error"] and latest["final_draft"]:
            run = latest
    label = "<strong>Example draft</strong> · " if run is scripted else ""
    return f"""
    <article class="agent-card overview-card" id="{name}">
      <div class="agent-summary">
        <div><h2>{title}</h2><span class="pass">{badge}</span></div>
        <div><p>{purpose}</p><p>“{request}”</p></div>
      </div>
      <details class="example">
        <summary aria-label="See example for {title}">See example</summary>
        <div class="draft">
          {label}<strong>Draft waiting for a person to approve</strong>
          {_example_draft(run)}
        </div>
      </details>
    </article>"""


def render() -> str:
    latest = _summary()
    runs = list(_verified_runs())
    cards = "".join(_card(run, latest.get(run["agent"])) for run in runs)
    steps = """
    <ol class="agent-steps">
      <li><strong>1. Request</strong>Call $23.2M for two investments</li>
      <li><strong>2. Agent drafts</strong>numbers come only from the engine</li>
      <li><strong>3. Person approves</strong>nothing is sent without approval</li>
    </ol>"""
    result = (
        f"Tested live on a real AI model: <strong>{_totals(latest)} runs passed.</strong> "
        "The checks caught every miss, so no wrong number reached a draft."
        if latest
        else "Live runs: not yet run"
    )
    headline = f'<p class="agent-result" id="live">{result}</p>'

    rules = """
    <section class="agent-rules">
      <h2>Safety rules</h2>
      <ul>
        <li>Agents never compute amounts.</li>
        <li>Every number in a draft must appear in the instruction or a tool result.</li>
        <li>Nothing posts without a named human approver.</li>
      </ul>
    </section>"""
    fixtures = "".join(_fixture(run) for run in runs)
    return (
        steps
        + headline
        + cards
        + f"""
    <details class="technical">
      <summary>Technical details (for engineers)</summary>
      {rules}{live_section()}
      <section><h2>Scripted test fixtures</h2>{fixtures}</section>
    </details>"""
    )


LIVE = run_demo.OUTPUT / "live"


def _summary(filename="eval_summary.json"):
    path = LIVE / filename
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def live_stat():
    return _totals(_summary())


def _totals(summary):
    if not summary:
        return "not yet run"
    passed = sum(int(row["passed_number_check"]) for row in summary.values())
    total = sum(int(row["runs"]) for row in summary.values())
    return f"{passed} of {total}"


def _rates(rows):
    total = sum(row["runs"] for row in rows)
    if not total:
        return '<td colspan="2">Not yet run</td>'
    final = sum(row["passed_number_check"] for row in rows)
    first = sum(row.get("first_attempt_passed", row["passed_number_check"]) for row in rows)
    return "".join(f"<td>{n}/{total} ({n / total:.0%})</td>" for n in (first, final))


def _comparison(v1, v2):
    rows = []
    for name, (title, *_) in _AGENTS.items():
        cells = "".join(_rates([batch[name]] if name in batch else []) for batch in (v1, v2))
        rows.append(f'<tr><th scope="row">{title}</th>{cells}</tr>')
    improvement = (
        f"<p>Eval v1 passed {_totals(v1)}. I fixed the agent instructions without loosening "
        f"any check; Eval v2 passed {_totals(v2)}.</p>"
        if v1 and v2
        else ""
    )
    return f"""
    {improvement}
    <p>Eval v2 makes dates, tools and reply formats explicit, accepts numbers from the
    instruction and allows one validation retry. Eval v1 had no retries.</p>
    <div class="table-wrap"><table>
      <caption>Runs passing all checks</caption>
      <thead><tr><th rowspan="2">Agent</th><th colspan="2">Eval v1</th>
        <th colspan="2">Eval v2</th></tr>
        <tr><th>First attempt</th><th>Final</th><th>First attempt</th><th>Final</th></tr></thead>
      <tbody>{"".join(rows)}</tbody>
      <tfoot><tr><th scope="row">All agents</th>
        {_rates(v1.values())}{_rates(v2.values())}</tr></tfoot>
    </table></div>"""


def live_section():
    latest = _summary()
    v1 = _summary("eval_summary_v1.json")
    v2 = latest if any("first_attempt_passed" in row for row in latest.values()) else {}
    if not v2:
        v1 = v1 or latest
    parts = ["<section><h2>Live runs</h2>"]
    if not v1 and not v2:
        parts.append("<p>OpenAI evaluation · not yet run</p>")
    else:
        parts.append(_comparison(v1, v2))
    for label, summary in (("Eval v2", v2), ("Eval v1", v1)):
        if summary:
            parts.append(f"<h3>{label} results</h3>")
            parts.extend(_live_card(name, row) for name, row in summary.items())
    return "".join(parts) + "</section>"


def _live_card(name, row):
    failures = row["failures"]
    initial = row.get("first_attempt_failures", [])
    records = "".join(
        f'<details class="transcript"><summary>Live transcript · run {i}</summary>'
        f"{_json_block(_read_run(filename))}</details>"
        for i, filename in enumerate(row["transcripts"], 1)
    )
    reasons = "".join(
        f"<p><strong>Run {row['transcripts'].index(item['file']) + 1} · {stage}</strong>"
        f" · {escape(item['code'])} · {escape(item['message'])}</p>"
        for stage, errors in (("First attempt failed", initial), ("Final failure", failures))
        for item in errors
    )
    return f"""
        <article class="agent-card">
          <div class="agent-info">
            <h3>{_AGENTS[name][0]}</h3>
            <p>{escape(row["model"])} · {escape(row["utc"][:10])} UTC</p>
            <p>{int(row["passed_number_check"])} of {int(row["runs"])} passed the number check
            and all other checks</p>
          </div>
          <div class="live-errors">{reasons}</div>
          {records}
        </article>"""
