# SPDX-License-Identifier: AGPL-3.0-or-later
"""The free page of the larger Hindu festivals: /festivals.

It lists the festivals to come for one of 20 cities, each with the hours that
matter for it: the evening of Diwali, the moonrise of Karwa Chauth, the time
to tie a rakhi. The rules are in vama/festivals.py. Where families often keep
another day, the row says so.

Festivals are days of gifts, so from here the way leads to a report as a gift
(gifts_page.py).
"""

from datetime import date
from functools import lru_cache

from flask import Flask, render_template, request, url_for

from vama.festivals import (
    AFTERNOON, EVENING, FORENOON, HOLIKA, MIDDAY, MIDNIGHT, RAKHI, SANKRANTI,
    SUNSET, FestivalDay, festivals,
)
from vama.muhurta import Place
from vama.planet_rules import join_words

from .fast_pages import (
    calendar_answer, day_words, last_year, moment_words,
)
from .free_tools import listing
from .kharmas_words import INDIA
from .places import PlaceIndex
from .star_ids import whatsapp_link
from .star_tools import CITIES, FIRST_CITY, city_places
from .year_dates import clock

KIND = "festivals"

# What the hours of a festival are for. Without a name of its own a festival
# takes the words of its part of the day.
HOURS = {
    HOLIKA.name: "The fire, in the evening",
    RAKHI.name: "Tie the rakhi",
    "Diwali": "Lakshmi Puja, in the evening",
    "Bhai Dooj": "Tilak, in the afternoon",
}
PARTS = {
    FORENOON: "Worship in the morning", MIDDAY: "Worship at midday",
    AFTERNOON: "Worship in the afternoon", EVENING: "Worship in the evening",
    MIDNIGHT: "The midnight hour",
}
# Said where families often keep another day.
OTHER_DAYS = {
    "Janmashtami": "Many Vaishnava temples keep it on the day after.",
    "Ram Navami": "Some temples keep it on the day after.",
    "Sharad Navratri begins": "Where the first tithi is short, almanacs can "
                              "differ by a day.",
}
# Its part of the day only finds the day, and is not the hour of worship.
NO_HOURS = ("Vat Savitri",)
# The festivals named beside the gift button.
GIFT_DAYS = (RAKHI.name, "Karwa Chauth", "Diwali", "Bhai Dooj")


def hours_words(item: FestivalDay) -> str:
    """Takes a festival with hours. Gives them: "Tie the rakhi: 5:51 AM to
    12:58 PM."""
    start, end = item.hours
    if item.part == SUNSET:
        return f"Arghya at sunset, {clock(start + (end - start) / 2)}."
    name = HOURS.get(item.name) or PARTS[item.part]
    first = clock(start)
    if start.date() != item.day:
        first = moment_words(start)
    return f"{name}: {first} to {clock(end)}."


def festival_lines(item: FestivalDay) -> list[str]:
    """Takes a festival. Gives its lines: the hours, and what can differ."""
    lines = []
    has_words = (item.name in HOURS or item.part in PARTS
                 or item.part == SUNSET)
    if item.hours and has_words and item.name not in NO_HOURS:
        lines.append(hours_words(item))
    if item.name == SANKRANTI:
        lines.append(f"The Sun enters Makara on {moment_words(item.moment)}.")
        if item.day.day == 15:
            lines.append("Some families keep it on 14 January.")
    elif item.name == HOLIKA.name and item.moment > item.hours[0]:
        lines.append(f"Bhadra runs until {moment_words(item.moment)}. Many "
                     "families ask their temple for the hour.")
    elif item.name not in (HOLIKA.name, RAKHI.name) and item.moment:
        lines.append(f"The Moon rises at {clock(item.moment)}.")
    if item.name in OTHER_DAYS:
        lines.append(OTHER_DAYS[item.name])
    return lines


@lru_cache(maxsize=60)
def festival_rows(place: Place, start: date, end: date) -> tuple:
    """Takes a city, its first day and the day after the last one. Gives the
    finished rows, in order."""
    rows = []
    for item in festivals(place, start, end):
        rows.append({
            "name": item.name, "day": item.day, "date": day_words(item.day),
            "iso": item.day.isoformat(), "lines": festival_lines(item),
        })
    return tuple(rows)


def add_festival_page(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the list of places. Adds the page and its calendar
    file."""
    cities = city_places(places)
    app.extensions.setdefault("sitemap", []).append(
        lambda: [url_for("festivals")]
    )

    def wanted() -> tuple[str, tuple]:
        """Gives the city of the address, or the first one, and its rows."""
        city = request.args.get("city", "")
        if city not in CITIES:
            city = FIRST_CITY
        today = app.config["NOW"]().astimezone(INDIA).date()
        return city, festival_rows(
            cities[city], today, date(last_year(today) + 1, 1, 1)
        )

    @app.get("/festivals", endpoint="festivals")
    def show():
        """Gives the festivals to come for one city."""
        city, rows = wanted()
        years = join_words(sorted({row["iso"][:4] for row in rows}))
        listed = listing(app, f"Hindu festivals {years}", "festivals")
        first = rows[0]
        text = " ".join([
            f"{first['name']} in {CITIES[city]}: {first['date']}.",
            *first["lines"], listed["public_url"],
        ])
        return render_template(
            "festivals.html", rows=rows, first=first, years=years, city=city,
            city_name=CITIES[city], cities=CITIES,
            gift_days=join_words(GIFT_DAYS), whatsapp=whatsapp_link(text),
            **listed,
        )

    @app.get("/festivals.ics")
    def festivals_file():
        """Gives the same days as a calendar file."""
        city, rows = wanted()
        return calendar_answer(
            "Hindu festivals", KIND, city, rows, app.config["NOW"]()
        )
