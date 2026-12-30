"""Explains astrology words inside a report: tap or point at a marked word.

A word is marked the first time it comes in a report. The mark is a button that
opens a small box in the browser, so it also works with a keyboard and without
JavaScript. All marked words are listed again at the end of the page.
"""

import re

from flask import Flask, g
from markupsafe import Markup, escape

from vama.glossary import GLOSSARY


def build_pattern() -> re.Pattern:
    """Gives one pattern that finds every form of every word.

    Longer forms come first, so "antardasha" is never read as "dasha".
    """
    forms = []
    for entry in GLOSSARY:
        forms.extend(entry["forms"])
    forms.sort(key=len, reverse=True)
    choices = "|".join(re.escape(form) for form in forms)
    return re.compile(rf"(?<![\w-])(?:{choices})(?![\w-])", re.IGNORECASE)


def build_index() -> dict[str, dict]:
    """Gives {form in small letters: entry}."""
    index = {}
    for entry in GLOSSARY:
        for form in entry["forms"]:
            index[form.lower()] = entry
    return index


PATTERN = build_pattern()
ENTRY_OF_FORM = build_index()


def mark_words(text: str) -> Markup:
    """Takes one paragraph. Gives it as HTML with the new words marked."""
    in_report = g.setdefault("words_in_report", set())
    on_page = g.setdefault("words_on_page", {})

    html = Markup("")
    position = 0
    for match in PATTERN.finditer(text):
        entry = ENTRY_OF_FORM[match.group().lower()]
        if entry["id"] in in_report:
            continue
        in_report.add(entry["id"])
        on_page[entry["id"]] = entry
        html += escape(text[position:match.start()])
        html += Markup(
            '<button type="button" class="term" popovertarget="word-{}" '
            'popovertargetaction="show">{}</button>'
        ).format(entry["id"], match.group())
        position = match.end()
    return html + escape(text[position:])


def start_report() -> str:
    """Forgets which words were marked, because a new report begins."""
    g.words_in_report = set()
    return ""


def words_on_page() -> list[dict]:
    """Gives the words marked so far on this page, in the order of A to Z."""
    words = list(g.get("words_on_page", {}).values())
    return sorted(words, key=lambda entry: entry["term"].lower())


def add_words(app: Flask) -> None:
    """Takes the app. Lets its templates mark and list the words."""
    app.jinja_env.filters["words"] = mark_words
    app.jinja_env.globals["start_report_words"] = start_report
    app.jinja_env.globals["words_on_page"] = words_on_page
