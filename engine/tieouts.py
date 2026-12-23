"""Spec §8. Every event gets a result for every control, including explicit N/A."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from itertools import combinations

from .balances import Balances
from .calcs import DAY, hypothetical_liquidation, period_end
from .journal import quarter_fees
from .models import Fund, Posting
from .money import CENT, ZERO, allocate, money


@dataclass(frozen=True)
class TieOutResult:
    check_id: str
    event_id: str
    expected: Decimal | None
    actual: Decimal | None
    status: str
    detail: str = ""

    @property
    def difference(self) -> Decimal | None:
        if self.actual is not None and self.expected is not None:
            return self.actual - self.expected
        return None


class PostingBlocked(ValueError):
    def __init__(self, results):
        self.results = tuple(results)
        super().__init__(
            ", ".join(f"{r.event_id} {r.check_id} {r.status} {r.detail}" for r in results)
        )


def _portfolio_gains(fund: Fund, day: date) -> Decimal:
    """Independent of cash movements. A sale replaces the last unrealized mark."""
    gains = sum((fv - cost for cost, fv in fund.holdings_at(day).values()), ZERO)
    for inv in fund.investments.values():
        if inv.exit_date and inv.exit_date <= day:
            gains += (inv.proceeds or ZERO) - inv.cost
    return gains


def run_tieouts(
    fund: Fund,
    posting: Posting,
    state: Balances,
    *,
    history: Sequence[Posting] = (),
    batch: Sequence[Posting] = (),
) -> tuple[TieOutResult, ...]:
    """Check a candidate state. The legs of a closing share one post-settlement state."""
    event = posting.event
    kind, day = event.event_type, event.effective_date
    checks = {
        n: TieOutResult(f"TO-{n:02}", event.event_id, None, None, "N/A") for n in range(1, 14)
    }

    def check(n, expected, actual, detail="", *, ok=None):
        if ok is None:
            ok = actual == expected
        status = "PASS" if ok else ("WARN" if n in (11, 12) else "FAIL")
        # Preserve the first break in each control, including the offending partner.
        if checks[n].status not in {"FAIL", "WARN"}:
            checks[n] = TieOutResult(f"TO-{n:02}", event.event_id, expected, actual, status, detail)

    check(1, event.total_amount, sum((line.amount for line in posting.lines), ZERO))
    for line in posting.lines:
        if line.event_id != event.event_id or line.partner_id not in state.commitments:
            check(1, None, line.amount, "Invalid line identity", ok=False)
        if line.amount != money(line.amount):
            check(1, money(line.amount), line.amount, "Sub-cent allocation")
    pct = (sum(state.percentages.values(), ZERO) * 100).quantize(Decimal("0.000001"))
    check(2, Decimal("100.000000"), pct)
    for p, commitment in state.commitments.items():
        called = state.contributions[p] - state.fee_catch_up[p]
        expected = commitment - called + state.recallable[p]
        actual = state.unfunded[p]
        check(3, expected, actual, p, ok=actual == expected and actual >= 0)

    group = batch or (posting,)
    if any(x.event.event_type == "CLOSING" for x in group):
        total = sum(state.net_contributions.values(), ZERO)
        old = fund.commitments_at(day - DAY)
        for p, c in state.commitments.items():
            target = money(c * total / sum(state.commitments.values()))
            # A new LP funds each prior call separately. Account only for provable
            # per-line rounding, e.g. LP12's -$0.01. Never waive a blanket tolerance.
            if p not in old:
                per_call = sum(
                    (
                        money(x.event.call_amount * c / sum(state.commitments.values()))
                        for x in history
                        if x.event.event_type == "CALL"
                    ),
                    ZERO,
                )
                if abs(per_call - target) <= Decimal("0.05"):
                    target = per_call
            check(4, target, state.net_contributions[p], p)
        if old:
            legs = {x.event.event_type: sum((y.amount for y in x.lines), ZERO) for x in group}
            for source, use in (
                ("EQUALIZATION", "REBALANCE"),
                ("LATE_INTEREST", "LATE_INTEREST_PAID"),
            ):
                check(
                    5,
                    legs.get(source),
                    -legs[use] if use in legs else None,
                    source,
                    ok=source in legs and use in legs and legs[source] == -legs[use],
                )

    if kind in {"FEE", "FEE_OFFSET"}:
        actual = sum((line.amount for line in posting.lines), ZERO)
        check(6, event.total_amount, actual, "Fee GL")
        for line in posting.lines:
            if (
                line.partner_id not in fund.partners
                or not fund.partners[line.partner_id].fee_paying
            ):
                check(6, ZERO, line.amount, line.partner_id)
        if kind == "FEE" and event.management_fee:
            check(6, event.management_fee, actual, "Fee purpose")
        if kind == "FEE_OFFSET":
            outstanding = quarter_fees(history, event)
            for p in {line.partner_id for line in posting.lines}:
                applied = -posting.amount_for(p)
                gross = outstanding.get(p, ZERO)
                check(6, gross, applied, p, ok=ZERO <= applied <= gross)
            check(
                6,
                ZERO,
                state.offset_carryforward,
                "Deferred credit",
                ok=state.offset_carryforward >= 0,
            )

    if kind in {"DISTRIBUTION", "VALUATION"}:
        distinct = {p for p, _ in posting.waterfalls}
        check(
            7, Decimal(len(posting.waterfalls)), Decimal(len(distinct)), "Unique waterfall ledgers"
        )
        carry = sum((r.gp for _, r in posting.waterfalls), ZERO)
        check(7, event.total_amount, sum((r.amount for _, r in posting.waterfalls), ZERO))
        for p, result in posting.waterfalls:
            for tier in result.tiers:
                check(7, tier.amount, tier.lp + tier.gp, f"{p} tier {tier.tier}")
            check(7, result.lp + (carry if p == fund.gp_id else ZERO), posting.amount_for(p), p)
    if kind == "VALUATION":
        # Independent of the cash + fair value method used to create the entry.
        # Net contributions exclude fees, which are funded and expensed together.
        gains = _portfolio_gains(fund, day)
        nav = (
            sum(state.net_contributions.values(), ZERO)
            - state.expenses
            + gains
            - sum(state.cash_distributed.values(), ZERO)
        )
        check(8, nav, sum((a.closing for a in posting.accounts), ZERO))
        previous = next((x.accounts for x in reversed(history) if x.accounts), ())
        opening = {a.partner_id: a.closing for a in previous}
        prior_gains = _portfolio_gains(fund, previous[0].period_end) if previous else ZERO
        check(
            9,
            gains - prior_gains,
            sum((a.income_alloc for a in posting.accounts), ZERO),
            "Realized and unrealized income",
        )
        shares = allocate(nav, state.commitments)
        expected_carry = ZERO
        for p, amount in shares.items():
            ledger = state.ledgers[p]
            expected_carry += hypothetical_liquidation(
                fund.terms,
                ledger.contributions,
                amount,
                prior_distributions=ledger.distributions,
                prior_returned_capital=ledger.returned_capital,
                tax_advances=ledger.tax_advances,
                carry_bearing=fund.partners[p].carry_bearing,
            ).gp
        partners = {a.partner_id for a in posting.accounts}
        check(
            9,
            Decimal(len(shares)),
            Decimal(len(partners)),
            "One account per partner",
            ok=partners == shares.keys() and len(partners) == len(posting.accounts),
        )
        for account in posting.accounts:
            p = account.partner_id
            check(9, opening.get(p, ZERO), account.opening, p)
            check(9, account.rolled, account.closing, p)
            check(9, posting.amount_for(p), account.closing, p)
            check(10, expected_carry if p == fund.gp_id else ZERO, account.accrued_carry, p)

        # Compare cash paid independently of the waterfall basis so an omitted
        # fee cannot make otherwise comparable partners appear different.
        paid_in = dict(state.net_contributions)
        if history:
            for entry in history:
                if entry.event.event_type in {"FEE", "FEE_OFFSET"}:
                    for line in entry.lines:
                        paid_in[line.partner_id] += line.amount
        else:
            for p in paid_in:
                paid_in[p] += state.fees[p]

        per_million = {}
        for p, result in posting.waterfalls:
            if fund.partners[p].carry_bearing:
                commitment = state.commitments[p]
                per_million[p] = tuple(
                    value * 1_000_000 / commitment
                    for value in (paid_in[p], result.amount, result.gp)
                )

        for left, right in combinations(per_million, 2):
            paid, value, borne = per_million[left]
            other_paid, other_value, other_borne = per_million[right]
            if abs(paid - other_paid) <= CENT and abs(value - other_value) <= CENT:
                check(
                    13, borne, other_borne, f"{left} vs {right} per $1M",
                    ok=abs(borne - other_borne) <= CENT,
                )

    if kind == "CALL":
        cap = fund.terms.org_expense_cap
        requested = state.org_expenses + posting.offset_change
        check(11, cap, requested, "Organizational expense cap", ok=requested <= cap)
        if event.investments:
            threshold = money(sum(state.commitments.values()) * fund.terms.investment_limit)
            previous = {x.event.event_id for x in history if x.event.event_type == "CALL"}
            purchases = list(fund.investments.values())
            current = [i for i in purchases if i.funded_by == event.event_id]
            for company in {i.company for i in current}:
                prior = sum(
                    (i.cost for i in purchases if i.company == company and i.funded_by in previous),
                    ZERO,
                )
                exposure = prior + sum(i.cost for i in current if i.company == company)
                check(12, threshold, exposure, "Company concentration", ok=exposure <= threshold)
                if day >= period_end(fund.terms) and not prior:
                    check(12, ZERO, exposure, "New investment after commitment period")
            if not current:
                check(
                    12,
                    threshold,
                    event.investments,
                    "Unidentified investment",
                    ok=event.investments <= threshold and day < period_end(fund.terms),
                )
    return tuple(checks.values())
