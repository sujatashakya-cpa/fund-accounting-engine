"""Fund data comes from a workbook replay and the same API used by the agents."""

from decimal import Decimal
from html import escape

from api import service
from engine.calcs import waterfall

from .components import day, highlights, money, percent, table


def _terms():
    parameters = service.get_fund_terms(service.FUND_ID)["parameters"]
    fields = [
        ("hard_cap", "Maximum commitments", money),
        ("commitment_period_years", "Commitment period", lambda v: f"{v} years"),
        ("fee_rate_commitment_period", "Annual fee on commitments (years 1 to 5)", percent),
        ("fee_rate_post_period", "Annual fee on net invested capital (after year 5)", percent),
        ("fee_timing", "Fee schedule", lambda v: v.replace("_", " ").capitalize()),
        ("fee_offset_pct", "Portfolio fee offset", percent),
        ("org_expense_cap", "Organizational expense cap", money),
        ("late_closing_interest_rate", "Annual late interest", percent),
        ("day_count", "Day count", str.capitalize),
        ("investment_limit", "Single-company limit", percent),
    ]
    rows = []
    for key, label, format_value in fields:
        term = parameters[key]
        rows.append((label, term["lpa_ref"], format_value(term["value"])))
    return table("Key terms", ["Term", "LPA section", "Value"], rows, text_cols=2)


def _commitments(ledger):
    first, second = ledger.fund.closings
    opening, increase = ledger[first.closing_id], ledger[second.closing_id]
    partners = service.list_partners(service.FUND_ID, second.closing_date)["partners"]
    rows = []
    for participant in partners:
        pid = participant["partner_id"]
        rows.append(
            (
                pid,
                participant["partner_type"],
                money(opening.amount_for(pid)),
                money(increase.amount_for(pid)),
                money(participant["commitment"]),
                percent(participant["percentage"]),
            )
        )
    total = sum(ledger.fund.commitments_at(second.closing_date).values())
    return table(
        "Commitments by partner",
        ["Partner", "Type", "Initial close", "Second close added", "Total", "Ownership"],
        rows,
        [
            "Fund total",
            "",
            money(opening.event.total_amount),
            money(increase.event.total_amount),
            money(total),
            percent(sum(Decimal(p["percentage"]) for p in partners)),
        ],
        text_cols=2,
    )


def _timeline(ledger):
    rows = []
    for entry in ledger.history:
        event = entry.event
        if entry.accounts:
            description = "Quarter-end net asset value"
        elif event.event_type == "CLOSING":
            description = event.description.partition(":")[0]
        elif event.event_type == "DISTRIBUTION":
            company = ledger.fund.investments[event.investment_id].company
            description = f"Distribution from the sale of {company}"
        else:
            description = event.description
        rows.append(
            (day(event.effective_date), event.event_id, description, money(event.total_amount))
        )
    return table(
        "Fund timeline", ["Effective date", "Event ID", "Activity", "Amount"], rows, text_cols=3
    )


def fund_page(ledger):
    terms = ledger.fund.terms
    exemptions = " and ".join(
        p.partner_id for p in ledger.fund.partners.values() if not p.fee_paying
    )
    return f"""
    <section id="terms">
      <h2>Key terms</h2>
      <p>The <a href="docs/lpa.pdf">limited partnership agreement (LPA)</a> sets the rules.
      {escape(exemptions)} are exempt from management fees and carried interest.
      See the <a href="waterfall.html">waterfall</a> for the profit split.</p>
      {_terms()}
    </section>
    <section id="commitments">
      <h2>Partner commitments</h2>
      <p>The fund first closed on {day(terms.initial_closing_date)}. The
      <a href="second-close.html">second close</a> on {day(terms.second_closing_date)}
      added new limited partners (LPs) and increased LP02’s commitment.</p>
      {_commitments(ledger)}
    </section>
    <section id="events">
      <h2>Event timeline</h2>
      <p>Cash flows appear on their effective dates. Quarter-end rows show the value of the
      fund at that date. Negative entries show fee credits or payments to earlier partners.</p>
      {_timeline(ledger)}
    </section>"""


def _roll_forward(account):
    columns = [
        "opening",
        "contributions",
        "distributions",
        "fee_alloc",
        "expense_alloc",
        "income_alloc",
        "closing",
    ]
    pid = escape(account["partner_id"])
    rows = [
        [day(item["period_end"]), *(money(item[col]) for col in columns)]
        for item in account["roll_forward"]
    ]
    report = table(
        f"{pid} quarterly roll-forward",
        [
            "Period end",
            "Opening",
            "Contributions",
            "Distributions",
            "Fees",
            "Expenses",
            "Income / loss",
            "Ending balance",
        ],
        rows,
    )
    return f"""<details class="roll" id="{pid}">
      <summary>{pid} quarterly roll-forward</summary>{report}
    </details>"""


def _composition(fund, end, nav):
    holdings = fund.holdings_at(end)
    cost = sum(c for c, _ in holdings.values())
    fair = sum(v for _, v in holdings.values())
    if fair != nav:
        raise ValueError("Investment fair values do not reconcile to NAV")
    return table(
        "NAV composition",
        ["Investment", "Cost", "Fair value"],
        [[f"{key} · {fund.investments[key].company}", money(c), money(v)]
         for key, (c, v) in holdings.items()],
        ["Total NAV", money(cost), money(fair)],
    )


def capital_accounts(ledger):
    end = ledger.history[-1].event.effective_date
    accounts = {p: service.get_capital_account(p, end) for p in ledger.fund.commitments_at(end)}
    rows = []
    carry = {pid: result.gp for pid, result in ledger.history[-1].waterfalls}
    returns = {
        pid: -sum(entry.amount_for(pid) for entry in ledger.history
                  if entry.event.event_type == "REBALANCE")
        for pid in accounts
    }
    for pid, account in accounts.items():
        closing = account["roll_forward"][-1]
        called = Decimal(account["net_contributions"]) / Decimal(account["commitment"])
        rows.append(
            [
                pid,
                money(account["commitment"]),
                money(account["contributions"]),
                money(returns[pid]),
                money(account["cash_distributed"]),
                money(account["unfunded"]),
                percent(called),
                money(closing["closing"]),
                money(closing["accrued_carry"]),
                money(carry[pid]),
            ]
        )
    state = ledger.state_at(end)
    committed = sum(state.commitments.values())
    nav = ledger.history[-1].event.total_amount
    totals = [
        "Fund total",
        money(committed),
        money(sum(state.contributions.values())),
        money(sum(returns.values())),
        money(sum(state.cash_distributed.values())),
        money(sum(state.unfunded.values())),
        percent(sum(state.net_contributions.values()) / committed),
        money(nav),
        money(sum(a.accrued_carry for a in ledger.history[-1].accounts)),
        money(sum(carry.values())),
    ]
    snapshot = table(
        "Capital accounts by partner",
        [
            "Partner",
            "Commitment",
            "Contributed",
            "Rebalancing returned",
            "Distributed",
            "Unfunded",
            "% called",
            "NAV share",
            "Accrued carry",
            "Carry borne",
        ],
        rows,
        totals,
    )
    return f"""
    <section>
      <h2>NAV composition</h2>
      <p>Investments held on {day(end)} account for the entire NAV of {money(nav)}.</p>
      {_composition(ledger.fund, end, nav)}
      <p class="note">v1 assumes no cash or payables because the fund spent all called cash.
      A balance sheet input is planned for v2.</p>
    </section>
    <section>
      <h2>Partner balances</h2>
      <p>Net asset value (NAV) is {money(nav)}. Each capital account shows what the partner
      would receive if the fund sold its holdings at book value. The general partner’s (GP)
      share includes accrued carry.</p>
      {snapshot}
      <p class="note">Fee catch-up counts as a contribution (LPA Art. XI), so late partners are treated the same as day-one partners.</p>
      <p class="note">Contributed includes regular fees and fee catch-up. Fee catch-up leaves unfunded commitment unchanged.
      Carry borne shows the amount already deducted from LP shares and credited to the GP
      as accrued carry. Rebalancing restores unfunded
      commitment. As in <a href="controls.html#T-08">T-08</a>, % called uses net
      contributions after rebalancing, excluding fees. Distributed shows exit proceeds.</p>
    </section>
    <section id="roll-forward">
      <h2>Quarterly roll-forward</h2>
      <p>Start with opening capital and add contributions and income. Subtract distributions,
      fees and expenses. The contribution column includes the effect of the
      <a href="second-close.html">second close</a>.</p>
      {"".join(_roll_forward(account) for account in accounts.values())}
    </section>"""


def second_close(ledger):
    close = ledger.fund.closings[1]
    increases = {x.partner_id: x.amount for x in ledger[close.closing_id].lines}
    preview = service.preview_closing(service.FUND_ID, close.closing_date, increases)
    cash = preview["by_partner"]
    totals = preview["totals"]
    highlights_html = highlights(
        ("New commitments", money(totals["CLOSING"])),
        ("Equalization", money(totals["EQUALIZATION"])),
        ("Late interest", money(totals["LATE_INTEREST"])),
        ("Fee catch-up", money(totals["FEE"])),
    )
    fields = [
        "equalization",
        "late_interest",
        "fee_catch_up",
        "rebalance",
        "interest_received",
        "net_receipt",
    ]
    settlement = table(
        "Second close by partner",
        [
            "Partner",
            "Equalization paid",
            "Interest paid",
            "Fee catch-up",
            "Rebalancing in",
            "Interest in",
            "Net receipt",
        ],
        [[p, *(money(flow[key]) for key in fields)] for p, flow in cash.items()],
        ["Total", *(money(sum(Decimal(flow[k]) for flow in cash.values())) for k in fields)],
    )
    descriptions = {
        "TO-04": "Each partner’s net contributions match its share of the fund after closing.",
        "TO-05": "Equalization and late interest collected match the payments to earlier partners.",
    }
    checks = []
    for result in preview["tieouts"]:
        key = result["check_id"]
        if result["event_id"] == close.closing_id and key in descriptions:
            checks.append(f"""<li><a href="controls.html#{key}">{key}</a>
            <span class="pass">{escape(result["status"])}</span> {descriptions[key]}</li>""")
    return f"""
    {highlights_html}
    <section>
      <h2>Why equalization works</h2>
      <p>New investors pay their share of earlier calls. The fund returns that money to
      earlier partners so everyone has funded the same proportion of their commitment.
      Late interest at {percent(ledger.fund.terms.late_closing_interest_rate)} per year
      compensates earlier partners for the time their cash was in the fund. The fee catch-up
      goes to the manager.</p>
      <ul class="checks">{"".join(checks)}</ul>
    </section>
    <section>
      <h2>Cash settlement by partner</h2>
      <p>LP02 added {money(increases["LP02"])}. It pays on the increase and receives money on
      its original commitment, leaving a <strong>net receipt of
      {money(cash["LP02"]["net_receipt"])}</strong>. Negative net receipts are payments due.</p>
      {settlement}
      <p class="note">See <a href="agents.html#closing">the closing agent’s draft notices</a>
      for the amounts each partner would see.</p>
    </section>"""


def _tiers(terms, split):
    rows = []
    for tier in split.tiers:
        multiple, rate = terms.waterfall_tiers[tier.tier]
        if tier.tier == 0:
            label = "Return of capital"
        elif multiple is None:
            label = "Thereafter"
        else:
            label = f"Up to {multiple}× contributions"
        rows.append(
            [
                label,
                terms.references[f"tier_{tier.tier + 1}"],
                percent(1 - rate),
                percent(rate),
                money(tier.amount),
                money(tier.lp),
                money(tier.gp),
            ]
        )
    return table(
        "Distribution by tier",
        ["Tier", "LPA section", "LP rate", "GP rate", "Gross", "LP", "GP"],
        rows,
        ["Total", "", "", "", money(split.amount), money(split.lp), money(split.gp)],
        text_cols=2,
    )


def waterfall_page(ledger, example_inputs):
    contributed, distributed = example_inputs
    split = waterfall(ledger.fund.terms, contributed, distributed)
    overview = highlights(
        ("Contributed", money(contributed)),
        ("Distributed", money(split.amount)),
        ("LP receives", money(split.lp)),
        ("GP carry", money(split.gp)),
    )
    event = next(e for e in ledger.fund.events if e.event_type == "DISTRIBUTION")
    inv = ledger.fund.investments[event.investment_id]
    preview = service.preview_distribution(
        service.FUND_ID, event.effective_date, event.total_amount, event.investment_id
    )
    distributions = table(
        "Exit proceeds by partner",
        ["Partner", "Treatment", "Gross share", "GP carry", "Cash paid"],
        [
            [
                p,
                "Return of capital" if ledger.fund.partners[p].carry_bearing else "Exempt",
                money(v["amount"]),
                money(v["gp"]),
                money(v["cash"]),
            ]
            for p, v in preview["by_partner"].items()
        ],
        [
            "Total",
            "",
            money(preview["proceeds"]),
            money(preview["carry"]),
            money(sum(Decimal(v["cash"]) for v in preview["by_partner"].values())),
        ],
        text_cols=2,
    )
    return f"""
    {overview}
    <section>
      <h2>Worked example</h2>
      <p>In <a href="controls.html#T-10">T-10</a>, the LP gets its capital back first.
      Each higher carry rate applies only to cash in that tier. Both the LP’s and the GP’s
      shares count toward the next threshold.</p>
      {_tiers(ledger.fund.terms, split)}
    </section>
    <section id="distribution">
      <h2>{escape(inv.company.split()[0])} distribution</h2>
      <p>The fund distributed {money(preview["proceeds"])} on {day(preview["date"])}.
      The investment cost {money(inv.cost)}, but each LP was still recovering capital across
      the fund. The GP received its own investment share and earned
      {money(preview["carry"])} in carry on this exit.</p>
      {distributions}
    </section>"""
