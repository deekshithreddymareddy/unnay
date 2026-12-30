"""The free page /pitra-dosh: a calm Pitra dosh check.

It shows which of the six signs that websites use stand in the birth chart,
how many charts in a hundred have each of them, what the same teachers say
makes them milder, and what the old book really says (vama/pitra.py).

The name is often used to sell rituals. This page says that no ritual has to
be bought because of it, and names the days on which families remember their
ancestors anyway. It says nothing about anybody's father or family. As with
the tools in free_tools.py, nothing typed here is saved.
"""

from datetime import date, datetime
from functools import lru_cache

from flask import Flask, render_template, request, url_for

from vama.chart import Chart
from vama.muhurta import Place
from vama.pitra import (
    AT_LEAST, FATHER_HOUSE, NARROW_SHARE, SIGNS, SOFTER, common_text,
    found_signs, is_narrow, softer_signs,
)
from vama.reports import find_report
from vama.reports.base import MINIMUM_AGE
from vama.reports.career_service import NUMBERS
from vama.waiting_times import Days, pitru_paksha

from .ask_chart import lord_answer
from .birth_form import BirthForm
from .free_tools import form_parts, listing, months, read_adult
from .in_report import lines_for
from .kharmas_words import INDIA
from .places import PlaceIndex
from .star_tools import FIRST_CITY, city_places

YOGAS_ID = "yogas"
ADULTS = f"This check is for people aged {MINIMUM_AGE} or older."


@lru_cache(maxsize=4)
def fortnight_of(place: Place, year: int) -> Days:
    """Takes a place and a year. Gives its Pitru Paksha, worked out once."""
    return pitru_paksha(place, year)


def next_pitru_paksha(place: Place, now: datetime) -> dict:
    """Takes a place and the time. Gives the first and the last day of the
    Pitru Paksha that runs now or comes next."""
    today = now.astimezone(INDIA).date()
    days = fortnight_of(place, today.year)
    if days.last < today:
        days = fortnight_of(place, today.year + 1)
    return {"first": day_words(days.first), "last": day_words(days.last)}


def day_words(day: date) -> str:
    """Takes a day. Gives "15 September 2027"."""
    return f"{day.day} {day:%B %Y}"


def pitra_answer(chart: Chart) -> dict:
    """Takes a chart. Gives what the page shows."""
    found = found_signs(chart)
    softer = softer_signs(chart)
    rows = []
    for key, (name, share, _) in SIGNS.items():
        rows.append((name, key in found, share))
    return {
        "found": [{"name": SIGNS[key][0], "means": SIGNS[key][2]}
                  for key in found],
        "count": NUMBERS[len(found)], "in_all": NUMBERS[len(SIGNS)],
        "common": common_text(len(found)), "narrow": is_narrow(chart),
        "softer": [SOFTER[key][0] for key in softer], "rows": rows,
        "ninth": lord_answer(chart, FATHER_HOUSE),
    }


def add_pitra_page(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds the page. Its form is limited
    per address like the kundli form (rate_limit.py)."""
    report = find_report(YOGAS_ID)
    delhi = city_places(places)[FIRST_CITY]

    app.extensions.setdefault("sitemap", []).append(
        lambda: [url_for("pitra_dosh")]
    )

    def form_page(form: BirthForm | None = None, status: int = 200,
                  listed: dict | None = None):
        """Takes a form with errors, or None. Gives the page with the form."""
        page = render_template(
            "pitra_dosh.html", months=months(), report=report,
            signs=SIGNS.values(), softer=SOFTER.values(),
            any_share=AT_LEAST[1], narrow_share=NARROW_SHARE,
            fortnight=next_pitru_paksha(delhi, app.config["NOW"]()),
            **form_parts(form), **(listed or {}),
        )
        return page, status

    @app.get("/pitra-dosh")
    def pitra_dosh():
        """Gives the form. Without errors it is a page for search engines."""
        return form_page(listed=listing(
            app, "Free Pitra dosh check", "pitra_dosh"
        ))

    @app.post("/pitra-dosh")
    def pitra_dosh_answer():
        """Takes the birth details. Gives the signs, without saving them."""
        now = app.config["NOW"]()
        form = read_adult(request.form, places, now, ADULTS)
        if form.errors:
            return form_page(form, 400)
        return render_template(
            "pitra_dosh_answer.html", first=form.values, report=report,
            answer=pitra_answer(form.chart), narrow_share=NARROW_SHARE,
            fortnight=next_pitru_paksha(delhi, now),
            lines=lines_for(YOGAS_ID, form.chart, now),
        )
