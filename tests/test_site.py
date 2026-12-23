"""Exercise the published HTML against a fresh replay of Fund I."""

import json
import re
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import patch
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

import pytest

from engine.calcs import subsequent_close, waterfall
from site_builder.build import build


class Page(HTMLParser):
    """Collect links and table cells without depending on the site's CSS or layout."""

    def __init__(self, path):
        super().__init__()
        self.path = path
        self.text = []
        self.terms = []
        self.ids = set()
        self.links = []
        self.rows = []
        self.in_cell = False
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name == "data-term":
                self.terms.append(value)
            if name == "id":
                assert value not in self.ids, (self.path, value)
                self.ids.add(value)
            elif name in {"href", "src"}:
                self.links.append(value)
        if tag == "tr":
            self.rows.append([])
        elif tag in {"th", "td"}:
            self.in_cell = True
            self.rows[-1].append("")

    def handle_endtag(self, tag):
        if tag in {"th", "td"}:
            self.in_cell = False

    def handle_data(self, data):
        self.text.append(data)
        if self.in_cell:
            self.rows[-1][-1] += data


@pytest.fixture(scope="module")
def built_site(tmp_path_factory):
    output = tmp_path_factory.mktemp("demo") / "site"
    # Capture the actual JUnit result before the build removes its temporary file.
    parse = ElementTree.parse
    counts = []

    def record_run(path, *args, **kwargs):
        tree = parse(path, *args, **kwargs)
        if tree.getroot().tag == "testsuites":
            counts.append(sum(int(s.attrib["tests"]) for s in tree.findall("testsuite")))
        return tree

    with patch("site_builder.controls.ElementTree.parse", record_run):
        build(output)
    (passed,) = counts
    return {path.name: Page(path) for path in output.glob("*.html")}, passed


@pytest.fixture(scope="module")
def pages(built_site):
    return built_site[0]


def test_displayed_count(built_site):
    pages, passed = built_site
    overview = pages["index.html"].text
    label = "Engine, API and agent tests passed"
    assert overview[overview.index(label) + 1] == str(passed)
    assert f"{label}: {passed:,}." in "".join(pages["controls.html"].text)


def test_glossary(pages):
    source = Path(__file__).resolve().parents[1] / "site_builder" / "glossary.json"
    terms = json.loads(source.read_text(encoding="utf-8"))
    for page in pages.values():
        assert set(page.terms) <= terms.keys()
        assert len(page.terms) == len(set(page.terms))
    assert "NAV" in pages["capital-accounts.html"].terms
    listing = pages["glossary.html"].path.read_text(encoding="utf-8")
    assert sorted(re.findall(r"<dt>(.*?)</dt>", listing)) == sorted(terms)


def test_capital_accounts(pages, ledger):
    page = pages["capital-accounts.html"]
    assert ledger.fund.partners.keys() <= page.ids
    total = next(row for row in page.rows if row[0] == "Total NAV")
    assert total[-1] == "$95,700,000.00"
    balances = next(row for row in page.rows if row[0] == "Fund total")
    assert balances[-3] == total[-1]
    assert balances[-1] == balances[-2] == "$0.00"
    partners = {row[0]: row for row in page.rows if row[0] in ledger.fund.partners}
    assert partners["LP02"][2] == "$16,090,405.16"
    assert partners["LP11"][2] == "$9,173,960.12"
    assert partners["LP12"][2] == "$5,504,376.06"
    assert partners["LP13"][2] == "$7,339,168.10"
    assert all(row[-2:] == ["$0.00", "$0.00"] for row in partners.values())
    assert "Spec v0.3 change" in pages["docs.html"].text
    assert {"TO-13", "T-15"} <= pages["controls.html"].ids


def test_build(pages):
    assert set(pages) == {
        "index.html",
        "fund.html",
        "capital-accounts.html",
        "second-close.html",
        "waterfall.html",
        "controls.html",
        "agents.html",
        "docs.html",
        "glossary.html",
    }
    for page in pages.values():
        assert set(pages) - {page.path.name} <= set(page.links), page.path


def test_scenario_amounts(pages, ledger, fund):
    closing = subsequent_close(fund, fund.closings[1], fund.events)
    split = waterfall(fund.terms, Decimal(10_000_000), Decimal(35_000_000))
    amounts = {
        "T-01": (ledger["FEE-2025Q1"].amount_for("LP01"),),
        "T-04": (ledger["EQ-001"].amount_for("LP11"),),
        "T-09": (closing["LP02"].net_receipt,),
        "T-10": (split.lp, split.gp),
    }
    # Match both expected and engine columns in the correct scenario row.
    for scenario, values in amounts.items():
        (row,) = (row for row in pages["controls.html"].rows if scenario in row[0])
        assert "PASS" in " ".join(row), scenario
        for value in values:
            assert sum(f"${value:,.2f}" in cell for cell in row) == 2, (scenario, row)

    for partner, scenario in (("LP11", "T-04"), ("LP02", "T-09")):
        value = f"${amounts[scenario][0]:,.2f}"
        assert any(partner in row[0] and value in row for row in pages["second-close.html"].rows), (
            partner
        )
    shares = {f"${value:,.2f}" for value in amounts["T-10"]}
    assert any(shares.issubset(row) for row in pages["waterfall.html"].rows)


def test_internal_links(pages):
    for page in pages.values():
        root = page.path.parent
        for link in page.links:
            url = urlsplit(link)
            if url.scheme or url.netloc:
                continue
            target = (root / unquote(url.path)).resolve() if url.path else page.path
            assert target.is_relative_to(root) and target.is_file(), (page.path, link)
            if url.fragment and target.suffix == ".html":
                assert unquote(url.fragment) in pages[target.name].ids, (page.path, link)


def test_no_live_results(tmp_path, monkeypatch, ledger):
    from types import SimpleNamespace

    from site_builder import agents_page
    from site_builder.build import overview

    monkeypatch.setattr(agents_page, "LIVE", tmp_path)
    html = overview(ledger, SimpleNamespace(passed=1, tieouts_passed=1))
    assert "Live agent runs passed the number check</span><strong>not yet run" in html
    agents = agents_page.render()
    assert (
        agents.index("Live run")
        < agents.index("not yet run")
        < agents.index("Scripted test fixtures")
    )
