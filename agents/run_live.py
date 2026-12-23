"""Manual Actions evaluation. Each run uses a fresh provider, with one validation retry."""

import json
import os
import re
from collections import defaultdict
from datetime import UTC, datetime
from statistics import mean
from textwrap import indent

from agents.llm import OpenAIProvider, ToolCall
from agents.run_demo import OUTPUT, SCENARIOS

# Standard USD per million input/output tokens, ignoring cache discounts.
PRICES = {"gpt-4.1-mini": (0.40, 1.60), "gpt-4.1-nano": (0.10, 0.40)}
_SECRET = re.compile(
    r"(?i)\b(?:sk-|gh[pousr]_|github_pat_|xox[baprs]-)[\w-]+|"
    r"\bbearer\s+[^\s,;]+|"
    r"\b(?:[\w-]*api[_-]?key|password|secret|token)\s*[:=]\s*[^\s,;]+"
)


def redact(value):
    if isinstance(value, dict):
        return {
            redact(k): "[REDACTED]"
            if re.search(r"(?i)(api[_-]?key|authorization|password|secret|token)$", str(k))
            else redact(v)
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [redact(v) for v in value]
    if isinstance(value, str):
        if key := os.getenv("OPENAI_API_KEY"):
            value = value.replace(key, "[REDACTED]")
        return _SECRET.sub("[REDACTED]", value)
    return value


class Trace:
    """Retain the last turn if an unexpected exception interrupts the normal transcript."""

    def __init__(self, provider, feedback):
        self.feedback = feedback
        self.provider = provider
        self.partial = {"instruction": "", "steps": [], "final_draft": ""}

    def complete(self, system, instruction, tools, steps):
        if self.feedback:
            system += "\n" + self.feedback
        self.partial.update(system=system, instruction=instruction, steps=list(steps))
        turn = self.provider.complete(system, instruction, tools, steps)
        if isinstance(turn, ToolCall):
            self.partial["steps"].append(
                {"tool": turn.name, "arguments": turn.arguments, "text": turn.text}
            )
        else:
            self.partial["steps"].append({"reply": turn})
        return turn


def _execute(name, scenario, provider, feedback):
    trace = Trace(provider, feedback)
    try:
        run = scenario(provider=trace)
    except Exception as exc:  # noqa: BLE001 - never log exception text
        run = {
            **trace.partial,
            "agent": name,
            "error": {"code": "RUN_ERROR", "message": type(exc).__name__},
        }
    error = run["error"]
    check = "passed"
    if error:
        check = "failed" if error["code"] == "UNGROUNDED_NUMBER" else "not completed"
    return {**run, "approval_status": "pending", "number_check": check, "feedback": feedback}


def attempt(name, scenario, provider, model):
    started = datetime.now(UTC).isoformat(timespec="seconds")
    first = _execute(name, scenario, provider, "")
    attempts = [first]
    error = first["error"]
    if error and error["code"] in {"INVALID_CALL", "INVALID_DRAFT", "UNGROUNDED_NUMBER"}:
        # Start over with fresh evidence. Feedback never becomes part of the instruction.
        feedback = (
            f"Previous validation failed ({error['code']}): {error['message']} "
            "Start over and call all required tools again. Use only the current instruction "
            "and new tool results as evidence."
        )
        attempts.append(_execute(name, scenario, provider, feedback))
    run = attempts[-1]
    check = run["number_check"]
    if check == "not completed" and first["number_check"] == "failed":
        check = "failed"
    incoming, outgoing = PRICES[model]
    cost = (provider.input_tokens * incoming + provider.output_tokens * outgoing) / 1_000_000
    return redact(
        {
            **run,
            "attempts": attempts,
            "provider": "openai",
            "model": model,
            "utc": started,
            "number_check": check,
            "input_tokens": provider.input_tokens,
            "output_tokens": provider.output_tokens,
            "total_tokens": provider.input_tokens + provider.output_tokens,
            "estimated_cost_usd": round(cost, 8),
        }
    )


def summarize(transcripts):
    groups = defaultdict(list)
    for run in transcripts:
        groups[run["agent"]].append(run)
    summary = {}
    for name, runs in groups.items():
        passed = sum(r["number_check"] == "passed" and not r["error"] for r in runs)
        summary[name] = {
            "model": runs[0]["model"],
            "utc": runs[0]["utc"],
            "runs": len(runs),
            "passed_number_check": passed,
            "failed": len(runs) - passed,
            "average_tool_calls": mean(
                sum("tool" in s for a in r.get("attempts", [r]) for s in a["steps"])
                for r in runs
            ),
            "average_tokens": mean(r["total_tokens"] for r in runs),
            "total_estimated_cost_usd": round(sum(r["estimated_cost_usd"] for r in runs), 8),
            "transcripts": [r["file"] for r in runs],
            "failures": [{"file": r["file"], **r["error"]} for r in runs if r["error"]],
        }
        if any("attempts" in r for r in runs):
            first = [r.get("attempts", [r])[0] for r in runs]
            initial = sum(a["number_check"] == "passed" and not a["error"] for a in first)
            summary[name].update(
                first_attempt_passed=initial,
                first_attempt_pass_rate=initial / len(runs),
                final_pass_rate=passed / len(runs),
                first_attempt_failures=[
                    {"file": r["file"], **a["error"]}
                    for r, a in zip(runs, first, strict=True) if a["error"]
                ],
            )
    return summary


def markdown(run):
    # Literal blocks keep even rejected replies inert in GitHub Markdown.
    parts = [f"# Live run · {run['agent']} · {run['model']}"]
    blocks = ("error", "instruction", "system", "steps", "final_draft", "attempts")
    for key, value in run.items():
        if key in blocks or key == "feedback":
            continue
        parts.append(f"**{key.replace('_', ' ').title()}** · {value}")
    for key in blocks:
        value = run.get(key)
        if key == "error" and not value:
            continue
        parts.append("## " + key.replace("_", " ").title())
        if not isinstance(value, str):
            value = json.dumps(value, indent=2, ensure_ascii=False)
        parts.append(indent(value or "(empty)", "    "))
    return "\n\n".join(parts) + "\n"


def evaluate(output, model, count, provider_factory):
    output.mkdir(parents=True, exist_ok=True)
    batch = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    runs = []
    for name, scenario in SCENARIOS.items():
        for index in range(1, count + 1):
            run = attempt(name, scenario, provider_factory(), model)
            stem = f"{batch}-{name}-{index}"
            run["file"] = f"{stem}.json"
            data = json.dumps(run, indent=2, ensure_ascii=False)
            (output / run["file"]).write_text(data + "\n", encoding="utf-8")
            (output / f"{stem}.md").write_text(markdown(run), encoding="utf-8")
            runs.append(run)
    (output / "eval_summary.json").write_text(
        json.dumps(summarize(runs), indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    if os.getenv("LLM_PROVIDER") != "openai" or not os.getenv("OPENAI_API_KEY"):
        raise SystemExit("OpenAI provider and repository secret required.")
    model = os.environ["OPENAI_MODEL"]
    count = int(os.environ["RUNS_PER_SCENARIO"])
    if model not in PRICES or not 1 <= count <= 10:
        raise SystemExit("Choose a priced model and 1–10 runs per scenario.")
    evaluate(OUTPUT / "live", model, count, OpenAIProvider)
