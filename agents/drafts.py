"""Review templates bind each financial field to a specific engine result."""

import re

_CAUSES = {
    "TO-01": "The allocations and event total disagree. Check for a missing or repeated purpose.",
    "TO-02": "Ownership does not add up. Check the active commitment register.",
    "TO-03": "An unfunded balance is inconsistent. Review calls, recalls and rebalancing.",
    "TO-04": "Post-close contributions differ from ownership. Check admission dates and increases.",
    "TO-05": "The settlement legs disagree. Look for a missing or reversed payment.",
    "TO-06": "The fee does not reconcile. Check exemptions, credits and the fee control total.",
    "TO-07": "The waterfall does not balance. Verify the tiers and carry recipients.",
    "TO-08": "Capital differs from net assets. Review marks and cash movements.",
    "TO-09": "Capital activity does not roll forward. Check opening balances and allocations.",
    "TO-10": "Accrued carry differs from the liquidation calculation. Review prior distributions.",
    "TO-11": "The new call may include costs already covered by earlier calls. Check the expense classification and the fee credit before approval.",
    "TO-12": "Check company concentration and the commitment period. A purchase may be too large or too late.",
    "TO-13": "Compare carry per million for matching LPs. Check fee catch-up and rebalancing.",
}


def _usd(value: str) -> str:
    """Insert grouping separators without any numeric conversion or rounding."""
    prefix = "-$" if value.startswith("-") else "$"
    return prefix + re.sub(r"(?<=\d)(?=(\d{3})+\.)", ",", value.removeprefix("-"))


def controls(result):
    issues = []
    for row in result["tieouts"]:
        if row["status"] not in {"WARN", "FAIL"}:
            continue
        check = row["check_id"]
        text = f"**{check} · {row['status']}**"
        if row["detail"]:
            text += f" — {row['detail']}"
        if row["expected"] is not None and row["actual"] is not None:
            if check == "TO-11":
                text += f". The cap is {_usd(row['expected'])} and the proposed total is {_usd(row['actual'])}."
            else:
                text += f". Expected {row['expected']}, observed {row['actual']}."
        issues.append(text + " " + _CAUSES[check])
    return "\n\n".join(issues) or "All applicable controls passed."


def call_notices(result):
    notices = []
    for p, row in result["by_partner"].items():
        heading = "Internal GP funding" if p == "GP" else f"Capital call · {p}"
        parts = [
            f"### {heading}",
            "",
            f"Please fund **{_usd(row['amount'])}** by {result['due_date']}.",
            "",
        ]
        parts.extend(
            f"- {purpose} — {_usd(amount)}" for purpose, amount in row["by_purpose"].items()
        )
        parts.extend(
            [
                "",
                f"Unfunded after payment — {_usd(row['unfunded_after'])}",
                "",
                "Wire instructions — [Insert independently verified instructions]",
            ]
        )
        notices.append("\n".join(parts))
    return "\n\n---\n\n".join(notices)


def closing_notices(result):
    notices = []
    for p, row in result["by_partner"].items():
        parts = [f"### Closing · {p}", "", f"Settlement date — {result['closing_date']}", ""]
        if p in result["new_commitments"]:
            parts.extend(
                [
                    f"- Equalization due — {_usd(row['equalization'])}",
                    f"- Late interest due — {_usd(row['late_interest'])}",
                    f"- Fee catch-up due — {_usd(row['fee_catch_up'])}",
                ]
            )
        if row["rebalance"] != "0.00" or row["interest_received"] != "0.00":
            parts.extend(
                [
                    f"- Rebalancing received — {_usd(row['rebalance'])}",
                    f"- Interest received — {_usd(row['interest_received'])}",
                ]
            )
        parts.extend(["", f"**{row['direction']} — {_usd(row['net_cash'])}**"])
        notices.append("\n".join(parts))
    return "\n\n---\n\n".join(notices)


def inquiry_reply(account, trace):
    intro = f"Dear {account['partner_id']},\n\n"
    if "fee" not in trace:
        return (
            intro + f"The {trace['component']} entry dated {trace['inputs']['effective_date']} "
            f"was {_usd(trace['amount'])}. {trace['formula']} {trace['rounding']} "
            f"See LPA §{trace['lpa_ref']}."
        )
    fee = trace["fee"]
    text = (
        f"Your {fee['quarter']} management fee was **{_usd(fee['net'])}** after the offset. "
        f"The gross fee of {_usd(fee['gross'])} under LPA §{fee['gross_lpa_ref']} was "
        f"reduced by {_usd(fee['offset'])} under §{trace['lpa_ref']}.\n\n"
        f"The fund received {_usd(trace['inputs']['portfolio_fees'])} in portfolio company fees. "
        "We allocated the credit in proportion to outstanding management fees. "
    )
    if fee["residual"] != "0.00":
        text += (
            f"Your pro rata credit was {_usd(fee['pro_rata'])}. The rounding adjustment "
            f"to that credit was {_usd(fee['residual'])}. When rounded credits do not add up "
            "to the fund total, the largest eligible commitment absorbs the difference first."
        )
    return intro + text.strip()
