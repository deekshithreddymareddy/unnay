# SPDX-License-Identifier: AGPL-3.0-or-later
"""The free page about the eclipses: /grahan.

It answers what families ask before every eclipse: on which day it is, whether
it can be seen from their city, when it begins and ends there, and from when
sutak counts. The times are calculated (vama/eclipses.py). The words stay calm:
nothing here says that an eclipse harms anybody.

From here the way leads to the Year Ahead Report, which names the house of
each eclipse in one person's own chart (vama/reports/year_eclipses.py).
"""

from datetime import datetime, timezone

from flask import Flask, render_template, request, url_for

from vama.constants import NAKSHATRAS, RASHIS, SIGNS
from vama.eclipses import (
    ANNULAR, PARTIAL, PENUMBRAL, SOLAR, TOTAL, Eclipse, Sight,
    eclipses_between, good_rashis, seen_from,
)
from vama.planet_rules import join_words
from vama.reports import find_report

from .free_tools import listing
from .kharmas_words import INDIA
from .places import PlaceIndex
from .star_ids import whatsapp_link
from .star_tools import CITIES, FIRST_CITY, city_places
from .year_dates import clock

REPORT_ID = "year"
NAMES = {SOLAR: "Surya Grahan", "lunar": "Chandra Grahan"}
BODIES = {SOLAR: "Sun", "lunar": "Moon"}
FORMS = {TOTAL: "total", ANNULAR: "annular (ring)", PARTIAL: "partial",
         PENUMBRAL: "penumbral (faint)"}


def day_words(moment: datetime) -> str:
    """Takes a moment. Gives its day in India: "2 August 2027"."""
    local = moment.astimezone(INDIA)
    return f"{local.day} {local:%B %Y}"


def clock_words(moment: datetime, day: datetime) -> str:
    """Takes a moment and the moment of the eclipse. Gives the time in India,
    with the date if it is on another day: "3:53 AM"."""
    local = moment.astimezone(INDIA)
    words = clock(local)
    if local.date() != day.astimezone(INDIA).date():
        words = f"{words} on {local.day} {local:%B}"
    return words


def sight_words(sight: Sight, body: str, day: datetime) -> dict:
    """Takes what a city sees of an eclipse. Gives the times in words."""
    notes = []
    if sight.rises:
        notes.append(f"It has begun before the {body} rises.")
    if sight.sets:
        notes.append(f"The {body} sets before it ends.")
    return {
        "start": clock_words(sight.start, day),
        "middle": clock_words(sight.middle, day),
        "end": clock_words(sight.end, day),
        "covered": sight.covered,
        "sutak": clock_words(sight.sutak, day),
        "notes": " ".join(notes),
    }


def eclipse_row(eclipse: Eclipse, place) -> dict:
    """Takes an eclipse and a city. Gives one row of the page."""
    seen = seen_from(eclipse, place.latitude, place.longitude)
    body = BODIES[eclipse.kind]
    day = eclipse.middle
    if seen is not None:
        day = seen.start
        seen = sight_words(seen, body, day)
    sign = eclipse.sign_index
    return {
        "name": NAMES[eclipse.kind], "body": body, "solar": body == "Sun",
        "form": FORMS[eclipse.form], "counts": eclipse.counts,
        "date": day_words(day),
        "weekday": f"{day.astimezone(INDIA):%A}",
        "iso": day.astimezone(INDIA).date().isoformat(),
        "year": day.astimezone(INDIA).year,
        "seen": seen,
        "rashi": f"{RASHIS[sign]} ({SIGNS[sign]})",
        "star": NAKSHATRAS[eclipse.star_index],
        "good": join_words([RASHIS[index] for index in good_rashis(eclipse)]),
    }


def coming_rows(now: datetime, place) -> list[dict]:
    """Takes the time and a city. Gives all eclipses from today to the end of
    next year."""
    today = now.astimezone(INDIA).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    end = datetime(today.year + 2, 1, 1, tzinfo=INDIA)
    rows = []
    for eclipse in eclipses_between(
        today.astimezone(timezone.utc), end.astimezone(timezone.utc)
    ):
        rows.append(eclipse_row(eclipse, place))
    return rows


def share_text(row: dict | None, years: str, city: str, address: str) -> str:
    """Takes the next eclipse that the city sees, or None. Gives a message."""
    if row is None:
        return f"Grahan {years}: none can be seen in {city}. {address}"
    seen = row["seen"]
    return (
        f"{row['name']} in {city}: {row['date']}, {seen['start']} to "
        f"{seen['end']}. Sutak from {seen['sutak']}. {address}"
    )


def add_eclipse_page(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the list of places. Adds the page."""
    cities = city_places(places)
    report = find_report(REPORT_ID)
    app.extensions.setdefault("sitemap", []).append(
        lambda: [url_for("eclipses")]
    )

    @app.get("/grahan")
    def eclipses():
        """Gives the coming eclipses for one city."""
        city = request.args.get("city", "")
        if city not in CITIES:
            city = FIRST_CITY
        rows = coming_rows(app.config["NOW"](), cities[city])
        years = join_words(sorted({str(row["year"]) for row in rows}))
        first = None
        for row in rows:
            if row["seen"] and first is None:
                first = row
        listed = listing(app, f"Grahan {years}", "eclipses")
        return render_template(
            "eclipses.html", rows=rows, first=first, years=years, city=city,
            city_name=CITIES[city], cities=CITIES, report=report,
            whatsapp=whatsapp_link(share_text(
                first, years, CITIES[city], listed["public_url"]
            )), **listed,
        )
