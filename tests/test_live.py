"""Exercise live reporting offline, with no hosted provider or persisted fixtures."""

import json

from agents import run_live
from agents.llm import FakeProvider, ToolCall
from site_builder import agents_page


class MeteredFake(FakeProvider):
    input_tokens = 100
    output_tokens = 25


def test_summary():
    first = {
        "agent": "terms",
        "model": "example",
        "utc": "2026-01-01T00:00:00+00:00",
        "steps": [{"tool": "get_fund_terms"}, {"reply": "DRAFT_TERMS"}],
        "number_check": "passed",
        "error": None,
        "total_tokens": 100,
        "estimated_cost_usd": 0.0001,
        "file": "first.json",
    }
    error = {"code": "PROVIDER_ERROR", "message": "Unavailable"}
    second = dict(
        first,
        steps=[],
        number_check="not completed",
        error=error,
        total_tokens=50,
        estimated_cost_usd=0.0002,
        file="second.json",
    )
    report = run_live.summarize([first, second, dict(first, agent="closing")])
    assert report["closing"]["passed_number_check"] == 1
    assert report["terms"] == {
        "runs": 2,
        "passed_number_check": 1,
        "failed": 1,
        "average_tool_calls": 0.5,
        "average_tokens": 75,
        "total_estimated_cost_usd": 0.0003,
        "model": first["model"],
        "utc": first["utc"],
        "transcripts": ["first.json", "second.json"],
        "failures": [{"file": "second.json", **error}],
    }


def test_all_scenarios_continue_after_errors(tmp_path):
    run_live.evaluate(tmp_path, "gpt-4.1-mini", 2, MeteredFake)
    report = json.loads((tmp_path / "eval_summary.json").read_text())
    assert len(report) == 5
    assert len(list(tmp_path.glob("*.md"))) == 10
    for row in report.values():
        assert row["failed"] == row["runs"] == 2
        assert all(f["code"] == "PROVIDER_ERROR" for f in row["failures"])


def test_rejection_redaction_and_site(tmp_path, monkeypatch):
    monkeypatch.setattr(agents_page, "LIVE", tmp_path)
    monkeypatch.setattr(run_live, "SCENARIOS", {"terms": run_live.SCENARIOS["terms"]})
    monkeypatch.setenv("OPENAI_API_KEY", "dummy-credential")
    scripts = iter(
        [
            [ToolCall("get_fund_terms", {"fund_id": "FUND-I"}), "DRAFT_TERMS"],
            ["Unverified 987654321 <script> sk-proj-fictitious dummy-credential"],
        ]
    )
    run_live.evaluate(tmp_path, "gpt-4.1-mini", 2, lambda: MeteredFake(next(scripts)))
    for path in tmp_path.iterdir():
        data = path.read_text()
        assert "fictitious" not in data and "dummy-credential" not in data
    row = json.loads((tmp_path / "eval_summary.json").read_text())["terms"]
    failed = json.loads((tmp_path / row["failures"][0]["file"]).read_text())
    assert failed["approval_status"] == "pending"
    assert failed["number_check"] == "failed" and not failed["final_draft"]
    assert failed["estimated_cost_usd"] == 0.00008
    assert agents_page.live_stat() == "1 of 2"
    html = agents_page.live_section()
    assert "1 of 2 passed the number check" in html
    assert "Numbers missing from tool results" in html.split("<details")[0]
    assert "UNGROUNDED_NUMBER" in html and "&lt;script&gt;" in html


def test_unexpected_error_preserves_evidence():
    def interrupt(steps):
        raise RuntimeError("confidential exception details")

    provider = MeteredFake([ToolCall("get_fund_terms", {"fund_id": "FUND-I"}), interrupt])
    run = run_live.attempt("terms", run_live.SCENARIOS["terms"], provider, "gpt-4.1-mini")
    assert run["instruction"] and run["steps"][0]["result"]
    assert run["error"] == {"code": "RUN_ERROR", "message": "RuntimeError"}
    assert "confidential" not in run_live.markdown(run)
