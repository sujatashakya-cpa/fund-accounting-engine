"""Section 10 service for the single hypothetical fund, shared by HTTP and agents."""

from dataclasses import asdict, fields
from datetime import UTC, date, datetime
from decimal import Decimal, DecimalException
from functools import wraps
from threading import RLock
from uuid import uuid4

from fastapi.encoders import jsonable_encoder

from engine.calcs import OverUnfunded, quarter_start
from engine.ledger import replay
from engine.loader import load_fund
from engine.tieouts import PostingBlocked

from . import previews
from .errors import APIError
from .explanations import build_explanation
from .lpa import extract_terms

FUND_ID = "FUND-I"
_lock = RLock()


class Store:
    """In-process ledger versions preserve the meaning of issued line IDs."""

    def __init__(self):
        self.books = [replay(load_fund())]
        self.previews: dict[str, previews.Preview] = {}
        self.audit: list[dict] = []

    @property
    def book(self):
        return self.books[-1]

    def preview(self, preview_id):
        if preview_id not in self.previews:
            raise APIError("NOT_PREVIEWED", "Supply an existing preview ID.")
        return self.previews[preview_id]


_store = Store()


def _fail(checks):
    details = ", ".join(f"{r.event_id} {r.check_id} {r.detail}".strip() for r in checks)
    return APIError("TIEOUT_FAILED", f"Posting blocked. Review the failed controls {details}.")


def _endpoint(function):
    """Serialize exact decimals as strings and never hand callers stored objects."""

    @wraps(function)
    def public(*args, **kwargs):
        try:
            with _lock:
                result = function(*args, **kwargs)
                return jsonable_encoder(result, custom_encoder={Decimal: lambda x: format(x, "f")})
        except APIError:
            raise
        except OverUnfunded as exc:
            raise APIError(
                exc.code,
                f"The call exceeds the unfunded commitment of {exc.partner_id}. "
                "Reduce the request or review the commitment register.",
            ) from exc
        except PostingBlocked as exc:
            raise _fail(exc.results) from exc
        except DecimalException as exc:
            raise APIError(
                "INVALID_AMOUNT", "Enter a finite dollar amount in whole cents."
            ) from exc
        except (ValueError, TypeError) as exc:
            raise APIError("INVALID_REQUEST", str(exc)) from exc

    return public


def _fund(fund_id):
    if fund_id != FUND_ID:
        raise APIError("UNKNOWN_FUND", f"Use the registered fund ID {FUND_ID}.")
    return _store.book.fund


def _day(value):
    if type(value) is date:
        return value
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        raise APIError("INVALID_DATE", "Supply an ISO calendar date.") from None


def _checks(results):
    return [{**asdict(r), "difference": r.difference} for r in results]


def _quarter(day):
    start = quarter_start(day)
    return f"Q{(start.month - 1) // 3 + 1} {start.year}"


def _lines(scope, entries, partner_id=None):
    return [
        {
            **asdict(line),
            "line_id": f"{scope}:{line.event_id}:{i}",
            "effective_date": entry.event.effective_date,
            "quarter": _quarter(entry.event.effective_date),
        }
        for entry in entries
        for i, line in enumerate(entry.lines)
        if partner_id is None or partner_id == line.partner_id
    ]


@_endpoint
def get_fund_terms(fund_id):
    terms = _fund(fund_id).terms
    return {
        "fund_id": fund_id,
        "parameters": {
            item.name: {"value": getattr(terms, item.name), "lpa_ref": terms.references[item.name]}
            for item in fields(terms)
            if item.name != "references"
        },
        "final_closing_deadline": terms.final_closing_deadline,
        "references": dict(terms.references),
        "lpa": extract_terms(),
    }


@_endpoint
def list_partners(fund_id, as_of):
    fund = _fund(fund_id)
    day = _day(as_of)
    state = _store.book.state_at(day)
    return {
        "fund_id": fund_id,
        "as_of": day,
        "partners": [
            {
                **asdict(fund.partners[p]),
                "commitment": c,
                "percentage": state.percentages[p],
                "unfunded": state.unfunded[p],
            }
            for p, c in state.commitments.items()
        ],
    }


def _save(candidate, summary):
    preview_id = uuid4().hex
    checks = candidate.checks()
    _store.previews[preview_id] = candidate
    return {
        "fund_id": FUND_ID,
        "preview_id": preview_id,
        "as_of": candidate.day,
        "event_ids": [entry.event.event_id for entry in candidate.entries],
        "lines": _lines(preview_id, candidate.entries),
        "tieouts": _checks(checks),
        **summary,
    }


@_endpoint
def preview_capital_call(fund_id, call_date, due_date, amounts_by_purpose):
    _fund(fund_id)
    return _save(
        *previews.capital_call(
            _store.book, len(_store.audit), _day(call_date), _day(due_date), amounts_by_purpose
        )
    )


@_endpoint
def preview_closing(fund_id, closing_date, new_commitments):
    _fund(fund_id)
    return _save(
        *previews.closing(_store.book, len(_store.audit), _day(closing_date), new_commitments)
    )


@_endpoint
def preview_distribution(fund_id, date, proceeds, investment_id):
    _fund(fund_id)
    return _save(
        *previews.distribution(_store.book, len(_store.audit), _day(date), proceeds, investment_id)
    )


@_endpoint
def post_event(preview_id, approver=None):
    """Validate and atomically promote precisely the saved candidate, once."""
    candidate = _store.preview(preview_id)
    name = approver.strip() if isinstance(approver, str) else ""
    if not any(c.isalpha() for c in name) or name.casefold() in {
        "agent",
        "ai",
        "bot",
        "system",
        "auto",
        "unknown",
        "anonymous",
        "none",
        "null",
        "n/a",
    }:
        raise APIError("APPROVER_REQUIRED", "A named human approver is required.")
    event_ids = [x.event.event_id for x in candidate.entries]
    if any(set(event_ids).intersection(record["event_ids"]) for record in _store.audit):
        raise APIError("ALREADY_POSTED", "This event has already been approved.")
    if candidate.revision != len(_store.audit):
        raise APIError("STALE_PREVIEW", "The ledger changed. Preview the event again.")
    if failures := [r for r in candidate.checks() if r.status == "FAIL"]:
        raise _fail(failures)

    # Replay also checks downstream controls and rebuilds any affected quarter ends.
    # Do not publish any state if this would change a previously approved entry.
    book = replay(candidate.fund, reviewer=name)
    for approved in [candidate, *(_store.preview(r["preview_id"]) for r in _store.audit)]:
        # The prefix matters too. A backdated event can change unfunded after
        # a call without changing a single allocation line on that call.
        expected = approved.history + approved.entries
        if book.history[: len(expected)] != expected:
            raise APIError(
                "STALE_PREVIEW", "Posting would change a reviewed event or its opening balances."
            )
    book.reviews = {**_store.book.reviews, **dict.fromkeys(event_ids, name)}
    record = {
        "status": "posted",
        "preview_id": preview_id,
        "event_ids": event_ids,
        "approver": name,
        "timestamp": datetime.now(UTC),
    }
    _store.books.append(book)
    _store.audit.append(record)
    return record


@_endpoint
def audit_log():
    """Read a copy of the approvals without exposing a mutation tool."""
    return _store.audit


@_endpoint
def get_capital_account(partner_id, as_of):
    book = _store.book
    day = _day(as_of)
    state = book.state_at(day)
    if partner_id not in state.commitments:
        raise APIError("UNKNOWN_PARTNER", "The partner was not registered on that date.")
    entries = [x for x in book.history if x.event.effective_date <= day]
    periods = [
        {**asdict(a), "rolled": a.rolled}
        for entry in entries
        for a in entry.accounts
        if a.partner_id == partner_id
    ]
    return {
        "partner_id": partner_id,
        "as_of": day,
        "commitment": state.commitments[partner_id],
        "unfunded": state.unfunded[partner_id],
        "contributions": state.contributions[partner_id],
        "net_contributions": state.net_contributions[partner_id],
        "fees": state.fees[partner_id],
        "cash_distributed": state.cash_distributed[partner_id],
        "roll_forward": periods,
        "lines": _lines(f"book-{len(_store.audit)}", entries, partner_id),
    }


@_endpoint
def run_tieouts(fund_id, as_of, preview_id=None):
    """Select a specific unposted batch, or the ledger's controls through as_of."""
    _fund(fund_id)
    day = _day(as_of)
    if preview_id is not None:
        candidate = _store.preview(preview_id)
        if candidate.day != day:
            raise APIError("INVALID_DATE", "Supply the preview's effective date.")
        checks = candidate.checks()
    else:
        book = _store.book
        checks = (
            r
            for entry in book.history
            if entry.event.effective_date <= day
            for r in book.checks[entry.event.event_id]
        )
    return {"fund_id": fund_id, "as_of": day, "preview_id": preview_id, "tieouts": _checks(checks)}


@_endpoint
def explain(line_id):
    """Resolve a line only against the exact ledger version or preview that issued it."""
    try:
        scope, key, index = line_id.split(":")
        if not index.isdecimal():
            raise ValueError
        if scope.startswith("book-") and scope[5:].isdecimal():
            version = int(scope[5:])
            book = _store.books[version]
            candidate = next(
                (
                    _store.preview(r["preview_id"])
                    for r in _store.audit[:version]
                    if key in r["event_ids"]
                ),
                None,
            )
            fund, entry = book.fund, book[key]
            history = book.history[: book.history.index(entry)]
            if entry.event.lpa_ref in {"3.4(b)", "3.4(c)", "3.4(d)", "5.1(e)"}:
                history = tuple(
                    x for x in history if x.event.effective_date < entry.event.effective_date
                )
        else:
            candidate = _store.previews[scope]
            fund, history = candidate.fund, candidate.history
            entry = next(x for x in candidate.entries if x.event.event_id == key)
        line = entry.lines[int(index)]
    except (AttributeError, ValueError, KeyError, IndexError, StopIteration):
        raise APIError("UNKNOWN_LINE", "Use a line ID from a statement or preview.") from None
    trace = build_explanation(fund, history, entry, line)
    if line.component == "investment":
        amounts = dict(candidate.investment_amounts) if candidate else {}
        if not amounts:
            amounts = {k: inv.cost for k, inv in fund.investments.items() if inv.funded_by == key}
        if amounts:
            trace["inputs"]["investment_amounts"] = amounts
            trace["by_purpose"] = previews.purposes_for(fund, entry, amounts)[line.partner_id]
            trace["rounding"] += (
                " Split the investment subtotal in investment ID order with the same cap."
            )
    return {"line_id": line_id, **trace}
