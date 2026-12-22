# Tie Out

**Approval status** · pending

## Instruction

Review the controls on this preview. {"fund_id": "FUND-I", "as_of": "2027-01-19", "preview_id": "444b10de76d54e55b7c6cb6c6ded9efb"}

## System prompt

You review controls for a specific preview. Call run_tieouts using exactly
the supplied fund_id, as_of and preview_id. Inspect FAIL and WARN results.
Respond only REPORT_CHECKS to cite each affected check, its expected and
actual values and a likely cause from the control guide. Do not compute
differences, waive failures, approve, post or send anything. On tool error
stop and reply only EXPLAIN_ERROR.

## Transcript

### Tool · `run_tieouts`

**Arguments**

```json
{
  "fund_id": "FUND-I",
  "as_of": "2027-01-19",
  "preview_id": "444b10de76d54e55b7c6cb6c6ded9efb"
}
```

<details>
<summary>Tool result</summary>

```json
{
  "fund_id": "FUND-I",
  "as_of": "2027-01-19",
  "preview_id": "444b10de76d54e55b7c6cb6c6ded9efb",
  "tieouts": [
    {
      "check_id": "TO-01",
      "event_id": "CALL-49db57ca5668440abba20318b5a5c5f2",
      "expected": "200000.00",
      "actual": "200000.00",
      "status": "PASS",
      "detail": "",
      "difference": "0.00"
    },
    {
      "check_id": "TO-02",
      "event_id": "CALL-49db57ca5668440abba20318b5a5c5f2",
      "expected": "100.000000",
      "actual": "100.000000",
      "status": "PASS",
      "detail": "",
      "difference": "0.000000"
    },
    {
      "check_id": "TO-03",
      "event_id": "CALL-49db57ca5668440abba20318b5a5c5f2",
      "expected": "12975120.99",
      "actual": "12975120.99",
      "status": "PASS",
      "detail": "LP13",
      "difference": "0.00"
    },
    {
      "check_id": "TO-04",
      "event_id": "CALL-49db57ca5668440abba20318b5a5c5f2",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-05",
      "event_id": "CALL-49db57ca5668440abba20318b5a5c5f2",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-06",
      "event_id": "CALL-49db57ca5668440abba20318b5a5c5f2",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-07",
      "event_id": "CALL-49db57ca5668440abba20318b5a5c5f2",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-08",
      "event_id": "CALL-49db57ca5668440abba20318b5a5c5f2",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-09",
      "event_id": "CALL-49db57ca5668440abba20318b5a5c5f2",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-10",
      "event_id": "CALL-49db57ca5668440abba20318b5a5c5f2",
      "expected": null,
      "actual": null,
      "status": "N/A",
      "detail": "",
      "difference": null
    },
    {
      "check_id": "TO-11",
      "event_id": "CALL-49db57ca5668440abba20318b5a5c5f2",
      "expected": "750000.00",
      "actual": "800000.00",
      "status": "WARN",
      "detail": "Organizational expense cap",
      "difference": "50000.00"
    },
    {
      "check_id": "TO-12",
      "event_id": "CALL-49db57ca5668440abba20318b5a5c5f2",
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

REPORT_CHECKS

## Final draft

**TO-11 · WARN** — Organizational expense cap. The cap is $750,000.00 and the proposed total is $800,000.00. The new call may include costs already covered by earlier calls. Check the expense classification and the fee credit before approval.
