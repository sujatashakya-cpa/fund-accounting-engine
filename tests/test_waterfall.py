"""Boundary and ledger tests complement the fixed §9 scenarios."""

from dataclasses import replace
from decimal import Decimal as D

import pytest

from engine.waterfall import (
    adjust_carry,
    clawback,
    gp_tax_advance,
    unrealized_loss_test,
    waterfall,
)


def test_prior_gross_distribution_counts_both_sides(fund):
    first = waterfall(fund.terms, D(100), D(150))
    second = waterfall(fund.terms, D(100), D(200), prior_distributions=first.amount)
    assert [(t.tier, t.amount, t.lp, t.gp) for t in second.tiers] == [
        (1, D(50), D(40), D(10)),
        (2, D(100), D(75), D(25)),
        (3, D(50), D(35), D(15)),
    ]
    assert first.returned_capital == D(100)
    assert first.gp + second.gp == D(60)


def test_new_contributions_restore_return_of_capital(fund):
    result = waterfall(
        fund.terms,
        D(140),
        D(50),
        prior_distributions=D(150),
        prior_returned_capital=D(100),
    )
    assert result.returned_capital == D(40)
    assert result.gp == D(2)
    assert result.lp == D(48)


def test_exempt_partner_gets_its_share_in_full(fund):
    result = waterfall(fund.terms, D(100), D(800), carry_bearing=False)
    assert result.lp == D(800)
    assert result.gp == D(0)


def test_half_cent_carry_balances_within_tier(fund):
    result = waterfall(fund.terms, D(1), D("0.02"), prior_distributions=D(2))
    assert result.lp == result.gp == D("0.01")


def test_changed_rates_and_thresholds_flow_through_clawback(fund):
    tiers = ((D(1), D(0)), (D("1.5"), D("0.10")), (None, D("0.20")))
    terms = replace(fund.terms, waterfall_tiers=tiers)
    result = clawback(terms, D(100), D(200), D(20))
    assert result.recomputed_carry == D(15)
    assert result.clawback == D(5)


def test_prior_holdback_reduces_remaining_shortfall(fund):
    first = unrealized_loss_test(fund.terms, D(60), D(50), D(6))
    assert (first.lp, first.gp) == (D(6), D(0))
    second = unrealized_loss_test(fund.terms, D(60), D(50), D(6), prior_holdback=first.lp)
    assert (second.lp, second.gp) == (D(4), D(2))
    recovered = unrealized_loss_test(fund.terms, D(60), D(60), D(6))
    assert (recovered.lp, recovered.gp) == (D(0), D(6))


def test_advance_is_used_only_against_releasable_carry(fund):
    advance = gp_tax_advance(fund.terms, D(100), D(10))
    assert advance == D(30)
    assert gp_tax_advance(fund.terms, D(100), D(50)) == D(0)
    gross = waterfall(fund.terms, D(100), D(150), prior_distributions=D(100))
    net = adjust_carry(gross, holdback=D(15), tax_advances=advance)
    assert gross.gp == D("32.50")
    assert net.gp == D(0)
    assert net.lp == D(150)
    assert net.holdback == D(15)
    assert net.tax_advance_used == D("17.50")
    assert [t.tax_advance_used for t in net.tiers] == [D(5), D("12.50")]
    assert all(t.lp + t.gp == t.amount for t in net.tiers)


def test_clawback_capped_at_after_tax_carry_and_floored_at_zero(fund):
    capped = clawback(fund.terms, D(200), D(200), D(40), tax_rate=D("0.25"))
    assert (capped.excess, capped.cap, capped.clawback) == (D(40), D(30), D(30))
    underpaid = clawback(fund.terms, D(100), D(200), D(15))
    assert underpaid.excess == underpaid.clawback == D(0)


def test_rejects_negative_distribution_invalid_tax_rate_and_float(fund):
    with pytest.raises(ValueError):
        waterfall(fund.terms, D(1), D("-0.01"))
    with pytest.raises(ValueError):
        clawback(fund.terms, D(1), D(2), D(1), tax_rate=D("1.01"))
    with pytest.raises(TypeError):
        waterfall(fund.terms, D(1), float("1.00"))
