"""Load only the six v0.1 input sheets. Allocation worksheets are test oracles."""

import re
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

from openpyxl import load_workbook

from .models import Closing, Commitment, Event, Fund, Investment, Partner, Valuation
from .money import ZERO, money
from .terms import DEFAULT_WORKBOOK, FundTerms, cell_date, cell_decimal, read_terms


def _cash(value) -> Decimal:
    return money(cell_decimal(value))


def _records(sheet, columns: str | tuple):
    """Check the positional schema and primary keys, excluding summary rows."""
    header = tuple(columns.split("|")) if isinstance(columns, str) else columns
    rows = sheet.iter_rows(min_row=4, max_col=len(header), values_only=True)
    if next(rows, ()) != header:
        raise ValueError(f"Unexpected {sheet.title} header")
    seen = set()
    for row in rows:
        key = row[0]
        if key in ("Total", "Total fair value", "Check"):
            break
        if all(x is None for x in row):
            continue
        if not key or key in seen:
            raise ValueError(f"Missing or duplicate {sheet.title} ID {key!r}")
        seen.add(key)
        yield row


def _partners(sheet, terms: FundTerms) -> dict[str, Partner]:
    partners = {}
    header = "partner_id|Name|Type|Tax status|Fee paying|Carry bearing"
    for pid, name, kind, tax, fee, carry in _records(sheet, header):
        pays = kind not in terms.fee_exempt_partners
        bears = kind not in terms.carry_exempt_partners
        if fee != ("Y" if pays else "N") or carry != ("Y" if bears else "N"):
            raise ValueError(f"Fee or carry flags conflict with LPA for {pid}")
        partners[pid] = Partner(
            pid,
            name,
            kind,
            tax,
            pays,
            bears,
            kind == "General Partner",
            kind == "Affiliated Limited Partner",
        )
    if sum(p.is_gp for p in partners.values()) != 1:
        raise ValueError("Expected one general partner")
    return partners


def _commitments(sheet, terms: FundTerms, partners: dict[str, Partner]):
    commitments = []
    dates = {}
    totals = defaultdict(Decimal)
    header = "commitment_id|partner_id|closing_id|closing_date|amount"
    for key, pid, cid, when, amount in _records(sheet, header):
        value = _cash(amount)
        day = cell_date(when)
        if pid not in partners or not cid or value <= 0:
            raise ValueError(f"Invalid commitment {key} for partner {pid}")
        if not terms.initial_closing_date <= day <= terms.final_closing_deadline:
            raise ValueError(f"Commitment {key} outside the permitted closing window")
        if dates.setdefault(cid, day) != day:
            raise ValueError(f"Conflicting dates for closing {cid}")
        totals[cid] += value
        commitments.append(Commitment(key, pid, cid, day, value))
    if sum(totals.values(), ZERO) > terms.hard_cap:
        raise ValueError("Commitments exceed hard cap")
    if set(dates.values()) != {terms.initial_closing_date, terms.second_closing_date}:
        raise ValueError("Closing dates do not match Terms")
    closings = tuple(
        Closing(cid, dates[cid], i) for i, cid in enumerate(sorted(dates, key=dates.get), 1)
    )
    return tuple(commitments), closings, totals


def _investments(sheet) -> dict[str, Investment]:
    holdings = {}
    header = "investment_id|Company|Sector|Instrument|Date|Cost|Funded by|Status|Exit date|Proceeds"
    for key, name, sector, instrument, start, cost, source, status, end, amount in _records(
        sheet, header
    ):
        investment = Investment(
            key,
            name,
            sector,
            instrument,
            cell_date(start),
            _cash(cost),
            source,
            str(status).lower().replace(" ", "_"),
            cell_date(end) if end else None,
            _cash(amount) if amount is not None else None,
        )
        if investment.cost <= 0 or investment.status not in {"held", "realized", "written_off"}:
            raise ValueError(f"Invalid cost or status for {key}")
        if (investment.exit_date and investment.exit_date < investment.acquisition_date) or (
            investment.status == "realized" and (end is None or amount is None)
        ):
            raise ValueError(f"Invalid realization for {key}")
        holdings[key] = investment
    return holdings


def _valuations(sheet, investments: dict[str, Investment]):
    header = next(sheet.iter_rows(min_row=4, max_row=4, values_only=True))
    if header[:2] != ("investment_id", "Company") or header[-1] != "Method / note":
        raise ValueError("Unexpected Valuations header")
    periods = [cell_date(d) for d in header[2:-1]]
    if not periods or len(set(periods)) != len(periods):
        raise ValueError("Missing or duplicate valuation periods")
    for key, _, *marks, note in _records(sheet, header):
        if key not in investments:
            raise ValueError(f"Unknown investment {key} in Valuations")
        for day, mark in zip(periods, marks, strict=True):
            # Retain explicit zeros, even pre-acquisition and post-sale.
            value = _cash(mark)
            if value < 0:
                raise ValueError(f"Negative valuation for {key} at {day}")
            yield Valuation(key, day, value, note)


def _events(sheet, closing_totals: dict[str, Decimal], investments: dict[str, Investment]):
    header = (
        "event_id|event_date|due_date|event_type|Description|Investments|Org expenses|"
        "Fund expenses|Management fee|Other|Total|LPA ref|Basis"
    )
    for key, when, due, kind, text, *amounts, total, ref, basis in _records(sheet, header):
        if not ref or not kind or not basis:
            raise ValueError(f"Missing event type, LPA reference or basis for {key}")
        parts = tuple(_cash(x) if x is not None else ZERO for x in amounts)
        # Excel caches serve only as independent control totals. A workbook edited
        # without recalculation loses them. C4 then sets its totals during posting.
        if total is not None:
            total = _cash(total)
        elif kind == "CLOSING":
            total = closing_totals.get(key)
        elif any(x is not None for x in amounts):
            total = sum(parts, ZERO)
        elif (
            kind not in {"EQUALIZATION", "LATE_INTEREST", "REBALANCE", "LATE_INTEREST_PAID"}
            and str(ref) != "5.1(e)"
        ):
            raise ValueError(f"Missing event amounts for {key}")

        source = re.search(r"Contributions to ([\w-]+)", basis)
        investment_id = source[1] if source else None
        if investment_id and investment_id not in investments:
            raise ValueError(f"Unknown investment {investment_id} for {key}")
        event = Event(
            key,
            cell_date(when),
            cell_date(due) if due else None,
            kind,
            text,
            total,
            str(ref),
            basis,
            *parts,
            investment_id,
        )
        if event.effective_date < event.event_date:
            raise ValueError(f"Due date precedes notice for {key}")
        yield event


def load_fund(path: str | Path = DEFAULT_WORKBOOK) -> Fund:
    book = load_workbook(path, data_only=True, read_only=True)
    try:
        terms = read_terms(book["Terms"])
        partners = _partners(book["Partners"], terms)
        commitments, closings, totals = _commitments(book["Commitments"], terms, partners)
        investments = _investments(book["Investments"])
        valuations = tuple(_valuations(book["Valuations"], investments))
        events = tuple(_events(book["Events"], totals, investments))
    finally:
        book.close()
    closing_dates = {e.event_id: e.event_date for e in events if e.event_type == "CLOSING"}
    if closing_dates != {c.closing_id: c.closing_date for c in closings}:
        raise ValueError("Closing events do not match commitments")
    calls = {e.event_id: e.effective_date for e in events if e.event_type == "CALL"}
    for investment in investments.values():
        if (
            investment.funded_by not in calls
            or calls[investment.funded_by] > investment.acquisition_date
        ):
            raise ValueError(f"Invalid funding call for {investment.investment_id}")
    return Fund(terms, partners, commitments, closings, investments, valuations, events)
