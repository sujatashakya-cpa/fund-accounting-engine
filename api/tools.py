"""Shared request schemas for tool callers and the HTTP adapter."""

from decimal import DecimalException
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .errors import APIError
from .previews import amounts

Day = Annotated[
    str, Field(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$", json_schema_extra={"format": "date"})
]
Amount = Annotated[int, Field(ge=0)] | Annotated[str, Field(pattern=r"^[0-9]+(?:\.[0-9]{1,2})?M?$")]


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class FundTerms(Request):
    """Return current parameters, values and LPA references."""

    fund_id: str = Field(description="Use FUND-I for the hypothetical vehicle.")


class Partners(FundTerms):
    """List admitted partners and their commitments as of the requested date."""

    as_of: Day


class CapitalCall(FundTerms):
    """Preview a capital call and its controls without posting."""

    call_date: Day
    due_date: Day
    amounts_by_purpose: dict[str, Amount] = Field(
        min_length=1,
        description=(
            "Dollar amounts as integers or decimal strings (M for millions). Use investments or investment IDs "
            "(e.g. INV02-B and INV06-S), org_expenses and fund_expenses. Include total only "
            "if independently stated, for TO-01 to check against the purpose sum."
        ),
    )


class Closing(FundTerms):
    """Preview settlement of a subsequent closing without posting."""

    closing_date: Day
    new_commitments: dict[str, Amount] = Field(
        min_length=1,
        description="Partner ID to incremental dollars, including increases for existing partners.",
    )


class Distribution(FundTerms):
    """Preview distribution tiers, carry and the unrealized loss test without posting."""

    date: Day
    proceeds: Amount
    investment_id: str


class PostEvent(Request):
    """Post a checked preview with a named human approver. For human use only."""

    preview_id: str
    approver: str = Field(min_length=1)


class CapitalAccount(Request):
    """Read the partner's statement, roll-forward and allocation lines."""

    partner_id: str
    as_of: Day


class Tieouts(Partners):
    """Run controls as of the given date. Supply preview_id to check a specific preview."""

    preview_id: str | None = None


class Explain(Request):
    """Trace an allocation line to its inputs, formula, rounding and LPA reference."""

    line_id: str


_REQUESTS = {
    "get_fund_terms": FundTerms,
    "list_partners": Partners,
    "preview_capital_call": CapitalCall,
    "preview_closing": Closing,
    "preview_distribution": Distribution,
    "post_event": PostEvent,
    "get_capital_account": CapitalAccount,
    "run_tieouts": Tieouts,
    "explain": Explain,
}
TOOLS = [
    {"name": name, "description": model.__doc__, "parameters": model.model_json_schema()}
    for name, model in _REQUESTS.items()
]


def to_openai(tools=TOOLS) -> list[dict]:
    return [{"type": "function", "function": tool} for tool in tools]


def to_anthropic(tools=TOOLS) -> list[dict]:
    return [
        {"name": t["name"], "description": t["description"], "input_schema": t["parameters"]}
        for t in tools
    ]


def validation_error(error: dict) -> APIError:
    """Report the first bad field without echoing the request or stack trace."""
    field = next((s for s in error["loc"] if s not in {"body", "query", "path"}), "request")
    if field == "approver":
        return APIError("APPROVER_REQUIRED", "A named human approver is required to post.")
    if field in {"as_of", "call_date", "due_date", "closing_date", "date"}:
        return APIError("INVALID_DATE", f"Supply {field} in YYYY-MM-DD format.")
    if field in {"amounts_by_purpose", "new_commitments", "proceeds"}:
        return APIError("INVALID_AMOUNT", f"Supply {field} in whole dollars or decimal strings.")
    return APIError("INVALID_REQUEST", f"Invalid {field}. {error['msg']}.")


def same_request(name: str, expected: dict, supplied: dict) -> bool:
    """Check model arguments against the instruction using the API's dollar parser."""
    if expected == supplied:
        return True
    field = {
        "preview_capital_call": "amounts_by_purpose",
        "preview_closing": "new_commitments",
    }.get(name)
    if not field or field not in supplied:
        return False
    try:
        return {**expected, field: amounts(expected[field])} == {
            **supplied,
            field: amounts(supplied[field]),
        }
    except (APIError, DecimalException):
        return False


def invoke(name: str, arguments: dict) -> dict:
    """Only dispatch a schema-validated request for a registered service function."""
    from . import service

    if name not in _REQUESTS:
        raise APIError("UNKNOWN_TOOL", "This tool is not available.")
    try:
        request = _REQUESTS[name].model_validate(arguments)
    except ValidationError as exc:
        raise validation_error(exc.errors()[0]) from None
    return getattr(service, name)(**request.model_dump())
