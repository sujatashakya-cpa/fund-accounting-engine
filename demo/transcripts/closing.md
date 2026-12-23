# Closing

**Approval status** · pending

## Instruction

Draft the subsequent closing notices from these increases. {"fund_id": "FUND-I", "closing_date": "2025-08-04", "new_commitments": {"LP02": 5000000, "LP11": 25000000, "LP12": 15000000, "LP13": 20000000}}

## System prompt

Prepare the subsequent closing for FUND-I. Call preview_closing with the
specified date and incremental commitments. Copy the JSON arguments exactly. An increase is a new tranche.
Never calculate amounts, edit terms, send notices, approve or post anything.
Call run_tieouts with the returned fund_id, as_of and preview_id.
Reply only DRAFT_CLOSING to request review notices. The template presents
both payable and receivable components together for each partner, including
LP02, with the net from the engine. It withholds notices on failure.
On any tool error stop and reply only EXPLAIN_ERROR.

Required tools in order (once each): preview_closing, run_tieouts. After the last successful tool, your entire response must be exactly DRAFT_CLOSING. Do not include a heading, explanation, numbers or draft text. On tool error stop and reply only EXPLAIN_ERROR.

## Transcript

### Tool · `preview_closing`

**Arguments**

```json
{
  "fund_id": "FUND-I",
  "closing_date": "2025-08-04",
  "new_commitments": {
    "LP02": 5000000,
    "LP11": 25000000,
    "LP12": 15000000,
    "LP13": 20000000
  }
}
```

<details>
<summary>Tool result</summary>

```json
{
  "fund_id": "FUND-I",
  "preview_id": "f422c5830b6740f798452e172309cb6c",
  "as_of": "2025-08-04",
  "event_ids": [
    "CL2",
    "EQ-001",
    "LI-001",
    "FCU-001",
    "REB-001",
    "LIP-001"
  ],
  "lines": [
    {
      "event_id": "CL2",
      "partner_id": "LP02",
      "component": "commitment",
      "amount": "5000000.00",
      "basis": "New commitment",
      "basis_value": "5000000.00",
      "lpa_ref": "3.1, 3.4(a)",
      "source_id": "CMT12",
      "line_id": "f422c5830b6740f798452e172309cb6c:CL2:0",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "CL2",
      "partner_id": "LP11",
      "component": "commitment",
      "amount": "25000000.00",
      "basis": "New commitment",
      "basis_value": "25000000.00",
      "lpa_ref": "3.1, 3.4(a)",
      "source_id": "CMT13",
      "line_id": "f422c5830b6740f798452e172309cb6c:CL2:1",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "CL2",
      "partner_id": "LP12",
      "component": "commitment",
      "amount": "15000000.00",
      "basis": "New commitment",
      "basis_value": "15000000.00",
      "lpa_ref": "3.1, 3.4(a)",
      "source_id": "CMT14",
      "line_id": "f422c5830b6740f798452e172309cb6c:CL2:2",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "CL2",
      "partner_id": "LP13",
      "component": "commitment",
      "amount": "20000000.00",
      "basis": "New commitment",
      "basis_value": "20000000.00",
      "lpa_ref": "3.1, 3.4(a)",
      "source_id": "CMT15",
      "line_id": "f422c5830b6740f798452e172309cb6c:CL2:3",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "EQ-001",
      "partner_id": "LP02",
      "component": "equalization",
      "amount": "387931.03",
      "basis": "Call × increase / post-close commitments",
      "basis_value": "0.01724137931034482758620689655",
      "lpa_ref": "3.4(b)",
      "source_id": "CALL-001",
      "line_id": "f422c5830b6740f798452e172309cb6c:EQ-001:0",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "EQ-001",
      "partner_id": "LP02",
      "component": "equalization",
      "amount": "310344.83",
      "basis": "Call × increase / post-close commitments",
      "basis_value": "0.01724137931034482758620689655",
      "lpa_ref": "3.4(b)",
      "source_id": "CALL-002",
      "line_id": "f422c5830b6740f798452e172309cb6c:EQ-001:1",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "EQ-001",
      "partner_id": "LP11",
      "component": "equalization",
      "amount": "1939655.17",
      "basis": "Call × increase / post-close commitments",
      "basis_value": "0.08620689655172413793103448276",
      "lpa_ref": "3.4(b)",
      "source_id": "CALL-001",
      "line_id": "f422c5830b6740f798452e172309cb6c:EQ-001:2",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "EQ-001",
      "partner_id": "LP11",
      "component": "equalization",
      "amount": "1551724.14",
      "basis": "Call × increase / post-close commitments",
      "basis_value": "0.08620689655172413793103448276",
      "lpa_ref": "3.4(b)",
      "source_id": "CALL-002",
      "line_id": "f422c5830b6740f798452e172309cb6c:EQ-001:3",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "EQ-001",
      "partner_id": "LP12",
      "component": "equalization",
      "amount": "1163793.10",
      "basis": "Call × increase / post-close commitments",
      "basis_value": "0.05172413793103448275862068966",
      "lpa_ref": "3.4(b)",
      "source_id": "CALL-001",
      "line_id": "f422c5830b6740f798452e172309cb6c:EQ-001:4",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "EQ-001",
      "partner_id": "LP12",
      "component": "equalization",
      "amount": "931034.48",
      "basis": "Call × increase / post-close commitments",
      "basis_value": "0.05172413793103448275862068966",
      "lpa_ref": "3.4(b)",
      "source_id": "CALL-002",
      "line_id": "f422c5830b6740f798452e172309cb6c:EQ-001:5",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "EQ-001",
      "partner_id": "LP13",
      "component": "equalization",
      "amount": "1551724.14",
      "basis": "Call × increase / post-close commitments",
      "basis_value": "0.06896551724137931034482758621",
      "lpa_ref": "3.4(b)",
      "source_id": "CALL-001",
      "line_id": "f422c5830b6740f798452e172309cb6c:EQ-001:6",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "EQ-001",
      "partner_id": "LP13",
      "component": "equalization",
      "amount": "1241379.31",
      "basis": "Call × increase / post-close commitments",
      "basis_value": "0.06896551724137931034482758621",
      "lpa_ref": "3.4(b)",
      "source_id": "CALL-002",
      "line_id": "f422c5830b6740f798452e172309cb6c:EQ-001:7",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "LI-001",
      "partner_id": "LP02",
      "component": "late_interest",
      "amount": "11606.05",
      "basis": "Equalization × annual rate × days / day basis",
      "basis_value": "0.02991780821917808219178082192",
      "lpa_ref": "3.4(c)",
      "source_id": "CALL-001",
      "line_id": "f422c5830b6740f798452e172309cb6c:LI-001:0",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "LI-001",
      "partner_id": "LP02",
      "component": "late_interest",
      "amount": "4846.48",
      "basis": "Equalization × annual rate × days / day basis",
      "basis_value": "0.01561643835616438356164383562",
      "lpa_ref": "3.4(c)",
      "source_id": "CALL-002",
      "line_id": "f422c5830b6740f798452e172309cb6c:LI-001:1",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "LI-001",
      "partner_id": "LP11",
      "component": "late_interest",
      "amount": "58030.23",
      "basis": "Equalization × annual rate × days / day basis",
      "basis_value": "0.02991780821917808219178082192",
      "lpa_ref": "3.4(c)",
      "source_id": "CALL-001",
      "line_id": "f422c5830b6740f798452e172309cb6c:LI-001:2",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "LI-001",
      "partner_id": "LP11",
      "component": "late_interest",
      "amount": "24232.40",
      "basis": "Equalization × annual rate × days / day basis",
      "basis_value": "0.01561643835616438356164383562",
      "lpa_ref": "3.4(c)",
      "source_id": "CALL-002",
      "line_id": "f422c5830b6740f798452e172309cb6c:LI-001:3",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "LI-001",
      "partner_id": "LP12",
      "component": "late_interest",
      "amount": "34818.14",
      "basis": "Equalization × annual rate × days / day basis",
      "basis_value": "0.02991780821917808219178082192",
      "lpa_ref": "3.4(c)",
      "source_id": "CALL-001",
      "line_id": "f422c5830b6740f798452e172309cb6c:LI-001:4",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "LI-001",
      "partner_id": "LP12",
      "component": "late_interest",
      "amount": "14539.44",
      "basis": "Equalization × annual rate × days / day basis",
      "basis_value": "0.01561643835616438356164383562",
      "lpa_ref": "3.4(c)",
      "source_id": "CALL-002",
      "line_id": "f422c5830b6740f798452e172309cb6c:LI-001:5",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "LI-001",
      "partner_id": "LP13",
      "component": "late_interest",
      "amount": "46424.19",
      "basis": "Equalization × annual rate × days / day basis",
      "basis_value": "0.02991780821917808219178082192",
      "lpa_ref": "3.4(c)",
      "source_id": "CALL-001",
      "line_id": "f422c5830b6740f798452e172309cb6c:LI-001:6",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "LI-001",
      "partner_id": "LP13",
      "component": "late_interest",
      "amount": "19385.92",
      "basis": "Equalization × annual rate × days / day basis",
      "basis_value": "0.01561643835616438356164383562",
      "lpa_ref": "3.4(c)",
      "source_id": "CALL-002",
      "line_id": "f422c5830b6740f798452e172309cb6c:LI-001:7",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "FCU-001",
      "partner_id": "LP02",
      "component": "fee_catch_up",
      "amount": "19520.55",
      "basis": "Quarterly fee on increase",
      "basis_value": "5000000.00",
      "lpa_ref": "5.1(e)",
      "source_id": "2025-01-01",
      "line_id": "f422c5830b6740f798452e172309cb6c:FCU-001:0",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "FCU-001",
      "partner_id": "LP02",
      "component": "fee_catch_up",
      "amount": "31250.00",
      "basis": "Quarterly fee on increase",
      "basis_value": "5000000.00",
      "lpa_ref": "5.1(e)",
      "source_id": "2025-04-01",
      "line_id": "f422c5830b6740f798452e172309cb6c:FCU-001:1",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "FCU-001",
      "partner_id": "LP02",
      "component": "fee_catch_up",
      "amount": "31250.00",
      "basis": "Quarterly fee on increase",
      "basis_value": "5000000.00",
      "lpa_ref": "5.1(e)",
      "source_id": "2025-07-01",
      "line_id": "f422c5830b6740f798452e172309cb6c:FCU-001:2",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "FCU-001",
      "partner_id": "LP11",
      "component": "fee_catch_up",
      "amount": "97602.74",
      "basis": "Quarterly fee on increase",
      "basis_value": "25000000.00",
      "lpa_ref": "5.1(e)",
      "source_id": "2025-01-01",
      "line_id": "f422c5830b6740f798452e172309cb6c:FCU-001:3",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "FCU-001",
      "partner_id": "LP11",
      "component": "fee_catch_up",
      "amount": "156250.00",
      "basis": "Quarterly fee on increase",
      "basis_value": "25000000.00",
      "lpa_ref": "5.1(e)",
      "source_id": "2025-04-01",
      "line_id": "f422c5830b6740f798452e172309cb6c:FCU-001:4",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "FCU-001",
      "partner_id": "LP11",
      "component": "fee_catch_up",
      "amount": "156250.00",
      "basis": "Quarterly fee on increase",
      "basis_value": "25000000.00",
      "lpa_ref": "5.1(e)",
      "source_id": "2025-07-01",
      "line_id": "f422c5830b6740f798452e172309cb6c:FCU-001:5",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "FCU-001",
      "partner_id": "LP12",
      "component": "fee_catch_up",
      "amount": "58561.64",
      "basis": "Quarterly fee on increase",
      "basis_value": "15000000.00",
      "lpa_ref": "5.1(e)",
      "source_id": "2025-01-01",
      "line_id": "f422c5830b6740f798452e172309cb6c:FCU-001:6",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "FCU-001",
      "partner_id": "LP12",
      "component": "fee_catch_up",
      "amount": "93750.00",
      "basis": "Quarterly fee on increase",
      "basis_value": "15000000.00",
      "lpa_ref": "5.1(e)",
      "source_id": "2025-04-01",
      "line_id": "f422c5830b6740f798452e172309cb6c:FCU-001:7",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "FCU-001",
      "partner_id": "LP12",
      "component": "fee_catch_up",
      "amount": "93750.00",
      "basis": "Quarterly fee on increase",
      "basis_value": "15000000.00",
      "lpa_ref": "5.1(e)",
      "source_id": "2025-07-01",
      "line_id": "f422c5830b6740f798452e172309cb6c:FCU-001:8",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "FCU-001",
      "partner_id": "LP13",
      "component": "fee_catch_up",
      "amount": "78082.19",
      "basis": "Quarterly fee on increase",
      "basis_value": "20000000.00",
      "lpa_ref": "5.1(e)",
      "source_id": "2025-01-01",
      "line_id": "f422c5830b6740f798452e172309cb6c:FCU-001:9",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "FCU-001",
      "partner_id": "LP13",
      "component": "fee_catch_up",
      "amount": "125000.00",
      "basis": "Quarterly fee on increase",
      "basis_value": "20000000.00",
      "lpa_ref": "5.1(e)",
      "source_id": "2025-04-01",
      "line_id": "f422c5830b6740f798452e172309cb6c:FCU-001:10",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "FCU-001",
      "partner_id": "LP13",
      "component": "fee_catch_up",
      "amount": "125000.00",
      "basis": "Quarterly fee on increase",
      "basis_value": "20000000.00",
      "lpa_ref": "5.1(e)",
      "source_id": "2025-07-01",
      "line_id": "f422c5830b6740f798452e172309cb6c:FCU-001:11",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "REB-001",
      "partner_id": "GP",
      "component": "rebalance",
      "amount": "-121034.48",
      "basis": "Equalization × pre-close Percentage",
      "basis_value": "0.01333333333333333333333333333",
      "lpa_ref": "3.4(d)",
      "source_id": null,
      "line_id": "f422c5830b6740f798452e172309cb6c:REB-001:0",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "REB-001",
      "partner_id": "LP01",
      "component": "rebalance",
      "amount": "-2017241.38",
      "basis": "Equalization × pre-close Percentage",
      "basis_value": "0.2222222222222222222222222222",
      "lpa_ref": "3.4(d)",
      "source_id": null,
      "line_id": "f422c5830b6740f798452e172309cb6c:REB-001:1",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "REB-001",
      "partner_id": "LP02",
      "component": "rebalance",
      "amount": "-1412068.96",
      "basis": "Equalization × pre-close Percentage",
      "basis_value": "0.1555555555555555555555555556",
      "lpa_ref": "3.4(d)",
      "source_id": null,
      "line_id": "f422c5830b6740f798452e172309cb6c:REB-001:2",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "REB-001",
      "partner_id": "LP03",
      "component": "rebalance",
      "amount": "-1210344.83",
      "basis": "Equalization × pre-close Percentage",
      "basis_value": "0.1333333333333333333333333333",
      "lpa_ref": "3.4(d)",
      "source_id": null,
      "line_id": "f422c5830b6740f798452e172309cb6c:REB-001:3",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "REB-001",
      "partner_id": "LP04",
      "component": "rebalance",
      "amount": "-1210344.83",
      "basis": "Equalization × pre-close Percentage",
      "basis_value": "0.1333333333333333333333333333",
      "lpa_ref": "3.4(d)",
      "source_id": null,
      "line_id": "f422c5830b6740f798452e172309cb6c:REB-001:4",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "REB-001",
      "partner_id": "LP05",
      "component": "rebalance",
      "amount": "-806896.55",
      "basis": "Equalization × pre-close Percentage",
      "basis_value": "0.08888888888888888888888888889",
      "lpa_ref": "3.4(d)",
      "source_id": null,
      "line_id": "f422c5830b6740f798452e172309cb6c:REB-001:5",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "REB-001",
      "partner_id": "LP06",
      "component": "rebalance",
      "amount": "-806896.55",
      "basis": "Equalization × pre-close Percentage",
      "basis_value": "0.08888888888888888888888888889",
      "lpa_ref": "3.4(d)",
      "source_id": null,
      "line_id": "f422c5830b6740f798452e172309cb6c:REB-001:6",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "REB-001",
      "partner_id": "LP07",
      "component": "rebalance",
      "amount": "-605172.41",
      "basis": "Equalization × pre-close Percentage",
      "basis_value": "0.06666666666666666666666666667",
      "lpa_ref": "3.4(d)",
      "source_id": null,
      "line_id": "f422c5830b6740f798452e172309cb6c:REB-001:7",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "REB-001",
      "partner_id": "LP08",
      "component": "rebalance",
      "amount": "-605172.41",
      "basis": "Equalization × pre-close Percentage",
      "basis_value": "0.06666666666666666666666666667",
      "lpa_ref": "3.4(d)",
      "source_id": null,
      "line_id": "f422c5830b6740f798452e172309cb6c:REB-001:8",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "REB-001",
      "partner_id": "LP09",
      "component": "rebalance",
      "amount": "-201724.14",
      "basis": "Equalization × pre-close Percentage",
      "basis_value": "0.02222222222222222222222222222",
      "lpa_ref": "3.4(d)",
      "source_id": null,
      "line_id": "f422c5830b6740f798452e172309cb6c:REB-001:9",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "REB-001",
      "partner_id": "LP10",
      "component": "rebalance",
      "amount": "-80689.66",
      "basis": "Equalization × pre-close Percentage",
      "basis_value": "0.008888888888888888888888888889",
      "lpa_ref": "3.4(d)",
      "source_id": null,
      "line_id": "f422c5830b6740f798452e172309cb6c:REB-001:10",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "LIP-001",
      "partner_id": "GP",
      "component": "interest_paid",
      "amount": "-2851.77",
      "basis": "Interest × pre-close Percentage",
      "basis_value": "0.01333333333333333333333333333",
      "lpa_ref": "3.4(d)",
      "source_id": null,
      "line_id": "f422c5830b6740f798452e172309cb6c:LIP-001:0",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "LIP-001",
      "partner_id": "LP01",
      "component": "interest_paid",
      "amount": "-47529.52",
      "basis": "Interest × pre-close Percentage",
      "basis_value": "0.2222222222222222222222222222",
      "lpa_ref": "3.4(d)",
      "source_id": null,
      "line_id": "f422c5830b6740f798452e172309cb6c:LIP-001:1",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "LIP-001",
      "partner_id": "LP02",
      "component": "interest_paid",
      "amount": "-33270.67",
      "basis": "Interest × pre-close Percentage",
      "basis_value": "0.1555555555555555555555555556",
      "lpa_ref": "3.4(d)",
      "source_id": null,
      "line_id": "f422c5830b6740f798452e172309cb6c:LIP-001:2",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "LIP-001",
      "partner_id": "LP03",
      "component": "interest_paid",
      "amount": "-28517.71",
      "basis": "Interest × pre-close Percentage",
      "basis_value": "0.1333333333333333333333333333",
      "lpa_ref": "3.4(d)",
      "source_id": null,
      "line_id": "f422c5830b6740f798452e172309cb6c:LIP-001:3",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "LIP-001",
      "partner_id": "LP04",
      "component": "interest_paid",
      "amount": "-28517.71",
      "basis": "Interest × pre-close Percentage",
      "basis_value": "0.1333333333333333333333333333",
      "lpa_ref": "3.4(d)",
      "source_id": null,
      "line_id": "f422c5830b6740f798452e172309cb6c:LIP-001:4",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "LIP-001",
      "partner_id": "LP05",
      "component": "interest_paid",
      "amount": "-19011.81",
      "basis": "Interest × pre-close Percentage",
      "basis_value": "0.08888888888888888888888888889",
      "lpa_ref": "3.4(d)",
      "source_id": null,
      "line_id": "f422c5830b6740f798452e172309cb6c:LIP-001:5",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "LIP-001",
      "partner_id": "LP06",
      "component": "interest_paid",
      "amount": "-19011.81",
      "basis": "Interest × pre-close Percentage",
      "basis_value": "0.08888888888888888888888888889",
      "lpa_ref": "3.4(d)",
      "source_id": null,
      "line_id": "f422c5830b6740f798452e172309cb6c:LIP-001:6",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "LIP-001",
      "partner_id": "LP07",
      "component": "interest_paid",
      "amount": "-14258.86",
      "basis": "Interest × pre-close Percentage",
      "basis_value": "0.06666666666666666666666666667",
      "lpa_ref": "3.4(d)",
      "source_id": null,
      "line_id": "f422c5830b6740f798452e172309cb6c:LIP-001:7",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "LIP-001",
      "partner_id": "LP08",
      "component": "interest_paid",
      "amount": "-14258.86",
      "basis": "Interest × pre-close Percentage",
      "basis_value": "0.06666666666666666666666666667",
      "lpa_ref": "3.4(d)",
      "source_id": null,
      "line_id": "f422c5830b6740f798452e172309cb6c:LIP-001:8",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "LIP-001",
      "partner_id": "LP09",
      "component": "interest_paid",
      "amount": "-4752.95",
      "basis": "Interest × pre-close Percentage",
      "basis_value": "0.02222222222222222222222222222",
      "lpa_ref": "3.4(d)",
      "source_id": null,
      "line_id": "f422c5830b6740f798452e172309cb6c:LIP-001:9",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    },
    {
      "event_id": "LIP-001",
      "partner_id": "LP10",
      "component": "interest_paid",
      "amount": "-1901.18",
      "basis": "Interest × pre-close Percentage",
      "basis_value": "0.008888888888888888888888888889",
      "lpa_ref": "3.4(d)",
      "source_id": null,
      "line_id": "f422c5830b6740f798452e172309cb6c:LIP-001:10",
      "effective_date": "2025-08-04",
      "quarter": "Q3 2025"
    }
  ],
  "tieouts": [
    {
      "check_id": "TO-01",
      "event_id": "CL2",
      "expected": "65000000.00",
      "actual": "65000000.00",
      "status": "PASS",
      "detail": "",
      "difference": "0.00"
    },
    {
      "check_id": "TO-02",
      "event_id": "CL2",
      "expected": "100.000000",
      "actual": "100.000000",
      "status": "PASS",
      "detail": "",
      "difference": "0.000000"
    },
    {
      "check_id": "TO-03",
      "event_id": "CL2",
      "expected": "17206896.55",
      "actual": "17206896.55",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-04",
      "event_id": "CL2",
      "expected": "2793103.45",
      "actual": "2793103.45",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-05",
      "event_id": "CL2",
      "expected": "213882.85",
      "actual": "213882.85",
      "status": "PASS",
      "detail": "LATE_INTEREST",
      "difference": "0.00"
    },
    {
      "check_id": "TO-06",
      "event_id": "CL2",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-07",
      "event_id": "CL2",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-08",
      "event_id": "CL2",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-09",
      "event_id": "CL2",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-10",
      "event_id": "CL2",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-11",
      "event_id": "CL2",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-12",
      "event_id": "CL2",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-01",
      "event_id": "EQ-001",
      "expected": "9077586.20",
      "actual": "9077586.20",
      "status": "PASS",
      "detail": "",
      "difference": "0.00"
    },
    {
      "check_id": "TO-02",
      "event_id": "EQ-001",
      "expected": "100.000000",
      "actual": "100.000000",
      "status": "PASS",
      "detail": "",
      "difference": "0.000000"
    },
    {
      "check_id": "TO-03",
      "event_id": "EQ-001",
      "expected": "17206896.55",
      "actual": "17206896.55",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-04",
      "event_id": "EQ-001",
      "expected": "2793103.45",
      "actual": "2793103.45",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-05",
      "event_id": "EQ-001",
      "expected": "213882.85",
      "actual": "213882.85",
      "status": "PASS",
      "detail": "LATE_INTEREST",
      "difference": "0.00"
    },
    {
      "check_id": "TO-06",
      "event_id": "EQ-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-07",
      "event_id": "EQ-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-08",
      "event_id": "EQ-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-09",
      "event_id": "EQ-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-10",
      "event_id": "EQ-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-11",
      "event_id": "EQ-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-12",
      "event_id": "EQ-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-01",
      "event_id": "LI-001",
      "expected": "213882.85",
      "actual": "213882.85",
      "status": "PASS",
      "detail": "",
      "difference": "0.00"
    },
    {
      "check_id": "TO-02",
      "event_id": "LI-001",
      "expected": "100.000000",
      "actual": "100.000000",
      "status": "PASS",
      "detail": "",
      "difference": "0.000000"
    },
    {
      "check_id": "TO-03",
      "event_id": "LI-001",
      "expected": "17206896.55",
      "actual": "17206896.55",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-04",
      "event_id": "LI-001",
      "expected": "2793103.45",
      "actual": "2793103.45",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-05",
      "event_id": "LI-001",
      "expected": "213882.85",
      "actual": "213882.85",
      "status": "PASS",
      "detail": "LATE_INTEREST",
      "difference": "0.00"
    },
    {
      "check_id": "TO-06",
      "event_id": "LI-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-07",
      "event_id": "LI-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-08",
      "event_id": "LI-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-09",
      "event_id": "LI-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-10",
      "event_id": "LI-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-11",
      "event_id": "LI-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-12",
      "event_id": "LI-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-01",
      "event_id": "FCU-001",
      "expected": "1066267.12",
      "actual": "1066267.12",
      "status": "PASS",
      "detail": "",
      "difference": "0.00"
    },
    {
      "check_id": "TO-02",
      "event_id": "FCU-001",
      "expected": "100.000000",
      "actual": "100.000000",
      "status": "PASS",
      "detail": "",
      "difference": "0.000000"
    },
    {
      "check_id": "TO-03",
      "event_id": "FCU-001",
      "expected": "17206896.55",
      "actual": "17206896.55",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-04",
      "event_id": "FCU-001",
      "expected": "2793103.45",
      "actual": "2793103.45",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-05",
      "event_id": "FCU-001",
      "expected": "213882.85",
      "actual": "213882.85",
      "status": "PASS",
      "detail": "LATE_INTEREST",
      "difference": "0.00"
    },
    {
      "check_id": "TO-06",
      "event_id": "FCU-001",
      "expected": "1066267.12",
      "actual": "1066267.12",
      "status": "PASS",
      "detail": "Fee GL",
      "difference": "0.00"
    },
    {
      "check_id": "TO-07",
      "event_id": "FCU-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-08",
      "event_id": "FCU-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-09",
      "event_id": "FCU-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-10",
      "event_id": "FCU-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-11",
      "event_id": "FCU-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-12",
      "event_id": "FCU-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-01",
      "event_id": "REB-001",
      "expected": "-9077586.20",
      "actual": "-9077586.20",
      "status": "PASS",
      "detail": "",
      "difference": "0.00"
    },
    {
      "check_id": "TO-02",
      "event_id": "REB-001",
      "expected": "100.000000",
      "actual": "100.000000",
      "status": "PASS",
      "detail": "",
      "difference": "0.000000"
    },
    {
      "check_id": "TO-03",
      "event_id": "REB-001",
      "expected": "17206896.55",
      "actual": "17206896.55",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-04",
      "event_id": "REB-001",
      "expected": "2793103.45",
      "actual": "2793103.45",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-05",
      "event_id": "REB-001",
      "expected": "213882.85",
      "actual": "213882.85",
      "status": "PASS",
      "detail": "LATE_INTEREST",
      "difference": "0.00"
    },
    {
      "check_id": "TO-06",
      "event_id": "REB-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-07",
      "event_id": "REB-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-08",
      "event_id": "REB-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-09",
      "event_id": "REB-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-10",
      "event_id": "REB-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-11",
      "event_id": "REB-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-12",
      "event_id": "REB-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-01",
      "event_id": "LIP-001",
      "expected": "-213882.85",
      "actual": "-213882.85",
      "status": "PASS",
      "detail": "",
      "difference": "0.00"
    },
    {
      "check_id": "TO-02",
      "event_id": "LIP-001",
      "expected": "100.000000",
      "actual": "100.000000",
      "status": "PASS",
      "detail": "",
      "difference": "0.000000"
    },
    {
      "check_id": "TO-03",
      "event_id": "LIP-001",
      "expected": "17206896.55",
      "actual": "17206896.55",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-04",
      "event_id": "LIP-001",
      "expected": "2793103.45",
      "actual": "2793103.45",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-05",
      "event_id": "LIP-001",
      "expected": "213882.85",
      "actual": "213882.85",
      "status": "PASS",
      "detail": "LATE_INTEREST",
      "difference": "0.00"
    },
    {
      "check_id": "TO-06",
      "event_id": "LIP-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-07",
      "event_id": "LIP-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-08",
      "event_id": "LIP-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-09",
      "event_id": "LIP-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-10",
      "event_id": "LIP-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-11",
      "event_id": "LIP-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-12",
      "event_id": "LIP-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    }
  ],
  "closing_date": "2025-08-04",
  "new_commitments": {
    "LP02": "5000000.00",
    "LP11": "25000000.00",
    "LP12": "15000000.00",
    "LP13": "20000000.00"
  },
  "totals": {
    "CLOSING": "65000000.00",
    "EQUALIZATION": "9077586.20",
    "LATE_INTEREST": "213882.85",
    "FEE": "1066267.12",
    "REBALANCE": "-9077586.20",
    "LATE_INTEREST_PAID": "-213882.85"
  },
  "by_partner": {
    "GP": {
      "equalization": "0.00",
      "late_interest": "0.00",
      "fee_catch_up": "0.00",
      "rebalance": "121034.48",
      "interest_received": "2851.77",
      "net_receipt": "123886.25",
      "net_cash": "123886.25",
      "direction": "Net receipt"
    },
    "LP01": {
      "equalization": "0.00",
      "late_interest": "0.00",
      "fee_catch_up": "0.00",
      "rebalance": "2017241.38",
      "interest_received": "47529.52",
      "net_receipt": "2064770.90",
      "net_cash": "2064770.90",
      "direction": "Net receipt"
    },
    "LP02": {
      "equalization": "698275.86",
      "late_interest": "16452.53",
      "fee_catch_up": "82020.55",
      "rebalance": "1412068.96",
      "interest_received": "33270.67",
      "net_receipt": "648590.69",
      "net_cash": "648590.69",
      "direction": "Net receipt"
    },
    "LP03": {
      "equalization": "0.00",
      "late_interest": "0.00",
      "fee_catch_up": "0.00",
      "rebalance": "1210344.83",
      "interest_received": "28517.71",
      "net_receipt": "1238862.54",
      "net_cash": "1238862.54",
      "direction": "Net receipt"
    },
    "LP04": {
      "equalization": "0.00",
      "late_interest": "0.00",
      "fee_catch_up": "0.00",
      "rebalance": "1210344.83",
      "interest_received": "28517.71",
      "net_receipt": "1238862.54",
      "net_cash": "1238862.54",
      "direction": "Net receipt"
    },
    "LP05": {
      "equalization": "0.00",
      "late_interest": "0.00",
      "fee_catch_up": "0.00",
      "rebalance": "806896.55",
      "interest_received": "19011.81",
      "net_receipt": "825908.36",
      "net_cash": "825908.36",
      "direction": "Net receipt"
    },
    "LP06": {
      "equalization": "0.00",
      "late_interest": "0.00",
      "fee_catch_up": "0.00",
      "rebalance": "806896.55",
      "interest_received": "19011.81",
      "net_receipt": "825908.36",
      "net_cash": "825908.36",
      "direction": "Net receipt"
    },
    "LP07": {
      "equalization": "0.00",
      "late_interest": "0.00",
      "fee_catch_up": "0.00",
      "rebalance": "605172.41",
      "interest_received": "14258.86",
      "net_receipt": "619431.27",
      "net_cash": "619431.27",
      "direction": "Net receipt"
    },
    "LP08": {
      "equalization": "0.00",
      "late_interest": "0.00",
      "fee_catch_up": "0.00",
      "rebalance": "605172.41",
      "interest_received": "14258.86",
      "net_receipt": "619431.27",
      "net_cash": "619431.27",
      "direction": "Net receipt"
    },
    "LP09": {
      "equalization": "0.00",
      "late_interest": "0.00",
      "fee_catch_up": "0.00",
      "rebalance": "201724.14",
      "interest_received": "4752.95",
      "net_receipt": "206477.09",
      "net_cash": "206477.09",
      "direction": "Net receipt"
    },
    "LP10": {
      "equalization": "0.00",
      "late_interest": "0.00",
      "fee_catch_up": "0.00",
      "rebalance": "80689.66",
      "interest_received": "1901.18",
      "net_receipt": "82590.84",
      "net_cash": "82590.84",
      "direction": "Net receipt"
    },
    "LP11": {
      "equalization": "3491379.31",
      "late_interest": "82262.63",
      "fee_catch_up": "410102.74",
      "rebalance": "0.00",
      "interest_received": "0.00",
      "net_receipt": "-3983744.68",
      "net_cash": "3983744.68",
      "direction": "Net payment due"
    },
    "LP12": {
      "equalization": "2094827.58",
      "late_interest": "49357.58",
      "fee_catch_up": "246061.64",
      "rebalance": "0.00",
      "interest_received": "0.00",
      "net_receipt": "-2390246.80",
      "net_cash": "2390246.80",
      "direction": "Net payment due"
    },
    "LP13": {
      "equalization": "2793103.45",
      "late_interest": "65810.11",
      "fee_catch_up": "328082.19",
      "rebalance": "0.00",
      "interest_received": "0.00",
      "net_receipt": "-3186995.75",
      "net_cash": "3186995.75",
      "direction": "Net payment due"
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
  "as_of": "2025-08-04",
  "preview_id": "f422c5830b6740f798452e172309cb6c"
}
```

<details>
<summary>Tool result</summary>

```json
{
  "fund_id": "FUND-I",
  "as_of": "2025-08-04",
  "preview_id": "f422c5830b6740f798452e172309cb6c",
  "tieouts": [
    {
      "check_id": "TO-01",
      "event_id": "CL2",
      "expected": "65000000.00",
      "actual": "65000000.00",
      "status": "PASS",
      "detail": "",
      "difference": "0.00"
    },
    {
      "check_id": "TO-02",
      "event_id": "CL2",
      "expected": "100.000000",
      "actual": "100.000000",
      "status": "PASS",
      "detail": "",
      "difference": "0.000000"
    },
    {
      "check_id": "TO-03",
      "event_id": "CL2",
      "expected": "17206896.55",
      "actual": "17206896.55",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-04",
      "event_id": "CL2",
      "expected": "2793103.45",
      "actual": "2793103.45",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-05",
      "event_id": "CL2",
      "expected": "213882.85",
      "actual": "213882.85",
      "status": "PASS",
      "detail": "LATE_INTEREST",
      "difference": "0.00"
    },
    {
      "check_id": "TO-06",
      "event_id": "CL2",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-07",
      "event_id": "CL2",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-08",
      "event_id": "CL2",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-09",
      "event_id": "CL2",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-10",
      "event_id": "CL2",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-11",
      "event_id": "CL2",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-12",
      "event_id": "CL2",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-01",
      "event_id": "EQ-001",
      "expected": "9077586.20",
      "actual": "9077586.20",
      "status": "PASS",
      "detail": "",
      "difference": "0.00"
    },
    {
      "check_id": "TO-02",
      "event_id": "EQ-001",
      "expected": "100.000000",
      "actual": "100.000000",
      "status": "PASS",
      "detail": "",
      "difference": "0.000000"
    },
    {
      "check_id": "TO-03",
      "event_id": "EQ-001",
      "expected": "17206896.55",
      "actual": "17206896.55",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-04",
      "event_id": "EQ-001",
      "expected": "2793103.45",
      "actual": "2793103.45",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-05",
      "event_id": "EQ-001",
      "expected": "213882.85",
      "actual": "213882.85",
      "status": "PASS",
      "detail": "LATE_INTEREST",
      "difference": "0.00"
    },
    {
      "check_id": "TO-06",
      "event_id": "EQ-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-07",
      "event_id": "EQ-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-08",
      "event_id": "EQ-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-09",
      "event_id": "EQ-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-10",
      "event_id": "EQ-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-11",
      "event_id": "EQ-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-12",
      "event_id": "EQ-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-01",
      "event_id": "LI-001",
      "expected": "213882.85",
      "actual": "213882.85",
      "status": "PASS",
      "detail": "",
      "difference": "0.00"
    },
    {
      "check_id": "TO-02",
      "event_id": "LI-001",
      "expected": "100.000000",
      "actual": "100.000000",
      "status": "PASS",
      "detail": "",
      "difference": "0.000000"
    },
    {
      "check_id": "TO-03",
      "event_id": "LI-001",
      "expected": "17206896.55",
      "actual": "17206896.55",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-04",
      "event_id": "LI-001",
      "expected": "2793103.45",
      "actual": "2793103.45",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-05",
      "event_id": "LI-001",
      "expected": "213882.85",
      "actual": "213882.85",
      "status": "PASS",
      "detail": "LATE_INTEREST",
      "difference": "0.00"
    },
    {
      "check_id": "TO-06",
      "event_id": "LI-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-07",
      "event_id": "LI-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-08",
      "event_id": "LI-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-09",
      "event_id": "LI-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-10",
      "event_id": "LI-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-11",
      "event_id": "LI-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-12",
      "event_id": "LI-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-01",
      "event_id": "FCU-001",
      "expected": "1066267.12",
      "actual": "1066267.12",
      "status": "PASS",
      "detail": "",
      "difference": "0.00"
    },
    {
      "check_id": "TO-02",
      "event_id": "FCU-001",
      "expected": "100.000000",
      "actual": "100.000000",
      "status": "PASS",
      "detail": "",
      "difference": "0.000000"
    },
    {
      "check_id": "TO-03",
      "event_id": "FCU-001",
      "expected": "17206896.55",
      "actual": "17206896.55",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-04",
      "event_id": "FCU-001",
      "expected": "2793103.45",
      "actual": "2793103.45",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-05",
      "event_id": "FCU-001",
      "expected": "213882.85",
      "actual": "213882.85",
      "status": "PASS",
      "detail": "LATE_INTEREST",
      "difference": "0.00"
    },
    {
      "check_id": "TO-06",
      "event_id": "FCU-001",
      "expected": "1066267.12",
      "actual": "1066267.12",
      "status": "PASS",
      "detail": "Fee GL",
      "difference": "0.00"
    },
    {
      "check_id": "TO-07",
      "event_id": "FCU-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-08",
      "event_id": "FCU-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-09",
      "event_id": "FCU-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-10",
      "event_id": "FCU-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-11",
      "event_id": "FCU-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-12",
      "event_id": "FCU-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-01",
      "event_id": "REB-001",
      "expected": "-9077586.20",
      "actual": "-9077586.20",
      "status": "PASS",
      "detail": "",
      "difference": "0.00"
    },
    {
      "check_id": "TO-02",
      "event_id": "REB-001",
      "expected": "100.000000",
      "actual": "100.000000",
      "status": "PASS",
      "detail": "",
      "difference": "0.000000"
    },
    {
      "check_id": "TO-03",
      "event_id": "REB-001",
      "expected": "17206896.55",
      "actual": "17206896.55",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-04",
      "event_id": "REB-001",
      "expected": "2793103.45",
      "actual": "2793103.45",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-05",
      "event_id": "REB-001",
      "expected": "213882.85",
      "actual": "213882.85",
      "status": "PASS",
      "detail": "LATE_INTEREST",
      "difference": "0.00"
    },
    {
      "check_id": "TO-06",
      "event_id": "REB-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-07",
      "event_id": "REB-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-08",
      "event_id": "REB-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-09",
      "event_id": "REB-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-10",
      "event_id": "REB-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-11",
      "event_id": "REB-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-12",
      "event_id": "REB-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-01",
      "event_id": "LIP-001",
      "expected": "-213882.85",
      "actual": "-213882.85",
      "status": "PASS",
      "detail": "",
      "difference": "0.00"
    },
    {
      "check_id": "TO-02",
      "event_id": "LIP-001",
      "expected": "100.000000",
      "actual": "100.000000",
      "status": "PASS",
      "detail": "",
      "difference": "0.000000"
    },
    {
      "check_id": "TO-03",
      "event_id": "LIP-001",
      "expected": "17206896.55",
      "actual": "17206896.55",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-04",
      "event_id": "LIP-001",
      "expected": "2793103.45",
      "actual": "2793103.45",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-05",
      "event_id": "LIP-001",
      "expected": "213882.85",
      "actual": "213882.85",
      "status": "PASS",
      "detail": "LATE_INTEREST",
      "difference": "0.00"
    },
    {
      "check_id": "TO-06",
      "event_id": "LIP-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-07",
      "event_id": "LIP-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-08",
      "event_id": "LIP-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-09",
      "event_id": "LIP-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-10",
      "event_id": "LIP-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-11",
      "event_id": "LIP-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-12",
      "event_id": "LIP-001",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    }
  ]
}
```

</details>

### Provider reply

DRAFT_CLOSING

## Final draft

## Controller review

All applicable controls passed.

### Closing · GP

Settlement date — 2025-08-04

- Rebalancing received — $121,034.48
- Interest received — $2,851.77

**Net receipt — $123,886.25**

---

### Closing · LP01

Settlement date — 2025-08-04

- Rebalancing received — $2,017,241.38
- Interest received — $47,529.52

**Net receipt — $2,064,770.90**

---

### Closing · LP02

Settlement date — 2025-08-04

- Equalization due — $698,275.86
- Late interest due — $16,452.53
- Fee catch-up due — $82,020.55
- Rebalancing received — $1,412,068.96
- Interest received — $33,270.67

**Net receipt — $648,590.69**

---

### Closing · LP03

Settlement date — 2025-08-04

- Rebalancing received — $1,210,344.83
- Interest received — $28,517.71

**Net receipt — $1,238,862.54**

---

### Closing · LP04

Settlement date — 2025-08-04

- Rebalancing received — $1,210,344.83
- Interest received — $28,517.71

**Net receipt — $1,238,862.54**

---

### Closing · LP05

Settlement date — 2025-08-04

- Rebalancing received — $806,896.55
- Interest received — $19,011.81

**Net receipt — $825,908.36**

---

### Closing · LP06

Settlement date — 2025-08-04

- Rebalancing received — $806,896.55
- Interest received — $19,011.81

**Net receipt — $825,908.36**

---

### Closing · LP07

Settlement date — 2025-08-04

- Rebalancing received — $605,172.41
- Interest received — $14,258.86

**Net receipt — $619,431.27**

---

### Closing · LP08

Settlement date — 2025-08-04

- Rebalancing received — $605,172.41
- Interest received — $14,258.86

**Net receipt — $619,431.27**

---

### Closing · LP09

Settlement date — 2025-08-04

- Rebalancing received — $201,724.14
- Interest received — $4,752.95

**Net receipt — $206,477.09**

---

### Closing · LP10

Settlement date — 2025-08-04

- Rebalancing received — $80,689.66
- Interest received — $1,901.18

**Net receipt — $82,590.84**

---

### Closing · LP11

Settlement date — 2025-08-04

- Equalization due — $3,491,379.31
- Late interest due — $82,262.63
- Fee catch-up due — $410,102.74

**Net payment due — $3,983,744.68**

---

### Closing · LP12

Settlement date — 2025-08-04

- Equalization due — $2,094,827.58
- Late interest due — $49,357.58
- Fee catch-up due — $246,061.64

**Net payment due — $2,390,246.80**

---

### Closing · LP13

Settlement date — 2025-08-04

- Equalization due — $2,793,103.45
- Late interest due — $65,810.11
- Fee catch-up due — $328,082.19

**Net payment due — $3,186,995.75**
