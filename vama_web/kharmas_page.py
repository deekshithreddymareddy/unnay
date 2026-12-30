"""The free page about Kharmas: /kharmas.

It answers what families ask every December and March: when Kharmas begins
and ends, what waits and what goes on, and which good dates come first after
it. The times are calculated (vama/kharmas.py). The dates are those of the
pages for weddings and good dates (year_dates.py), so no page disagrees with
another. From them the way leads to the Muhurat Report, which checks a date
against one person's own birth star.
"""

from datetime import date, timedelta, timezone

from flask import Flask, render_template, request, url_for

from vama.kharmas import WAITING, kharmas_between
from vama.muhurta import Place
from vama.reports import find_report
from vama.wedding_year import WEDDING

from .info_pages import site_address
from .kharmas_words import INDIA, kharmas_row
from .muhurat_pages import MUHURTA_ID, OCCASIONS
from .places import PlaceIndex
from .star_ids import whatsapp_link
from .star_tools import CITIES, FIRST_CITY, city_places
from .year_dates import months_of

# How far ahead the page lists the times of Kharmas.
AHEAD = timedelta(days=730)


# --- The first good dates after it -------------------------------------------

def first_after(activity: str, place: Place, day: date) -> dict | None:
    """Takes an occasion, a city and a day. Gives the first good date after
    that day: for a wedding any, for the others a first choice of the books,
    which is never in Kharmas."""
    for year in (day.year, day.year + 1):
        for month in months_of(activity, place, year):
            for row in month["rows" if activity == WEDDING else "first"]:
                if row["iso"] > day.isoformat():
                    return row
    return None


def dates_after(place: Place, city: str, day: date) -> list[dict]:
    """Takes a city and a day. Gives the first good date after that day for
    each occasion, with the address of its page."""
    rows = []
    row = first_after(WEDDING, place, day)
    if row is not None:
        rows.append({
            "title": "Wedding", "row": row,
            "url": url_for("wedding_dates", year=row["iso"][:4], city=city),
        })
    for name, occasion in OCCASIONS.items():
        if occasion.activity not in WAITING:
            continue
        row = first_after(occasion.activity, place, day)
        if row is not None:
            rows.append({
                "title": occasion.short, "row": row,
                "url": url_for(
                    "muhurat", name=name, year=row["iso"][:4], city=city
                ),
            })
    return rows


# --- The page ----------------------------------------------------------------

def add_kharmas_page(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the list of places. Adds the page."""
    cities = city_places(places)
    report = find_report(MUHURTA_ID)
    app.extensions.setdefault("sitemap", []).append(
        lambda: [url_for("kharmas")]
    )

    @app.get("/kharmas")
    def kharmas():
        """Gives the times of Kharmas and the first good dates: after it
        while it runs, otherwise the next ones."""
        city = request.args.get("city", "")
        if city not in CITIES:
            city = FIRST_CITY
        now = app.config["NOW"]().astimezone(timezone.utc)
        times = kharmas_between(now, now + AHEAD)
        rows = [kharmas_row(item, now) for item in times]
        day = now.astimezone(INDIA).date()
        if rows[0]["now"]:
            day = times[0].end.astimezone(INDIA).date()
        public_url = site_address(app) + url_for("kharmas")
        first_year = times[0].start.astimezone(INDIA).year
        message = (
            f"Kharmas: {rows[0]['start']} to {rows[0]['end']}. Good dates "
            f"outside it: {public_url}"
        )
        return render_template(
            "kharmas.html", rows=rows, first=rows[0], city=city,
            city_name=CITIES[city], cities=CITIES, report=report,
            years=f"{first_year}-{(first_year + 1) % 100:02d}",
            dates=dates_after(cities[city], city, day),
            whatsapp=whatsapp_link(message), public_url=public_url,
        )
