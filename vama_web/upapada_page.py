"""The free page /upapada-lagna: "Upapada lagna calculator".

It shows the Upapada of a birth chart, how it was counted and how a marriage
may look by its sign. All of it comes from the Marriage Timing Report
(vama/reports/spouse_upapada.py), so the page and the report always agree. What
the old book reads from the planets there, from the next sign and from its lord
is only in the report, and the page says so.

The Upapada follows the lagna, so the page also says between which birth times
it stays the same. As with the tools in free_tools.py, nothing typed here is
saved.
"""

from datetime import datetime

from flask import Flask, render_template, request, url_for

from vama.chart import Chart
from vama.reports import find_report
from vama.reports.base import MINIMUM_AGE, with_the
from vama.reports.spouse_upapada import (
    MARRIAGE_TONES, MODERN, SIX_HOUSES, sign_name, upapada_facts,
)
from vama.spouse_timing import ordinal
from vama.time_check import check_birth_time

from .birth_form import BirthForm
from .free_tools import form_parts, listing, months, read_adult
from .in_report import lines_for
from .places import PlaceIndex
from .year_dates import clock

MARRIAGE_ID = "spouse"
ADULTS = f"This check is for people aged {MINIMUM_AGE} or older."


def time_text(chart: Chart) -> str:
    """Says between which birth times the lagna, and so the Upapada, stays
    the same, or gives "" where no change was found."""
    lagna = check_birth_time(chart).lagna
    if lagna.since is None or lagna.until is None:
        return ""
    return (
        "The Upapada follows your rising sign, which stays the same for a "
        f"birth from {clock(lagna.since)} to {clock(lagna.until)}. If your "
        "true time could be outside these hours, the result can be another "
        "one."
    )


def open_line(facts: dict) -> str:
    """Takes the facts of the Upapada. Says what the report reads from it."""
    found = ""
    if facts["is_helped"] and facts["next_is_helped"]:
        found = "Friendly planets reach your Upapada and the sign after it. "
    elif facts["is_helped"] or facts["next_is_helped"]:
        found = "A friendly planet reaches one of the two signs that count. "
    return (
        f"{found}What the old book reads from the planets there, and from "
        f"the lord of your Upapada, {with_the(facts['lord'])}."
    )


def answer_of(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the time. Gives what the page shows."""
    facts = upapada_facts(chart)
    return {
        "name": sign_name(facts["sign"]), "house": ordinal(facts["house"]),
        "tone": facts["tone"], "habit": facts["habit"],
        "count": f"{facts['count_text']} {facts['two_lords_text']}".strip(),
        "time": time_text(chart),
        "lines": lines_for(MARRIAGE_ID, chart, now, open_line(facts)),
    }


def add_upapada(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds the page. Its form is limited
    per address like the kundli form (rate_limit.py)."""
    report = find_report(MARRIAGE_ID)
    tones = [(sign_name(sign), tone)
             for sign, (tone, _) in enumerate(MARRIAGE_TONES)]

    app.extensions.setdefault("sitemap", []).append(
        lambda: [url_for("upapada")]
    )

    def form_page(form: BirthForm | None = None, status: int = 200,
                  listed: dict | None = None):
        """Takes a form with errors, or None. Gives the page with the form."""
        page = render_template(
            "upapada.html", months=months(), report=report, tones=tones,
            modern=MODERN, six_houses=SIX_HOUSES,
            **form_parts(form), **(listed or {}),
        )
        return page, status

    @app.get("/upapada-lagna")
    def upapada():
        """Gives the form. Without errors it is a page for search engines."""
        return form_page(
            listed=listing(app, "Upapada lagna calculator", "upapada")
        )

    @app.post("/upapada-lagna")
    def upapada_answer():
        """Takes the birth details. Gives the Upapada, without saving it."""
        now = app.config["NOW"]()
        form = read_adult(request.form, places, now, ADULTS)
        if form.errors:
            return form_page(form, 400)
        return render_template(
            "upapada_answer.html", first=form.values, report=report,
            answer=answer_of(form.chart, now),
        )
