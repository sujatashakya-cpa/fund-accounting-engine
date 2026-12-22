"""C1–C4 boundary cases beyond the worked examples in §9."""

from dataclasses import replace
from datetime import date
from decimal import Decimal as D

import pytest

from engine.calcs import (
    capital_call,
    fee_offset,
    gross_fees,
    management_fee,
    net_invested_capital,
    subsequent_close,
)
from engine.models import Valuation
from engine.money import money


def test_half_cents_round_away_from_zero():
    assert money(D("1.005")) == D("1.01")
    assert money(D("-1.005")) == D("-1.01")
    with pytest.raises(TypeError):
        money(float("1.005"))


def test_call_reconciles_both_purpose_and_partner_totals(fund):
    event = replace(
        next(e for e in fund.events if e.event_type == "CALL"),
        org_expenses=D("0.01"),
        fund_expenses=D("0.02"),
        investments=D("1.02"),
        total_amount=D("1.05"),
    )
    commitments = dict.fromkeys(("LP02", "LP03", "LP04", "LP05"), D(1))
    commitments["LP01"] = D(2)
    posting = capital_call(event, commitments, commitments)
    # Four $0.175 lines round up. The largest partner absorbs both extra cents.
    assert posting.amount_for("LP01") == D("0.33")
    assert all(posting.amount_for(p) == D("0.18") for p in commitments if p != "LP01")
    assert all(line.amount >= 0 for line in posting.lines)
    for component, expected in (
        ("org_expense", event.org_expenses),
        ("fund_expense", event.fund_expenses),
        ("investment", event.investments),
    ):
        assert sum(line.amount for line in posting.lines if line.component == component) == expected


def test_commitment_rate_is_a_term(fund):
    revised = replace(fund.terms, fee_rate_commitment_period=D("0.02"))
    assert management_fee(revised, D(50_000_000), date(2025, 4, 1)) == D("250000.00")


def test_fee_straddling_fifth_anniversary(fund):
    # 33 days at 2.5% on commitment, then 57 days at 2% on the partner's NIC.
    fee = management_fee(fund.terms, D(50_000_000), date(2030, 1, 1), nic_share=D(2_000_000))
    assert fee == D("119260.27")


def test_post_period_fee_uses_opening_marks_and_excludes_realizations(fund):
    held = replace(fund.investments["INV01-A"], cost=D(29_000_000))
    sold = fund.investments["INV04-S"]
    fund = replace(
        fund,
        investments={held.investment_id: held, sold.investment_id: sold},
        valuations=(
            Valuation(held.investment_id, date(2030, 3, 31), D(11_600_000), "40% of cost"),
            Valuation(held.investment_id, date(2030, 6, 30), D(14_500_000), "50% of cost"),
        ),
    )
    for quarter, basis, fee in (
        (date(2030, 4, 1), D(11_600_000), D(10_000)),
        (date(2030, 7, 1), D(29_000_000), D(25_000)),
    ):
        assert net_invested_capital(fund, quarter) == basis
        fees = gross_fees(fund, quarter, fund.commitments_at(quarter))
        assert fees["LP01"] == fee
        assert "GP" not in fees and "LP10" not in fees


def test_excess_offset_is_carried_forward_without_applying_the_rate_twice(fund):
    terms = replace(fund.terms, fee_offset_pct=D("0.50"))
    gross = {"LP01": D(60), "LP02": D(40)}
    commitments = {"LP01": D(500), "LP02": D(250)}
    first = fee_offset(terms, gross, D(250), commitments)
    assert first.applied == gross
    assert first.carryforward == D(25)
    second = fee_offset(terms, gross, D(0), commitments, carryforward=first.carryforward)
    assert second.applied == {"LP01": D(15), "LP02": D(10)}
    assert second.carryforward == 0


def test_affiliated_partner_increase_equalizes_without_fee_catch_up(fund):
    closing = fund.closings[1]
    commitments = tuple(
        replace(c, partner_id="LP10")
        if c.closing_id == closing.closing_id and c.partner_id == "LP02"
        else c
        for c in fund.commitments
    )
    cash = subsequent_close(replace(fund, commitments=commitments), closing, fund.events)["LP10"]
    assert cash.equalization.keys() == cash.interest.keys() == {"CALL-001", "CALL-002"}
    assert cash.rebalance > 0
    assert not cash.catch_up
