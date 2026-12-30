"""The free page /marriage-delay: "Why is my marriage delayed?".

It shows which of the five signs that ask for patience and which of the five
that help stand in the birth chart, and how many charts in a hundred have
each of them. All of it comes from the Marriage Timing Report
(vama/reports/spouse_pace.py), so the page and the report always agree. The
months are only in the report, and the page says so.

The page never says that somebody will not marry, sells no remedy and names
no age. As with the tools in free_tools.py, nothing typed here is saved.
"""

from datetime import datetime

from flask import Flask, render_template, request, url_for

from vama.chart import Chart
from vama.reports import find_report
from vama.reports.base import MINIMUM_AGE
from vama.reports.spouse_pace import (
    HELP, NUMBERS, OLD_AND_NEW, SLOW, balance_text, common_text, pace_facts,
)

from .birth_form import BirthForm
from .free_tools import form_parts, listing, months, read_adult
from .in_report import lines_for, more_signs
from .places import PlaceIndex

MARRIAGE_ID = "spouse"
ADULTS = f"This check is for people aged {MINIMUM_AGE} or older."


def delay_answer(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the time. Gives what the page shows: how many signs
    there are, and one of them in full."""
    facts = pace_facts(chart)
    signs = facts["slow"] or facts["helps"]
    count = len(facts["slow"]) + len(facts["helps"])
    return {
        "slow": facts["slow"], "helps": facts["helps"], "first": signs[:1],
        "slow_count": NUMBERS[len(facts["slow"])],
        "help_count": NUMBERS[len(facts["helps"])],
        "common": common_text(len(facts["slow"])),
        "balance": balance_text(facts),
        "lines": lines_for(MARRIAGE_ID, chart, now, more_signs(
            count - len(signs[:1])
        )),
    }


def add_marriage_delay(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds the page. Its form is limited
    per address like the kundli form (rate_limit.py)."""
    report = find_report(MARRIAGE_ID)

    app.extensions.setdefault("sitemap", []).append(
        lambda: [url_for("marriage_delay")]
    )

    def form_page(form: BirthForm | None = None, status: int = 200,
                  listed: dict | None = None):
        """Takes a form with errors, or None. Gives the page with the form."""
        page = render_template(
            "marriage_delay.html", months=months(), report=report,
            slow=SLOW, helps=HELP, old_and_new=OLD_AND_NEW,
            **form_parts(form), **(listed or {}),
        )
        return page, status

    @app.get("/marriage-delay")
    def marriage_delay():
        """Gives the form. Without errors it is a page for search engines."""
        return form_page(listed=listing(
            app, "Why is my marriage delayed? Free check", "marriage_delay"
        ))

    @app.post("/marriage-delay")
    def marriage_delay_answer():
        """Takes the birth details. Gives the signs, without saving them."""
        now = app.config["NOW"]()
        form = read_adult(request.form, places, now, ADULTS)
        if form.errors:
            return form_page(form, 400)
        return render_template(
            "marriage_delay_answer.html", first=form.values, report=report,
            answer=delay_answer(form.chart, now),
        )
