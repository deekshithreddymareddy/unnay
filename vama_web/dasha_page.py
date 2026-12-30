"""The free page /mahadasha: "Which mahadasha am I in?".

It shows the mahadasha, the antardasha and the pratyantardasha that run now,
what they tend to bring up in this chart, what the old book looks at in the
lord of the mahadasha, and all mahadashas of the life with dates and ages. The
dates are those of the kundli page (vama/dasha.py) and the sentences those of
the free question about the current dasha (vama/question_dasha.py), so they
always agree. The meaning of each mahadasha has a learning page (learn.py).

As with the tools in free_tools.py, nothing typed here is saved.
"""

from datetime import datetime

from flask import Flask, render_template, request, url_for

from vama.chart import Chart
from vama.constants import DASHA_SEQUENCE
from vama.dasha_marks import dasha_marks, marks_text
from vama.meanings.dashas import DASHA_MEANINGS
from vama.question_dasha import answer_dasha
from vama.reports import find_report
from vama.reports.base import MINIMUM_AGE

from .birth_form import BirthForm
from .free_tools import form_parts, listing, months, read_adult
from .in_report import lines_for
from .kundli_view import dasha_view, time_check_view
from .learn import dasha_slug
from .places import PlaceIndex

YEAR_ID = "year"
ADULTS = f"This check is for people aged {MINIMUM_AGE} or older."


def dasha_answer(chart: Chart, now: datetime) -> dict | None:
    """Takes a chart and the time. Gives what the page shows, or None when no
    period runs, which needs a birth 120 years ago."""
    answer = answer_dasha(chart, now)
    if answer is None:
        return None
    view = dasha_view(chart, now)
    lord = answer["maha"]["lord"]
    marks = dasha_marks(chart, lord)
    current = next(row for row in view["rows"] if row["current"])
    after = view["rows"][view["rows"].index(current) + 1:]
    part = next((row for row in view["pratyantars"] if row["current"]), None)
    return {
        "maha": answer["maha"], "antar": answer["antar"],
        "next_antar": answer["next"], "next_maha": after[0] if after else None,
        "part": part, "sentences": answer["sentences"][1:],
        "marks": marks, "marks_text": marks_text(marks),
        "meaning": DASHA_MEANINGS[lord], "slug": dasha_slug(lord),
        "rows": view["rows"], "antars": current["antardashas"],
        "exact": time_check_view(chart)["dasha"],
    }


def add_dasha_page(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds the page. Its form is limited
    per address like the kundli form (rate_limit.py)."""
    report = find_report(YEAR_ID)
    periods = [
        {"lord": lord, "years": years, "slug": dasha_slug(lord),
         "themes": DASHA_MEANINGS[lord].themes}
        for lord, years in DASHA_SEQUENCE
    ]

    app.extensions.setdefault("sitemap", []).append(
        lambda: [url_for("mahadasha")]
    )

    def form_page(form: BirthForm | None = None, status: int = 200,
                  listed: dict | None = None):
        """Takes a form with errors, or None. Gives the page with the form."""
        page = render_template(
            "mahadasha.html", months=months(), report=report,
            periods=periods, **form_parts(form), **(listed or {}),
        )
        return page, status

    @app.get("/mahadasha")
    def mahadasha():
        """Gives the form. Without errors it is a page for search engines."""
        return form_page(listed=listing(
            app, "Mahadasha calculator: which dasha am I in?", "mahadasha"
        ))

    @app.post("/mahadasha")
    def mahadasha_answer():
        """Takes the birth details. Gives the periods, without saving them."""
        now = app.config["NOW"]()
        form = read_adult(request.form, places, now, ADULTS)
        answer = None
        if form.chart is not None:
            answer = dasha_answer(form.chart, now)
            if answer is None:
                form.errors["date"] = "Please check the year of birth."
        if form.errors:
            return form_page(form, 400)
        return render_template(
            "mahadasha_answer.html", first=form.values, report=report,
            answer=answer,
            lines=lines_for(YEAR_ID, form.chart, now),
        )
