"""Spec v0.3 §9. Fixed expectations, independent of the workbook's Tests sheet."""

import json
from dataclasses import replace
from datetime import date
from decimal import Decimal as D

import pytest

from engine.calcs import (
    OverUnfunded,
    capital_call,
    clawback,
    fee_offset,
    hypothetical_liquidation,
    subsequent_close,
    unrealized_loss_test,
    waterfall,
)

CLOSE = date(2025, 8, 4)


@pytest.fixture
def check_result(record_property):
    """Assert the key result and include both sides in pytest's JUnit report."""

    def check(label, actual, expected):
        assert actual == expected
        record_property("scenario", label)
        record_property("actual", json.dumps(actual, default=str))
        record_property("expected", json.dumps(expected, default=str))

    return check


def test_t01_partial_first_quarter(ledger, check_result):
    assert (date(2025, 3, 31) - date(2025, 2, 3)).days + 1 == 57
    check_result(
        "LP01 partial-quarter fee", ledger["FEE-2025Q1"].amount_for("LP01"), D("195205.48")
    )


def test_t02_full_quarter(ledger, check_result):
    fee = ledger["FEE-2025Q2"]
    check_result("LP01 full-quarter fee", fee.amount_for("LP01"), D("312500.00"))
    assert fee.amount_for("GP") == fee.amount_for("LP10") == 0


def test_t03_fee_offset_after_residual_cent(fund, ledger, check_result):
    commitments = fund.commitments_at(date(2025, 10, 1))
    fees = {line.partner_id: line.amount for line in ledger["FEE-2025Q4"].lines}
    assert sum(commitments[p] for p in fees) == D(285_000_000)
    result = fee_offset(fund.terms, fees, D(100_000), commitments)
    assert result.residual["LP01"] == D("-0.01")
    assert result.applied["LP01"] == D("17543.85")
    check_result("LP01 net fee after offset", result.net["LP01"], D("294956.15"))

    credit = ledger["OFS-001"]
    details = {line.component: line.amount for line in credit.lines if line.partner_id == "LP01"}
    assert -details["fee_offset"] == result.pro_rata["LP01"]
    assert fees["LP01"] + details["fee_offset"] == result.net_before_residual["LP01"]
    assert details["rounding"] == D("0.01")
    assert -credit.amount_for("LP01") == result.applied["LP01"]
    assert fees["LP01"] + credit.amount_for("LP01") == result.net["LP01"]
    assert sum(line.amount for line in credit.lines) == D("-100000.00")


def test_t04_equalization_per_call(ledger, check_result):
    eq = ledger["EQ-001"]
    assert {x.source_id: x.amount for x in eq.lines if x.partner_id == "LP11"} == {
        "CALL-001": D("1939655.17"),
        "CALL-002": D("1551724.14"),
    }
    check_result("LP11 equalization", eq.amount_for("LP11"), D("3491379.31"))


def test_t05_late_interest(ledger, check_result):
    late = ledger["LI-001"]
    days = [(CLOSE - ledger[k].event.due_date).days for k in ("CALL-001", "CALL-002")]
    assert days == [182, 95]
    assert [x.amount for x in late.lines if x.partner_id == "LP11"] == [
        D("58030.23"),
        D("24232.40"),
    ]
    check_result("LP11 late interest", late.amount_for("LP11"), D("82262.63"))


def test_t06_fee_catch_up(ledger, check_result):
    fees = ledger["FCU-001"]
    assert {x.source_id: x.amount for x in fees.lines if x.partner_id == "LP11"} == {
        "2025-01-01": D("97602.74"),
        "2025-04-01": D(156250),
        "2025-07-01": D(156250),
    }
    check_result("LP11 fee catch-up", fees.amount_for("LP11"), D("410102.74"))


def test_t07_rebalancing_and_interest(ledger, check_result):
    eq = ledger["EQ-001"]
    assert sum(line.amount for line in eq.lines) == eq.event.total_amount == D("9077586.20")
    assert ledger["LI-001"].event.total_amount == D("213882.85")
    check_result("LP01 rebalancing", -ledger["REB-001"].amount_for("LP01"), D("2017241.38"))
    assert -ledger["LIP-001"].amount_for("LP01") == D("47529.52")


def test_t08_net_contributions(ledger, check_result):
    state = ledger.state_at(CLOSE)
    check_result("LP01 net contributions", state.net_contributions["LP01"], D("6982758.62"))
    assert sum(state.net_contributions.values()) == D(40500000)
    assert state.unfunded["LP11"] == D("21508620.69")  # excludes both interest and catch-up


def test_t09_increase_has_both_sides(fund, ledger, check_result):
    lp = subsequent_close(fund, fund.closings[1], fund.events)["LP02"]
    catch_up = sum(lp.catch_up.values())
    assert sum(lp.equalization.values()) == D("698275.86")
    assert sum(lp.interest.values()) == D("16452.53")
    assert catch_up == D("82020.55")
    assert lp.rebalance == D("1412068.96")
    assert lp.interest_received == D("33270.67")
    check_result("LP02 net receipt from the second close", lp.net_receipt, D("648590.69"))

    assert ledger["FCU-001"].amount_for("LP02") == catch_up
    assert -ledger["REB-001"].amount_for("LP02") == lp.rebalance
    assert (
        -sum(
            ledger[k].amount_for("LP02")
            for k in ("EQ-001", "LI-001", "FCU-001", "REB-001", "LIP-001")
        )
        == lp.net_receipt
    )


def test_t10_full_waterfall(fund, check_result, record_property):
    contributed, distributed = D(10_000_000), D(35_000_000)
    record_property("contributed", contributed)
    record_property("distributed", distributed)
    result = waterfall(fund.terms, contributed, distributed)
    check_result("Waterfall", (result.lp, result.gp), (D(29_000_000), D(6_000_000)))
    assert [tier.gp for tier in result.tiers] == [0, 2_000_000, 2_500_000, 1_500_000]


def test_t11_hypothetical_liquidation(fund, check_result):
    result = hypothetical_liquidation(fund.terms, D(10_000_000), D(18_000_000))
    check_result("Hypothetical liquidation", (result.lp, result.gp), (D(16_400_000), D(1_600_000)))


def test_t12_unrealized_loss(fund, check_result):
    loss = unrealized_loss_test(fund.terms, D(6_000_000), D(5_000_000), D(1_500_000))
    check_result("Unrealized loss", (loss.lp, loss.gp), (D(1_000_000), D(500_000)))


def test_t13_clawback(fund, check_result):
    paid = waterfall(fund.terms, D(10_000_000), D(25_000_000)).gp
    assert paid == D(3_250_000)
    result = clawback(fund.terms, D(14_000_000), D(25_000_000), paid, tax_rate=D("0.40"))
    assert result.recomputed_carry == D(2_200_000)
    assert result.excess == D(1_050_000)
    assert result.cap == D(1_950_000)
    check_result("GP clawback", result.clawback, D(1_050_000))


def test_t14_over_unfunded(ledger, check_result):
    state = ledger.state_at(CLOSE)
    unfunded = dict(state.unfunded)
    event = replace(ledger["CALL-003"].event, investments=D(29_000_000), fund_expenses=D(0))
    unfunded["LP09"] = D("499999.99")  # 5/290 of $29M would call $500,000
    with pytest.raises(OverUnfunded, match="OVER_UNFUNDED") as exc:
        capital_call(event, state.commitments, unfunded)
    assert exc.value.partner_id == "LP09"
    check_result("Reject an excessive call to LP09", exc.value.code, "OVER_UNFUNDED")


def test_t15_equal_treatment_of_late_partners(ledger, check_result):
    end = date(2026, 12, 31)
    state = ledger.state_at(end)
    valuation = ledger["NAV-2026-12-31"]
    assert state.ledgers["LP01"].contributions == D("18347920.25")
    assert state.unfunded["LP11"] == D("16236142.62")
    assert state.net_contributions["LP11"] == D("7991379.31")
    assert state.fee_catch_up["LP11"] == D("410102.74")
    check_result(
        "LP11 waterfall contributions including fee catch-up",
        state.ledgers["LP11"].contributions,
        D("9173960.12"),
    )
    assert all(result.gp == 0 for _, result in valuation.waterfalls)
    assert all(a.accrued_carry == 0 for a in valuation.accounts)
    capital = {a.partner_id: a.closing for a in valuation.accounts}
    assert capital["LP11"] == D("8250000.00")
    assert capital["LP12"] == D("4950000.00")
    assert capital["LP13"] == D("6600000.00")
    assert capital["GP"] == D("990000.00")
    assert sum(capital.values()) == D("95700000.00")
