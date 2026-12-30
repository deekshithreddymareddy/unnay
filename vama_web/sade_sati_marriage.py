"""The free page /marriage-in-sade-sati: "Can I marry during Sade Sati?".

It says when the Sade Sati of a chart runs, whether the strongest six months
for marriage lie in it, and how the months in it score against the others.
All of it comes from the Marriage Timing Report
(vama/reports/spouse_saturn.py), so the page and the report always agree. The
months themselves are only in the report, and the page says so.

The page sells no remedy and asks nobody to wait. As with the tools in
free_tools.py, nothing typed here is saved.
"""

from datetime import datetime

from flask import Flask, render_template, request, url_for

from vama.chart import Chart
from vama.reports import find_report
from vama.reports.spouse_saturn import (
    BEST_INSIDE, HIGHER_INSIDE, MONTHS_INSIDE, best_text, compare_text,
    cycle_text,
)
from vama.spouse_timing import HORIZON_MONTHS

from .birth_form import BirthForm
from .found import has_lines
from .free_tools import form_parts, listing, months, read_adult
from .in_report import lines_for
from .places import PlaceIndex
from .quick_checks import MARRIAGE_AGES, MARRIAGE_ID


def big_text(facts: dict) -> str:
    """Takes the facts of saturn_facts. Gives the line in large letters."""
    cycle = facts["cycle"]
    if cycle and cycle["runs"]:
        return f"Your Sade Sati runs until {cycle['end']}"
    if cycle:
        return f"No Sade Sati now. The next begins on {cycle['start']}"
    return "No Sade Sati lies ahead of you"


def sade_sati_answer(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the time. Gives what the page shows."""
    facts = find_report(MARRIAGE_ID).calculate(chart, now)["sade_sati"]
    touches = facts["inside"] > 0
    return {
        "big": big_text(facts), "touches": touches,
        "best": best_text(facts) if touches else
        "It does not touch the next seven years, in which we look for your "
        "best months.",
        "compare": compare_text(facts), "cycle": cycle_text(facts),
        "moon_sign": facts["moon_sign"], "inside": facts["inside"],
        "outside": facts["months"] - facts["inside"],
    }


def add_sade_sati_marriage(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds the page. Its form is limited
    per address like the kundli form (rate_limit.py)."""
    report = find_report(MARRIAGE_ID)
    shares = {
        "best_inside": BEST_INSIDE, "months_inside": MONTHS_INSIDE,
        "higher_inside": HIGHER_INSIDE, "years": HORIZON_MONTHS // 12,
    }
    app.extensions.setdefault("sitemap", []).append(
        lambda: [url_for("sade_sati_marriage")]
    )

    def form_page(form: BirthForm | None = None, status: int = 200,
                  listed: dict | None = None):
        """Takes a form with errors, or None. Gives the page with the form."""
        page = render_template(
            "sade_sati_marriage.html", months=months(), report=report,
            **shares, **form_parts(form), **(listed or {}),
        )
        return page, status

    @app.get("/marriage-in-sade-sati")
    def sade_sati_marriage():
        """Gives the form. Without errors it is a page for search engines."""
        return form_page(listed=listing(
            app, "Can I marry during Sade Sati? Free check",
            "sade_sati_marriage",
        ))

    @app.post("/marriage-in-sade-sati")
    def sade_sati_marriage_answer():
        """Takes the birth details. Gives the answer, without saving them."""
        now = app.config["NOW"]()
        form = read_adult(request.form, places, now, MARRIAGE_AGES)
        if form.chart is not None and not has_lines(form.chart, now):
            form.errors["date"] = MARRIAGE_AGES
        if form.errors:
            return form_page(form, 400)
        return render_template(
            "sade_sati_marriage_answer.html", first=form.values,
            report=report, answer=sade_sati_answer(form.chart, now),
            lines=lines_for(MARRIAGE_ID, form.chart, now), **shares,
        )
