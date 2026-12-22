"""Bounded, review-only tool loop. The model has no posting capability."""

import re
from collections.abc import Callable, Iterable
from copy import deepcopy

from api.errors import APIError
from api.tools import TOOLS, invoke

from .llm import Provider, ProviderError, ToolCall

# Match whole dates and identifiers, not substrings of line IDs or monetary amounts.
# Allow thousands separators and currency formatting without changing precision,
# sign or units. In particular, 10%, 10M and 10 are different tokens.
_NUMBER = re.compile(
    r"\d{4}-\d{2}-\d{2}|[A-Za-z_]+-?\d+[\w-]*|"
    r"[+-]?(?:(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?|\.\d+)"
    r"(?:[eE][+-]?\d+)?(?:%|[a-zA-Z]+)?"
)


def _numbers(text: str) -> set[str]:
    text = text.replace("−", "-").replace("$", "")
    return {token.replace(",", "").lstrip("+") for token in _NUMBER.findall(text)}


def _values(result):
    if isinstance(result, dict):
        for key, value in result.items():
            yield str(key)  # Partner and check IDs can be keys.
            yield from _values(value)
    elif isinstance(result, (list, tuple)):
        for item in result:
            yield from _values(item)
    else:
        yield str(result)


def validate_numbers(text: str, results: list[dict]) -> None:
    """Require evidence in tool outputs, never in instructions or call arguments."""
    missing = _numbers(text)
    for value in _values(results):
        missing.difference_update(_numbers(value))
        if not missing:
            return
    if missing:
        raise ValueError("Numbers missing from tool results: " + ", ".join(sorted(missing)))


def run_loop(
    provider: Provider,
    system: str,
    instruction: str,
    allowed_tools: Iterable[str],
    *,
    render: Callable[[str, list[dict]], str] | None = None,
    check_call: Callable[[str, dict, list[dict]], None] | None = None,
    max_steps: int = 8,
) -> dict:
    """Return a JSON transcript, including rejected turns for review.

    After an API error the only permitted next step is an explanation. A renderer
    can enforce task-specific evidence and bind amounts to the right partner.
    """
    steps = []
    run = {
        "system": system,
        "instruction": instruction,
        "steps": steps,
        "final_draft": "",
        "approval_status": "pending",
        "error": None,
    }

    def fail(code, message):
        run.update(approval_status="failed", error={"code": code, "message": message})
        return run

    allowed = set(allowed_tools) - {"post_event"}
    tools = [tool for tool in TOOLS if tool["name"] in allowed]
    available = {tool["name"] for tool in tools}
    for _ in range(max_steps):
        try:
            turn = provider.complete(
                system, instruction, [] if run["error"] else tools, deepcopy(steps)
            )
        except ProviderError as exc:
            return fail("PROVIDER_ERROR", str(exc))

        if isinstance(turn, ToolCall):
            step = {"tool": turn.name, "arguments": turn.arguments}
            if turn.text:
                step["text"] = turn.text
            steps.append(step)
            if run["error"] or turn.name not in available:
                return fail("TOOL_NOT_ALLOWED", "This tool is unavailable for this run.")
            if not isinstance(turn.arguments, dict):
                return fail("INVALID_CALL", "Tool arguments must be an object.")
            try:
                if check_call:
                    check_call(turn.name, turn.arguments, steps[:-1])
                step["result"] = invoke(turn.name, turn.arguments)
            except APIError as exc:
                run["error"] = {"code": exc.code, "message": exc.message}
                step["result"] = {"error": run["error"]}
            except ValueError as exc:
                return fail("INVALID_CALL", str(exc))
            continue

        if not isinstance(turn, str) or not turn.strip():
            return fail("INVALID_DRAFT", "Expected a nonempty reply.")
        results = [step["result"] for step in steps]
        steps.append({"reply": turn})
        try:
            validate_numbers(turn, results)
        except ValueError as exc:
            return fail("UNGROUNDED_NUMBER", str(exc))
        try:
            draft = render(turn, steps) if render else turn
            if not draft.strip():
                raise ValueError("Expected a nonempty draft.")
        except ValueError as exc:
            return fail("INVALID_DRAFT", str(exc))
        try:
            validate_numbers(draft, results)
        except ValueError as exc:
            return fail("UNGROUNDED_NUMBER", str(exc))
        run.update(final_draft=draft, approval_status="blocked" if run["error"] else "pending")
        return run
    return fail("STEP_LIMIT", "The agent reached its step limit before a final reply.")
