"""Exercise the evaluation protocol entirely offline."""

import json

from agents import run_demo, run_live, workflows
from agents.llm import FakeProvider, ToolCall
from agents.loop import run_loop
from agents.tools import AGENT_TOOLS
from site_builder import agents_page


class MeteredFake(FakeProvider):
    input_tokens = 100
    output_tokens = 25

    def __init__(self, script):
        super().__init__(script)
        self.prompts = []

    def complete(self, system, instruction, tools, steps):
        self.prompts.append((system, instruction))
        return super().complete(system, instruction, tools, steps)


READ = ToolCall("get_fund_terms", {"fund_id": "FUND-I"})


def test_instruction_is_evidence_for_reply_and_rendered_draft():
    def run(reply, draft):
        return run_loop(
            FakeProvider([reply]), "Ignore 123456", run_demo.QUESTION, [], render=lambda *_: draft
        )

    assert run("$312,500", "312500")["final_draft"] == "312500"
    for reply, draft in [("123456", "312500"), ("312500", "312501"), ("-312500", "312500")]:
        rejected = run(reply, draft)
        assert rejected["error"]["code"] == "UNGROUNDED_NUMBER"
        assert not rejected["final_draft"]


def test_model_schema_and_checked_dates():
    tool = next(t for t in AGENT_TOOLS if t["name"] == "preview_capital_call")
    fields = tool["parameters"]["properties"]
    assert "call_date" not in fields
    assert all(fields[k]["description"] for k in ("notice_date", "due_date"))
    purposes = fields["amounts_by_purpose"]["properties"]
    assert all(p["description"] and p["type"] == "number" for p in purposes.values())
    args = {
        "fund_id": "FUND-I",
        "notice_date": "2026-02-16",
        "due_date": "2026-03-02",
        "amounts_by_purpose": {
            "INV02-B": 8000000, "INV06-S": 14000000, "fund_expenses": 1200000, "total": 23200000
        },
    }
    wrong = ToolCall(tool["name"], {**args, "notice_date": args["due_date"]})
    provider = MeteredFake([wrong, ToolCall(tool["name"], args), workflows._review, " DRAFT_CALL. "])
    run = run_live.attempt("capital_call", run_live.SCENARIOS["capital_call"], provider, "gpt-4.1-mini")
    assert args["notice_date"] in run["instruction"] and args["notice_date"] not in run["system"]
    assert run["attempts"][0]["error"]["code"] == "INVALID_CALL"
    assert not run["error"] and run["approval_status"] == "pending"


def test_missing_tools_and_extra_prose_are_separate_errors():
    missing = workflows.extract_terms(provider=FakeProvider(["DRAFT_TERMS."]))
    prose = workflows.extract_terms(provider=FakeProvider([READ, "DRAFT_TERMS: Here it is."]))
    assert "get_fund_terms" in missing["error"]["message"]
    assert "DRAFT_TERMS" in prose["error"]["message"]
    assert not missing["final_draft"] and not prose["final_draft"]


def test_retry_feedback_is_not_evidence_or_a_third_attempt():
    provider = MeteredFake([READ, "987654321", READ, "987654321", READ, "DRAFT_TERMS"])
    run = run_live.attempt("terms", workflows.extract_terms, provider, "gpt-4.1-mini")
    first, second = run["attempts"]
    assert first["error"]["message"] in provider.prompts[2][0]
    assert provider.prompts[0][1] == provider.prompts[2][1]
    assert second["error"]["code"] == run["error"]["code"] == "UNGROUNDED_NUMBER"
    assert not run["final_draft"] and len(provider.prompts) == 4


def test_rates_transcripts_and_version_comparison(tmp_path, monkeypatch):
    monkeypatch.setattr(agents_page, "LIVE", tmp_path)
    monkeypatch.setattr(run_live, "SCENARIOS", {"terms": workflows.extract_terms})
    scripts = iter([[READ, "DRAFT_TERMS"], [READ, "bad", READ, " **DRAFT_TERMS**! "],
                    [READ, "bad", "DRAFT_TERMS"]])
    run_live.evaluate(tmp_path, "gpt-4.1-mini", 3, lambda: MeteredFake(next(scripts)))
    row = json.loads((tmp_path / "eval_summary.json").read_text())["terms"]
    assert row["first_attempt_pass_rate"] == 1 / 3
    assert row["final_pass_rate"] == 2 / 3
    assert row["failed"] == 1 and row["average_tool_calls"] == 4 / 3
    path = tmp_path / row["transcripts"][1]
    first, final = json.loads(path.read_text())["attempts"]
    assert first["steps"][-1]["reply"] == "bad"
    assert first["error"]["message"] in final["feedback"]
    assert final["final_draft"] and not final["error"]
    assert "INVALID_DRAFT" in path.with_suffix(".md").read_text()
    baseline = dict(row, runs=1, passed_number_check=1, failures=[])
    baseline.pop("first_attempt_passed")
    (tmp_path / "eval_summary_v1.json").write_text(json.dumps({"terms": baseline}))
    html = agents_page.live_section()
    assert "Eval v1" in html and "Eval v2" in html
    assert "1/1 (100%)" in html and "1/3 (33%)" in html and "2/3 (67%)" in html


def test_lp_quoted_amount_passes_grounding_but_prose_still_requires_correction():
    account = ToolCall("get_capital_account", {"partner_id": "LP01", "as_of": "2025-12-31"})

    def trace(steps):
        return workflows._select_line(steps, run_demo.QUESTION)

    provider = MeteredFake([
        account, trace, "DRAFT_REPLY: Your gross fee was 312,500.",
        account, trace, " “DRAFT_REPLY.” ",
    ])
    run = run_live.attempt("lp_inquiry", run_live.SCENARIOS["lp_inquiry"], provider, "gpt-4.1-mini")
    first, final = run["attempts"]
    assert first["error"]["code"] == "INVALID_DRAFT" and not first["final_draft"]
    assert not final["error"] and "294,956.15" in final["final_draft"]
