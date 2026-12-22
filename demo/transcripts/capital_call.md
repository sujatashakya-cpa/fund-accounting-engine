# Capital Call

**Approval status** · pending

## Instruction

Call 23.2M on 2026-03-02 for Copperleaf follow-on 8M, Fernwick 14M and 1.2M expenses

## System prompt

You prepare capital call notices for FUND-I. Never compute an amount or send,
approve or post a notice. Call preview_capital_call once. Pass the stated total
as total for independent checking, and use INV02-B for the Copperleaf follow-on,
INV06-S for Fernwick and fund_expenses for expenses. Copy amounts as strings including
any M suffix. For a single general investment use investments and total. The sample payment on 2026-03-02 has notice date 2026-02-16.
For a different payment use the supplied notice and due dates.

Call run_tieouts with the returned fund_id, as_of and preview_id. Then reply
only DRAFT_CALL. The template binds each LP's amounts, due date, unfunded
and wire placeholder to that partner. It separates the GP funding record
and withholds notices on failure. On any tool error stop and reply only
EXPLAIN_ERROR so the controller sees the reason.

## Transcript

### Tool · `preview_capital_call`

**Arguments**

```json
{
  "fund_id": "FUND-I",
  "call_date": "2026-02-16",
  "due_date": "2026-03-02",
  "amounts_by_purpose": {
    "INV02-B": "8M",
    "INV06-S": "14M",
    "fund_expenses": "1.2M",
    "total": "23.2M"
  }
}
```

<details>
<summary>Tool result</summary>

```json
{
  "fund_id": "FUND-I",
  "preview_id": "71e50fdaf1b94f7f8adecc26d6666dc3",
  "as_of": "2026-03-02",
  "event_ids": [
    "CALL-004"
  ],
  "lines": [
    {
      "event_id": "CALL-004",
      "partner_id": "GP",
      "component": "fund_expense",
      "amount": "12413.79",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.01034482758620689655172413793",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:0",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "LP01",
      "component": "fund_expense",
      "amount": "206896.54",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.1724137931034482758620689655",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:1",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "LP02",
      "component": "fund_expense",
      "amount": "165517.24",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.1379310344827586206896551724",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:2",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "LP03",
      "component": "fund_expense",
      "amount": "124137.93",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.1034482758620689655172413793",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:3",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "LP04",
      "component": "fund_expense",
      "amount": "124137.93",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.1034482758620689655172413793",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:4",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "LP05",
      "component": "fund_expense",
      "amount": "82758.62",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.06896551724137931034482758621",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:5",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "LP06",
      "component": "fund_expense",
      "amount": "82758.62",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.06896551724137931034482758621",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:6",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "LP07",
      "component": "fund_expense",
      "amount": "62068.97",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.05172413793103448275862068966",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:7",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "LP08",
      "component": "fund_expense",
      "amount": "62068.97",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.05172413793103448275862068966",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:8",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "LP09",
      "component": "fund_expense",
      "amount": "20689.66",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.01724137931034482758620689655",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:9",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "LP10",
      "component": "fund_expense",
      "amount": "8275.86",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.006896551724137931034482758621",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:10",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "LP11",
      "component": "fund_expense",
      "amount": "103448.28",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.08620689655172413793103448276",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:11",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "LP12",
      "component": "fund_expense",
      "amount": "62068.97",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.05172413793103448275862068966",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:12",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "LP13",
      "component": "fund_expense",
      "amount": "82758.62",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.06896551724137931034482758621",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:13",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "GP",
      "component": "investment",
      "amount": "227586.21",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.01034482758620689655172413793",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:14",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "LP01",
      "component": "investment",
      "amount": "3793103.46",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.1724137931034482758620689655",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:15",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "LP02",
      "component": "investment",
      "amount": "3034482.76",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.1379310344827586206896551724",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:16",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "LP03",
      "component": "investment",
      "amount": "2275862.07",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.1034482758620689655172413793",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:17",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "LP04",
      "component": "investment",
      "amount": "2275862.07",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.1034482758620689655172413793",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:18",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "LP05",
      "component": "investment",
      "amount": "1517241.38",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.06896551724137931034482758621",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:19",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "LP06",
      "component": "investment",
      "amount": "1517241.38",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.06896551724137931034482758621",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:20",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "LP07",
      "component": "investment",
      "amount": "1137931.03",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.05172413793103448275862068966",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:21",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "LP08",
      "component": "investment",
      "amount": "1137931.03",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.05172413793103448275862068966",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:22",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "LP09",
      "component": "investment",
      "amount": "379310.34",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.01724137931034482758620689655",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:23",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "LP10",
      "component": "investment",
      "amount": "151724.14",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.006896551724137931034482758621",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:24",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "LP11",
      "component": "investment",
      "amount": "1896551.72",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.08620689655172413793103448276",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:25",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "LP12",
      "component": "investment",
      "amount": "1137931.03",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.05172413793103448275862068966",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:26",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    },
    {
      "event_id": "CALL-004",
      "partner_id": "LP13",
      "component": "investment",
      "amount": "1517241.38",
      "basis": "Purpose × Percentage, reconciled to partner call",
      "basis_value": "0.06896551724137931034482758621",
      "lpa_ref": "3.3, 4.2",
      "source_id": null,
      "line_id": "71e50fdaf1b94f7f8adecc26d6666dc3:CALL-004:27",
      "effective_date": "2026-03-02",
      "quarter": "Q1 2026"
    }
  ],
  "tieouts": [
    {
      "check_id": "TO-01",
      "event_id": "CALL-004",
      "expected": "23200000.00",
      "actual": "23200000.00",
      "status": "PASS",
      "detail": "",
      "difference": "0.00"
    },
    {
      "check_id": "TO-02",
      "event_id": "CALL-004",
      "expected": "100.000000",
      "actual": "100.000000",
      "status": "PASS",
      "detail": "",
      "difference": "0.000000"
    },
    {
      "check_id": "TO-03",
      "event_id": "CALL-004",
      "expected": "13363914.09",
      "actual": "13363914.09",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-04",
      "event_id": "CALL-004",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-05",
      "event_id": "CALL-004",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-06",
      "event_id": "CALL-004",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-07",
      "event_id": "CALL-004",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-08",
      "event_id": "CALL-004",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-09",
      "event_id": "CALL-004",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-10",
      "event_id": "CALL-004",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-11",
      "event_id": "CALL-004",
      "expected": "750000.00",
      "actual": "600000.00",
      "status": "PASS",
      "detail": "Organizational expense cap",
      "difference": "-150000.00"
    },
    {
      "check_id": "TO-12",
      "event_id": "CALL-004",
      "expected": "43500000.00",
      "actual": "14000000.00",
      "status": "PASS",
      "detail": "Company concentration",
      "difference": "-29500000.00"
    }
  ],
  "call_date": "2026-02-16",
  "due_date": "2026-03-02",
  "total": "23200000.00",
  "by_partner": {
    "GP": {
      "by_purpose": {
        "Fund expenses": "12413.79",
        "Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round))": "82758.62",
        "Fernwick Compliance, Inc. (Seed Preferred)": "144827.59"
      },
      "amount": "240000.00",
      "unfunded_after": "2041034.48"
    },
    "LP01": {
      "by_purpose": {
        "Fund expenses": "206896.54",
        "Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round))": "1379310.35",
        "Fernwick Compliance, Inc. (Seed Preferred)": "2413793.11"
      },
      "amount": "4000000.00",
      "unfunded_after": "32589579.75"
    },
    "LP02": {
      "by_purpose": {
        "Fund expenses": "165517.24",
        "Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round))": "1103448.28",
        "Fernwick Compliance, Inc. (Seed Preferred)": "1931034.48"
      },
      "amount": "3200000.00",
      "unfunded_after": "26153684.35"
    },
    "LP03": {
      "by_purpose": {
        "Fund expenses": "124137.93",
        "Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round))": "827586.21",
        "Fernwick Compliance, Inc. (Seed Preferred)": "1448275.86"
      },
      "amount": "2400000.00",
      "unfunded_after": "19553747.86"
    },
    "LP04": {
      "by_purpose": {
        "Fund expenses": "124137.93",
        "Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round))": "827586.21",
        "Fernwick Compliance, Inc. (Seed Preferred)": "1448275.86"
      },
      "amount": "2400000.00",
      "unfunded_after": "19553747.86"
    },
    "LP05": {
      "by_purpose": {
        "Fund expenses": "82758.62",
        "Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round))": "551724.14",
        "Fernwick Compliance, Inc. (Seed Preferred)": "965517.24"
      },
      "amount": "1600000.00",
      "unfunded_after": "13035831.90"
    },
    "LP06": {
      "by_purpose": {
        "Fund expenses": "82758.62",
        "Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round))": "551724.14",
        "Fernwick Compliance, Inc. (Seed Preferred)": "965517.24"
      },
      "amount": "1600000.00",
      "unfunded_after": "13035831.90"
    },
    "LP07": {
      "by_purpose": {
        "Fund expenses": "62068.97",
        "Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round))": "413793.10",
        "Fernwick Compliance, Inc. (Seed Preferred)": "724137.93"
      },
      "amount": "1200000.00",
      "unfunded_after": "9776873.93"
    },
    "LP08": {
      "by_purpose": {
        "Fund expenses": "62068.97",
        "Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round))": "413793.10",
        "Fernwick Compliance, Inc. (Seed Preferred)": "724137.93"
      },
      "amount": "1200000.00",
      "unfunded_after": "9776873.93"
    },
    "LP09": {
      "by_purpose": {
        "Fund expenses": "20689.66",
        "Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round))": "137931.03",
        "Fernwick Compliance, Inc. (Seed Preferred)": "241379.31"
      },
      "amount": "400000.00",
      "unfunded_after": "3258957.98"
    },
    "LP10": {
      "by_purpose": {
        "Fund expenses": "8275.86",
        "Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round))": "55172.41",
        "Fernwick Compliance, Inc. (Seed Preferred)": "96551.73"
      },
      "amount": "160000.00",
      "unfunded_after": "1360689.66"
    },
    "LP11": {
      "by_purpose": {
        "Fund expenses": "103448.28",
        "Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round))": "689655.17",
        "Fernwick Compliance, Inc. (Seed Preferred)": "1206896.55"
      },
      "amount": "2000000.00",
      "unfunded_after": "16704892.62"
    },
    "LP12": {
      "by_purpose": {
        "Fund expenses": "62068.97",
        "Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round))": "413793.10",
        "Fernwick Compliance, Inc. (Seed Preferred)": "724137.93"
      },
      "amount": "1200000.00",
      "unfunded_after": "10022935.58"
    },
    "LP13": {
      "by_purpose": {
        "Fund expenses": "82758.62",
        "Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round))": "551724.14",
        "Fernwick Compliance, Inc. (Seed Preferred)": "965517.24"
      },
      "amount": "1600000.00",
      "unfunded_after": "13363914.09"
    }
  }
}
```

</details>

### Tool · `run_tieouts`

**Arguments**

```json
{
  "fund_id": "FUND-I",
  "as_of": "2026-03-02",
  "preview_id": "71e50fdaf1b94f7f8adecc26d6666dc3"
}
```

<details>
<summary>Tool result</summary>

```json
{
  "fund_id": "FUND-I",
  "as_of": "2026-03-02",
  "preview_id": "71e50fdaf1b94f7f8adecc26d6666dc3",
  "tieouts": [
    {
      "check_id": "TO-01",
      "event_id": "CALL-004",
      "expected": "23200000.00",
      "actual": "23200000.00",
      "status": "PASS",
      "detail": "",
      "difference": "0.00"
    },
    {
      "check_id": "TO-02",
      "event_id": "CALL-004",
      "expected": "100.000000",
      "actual": "100.000000",
      "status": "PASS",
      "detail": "",
      "difference": "0.000000"
    },
    {
      "check_id": "TO-03",
      "event_id": "CALL-004",
      "expected": "13363914.09",
      "actual": "13363914.09",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-04",
      "event_id": "CALL-004",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-05",
      "event_id": "CALL-004",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-06",
      "event_id": "CALL-004",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-07",
      "event_id": "CALL-004",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-08",
      "event_id": "CALL-004",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-09",
      "event_id": "CALL-004",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-10",
      "event_id": "CALL-004",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-11",
      "event_id": "CALL-004",
      "expected": "750000.00",
      "actual": "600000.00",
      "status": "PASS",
      "detail": "Organizational expense cap",
      "difference": "-150000.00"
    },
    {
      "check_id": "TO-12",
      "event_id": "CALL-004",
      "expected": "43500000.00",
      "actual": "14000000.00",
      "status": "PASS",
      "detail": "Company concentration",
      "difference": "-29500000.00"
    }
  ]
}
```

</details>

### Provider reply

DRAFT_CALL

## Final draft

## Controller review

All applicable controls passed.

### Internal GP funding

Please fund **$240,000.00** by 2026-03-02.

- Fund expenses — $12,413.79
- Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round)) — $82,758.62
- Fernwick Compliance, Inc. (Seed Preferred) — $144,827.59

Unfunded after payment — $2,041,034.48

Wire instructions — [Insert independently verified instructions]

---

### Capital call · LP01

Please fund **$4,000,000.00** by 2026-03-02.

- Fund expenses — $206,896.54
- Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round)) — $1,379,310.35
- Fernwick Compliance, Inc. (Seed Preferred) — $2,413,793.11

Unfunded after payment — $32,589,579.75

Wire instructions — [Insert independently verified instructions]

---

### Capital call · LP02

Please fund **$3,200,000.00** by 2026-03-02.

- Fund expenses — $165,517.24
- Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round)) — $1,103,448.28
- Fernwick Compliance, Inc. (Seed Preferred) — $1,931,034.48

Unfunded after payment — $26,153,684.35

Wire instructions — [Insert independently verified instructions]

---

### Capital call · LP03

Please fund **$2,400,000.00** by 2026-03-02.

- Fund expenses — $124,137.93
- Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round)) — $827,586.21
- Fernwick Compliance, Inc. (Seed Preferred) — $1,448,275.86

Unfunded after payment — $19,553,747.86

Wire instructions — [Insert independently verified instructions]

---

### Capital call · LP04

Please fund **$2,400,000.00** by 2026-03-02.

- Fund expenses — $124,137.93
- Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round)) — $827,586.21
- Fernwick Compliance, Inc. (Seed Preferred) — $1,448,275.86

Unfunded after payment — $19,553,747.86

Wire instructions — [Insert independently verified instructions]

---

### Capital call · LP05

Please fund **$1,600,000.00** by 2026-03-02.

- Fund expenses — $82,758.62
- Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round)) — $551,724.14
- Fernwick Compliance, Inc. (Seed Preferred) — $965,517.24

Unfunded after payment — $13,035,831.90

Wire instructions — [Insert independently verified instructions]

---

### Capital call · LP06

Please fund **$1,600,000.00** by 2026-03-02.

- Fund expenses — $82,758.62
- Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round)) — $551,724.14
- Fernwick Compliance, Inc. (Seed Preferred) — $965,517.24

Unfunded after payment — $13,035,831.90

Wire instructions — [Insert independently verified instructions]

---

### Capital call · LP07

Please fund **$1,200,000.00** by 2026-03-02.

- Fund expenses — $62,068.97
- Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round)) — $413,793.10
- Fernwick Compliance, Inc. (Seed Preferred) — $724,137.93

Unfunded after payment — $9,776,873.93

Wire instructions — [Insert independently verified instructions]

---

### Capital call · LP08

Please fund **$1,200,000.00** by 2026-03-02.

- Fund expenses — $62,068.97
- Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round)) — $413,793.10
- Fernwick Compliance, Inc. (Seed Preferred) — $724,137.93

Unfunded after payment — $9,776,873.93

Wire instructions — [Insert independently verified instructions]

---

### Capital call · LP09

Please fund **$400,000.00** by 2026-03-02.

- Fund expenses — $20,689.66
- Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round)) — $137,931.03
- Fernwick Compliance, Inc. (Seed Preferred) — $241,379.31

Unfunded after payment — $3,258,957.98

Wire instructions — [Insert independently verified instructions]

---

### Capital call · LP10

Please fund **$160,000.00** by 2026-03-02.

- Fund expenses — $8,275.86
- Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round)) — $55,172.41
- Fernwick Compliance, Inc. (Seed Preferred) — $96,551.73

Unfunded after payment — $1,360,689.66

Wire instructions — [Insert independently verified instructions]

---

### Capital call · LP11

Please fund **$2,000,000.00** by 2026-03-02.

- Fund expenses — $103,448.28
- Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round)) — $689,655.17
- Fernwick Compliance, Inc. (Seed Preferred) — $1,206,896.55

Unfunded after payment — $16,704,892.62

Wire instructions — [Insert independently verified instructions]

---

### Capital call · LP12

Please fund **$1,200,000.00** by 2026-03-02.

- Fund expenses — $62,068.97
- Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round)) — $413,793.10
- Fernwick Compliance, Inc. (Seed Preferred) — $724,137.93

Unfunded after payment — $10,022,935.58

Wire instructions — [Insert independently verified instructions]

---

### Capital call · LP13

Please fund **$1,600,000.00** by 2026-03-02.

- Fund expenses — $82,758.62
- Copperleaf Lending, Inc. (Series B Preferred (follow-on, down round)) — $551,724.14
- Fernwick Compliance, Inc. (Seed Preferred) — $965,517.24

Unfunded after payment — $13,363,914.09

Wire instructions — [Insert independently verified instructions]
