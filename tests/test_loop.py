"""Provider-independent boundary tests run entirely offline."""

import pytest

from agents import loop
from agents.llm import FakeProvider, ToolCall, get_provider
from api.errors import APIError


def test_offline_default(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    assert isinstance(get_provider(), FakeProvider)


def test_drafts_require_whole_tokens_with_units_and_sign():
    results = [{"LP01": {"fee": "1234.56", "due": "2026-03-02", "rate": "5%"}}]
    loop.validate_numbers("LP01 owes $1,234.56 on 2026-03-02. Rate 5%.", results)
    for wrong in (
        "-$1,234.56",
        "1234.55",
        "1234.567",
        "1234",
        "1234.56M",
        "LP02",
        "01",
        "5",
        "2026-02-03",
        "2026",
    ):
        with pytest.raises(ValueError, match="missing"):
            loop.validate_numbers(wrong, results)


def test_no_posting_even_when_requested_by_script_and_allowlist(monkeypatch):
    monkeypatch.setattr(loop, "invoke", lambda *_: pytest.fail("should never execute"))
    for name in ["post_event", "list_partners", "unknown"]:
        run = loop.run_loop(FakeProvider([ToolCall(name, {})]), "", "", ["post_event"])
        assert run["error"]["code"] == "TOOL_NOT_ALLOWED"
        assert run["steps"][0]["tool"] == name
        assert not run["final_draft"]


def test_step_limit_preserves_transcript(monkeypatch):
    monkeypatch.setattr(loop, "invoke", lambda *_: {"LP01": "100.00"})
    call = ToolCall("list_partners", {}, "Fetch active partners.")
    run = loop.run_loop(FakeProvider([call, "Reply."]), "", "", [call.name], max_steps=1)
    assert run["approval_status"] == "failed"
    assert run["error"]["code"] == "STEP_LIMIT"
    assert run["steps"] == [
        {"tool": call.name, "arguments": {}, "text": call.text, "result": {"LP01": "100.00"}}
    ]


def test_script_cannot_add_evidence_via_arguments_reply_or_history(monkeypatch):
    monkeypatch.setattr(loop, "invoke", lambda *_: {"LP01": "100.00"})
    call = ToolCall("list_partners", {"invented": "999.99"})

    def tamper(steps):
        steps[0]["result"]["LP01"] = "999.99"
        return "$999.99"

    run = loop.run_loop(
        FakeProvider([call, tamper]), "", "$999.99", [call.name], render=lambda *_: "Hidden."
    )
    assert run["steps"][0]["result"]["LP01"] == "100.00"
    assert run["steps"][1]["reply"] == "$999.99"
    assert run["error"]["code"] == "UNGROUNDED_NUMBER"
    assert not run["final_draft"]

    run = loop.run_loop(FakeProvider(["Ready."]), "", "", [], render=lambda *_: "$999.99")
    assert run["error"]["code"] == "UNGROUNDED_NUMBER"
    assert not run["final_draft"]


def test_blocked_run_allows_only_an_explanation(monkeypatch):
    def blocked(*_):
        raise APIError("UNKNOWN_PARTNER", "Partner is unknown.")

    monkeypatch.setattr(loop, "invoke", blocked)
    call = ToolCall("get_capital_account", {})
    run = loop.run_loop(
        FakeProvider([call, "Explain."]),
        "",
        "",
        [call.name],
        render=lambda _, steps: steps[0]["result"]["error"]["message"],
    )
    assert run["approval_status"] == "blocked"
    assert run["error"]["code"] == "UNKNOWN_PARTNER"
    assert run["final_draft"] == "Partner is unknown."

    retry = loop.run_loop(FakeProvider([call, call]), "", "", [call.name])
    assert retry["error"]["code"] == "TOOL_NOT_ALLOWED"
