"""Render the posting controls and the actual comparisons from the §9 tests."""

import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

from .components import money

ROOT = Path(__file__).resolve().parents[1]
TEST_COUNT_LABEL = "Engine, API and agent tests passed"
CONTROLS = {
    "TO-01": "Allocations match the event total",
    "TO-02": "Ownership percentages add up",
    "TO-03": "Unfunded commitment",
    "TO-04": "Net contributions after closing",
    "TO-05": "Equalization and interest balance",
    "TO-06": "Fees match the general ledger",
    "TO-07": "Waterfall allocations reconcile",
    "TO-08": "Capital accounts sum to NAV",
    "TO-09": "Account roll-forward",
    "TO-10": "Accrued carry",
    "TO-11": "Organizational expense cap",
    "TO-12": "Single-company investment limit",
    "TO-13": "Equal carry per $1 million committed",
}


@dataclass(frozen=True)
class Report:
    passed: int
    tieouts_passed: int
    example_inputs: tuple[Decimal, Decimal]
    html: str


def _run_tests():
    # The site tests build the site themselves. Keep this run independent of
    # those tests, including when an outer pytest process selected a subset.
    with TemporaryDirectory() as directory:
        report = Path(directory) / "results.xml"
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                "-q",
                "--ignore=tests/test_site.py",
                "-o",
                "junit_family=xunit1",
                f"--junitxml={report}",
            ],
            check=True,
            cwd=ROOT,
            # TO-12 can return any passing company in a set. Keep the example stable.
            env={**os.environ, "LLM_PROVIDER": "fake", "PYTEST_ADDOPTS": "", "PYTHONHASHSEED": "0"},
        )
        cases = ElementTree.parse(report).findall(".//testcase")

    scenarios = {}
    checks = defaultdict(list)
    for case in cases:
        if case.find("skipped") is not None:
            raise ValueError(f"Cannot report a skipped test as passing: {case.get('name')}")
        for prop in case.findall("properties/property[@name='tieout']"):
            check = json.loads(prop.get("value"))
            checks[check["check_id"]].append(check)
        match = re.match(r"test_t(\d+)_", case.get("name"))
        if match:
            scenarios[f"T-{match[1]}"] = {
                p.get("name"): p.get("value") for p in case.findall("properties/property")
            }
    if scenarios.keys() != {f"T-{i:02}" for i in range(1, 16)}:
        raise ValueError("The test run did not cover all §9 scenarios")
    return len(cases), scenarios, checks


def _comparison(key, label, expected, actual, extra=""):
    return (
        f'<tr id="{key}"><th scope="row">{key}</th><td>{escape(label)}</td>{extra}'
        f'<td class="num">{expected}</td><td class="num">{actual}</td>'
        '<td><span class="pass">PASS</span></td></tr>'
    )


def _scenario_value(raw):
    value = json.loads(raw)
    if isinstance(value, list):
        lp, gp = map(Decimal, value)
        return f"LP {money(lp)}<br>GP {money(gp)}"
    if value == "OVER_UNFUNDED":
        return escape(value)
    return money(value)


def _tieouts(checks):
    rows = []
    for key, label in CONTROLS.items():
        results = checks[key]
        if not results:
            raise ValueError(f"No applicable checks for {key}")
        last = results[-1]
        detail = last["detail"]
        if key in {"TO-03", "TO-04", "TO-07", "TO-09", "TO-10", "TO-13"}:
            label += f" · {detail}"
        elif key == "TO-05":
            label += f" · {detail.lower().replace('_', ' ')}"
        if key == "TO-02":
            expected = f"{Decimal(last['expected']):,.2f}%"
            actual = f"{Decimal(last['actual']):,.2f}%"
        else:
            expected, actual = money(last["expected"]), money(last["actual"])
        if key in ("TO-11", "TO-12"):
            expected = "≤ " + expected
        extra = f'<td>{escape(last["event_id"])}</td><td class="num">{len(results):,}</td>'
        rows.append(_comparison(key, label, expected, actual, extra))
    return sum(map(len, checks.values())), "".join(rows)


def _section(title, intro, label, rows, extra=""):
    return f"""<section>
    <h2>{title}</h2>
    <p>{intro}</p>
    <div class="table-wrap" tabindex="0" role="region" aria-label="{title}">
    <table><caption class="sr-only">{title}</caption>
    <thead><tr><th scope="col">ID</th><th scope="col">{label}</th>{extra}
    <th scope="col" class="num">Expected</th><th scope="col" class="num">Engine</th>
    <th scope="col">Result</th></tr></thead>
    <tbody>{rows}</tbody>
    </table></div></section>"""


def run_checks() -> Report:
    passed, scenarios, checks = _run_tests()
    count, rows = _tieouts(checks)
    tieouts = _section(
        "Posting controls",
        f"The ledger test covered every posting. All {count:,} applicable checks passed. "
        "Each row shows one comparison from the latest applicable entry. Spending and "
        "investment limits pass when the amount stays at or below the cap.",
        "Tie-out",
        rows,
        '<th scope="col">Last entry</th><th scope="col" class="num">Checks</th>',
    )
    examples = _section(
        "Test scenarios",
        f"{TEST_COUNT_LABEL}: {passed:,}. "
        "These examples compare the independent expectations in the spec with the "
        "engine results recorded during the test run.",
        "Scenario",
        "".join(
            _comparison(
                key,
                case["scenario"],
                _scenario_value(case["expected"]),
                _scenario_value(case["actual"]),
            )
            for key, case in sorted(scenarios.items())
        ),
    )
    example = scenarios["T-10"]
    inputs = (Decimal(example["contributed"]), Decimal(example["distributed"]))
    return Report(passed, count, inputs, tieouts + examples)
