# Fund I calculation engine

Python calculations and an in-memory ledger for the hypothetical Sample Ventures Fund I, L.P. The [product spec v0.3](<docs/Fund I Calculation Engine Spec v0.3.pdf>) governs the calculations. The [LPA](<docs/Sample Ventures Fund I - LPA (Hypothetical).pdf>) supplies the cited terms. The [sample workbook](<docs/Fund I Sample Data v0.1.xlsx>) covers February 2025 through December 2026.

## Run the tests

Use Python 3.11 or later from the repository root.

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[test]'
pytest -q
```

Run `pytest -q tests/test_scenarios.py` for the 15 examples in §9. Run `pytest -q tests/test_workbook.py tests/test_tieouts.py` for the spreadsheet comparisons and posting controls. The tests use the checked-in workbook and need no spreadsheet application.

## API and review agents · §10

```text
Instruction → agent prompt → provider → bounded tool loop → validated request
                                            │                     │
                                            │               api/service.py ← FastAPI
                                            │                     │
                                     checked draft         engine + LPA text
                                     and transcript               │
                                            │               saved preview
                                            ↓                     │
                                     human review ── post_event ──┘
                                                          ↓
                                               ledger and approval log
```

**Agents never compute amounts.** The engine allocates cash, calculates fees and runs controls. [The tool loop](agents/loop.py) exposes only each workflow's allowed operations and always excludes `post_event`. It records requests, results and replies, with a default limit of eight turns. A tool error stops further requests and permits a review explanation. A failed control suppresses notices.

The provider selects a [review template](agents/drafts.py) after reading the tools. The workflow checks the tool order, instruction arguments, preview ID and statement line ownership. Each template copies amounts from the corresponding partner and purpose. This prevents swapping two valid dollar values between partners. Both the provider's final reply and the rendered draft must pass a numeric check against the original instruction or tool **results**. Tool arguments, prior replies and retry feedback cannot supply evidence. The check allows currency symbols and thousands separators and preserves cents, signs, dates and units. An invented number produces `UNGROUNDED_NUMBER` and an empty draft. Nothing sends notices or writes terms.

### Run the five scenarios

After the editable install above, run from the repository root. The default fake provider runs offline with scripted calls to the real API.

```sh
LLM_PROVIDER=fake python -m pytest -q
LLM_PROVIDER=fake python -m agents.run_demo
```

Each scripted run writes JSON for the website and Markdown for reviewers in [demo/transcripts](demo/transcripts/). The JSON includes `agent`, `system`, `instruction`, `steps`, `final_draft`, `approval_status` and `error`. Successful runs stop at `pending`. A control or business error can return `blocked`, while a tool protocol or validation violation returns `failed`. Preview IDs belong to the process that issued them. The saved demos are examples and cannot be used to post in a fresh process.

| Workflow and transcript | Source and review decision |
| --- | --- |
| [Terms](demo/transcripts/terms.md) | `get_fund_terms` returns the active values and independent evidence extracted from the supplied PDF. The proposal quotes the recognized clauses, compares values and references, and leaves unsupported terms for review. The fixed GP tax assumption and the spec's rounding rule need confirmation. |
| [Capital call](demo/transcripts/capital_call.md) | The instruction gives both the February 16, 2026 notice date and March 2 payment date for CALL-004. The [agent schema](agents/tools.py) names these `notice_date` and `due_date` and describes numeric dollars by purpose. The adapter maps `notice_date` to the service’s `call_date`. The engine allocates a combined investment amount. The API splits this amount by investment ID with the engine's capped allocator. The 13 LP notices and a separate internal GP record reconcile to the full call. |
| [Closing](demo/transcripts/closing.md) | The subsequent close uses incremental commitments on August 4, 2025. LP02 receives one notice with both sides. The signed net receipt is positive for money received. |
| [Tie-out](demo/transcripts/tie_out.md) | Call and closing workflows check the exact preview before drafting. The independent reviewer accepts any preview, including distributions. Its demo adds a hypothetical organizational expense to trigger TO-11 and explain the cap. |
| [LP inquiry](demo/transcripts/lp_inquiry.md) | The statement scopes the eligible line IDs. `explain` traces LP01's fee credit, rounding adjustment and net fee for the reply. |

[The workflows](agents/workflows.py) use the supplied fund and scenario vocabulary. The offline call script recognizes the named follow-on, Fernwick, fund expenses and general investments. The LPA reader targets this agreement's clauses. A missing match is flagged for the controller. Use structured API inputs for other scenarios.

### Run the live OpenAI evaluation

1. Keep `OPENAI_API_KEY` only in **Settings → Secrets and variables → Actions → Repository secrets**. Never enter the key in workflow inputs, files or logs.
2. Open **Actions → Live agents → Run workflow** and select `main`. The [workflow](.github/workflows/live-agents.yml) runs only on manual dispatch. It installs dependencies and requires the entire offline test suite to pass before giving the evaluation step access to the secret.
3. Choose the model and `runs_per_scenario`, then click **Run workflow**. The default is `gpt-4.1-mini` with three runs per scenario, or 15 runs overall. Start with one run per scenario to limit spend. The workflow accepts 1–10 and also offers the cheaper `gpt-4.1-nano`. Each run allows up to two attempts of eight model requests each. OpenAI receives the hypothetical fund instructions and tool results.

[The runner](agents/run_live.py) estimates USD from reported input and output tokens across all turns, including partial usage on failed attempts. Per million tokens, it uses $0.40 input and $1.60 output for mini, or $0.10 and $0.40 for nano. Estimates ignore cache discounts and unreported usage. Check [current prices](https://openai.com/api/pricing/) before a large run.

The evaluator retries `INVALID_CALL`, `INVALID_DRAFT` and `UNGROUNDED_NUMBER` once. It supplies the validation error and starts a fresh tool sequence. Both attempts remain in the transcript. Provider errors, forbidden tools, step limits and business or control failures stop the run. A run passes only if its final attempt completes the required tools, selects the review template and grounds every number in the reply and draft. Approval stays `pending` on every live record. No agent can post, and posting requires a named human approver.

The workflow commits redacted, timestamped JSON and Markdown transcripts to `demo/transcripts/live/` on `main` and calls the Pages workflow directly. Repository rules must allow the Actions token to push to `main`. Earlier transcripts remain available. [Eval v1](demo/transcripts/live/eval_summary_v1.json) passed 6 of 15 runs with no retries. The Agents page compares that baseline with Eval v2 after the next manual run. The latest `eval_summary.json` reports first-attempt and final pass rates per agent, failures and reasons, average tool calls and tokens, and estimated total cost including retries. Both rates use the number of runs as the denominator.

### Python and HTTP

[Python functions](api/service.py) and [HTTP routes](api/http.py) return JSON-compatible data. Use `FUND-I`, ISO dates and whole-dollar integers or decimal strings. An `M` suffix denotes millions. Monetary outputs are decimal strings to preserve cents. [Tool schemas](api/tools.py) share request validation with HTTP and convert through `to_openai()` and `to_anthropic()`.

```python
from api import service

preview = service.preview_capital_call(
    "FUND-I", "2026-02-16", "2026-03-02",
    {"INV02-B": "8M", "INV06-S": "14M", "fund_expenses": "1.2M", "total": "23.2M"},
)
checks = service.run_tieouts("FUND-I", preview["as_of"], preview["preview_id"])
trace = service.explain(preview["lines"][0]["line_id"])
```

Run `python -m uvicorn api.http:app --port 3000` and open `http://127.0.0.1:3000/docs` for interactive request schemas.

| Python | HTTP |
| --- | --- |
| `get_fund_terms` | `GET /funds/{fund_id}/terms` |
| `list_partners` | `GET /funds/{fund_id}/partners?as_of=…` |
| `preview_capital_call` | `POST /previews/capital-call` |
| `preview_closing` | `POST /previews/closing` |
| `preview_distribution` | `POST /previews/distribution` |
| `run_tieouts` | `GET /funds/{fund_id}/tieouts?as_of=…` with optional `preview_id` |
| `get_capital_account` | `GET /partners/{partner_id}/capital-account?as_of=…` |
| `explain` | `GET /lines/{line_id}/explain` |
| `post_event` | `POST /events/post` with `preview_id` and `approver` |

The Python service raises `APIError` with `code` and `message`. HTTP returns the same fields. For example, `OVER_UNFUNDED` identifies the affected partner, and `TIEOUT_FAILED` identifies the controls that block approval. An independently supplied call `total` is checked against the purpose sum by TO-01.

### Posting boundary

- The service starts with the workbook replay. Exact sample cash flows are previewed in their original position to avoid duplicate funding. New cash flows are inserted before same-day valuations. Each candidate retains its own history. Without a preview ID, `run_tieouts` returns the ledger controls through the requested date. With one, it reruns the candidate controls in isolation.
- A human reviewer calls `post_event(preview_id, approver)` separately. The service requires a name, checks for a stale or duplicate approval, reruns the controls, then replays the proposed ledger before replacing the active version. Previous approvals and their opening balances must stay intact. Downstream workbook controls can also block a changed closing. Successful approvals record the event IDs, name, preview ID and UTC time in `service.audit_log()`.
- This hypothetical service uses one process and in-memory storage. Restarting discards new approvals and previews. The approver field records a caller-supplied name. An external identity and access layer would be needed to authenticate that person before deploying the endpoint beyond local use.

## Inspect a replay

```python
from collections import Counter
from datetime import date

from engine.calcs import subsequent_close
from engine.ledger import replay
from engine.loader import load_fund

fund = load_fund()
book = replay(fund)
close = fund.closings[1]
cash = subsequent_close(fund, close, fund.events)

print(fund.terms.references["late_closing_interest_rate"])  # 3.4(c)
print(cash["LP02"].net_receipt)                            # 648590.69
print(book.state_at(date(2025, 8, 4)).net_contributions["LP01"])  # 6982758.62
print(book["CALL-004"].amount_for("LP09"))                 # 400000.00
print(Counter(r.status for checks in book.checks.values() for r in checks))
```

The sample produces 21 source events and eight quarter-end entries. All 151 applicable controls pass. The remaining 197 results are marked `N/A`, for example a waterfall check on a fee. Each posting retains its source event, signed allocation lines, calculation basis, LPA citation and, where relevant, source call, quarter or investment. Distribution and valuation entries retain the per-partner tiers. A positive closing line is due from the partner. A negative line is a payment to the partner. `net_receipt` uses the recipient's perspective.

### Rounding examples from §9

| Scenario | Expected result |
| --- | --- |
| T-03 · Fee offset | LP01 has the largest commitment, so the residual cent reduces its Q4 2025 offset to $17,543.85. Its net fee is $294,956.15. |
| T-07 · Equalization | Summing the rounded lines for each partner and prior call gives $9,077,586.20 in equalization. Total late interest is $213,882.85. LP01 receives $2,017,241.38 in rebalancing and $47,529.52 in interest. |
| T-09 · Commitment increase | LP02 receives $1,412,068.96 in rebalancing and $33,270.67 in interest. It pays $698,275.86 in equalization, $16,452.53 in interest and $82,020.55 in fee catch-up, for a net receipt of $648,590.69. |

## Rule and test index

[Calculations](engine/calcs.py) use [cited terms](engine/terms.py) and [Decimal rounding](engine/money.py). The [journal](engine/journal.py) builds allocation lines. [Balances](engine/balances.py) rebuild positions and capital accounts from the [ledger](engine/ledger.py). See [§9 tests](tests/test_scenarios.py), [boundary tests](tests/test_calcs.py), [waterfall tests](tests/test_waterfall.py) and [event tests](tests/test_ledger.py).

| Spec | Calculation and implementation | LPA | Tests |
| --- | --- | --- | --- |
| C1 | `capital_call` allocates investments and expenses by Percentage and checks each partner's unfunded commitment. Fees are separate. | §§3.1–3.3, 4.2 | T-14, `test_call_allocation`, `test_call_reconciles_both_purpose_and_partner_totals` |
| C2 | `management_fee` and `gross_fees` use commitments for five years, then the partner's share of opening net invested capital (NIC). GP and LP10 are exempt. | §5.1(a)–(d), Art. XI | T-01, T-02, `test_fee_straddling_fifth_anniversary`, `test_post_period_fee_uses_opening_marks_and_excludes_realizations` |
| C3 | `fee_offset` prorates credits by fee, caps them at gross, tracks residuals and carries excess forward. Organizational expense overages become fee credits. | §§5.2–5.3 | T-03, `test_carryforward_applies_once_and_does_not_erase_the_receipt`, TO-11 |
| C4 | `subsequent_close` computes each increase's share of prior calls, simple interest and quarterly fee catch-up. Prior partners receive rebalancing and interest. | §§3.4(a)–(d), 5.1(e), Art. XI | T-04–T-09, both closing schedules in [workbook tests](tests/test_workbook.py) |
| C5 | `quarter_end` allocates fees to payers, reweights cumulative expenses after admission and allocates income so closing balances equal hypothetical liquidation shares. GP capital separates its own interest from accrued carry. Waterfall contributions include calls, equalization and management fees (including fee catch-up), less rebalancing distributions. | Art. XI, §§4.1–4.5, 5.1(e), 6.3 | T-11, T-15, TO-13, `test_nav_roll_forward_and_carry`, TO-08–TO-10 |
| C6 | `distribute` and [`waterfall`](engine/waterfall.py) split gross proceeds by partner, then by cumulative tier. The GP and affiliated LP keep their own shares. Both sides count toward thresholds. | §§6.1–6.3, 6.6–6.7, Schedule B | T-10, `test_prior_gross_distribution_counts_both_sides`, `test_gp_tax_advance_is_per_lp_and_consumed_by_next_payment`, `test_designated_cost_recall_replenishes_and_draws_unfunded_once` |
| C7 | `unrealized_loss_test` redirects carry up to the uncovered portfolio shortfall, pro rata across affected LPs. Tax advances reduce the remaining carry. | §§6.4, 6.6 | T-12, `test_distribution_uses_investment_weights_and_one_fund_wide_loss`, `test_prior_holdback_reduces_remaining_shortfall` |
| C8 | `clawback` reruns lifetime totals per LP. The obligation is floored at zero and capped at after-tax carry. `book.clawbacks()` uses the actual posted ledgers. | §§6.6, 8.3 | T-13, `test_clawback_capped_at_after_tax_carry_and_floored_at_zero` |

## Data and controls

- The [loader](engine/loader.py) reads only Terms, Partners, Commitments, Investments, Valuations and Events. It converts spreadsheet numbers to `Decimal` through their decimal strings before arithmetic. Workbook event totals serve as independent controls. The [tests](tests/test_workbook.py) read saved Excel formula results separately and compare 237 dollar cells, including all four calls for all 14 partners and both closing schedules. Recalculate and save a changed workbook before comparing formula caches.
- [Supplemental terms](engine/supplemental_terms.toml) cite provisions absent from Terms. To test different economics, change the relevant term in a copy or use `dataclasses.replace` as in [the loader tests](tests/test_loader.py). The full replay rejects stale fee control totals after a rate change. Reconcile the new GL amounts before posting.
- The [tie-outs](engine/tieouts.py) run before the ledger accepts each event. All six entries for the second closing are checked against the settled position and committed together. A failure raises `PostingBlocked` and leaves the journal unchanged. A warning requires a reviewer name. Over-calls raise `OverUnfunded` with code `OVER_UNFUNDED` and the partner ID.
- [Control tests](tests/test_tieouts.py) include deliberately broken postings. TO-01–TO-03 check signed totals, 100.000000% and nonnegative unfunded balances. TO-04–TO-05 check closing ownership and both settlement flows. TO-06 checks fee totals and credit limits. TO-07 checks each waterfall tier and cash recipient. TO-08–TO-10 check net assets, capital activity and recomputed carry. TO-13 blocks valuations if carry-bearing LPs with matching net cash and gross value per dollar of commitment bear different carry beyond $0.01 per $1 million. Spec §8 also includes warnings TO-11 for organizational expenses and TO-12 for company concentration or new investments after the commitment period (§7.2).

## Reconciliation decisions

| Source issue | Treatment |
| --- | --- |
| TO-04 and LP12 | Two separately rounded call lines total $2,094,827.58 against a single rounded target of $2,094,827.59. The workbook checks only the prior partners with a $0.05 tolerance. The engine checks every partner and accepts a new LP's rounding difference only when reproduced from the prior calls within that limit. |
| Partner count and dates | There are 15 commitment rows and 14 distinct partners, including the GP. LP02's second row is an increase. Calls use the notice-date Percentage, using initial commitments for the pre-inception notice. Cash posts on the due date. Partial fees include both endpoints. Interest excludes admission day. Q3 was due before the second close. |
| Allocation basis | Spec C1 uses commitment Percentage where §3.3 mentions unfunded commitments. C4 uses pre-close Percentage where §3.4(d) refers to contributions. The pooled investments use equalized cost shares after the close. For a different participant mix, `distribute` accepts explicit investment weights. |
| Fee funding and NIC | Ordinary net fees are called and expensed on the same day. They count toward unfunded usage and return of capital under §6.3(a). Fee catch-up counts for return of capital and accrued carry under Art. XI and §5.1(e), without reducing unfunded commitment. Late interest counts for neither. % called excludes all fees. The fifth anniversary starts the NIC basis. Below 50% of cost the written-down amount is removed, leaving the marked value. |
| NAV and coverage | The workbook has eight quarters of marks and no separate balance sheet. The model assumes no unlisted cash flows or liabilities. Cash plus fair value is checked independently against net contributions less expenses and distributions plus realized and unrealized gains. Hypothetical liquidation sells all holdings. No residual portfolio remains for C7. The 2027–2034 history mentioned in §11 is absent. Later economics are tested with separate examples. |

The engine is scoped to this hypothetical vehicle. Posting stays in the local ledger. There is no external posting integration. The workbook supplies no annual tax schedule. The §6.6 and §8.3 calculations default to the cited test rate and accept a rate override.

## Website

After the editable install in [Run the tests](#run-the-tests), build the demo from the repository root.

```sh
python -m site_builder.build
```

Open `site/index.html` locally after the build. The generated `site/` directory is ignored by Git. The builder runs the project tests, reads their scenario comparisons, replays the workbook, calls the Python API and checks the saved transcripts against the offline provider. It needs no API keys or running server. The overview counts project tests only. The separate tests in `tests/test_site.py` build the site and verify its links and figures.

Once the repository is public, go to **Settings → Pages → Source** and select **GitHub Actions**. On a push to `main`, [the Pages workflow](.github/workflows/pages.yml) runs the full test suite including the site tests, builds the demo and deploys `site/` only if those steps succeed.
