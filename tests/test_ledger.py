"""Event flow beyond the supplied journal, including timing and cumulative balances."""

from dataclasses import replace
from datetime import date
from decimal import Decimal as D

import pytest

from engine.calcs import WaterfallLedger, distribute
from engine.ledger import replay
from engine.models import Event
from engine.tieouts import PostingBlocked


def test_carryforward_applies_once_and_does_not_erase_the_receipt(fund):
    events = tuple(
        replace(e, management_fee=D(-2_000_000), total_amount=D(-2_000_000))
        if e.event_id == "OFS-001"
        else e
        for e in fund.events
    )
    book = replay(replace(fund, events=events))
    assert book["OFS-001"].event.management_fee == D(-2_000_000)
    assert book["OFS-001"].event.total_amount == D(-1_781_250)
    assert book.state_at(date(2025, 12, 31)).offset_carryforward == D(218_750)
    assert book["FEE-2026Q1-CREDIT"].event.total_amount == D(-218_750)
    assert book.state_at(date(2026, 1, 2)).offset_carryforward == 0
    assert "FEE-2026Q2-CREDIT" not in book.checks


def test_earlier_balances_do_not_include_later_notices(fund, ledger):
    for day in (date(2025, 2, 3), date(2025, 8, 3), date(2025, 8, 4), date(2026, 9, 30)):
        assert ledger.state_at(day) == replay(fund, through=day).state_at(day)
    assert sum(ledger.state_at(date(2025, 2, 2)).commitments.values()) == 0
    assert sum(ledger.state_at(date(2025, 1, 20)).net_contributions.values()) == 0


def test_duplicate_capital_account_cannot_substitute_for_equal_balance(fund, ledger):
    book = replay(fund, through=date(2025, 12, 30))
    snapshot = ledger["NAV-2025-12-31"]
    accounts = tuple(
        replace(a, partner_id="LP04") if a.partner_id == "LP03" else a for a in snapshot.accounts
    )
    with pytest.raises(PostingBlocked, match="TO-09"):
        book.post(replace(snapshot, accounts=accounts))


def test_designated_cost_recall_replenishes_and_draws_unfunded_once(fund, ledger):
    day = date(2026, 9, 30)
    book = replay(fund, through=date(2026, 9, 29))
    dist = ledger["DIST-001"].event
    before = book.state_at(day)
    with pytest.raises(ValueError, match="Ineligible cost"):
        book.record(dist, recallable_cost=D(2_500_001))
    book.record(dist, recallable_cost=D(2_500_000))
    now = book.state_at(day)
    assert sum(now.unfunded.values()) - sum(before.unfunded.values()) == D(2_500_000)
    amount = now.recallable["LP11"]
    assert amount > 0
    book.recall("RECALL-A", day, {"LP11": amount})
    after = book.state_at(day)
    assert after.unfunded["LP11"] == before.unfunded["LP11"]
    assert after.ledgers["LP11"].contributions == before.ledgers["LP11"].contributions + amount
    with pytest.raises(ValueError, match="Recall limit"):
        book.recall("RECALL-B", day, {"LP11": D("0.01")})


def test_gp_tax_advance_is_per_lp_and_consumed_by_next_payment(fund):
    book = replay(fund)
    day = date(2027, 1, 2)
    book.advance_tax("ADV-A", day, {"LP01": D(100)})
    with pytest.raises(ValueError, match="Duplicate tax advance"):
        book.advance_tax("ADV-B", day, {"LP01": D(100)})
    with pytest.raises(ValueError, match="window"):
        book.advance_tax("ADV-C", date(2027, 4, 1), {"LP02": D(100)})
    assert book["ADV-A"].amount_for("GP") == D(40)
    assert book.state_at(day).ledgers["LP01"].tax_advances == D(40)
    dist = Event(
        "DIST-B",
        day,
        None,
        "DISTRIBUTION",
        "Pooled proceeds",
        D(150_000_000),
        "6.3",
        "Percentage",
        other=D(150_000_000),
    )
    book.record(dist)
    results = dict(book["DIST-B"].waterfalls)
    assert results["LP01"].tax_advance_used == D(40)
    assert results["LP02"].tax_advance_used == 0
    assert results["LP10"].gp == results["GP"].gp == 0
    assert book.state_at(day).ledgers["LP01"].tax_advances == 0
    assert book["DIST-B"].amount_for("GP") == results["GP"].lp + sum(x.gp for x in results.values())
    assert set(book.clawbacks()) == set(fund.partners) - {"GP", "LP10"}


def test_distribution_uses_investment_weights_and_one_fund_wide_loss(fund):
    day = date(2025, 3, 31)
    marks = tuple(
        replace(v, fair_value=v.fair_value - D(10))
        if v.investment_id == "INV01-A" and v.as_of_date == day
        else v
        for v in fund.valuations
    )
    participants = {"LP01": D(1), "LP02": D(3)}
    ledgers = dict.fromkeys(participants, WaterfallLedger(D(100), D(200)))
    results = distribute(
        replace(fund, valuations=marks), day, D(400), ledgers, investment_weights=participants
    )
    assert results.keys() == participants.keys()
    assert results["LP01"].amount == D(100)
    assert results["LP02"].amount == D(300)
    assert sum(x.holdback for x in results.values()) == D(10)
    assert sum(x.gp for x in results.values()) == D(100)  # 25 + (25 + 60) less 10


def test_call_percentage_uses_notice_date_when_due_after_second_close(fund, ledger):
    book = replay(fund, through=date(2025, 8, 4))
    notice = replace(
        ledger["CALL-001"].event,
        event_id="CALL-X",
        event_date=date(2025, 7, 30),
        due_date=date(2025, 8, 20),
        investments=D(2_250_000),
        org_expenses=D(0),
        fund_expenses=D(0),
        total_amount=D(2_250_000),
    )
    book.record(notice)
    assert book["CALL-X"].amount_for("LP01") == D(500_000)
    assert book["CALL-X"].amount_for("LP11") == 0
    before = book.state_at(date(2025, 8, 19))
    assert book.state_at(notice.due_date).unfunded["LP01"] == before.unfunded["LP01"] - D(500_000)


def test_repricing_terms_keeps_original_gl_as_control(fund):
    changed = replace(fund, terms=replace(fund.terms, fee_rate_commitment_period=D("0.02")))
    with pytest.raises(PostingBlocked, match="FEE-2025Q1 TO-06"):
        replay(changed)
