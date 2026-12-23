"""Build the entire offline demo with python -m site_builder.build."""

import shutil
from html import escape
from pathlib import Path

from engine.ledger import replay
from engine.loader import load_fund

from . import agents_page, fund_pages, glossary
from .components import day, icon, money
from .controls import TEST_COUNT_LABEL, run_checks

SOURCE = Path(__file__).resolve().parent
ROOT = SOURCE.parent
(LPA,) = (ROOT / "docs").glob("*LPA*.pdf")
(SPEC,) = (ROOT / "docs").glob("*Calculation Engine Spec*.pdf")
VERSION = SPEC.stem.split()[-1]
SITE_TITLE = "Fund I Calculation Engine"
FUND = "Sample Ventures Fund I"
PITCH = (
    "A fund accounting calculation engine with tie-outs, APIs and AI agents, "
    "built spec-first for a hypothetical venture fund."
)
PAGES = {
    "index": "Overview",
    "fund": "Fund I",
    "capital-accounts": "Capital accounts",
    "second-close": "Second close",
    "waterfall": "Waterfall",
    "controls": "Controls and tests",
    "agents": "Agents",
    "docs": "Docs and roadmap",
    "glossary": "Glossary",
}


def page(key, intro, content):
    links = []
    for slug, label in PAGES.items():
        current = ' aria-current="page"' if slug == key else ""
        links.append(f'<a href="{slug}.html"{current}>{label}</a>')
    nav = f'<nav aria-label="Main">{"".join(links)}</nav>'
    heading = (
        ""
        if key == "index"
        else f"""
      <header class="page-heading">
        <a class="eyebrow" href="index.html">{FUND}</a>
        <h1>{"AI agents" if key == "agents" else PAGES[key]}</h1><p>{intro}</p>
      </header>"""
    )
    body = heading + content
    if key != "glossary":
        body = glossary.annotate(body)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{PAGES[key]} · {SITE_TITLE}</title>
  <meta name="description" content="{escape(intro)}">
  <link rel="stylesheet" href="style.css">
  <script defer src="glossary.js"></script>
</head>
<body>
  <a class="skip" href="#main">Skip to content</a>
  <header class="top">
    <div class="wrap bar">
      <a class="brand" href="index.html">
        <svg aria-hidden="true" width="34" height="36" viewBox="0 0 34 36" fill="currentColor">
          <path d="m17 1 16 8.5L17 18 1 9.5Z"/>
          <path d="M1 14.2 17 23l16-8.8v5.2L17 28 1 19.4Z"/>
          <path d="M1 23.2 17 32l16-8.8v3.3L17 35 1 26.5Z"/>
        </svg>{SITE_TITLE}
      </a>
      {nav}
      <details class="menu"><summary aria-label="Main menu, current page {PAGES[key]}">{PAGES[key]} {icon("menu")}</summary>{nav}</details>
    </div>
  </header>
  <main id="main" class="wrap {key}">{body}</main>
  <footer><div class="wrap">
    <span>Sample Ventures Fund I is hypothetical. All names and amounts are illustrative.</span>
    <a href="https://www.linkedin.com/in/sujatashakya">Built by Sujata Shakya, CPA
      {icon("external")}</a>
  </div></footer>
</body>
</html>
"""


def overview(ledger, report):
    end = ledger.history[-1].event.effective_date
    commitments = ledger.fund.commitments_at(end)
    size = sum(commitments.values())
    size_label = money(size) if size % 1_000_000 else f"${size / 1_000_000:,.0f}M"
    stats = (
        ("bank", "Fund size", size_label, "fund.html#terms"),
        ("partners", "Partners", len(commitments), "fund.html#commitments"),
        ("events", "Events processed", len(ledger.history), "fund.html#events"),
        ("test", TEST_COUNT_LABEL, report.passed, "controls.html#T-01"),
        ("shield", "Tie-outs passed", report.tieouts_passed, "controls.html"),
    )
    figures = "".join(
        f'<a href="{url}">{icon(symbol)}<span>{label}</span><strong>{value}</strong></a>'
        for symbol, label, value, url in stats
    )
    figures += (
        f'<a href="agents.html#live">{icon("agents")}<strong>{agents_page.live_stat()}</strong> '
        '<span>live agent runs passed</span></a>'
    )
    steps = (
        ("file", "LPA", "docs/lpa.pdf"),
        ("terms", "Terms file", "fund.html#terms"),
        ("engine", "Engine", "capital-accounts.html"),
        ("shield", "Tie-outs", "controls.html"),
        ("api", "APIs", "agents.html#lp_inquiry"),
        ("agents", "Agents", "agents.html"),
        ("review", "Human approval", "agents.html#closing"),
    )
    diagram = "".join(
        f'<li><a href="{target}">{icon(symbol)}{label}</a></li>' for symbol, label, target in steps
    )
    source_events = len(ledger.fund.events)
    marks = sum(bool(entry.accounts) for entry in ledger.history)
    return f"""
    <div class="hero">
      <div>
        <div class="eyebrow">Product case study</div>
        <h1>{FUND}</h1>
        <p>{PITCH}</p>
        <div class="actions">
          <a class="button primary" href="fund.html">Explore Fund I {icon("arrow")}</a>
          <a class="button" href="controls.html">{icon("shield")} View controls</a>
        </div>
      </div>
    </div>
    <section aria-label="Fund and verification metrics" class="metrics">{figures}</section>
    <section class="architecture">
      <h2>System architecture</h2>
      <ol>{diagram}</ol>
      <p>The engine processes {source_events} fund events and {marks} quarter-end valuations.
      Tie-outs check that the books balance before agents draft notices for a named approver.</p>
    </section>
    <section class="method">
      <div>
        <h2>How this was built</h2>
        <p>I wrote the limited partnership agreement (LPA), product specification, data model
        and test cases with expected values. AI coding agents wrote the code. I verified
        every result against my independent workbook to the cent.</p>
        <a class="more" href="docs.html">Read the LPA and spec {icon("arrow")}</a>
      </div>
      <aside>
        <h3>What the tie-outs caught</h3>
        <p>Three one-cent rounding differences led to spec v0.2. The engine now
        rounds each partner’s share line by line and assigns any residual cent to the
        largest eligible commitment.</p>
        <a class="more" href="controls.html#T-03">See the fee offset test {icon("arrow")}</a>
      </aside>
    </section>"""


def docs_page():
    return f"""
    <section>
      <h2>Source documents</h2>
      <div class="documents">
        <a href="docs/lpa.pdf">{icon("file")} <strong>Limited partnership agreement</strong>
          <span>PDF {icon("external")}</span></a>
        <a href="docs/spec.pdf">{icon("book")} <strong>Calculation engine spec {escape(VERSION)}</strong>
          <span>PDF {icon("external")}</span></a>
      </div>
    </section>
    <section>
      <h2>Spec v0.3 change</h2>
      <p>A per-partner tie-out showed that only LP11–LP13 bore accrued carry at year-end 2026,
      even though all LPs were below return of capital. The waterfall had omitted fees paid
      at closing. It now counts fee catch-up as a contribution under LPA Art. XI and §5.1(e).
      <a href="controls.html#TO-13">TO-13</a> checks that comparable LPs bear equal carry
      per dollar committed.</p>
    </section>
    <section>
      <h2>Roadmap for v2</h2>
      <ul class="roadmap">
        <li><strong>Founders Fund</strong>Reconcile cross-vehicle allocations with a true-up at final close.</li>
        <li><strong>Blockers and AIVs</strong>Track investments held through blockers and alternative investment vehicles.</li>
        <li><strong>Subscription line</strong>Model borrowing, interest and repayment from capital calls.</li>
        <li><strong>Balance-sheet input for NAV</strong>Reconcile partner capital to a separate balance sheet.</li>
        <li><strong>Approval history</strong>Authenticate reviewers and keep a durable approval log.</li>
        <li><strong>Fund II master-feeder</strong>Allocate master fund results to feeder vehicles and their partners.</li>
      </ul>
    </section>"""


def build(output_dir: Path = ROOT / "site"):
    ledger = replay(load_fund())
    report = run_checks()
    terms = ledger.fund.terms
    end = ledger.history[-1].event.effective_date
    pages = {
        "index": (PITCH, overview(ledger, report)),
        "fund": (
            (
                f"Follow the fund from its initial close in {terms.initial_closing_date.year} "
                f"through the final quarter of {end.year}."
            ),
            fund_pages.fund_page(ledger),
        ),
        "capital-accounts": (
            f"See what each partner has funded, received and still owes as of {day(end)}.",
            fund_pages.capital_accounts(ledger),
        ),
        "second-close": (
            (
                "The fund settled earlier calls, interest and fees when new partners joined "
                f"on {day(terms.second_closing_date)}."
            ),
            fund_pages.second_close(ledger),
        ),
        "waterfall": (
            (
                "A distribution waterfall sets the order in which limited partners (LPs) "
                "recover capital and the general partner (GP) earns a share of profits."
            ),
            fund_pages.waterfall_page(ledger, report.example_inputs),
        ),
        "controls": (
            (
                "A tie-out compares two views of the same transaction. A failed check blocks "
                "posting. A warning requires a reviewer to sign off."
            ),
            report.html,
        ),
        "agents": (
            (
                "Five AI agents prepare fund accounting work. The engine does every calculation, "
                "the agent writes the draft, and a person approves it before anything is sent."
            ),
            agents_page.render(),
        ),
        "glossary": ("Fund and software terms used in this demo.", glossary.listing()),
        "docs": (
            (
                "The agreement defines the economics. The spec turns each rule into a "
                "calculation with an expected result."
            ),
            docs_page(),
        ),
    }
    # Publish only the two public documents and the assets used by these pages.
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "docs").mkdir(exist_ok=True)
    for source, target in (
        (LPA, "docs/lpa.pdf"),
        (SPEC, "docs/spec.pdf"),
        (SOURCE / "style.css", "style.css"),
        (SOURCE / "glossary.js", "glossary.js"),
        (SOURCE / "source-serif-4.woff2", "source-serif-4.woff2"),
        (SOURCE / "SourceSerif4-LICENSE.txt", "SourceSerif4-LICENSE.txt"),
    ):
        shutil.copyfile(source, output_dir / target)
    for key, (intro, content) in pages.items():
        (output_dir / f"{key}.html").write_text(page(key, intro, content), encoding="utf-8")
    print(f"Built {len(pages)} pages in {output_dir}")


if __name__ == "__main__":
    build()
