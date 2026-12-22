"""Source records and immutable journal entries for a single vehicle (spec §5)."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from .money import ZERO, require_decimal
from .terms import FundTerms

if TYPE_CHECKING:
    from .waterfall import WaterfallResult


@dataclass(frozen=True)
class Partner:
    partner_id: str
    name: str
    partner_type: str
    tax_status: str
    fee_paying: bool
    carry_bearing: bool
    is_gp: bool
    is_affiliated: bool


@dataclass(frozen=True)
class Commitment:
    commitment_id: str
    partner_id: str
    closing_id: str
    closing_date: date
    amount: Decimal


@dataclass(frozen=True)
class Closing:
    closing_id: str
    closing_date: date
    closing_number: int


@dataclass(frozen=True)
class Investment:
    investment_id: str
    company: str
    sector: str
    instrument: str
    acquisition_date: date
    cost: Decimal
    funded_by: str
    status: str
    exit_date: date | None = None
    proceeds: Decimal | None = None

    def held_at(self, as_of: date) -> bool:
        return self.acquisition_date <= as_of and (
            self.exit_date > as_of if self.exit_date else self.status == "held"
        )


@dataclass(frozen=True)
class Valuation:
    investment_id: str
    as_of_date: date
    fair_value: Decimal
    method: str
    approved_by: str | None = None


@dataclass(frozen=True)
class Event:
    event_id: str
    event_date: date
    due_date: date | None
    event_type: str
    description: str
    total_amount: Decimal | None
    lpa_ref: str
    basis: str
    investments: Decimal = ZERO
    org_expenses: Decimal = ZERO
    fund_expenses: Decimal = ZERO
    management_fee: Decimal = ZERO
    other: Decimal = ZERO
    investment_id: str | None = None

    @property
    def effective_date(self) -> date:
        return self.due_date or self.event_date

    @property
    def call_amount(self) -> Decimal:
        return self.investments + self.org_expenses + self.fund_expenses


@dataclass(frozen=True)
class Fund:
    terms: FundTerms
    partners: dict[str, Partner]
    commitments: tuple[Commitment, ...]
    closings: tuple[Closing, ...]
    investments: dict[str, Investment]
    valuations: tuple[Valuation, ...]
    events: tuple[Event, ...]

    @property
    def gp_id(self) -> str:
        return next(p for p, partner in self.partners.items() if partner.is_gp)

    def commitments_at(self, as_of: date) -> dict[str, Decimal]:
        active = {}
        for c in self.commitments:
            if c.closing_date <= as_of:
                active[c.partner_id] = active.get(c.partner_id, ZERO) + c.amount
        return active

    def percentages_at(self, as_of: date) -> dict[str, Decimal]:
        amounts = self.commitments_at(as_of)
        total = sum(amounts.values(), ZERO)
        return {p: amount / total for p, amount in amounts.items()}

    def holdings_at(self, as_of: date) -> dict[str, tuple[Decimal, Decimal]]:
        """Cost and latest mark on or before as_of. Use cost until the first mark."""
        marks = {}
        for v in self.valuations:
            if v.as_of_date <= as_of and (
                v.investment_id not in marks or marks[v.investment_id].as_of_date < v.as_of_date
            ):
                marks[v.investment_id] = v
        return {
            i: (
                inv.cost,
                marks[i].fair_value
                if i in marks and marks[i].as_of_date >= inv.acquisition_date
                else inv.cost,
            )
            for i, inv in self.investments.items()
            if inv.held_at(as_of)
        }


@dataclass(frozen=True)
class AllocationLine:
    event_id: str
    partner_id: str
    component: str
    amount: Decimal
    basis: str
    basis_value: Decimal
    lpa_ref: str
    source_id: str | None = None

    def __post_init__(self):
        require_decimal(self.amount)
        require_decimal(self.basis_value)


@dataclass(frozen=True)
class Posting:
    event: Event
    lines: tuple[AllocationLine, ...]
    waterfalls: tuple[tuple[str, "WaterfallResult"], ...] = ()
    offset_change: Decimal = ZERO
    accounts: tuple["CapitalAccount", ...] = ()
    recallable: tuple[tuple[str, Decimal], ...] = ()

    def amount_for(self, partner_id: str) -> Decimal:
        return sum((line.amount for line in self.lines if line.partner_id == partner_id), ZERO)


@dataclass(frozen=True)
class CapitalAccount:
    partner_id: str
    period_end: date
    opening: Decimal
    contributions: Decimal
    distributions: Decimal
    fee_alloc: Decimal
    expense_alloc: Decimal
    income_alloc: Decimal
    accrued_carry: Decimal
    closing: Decimal

    @property
    def rolled(self) -> Decimal:
        return (
            self.opening
            + self.contributions
            - self.distributions
            - self.fee_alloc
            - self.expense_alloc
            + self.income_alloc
        )
