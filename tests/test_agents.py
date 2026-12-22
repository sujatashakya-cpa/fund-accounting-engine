"""Exercise review drafts as a reader would, including rendered dollar totals."""

import json
import re
from decimal import Decimal

import pytest

from agents import run_demo, workflows
from agents.llm import FakeProvider, ToolCall
from agents.loop import validate_numbers
from api import service


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "fake")


def results(run):
    return [step["result"] for step in run["steps"] if "result" in step]


@pytest.fixture
def demo(tmp_path):
    before = service.audit_log()
    run_demo.main(tmp_path)
    runs = {}
    for path in tmp_path.glob("*.json"):
        run = json.loads(path.read_text())
        runs[path.stem] = run
        assert run["approval_status"] == "pending" and not run["error"]
        assert run["instruction"] and run["system"] and run["final_draft"]
        validate_numbers(run["final_draft"], results(run))
        assert path.with_suffix(".md").read_text() == run_demo.markdown(run)
    assert service.audit_log() == before
    return runs


def test_every_scenario_runs_with_real_tool_results_and_exported_transcripts(demo):
    expected_tools = {
        "terms": ["get_fund_terms"],
        "capital_call": ["preview_capital_call", "run_tieouts"],
        "closing": ["preview_closing", "run_tieouts"],
        "tie_out": ["run_tieouts"],
        "lp_inquiry": ["get_capital_account", "explain"],
    }
    assert demo.keys() == expected_tools.keys()
    for name, calls in expected_tools.items():
        run = demo[name]
        assert [s["tool"] for s in run["steps"] if "tool" in s] == calls
        if calls[0].startswith("preview_"):
            preview, review = results(run)
            assert review["preview_id"] == preview["preview_id"]
            assert review["tieouts"] == preview["tieouts"]

    assert "No differences among the supported values" in demo["terms"]["final_draft"]
    report = demo["tie_out"]["final_draft"]
    assert "TO-11" in report and "WARN" in report and "cap" in report
    inquiry = demo["lp_inquiry"]
    statement, traced = results(inquiry)
    assert traced["line_id"] in {l["line_id"] for l in statement["lines"]}
    for term in ("LP01", "Q4 2025", "294,956.15", "312,500.00", "17,543.85", "0.01", "§5.2"):
        assert term in inquiry["final_draft"]


def dollars(text):
    return [Decimal(m.replace(",", "")) for m in re.findall(r"\$([\d,]+\.\d\d)", text)]


def test_call_notices_match_each_lp_purpose_due_date_and_post_call_balance(demo):
    run = demo["capital_call"]
    preview, _ = results(run)
    notices = run["final_draft"].split("### ")[1:]
    assert len(notices) == len(preview["by_partner"])
    assert run["final_draft"].count("### Capital call · LP") == 13
    total = Decimal(0)
    for notice in notices:
        partner = "GP" if notice.startswith("Internal GP") else notice.splitlines()[0].split()[-1]
        row = preview["by_partner"][partner]
        amount, *purposes, unfunded = dollars(notice)
        assert amount == Decimal(row["amount"]) == sum(purposes)
        assert purposes == list(map(Decimal, row["by_purpose"].values()))
        assert unfunded == Decimal(row["unfunded_after"])
        assert preview["due_date"] in notice and "Wire instructions" in notice
        total += amount
    assert total == Decimal(preview["total"]) == 23_200_000


def test_closing_notices_reconcile_all_settlement_legs_and_lp02_is_combined(demo):
    run = demo["closing"]
    preview, _ = results(run)
    notices = run["final_draft"].split("### Closing · ")[1:]
    assert len(notices) == len(preview["by_partner"])
    assert sum(n.startswith("LP02") for n in notices) == 1
    total = Decimal(0)
    for notice in notices:
        partner = notice.splitlines()[0]
        row = preview["by_partner"][partner]
        *components, net = dollars(notice)
        if partner == "LP02":
            assert components == list(
                map(Decimal, ["698275.86", "16452.53", "82020.55", "1412068.96", "33270.67"])
            )
            assert net == Decimal("648590.69")
        if "Net payment due" in notice:
            net = -net
        assert net == Decimal(row["net_receipt"])
        total += net
    # Equalization and interest cancel. The fee catch-up leaves the partnership.
    assert -total == Decimal(preview["totals"]["FEE"])


def test_scripted_model_inventing_an_amount_fails_with_no_draft():
    provider = FakeProvider(
        [ToolCall("get_fund_terms", {"fund_id": "FUND-I"}), "Propose a cap of $987,654,321.12."]
    )
    run = workflows.extract_terms(provider=provider)
    assert run["approval_status"] == "failed"
    assert run["error"]["code"] == "UNGROUNDED_NUMBER"
    assert not run["final_draft"] and "987,654,321.12" in run["steps"][-1]["reply"]


def test_model_cannot_assign_a_real_amount_to_the_wrong_partner():
    script = [
        workflows._call_request(run_demo.CALL),
        workflows._review,
        "LP01 owes $3,200,000.00.",
    ]
    run = workflows.capital_call(run_demo.CALL, FakeProvider(script))
    assert run["error"]["code"] == "INVALID_DRAFT" and not run["final_draft"]


def test_overcall_returns_plain_english_instead_of_notices():
    run = workflows.capital_call("Call 500M on 2026-03-02 for investments")
    assert run["approval_status"] == "blocked"
    assert run["error"]["code"] == "OVER_UNFUNDED"
    assert "unfunded commitment" in run["final_draft"]
    assert "Wire instructions" not in run["final_draft"]
    validate_numbers(run["final_draft"], results(run))


def test_failed_tieouts_suppress_notices_and_identify_the_break():
    run = workflows.capital_call(run_demo.CALL.replace("23.2M", "24M"))
    assert run["approval_status"] == "blocked" and run["error"]["code"] == "TIEOUT_FAILED"
    assert "Wire instructions" not in run["final_draft"]
    report = workflows.tie_out(results(run)[0])
    assert report["approval_status"] == "blocked"
    assert "TO-01" in report["final_draft"] and "missing or repeated" in report["final_draft"]


def test_cannot_explain_another_partners_line_or_check_a_different_preview():
    query = {"partner_id": "LP01", "as_of": "2025-12-31"}
    other = service.get_capital_account("LP02", query["as_of"])["lines"][0]
    model = FakeProvider(
        [ToolCall("get_capital_account", query), ToolCall("explain", {"line_id": other["line_id"]})]
    )
    inquiry = workflows.lp_inquiry(**query, question=run_demo.QUESTION, provider=model)
    assert inquiry["error"]["code"] == "INVALID_CALL"
    script = [
        workflows._call_request(run_demo.CALL),
        ToolCall("run_tieouts", {"fund_id": "FUND-I", "as_of": "2026-03-02"}),
    ]
    run = workflows.capital_call(run_demo.CALL, FakeProvider(script))
    assert run["error"]["code"] == "INVALID_CALL"


def test_provider_can_expand_units_but_cannot_change_instruction_amounts():
    args = {
        "fund_id": "FUND-I",
        "call_date": "2026-02-16",
        "due_date": "2026-03-02",
        "amounts_by_purpose": {
            "INV02-B": 8000000,
            "INV06-S": 14000000,
            "fund_expenses": 1200000,
            "total": "23200000.00",
        },
    }

    def run(request):
        provider = FakeProvider(
            [ToolCall("preview_capital_call", request), workflows._review, "DRAFT_CALL"]
        )
        return workflows.capital_call(run_demo.CALL, provider)

    assert run(args)["approval_status"] == "pending"
    changed = {**args["amounts_by_purpose"], "fund_expenses": 1}
    assert run({**args, "amounts_by_purpose": changed})["error"]["code"] == "INVALID_CALL"
