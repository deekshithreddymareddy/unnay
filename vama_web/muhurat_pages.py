"""The free good dates of a year: /muhurat, with one page for each occasion,
year and city, such as /muhurat/griha-pravesh/2027/delhi.

The dates are the same for everybody in a city, and the page says so. The
Muhurat Report checks them against one person's own birth star. Weddings have
their own pages with a check for two birth stars (star_tools.py).
"""

import calendar
from dataclasses import dataclass
from datetime import date

from flask import Flask, abort, redirect, render_template, request, url_for
from zoneinfo import ZoneInfo

from vama.constants import NAKSHATRAS, RASHIS
from vama.kharmas import WAITING
from vama.muhurta import (
    ALL_SIGNS, LISTS, OFFICE_ACTIVITIES, OFFICE_HOURS,
)
from vama.planet_rules import join_words
from vama.reports import find_report

from .info_pages import site_address
from .kharmas_words import year_text
from .places import PlaceIndex
from .star_ids import whatsapp_link
from .star_tools import (
    CITIES, FIRST_CITY, city_places, first_year, is_over,
)
from .year_dates import months_of

MUHURTA_ID = "muhurta"
CAREER_ID = "career"


@dataclass(frozen=True)
class Occasion:
    """One occasion with its own pages."""

    activity: str  # its name in vama/muhurta.py
    title: str
    short: str  # "Moving home", for a list
    plain: str  # "Good dates for ..."
    rule: str  # where the old rule comes from, in one or two sentences
    # True if the day is for a child: no report is offered then, because
    # reports are for adults, and the page leads to the letters of the name.
    for_child: bool = False
    # True for the day of joining a job: the Muhurat Report cannot be ordered
    # for it, so the page leads to the free check for a job, to the sample of
    # the Career Report and to the panchang.
    for_job: bool = False


OCCASIONS = {
    "griha-pravesh": Occasion(
        "home", "Griha pravesh muhurat", "Moving home", "moving into a home",
        "Muhurta Chintamani has two rules: an easier one for a rented, older "
        "or repaired home (13.2), and a stricter one for a newly built home "
        "(13.1). The dates follow the first. Those that keep both say so.",
    ),
    "vehicle-purchase": Occasion(
        "vehicle", "Vehicle purchase muhurat", "Vehicle",
        "buying a car, bike or scooter",
        "The old books speak of mounting a horse or a chariot (Muhurta "
        "Chintamani 2.18). As is usual today, we carry that rule over to "
        "cars, bikes and scooters.",
    ),
    "shop-opening": Occasion(
        "business", "Shop opening muhurat", "Shop or business",
        "opening a shop or a business",
        "Muhurta Chintamani 2.17 has a rule for opening a shop. We use it for "
        "offices and online businesses too.",
    ),
    "property-registration": Occasion(
        "property", "Property registration muhurat", "Property",
        "registering a flat, a house or land",
        "The old rule is about taking possession of land (Kalaprakasika, page "
        "112). We carry it over to the day of the registration.",
    ),
    "naming-ceremony": Occasion(
        "naming", "Namkaran muhurat", "Naming ceremony", "a naming ceremony",
        "The lists are from the part on the naming ceremony in Dharma Sindhu, "
        "a guide to customs from 1790. The hours end at noon, because Garga "
        "is quoted for the first half of the day.", for_child=True,
    ),
    "job-joining": Occasion(
        "job", "Job joining muhurat", "Joining a job", "joining a new job",
        "Hindi almanacs print a short list for taking up a job (naukri): the "
        "swift and the gentle stars, as Muhurta Chintamani 2.2-2.8 sorts the "
        "stars, on a Wednesday, Thursday, Friday or Sunday. We did not find "
        "the verse itself in the editions we read, so we call this almanac "
        "custom. Monday and the four fixed stars are what modern guides add.",
        for_job=True,
    ),
}


# --- Texts -------------------------------------------------------------------

def list_rows(activity: str) -> list[dict]:
    """Takes an occasion. Gives the lists of the books for the page: what
    they are about, the first choice, what is also allowed, and the source.
    "open" is True for the rising signs if the lists name none, so that the
    page says this and does not name all twelve as a rule."""
    lists = LISTS[activity]
    any_sign = lists.good_lagnas == ALL_SIGNS
    kinds = (
        ("Nakshatras", lists.good_stars, lists.fair_stars,
         NAKSHATRAS.__getitem__, lists.star_source),
        ("Weekdays", lists.good_weekdays, lists.fair_weekdays,
         calendar.day_name.__getitem__, lists.weekday_source),
        ("Rising signs", lists.good_lagnas, lists.fair_lagnas,
         RASHIS.__getitem__, lists.lagna_source),
    )
    return [
        {"name": name, "first": join_words([word(item) for item in good]),
         "also": join_words([word(item) for item in fair]), "source": source,
         "open": any_sign and good is lists.good_lagnas}
        for name, good, fair, word, source in kinds
    ]


def next_date(months: list[dict], today: date) -> dict | None:
    """Takes the months and today. Gives the row of the next first choice."""
    for month in months:
        for row in month["first"]:
            if row["iso"] >= today.isoformat():
                return row
    return None


# --- Pages -------------------------------------------------------------------

def add_muhurat_pages(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds the pages of this file."""
    cities = city_places(places)
    report = find_report(MUHURTA_ID)
    career = find_report(CAREER_ID)

    def today() -> date:
        """Gives the date in India."""
        return app.config["NOW"]().astimezone(ZoneInfo("Asia/Kolkata")).date()

    def shown_years() -> tuple[int, int]:
        """Gives this year and the next one."""
        year = today().year
        return year, year + 1

    def muhurat_paths() -> list[str]:
        """Gives the public addresses for the sitemap. The other cities are
        one choice away and differ mostly in the hours, so they are left out.
        """
        paths = [url_for("muhurat_index")]
        for year in shown_years():
            for name in OCCASIONS:
                paths.append(url_for(
                    "muhurat", name=name, year=year, city=FIRST_CITY
                ))
        return paths

    app.extensions.setdefault("sitemap", []).append(muhurat_paths)

    @app.get("/muhurat")
    def muhurat_index():
        """Gives the list of the occasions."""
        return render_template(
            "muhurat_index.html", occasions=OCCASIONS, report=report,
            year=first_year(today()),
            public_url=site_address(app) + url_for("muhurat_index"),
        )

    @app.get("/muhurat/<name>")
    def muhurat_start(name):
        """Leads the form, or a short address, to the page of a city."""
        if name not in OCCASIONS:
            abort(404)
        city = request.args.get("city", "")
        year = request.args.get("year", type=int)
        if city not in CITIES:
            city = FIRST_CITY
        if year not in shown_years():
            year = first_year(today())
        return redirect(url_for("muhurat", name=name, year=year, city=city))

    @app.get("/muhurat/<name>/<int:year>/<city>")
    def muhurat(name, year, city):
        """Gives the good dates of a year in one city for one occasion."""
        if name not in OCCASIONS or city not in CITIES:
            abort(404)
        if is_over(year, today()):
            return redirect(url_for(
                "muhurat", name=name, year=today().year, city=city
            ))
        if year not in shown_years():
            abort(404)
        occasion = OCCASIONS[name]
        months = months_of(occasion.activity, cities[city], year)
        first = sum(len(month["first"]) for month in months)
        waits = occasion.activity in WAITING
        others = sum(len(month["others"]) for month in months)
        public_url = site_address(app) + url_for(
            "muhurat", name=name, year=year, city=city
        )
        hours = None
        if occasion.activity in OFFICE_ACTIVITIES:
            hours = (
                f"between {OFFICE_HOURS[0]} AM and {OFFICE_HOURS[1] - 12} PM"
            )
        elif occasion.for_child:
            hours = "before noon"
        return render_template(
            "muhurat.html", name=name, occasion=occasion, year=year,
            city=city, city_name=CITIES[city], cities=CITIES,
            years=shown_years(), count=first + others, first=first,
            next=next_date(months, today()), hours=hours,
            months=months, lists=list_rows(occasion.activity), report=report,
            career=career,
            kharmas=year_text(year) if waits else "",
            others={key: item for key, item in OCCASIONS.items()
                    if key != name},
            whatsapp=whatsapp_link(
                f"{occasion.title} {year} in {CITIES[city]}: {public_url}"
            ),
            public_url=public_url,
        )
