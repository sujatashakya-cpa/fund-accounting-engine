"""Run from the checkout with python -m agents.run_demo."""

import json
from functools import partial
from pathlib import Path

from agents.workflows import capital_call, closing, extract_terms, lp_inquiry, tie_out
from api.service import preview_capital_call

OUTPUT = Path(__file__).resolve().parents[1] / "demo" / "transcripts"
CALL = (
    "Call 23.2M (23200000 dollars), notice date 2026-02-16, due date 2026-03-02 "
    "for Copperleaf follow-on 8000000, Fernwick 14000000 and 1200000 expenses"
)
INCREASES = {"LP02": 5000000, "LP11": 25000000, "LP12": 15000000, "LP13": 20000000}
QUESTION = "Why was my Q4 2025 fee 294,956.15 and not 312,500?"


def markdown(run):
    def block(obj):
        return "\n".join(["```json", json.dumps(obj, indent=2, ensure_ascii=False), "```"])

    title = run["agent"].replace("_", " ").title()
    parts = [
        f"# {title}",
        f"**Approval status** · {run['approval_status']}",
        "## Instruction",
        run["instruction"],
        "## System prompt",
        run["system"].strip(),
        "## Transcript",
    ]
    for step in run["steps"]:
        if "reply" in step:
            parts.extend(["### Provider reply", step["reply"]])
        else:
            parts.append(f"### Tool · `{step['tool']}`")
            if step.get("text"):
                parts.append(step["text"])
            parts.extend(["**Arguments**", block(step["arguments"])])
            if "result" in step:
                parts.extend(
                    [
                        "<details>\n<summary>Tool result</summary>",
                        block(step["result"]),
                        "</details>",
                    ]
                )
    if run["error"]:
        parts.extend(["## Error", block(run["error"])])
    parts.extend(["## Final draft", run["final_draft"]])
    return "\n\n".join(parts) + "\n"


def _warning_review(provider=None):
    # A separate hypothetical preview exercises TO-11 without altering the ledger.
    warning = preview_capital_call("FUND-I", "2027-01-04", "2027-01-19", {"org_expenses": 200000})
    return tie_out(warning, provider=provider)


SCENARIOS = {
    "terms": extract_terms,
    "capital_call": partial(capital_call, CALL),
    "closing": partial(closing, "2025-08-04", INCREASES),
    "tie_out": _warning_review,
    "lp_inquiry": partial(lp_inquiry, "LP01", "2025-12-31", QUESTION),
}


def scenarios():
    for scenario in SCENARIOS.values():
        yield scenario()


def main(output=OUTPUT):
    output.mkdir(parents=True, exist_ok=True)
    for run in scenarios():
        name = run["agent"]
        if run["error"]:
            raise SystemExit(f"{name} — {run['error']['code']} — {run['error']['message']}")
        (output / f"{name}.json").write_text(json.dumps(run, indent=2, ensure_ascii=False) + "\n")
        (output / f"{name}.md").write_text(markdown(run))
        print(f"{name} — {run['approval_status']}")


if __name__ == "__main__":
    main()
