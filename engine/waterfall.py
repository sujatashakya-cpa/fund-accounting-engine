"""Per-partner distribution, loss test and clawback (C6–C8)."""

from dataclasses import dataclass, replace
from decimal import Decimal

from .money import ZERO, money, require_decimal
from .terms import FundTerms


@dataclass(frozen=True)
class TierSplit:
    """One tier of one distribution. Tier 0 returns capital, −1 is exempt."""

    tier: int
    amount: Decimal
    lp: Decimal
    gp: Decimal
    gp_rate: Decimal
    holdback: Decimal = ZERO
    tax_advance_used: Decimal = ZERO


@dataclass(frozen=True)
class WaterfallResult:
    """The partner's own share is lp, even for the GP's exempt commitment."""

    tiers: tuple[TierSplit, ...]

    @property
    def amount(self) -> Decimal:
        return sum((t.amount for t in self.tiers), ZERO)

    @property
    def lp(self) -> Decimal:
        return sum((t.lp for t in self.tiers), ZERO)

    @property
    def gp(self) -> Decimal:
        return sum((t.gp for t in self.tiers), ZERO)

    @property
    def returned_capital(self) -> Decimal:
        return sum((t.lp for t in self.tiers if t.tier == 0), ZERO)

    @property
    def holdback(self) -> Decimal:
        return sum((t.holdback for t in self.tiers), ZERO)

    @property
    def tax_advance_used(self) -> Decimal:
        return sum((t.tax_advance_used for t in self.tiers), ZERO)


@dataclass(frozen=True)
class LossResult:
    shortfall: Decimal
    lp: Decimal
    gp: Decimal


@dataclass(frozen=True)
class ClawbackResult:
    recomputed_carry: Decimal
    excess: Decimal
    cap: Decimal
    clawback: Decimal


def _cash(value: Decimal) -> Decimal:
    if require_decimal(value) < ZERO:
        raise ValueError("Expected a nonnegative cash amount")
    return money(value)


def waterfall(
    terms: FundTerms,
    contributions: Decimal,
    amount: Decimal,
    *,
    prior_distributions: Decimal = ZERO,
    carry_bearing: bool = True,
    holdback: Decimal = ZERO,
    tax_advances: Decimal = ZERO,
    prior_returned_capital: Decimal | None = None,
) -> WaterfallResult:
    """C6, §§6.2–6.3. Split this payment against a cumulative gross ledger.

    Prior distributions include both sides and tax advances already paid,
    excluding rebalancing. Supply prior_returned_capital from §6.3(a) if
    contributions increased after profit distributions began. Otherwise the
    first dollars of prior distributions are treated as returned capital.
    """
    contributions = _cash(contributions)
    remaining = _cash(amount)
    distributed = _cash(prior_distributions)
    returned = distributed if prior_returned_capital is None else _cash(prior_returned_capital)
    if returned > distributed:
        raise ValueError("Returned capital exceeds prior distributions")

    splits = []
    if not carry_bearing and remaining:
        splits.append(TierSplit(-1, remaining, remaining, ZERO, ZERO))
        remaining = ZERO
    for tier, (multiple, rate) in enumerate(terms.waterfall_tiers):
        if not remaining:
            break
        tranche = remaining
        if multiple is not None:
            used = returned if tier == 0 else distributed
            available = money(contributions * multiple) - used
            if available <= ZERO:
                continue
            tranche = min(remaining, available)
        # Rounding the carry first gives the LP the balancing cent in this tier.
        carry = money(tranche * rate)
        splits.append(TierSplit(tier, tranche, tranche - carry, carry, rate))
        distributed += tranche
        remaining -= tranche
    if remaining:
        raise ValueError("Waterfall tiers do not cover the distribution")
    return adjust_carry(
        WaterfallResult(tuple(splits)), holdback=holdback, tax_advances=tax_advances
    )


def adjust_carry(
    result: WaterfallResult,
    *,
    holdback: Decimal = ZERO,
    tax_advances: Decimal = ZERO,
) -> WaterfallResult:
    """Apply the LP's share of the fund-wide loss test, then §6.6 advances.

    Consume the credits in tier order. Only tax_advance_used reduces the
    outstanding advance. Proceeds diverted from the GP stay with the LP.
    """
    holdback = _cash(holdback)
    tax_advances = _cash(tax_advances)
    if not holdback and not tax_advances:
        return result
    adjusted = []
    for tier in result.tiers:
        held = min(tier.gp, holdback)
        used = min(tier.gp - held, tax_advances)
        adjusted.append(
            replace(
                tier,
                lp=tier.lp + held + used,
                gp=tier.gp - held - used,
                holdback=tier.holdback + held,
                tax_advance_used=tier.tax_advance_used + used,
            )
        )
        holdback -= held
        tax_advances -= used
    return WaterfallResult(tuple(adjusted))


def unrealized_loss_test(
    terms: FundTerms,
    remaining_cost: Decimal,
    fair_value: Decimal,
    carry: Decimal,
    *,
    prior_holdback: Decimal = ZERO,
) -> LossResult:
    """C7, §6.4. Test the remaining portfolio once for all LPs together.

    Prior amounts already diverted to cover this shortfall count towards it.
    """
    required = money(_cash(remaining_cost) * terms.unrealized_loss_test)
    shortfall = max(ZERO, required - _cash(fair_value) - _cash(prior_holdback))
    carry = _cash(carry)
    diverted = min(shortfall, carry)
    return LossResult(shortfall, diverted, carry - diverted)


def _tax_rate(terms: FundTerms, rate: Decimal | None) -> Decimal:
    rate = terms.gp_tax_rate_assumption if rate is None else require_decimal(rate)
    if not ZERO <= rate <= 1:
        raise ValueError("Tax rate must be between 0 and 1")
    return rate


def gp_tax_advance(
    terms: FundTerms,
    taxable_carry_income: Decimal,
    carry_paid: Decimal,
    *,
    tax_rate: Decimal | None = None,
) -> Decimal:
    """§6.6 tax distribution for a year, net of carry paid that year."""
    tax = require_decimal(taxable_carry_income) * _tax_rate(terms, tax_rate)
    return max(ZERO, money(tax - _cash(carry_paid)))


def clawback(
    terms: FundTerms,
    contributions: Decimal,
    distributions: Decimal,
    carry_received: Decimal,
    *,
    tax_rate: Decimal | None = None,
    carry_bearing: bool = True,
) -> ClawbackResult:
    """C8, §8.3. Recompute on lifetime gross totals separately for each LP."""
    received = _cash(carry_received)
    recomputed = waterfall(terms, contributions, distributions, carry_bearing=carry_bearing).gp
    excess = max(ZERO, received - recomputed)
    cap = money(received * (1 - _tax_rate(terms, tax_rate)))
    return ClawbackResult(recomputed, excess, cap, min(excess, cap))
