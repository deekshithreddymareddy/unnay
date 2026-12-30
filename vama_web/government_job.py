"""The free page /government-job: "Will I get a government job?".

It shows how many of seven signs of government service stand in the birth
chart, how common that is, and explains one of them. All of it comes from the
Career Report (vama/reports/career_service.py), so the page and the report
always agree. The other signs, the kind of post and the months are only in the
report, and the page says so.

The page promises no post and no exam result. As with the tools in
free_tools.py, nothing typed here is saved.
"""

from datetime import datetime

from flask import Flask, render_template, url_for

from vama.chart import Chart
from vama.reports import find_report
from vama.reports.career_service import (
    NOW, NUMBERS, OLD, OLD_AND_NEW, SIGNS_IN_ALL, WHAT_DECIDES, common_text,
)

from .birth_form import BirthForm
from .free_tools import form_parts, listing, months
from .in_report import lines_of, more_signs
from .places import PlaceIndex
from .work_checks import CAREER_ID, read_worker


def government_answer(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the time. Gives what the page shows."""
    facts = find_report(CAREER_ID).calculate(chart, now)
    found = facts["service"]["found"]
    return {
        "first": found[:1], "found": len(found), "count": NUMBERS[len(found)],
        "in_all": NUMBERS[SIGNS_IN_ALL],
        "common": common_text(len(found)),
        "lines": lines_of(
            CAREER_ID, facts, more_signs(len(found) - 1),
            "Which branches of government fit your chart.",
        ),
    }


def add_government_job(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds the page. Its form is limited
    per address like the kundli form (rate_limit.py)."""
    report = find_report(CAREER_ID)

    app.extensions.setdefault("sitemap", []).append(
        lambda: [url_for("government_job")]
    )

    def form_page(form: BirthForm | None = None, status: int = 200,
                  listed: dict | None = None):
        """Takes a form with errors, or None. Gives the page with the form."""
        page = render_template(
            "government_job.html", months=months(), report=report,
            old=OLD, modern=NOW, old_and_new=OLD_AND_NEW,
            what_decides=WHAT_DECIDES, **form_parts(form), **(listed or {}),
        )
        return page, status

    @app.get("/government-job")
    def government_job():
        """Gives the form. Without errors it is a page for search engines."""
        return form_page(listed=listing(
            app, "Will I get a government job? Free check", "government_job"
        ))

    @app.post("/government-job")
    def government_job_answer():
        """Takes the birth details. Gives the signs, without saving them."""
        now = app.config["NOW"]()
        form = read_worker(places, now)
        if form.errors:
            return form_page(form, 400)
        return render_template(
            "government_job_answer.html", first=form.values, report=report,
            answer=government_answer(form.chart, now),
            what_decides=WHAT_DECIDES,
        )
