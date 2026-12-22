"""Trace journal lines using the same historical inputs and rules as the engine."""

from dataclasses import asdict
from datetime import date

from engine.balances import balances
from engine.calcs import (
    DAY,
    fee_offset,
    net_invested_capital,
    period_end,
    quarter_start,
    subsequent_close,
)
from engine.journal import quarter_fees
from engine.models import AllocationLine, Fund, Posting
from engine.money import ZERO

_CENT = "Round each line to the nearest cent, with ties away from zero."
_RECONCILE = _CENT + " Assign residual cents to the largest eligible commitment first."


def _credit(fund, history, event, partner, inputs):
    """The journal separates the quoted credit and its signed rounding correction."""
    state = balances(history)
    fees = quarter_fees(history, event)
    credit = fee_offset(
        fund.terms,
        fees,
        -event.management_fee,
        state.commitments,
        carryforward=state.offset_carryforward,
    )
    inputs.update(
        portfolio_fees=-event.management_fee,
        offset_rate=fund.terms.fee_offset_pct,
        carryforward=state.offset_carryforward,
        total_fees=sum(fees.values(), ZERO),
        commitment=state.commitments[partner],
    )
    start = quarter_start(event.effective_date)
    return {
        "quarter": f"Q{(start.month - 1) // 3 + 1} {start.year}",
        "gross": fees[partner],
        "gross_lpa_ref": "5.1(a)–(d)",
        "pro_rata": credit.pro_rata[partner],
        "residual": credit.residual[partner],
        "offset": credit.applied[partner],
        "net": credit.net[partner],
    }


def build_explanation(
    fund: Fund, history: tuple[Posting, ...], entry: Posting, line: AllocationLine
) -> dict:
    """Use only history before this event or closing batch, even after later approvals."""
    event, partner, component = entry.event, line.partner_id, line.component
    day, terms = event.effective_date, fund.terms
    inputs = {
        "effective_date": day,
        "event_total": event.total_amount,
        "basis": line.basis,
        "basis_value": line.basis_value,
    }
    result = {
        **asdict(line),
        "inputs": inputs,
        "formula": line.basis,
        "rounding": _CENT,
        "rounding_ref": terms.references["rounding"],
    }

    if component == "commitment":
        result["formula"] = "Record the commitment or increase from the closing register."
        result["rounding"] = "The source commitment is already stated in cents."
    elif event.event_type == "CALL":
        weights = fund.commitments_at(max(event.event_date, terms.initial_closing_date))
        inputs.update(
            notice_date=event.event_date,
            purpose_total={
                "investment": event.investments,
                "fund_expense": event.fund_expenses,
                "org_expense": event.org_expenses,
            }[component],
            commitment=weights[partner],
            total_commitments=sum(weights.values(), ZERO),
            partner_call=entry.amount_for(partner),
        )
        result["rounding"] = _RECONCILE + " Cap each purpose at the remaining partner call."
    elif component in {"mgmt_fee", "fee_catch_up"}:
        start = (
            date.fromisoformat(line.source_id)
            if component == "fee_catch_up"
            else quarter_start(day)
        )
        inputs.update(
            quarter_start=start,
            initial_close=terms.initial_closing_date,
            basis_change=period_end(terms),
            commitment=line.basis_value,
            commitment_rate=terms.fee_rate_commitment_period,
            day_basis=terms.day_basis,
        )
        result["formula"] = (
            "Apply the annual rate to the commitment or increase, then divide by four "
            "for a full quarter. For partial periods use actual days divided by the day basis."
        )
        if component == "mgmt_fee":
            inputs.update(
                opening_nic=net_invested_capital(fund, start),
                percentage=fund.percentages_at(day)[partner],
                post_period_rate=terms.fee_rate_post_period,
            )
            result["formula"] += " After the basis change use the partner's share of opening NIC."
            result["rounding"] = _RECONCILE
    elif component in {"fee_offset", "rounding"}:
        result["fee"] = _credit(fund, history, event, partner, inputs)
        result["formula"] = (
            "Allocate available credits in proportion to outstanding fees, capped at those fees. "
            "The offset reduces the fee, so its journal sign is reversed."
        )
        result["rounding"] = _RECONCILE + " Record the adjustment on a separate line."
        if component == "rounding":
            result["formula"] = "Record the pro rata credit less the reconciled credit."
    elif component in {"equalization", "late_interest"}:
        call = next(x.event for x in history if x.event.event_id == line.source_id)
        closing = next(c for c in fund.closings if c.closing_date == day)
        inputs.update(
            prior_call=call.call_amount,
            increase=sum(
                c.amount
                for c in fund.commitments
                if c.partner_id == partner and c.closing_id == closing.closing_id
            ),
            post_close_total=sum(fund.commitments_at(day).values(), ZERO),
        )
        if component == "late_interest":
            cash = subsequent_close(fund, closing, [call])[partner]
            inputs.update(
                equalization=cash.equalization[call.event_id],
                annual_rate=terms.late_closing_interest_rate,
                due_date=call.effective_date,
                days=(day - call.effective_date).days,
                day_basis=terms.day_basis,
            )
            result["rounding"] = "Use the rounded equalization for this call. " + _CENT
    elif component in {"rebalance", "interest_paid"}:
        old = fund.commitments_at(day - DAY)
        inputs.update(commitment=old[partner], pre_close_total=sum(old.values(), ZERO))
        result["formula"] = line.basis + ". A payment to the partner has a negative sign."
        result["rounding"] = _RECONCILE
    elif component == "capital":
        account = next(a for a in entry.accounts if a.partner_id == partner)
        inputs.update(
            roll_forward=asdict(account),
            tiers=asdict(dict(entry.waterfalls)[partner])["tiers"],
        )
        result["formula"] = (
            "Allocate book NAV by Percentage. The partner receives its hypothetical liquidation "
            "share after carry. The GP also receives the accrued carry."
        )
        result["rounding"] = _RECONCILE + " Round carry first within each tier."
    elif event.event_type == "DISTRIBUTION":
        owner = line.source_id if component == "gp_carry" else partner
        waterfall = dict(entry.waterfalls)[owner]
        tier = next(
            t
            for t in waterfall.tiers
            if ("6.2" if t.tier < 0 else terms.references[f"tier_{t.tier + 1}"]) == line.lpa_ref
        )
        inputs.update(
            owner=owner,
            investment_id=event.investment_id,
            gross_share=waterfall.amount,
            prior_ledger=asdict(balances(history).ledgers[owner]),
            tier=asdict(tier),
        )
        result["rounding"] = (
            "Round tier carry to cents, ties away from zero, then deduct loss holdbacks and "
            "tax advances. The partner keeps the rest of the tier."
        )
    return result
