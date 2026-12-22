"""Shared HTML for the static pages. Only the builder supplies trusted markup."""

from datetime import date
from decimal import Decimal
from html import escape

# Small line drawings on a common 24-unit grid, with labels supplied by the links.
_ICONS = {
    "arrow": "M4 12h16m-6-6 6 6-6 6",
    "external": "M6 18 18 6M7 6h11v11",
    "menu": "M3 6h18M3 12h18M3 18h18",
    "bank": "m2 8 10-5 10 5v1H2zM5 12v6m4.7-6v6m4.6-6v6m4.7-6v6M2 21h20",
    "partners": "M16 21v-2a5 5 0 0 0-5-5H7a5 5 0 0 0-5 5v2M9 3a4 4 0 1 0 .01 8A4 4 0 0 0 9 3"
    "M16 3.5a4 4 0 0 1 0 7.2M18 14a5 5 0 0 1 4 5v2",
    "events": "M5 5h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V7q0-2 2-2ZM7 3v4m10-4v4M3 10h18"
    "M7 14h1m3.5 0h1m3.5 0h1M7 17.5h1m3.5 0h1",
    "test": "M9 4H6q-2 0-2 2v14q0 2 2 2h12q2 0 2-2V6q0-2-2-2h-3M9 2h6v4H9zM8.5 14l2.5 2.5 5-5",
    "shield": "M12 2 3.8 5v6q0 7 8.2 11 8.2-4 8.2-11V5ZM8.5 11.5l2.5 2.6 4.9-5",
    "file": "M5 2h9l5 5v15H5zM14 2v6h5M8.5 12h7m-7 4h7",
    "terms": "M4 6h8m4 0h4M4 12h3m4 0h9M4 18h10m4 0h2"
    "M12 6a2 2 0 1 0 4 0 2 2 0 1 0-4 0M7 12a2 2 0 1 0 4 0 2 2 0 1 0-4 0"
    "M14 18a2 2 0 1 0 4 0 2 2 0 1 0-4 0",
    "engine": "M9.5 2h5l.5 2.5 2 .9 2.4-1.1 2.4 4.1L20 10.2v3.6l1.8 1.8-2.4 4.1-2.4-1.1-2 .9"
    "-.5 2.5h-5L9 19.5l-2-.9-2.4 1.1-2.4-4.1L4 13.8v-3.6L2.2 8.4l2.4-4.1L7 5.4l2-.9z"
    "M8.5 12a3.5 3.5 0 1 0 7 0 3.5 3.5 0 1 0-7 0",
    "api": "m7 6-6 6 6 6M17 6l6 6-6 6M14 3l-4 18",
    "agents": "M12 3v4M10.5 3h3M6 7h12q3 0 3 3v7q0 3-3 3H6q-3 0-3-3v-7q0-3 3-3Z"
    "M8 12v2m8-2v2M1 12v3m22-3v3M10 17h4",
    "review": "M2 21v-2a6 6 0 0 1 6-6h3q2 0 3 1M9 2a4 4 0 1 0 .01 8A4 4 0 0 0 9 2"
    "M14 18l2.4 2.5L22 15",
    "book": "M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14",
}


def icon(name):
    return (
        '<svg class="icon" width="24" height="24" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="1.7" stroke-linecap="round" '
        f'stroke-linejoin="round" aria-hidden="true"><path d="{_ICONS[name]}"/></svg>'
    )


def money(amount):
    value = Decimal(amount)
    return ("−" if value < 0 else "") + f"${abs(value):,.2f}"


def percent(value):
    return f"{Decimal(value):.2%}"


def day(value):
    if isinstance(value, str):
        value = date.fromisoformat(value)
    return f"{value:%b} {value.day}, {value.year}"


def table(label, headers, rows, total=None, *, text_cols=1):
    """Render escaped text and decimal cells. The leading columns contain labels."""

    def row(cells, header=False):
        result = []
        for index, value in enumerate(cells):
            tag = "th" if header or index == 0 else "td"
            scope = ' scope="col"' if header else (' scope="row"' if index == 0 else "")
            align = ' class="num"' if index >= text_cols else ""
            result.append(f"<{tag}{scope}{align}>{escape(str(value))}</{tag}>")
        return "<tr>" + "".join(result) + "</tr>"

    foot = f"<tfoot>{row(total)}</tfoot>" if total else ""
    return f"""
    <div class="table-wrap" tabindex="0" role="region" aria-label="{escape(label)}">
      <table><caption class="sr-only">{escape(label)}</caption>
        <thead>{row(headers, header=True)}</thead>
        <tbody>{"".join(row(cells) for cells in rows)}</tbody>{foot}
      </table>
    </div>"""


def highlights(*pairs):
    return (
        '<dl class="highlights">'
        + "".join(
            f"<div><dt>{escape(label)}</dt><dd>{escape(value)}</dd></div>" for label, value in pairs
        )
        + "</dl>"
    )
