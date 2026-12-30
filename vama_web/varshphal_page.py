"""The free varshphal: /varshphal, the annual chart of one person.

It shows when the Sun returns to its place at birth, so when the next year of
life begins, and the ruler of the year that is running now. Both come from
vama/varshphal.py, as in the Year Ahead Report, so the two never disagree. The
chart of the year, the Muntha, the next year, the months and the dated short
periods are only in the report, and the page says so.

As with the tools in free_tools.py, nothing typed here is saved.
"""

from datetime import datetime

from flask import Flask, render_template, request, url_for

from vama.chart import Chart
from vama.reports import find_report
from vama.reports.base import MINIMUM_AGE, with_the
from vama.reports.book import capital
from vama.reports.topics.year import RULERS
from vama.reports.year_chart import one_year
from vama.varshphal import annual_chart, running_year

from .birth_form import BirthForm
from .file_cache import day_in_india
from .free_tools import form_parts, months, read_adult, tool_data
from .in_report import lines_for
from .info_pages import site_address
from .places import PlaceIndex
from .star_tools import first_year

YEAR_ID = "year"
ADULTS = f"The free varshphal is for people aged {MINIMUM_AGE} or older."


def year_line(this_year: dict, next_year: dict) -> str:
    """Takes the facts of both years. Says what the next birthday changes."""
    ruler = with_the(next_year["ruler"])
    if this_year["ruler"] == next_year["ruler"]:
        change = f"{capital(ruler)} stays the ruler of your year"
    else:
        change = f"{capital(ruler)} takes over as the ruler of your year"
    return (
        f"{change} on {next_year['start']}. What that means, and which of "
        "its months are the strong ones."
    )


def varshphal_view(birth: Chart, now: datetime) -> dict:
    """Takes a birth chart and the time. Gives what the page shows: when the
    next year begins, and the ruler of the one that runs now."""
    running = one_year(birth, running_year(birth, now))
    coming = annual_chart(birth, now)
    after = one_year(birth, coming)
    begins = coming.start.astimezone(birth.local_time.tzinfo)
    return {
        "start": after["start"], "clock": f"{begins:%I:%M %p}".lstrip("0"),
        "age": coming.years, "ruler_name": running["ruler"],
        "ruler": RULERS[running["ruler"]],
        "lines": lines_for(
            YEAR_ID, birth, now, year_line(running, after),
            "The chart of your year: which sign rises in it, and in which "
            "house the Muntha stands.",
        ),
    }


def add_varshphal(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds the page. Its form is limited
    per address like the kundli form (rate_limit.py)."""
    report = find_report(YEAR_ID)

    def varshphal_paths() -> list[str]:
        """Gives the address of the form, for the sitemap."""
        return [url_for("varshphal")]

    app.extensions.setdefault("sitemap", []).append(varshphal_paths)

    def form_page(form: BirthForm | None = None, status: int = 200,
                  listed: dict | None = None):
        """Takes a form with errors, or None. Gives the page with the form."""
        today = day_in_india(app.config["NOW"]())
        page = render_template(
            "varshphal.html", months=months(), report=report,
            year=first_year(today), **form_parts(form), **(listed or {}),
        )
        return page, status

    @app.get("/varshphal")
    def varshphal():
        """Gives the form."""
        address = site_address(app)
        return form_page(listed={
            "public_url": address + url_for("varshphal"),
            "structured_data": [
                tool_data(address, "Free varshphal", "varshphal"),
            ],
        })

    @app.post("/varshphal")
    def varshphal_answer():
        """Takes the birth details. Gives both years, without saving them."""
        now = app.config["NOW"]()
        form = read_adult(request.form, places, now, ADULTS)
        if form.errors:
            return form_page(form, 400)
        return render_template(
            "varshphal_answer.html", first=form.values, report=report,
            answer=varshphal_view(form.chart, now),
        )
