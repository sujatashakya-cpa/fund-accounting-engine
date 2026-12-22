"""Exercise the published HTML against a fresh replay of Fund I."""

from decimal import Decimal
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit

import pytest

from engine.calcs import subsequent_close, waterfall
from site_builder.build import build


class Page(HTMLParser):
    """Collect links and table cells without depending on the site's CSS or layout."""

    def __init__(self, path):
        super().__init__()
        self.path = path
        self.ids = set()
        self.links = []
        self.rows = []
        self.in_cell = False
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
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
        if self.in_cell:
            self.rows[-1][-1] += data


@pytest.fixture(scope="module")
def pages(tmp_path_factory):
    output = tmp_path_factory.mktemp("demo") / "site"
    build(output)
    return {path.name: Page(path) for path in output.glob("*.html")}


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
