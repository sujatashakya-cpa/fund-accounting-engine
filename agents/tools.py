"""Model-facing capital call schema and translation to the existing service API."""

from api.tools import TOOLS

_PURPOSES = {
    "INV02-B": "Copperleaf follow-on",
    "INV06-S": "Fernwick",
    "investments": "General investment without an investment ID",
    "fund_expenses": "Fund expenses",
    "org_expenses": "Organizational expenses",
    "total": "Independently stated total, never sum the purposes",
}


def _schema(tool):
    if tool["name"] != "preview_capital_call":
        return tool
    schema = tool["parameters"]
    properties = schema["properties"]
    day = {"type": "string", "format": "date"}
    fields = {
        "fund_id": properties["fund_id"],
        "notice_date": {**day, "description": "Date the notice is issued (YYYY-MM-DD)."},
        "due_date": {**day, "description": "Date payment is due (YYYY-MM-DD)."},
        "amounts_by_purpose": {
            "type": "object",
            "description": "Copy stated amounts in dollars. Omit unused purposes.",
            "properties": {
                key: {"type": "number", "minimum": 0, "description": label + " in dollars."}
                for key, label in _PURPOSES.items()
            },
            "required": ["total"],
            "additionalProperties": False,
        },
    }
    return {**tool, "parameters": {**schema, "properties": fields, "required": list(fields)}}


AGENT_TOOLS = [_schema(tool) for tool in TOOLS]


def service_arguments(name, args):
    if name != "preview_capital_call" or "notice_date" not in args:
        return args
    if "call_date" in args:
        raise ValueError("Supply only notice_date and due_date.")
    payload = args.copy()
    payload["call_date"] = payload.pop("notice_date")
    values = payload.get("amounts_by_purpose")
    if isinstance(values, dict):
        # Preserve decimal cents for the service's strict dollar parser.
        payload["amounts_by_purpose"] = {
            key: str(value) if isinstance(value, float) else value for key, value in values.items()
        }
    return payload
