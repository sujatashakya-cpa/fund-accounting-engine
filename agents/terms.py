"""Build a read-only, reviewable terms proposal from the engine API's LPA evidence."""

import json
import re


def _comparable(value):
    """Ignore decimal padding in comparisons, retaining original text in the proposal."""
    if isinstance(value, list):
        return [_comparable(item) for item in value]
    if isinstance(value, str) and re.fullmatch(r"\d+\.\d+", value):
        return value.rstrip("0").rstrip(".")
    return value


def render_terms(result: dict) -> str:
    """Include only quoted values in the proposal. Never edit the active terms."""
    proposal, changes, references, unresolved = {}, [], [], []
    for name, current in result["parameters"].items():
        source = result["lpa"].get(name)
        if not source or source["value"] is None or not source["quote"] or not source["lpa_ref"]:
            note = f"- `{name}` currently uses `{current['value']}` ({current['lpa_ref']}). "
            if source and source["quote"]:
                note += f"No fixed value could be extracted from {source['lpa_ref']}. “{source['quote']}”"
            else:
                note += "No supporting LPA value was extracted."
            unresolved.append(note)
            continue

        proposal[name] = source
        if _comparable(current["value"]) != _comparable(source["value"]):
            changes.append(
                f"- `{name}` changes from `{current['value']}` to `{source['value']}` ({source['lpa_ref']})."
            )
        if current["lpa_ref"] != source["lpa_ref"]:
            references.append(
                f"- `{name}` currently cites `{current['lpa_ref']}`. The quoted source is `{source['lpa_ref']}`."
            )

    return "\n".join(
        [
            "## Draft terms for controller approval",
            "",
            "Review each proposed value and its source before adoption. No terms have been changed.",
            "",
            "### Value differences",
            "",
            *(changes or ["No differences among the supported values."]),
            "",
            "### Reference differences",
            "",
            *(references or ["No differences among the cited sections."]),
            "",
            "### Assumptions requiring confirmation",
            "",
            *(unresolved or ["None."]),
            "",
            "### Proposed terms file",
            "",
            "```json",
            json.dumps(proposal, ensure_ascii=False, indent=2),
            "```",
        ]
    )
