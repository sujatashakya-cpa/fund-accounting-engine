"""Annotate the first readable occurrence of each term in a page."""
import json
import re
from html import escape
from html.parser import HTMLParser
from pathlib import Path

TERMS = json.loads(Path(__file__).with_suffix(".json").read_text(encoding="utf-8"))
# Prefer complete phrases such as "unfunded commitment" over shorter terms.
FORMS = {form.casefold(): term for term in TERMS for form in (term, term + "s")}
PATTERN = re.compile(
    r"\b(?:" + "|".join(re.escape(t) for t in sorted(FORMS, key=len, reverse=True))
    .replace(r"\ ", r"\s+") + r")\b", re.I
)


def listing():
    entries = "".join(
        f"<dt>{escape(term)}</dt><dd>{escape(TERMS[term])}</dd>"
        for term in sorted(TERMS, key=str.casefold)
    )
    return f'<dl class="definitions">{entries}</dl>'


class Annotator(HTMLParser):
    # Avoid nested controls, hidden table captions and literal code samples.
    excluded = {"a", "button", "summary", "caption", "pre", "code", "svg", "script"}

    def __init__(self):
        super().__init__()
        self.depth = 0
        self.parts = []
        self.tips = {}

    def handle_starttag(self, tag, attrs):
        self.depth += tag in self.excluded
        self.parts.append(self.get_starttag_text())

    def handle_endtag(self, tag):
        self.depth -= tag in self.excluded
        self.parts.append(f"</{tag}>")

    def handle_startendtag(self, tag, attrs):
        self.parts.append(self.get_starttag_text())

    def handle_data(self, data):
        safe = escape(data, quote=False)
        self.parts.append(safe if self.depth else PATTERN.sub(self.mark, safe))

    def mark(self, match):
        label = match.group()
        term = FORMS[" ".join(label.casefold().split())]
        if term in self.tips:
            return label
        tip = f"definition-{len(self.tips)}"
        self.tips[term] = (
            f'<span id="{tip}" role="tooltip" hidden>{escape(TERMS[term])}</span>'
        )
        return (
            f'<button type="button" class="term" data-term="{escape(term)}" '
            f'aria-describedby="{tip}">{label}</button>'
        )


def annotate(html):
    parser = Annotator()
    parser.feed(html)
    parser.close()
    return "".join(parser.parts) + "".join(parser.tips.values())
