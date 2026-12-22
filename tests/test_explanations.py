"""Trace historical and preview allocations back to their dated inputs."""

from dataclasses import replace
from decimal import Decimal

from api.explanations import build_explanation
from engine.balances import balances
from engine.journal import distribution_entry


def _explain(fund, ledger, event_id, partner, component, source=None):
    entry = ledger[event_id]
    line = next(
        x
        for x in entry.lines
        if (x.partner_id, x.component, x.source_id) == (partner, component, source)
    )
    return build_explanation(fund, ledger.history[: ledger.history.index(entry)], entry, line)


def test_every_historical_allocation_has_a_trace(fund, ledger):
    for index, entry in enumerate(ledger.history):
        for line in entry.lines:
            trace = build_explanation(fund, ledger.history[:index], entry, line)
            assert trace["amount"] == line.amount
            assert trace["inputs"]["basis_value"] == line.basis_value
            assert trace["lpa_ref"] == line.lpa_ref
            assert trace["formula"] and trace["rounding"]


def test_offset_explains_quoted_credit_and_rounding_separately(fund, ledger):
    quote = _explain(fund, ledger, "OFS-001", "LP01", "fee_offset")
    residual = _explain(fund, ledger, "OFS-001", "LP01", "rounding")
    assert quote["fee"] == residual["fee"]
    assert quote["fee"]["gross"] == Decimal("312500.00")
    assert quote["fee"]["residual"] == -residual["amount"] == Decimal("-0.01")
    assert quote["fee"]["pro_rata"] == -quote["amount"] == Decimal("17543.86")
    assert quote["fee"]["offset"] == Decimal("17543.85")
    assert quote["fee"]["net"] == Decimal("294956.15")


def test_closing_interest_uses_rounded_prior_call_share(fund, ledger):
    first = _explain(fund, ledger, "LI-001", "LP11", "late_interest", "CALL-001")
    assert first["inputs"]["equalization"] == Decimal("1939655.17")
    assert first["inputs"]["days"] == 182
    assert first["inputs"]["annual_rate"] == fund.terms.late_closing_interest_rate


def test_multiple_tiers_and_gp_carry_use_the_underlying_lp(fund, ledger):
    distribution = ledger["DIST-001"]
    history = ledger.history[: ledger.history.index(distribution)]
    proceeds = Decimal("500000000.00")
    event = replace(distribution.event, other=proceeds, total_amount=proceeds)
    entry = distribution_entry(fund, event, balances(history))
    carry = [x for x in entry.lines if x.component == "gp_carry" and x.source_id == "LP01"]
    assert len(carry) > 1
    for line in carry:
        inputs = build_explanation(fund, history, entry, line)["inputs"]
        assert inputs["owner"] == "LP01"
        assert inputs["tier"]["gp"] == line.amount
        assert inputs["tier"]["gp_rate"] == line.basis_value
