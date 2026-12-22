"""Read cited terms from this vehicle's LPA independently of its workbook."""

import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader

from engine.money import money

LPA = (
    Path(__file__).resolve().parents[1] / "docs" / "Sample Ventures Fund I - LPA (Hypothetical).pdf"
)


def lpa_text() -> str:
    return _extract_text(LPA.read_bytes())


@lru_cache(maxsize=1)
def _extract_text(document: bytes) -> str:
    """Normalize spacing and remove repeated page furniture between waterfall clauses."""
    pages = []
    for page in PdfReader(BytesIO(document)).pages:
        text = " ".join(page.extract_text().split())
        pages.append(re.sub(r"^.*?FOR ILLUSTRATION ONLY \d+ ", "", text))
    return " ".join(pages)


def _rate(percent):
    return format(Decimal(percent).scaleb(-2).normalize(), "f")


def _dollars(value):
    return str(money(Decimal(value.replace(",", ""))))


def _tiers(first_rate, first_limit, second_rate, second_limit, final_rate):
    # The engine represents each tier as [cumulative multiple, GP rate].
    return [
        ["1.0", "0"],
        [first_limit, _rate(first_rate)],
        [second_limit, _rate(second_rate)],
        [None, _rate(final_rate)],
    ]


def extract_terms() -> dict:
    """Extract only supported clauses. Missing evidence stays unresolved for the reviewer."""
    text = lpa_text()
    terms = {}

    def capture(key, ref, pattern, parse):
        match = re.search(pattern, text)
        try:
            value = parse(*match.groups()) if match else None
        except (ValueError, InvalidOperation):
            value = None
        terms[key] = {
            "value": value,
            "lpa_ref": ref,
            "quote": match[0] if match else None,
        }

    capture(
        "initial_closing_date",
        "Art. XI",
        r'"Initial Closing Date" means (\w+ \d+, \d{4})\.',
        lambda s: datetime.strptime(s, "%B %d, %Y").date().isoformat(),
    )
    capture(
        "second_closing_date",
        "Schedule A",
        r"Second \((\w+ \d+, \d{4})\)",
        lambda s: datetime.strptime(s, "%b %d, %Y").date().isoformat(),
    )
    capture(
        "closing_window_months",
        "3.4(a)",
        r"Admission\. At any time within (\d+) months after the Initial Closing Date",
        int,
    )
    capture(
        "hard_cap",
        "3.4(a)",
        r"aggregate Capital Commitments do not exceed \$([\d,]+(?:\.\d{1,2})?)\.(?!\d)",
        _dollars,
    )
    capture(
        "commitment_period_years",
        "Summary of principal economic terms",
        r"Commitment Period (\d+) years from the Initial Closing Date",
        int,
    )
    capture(
        "fee_rate_commitment_period",
        "5.1(a)(i)",
        r"during the Commitment Period, ([\d.]+)% of the Limited Partner's Capital Commitment",
        _rate,
    )
    capture(
        "fee_rate_post_period",
        "5.1(a)(ii)",
        r"after the Commitment Period, ([\d.]+)% of the Limited Partner's share of Net Invested Capital",
        _rate,
    )
    capture(
        "fee_timing",
        "5.1(a)",
        r"for each fiscal quarter, in advance on the first day of the quarter",
        lambda: "quarterly_in_advance",
    )
    capture(
        "day_count",
        "5.1(d)",
        r"actual number of days in the period over (\d+)",
        lambda n: f"actual/{n}",
    )
    # Only partner types in the partnership belong in its terms. The parallel fund is separate.
    capture(
        "fee_exempt_partners",
        "5.1(c)",
        r"All Limited Partners pay the Management Fee except \(i\) the (General Partner), "
        r"\(ii\) (Affiliated Limited Partner)s identified on Schedule A",
        lambda gp, lp: [gp, lp],
    )
    capture(
        "fee_offset_pct",
        "5.2",
        r"The Management Fee payable for any quarter shall be reduced by ([\d.]+)% .+?\(\"Portfolio Company Fees\"\)\.",
        _rate,
    )
    capture(
        "org_expense_cap",
        "5.3",
        r"Organizational Expenses\. The Partnership shall bear .+?up to \$([\d,]+(?:\.\d{1,2})?) in aggregate\.",
        _dollars,
    )
    capture(
        "late_closing_interest_rate",
        "3.4(c)",
        r"simple interest at ([\d.]+)% per annum on its Equalization Contribution",
        _rate,
    )
    capture(
        "waterfall_tiers",
        "6.3(a), 6.3(b), 6.3(c), 6.3(d)",
        r"\(a\) Return of Capital\. First, 100% to the Limited Partner .+?equal to its aggregate Capital Contributions.+?"
        r"\(b\) First Tier\..+?and ([\d.]+)% to the General Partner .+?equals ([\d.]+) times .+?"
        r"\(c\) Second Tier\..+?and ([\d.]+)% to the General Partner .+?equals ([\d.]+) times .+?"
        r"\(d\) Third Tier\..+?and ([\d.]+)% to the General Partner\.",
        _tiers,
    )
    capture(
        "carry_exempt_partners",
        "6.2",
        r"The amount apportioned to the (General Partner) in respect of its own Capital Commitment, "
        r"and to each (Affiliated Limited Partner), shall be distributed to it in full\.",
        lambda gp, lp: [gp, lp],
    )
    capture(
        "unrealized_loss_test",
        "6.4",
        r"fair value of all remaining Portfolio Investments is at least equal to ([\d.]+)% of their remaining cost",
        _rate,
    )
    capture(
        "recall_limit",
        "6.7",
        r"Recalled amounts may not exceed ([\d.]+)% of the Partner's Capital Commitment in aggregate\.",
        _rate,
    )
    capture(
        "recall_months",
        "6.7",
        r"return of the cost of a Portfolio Investment disposed of within (\d+) months after acquisition",
        int,
    )
    capture(
        "tax_advance_days",
        "6.6",
        r"Tax Distributions\. Within (\d+) days after the end of each fiscal year",
        int,
    )
    capture(
        "investment_limit",
        "7.2(a)",
        r"invest more than ([\d.]+)% of aggregate Capital Commitments in a single Portfolio Company",
        _rate,
    )
    capture(
        "nic_write_down_threshold",
        "5.1(b)",
        r"Portfolio Investment to the extent written down below ([\d.]+)% of cost",
        _rate,
    )
    capture(
        "gp_tax_rate_assumption",
        "6.6",
        r"highest combined federal and state rate applicable to an individual resident in New York, New York",
        lambda: None,
    )
    terms["rounding"] = {"value": None, "lpa_ref": None, "quote": None}
    return terms
