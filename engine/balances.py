"""Rebuild balances and capital activity from posted events. No stored opening plugs."""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from .calcs import WaterfallLedger, distribute
from .models import AllocationLine, CapitalAccount, Event, Fund, Posting
from .money import ZERO, allocate


@dataclass(frozen=True)
class Balances:
    commitments: dict[str, Decimal]
    percentages: dict[str, Decimal]
    contributions: dict[str, Decimal]
    recallable: dict[str, Decimal]
    unfunded: dict[str, Decimal]
    net_contributions: dict[str, Decimal]
    fees: dict[str, Decimal]
    fee_catch_up: dict[str, Decimal]
    cash_distributed: dict[str, Decimal]
    ledgers: dict[str, WaterfallLedger]
    expenses: Decimal
    org_expenses: Decimal
    offset_carryforward: Decimal
    prior_holdback: Decimal


def balances(postings: Sequence[Posting]) -> Balances:
    """A rebalancing restores unfunded once and reduces invested contributions.

    Fee catch-up counts as capital without drawing commitment (Art. XI, §5.1(e)).
    Late interest is excluded. GP carry is cash to GP but counts on the LP's ledger.
    """
    commitments, paid, recallable, unfunded, net, fees, cash = (
        defaultdict(Decimal) for _ in range(7)
    )
    catch_up = defaultdict(Decimal)
    distributed, returned, carry, advances = (defaultdict(Decimal) for _ in range(4))
    expenses = org = credit = held = ZERO
    for posting in postings:
        event = posting.event
        kind = event.event_type
        credit += posting.offset_change
        if kind == "CALL":
            # Track the capped classification separately from gross cash paid.
            # The management company reimburses the excess through a fee credit.
            org += event.org_expenses - posting.offset_change
            expenses += event.org_expenses + event.fund_expenses
        for line in posting.lines:
            p, amount = line.partner_id, line.amount
            if kind == "CLOSING":
                commitments[p] += amount
                unfunded[p] += amount
            elif kind in {"CALL", "EQUALIZATION", "RECALL"}:
                paid[p] += amount
                unfunded[p] -= amount
                net[p] += amount
            elif kind == "REBALANCE":
                recallable[p] -= amount
                unfunded[p] -= amount
                net[p] += amount
            elif kind in {"FEE", "FEE_OFFSET"}:
                fees[p] += amount
                paid[p] += amount
                if line.component == "fee_catch_up":
                    catch_up[p] += amount
                else:
                    unfunded[p] -= amount
            elif kind in {"DISTRIBUTION", "TAX_ADVANCE"}:
                cash[p] += amount
                if kind == "TAX_ADVANCE":
                    advances[line.source_id] += amount
                    distributed[line.source_id] += amount
                    carry[line.source_id] += amount
        for p, amount in posting.recallable:
            recallable[p] += amount
            unfunded[p] += amount
        if kind == "DISTRIBUTION":
            for p, result in posting.waterfalls:
                distributed[p] += result.amount
                returned[p] += result.returned_capital
                carry[p] += result.gp
                advances[p] -= result.tax_advance_used
                held += result.holdback

    total = sum(commitments.values(), ZERO)
    ledgers = {
        p: WaterfallLedger(net[p] + fees[p], distributed[p], returned[p], carry[p], advances[p])
        for p in commitments
    }
    percentages = {p: c / total for p, c in commitments.items()}

    def active(values):
        return {p: values[p] for p in commitments}

    return Balances(
        dict(commitments),
        percentages,
        active(paid),
        active(recallable),
        active(unfunded),
        active(net),
        active(fees),
        active(catch_up),
        active(cash),
        ledgers,
        expenses,
        org,
        credit,
        held,
    )


def book_nav(fund: Fund, day: date, postings: Sequence[Posting]) -> Decimal:
    """Reconstruct cash plus marks. Fee and expense calls settle at cost on their due dates."""
    cash = ZERO
    for posting in postings:
        event = posting.event
        if event.event_type == "CALL":
            cash += event.investments
        elif event.event_type in {"DISTRIBUTION", "TAX_ADVANCE"}:
            cash -= event.total_amount
        elif event.event_type == "RECALL":
            cash += event.total_amount
    for inv in fund.investments.values():
        if inv.acquisition_date <= day:
            cash -= inv.cost
        if inv.exit_date and inv.exit_date <= day:
            cash += inv.proceeds or ZERO
    marks = sum((fv for _, fv in fund.holdings_at(day).values()), ZERO)
    return cash + marks


def quarter_end(fund: Fund, day: date, history: Sequence[Posting]) -> Posting:
    """C5, §§4.1–4.5. Allocate income to the hypothetical liquidation targets."""
    start = next((i + 1 for i in reversed(range(len(history))) if history[i].accounts), 0)
    opening = {a.partner_id: a.closing for a in history[start - 1].accounts} if start else {}
    before, now = balances(history[:start]), balances(history)
    nav = book_nav(fund, day, history)
    event = Event(
        f"NAV-{day}",
        day,
        None,
        "VALUATION",
        "Quarter-end capital accounts",
        nav,
        "4.4",
        "Hypothetical liquidation at book value",
    )
    results = distribute(fund, day, nav, now.ledgers, liquidation=True)
    carry = sum((r.gp for r in results.values()), ZERO)
    # Cumulative expenses are reweighted on admission, as required by §4.5.
    old_expenses = allocate(before.expenses, before.commitments)
    expenses = allocate(now.expenses, now.commitments)
    lines, accounts = [], []
    for p, result in results.items():
        prior = opening.get(p, ZERO)
        fee = now.fees[p] - before.fees.get(p, ZERO)
        contribution = now.net_contributions[p] - before.net_contributions.get(p, ZERO) + fee
        paid = now.cash_distributed[p] - before.cash_distributed.get(p, ZERO)
        expense = expenses[p] - old_expenses.get(p, ZERO)
        accrual = carry if p == fund.gp_id else ZERO
        target = result.lp + accrual
        income = target - prior - contribution + paid + fee + expense
        accounts.append(
            CapitalAccount(p, day, prior, contribution, paid, fee, expense, income, accrual, target)
        )
        lines.append(
            AllocationLine(
                event.event_id,
                p,
                "capital",
                target,
                "Waterfall on NAV × Percentage plus GP carry",
                now.percentages[p],
                "4.4, 6.3",
            )
        )
    return Posting(event, tuple(lines), tuple(results.items()), accounts=tuple(accounts))
