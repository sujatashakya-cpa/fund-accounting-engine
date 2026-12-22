"""Build isolated engine candidates. No draft is added to the active ledger."""

from dataclasses import asdict, dataclass, replace
from datetime import date
from decimal import Decimal
from uuid import uuid4

from engine.balances import balances
from engine.calcs import subsequent_close, unrealized_loss_test
from engine.journal import closing_entries
from engine.ledger import Ledger
from engine.models import Commitment, Event, Fund, Posting
from engine.money import ZERO, allocate, money
from engine.tieouts import run_tieouts

from .errors import APIError


def dollars(value) -> Decimal:
    if type(value) not in (int, str, Decimal):
        raise APIError("INVALID_AMOUNT", "Use decimal strings or whole dollars.")
    if isinstance(value, str) and value.endswith("M"):
        value = value[:-1] + "e6"
    amount = Decimal(value)
    if not amount.is_finite() or amount < 0 or amount != money(amount):
        raise APIError("INVALID_AMOUNT", "Enter a nonnegative dollar amount in whole cents.")
    return money(amount)


def amounts(values: dict) -> dict[str, Decimal]:
    if not isinstance(values, dict) or not values:
        raise APIError("INVALID_AMOUNT", "Supply an amount for each item.")
    return {key: dollars(value) for key, value in values.items()}


@dataclass(frozen=True)
class Preview:
    fund: Fund
    history: tuple[Posting, ...]
    entries: tuple[Posting, ...]
    revision: int
    investment_amounts: tuple[tuple[str, Decimal], ...] = ()

    @property
    def day(self):
        return self.entries[0].event.effective_date

    def checks(self):
        state = balances(self.history + self.entries)
        return tuple(
            check
            for entry in self.entries
            for check in run_tieouts(
                self.fund, entry, state, history=self.history, batch=self.entries
            )
        )


class _DraftLedger(Ledger):
    """Use Ledger.record's full calculation path, stopping at its posting boundary."""

    def __init__(self, fund, history):
        super().__init__(fund)
        self._prior = history

    @property
    def history(self):
        return self._prior

    def post(self, *entries, reviewer=None):
        self.entries = entries


def _ordinary(book: Ledger, event: Event, revision: int) -> Preview:
    # A sample event can be previewed at its original place, before same-day NAV.
    # A new event follows other cash flows on its date and also precedes NAV.
    prior = []
    for entry in book.history:
        e = entry.event
        if e.effective_date > event.effective_date or e.event_id == event.event_id:
            break
        if e.effective_date == event.effective_date and entry.accounts:
            break
        prior.append(entry)
    if not prior:
        raise APIError("INVALID_DATE", "There are no commitments on the settlement date.")
    events = book.fund.events
    if event not in events:
        events = (*events, event)
    fund = replace(book.fund, events=events)
    draft = _DraftLedger(fund, tuple(prior))
    draft.record(event)
    return Preview(fund, draft.history, draft.entries, revision)


def purposes_for(fund, entry, investments):
    """Split the engine's investment subtotal with its capped allocation rule."""
    rows = {}
    names = {
        "org_expense": "Organizational expenses",
        "fund_expense": "Fund expenses",
        "investment": "Investments",
    }
    limits = {}
    for line in entry.lines:
        rows.setdefault(line.partner_id, {})
        if line.component == "investment" and investments:
            limits[line.partner_id] = line.amount
        else:
            rows[line.partner_id][names[line.component]] = line.amount
    if limits:
        weights = fund.commitments_at(max(entry.event.event_date, fund.terms.initial_closing_date))
        for key, amount in sorted(investments.items()):
            inv = fund.investments[key]
            for p, part in allocate(amount, weights, limits=limits).items():
                rows[p][f"{inv.company} ({inv.instrument})"] = part
                limits[p] -= part
    return rows


def capital_call(book, revision, notice: date, due: date, requested: dict):
    fund = book.fund
    if due < notice:
        raise APIError("INVALID_DATE", "The due date cannot precede the call date.")
    parts = amounts(requested)
    total = parts.pop("total", None)
    expenses = parts.pop("fund_expenses", ZERO)
    org = parts.pop("org_expenses", ZERO)
    investments = parts.pop("investments", None)
    if parts.keys() - fund.investments.keys() or (parts and investments is not None):
        raise APIError(
            "INVALID_PURPOSE",
            "Use investment IDs or investments, plus fund_expenses and org_expenses.",
        )
    if investments is None:
        investments = sum(parts.values(), ZERO)
    event = Event(
        f"CALL-{uuid4().hex}",
        notice,
        due,
        "CALL",
        "Capital call",
        total,
        "3.3",
        "Percentage",
        investments,
        org,
        expenses,
    )
    if not event.call_amount:
        raise APIError("INVALID_AMOUNT", "Supply a positive amount for at least one purpose.")
    if total is None:
        event = replace(event, total_amount=event.call_amount)
    for source in fund.events:
        if (
            source.event_type == "CALL"
            and source.event_date == notice
            and source.effective_date == due
            and source.investments == investments
            and source.fund_expenses == expenses
            and source.org_expenses == org
            and source.total_amount == event.total_amount
        ):
            registered = {
                k: inv.cost
                for k, inv in fund.investments.items()
                if inv.funded_by == source.event_id
            }
            if parts and registered and parts != registered:
                raise APIError(
                    "INVALID_PURPOSE",
                    "The split conflicts with the registered purchases for this call.",
                )
            event = source
            break
    candidate = replace(_ordinary(book, event, revision), investment_amounts=tuple(parts.items()))
    (entry,) = candidate.entries
    state = balances(candidate.history + candidate.entries)
    purposes = purposes_for(fund, entry, parts)
    return candidate, {
        "call_date": event.event_date,
        "due_date": due,
        "total": event.total_amount,
        "by_partner": {
            p: {
                "by_purpose": values,
                "amount": entry.amount_for(p),
                "unfunded_after": state.unfunded[p],
            }
            for p, values in purposes.items()
        },
    }


def closing(book, revision, day: date, requested: dict):
    fund = book.fund
    if day != fund.terms.second_closing_date:
        raise APIError("INVALID_DATE", "Use the subsequent closing date in the fund terms.")
    increases = amounts(requested)
    if increases.keys() - fund.partners.keys():
        raise APIError("UNKNOWN_PARTNER", "Each increase must identify a registered partner.")
    if not all(increases.values()):
        raise APIError("INVALID_AMOUNT", "Commitment increases must be positive.")
    close = fund.closings[1]
    prior = tuple(x for x in book.history if x.event.effective_date < day)
    group = [
        e
        for e in fund.events
        if e.effective_date == day
        and (
            e.event_type
            in {"CLOSING", "EQUALIZATION", "LATE_INTEREST", "REBALANCE", "LATE_INTEREST_PAID"}
            or e.lpa_ref == "5.1(e)"
        )
    ]
    # Preserve independent workbook controls on the original settlement. For a
    # changed register, let closing_entries derive the new settlement totals.
    original = {c.partner_id: c.amount for c in fund.commitments if c.closing_date == day}
    if increases != original:
        commitments = tuple(c for c in fund.commitments if c.closing_date != day) + tuple(
            Commitment(f"{close.closing_id}-{p}", p, close.closing_id, day, amount)
            for p, amount in increases.items()
        )
        total = sum(increases.values(), ZERO)
        updates = {
            e.event_id: replace(
                e,
                total_amount=total if e.event_type == "CLOSING" else None,
                description=e.event_type,
            )
            for e in group
        }
        fund = replace(
            fund,
            commitments=commitments,
            events=tuple(updates.get(e.event_id, e) for e in fund.events),
        )
        group = list(updates.values())
    entries = closing_entries(fund, group, prior)
    cash = subsequent_close(fund, close, [x.event for x in prior])
    legs = {x.event.event_type: x for x in entries}
    return Preview(fund, prior, entries, revision), {
        "closing_date": day,
        "new_commitments": increases,
        "totals": {k: x.event.total_amount for k, x in legs.items()},
        "by_partner": {
            p: {
                "equalization": legs["EQUALIZATION"].amount_for(p),
                "late_interest": legs["LATE_INTEREST"].amount_for(p),
                "fee_catch_up": legs["FEE"].amount_for(p),
                "rebalance": flows.rebalance,
                "interest_received": flows.interest_received,
                "net_receipt": flows.net_receipt,
                "net_cash": abs(flows.net_receipt),
                "direction": "Net payment due" if flows.net_receipt < ZERO else "Net receipt",
            }
            for p, flows in cash.items()
        },
    }


def distribution(book, revision, day: date, proceeds, investment_id):
    fund = book.fund
    if investment_id not in fund.investments:
        raise APIError("UNKNOWN_INVESTMENT", "The investment is not in the fund register.")
    if day < fund.investments[investment_id].acquisition_date:
        raise APIError("INVALID_DATE", "Distribution precedes the investment.")
    amount = dollars(proceeds)
    if not amount:
        raise APIError("INVALID_AMOUNT", "Proceeds must be positive.")
    event = next(
        (
            e
            for e in fund.events
            if e.event_type == "DISTRIBUTION"
            and e.effective_date == day
            and e.investment_id == investment_id
            and e.other == amount
        ),
        None,
    )
    if event is None:
        event = Event(
            f"DIST-{uuid4().hex}",
            day,
            None,
            "DISTRIBUTION",
            "Distribute proceeds",
            amount,
            "6.1, 6.3",
            "Investment",
            other=amount,
            investment_id=investment_id,
        )
    candidate = _ordinary(book, event, revision)
    (entry,) = candidate.entries
    held = fund.holdings_at(day)
    cost = sum((c for c, _ in held.values()), ZERO)
    value = sum((v for _, v in held.values()), ZERO)
    prior_holdback = balances(candidate.history).prior_holdback
    before = sum((w.gp + w.holdback + w.tax_advance_used for _, w in entry.waterfalls), ZERO)
    loss = unrealized_loss_test(fund.terms, cost, value, before, prior_holdback=prior_holdback)
    return candidate, {
        "date": day,
        "investment_id": investment_id,
        "proceeds": amount,
        "carry": sum((w.gp for _, w in entry.waterfalls), ZERO),
        "unrealized_loss_test": {
            **asdict(loss),
            "remaining_cost": cost,
            "fair_value": value,
            "prior_holdback": prior_holdback,
            "carry_before": before,
        },
        "by_partner": {
            p: {
                "tiers": w.tiers,
                "lp": w.lp,
                "gp": w.gp,
                "amount": w.amount,
                "cash": entry.amount_for(p),
                "holdback": w.holdback,
                "tax_advance_used": w.tax_advance_used,
            }
            for p, w in entry.waterfalls
        },
    }
