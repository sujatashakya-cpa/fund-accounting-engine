"""Source integrity, typed economics and time-aware workbook inputs."""

from dataclasses import fields, replace
from datetime import date
from decimal import Decimal
from io import BytesIO

import pytest
from openpyxl import load_workbook

from engine.calcs import management_fee
from engine.loader import DEFAULT_WORKBOOK, load_fund
from engine.terms import add_months, load_terms


def edited_workbook(sheet, cell, value):
    """An in-memory edit drops all formula caches, as with an uncalculated file."""
    workbook = load_workbook(DEFAULT_WORKBOOK)
    workbook[sheet][cell] = value
    copy = BytesIO()
    workbook.save(copy)
    workbook.close()
    copy.seek(0)
    return copy


def test_cited_terms(fund):
    terms = load_terms()
    assert terms == fund.terms
    assert all(terms.references[f.name] for f in fields(terms) if f.name != "references")
    assert terms.references["tier_3"] == "6.3(c)"
    assert terms.references["fee_offset_pct"] == "5.2"
    assert terms.waterfall_tiers[2] == (Decimal(3), Decimal("0.25"))
    assert terms.final_closing_deadline == date(2026, 2, 3)
    assert terms.recall_months == 24
    assert terms.day_basis == 365
    assert add_months(date(2024, 2, 29), 12) == date(2025, 2, 28)
    with pytest.raises(ValueError, match="fee_rate_post_period"):
        replace(terms, fee_rate_post_period=Decimal("-0.01"))


def test_dated_inputs(fund):
    assert (len(fund.partners), len(fund.commitments), len(fund.closings)) == (14, 15, 2)
    assert {pid for pid, p in fund.partners.items() if not p.fee_paying} == {"GP", "LP10"}
    assert {pid for pid, p in fund.partners.items() if not p.carry_bearing} == {"GP", "LP10"}
    before = fund.commitments_at(date(2025, 8, 3))
    after = fund.commitments_at(date(2025, 8, 4))
    assert "LP11" not in before
    assert sum(before.values()) == Decimal(225000000)
    assert sum(after.values()) == Decimal(290000000)
    assert after["LP02"] - before["LP02"] == Decimal(5000000)
    assert (len(fund.investments), len(fund.valuations), len(fund.events)) == (8, 64, 21)
    assert all(isinstance(v.fair_value, Decimal) for v in fund.valuations)
    assert all(isinstance(e.total_amount, Decimal) for e in fund.events)
    assert fund.holdings_at(date(2026, 9, 14))["INV04-S"] == (Decimal(2500000), Decimal(7500000))
    assert "INV04-S" not in fund.holdings_at(date(2026, 9, 15))
    events = {e.event_id: e for e in fund.events}
    assert events["DIST-001"].investment_id == "INV04-S"
    assert events["LIP-001"].total_amount == Decimal("-213882.85")


def test_uncached_workbook_preserves_inputs(fund):
    edited = load_fund(edited_workbook("Terms", "B9", Decimal("0.02")))
    assert edited.terms == replace(fund.terms, fee_rate_commitment_period=Decimal("0.02"))
    quarter = date(2025, 4, 1)
    lp01 = edited.commitments_at(quarter)["LP01"]
    assert management_fee(edited.terms, lp01, quarter) == Decimal(250_000)
    events = {e.event_id: e for e in edited.events}
    assert events["CL2"].total_amount == Decimal(65000000)
    assert events["CALL-001"].total_amount == Decimal(22500000)
    assert events["OFS-001"].total_amount == Decimal(-100000)
    assert events["EQ-001"].total_amount is None


@pytest.mark.parametrize(
    "sheet, cell, value, error",
    [
        ("Terms", "D9", None, "LPA reference"),
        ("Terms", "B10", None, "Missing value"),
        ("Terms", "B17", "80/25 to 2.0x", "split"),
        ("Terms", "B7", 289999999, "hard cap"),
        ("Partners", "E15", "Y", "flags"),
        ("Commitments", "D18", "2026-02-04", "closing window"),
        ("Commitments", "B18", "LP99", "LP99"),
        ("Investments", "G7", "CALL-999", "funding call"),
        ("Valuations", "A5", "INV99", "Unknown investment"),
        ("Events", "A8", "CALL-001", "duplicate"),
    ],
)
def test_rejects_invalid_inputs(sheet, cell, value, error):
    with pytest.raises(ValueError, match=error):
        load_fund(edited_workbook(sheet, cell, value))
