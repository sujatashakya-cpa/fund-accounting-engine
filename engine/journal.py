"""Build auditable postings from rules and input facts, before running controls."""

from collections.abc import Sequence
from dataclasses import replace
from decimal import Decimal

from .balances import Balances
from .calcs import DAY, distribute, fee_offset, gross_fees, quarter_start, subsequent_close
from .models import AllocationLine, Event, Fund, Posting
from .money import ZERO, allocate, money
from .terms import add_months


def closing_entries(
    fund: Fund, events: Sequence[Event], history: Sequence[Posting]
) -> tuple[Posting, ...]:
    """A close and all its settlement legs are one transaction (§3.4)."""
    event = events[0]
    closing = next(c for c in fund.closings if c.closing_id == event.event_id)
    day = closing.closing_date
    old, post = fund.commitments_at(day - DAY), fund.commitments_at(day)
    lines = tuple(
        AllocationLine(
            event.event_id,
            c.partner_id,
            "commitment",
            c.amount,
            "New commitment",
            c.amount,
            "3.1, 3.4(a)",
            c.commitment_id,
        )
        for c in fund.commitments
        if c.closing_id == closing.closing_id
    )
    group = [Posting(event, lines)]
    if not old:
        if len(events) != 1:
            raise ValueError("Unexpected initial closing settlements")
        return tuple(group)
    calls = {x.event.event_id: x.event for x in history if x.event.event_type == "CALL"}
    cash = subsequent_close(fund, closing, list(calls.values()))
    settlement = {e.event_type: e for e in events[1:]}
    expected = {"EQUALIZATION", "LATE_INTEREST", "FEE", "REBALANCE", "LATE_INTEREST_PAID"}
    if set(settlement) != expected or len(events) != 1 + len(expected):
        raise ValueError("Missing or duplicate closing settlements")

    def settlement_posting(kind, e):
        reference = fund.terms.references["fee_catch_up"] if kind == "FEE" else e.lpa_ref
        details = []

        def add(partner, component, value, basis, weight, source=None):
            details.append(
                AllocationLine(
                    e.event_id, partner, component, value, basis, weight, reference, source
                )
            )

        for p, flows in cash.items():
            increase = post[p] - old.get(p, ZERO)
            if kind == "EQUALIZATION":
                for source, value in flows.equalization.items():
                    add(
                        p,
                        "equalization",
                        value,
                        "Call × increase / post-close commitments",
                        increase / sum(post.values()),
                        source,
                    )
            elif kind == "LATE_INTEREST":
                for source, value in flows.interest.items():
                    days = (day - calls[source].effective_date).days
                    add(
                        p,
                        "late_interest",
                        value,
                        "Equalization × annual rate × days / day basis",
                        fund.terms.late_closing_interest_rate * days / fund.terms.day_basis,
                        source,
                    )
            elif kind == "FEE":
                for quarter, value in flows.catch_up.items():
                    add(
                        p,
                        "fee_catch_up",
                        value,
                        "Quarterly fee on increase",
                        increase,
                        quarter.isoformat(),
                    )
            elif p in old:
                weight = old[p] / sum(old.values())
                if kind == "REBALANCE":
                    add(
                        p,
                        "rebalance",
                        -flows.rebalance,
                        "Equalization × pre-close Percentage",
                        weight,
                    )
                else:
                    add(
                        p,
                        "interest_paid",
                        -flows.interest_received,
                        "Interest × pre-close Percentage",
                        weight,
                    )
        if e.total_amount is None:
            e = replace(e, total_amount=sum((line.amount for line in details), ZERO))
        return Posting(e, tuple(details))

    group.extend(settlement_posting(kind, e) for kind, e in settlement.items())
    return tuple(group)


def fee_entry(fund: Fund, event: Event, state: Balances) -> Posting:
    gross = gross_fees(fund, event.effective_date, state.commitments)
    lines = tuple(
        AllocationLine(
            event.event_id,
            p,
            "mgmt_fee",
            amount,
            "Quarter fee on commitment or share of opening NIC",
            state.commitments[p],
            "5.1(a)–(d)",
        )
        for p, amount in gross.items()
    )
    return Posting(event, lines)


def quarter_fees(history: Sequence[Posting], event: Event) -> dict[str, Decimal]:
    quarter = quarter_start(event.effective_date)
    net = {}
    for posting in history:
        if quarter_start(posting.event.effective_date) == quarter:
            for line in posting.lines:
                if line.component in {"mgmt_fee", "fee_offset", "rounding"}:
                    net[line.partner_id] = net.get(line.partner_id, ZERO) + line.amount
    return net


def offset_entry(fund: Fund, event: Event, history: Sequence[Posting], state: Balances) -> Posting:
    """The source is a credit. Its recognized amount is limited to outstanding fees."""
    gross = quarter_fees(history, event)
    result = fee_offset(
        fund.terms,
        gross,
        -event.management_fee,
        state.commitments,
        carryforward=state.offset_carryforward,
    )
    total = sum(gross.values(), ZERO)
    lines = []
    for p, amount in result.pro_rata.items():
        lines.append(
            AllocationLine(
                event.event_id,
                p,
                "fee_offset",
                -amount,
                "Credit × share of fees",
                gross[p] / total if total else ZERO,
                "5.2",
            )
        )
        if result.residual[p]:
            lines.append(
                AllocationLine(
                    event.event_id,
                    p,
                    "rounding",
                    -result.residual[p],
                    "Residual to largest eligible commitment",
                    state.commitments[p],
                    "Spec §6",
                )
            )
    # The workbook gives a signed receipt. Keep it in management_fee, while
    # the posting total reflects only the amount applied against this quarter.
    # A separately supplied GL total is an independent control and must reconcile.
    if event.total_amount is None or event.total_amount == event.management_fee:
        event = replace(event, total_amount=-sum(result.applied.values(), ZERO))
    return Posting(
        event, tuple(lines), offset_change=result.carryforward - state.offset_carryforward
    )


def distribution_entry(
    fund: Fund, event: Event, state: Balances, *, recallable_cost: Decimal = ZERO
) -> Posting:
    """Use equalized investment ownership for the pooled calls in this vehicle."""
    day = event.effective_date
    weights = None
    if event.investment_id:
        inv = fund.investments[event.investment_id]
        # The same partners fund each investment after §3.4 equalization.
        weights = allocate(inv.cost, state.commitments)
    results = distribute(
        fund,
        day,
        event.other,
        state.ledgers,
        investment_weights=weights,
        prior_holdback=state.prior_holdback,
    )
    lines = []
    for p, result in results.items():
        for tier in result.tiers:
            section = "6.2" if tier.tier < 0 else fund.terms.references[f"tier_{tier.tier + 1}"]
            component = {-1: "exempt", 0: "return_of_capital"}.get(tier.tier, "profit")
            lines.append(
                AllocationLine(
                    event.event_id,
                    p,
                    component,
                    tier.lp,
                    "Apportioned proceeds less net tier carry",
                    tier.amount,
                    section,
                    event.investment_id,
                )
            )
            if tier.gp:
                lines.append(
                    AllocationLine(
                        event.event_id,
                        fund.gp_id,
                        "gp_carry",
                        tier.gp,
                        "Tier × GP rate less loss and tax credits",
                        tier.gp_rate,
                        section,
                        p,
                    )
                )
    recall = {}
    if recallable_cost:
        if (
            weights is None
            or not inv.exit_date
            or not inv.exit_date <= day
            or (
                inv.exit_date > add_months(inv.acquisition_date, fund.terms.recall_months)
                or recallable_cost > inv.cost
            )
        ):
            raise ValueError("Ineligible cost recall under §6.7")
        recall = allocate(recallable_cost, weights, state.commitments)
        for p, amount in recall.items():
            cap = money(state.commitments[p] * fund.terms.recall_limit)
            if amount > results[p].lp or state.recallable[p] + amount > cap:
                raise ValueError(f"Recall limit exceeded for {p}")
    return Posting(event, tuple(lines), tuple(results.items()), recallable=tuple(recall.items()))
