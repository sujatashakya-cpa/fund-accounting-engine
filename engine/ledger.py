"""Chronological, in-memory replay. A failed transaction changes no balances."""

from dataclasses import replace
from datetime import date
from decimal import Decimal
from itertools import groupby

from .balances import Balances, balances, quarter_end
from .calcs import OverUnfunded, capital_call, clawback, gp_tax_advance
from .journal import closing_entries, distribution_entry, fee_entry, offset_entry
from .models import AllocationLine, Event, Fund, Posting
from .money import ZERO, money
from .tieouts import PostingBlocked, TieOutResult, run_tieouts


class Ledger:
    def __init__(self, fund: Fund):
        self.fund = fund
        self._journal: dict[str, Posting] = {}
        self.checks: dict[str, tuple[TieOutResult, ...]] = {}
        self.reviews: dict[str, str] = {}

    def __getitem__(self, event_id: str) -> Posting:
        return self._journal[event_id]

    @property
    def history(self) -> tuple[Posting, ...]:
        return tuple(self._journal.values())

    def state_at(self, as_of: date) -> Balances:
        return balances([x for x in self.history if x.event.effective_date <= as_of])

    def post(self, *entries: Posting, reviewer: str | None = None) -> None:
        """Commit a single event or one atomic close after all applicable checks."""
        if not entries:
            raise ValueError("No events")
        first = entries[0].event
        day = first.effective_date
        if self.history and day < self.history[-1].event.effective_date:
            raise ValueError("Out-of-order posting")
        ids = {x.event.event_id for x in entries}
        if len(ids) != len(entries) or ids & self._journal.keys():
            raise ValueError("Duplicate posting")
        if any(x.event.effective_date != day for x in entries):
            raise ValueError("Posting dates disagree")
        if first.event_type != "CLOSING" and (len(entries) != 1 or _settlement(first)):
            raise ValueError("Closing settlements must post together")
        candidate = balances(self.history + entries)
        if candidate.commitments != self.fund.commitments_at(day):
            raise ValueError("Admitted commitments differ from the closing register")
        results = {
            x.event.event_id: run_tieouts(
                self.fund, x, candidate, history=self.history, batch=entries
            )
            for x in entries
        }
        blocked = [
            r
            for checks in results.values()
            for r in checks
            if r.status == "FAIL" or (r.status == "WARN" and not (reviewer or "").strip())
        ]
        if blocked:
            raise PostingBlocked(blocked)
        self._journal.update((x.event.event_id, x) for x in entries)
        self.checks.update(results)
        if reviewer:
            self.reviews.update(dict.fromkeys(ids, reviewer))

    def record(
        self, event: Event, *, reviewer: str | None = None, recallable_cost: Decimal = ZERO
    ) -> None:
        """Calculate and check an ordinary source event, including subsequent fee credits."""
        state = balances(self.history)
        kind = event.event_type
        if kind == "CALL":
            # A notice issued before inception first has a commitment base on CL1.
            as_of = max(event.event_date, self.fund.terms.initial_closing_date)
            entry = capital_call(event, self.fund.commitments_at(as_of), state.unfunded)
            room = max(ZERO, self.fund.terms.org_expense_cap - state.org_expenses)
            excess = max(ZERO, event.org_expenses - room)
            entry = replace(entry, offset_change=excess)
        elif kind == "FEE" and not _settlement(event):
            entry = fee_entry(self.fund, event, state)
            for line in entry.lines:
                if line.amount > state.unfunded[line.partner_id]:
                    raise OverUnfunded(line.partner_id)
        elif kind == "FEE_OFFSET":
            entry = offset_entry(self.fund, event, self.history, state)
        elif kind == "DISTRIBUTION":
            entry = distribution_entry(self.fund, event, state, recallable_cost=recallable_cost)
        else:
            raise ValueError(f"Unexpected standalone event {kind}")
        self.post(entry, reviewer=reviewer)
        if kind == "FEE" and state.offset_carryforward:
            credit = Event(
                f"{event.event_id}-CREDIT",
                event.effective_date,
                None,
                "FEE_OFFSET",
                "Apply deferred credits",
                None,
                "5.2, 5.3",
                "Gross fee",
            )
            self.record(credit, reviewer=reviewer)

    def recall(self, event_id: str, day: date, amounts: dict[str, Decimal]) -> None:
        """Draw against designated recallable distributions, including rebalancing."""
        state = balances(self.history)
        lines = []
        for p, amount in amounts.items():
            amount = money(amount)
            prior = sum(
                (x.amount_for(p) for x in self.history if x.event.event_type == "RECALL"), ZERO
            )
            cap = money(state.commitments[p] * self.fund.terms.recall_limit)
            if amount <= 0 or prior + amount > min(cap, state.recallable[p]):
                raise ValueError(f"Recall limit exceeded for {p}")
            lines.append(
                AllocationLine(
                    event_id,
                    p,
                    "recall",
                    amount,
                    "Unused recallable balance",
                    state.recallable[p] - prior,
                    "6.7",
                )
            )
        event = Event(
            event_id,
            day,
            None,
            "RECALL",
            "Recall of capital",
            sum(amounts.values(), ZERO),
            "6.7",
            "Recall notice",
        )
        self.post(Posting(event, tuple(lines)))

    def advance_tax(
        self,
        event_id: str,
        day: date,
        taxable_carry: dict[str, Decimal],
        *,
        tax_rate: Decimal | None = None,
    ) -> None:
        """Allocate a prior-year GP tax advance back to each underlying LP's ledger."""
        year = day.year - 1
        if (day - date(year, 12, 31)).days > self.fund.terms.tax_advance_days:
            raise ValueError("Tax advance outside §6.6 window")
        lines = []
        for p, income in taxable_carry.items():
            if any(
                line.source_id == p
                for x in self.history
                if x.event.event_type == "TAX_ADVANCE" and x.event.effective_date.year == day.year
                for line in x.lines
            ):
                raise ValueError(f"Duplicate tax advance for {p} in {year}")
            if not self.fund.partners[p].carry_bearing:
                raise ValueError("Exempt partner has no carry")
            paid = sum(
                (
                    line.amount
                    for x in self.history
                    if x.event.effective_date.year == year
                    for line in x.lines
                    if line.component == "gp_carry" and line.source_id == p
                ),
                ZERO,
            )
            credit = gp_tax_advance(self.fund.terms, income, paid, tax_rate=tax_rate)
            lines.append(
                AllocationLine(
                    event_id,
                    self.fund.gp_id,
                    "tax_advance",
                    credit,
                    "Tax on annual carry income less carry paid",
                    income,
                    "6.6",
                    p,
                )
            )
        event = Event(
            event_id,
            day,
            None,
            "TAX_ADVANCE",
            "GP tax distribution",
            sum((x.amount for x in lines), ZERO),
            "6.6",
            "Annual taxable carry",
        )
        self.post(Posting(event, tuple(lines)))

    def clawbacks(self, *, tax_rate: Decimal | None = None):
        return {
            p: clawback(
                self.fund.terms,
                x.contributions,
                x.distributions,
                x.gp_carry_paid,
                tax_rate=tax_rate,
            )
            for p, x in balances(self.history).ledgers.items()
            if self.fund.partners[p].carry_bearing
        }


def _settlement(event: Event) -> bool:
    return event.event_type in {
        "EQUALIZATION",
        "LATE_INTEREST",
        "REBALANCE",
        "LATE_INTEREST_PAID",
    } or (event.event_type == "FEE" and event.lpa_ref == "5.1(e)")


def replay(fund: Fund, *, through: date = date.max, reviewer: str | None = None) -> Ledger:
    """Apply cash in due-date order. Close capital accounts last on each mark date."""
    ledger = Ledger(fund)
    ordered = sorted(fund.events, key=lambda e: e.effective_date)
    by_day = {d: list(group) for d, group in groupby(ordered, key=lambda e: e.effective_date)}
    marks = {v.as_of_date for v in fund.valuations}
    for day in sorted(by_day.keys() | marks):
        if day > through:
            break
        events = by_day.get(day, [])
        closing = [e for e in events if e.event_type == "CLOSING"]
        closing.extend(e for e in events if _settlement(e))
        if closing:
            ledger.post(*closing_entries(fund, closing, ledger.history), reviewer=reviewer)
        for event in events:
            if event not in closing:
                ledger.record(event, reviewer=reviewer)
        if day in marks:
            ledger.post(quarter_end(fund, day, ledger.history), reviewer=reviewer)
    return ledger
