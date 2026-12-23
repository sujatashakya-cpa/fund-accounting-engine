"""Check both directions of the posting gate and each §8 control."""

import json
from dataclasses import asdict, replace
from datetime import date
from decimal import Decimal as D

import pytest

from engine.balances import balances, quarter_end
from engine.journal import closing_entries
from engine.ledger import replay
from engine.tieouts import PostingBlocked, run_tieouts

PENNY = D("0.01")
CLOSE = date(2025, 8, 4)


def test_all_events_checked_and_all_controls_exercised(fund, ledger, record_property):
    assert len(ledger.history) == len(fund.events) + 8 == 29
    assert set(ledger.checks) == {x.event.event_id for x in ledger.history}
    required = {f"TO-{i:02}" for i in range(1, 14)}
    passed = set()
    for entry in ledger.history:
        results = ledger.checks[entry.event.event_id]
        assert {r.check_id for r in results} == required
        assert all(r.status in {"PASS", "N/A"} for r in results)
        passed.update(r.check_id for r in results if r.status == "PASS")
        assert all(
            line.basis
            and line.lpa_ref
            and isinstance(line.amount, D)
            and isinstance(line.basis_value, D)
            for line in entry.lines
        )
        assert sum(x.amount for x in entry.lines) == entry.event.total_amount
    assert passed == required

    # Preserve the comparisons from this verified replay in the JUnit report.
    for results in ledger.checks.values():
        for result in results:
            if result.status == "PASS":
                record_property("tieout", json.dumps(asdict(result), default=str))


def test_to01_unbalanced_posting_is_atomic(fund, ledger):
    book = replay(fund, through=date(2025, 4, 1))
    call = ledger["CALL-002"]
    broken = replace(call, event=replace(call.event, total_amount=call.event.total_amount + PENNY))
    before = book.history
    with pytest.raises(PostingBlocked, match="TO-01") as caught:
        book.post(broken, reviewer="controller")
    assert caught.value.results[0].difference == -PENNY
    assert book.history == before
    book.post(call)
    with pytest.raises(ValueError, match="Duplicate"):
        book.post(call)


def test_to02_to03_percentages_and_unfunded(ledger, fund):
    balance = ledger.state_at(CLOSE)
    for p in balance.commitments:
        assert balance.unfunded[p] == (
            balance.commitments[p] - balance.contributions[p]
            + balance.fee_catch_up[p] + balance.recallable[p]
        )
    assert balance.recallable["LP01"] == D("2017241.38")
    assert balance.unfunded["LP01"] == D("42197035.90")
    bad = replace(
        balance,
        percentages={**balance.percentages, "LP02": D(0)},
        unfunded={**balance.unfunded, "LP09": -PENNY},
    )
    checks = run_tieouts(fund, ledger["CALL-001"], bad)
    assert {r.check_id for r in checks if r.status == "FAIL"} == {"TO-02", "TO-03"}


@pytest.mark.parametrize(
    "leg,expected", [("REB-001", "TO-04"), ("LIP-001", "TO-05"), ("EQ-001", "TO-05")]
)
def test_to04_to05_failed_close_rolls_back_every_leg(fund, leg, expected):
    book = replay(fund, through=date(2025, 8, 3))
    events = [e for e in fund.events if e.effective_date == CLOSE]
    entries = list(closing_entries(fund, events, book.history))
    idx = next(i for i, x in enumerate(entries) if x.event.event_id == leg)
    lines = list(entries[idx].lines)
    lines[0] = replace(lines[0], amount=lines[0].amount + PENNY)
    if leg == "REB-001":  # retain the GL total and isolate a one-cent partner error
        lines[1] = replace(lines[1], amount=lines[1].amount - PENNY)
    entries[idx] = replace(entries[idx], lines=tuple(lines))
    with pytest.raises(PostingBlocked, match=expected):
        book.post(*entries)
    assert sum(book.state_at(CLOSE).commitments.values()) == D(225_000_000)
    assert "CL2" not in book.checks


def test_to06_fee_gl_and_excess_offset(ledger, fund):
    book = replay(fund, through=date(2025, 10, 31))
    credit = ledger["OFS-001"]
    # Keep the event total but try crediting all $100k against LP09's $31,250.
    bad = replace(credit, lines=(replace(credit.lines[0], partner_id="LP09", amount=D(-100_000)),))
    with pytest.raises(PostingBlocked, match="TO-06"):
        book.post(bad)
    fee = ledger["FEE-2026Q1"]
    with pytest.raises(PostingBlocked, match="TO-06"):
        book.post(replace(fee, lines=fee.lines[1:]))


def test_to07_tier_mismatch_even_if_event_total_matches(ledger, fund):
    book = replay(fund, through=date(2026, 9, 29))
    dist = ledger["DIST-001"]
    splits = dict(dist.waterfalls)
    (tier,) = splits["LP03"].tiers
    splits["LP03"] = replace(splits["LP03"], tiers=(replace(tier, gp=PENNY),))
    with pytest.raises(PostingBlocked, match="TO-07"):
        book.post(replace(dist, waterfalls=tuple(splits.items())))


def test_nav_roll_forward_and_carry(ledger):
    snapshots = [x for x in ledger.history if x.accounts]
    assert [sum(a.closing for a in x.accounts) for x in snapshots] == [
        21_500_000,
        39_000_000,
        39_000_000,
        74_200_000,
        92_700_000,
        105_200_000,
        97_700_000,
        95_700_000,
    ]
    assert sum(a.accrued_carry for a in snapshots[3].accounts) == D("0.00")
    for snapshot in snapshots:
        for account in snapshot.accounts:
            if account.partner_id in {"GP", "LP10"}:
                assert account.fee_alloc == 0
            assert account.rolled == account.closing
    # At the September close the new LP bears its share of inception-to-date expenses.
    lp11 = next(a for a in snapshots[2].accounts if a.partner_id == "LP11")
    assert lp11.expense_alloc == D("129310.34")
    assert lp11.fee_alloc == D("410102.74")


@pytest.mark.parametrize(
    "field,check", [("closing", "TO-08"), ("income_alloc", "TO-09"), ("accrued_carry", "TO-10")]
)
def test_to08_to10_capital_breaks_block_quarter_end(ledger, fund, field, check):
    book = replay(fund, through=date(2025, 12, 30))
    snapshot = ledger["NAV-2025-12-31"]
    gp, *others = snapshot.accounts
    broken = replace(gp, **{field: getattr(gp, field) + PENNY})
    with pytest.raises(PostingBlocked, match=check):
        book.post(replace(snapshot, accounts=(broken, *others)))


def test_to11_org_cap_excess_reduces_fee_with_sign_off(fund, ledger):
    book = replay(fund, through=date(2025, 4, 1))
    event = replace(ledger["CALL-002"].event, org_expenses=D(200_000), total_amount=D(18_200_000))
    with pytest.raises(PostingBlocked, match="TO-11 WARN"):
        book.record(event)
    book.record(event, reviewer="controller")
    assert book.reviews[event.event_id] == "controller"
    assert balances(book.history).org_expenses == fund.terms.org_expense_cap
    assert balances(book.history).offset_carryforward == D(50_000)
    book.record(ledger["FEE-2025Q3"].event)
    assert balances(book.history).offset_carryforward == 0
    assert book["FEE-2025Q3-CREDIT"].event.total_amount == D(-50_000)


def test_to12_company_concentration_and_post_period_call(fund, ledger):
    book = replay(fund)
    for day, amount in [(date(2027, 1, 1), D(44_000_000)), (date(2031, 1, 1), D(500_000))]:
        event = replace(
            ledger["CALL-003"].event,
            event_id="NEW",
            event_date=day,
            due_date=day,
            investments=amount,
            fund_expenses=D(0),
            total_amount=amount,
        )
        with pytest.raises(PostingBlocked, match="TO-12 WARN"):
            book.record(event)


def test_to13_blocks_omitted_fee_catch_up_even_with_reviewer(fund):
    book = replay(fund, through=date(2026, 12, 30))
    history = book.history
    without_fees = [x for x in history if x.event.event_id != "FCU-001"]
    broken = quarter_end(fund, date(2026, 12, 31), without_fees)
    assert sum(a.closing for a in broken.accounts) == D("95700000.00")
    # Even if the fee balance and waterfall both omit the catch-up, the
    # original signed cash lines expose the discrepancy independently of TO-10.
    checks = run_tieouts(fund, broken, balances(without_fees), history=history)
    assert {r.check_id for r in checks if r.status == "FAIL"} == {"TO-13"}
    with pytest.raises(PostingBlocked, match="TO-13 FAIL") as caught:
        book.post(broken, reviewer="controller")
    assert any("LP11" in r.detail for r in caught.value.results if r.check_id == "TO-13")
    assert book.history == history


@pytest.mark.parametrize("carry,status", [("0.25", "PASS"), ("0.26", "FAIL")])
def test_to13_cent_per_million_boundary(ledger, carry, status):
    valuation = ledger.history[-1]
    splits = dict(valuation.waterfalls)
    (tier,) = splits["LP11"].tiers  # $25 million commitment
    adjusted = replace(tier, gp=D(carry), lp=tier.lp - D(carry))
    splits["LP11"] = replace(splits["LP11"], tiers=(adjusted,))
    posting = replace(valuation, waterfalls=tuple(splits.items()))
    state = ledger.state_at(valuation.event.effective_date)
    checks = run_tieouts(ledger.fund, posting, state, history=ledger.history[:-1])
    assert next(r.status for r in checks if r.check_id == "TO-13") == status
