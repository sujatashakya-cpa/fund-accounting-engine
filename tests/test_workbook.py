"""Compare posted amounts with the two independent Excel schedules in v0.1."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

import openpyxl
import pytest

from engine import loader

CENT = Decimal("0.01")
CLOSE = date(2025, 8, 4)
PRIOR_CALLS = ("CALL-001", "CALL-002")


@pytest.fixture(scope="module")
def workbook():
    book = openpyxl.load_workbook(loader.DEFAULT_WORKBOOK, data_only=True)
    yield book
    book.close()


def check_amounts(sheet, columns, rows, total_row):
    """Compare every detail cell and the column sums, rounding only Excel's cache."""
    totals = tuple(map(sum, zip(*rows.values(), strict=True)))
    for row, amounts in {**rows, total_row: totals}.items():
        for column, actual in zip(columns, amounts, strict=True):
            cell = sheet[f"{column}{row}"]
            expected = Decimal(str(cell.value)).quantize(CENT, ROUND_HALF_UP)
            assert actual == expected, f"{sheet.title}!{cell.coordinate}"


def test_call_allocation(workbook, fund, ledger):
    sheet = workbook["Call_Allocation"]
    calls = (*PRIOR_CALLS, "CALL-003", "CALL-004")
    assert tuple(cell.value for cell in sheet["E6:H6"][0]) == calls
    before = fund.commitments_at(date(2025, 8, 3))
    after = fund.commitments_at(CLOSE)
    rows = {}
    for row in range(7, 21):
        partner = sheet[f"A{row}"].value
        amounts = [ledger[call].amount_for(partner) for call in calls]
        # Column J omits rebalancing, equalization and fees by design.
        rows[row] = (
            before.get(partner, Decimal(0)),
            after[partner],
            *amounts,
            sum(amounts),
            after[partner] - sum(amounts),
        )
    check_amounts(sheet, "CDEFGHIJ", rows, 21)


def by_prior_call(posting, partner):
    detail = {line.source_id: line.amount for line in posting.lines if line.partner_id == partner}
    return tuple(detail[call] for call in PRIOR_CALLS)


def test_closing_new_commitments(workbook, ledger):
    sheet = workbook["Closing_Aug2025"]
    equalization = ledger["EQ-001"]
    interest = ledger["LI-001"]
    rows = {}
    for row in range(7, 11):
        partner = sheet[f"B{row}"].value.removesuffix(" (increase)")
        principal = equalization.amount_for(partner)
        late_interest = interest.amount_for(partner)
        catch_up = ledger["FCU-001"].amount_for(partner)
        rows[row] = (
            ledger["CL2"].amount_for(partner),
            *by_prior_call(equalization, partner),
            principal,
            *by_prior_call(interest, partner),
            late_interest,
            catch_up,
            principal + late_interest + catch_up,
        )
    check_amounts(sheet, "CFGHIJKLM", rows, 11)


def test_closing_prior_partners(workbook, fund, ledger):
    sheet = workbook["Closing_Aug2025"]
    before = fund.commitments_at(date(2025, 8, 3))
    after = fund.commitments_at(CLOSE)
    total = sum(after.values())
    net = ledger.state_at(CLOSE).net_contributions
    called = sum(ledger[call].event.total_amount for call in PRIOR_CALLS)
    rows = {}
    for row in range(15, 26):
        partner = sheet[f"B{row}"].value
        target = (called * after[partner] / total).quantize(CENT, ROUND_HALF_UP)
        rows[row] = (
            before[partner],
            -ledger["REB-001"].amount_for(partner),
            -ledger["LIP-001"].amount_for(partner),
            net[partner],
            target,
            net[partner] - target,
        )
    check_amounts(sheet, "CEFGHI", rows, 31)
