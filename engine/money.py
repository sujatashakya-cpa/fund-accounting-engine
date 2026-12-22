"""Section 6. Round once per line and account explicitly for residual pennies."""

from collections.abc import Mapping
from decimal import ROUND_HALF_UP, Decimal

ZERO = Decimal("0.00")
CENT = Decimal("0.01")


def require_decimal(value: Decimal | int) -> Decimal:
    if type(value) is int:
        return Decimal(value)
    if not isinstance(value, Decimal):
        raise TypeError("Expected Decimal or integer")
    if not value.is_finite():
        raise ValueError("Non-finite decimal")
    return value


def money(value: Decimal | int) -> Decimal:
    return require_decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def reconcile(
    amounts: Mapping[str, Decimal],
    total: Decimal,
    commitments: Mapping[str, Decimal],
    *,
    limits: Mapping[str, Decimal] | None = None,
) -> dict[str, Decimal]:
    """Round positive shares. Give the residual to the largest eligible commitment.

    For very small amounts, a single line may not be able to absorb the residual
    without going negative or over its cap. Continue in descending commitment order.
    """
    rounded = {p: money(x) for p, x in amounts.items()}
    if any(x < 0 for x in rounded.values()):
        raise ValueError("Negative allocation")
    if limits is not None:
        rounded = {p: min(x, limits[p]) for p, x in rounded.items()}
    remainder = money(total) - sum(rounded.values(), ZERO)
    for p in sorted(amounts, key=lambda p: (-commitments[p], p)):
        if not remainder:
            break
        if not amounts[p]:
            continue
        delta = max(remainder, -rounded[p])
        if limits is not None:
            delta = min(delta, limits[p] - rounded[p])
        rounded[p] += delta
        remainder -= delta
    if remainder:
        raise ValueError("No eligible partner can absorb rounding residual")
    return rounded


def allocate(
    total: Decimal,
    weights: Mapping[str, Decimal],
    commitments: Mapping[str, Decimal] | None = None,
    *,
    limits: Mapping[str, Decimal] | None = None,
) -> dict[str, Decimal]:
    """Allocate a positive fund amount by unrounded weights."""
    total = money(total)
    if total < 0 or any(require_decimal(x) < 0 for x in weights.values()):
        raise ValueError("Negative total or weight")
    if not total:
        return dict.fromkeys(weights, ZERO)
    denominator = sum(weights.values(), ZERO)
    if not denominator:
        raise ValueError("Positive allocation requires positive weights")
    raw = {p: total * w / denominator for p, w in weights.items()}
    return reconcile(raw, total, commitments or weights, limits=limits)
