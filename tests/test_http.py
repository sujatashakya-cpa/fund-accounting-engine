"""Exercise both schema adapters against the service with no network requests."""

import inspect
import json

import httpx
import pytest

from api import service, tools
from api.errors import APIError
from api.http import app

FUND = "FUND-I"
CALL = {
    "fund_id": FUND,
    "call_date": "2027-01-04",
    "due_date": "2027-01-19",
    "amounts_by_purpose": {"investments": 1000, "fund_expenses": "0.25"},
}


@pytest.fixture
async def client(monkeypatch):
    monkeypatch.setattr(service, "_store", service.Store())
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as session:
        yield session


def test_tool_schemas_and_conversions_match_service():
    assert len(tools.TOOLS) == 9
    json.dumps(tools.TOOLS)
    for tool, openai, anthropic in zip(
        tools.TOOLS, tools.to_openai(), tools.to_anthropic(), strict=True
    ):
        schema = tool["parameters"]
        assert openai == {"type": "function", "function": tool}
        assert anthropic["input_schema"] == schema
        assert anthropic["name"] == tool["name"]
        params = inspect.signature(getattr(service, tool["name"])).parameters
        assert schema["properties"].keys() == params.keys()
        assert schema["additionalProperties"] is False
        # Python accepts a missing approver only to return a typed rejection.
        assert set(schema["required"]) == {
            name
            for name, p in params.items()
            if p.default is inspect.Parameter.empty or name == "approver"
        }


@pytest.mark.anyio
async def test_reads_and_explanations_match_tools(client):
    day = "2025-12-31"
    query = {"fund_id": FUND, "as_of": day}
    for path, name, arguments in [
        (f"/funds/{FUND}/terms", "get_fund_terms", {"fund_id": FUND}),
        (f"/funds/{FUND}/partners?as_of={day}", "list_partners", query),
        (f"/funds/{FUND}/tieouts?as_of={day}", "run_tieouts", query),
    ]:
        response = await client.get(path)
        assert response.status_code == 200
        assert response.json() == tools.invoke(name, arguments)

    account = await client.get(f"/partners/LP01/capital-account?as_of={day}")
    line_id = account.json()["lines"][0]["line_id"]
    explanation = await client.get(f"/lines/{line_id}/explain")
    assert explanation.json() == service.explain(line_id)


@pytest.mark.anyio
async def test_http_requires_approver_and_posts_the_checked_preview(client):
    response = await client.post("/previews/capital-call", json=CALL)
    assert response.status_code == 200
    preview = response.json()
    params = {"preview_id": preview["preview_id"]}
    controls = await client.get(
        f"/funds/{FUND}/tieouts", params={**params, "as_of": CALL["due_date"]}
    )
    assert controls.status_code == 200
    denied = await client.post("/events/post", json=params)
    assert denied.status_code == 422
    assert denied.json()["code"] == "APPROVER_REQUIRED"

    approved = await client.post("/events/post", json={**params, "approver": "Demo Reviewer"})
    assert approved.status_code == 200
    assert approved.json()["status"] == "posted"
    assert approved.json()["event_ids"] == preview["event_ids"]


@pytest.mark.anyio
async def test_preview_requests_match_tool_results(client):
    cases = [
        ("closing", {"closing_date": "2025-08-04", "new_commitments": {"LP02": "5000000"}}),
        ("distribution", {"date": "2026-09-30", "proceeds": 7500000, "investment_id": "INV04-S"}),
    ]
    for name, args in cases:
        payload = {"fund_id": FUND, **args}
        response = await client.post(f"/previews/{name}", json=payload)
        assert response.status_code == 200
        expected = tools.invoke(f"preview_{name}", payload)
        assert response.json()["by_partner"] == expected["by_partner"]


@pytest.mark.anyio
async def test_invalid_requests_are_typed_at_both_boundaries(client):
    for payload in (
        {**CALL, "amounts_by_purpose": {"investments": 1.255}},
        {**CALL, "approver": "Demo Reviewer"},
        {**CALL, "due_date": "tomorrow"},
    ):
        response = await client.post("/previews/capital-call", json=payload)
        assert response.status_code == 422
        with pytest.raises(APIError) as error:
            tools.invoke("preview_capital_call", payload)
        assert response.json()["code"] == error.value.code

    unknown = await client.get("/partners/unknown/capital-account?as_of=2025-12-31")
    assert unknown.status_code == 404
    assert unknown.json()["code"] == "UNKNOWN_PARTNER"
    with pytest.raises(APIError, match="not available"):
        tools.invoke("_store", {})
