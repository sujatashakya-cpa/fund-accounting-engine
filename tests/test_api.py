"""Compare service responses with independent engine calls and a fresh replay."""

import json
from dataclasses import asdict, fields, replace
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from api import service
from api.errors import APIError
from engine.calcs import capital_call, subsequent_close, unrealized_loss_test
from engine.journal import distribution_entry
from engine.ledger import replay
from engine.money import ZERO

FUND = "FUND-I"
REVIEWER = "Demo Reviewer"
NOTICE = date(2027, 2, 1)
DUE = date(2027, 2, 15)


def wire(value):
    """Compare complete engine records without ever converting a decimal to a float."""

    def encode(item):
        if isinstance(item, Decimal):
            return format(item, "f")
        if isinstance(item, date):
            return item.isoformat()
        return asdict(item)

    return json.loads(json.dumps(value, default=encode))


def assert_lines(rows, lines):
    assert len({row["line_id"] for row in rows}) == len(rows)
    for row, expected in zip(rows, lines, strict=True):
        assert {key: row[key] for key in asdict(expected)} == wire(expected)


def assert_error(code, function, *args):
    with pytest.raises(APIError) as exc:
        function(*args)
    assert exc.value.code == code
    assert exc.value.message


@pytest.fixture
def isolated_store(monkeypatch):
    monkeypatch.setattr(service, "_store", service.Store())


def test_fund_terms_and_references(fund):
    response = service.get_fund_terms(FUND)
    assert response["parameters"] == {
        f.name: {
            "value": wire(getattr(fund.terms, f.name)),
            "lpa_ref": fund.terms.references[f.name],
        }
        for f in fields(fund.terms)
        if f.name != "references"
    }
    assert response["final_closing_deadline"] == fund.terms.final_closing_deadline.isoformat()


@pytest.mark.parametrize("day", [date(2025, 8, 3), date(2025, 8, 4)])
def test_partners_and_controls_as_of_close(fund, ledger, day):
    state = ledger.state_at(day)
    assert service.list_partners(FUND, day)["partners"] == wire(
        [
            {
                **asdict(fund.partners[p]),
                "commitment": amount,
                "percentage": state.percentages[p],
                "unfunded": state.unfunded[p],
            }
            for p, amount in state.commitments.items()
        ]
    )
    assert service.run_tieouts(FUND, day)["tieouts"] == wire(
        [
            {**asdict(check), "difference": check.difference}
            for entry in ledger.history
            if entry.event.effective_date <= day
            for check in ledger.checks[entry.event.event_id]
        ]
    )


def test_call_matches_engine_including_investment_split_and_unfunded(fund, ledger):
    purposes = {
        "INV02-B": 8_000_000,
        "INV06-S": 14_000_000,
        "fund_expenses": 1_200_000,
        "total": 23_200_000,
    }
    preview = service.preview_capital_call(FUND, "2026-02-16", "2026-03-02", purposes)
    event = ledger["CALL-004"].event
    before = ledger.state_at(event.event_date)
    after = ledger.state_at(event.due_date)
    expected = capital_call(event, before.commitments, before.unfunded)
    assert_lines(preview["lines"], expected.lines)
    assert preview["total"] == wire(event.total_amount)
    assert preview["tieouts"] == wire(
        [
            {**asdict(check), "difference": check.difference}
            for check in ledger.checks[event.event_id]
        ]
    )
    rows = preview["by_partner"]
    assert rows.keys() == after.commitments.keys()
    for partner, row in rows.items():
        assert sum(map(Decimal, row["by_purpose"].values())) == expected.amount_for(partner)
        assert row["amount"] == wire(expected.amount_for(partner))
        assert row["unfunded_after"] == wire(after.unfunded[partner])
    for key in ["INV02-B", "INV06-S"]:
        inv = fund.investments[key]
        purpose = f"{inv.company} ({inv.instrument})"
        assert sum(Decimal(row["by_purpose"][purpose]) for row in rows.values()) == inv.cost


def test_closing_settlement_includes_both_sides_of_an_increase(fund, ledger):
    close = fund.closings[1]
    increases = {
        c.partner_id: c.amount for c in fund.commitments if c.closing_id == close.closing_id
    }
    preview = service.preview_closing(FUND, close.closing_date, increases)
    settlement = [e for e in ledger.history if e.event.effective_date == close.closing_date]
    assert_lines(preview["lines"], (line for entry in settlement for line in entry.lines))
    cash = subsequent_close(fund, close, fund.events)
    assert preview["by_partner"] == wire(
        {
            p: {
                "equalization": sum(flow.equalization.values(), ZERO),
                "late_interest": sum(flow.interest.values(), ZERO),
                "fee_catch_up": sum(flow.catch_up.values(), ZERO),
                "rebalance": flow.rebalance,
                "interest_received": flow.interest_received,
                "net_receipt": flow.net_receipt,
                "net_cash": abs(flow.net_receipt),
                "direction": "Net payment due" if flow.net_receipt < ZERO else "Net receipt",
            }
            for p, flow in cash.items()
        }
    )
    line = next(row for row in preview["lines"] if row["component"] == "late_interest")
    trace = service.explain(line["line_id"])
    assert trace["amount"] == wire(cash[line["partner_id"]].interest[line["source_id"]])
    assert trace["inputs"]["annual_rate"] == wire(fund.terms.late_closing_interest_rate)


def test_distribution_with_carry_matches_tiers_and_loss_test(fund, ledger):
    # Preview a larger sale before the workbook distribution to exercise all tiers.
    day, amount = date(2026, 9, 29), Decimal("500000000.00")
    source = ledger["DIST-001"].event
    preview = service.preview_distribution(FUND, day, amount, source.investment_id)
    state = ledger.state_at(day)
    event = replace(
        source,
        event_id=preview["event_ids"][0],
        event_date=day,
        due_date=None,
        other=amount,
        total_amount=amount,
    )
    entry = distribution_entry(fund, event, state)
    assert_lines(preview["lines"], entry.lines)
    assert preview["by_partner"].keys() == dict(entry.waterfalls).keys()
    for p, split in entry.waterfalls:
        row = preview["by_partner"][p]
        assert row["tiers"] == wire(split.tiers)
        assert row["cash"] == wire(entry.amount_for(p))
        assert row["lp"] == wire(split.lp)
        assert row["gp"] == wire(split.gp)
    carry = sum(flow.gp for _, flow in entry.waterfalls)
    assert carry > 0 and preview["carry"] == wire(carry)
    holdings = fund.holdings_at(day).values()
    cost = sum(c for c, _ in holdings)
    value = sum(v for _, v in holdings)
    loss = unrealized_loss_test(fund.terms, cost, value, carry)
    assert preview["unrealized_loss_test"] == wire(
        {
            **asdict(loss),
            "remaining_cost": cost,
            "fair_value": value,
            "prior_holdback": state.prior_holdback,
            "carry_before": carry,
        }
    )


def test_statement_and_explanation_match_posted_fee(ledger):
    day, p = date(2025, 12, 31), "LP01"
    statement = service.get_capital_account(p, day)
    state = ledger.state_at(day)
    for key in ("unfunded", "contributions", "net_contributions", "fees", "cash_distributed"):
        assert statement[key] == wire(getattr(state, key)[p])
    entries = [e for e in ledger.history if e.event.effective_date <= day]
    assert statement["roll_forward"] == wire(
        [
            {**asdict(a), "rolled": a.rolled}
            for e in entries
            for a in e.accounts
            if a.partner_id == p
        ]
    )
    assert_lines(statement["lines"], (x for e in entries for x in e.lines if x.partner_id == p))
    credit = next(row for row in statement["lines"] if row["component"] == "fee_offset")
    trace = service.explain(credit["line_id"])
    assert trace["formula"] and trace["rounding"] and trace["lpa_ref"] == credit["lpa_ref"]
    assert trace["fee"]["net"] == wire(
        ledger["FEE-2025Q4"].amount_for(p) + ledger["OFS-001"].amount_for(p)
    )


def test_no_post_without_preview_and_named_approver_or_with_failed_check(isolated_store):
    assert_error("NOT_PREVIEWED", service.post_event, "missing", REVIEWER)
    valid = service.preview_capital_call(FUND, NOTICE, DUE, {"investments": 1000})
    for missing in (None, "", "   ", "agent"):
        assert_error("APPROVER_REQUIRED", service.post_event, valid["preview_id"], missing)
    bad = service.preview_capital_call(FUND, NOTICE, DUE, {"investments": 1000, "total": "1000.01"})
    checks = service.run_tieouts(FUND, DUE, bad["preview_id"])["tieouts"]
    assert [c["check_id"] for c in checks if c["status"] == "FAIL"] == ["TO-01"]
    bad["tieouts"].clear()  # Editing the client copy must never bypass posting controls.
    assert_error("TIEOUT_FAILED", service.post_event, bad["preview_id"], REVIEWER)
    assert service.audit_log() == []


def test_post_once_matches_replay_and_invalidates_other_previews(isolated_store, fund, ledger):
    before = service.get_capital_account("LP01", DUE)
    preview = service.preview_capital_call(FUND, NOTICE, DUE, {"fund_expenses": "1000.25"})
    other = service.preview_capital_call(FUND, NOTICE, DUE, {"investments": 2000})
    assert service.get_capital_account("LP01", DUE) == before
    preview["lines"][0]["amount"] = "999999.99"
    receipt = service.post_event(preview["preview_id"], REVIEWER)
    assert receipt["status"] == "posted" and receipt["approver"] == REVIEWER
    assert receipt["event_ids"] == preview["event_ids"]
    assert datetime.fromisoformat(receipt["timestamp"]).tzinfo == UTC
    assert service.audit_log() == [receipt]
    receipt["approver"] = "Changed"
    assert service.audit_log()[0]["approver"] == REVIEWER
    assert_error("ALREADY_POSTED", service.post_event, preview["preview_id"], REVIEWER)
    assert_error("STALE_PREVIEW", service.post_event, other["preview_id"], REVIEWER)
    assert len(service.audit_log()) == 1

    amount = Decimal("1000.25")
    event = replace(
        ledger["CALL-004"].event,
        event_id=preview["event_ids"][0],
        event_date=NOTICE,
        due_date=DUE,
        investments=ZERO,
        fund_expenses=amount,
        total_amount=amount,
    )
    expected = replay(replace(fund, events=(*fund.events, event)), reviewer=REVIEWER).state_at(DUE)
    for row in service.list_partners(FUND, DUE)["partners"]:
        assert row["unfunded"] == wire(expected.unfunded[row["partner_id"]])


def test_typed_errors_for_unknown_data_invalid_amounts_and_overcalls():
    assert_error("UNKNOWN_FUND", service.get_fund_terms, "other")
    assert_error("UNKNOWN_PARTNER", service.get_capital_account, "LP11", "2025-08-03")
    assert_error("UNKNOWN_LINE", service.explain, "not-a-line")
    assert_error("UNKNOWN_INVESTMENT", service.preview_distribution, FUND, DUE, 1000, "other")
    assert_error(
        "INVALID_AMOUNT", service.preview_capital_call, FUND, NOTICE, DUE, {"investments": "1.234"}
    )
    assert_error(
        "OVER_UNFUNDED",
        service.preview_capital_call,
        FUND,
        NOTICE,
        DUE,
        {"investments": 300_000_000},
    )


def test_replay_retains_reviewers_and_cannot_rewrite_approved_notices(isolated_store):
    def preview(day):
        return service.preview_capital_call(FUND, NOTICE, day, {"fund_expenses": 1000})

    first = preview(DUE)
    service.post_event(first["preview_id"], "Demo Reviewer A")
    earlier = preview("2027-02-12")
    assert_error("STALE_PREVIEW", service.post_event, earlier["preview_id"], "Demo Reviewer B")
    second = preview("2027-02-16")
    service.post_event(second["preview_id"], "Demo Reviewer B")
    assert service._store.book.reviews == {
        first["event_ids"][0]: "Demo Reviewer A",
        second["event_ids"][0]: "Demo Reviewer B",
    }
    assert len(service.audit_log()) == 2


def test_check_registered_purchase_split_and_trace_each_investment(isolated_store):
    args = (FUND, "2026-02-16", "2026-03-02")
    assert_error(
        "INVALID_PURPOSE",
        service.preview_capital_call,
        *args,
        {"INV02-B": 22000000, "fund_expenses": 1200000},
    )
    preview = service.preview_capital_call(
        *args, {"INV02-B": 8000000, "INV06-S": 14000000, "fund_expenses": 1200000}
    )
    line = next(
        row
        for row in preview["lines"]
        if row["component"] == "investment" and row["partner_id"] == "LP01"
    )
    expected = preview["by_partner"]["LP01"]["by_purpose"]
    assert service.explain(line["line_id"])["by_purpose"] == expected
    service.post_event(preview["preview_id"], REVIEWER)
    statement = service.get_capital_account("LP01", "2026-03-02")
    line = next(
        row
        for row in statement["lines"]
        if row["event_id"] == "CALL-004" and row["component"] == "investment"
    )
    assert service.explain(line["line_id"])["by_purpose"] == expected


def test_atomic_close_distribution_and_reviewed_warning(isolated_store, fund, ledger):
    increases = {c.partner_id: c.amount for c in fund.commitments if c.closing_id == "CL2"}
    close = service.preview_closing(FUND, fund.terms.second_closing_date, increases)
    receipt = service.post_event(close["preview_id"], REVIEWER)
    assert receipt["event_ids"] == ["CL2", "EQ-001", "LI-001", "FCU-001", "REB-001", "LIP-001"]
    event = ledger["DIST-001"].event
    sale = service.preview_distribution(
        FUND, event.effective_date, event.other, event.investment_id
    )
    service.post_event(sale["preview_id"], REVIEWER)
    assert service._store.book.history == ledger.history
    warning = service.preview_capital_call(FUND, NOTICE, DUE, {"org_expenses": 200000})
    assert [r["check_id"] for r in warning["tieouts"] if r["status"] == "WARN"] == ["TO-11"]
    assert_error("APPROVER_REQUIRED", service.post_event, warning["preview_id"])
    assert service.post_event(warning["preview_id"], REVIEWER)["status"] == "posted"
    assert len(service.audit_log()) == 3
