"""Typed economics and citations from the Terms sheet and supplemental LPA terms."""

import re
import tomllib
from calendar import monthrange
from collections.abc import Mapping
from dataclasses import dataclass, fields
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from types import MappingProxyType

from openpyxl import load_workbook

from .money import money

DEFAULT_WORKBOOK = Path(__file__).resolve().parents[1] / "docs" / "Fund I Sample Data v0.1.xlsx"
SUPPLEMENT = Path(__file__).with_name("supplemental_terms.toml")
Tier = tuple[Decimal | None, Decimal]


def add_months(start: date, months: int) -> date:
    year, month = divmod(start.year * 12 + start.month - 1 + months, 12)
    return date(year, month + 1, min(start.day, monthrange(year, month + 1)[1]))


def cell_date(value) -> date:
    if isinstance(value, datetime):
        return value.date()
    return value if isinstance(value, date) else date.fromisoformat(str(value))


def cell_decimal(value) -> Decimal:
    """Convert openpyxl numbers at the input boundary, before any arithmetic."""
    try:
        number = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(f"Invalid numeric cell {value!r}") from exc
    if not number.is_finite():
        raise ValueError(f"Non-finite numeric cell {value!r}")
    return number


@dataclass(frozen=True)
class FundTerms:
    initial_closing_date: date
    second_closing_date: date
    closing_window_months: int
    hard_cap: Decimal
    commitment_period_years: int
    fee_rate_commitment_period: Decimal
    fee_rate_post_period: Decimal
    fee_timing: str
    day_count: str
    fee_exempt_partners: tuple[str, ...]
    fee_offset_pct: Decimal
    org_expense_cap: Decimal
    late_closing_interest_rate: Decimal
    waterfall_tiers: tuple[Tier, ...]
    carry_exempt_partners: tuple[str, ...]
    unrealized_loss_test: Decimal
    recall_limit: Decimal
    recall_months: int
    gp_tax_rate_assumption: Decimal
    tax_advance_days: int
    investment_limit: Decimal
    nic_write_down_threshold: Decimal
    rounding: str
    references: Mapping[str, str]

    @property
    def final_closing_deadline(self) -> date:
        return add_months(self.initial_closing_date, self.closing_window_months)

    @property
    def day_basis(self) -> int:
        return int(self.day_count.split("/")[1])

    def __post_init__(self):
        for item in fields(self):
            key = item.name
            if key != "references" and not self.references.get(key, "").strip():
                raise ValueError(f"Missing LPA reference for {key}")
            if item.type is Decimal:
                value = getattr(self, key)
                bound = (
                    None if key in {"org_expense_cap", "hard_cap", "unrealized_loss_test"} else 1
                )
                if (
                    not isinstance(value, Decimal)
                    or not value.is_finite()
                    or value < 0
                    or (bound is not None and value > bound)
                ):
                    raise ValueError(f"Invalid term {key}")
            if item.type is int and (
                type(getattr(self, key)) is not int or getattr(self, key) <= 0
            ):
                raise ValueError(f"Expected positive integer {key}")
        if not self.initial_closing_date < self.second_closing_date <= self.final_closing_deadline:
            raise ValueError("Second closing outside the permitted closing window")
        if self.fee_timing != "quarterly_in_advance" or self.rounding != ROUND_HALF_UP:
            raise ValueError("Unsupported fee timing or rounding convention")
        if not re.fullmatch(r"actual/[1-9]\d*", self.day_count):
            raise ValueError("Invalid day_count")
        previous = Decimal(0)
        for i, (limit, rate) in enumerate(self.waterfall_tiers):
            if not 0 <= rate <= 1 or (limit is None) != (i == len(self.waterfall_tiers) - 1):
                raise ValueError("Invalid waterfall tiers")
            if limit is not None:
                if limit <= previous:
                    raise ValueError("Waterfall thresholds must be strictly increasing")
                previous = limit
        if not self.waterfall_tiers or self.waterfall_tiers[0] != (1, 0):
            raise ValueError("Expected return of capital as first tier")


def _tier(text: str) -> Tier:
    match = re.fullmatch(r"(?:RoC )?([\d.]+)/([\d.]+) (?:to ([\d.]+)x|thereafter)", text)
    if not match:
        raise ValueError(f"Invalid waterfall tier {text!r}")
    lp, gp, multiple = match.groups()
    if cell_decimal(lp) + cell_decimal(gp) != 100:
        raise ValueError(f"Waterfall split must total 100% in {text!r}")
    return cell_decimal(multiple) if multiple else None, cell_decimal(gp) / 100


def read_terms(sheet) -> FundTerms:
    """Read the v0.1 sheet. Keep the individual tier citations after parsing."""
    rows = sheet.iter_rows(min_row=4, values_only=True)
    if next(rows) != ("Parameter", "Value", "Unit", "LPA ref"):
        raise ValueError("Unexpected Terms header")
    with SUPPLEMENT.open("rb") as config:
        supplemental = tomllib.load(config, parse_float=Decimal)
    values = {key: item["value"] for key, item in supplemental.items()}
    refs = {key: item["lpa_ref"] for key, item in supplemental.items()}
    for key, value, unit, ref in rows:
        if key is None and value is None:
            continue
        if not key or key in values:
            raise ValueError(f"Missing or duplicate term {key!r}")
        if value is None or not str(value).strip() or not ref or not str(ref).strip():
            raise ValueError(f"Missing value or LPA reference for {key}")
        values[key], refs[key] = value, str(ref)
        if key == "recall_limit":
            match = re.search(r"within (\d+) months", str(unit))
            if not match:
                raise ValueError("Missing recall window")
            values["recall_months"], refs["recall_months"] = int(match[1]), str(ref)

    tiers = ["tier_1", "tier_2", "tier_3", "tier_4"]
    required = {item.name for item in fields(FundTerms)} - {"references", "waterfall_tiers"}
    if invalid := (required | set(tiers)) ^ values.keys():
        raise ValueError(f"Missing or unexpected terms {sorted(invalid)}")
    values["waterfall_tiers"] = tuple(_tier(str(values.pop(key))) for key in tiers)
    refs["waterfall_tiers"] = ", ".join(refs[key] for key in tiers)
    refs["day_basis"] = refs["day_count"]
    refs["fee_catch_up"] = "Art. XI, 5.1(e)"
    refs["final_closing_deadline"] = refs["closing_window_months"]
    loss_test = re.fullmatch(
        r"FV >= ([\d.]+)% of remaining cost", str(values["unrealized_loss_test"])
    )
    if not loss_test:
        raise ValueError("Invalid unrealized_loss_test")
    values["unrealized_loss_test"] = cell_decimal(loss_test[1]) / 100
    for item in fields(FundTerms):
        key = item.name
        if item.type is Decimal:
            values[key] = cell_decimal(values[key])
        elif item.type is date:
            values[key] = cell_date(values[key])
    for key in ("hard_cap", "org_expense_cap"):
        values[key] = money(values[key])
    for key in ("fee_exempt_partners", "carry_exempt_partners"):
        values[key] = tuple(values[key])
    return FundTerms(**values, references=MappingProxyType(refs))


def load_terms(path: str | Path = DEFAULT_WORKBOOK) -> FundTerms:
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        return read_terms(workbook["Terms"])
    finally:
        workbook.close()
