"""Fund I rules C1–C8. All amounts are in dollars, rates are fractions."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from .models import AllocationLine, Closing, Event, Fund, Posting
from .money import ZERO, allocate, money, reconcile, require_decimal
from .terms import FundTerms, add_months
from .waterfall import (
    WaterfallResult,
    adjust_carry,
    clawback,
    gp_tax_advance,
    unrealized_loss_test,
    waterfall,
)

__all__ = [
    "capital_call",
    "clawback",
    "distribute",
    "fee_offset",
    "gp_tax_advance",
    "hypothetical_liquidation",
    "management_fee",
    "net_invested_capital",
    "subsequent_close",
    "unrealized_loss_test",
    "waterfall",
]

Amounts = Mapping[str, Decimal]
DAY = timedelta(days=1)


class OverUnfunded(ValueError):
    code = "OVER_UNFUNDED"

    def __init__(self, partner_id: str):
        self.partner_id = partner_id
        super().__init__(f"{self.code} {partner_id}")


def capital_call(event: Event, commitments: Amounts, unfunded: Amounts) -> Posting:
    """C1. Allocate the non-fee notice, then split its purposes without losing cents."""
    if event.management_fee or event.other:
        raise ValueError("Post management fees separately from investment and expense calls")
    components = {
        "org_expense": event.org_expenses,
        "fund_expense": event.fund_expenses,
        "investment": event.investments,
    }
    if any(require_decimal(x) < 0 for x in components.values()) or not event.call_amount:
        raise ValueError("Invalid call purposes")
    shares = allocate(event.call_amount, commitments)
    for p, amount in shares.items():
        if amount > unfunded[p]:
            raise OverUnfunded(p)
    total = sum(commitments.values(), ZERO)
    lines = []
    for component, amount in components.items():
        if not amount:
            continue
        portions = allocate(amount, commitments, limits=shares)
        for p, value in portions.items():
            shares[p] -= value
            lines.append(
                AllocationLine(
                    event.event_id,
                    p,
                    component,
                    value,
                    "Purpose × Percentage, reconciled to partner call",
                    commitments[p] / total,
                    "3.3, 4.2",
                )
            )
    return Posting(event, tuple(lines))


def quarter_start(day: date) -> date:
    return date(day.year, (day.month - 1) // 3 * 3 + 1, 1)


def period_end(terms: FundTerms) -> date:
    """First date of the post-commitment fee basis."""
    return add_months(terms.initial_closing_date, terms.commitment_period_years * 12)


def net_invested_capital(fund: Fund, as_of: date) -> Decimal:
    """§5.1(b). Below the write-down threshold, exclude the written-down amount."""
    return sum(
        (
            fv if fv < cost * fund.terms.nic_write_down_threshold else cost
            for cost, fv in fund.holdings_at(as_of).values()
        ),
        ZERO,
    )


def _quarter_fee(
    terms: FundTerms, commitment: Decimal, quarter: date, nic_share: Decimal | None
) -> Decimal:
    start = quarter_start(quarter)
    stop = add_months(start, 3)  # exclusive
    anniversary = period_end(terms)
    fee = ZERO
    for begin, end, base, rate in (
        (
            max(start, terms.initial_closing_date),
            min(stop, anniversary),
            commitment,
            terms.fee_rate_commitment_period,
        ),
        (max(start, anniversary), stop, nic_share, terms.fee_rate_post_period),
    ):
        if begin >= end:
            continue
        if base is None or require_decimal(base) < 0:
            raise ValueError("Missing or negative fee basis")
        annual = base * rate
        if begin == start and end == stop:
            fee += annual / 4
        else:
            fee += annual * (end - begin).days / terms.day_basis
    return fee


def management_fee(
    terms: FundTerms, commitment: Decimal, quarter: date, *, nic_share: Decimal | None = None
) -> Decimal:
    """C2. Single fee-paying partner, including a possible mid-quarter basis change."""
    return money(_quarter_fee(terms, commitment, quarter, nic_share))


def gross_fees(fund: Fund, quarter: date, commitments: Amounts) -> dict[str, Decimal]:
    nic = net_invested_capital(fund, quarter_start(quarter))
    total = sum(commitments.values(), ZERO)
    raw = {
        p: _quarter_fee(fund.terms, c, quarter, nic * c / total)
        for p, c in commitments.items()
        if fund.partners[p].fee_paying
    }
    return reconcile(raw, sum(raw.values(), ZERO), commitments)


@dataclass(frozen=True)
class FeeOffset:
    # The journal records the pro rata credit and the §6 rounding adjustment separately.
    pro_rata: dict[str, Decimal]
    residual: dict[str, Decimal]
    applied: dict[str, Decimal]
    carryforward: Decimal
    net_before_residual: dict[str, Decimal]
    net: dict[str, Decimal]


def fee_offset(
    terms: FundTerms,
    gross: Amounts,
    portfolio_fees: Decimal,
    commitments: Amounts,
    *,
    carryforward: Decimal = ZERO,
) -> FeeOffset:
    """C3. An existing credit is already at its effective rate."""
    if require_decimal(portfolio_fees) < 0 or require_decimal(carryforward) < 0:
        raise ValueError("Negative fee credit")
    available = money(portfolio_fees * terms.fee_offset_pct + carryforward)
    total = sum(gross.values(), ZERO)
    used = min(available, total)
    quoted = {p: money(used * fee / total) if total else ZERO for p, fee in gross.items()}
    applied = allocate(used, gross, commitments, limits=gross)
    return FeeOffset(
        pro_rata=quoted,
        residual={p: applied[p] - quoted[p] for p in gross},
        applied=applied,
        carryforward=available - used,
        net_before_residual={p: gross[p] - quoted[p] for p in gross},
        net={p: gross[p] - applied[p] for p in gross},
    )


@dataclass(frozen=True)
class ClosingCash:
    equalization: dict[str, Decimal]
    interest: dict[str, Decimal]
    catch_up: dict[date, Decimal]
    rebalance: Decimal
    interest_received: Decimal

    @property
    def net_receipt(self) -> Decimal:
        return (
            self.rebalance
            + self.interest_received
            - sum(self.equalization.values(), ZERO)
            - sum(self.interest.values(), ZERO)
            - sum(self.catch_up.values(), ZERO)
        )


def subsequent_close(
    fund: Fund, closing: Closing, prior_calls: Sequence[Event]
) -> dict[str, ClosingCash]:
    """C4. Round each new commitment's call line, then redistribute the actual receipts."""
    terms, day = fund.terms, closing.closing_date
    old, post = fund.commitments_at(day - DAY), fund.commitments_at(day)
    total = sum(post.values(), ZERO)
    if not old or day > terms.final_closing_deadline or total > terms.hard_cap:
        raise ValueError("Invalid subsequent close")
    eq, interest, catch_up = {}, {}, {}
    for p, commitment in post.items():
        eq[p], interest[p], catch_up[p] = {}, {}, {}
        increase = commitment - old.get(p, ZERO)
        if not increase:
            continue
        for call in prior_calls:
            if call.event_type != "CALL" or call.effective_date >= day:
                continue
            days = (day - call.effective_date).days
            share = money(call.call_amount * increase / total)
            eq[p][call.event_id] = share
            interest[p][call.event_id] = money(
                share * terms.late_closing_interest_rate * days / terms.day_basis
            )
        if fund.partners[p].fee_paying:
            q = quarter_start(terms.initial_closing_date)
            while q < day:  # on the first of a quarter the regular fee includes the increase
                catch_up[p][q] = management_fee(terms, increase, q)
                q = add_months(q, 3)
    principal = allocate(sum((v for rows in eq.values() for v in rows.values()), ZERO), old)
    payout = allocate(sum((v for rows in interest.values() for v in rows.values()), ZERO), old)
    return {
        p: ClosingCash(eq[p], interest[p], catch_up[p], principal.get(p, ZERO), payout.get(p, ZERO))
        for p in post
    }


@dataclass(frozen=True)
class WaterfallLedger:
    contributions: Decimal = ZERO
    distributions: Decimal = ZERO
    returned_capital: Decimal | None = None
    gp_carry_paid: Decimal = ZERO
    tax_advances: Decimal = ZERO


def distribute(
    fund: Fund,
    as_of: date,
    amount: Decimal,
    ledgers: Mapping[str, WaterfallLedger],
    *,
    investment_weights: Amounts | None = None,
    prior_holdback: Decimal = ZERO,
    liquidation: bool = False,
) -> dict[str, WaterfallResult]:
    """C6. Split the gross proceeds first. Apply C7 just once to the remaining portfolio."""
    commitments = fund.commitments_at(as_of)
    weights = commitments if investment_weights is None else investment_weights
    if not weights.keys() <= commitments.keys():
        raise ValueError("Unknown distribution participant")
    gross = allocate(amount, weights, commitments)
    results = {}
    for p, share in gross.items():
        ledger = ledgers[p]
        results[p] = waterfall(
            fund.terms,
            ledger.contributions,
            share,
            prior_distributions=ledger.distributions,
            prior_returned_capital=ledger.returned_capital,
            carry_bearing=fund.partners[p].carry_bearing,
        )
    remaining = {} if liquidation else fund.holdings_at(as_of)
    carry = {p: result.gp for p, result in results.items()}
    loss = unrealized_loss_test(
        fund.terms,
        sum((c for c, _ in remaining.values()), ZERO),
        sum((v for _, v in remaining.values()), ZERO),
        sum(carry.values(), ZERO),
        prior_holdback=prior_holdback,
    )
    credits = allocate(loss.lp, carry, commitments, limits=carry)
    return {
        p: adjust_carry(r, holdback=credits[p], tax_advances=ledgers[p].tax_advances)
        for p, r in results.items()
    }


def hypothetical_liquidation(
    terms: FundTerms, contributions: Decimal, nav: Decimal, **ledger_inputs
) -> WaterfallResult:
    """C5. A single LP's share of book NAV. The hypothetical sale leaves no holdings."""
    return waterfall(terms, contributions, nav, **ledger_inputs)
