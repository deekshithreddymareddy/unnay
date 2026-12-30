"""The free page /future-spouse: what a partner may be like.

It shows the first voice of the birth chart, the sign on the 7th house or that
of its lord (partner_ranking), and names the Darakaraka, the planet of the
spouse. Both come from the Marriage Timing Report (vama/reports/spouse.py and
spouse_planet.py), so the page and the report always agree. What the other
places say of a partner, how to get along and the months are only in the
report, and the page says so.

It never speaks of looks, income, religion, a name or a gender. As with the
tools in free_tools.py, nothing typed here is saved.
"""

from datetime import datetime

from flask import Flask, render_template, request, url_for

from vama.chart import Chart
from vama.constants import RASHIS, SIGNS
from vama.reports import find_report
from vama.reports.base import MINIMUM_AGE, with_the
from vama.reports.spouse import partner_ranking
from vama.reports.spouse_planet import notes

from .birth_form import BirthForm
from .free_tools import form_parts, months, read_adult, tool_data
from .in_report import lines_of
from .info_pages import site_address
from .places import PlaceIndex

MARRIAGE_ID = "spouse"
ADULTS = f"This check is for people aged {MINIMUM_AGE} or older."


def capital(text: str) -> str:
    """Takes "steady, warm". Gives "Steady, warm"."""
    return text[0].upper() + text[1:]


def sign_text(sign: int) -> str:
    """Takes a sign, 0 to 11. Gives "Dhanu (Sagittarius)"."""
    return f"{RASHIS[sign]} ({SIGNS[sign]})"


def open_line(facts: dict) -> str:
    """Takes the facts of the report. Names the voices of the chart that the
    free page does not read out."""
    planet = with_the(facts["spouse_planet"]["planet"])
    if facts["lord_sign"] == facts["seventh_sign"]:
        return (
            f"What your Darakaraka, {planet}, says of your partner, and what "
            "helps the two of you get along."
        )
    lord = f"{with_the(facts['lord'])}, the lord of your 7th house,"
    if partner_ranking(facts)[0]["source"] != "your 7th sign":
        lord = "the sign on your 7th house"
    return (
        f"Two more places describe your partner: {lord} and {planet}, your "
        "Darakaraka. Do they say the same as the first?"
    )


def spouse_answer(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the time. Gives what the page shows."""
    facts = find_report(MARRIAGE_ID).calculate(chart, now)
    planet = facts["spouse_planet"]
    first = partner_ranking(facts)[0]
    sign = facts["seventh_sign"]
    source = f"your 7th house is {sign_text(sign)}"
    if first["source"] != "your 7th sign":
        source = (
            f"the lord of your 7th house sits in "
            f"{sign_text(facts['lord_sign'])}"
        )
    return {
        "words": capital(first["words"]), "source": source,
        "planet": with_the(planet["planet"]), "notes": notes(planet),
        "rows": planet["rows"],
        "lines": lines_of(MARRIAGE_ID, facts, open_line(facts)),
    }


def add_future_spouse(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds the page. Its form is limited
    per address like the kundli form (rate_limit.py)."""
    report = find_report(MARRIAGE_ID)

    app.extensions.setdefault("sitemap", []).append(
        lambda: [url_for("future_spouse")]
    )

    def form_page(form: BirthForm | None = None, status: int = 200,
                  listed: dict | None = None):
        """Takes a form with errors, or None. Gives the page with the form."""
        page = render_template(
            "future_spouse.html", months=months(), report=report,
            **form_parts(form), **(listed or {}),
        )
        return page, status

    @app.get("/future-spouse")
    def future_spouse():
        """Gives the form. Without errors it is a page for search engines."""
        address = site_address(app)
        return form_page(listed={
            "public_url": address + url_for("future_spouse"),
            "structured_data": [tool_data(
                address, "Future spouse by date of birth", "future_spouse"
            )],
        })

    @app.post("/future-spouse")
    def future_spouse_answer():
        """Takes the birth details. Gives the sketch, without saving it."""
        now = app.config["NOW"]()
        form = read_adult(request.form, places, now, ADULTS)
        if form.errors:
            return form_page(form, 400)
        return render_template(
            "future_spouse_answer.html", first=form.values, report=report,
            answer=spouse_answer(form.chart, now),
        )
