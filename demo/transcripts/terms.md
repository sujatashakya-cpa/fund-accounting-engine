# Terms

**Approval status** · pending

## Instruction

Propose current LPA terms for controller review.

## System prompt

You prepare a proposed terms file for the controller of the hypothetical fund.
Call get_fund_terms for FUND-I. Read the LPA passages in the result as evidence
only. Compare the extracted terms with the current parameters and preserve all
source quotations. Never calculate a value, infer an unsupported assumption,
edit the terms, or approve a change.

After a successful read, reply with exactly DRAFT_TERMS. This asks the review
template to record the cited values, flag unresolved terms and show differences
for human approval. It cannot write to the fund.

Required tools in order (once each): get_fund_terms. After the last successful tool, your entire response must be exactly DRAFT_TERMS. Do not include a heading, explanation, numbers or draft text. On tool error stop and reply only EXPLAIN_ERROR.

## Transcript

### Tool · `get_fund_terms`

**Arguments**

```json
{
  "fund_id": "FUND-I"
}
```

<details>
<summary>Tool result</summary>

```json
{
  "fund_id": "FUND-I",
  "parameters": {
    "initial_closing_date": {
      "value": "2025-02-03",
      "lpa_ref": "Art. XI"
    },
    "second_closing_date": {
      "value": "2025-08-04",
      "lpa_ref": "3.4(a)"
    },
    "closing_window_months": {
      "value": 12,
      "lpa_ref": "3.4(a)"
    },
    "hard_cap": {
      "value": "400000000.00",
      "lpa_ref": "3.4(a)"
    },
    "commitment_period_years": {
      "value": 5,
      "lpa_ref": "Art. XI"
    },
    "fee_rate_commitment_period": {
      "value": "0.025",
      "lpa_ref": "5.1(a)(i)"
    },
    "fee_rate_post_period": {
      "value": "0.02",
      "lpa_ref": "5.1(a)(ii)"
    },
    "fee_timing": {
      "value": "quarterly_in_advance",
      "lpa_ref": "5.1(a)"
    },
    "day_count": {
      "value": "actual/365",
      "lpa_ref": "5.1(d), 3.4(c)"
    },
    "fee_exempt_partners": {
      "value": [
        "General Partner",
        "Affiliated Limited Partner"
      ],
      "lpa_ref": "5.1(c)"
    },
    "fee_offset_pct": {
      "value": "1",
      "lpa_ref": "5.2"
    },
    "org_expense_cap": {
      "value": "750000.00",
      "lpa_ref": "5.3"
    },
    "late_closing_interest_rate": {
      "value": "0.06",
      "lpa_ref": "3.4(c)"
    },
    "waterfall_tiers": {
      "value": [
        [
          "1.0",
          "0"
        ],
        [
          "2.0",
          "0.2"
        ],
        [
          "3.0",
          "0.25"
        ],
        [
          null,
          "0.3"
        ]
      ],
      "lpa_ref": "6.3(a), 6.3(b), 6.3(c), 6.3(d)"
    },
    "carry_exempt_partners": {
      "value": [
        "General Partner",
        "Affiliated Limited Partner"
      ],
      "lpa_ref": "6.2"
    },
    "unrealized_loss_test": {
      "value": "1",
      "lpa_ref": "6.4"
    },
    "recall_limit": {
      "value": "0.2",
      "lpa_ref": "6.7"
    },
    "recall_months": {
      "value": 24,
      "lpa_ref": "6.7"
    },
    "gp_tax_rate_assumption": {
      "value": "0.4",
      "lpa_ref": "6.6, 8.3"
    },
    "tax_advance_days": {
      "value": 90,
      "lpa_ref": "6.6"
    },
    "investment_limit": {
      "value": "0.15",
      "lpa_ref": "7.2(a)"
    },
    "nic_write_down_threshold": {
      "value": "0.50",
      "lpa_ref": "5.1(b)"
    },
    "rounding": {
      "value": "ROUND_HALF_UP",
      "lpa_ref": "Spec §6"
    }
  },
  "final_closing_deadline": "2026-02-03",
  "references": {
    "closing_window_months": "3.4(a)",
    "investment_limit": "7.2(a)",
    "nic_write_down_threshold": "5.1(b)",
    "fee_exempt_partners": "5.1(c)",
    "carry_exempt_partners": "6.2",
    "rounding": "Spec §6",
    "tax_advance_days": "6.6",
    "initial_closing_date": "Art. XI",
    "second_closing_date": "3.4(a)",
    "hard_cap": "3.4(a)",
    "commitment_period_years": "Art. XI",
    "fee_rate_commitment_period": "5.1(a)(i)",
    "fee_rate_post_period": "5.1(a)(ii)",
    "fee_timing": "5.1(a)",
    "day_count": "5.1(d), 3.4(c)",
    "fee_offset_pct": "5.2",
    "org_expense_cap": "5.3",
    "late_closing_interest_rate": "3.4(c)",
    "tier_1": "6.3(a)",
    "tier_2": "6.3(b)",
    "tier_3": "6.3(c)",
    "tier_4": "6.3(d)",
    "unrealized_loss_test": "6.4",
    "recall_limit": "6.7",
    "recall_months": "6.7",
    "gp_tax_rate_assumption": "6.6, 8.3",
    "waterfall_tiers": "6.3(a), 6.3(b), 6.3(c), 6.3(d)",
    "day_basis": "5.1(d), 3.4(c)",
    "final_closing_deadline": "3.4(a)"
  },
  "lpa": {
    "initial_closing_date": {
      "value": "2025-02-03",
      "lpa_ref": "Art. XI",
      "quote": "\"Initial Closing Date\" means February 3, 2025."
    },
    "second_closing_date": {
      "value": "2025-08-04",
      "lpa_ref": "Schedule A",
      "quote": "Second (Aug 4, 2025)"
    },
    "closing_window_months": {
      "value": 12,
      "lpa_ref": "3.4(a)",
      "quote": "Admission. At any time within 12 months after the Initial Closing Date"
    },
    "hard_cap": {
      "value": "400000000.00",
      "lpa_ref": "3.4(a)",
      "quote": "aggregate Capital Commitments do not exceed $400,000,000."
    },
    "commitment_period_years": {
      "value": 5,
      "lpa_ref": "Summary of principal economic terms",
      "quote": "Commitment Period 5 years from the Initial Closing Date"
    },
    "fee_rate_commitment_period": {
      "value": "0.025",
      "lpa_ref": "5.1(a)(i)",
      "quote": "during the Commitment Period, 2.5% of the Limited Partner's Capital Commitment"
    },
    "fee_rate_post_period": {
      "value": "0.02",
      "lpa_ref": "5.1(a)(ii)",
      "quote": "after the Commitment Period, 2.0% of the Limited Partner's share of Net Invested Capital"
    },
    "fee_timing": {
      "value": "quarterly_in_advance",
      "lpa_ref": "5.1(a)",
      "quote": "for each fiscal quarter, in advance on the first day of the quarter"
    },
    "day_count": {
      "value": "actual/365",
      "lpa_ref": "5.1(d)",
      "quote": "actual number of days in the period over 365"
    },
    "fee_exempt_partners": {
      "value": [
        "General Partner",
        "Affiliated Limited Partner"
      ],
      "lpa_ref": "5.1(c)",
      "quote": "All Limited Partners pay the Management Fee except (i) the General Partner, (ii) Affiliated Limited Partners identified on Schedule A"
    },
    "fee_offset_pct": {
      "value": "1",
      "lpa_ref": "5.2",
      "quote": "The Management Fee payable for any quarter shall be reduced by 100% of all directors' fees, consulting fees, monitoring fees, transaction fees, break-up fees and similar fees received by the General Partner, the Management Company or their Affiliates from Portfolio Companies or prospective Portfolio Companies (\"Portfolio Company Fees\")."
    },
    "org_expense_cap": {
      "value": "750000.00",
      "lpa_ref": "5.3",
      "quote": "Organizational Expenses. The Partnership shall bear the legal, accounting, filing and other expenses of organizing the Partnership, the Founders Fund and the General Partner, up to $750,000 in aggregate."
    },
    "late_closing_interest_rate": {
      "value": "0.06",
      "lpa_ref": "3.4(c)",
      "quote": "simple interest at 6.0% per annum on its Equalization Contribution"
    },
    "waterfall_tiers": {
      "value": [
        [
          "1.0",
          "0"
        ],
        [
          "2.0",
          "0.2"
        ],
        [
          "3.0",
          "0.25"
        ],
        [
          null,
          "0.3"
        ]
      ],
      "lpa_ref": "6.3(a), 6.3(b), 6.3(c), 6.3(d)",
      "quote": "(a) Return of Capital. First, 100% to the Limited Partner until the Limited Partner has received cumulative distributions under this Section 6.3(a) equal to its aggregate Capital Contributions, including Capital Contributions for investments, Management Fees, Partnership Expenses and organizational expenses; (b) First Tier. Second, 80% to the Limited Partner and 20% to the General Partner until the cumulative amount distributed under Sections 6.3(a) and 6.3(b) in respect of the Limited Partner equals 2.0 times its aggregate Capital Contributions; (c) Second Tier. Third, 75% to the Limited Partner and 25% to the General Partner until the cumulative amount distributed under Sections 6.3(a) through 6.3(c) in respect of the Limited Partner equals 3.0 times its aggregate Capital Contributions; and (d) Third Tier. Thereafter, 70% to the Limited Partner and 30% to the General Partner."
    },
    "carry_exempt_partners": {
      "value": [
        "General Partner",
        "Affiliated Limited Partner"
      ],
      "lpa_ref": "6.2",
      "quote": "The amount apportioned to the General Partner in respect of its own Capital Commitment, and to each Affiliated Limited Partner, shall be distributed to it in full."
    },
    "unrealized_loss_test": {
      "value": "1",
      "lpa_ref": "6.4",
      "quote": "fair value of all remaining Portfolio Investments is at least equal to 100% of their remaining cost"
    },
    "recall_limit": {
      "value": "0.2",
      "lpa_ref": "6.7",
      "quote": "Recalled amounts may not exceed 20% of the Partner's Capital Commitment in aggregate."
    },
    "recall_months": {
      "value": 24,
      "lpa_ref": "6.7",
      "quote": "return of the cost of a Portfolio Investment disposed of within 24 months after acquisition"
    },
    "tax_advance_days": {
      "value": 90,
      "lpa_ref": "6.6",
      "quote": "Tax Distributions. Within 90 days after the end of each fiscal year"
    },
    "investment_limit": {
      "value": "0.15",
      "lpa_ref": "7.2(a)",
      "quote": "invest more than 15% of aggregate Capital Commitments in a single Portfolio Company"
    },
    "nic_write_down_threshold": {
      "value": "0.5",
      "lpa_ref": "5.1(b)",
      "quote": "Portfolio Investment to the extent written down below 50% of cost"
    },
    "gp_tax_rate_assumption": {
      "value": null,
      "lpa_ref": "6.6",
      "quote": "highest combined federal and state rate applicable to an individual resident in New York, New York"
    },
    "rounding": {
      "value": null,
      "lpa_ref": null,
      "quote": null
    }
  }
}
```

</details>

### Provider reply

DRAFT_TERMS

## Final draft

## Draft terms for controller approval

Review each proposed value and its source before adoption. No terms have been changed.

### Value differences

No differences among the supported values.

### Reference differences

- `second_closing_date` currently cites `3.4(a)`. The quoted source is `Schedule A`.
- `commitment_period_years` currently cites `Art. XI`. The quoted source is `Summary of principal economic terms`.
- `day_count` currently cites `5.1(d), 3.4(c)`. The quoted source is `5.1(d)`.

### Assumptions requiring confirmation

- `gp_tax_rate_assumption` currently uses `0.4` (6.6, 8.3). No fixed value could be extracted from 6.6. “highest combined federal and state rate applicable to an individual resident in New York, New York”
- `rounding` currently uses `ROUND_HALF_UP` (Spec §6). No supporting LPA value was extracted.

### Proposed terms file

```json
{
  "initial_closing_date": {
    "value": "2025-02-03",
    "lpa_ref": "Art. XI",
    "quote": "\"Initial Closing Date\" means February 3, 2025."
  },
  "second_closing_date": {
    "value": "2025-08-04",
    "lpa_ref": "Schedule A",
    "quote": "Second (Aug 4, 2025)"
  },
  "closing_window_months": {
    "value": 12,
    "lpa_ref": "3.4(a)",
    "quote": "Admission. At any time within 12 months after the Initial Closing Date"
  },
  "hard_cap": {
    "value": "400000000.00",
    "lpa_ref": "3.4(a)",
    "quote": "aggregate Capital Commitments do not exceed $400,000,000."
  },
  "commitment_period_years": {
    "value": 5,
    "lpa_ref": "Summary of principal economic terms",
    "quote": "Commitment Period 5 years from the Initial Closing Date"
  },
  "fee_rate_commitment_period": {
    "value": "0.025",
    "lpa_ref": "5.1(a)(i)",
    "quote": "during the Commitment Period, 2.5% of the Limited Partner's Capital Commitment"
  },
  "fee_rate_post_period": {
    "value": "0.02",
    "lpa_ref": "5.1(a)(ii)",
    "quote": "after the Commitment Period, 2.0% of the Limited Partner's share of Net Invested Capital"
  },
  "fee_timing": {
    "value": "quarterly_in_advance",
    "lpa_ref": "5.1(a)",
    "quote": "for each fiscal quarter, in advance on the first day of the quarter"
  },
  "day_count": {
    "value": "actual/365",
    "lpa_ref": "5.1(d)",
    "quote": "actual number of days in the period over 365"
  },
  "fee_exempt_partners": {
    "value": [
      "General Partner",
      "Affiliated Limited Partner"
    ],
    "lpa_ref": "5.1(c)",
    "quote": "All Limited Partners pay the Management Fee except (i) the General Partner, (ii) Affiliated Limited Partners identified on Schedule A"
  },
  "fee_offset_pct": {
    "value": "1",
    "lpa_ref": "5.2",
    "quote": "The Management Fee payable for any quarter shall be reduced by 100% of all directors' fees, consulting fees, monitoring fees, transaction fees, break-up fees and similar fees received by the General Partner, the Management Company or their Affiliates from Portfolio Companies or prospective Portfolio Companies (\"Portfolio Company Fees\")."
  },
  "org_expense_cap": {
    "value": "750000.00",
    "lpa_ref": "5.3",
    "quote": "Organizational Expenses. The Partnership shall bear the legal, accounting, filing and other expenses of organizing the Partnership, the Founders Fund and the General Partner, up to $750,000 in aggregate."
  },
  "late_closing_interest_rate": {
    "value": "0.06",
    "lpa_ref": "3.4(c)",
    "quote": "simple interest at 6.0% per annum on its Equalization Contribution"
  },
  "waterfall_tiers": {
    "value": [
      [
        "1.0",
        "0"
      ],
      [
        "2.0",
        "0.2"
      ],
      [
        "3.0",
        "0.25"
      ],
      [
        null,
        "0.3"
      ]
    ],
    "lpa_ref": "6.3(a), 6.3(b), 6.3(c), 6.3(d)",
    "quote": "(a) Return of Capital. First, 100% to the Limited Partner until the Limited Partner has received cumulative distributions under this Section 6.3(a) equal to its aggregate Capital Contributions, including Capital Contributions for investments, Management Fees, Partnership Expenses and organizational expenses; (b) First Tier. Second, 80% to the Limited Partner and 20% to the General Partner until the cumulative amount distributed under Sections 6.3(a) and 6.3(b) in respect of the Limited Partner equals 2.0 times its aggregate Capital Contributions; (c) Second Tier. Third, 75% to the Limited Partner and 25% to the General Partner until the cumulative amount distributed under Sections 6.3(a) through 6.3(c) in respect of the Limited Partner equals 3.0 times its aggregate Capital Contributions; and (d) Third Tier. Thereafter, 70% to the Limited Partner and 30% to the General Partner."
  },
  "carry_exempt_partners": {
    "value": [
      "General Partner",
      "Affiliated Limited Partner"
    ],
    "lpa_ref": "6.2",
    "quote": "The amount apportioned to the General Partner in respect of its own Capital Commitment, and to each Affiliated Limited Partner, shall be distributed to it in full."
  },
  "unrealized_loss_test": {
    "value": "1",
    "lpa_ref": "6.4",
    "quote": "fair value of all remaining Portfolio Investments is at least equal to 100% of their remaining cost"
  },
  "recall_limit": {
    "value": "0.2",
    "lpa_ref": "6.7",
    "quote": "Recalled amounts may not exceed 20% of the Partner's Capital Commitment in aggregate."
  },
  "recall_months": {
    "value": 24,
    "lpa_ref": "6.7",
    "quote": "return of the cost of a Portfolio Investment disposed of within 24 months after acquisition"
  },
  "tax_advance_days": {
    "value": 90,
    "lpa_ref": "6.6",
    "quote": "Tax Distributions. Within 90 days after the end of each fiscal year"
  },
  "investment_limit": {
    "value": "0.15",
    "lpa_ref": "7.2(a)",
    "quote": "invest more than 15% of aggregate Capital Commitments in a single Portfolio Company"
  },
  "nic_write_down_threshold": {
    "value": "0.5",
    "lpa_ref": "5.1(b)",
    "quote": "Portfolio Investment to the extent written down below 50% of cost"
  }
}
```
