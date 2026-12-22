"""Proposals must use LPA text independently of the currently loaded workbook."""

import json

from agents.terms import render_terms
from api import lpa
from api.service import get_fund_terms


def _proposal(draft):
    return json.loads(draft.split("```json\n")[1].split("\n```")[0])


def test_quoted_proposal_flags_assumptions_and_reference_differences():
    current = get_fund_terms("FUND-I")
    draft = render_terms(current)
    proposed = _proposal(draft)
    assert set(proposed) == set(current["parameters"]) - {"gp_tax_rate_assumption", "rounding"}
    assert current["lpa"]["gp_tax_rate_assumption"]["value"] is None
    assert "gp_tax_rate_assumption" in draft and "ROUND_HALF_UP" in draft
    assert "No differences among the supported values" in draft
    assert proposed["second_closing_date"]["lpa_ref"] == "Schedule A"
    assert proposed["waterfall_tiers"]["value"] == current["parameters"]["waterfall_tiers"]["value"]
    for name, source in proposed.items():
        assert source["lpa_ref"] and source["quote"] in lpa.lpa_text()
        assert source == current["lpa"][name]


def test_changed_and_missing_clauses_are_not_copied_from_current_terms(monkeypatch):
    current = get_fund_terms("FUND-I")
    changed = (
        lpa.lpa_text()
        .replace("Period, 2.5%", "Period, 2.1%")
        .replace("simple interest at", "interest at")
    )
    monkeypatch.setattr(lpa, "lpa_text", lambda: changed)
    draft = render_terms({**current, "lpa": lpa.extract_terms()})
    proposed = _proposal(draft)
    assert "changes from `0.025` to `0.021`" in draft
    assert "2.1%" in proposed["fee_rate_commitment_period"]["quote"]
    assert "late_closing_interest_rate" not in proposed
    assert "late_closing_interest_rate" in draft
    assert current["parameters"]["fee_rate_commitment_period"]["value"] == "0.025"
