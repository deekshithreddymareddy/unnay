# SPDX-License-Identifier: AGPL-3.0-or-later
"""How to check a kundli matching app: /guna-milan/check-your-app.

Two apps often give two totals for one couple. This page has four made-up
couples to type into any app. Each one tests something else, and the page
says what the app should show and what another number means. Below them stand
questions to ask about any app, with the answers for this site.

The totals are worked out here from the birth details, like every other total
on this site (vama/matching.py). The couples were picked by a search for
births whose Moon stands far from the border of a pada, so that a slightly
different ayanamsa gives the same star. Only the bride of the last couple
stands near one, on purpose: one wrong hour moves her into the next star.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import lru_cache

from flask import Flask, render_template, url_for

from vama import calculate_chart
from vama.matching import (
    MOST_POINTS, NADI_POINTS, MoonPlace, match_moons, moon_place,
    website_total,
)
from vama.reports import find_report
from vama.reports.milan import number_text

from .guna_score import MILAN_ID
from .info_pages import site_address
from .pitra_page import day_words
from .star_doshas import both_names
from .star_ids import whatsapp_link
from .year_dates import clock

INDIA = "Asia/Kolkata"


@dataclass(frozen=True)
class Person:
    """The birth of a made-up person: local time, place and time zone."""

    born: datetime
    city: str
    latitude: float
    longitude: float
    zone: str = INDIA


@dataclass(frozen=True)
class Couple:
    """A made-up couple and the name of what it tests."""

    title: str
    bride: Person
    groom: Person


COUPLES = (
    Couple(
        "A plain couple",
        Person(datetime(1998, 8, 18, 23, 10), "Mumbai", 19.076, 72.8777),
        Person(datetime(1996, 5, 20, 7, 20), "Delhi", 28.6139, 77.209),
    ),
    Couple(
        "A Nadi dosha with an exception",
        Person(datetime(1996, 1, 5, 14, 20), "Kolkata", 22.5726, 88.3639),
        Person(datetime(1995, 1, 16, 5, 10), "Hyderabad", 17.385, 78.4867),
    ),
    Couple(
        "Who is the bride?",
        Person(datetime(1998, 10, 8, 5, 40), "Kolkata", 22.5726, 88.3639),
        Person(datetime(1996, 10, 7, 7, 15), "Jaipur", 26.9124, 75.7873),
    ),
    Couple(
        "A summer birth abroad",
        Person(datetime(1997, 8, 24, 6, 30), "London", 51.5074, -0.1278,
               "Europe/London"),
        Person(datetime(1994, 8, 2, 10, 20), "Kolkata", 22.5726, 88.3639),
    ),
)


def moon_of(person: Person) -> MoonPlace:
    """Takes a person. Gives the star, pada and sign of the Moon."""
    return moon_place(calculate_chart(
        person.born, person.latitude, person.longitude, tz=person.zone
    ))


def moon_without_summer_time(person: Person) -> MoonPlace:
    """Takes a person born abroad. Gives the Moon that an app finds if it
    takes the clock of the winter also in summer."""
    winter = datetime(person.born.year, 1, 1)
    chart = calculate_chart(
        winter, person.latitude, person.longitude, tz=person.zone
    )
    offset: timedelta = chart.local_time.utcoffset()
    return moon_place(calculate_chart(
        person.born, person.latitude, person.longitude, utc_offset=offset
    ))


def star_text(moon: MoonPlace) -> str:
    """Takes a Moon. Gives "Rohini, pada 2"."""
    return f"{moon.star_name}, pada {moon.pada}"


def three_totals(bride: MoonPlace, groom: MoonPlace) -> tuple[str, ...]:
    """Takes two Moons. Gives our total, the one with the other common Gana
    table and the one with bride and groom swapped, each as "25.5"."""
    match = match_moons(bride, groom)
    return tuple(number_text(total) for total in (
        match.total, website_total(match), match_moons(groom, bride).total,
    ))


def what_to_see(number: int, bride: MoonPlace, groom: MoonPlace
                ) -> tuple[str, str]:
    """Takes the place of a couple in COUPLES and its two Moons. Gives what
    the app should show, and what it means if it shows something else."""
    total, other_gana, swapped = three_totals(bride, groom)
    if number == 0:
        return (
            f"{total} of {MOST_POINTS}.",
            "Both common Gana tables agree here, and it makes no difference "
            "who is the bride. If the stars are right and the total is "
            "another one, ask which tables the app uses.",
        )
    if number == 1:
        return (
            f"0 of {NADI_POINTS} for Nadi, and a note that an exception "
            "applies.",
            f"Both Moons stand in {both_names(bride.sign)}, but in different "
            "stars. Muhurta Chintamani 6.37 sets the dosha aside for such a "
            "couple. An app that shows only a warning has left this out. Our "
            f"total is {total}.",
        )
    if number == 2:
        return (
            f"{total}, or {other_gana} with the other common Gana table.",
            f"If you see {swapped}, the app has swapped the two people. "
            "Varna and Gana are read from the side of the groom.",
        )
    wrong_moon = moon_without_summer_time(COUPLES[number].bride)
    wrong = number_text(match_moons(wrong_moon, groom).total)
    return (
        f"{total} of {MOST_POINTS}, with the bride's Moon in "
        f"{bride.star_name}.",
        "Clocks in London were one hour ahead that summer. An app that "
        f"forgets it finds {wrong_moon.star_name} and {wrong} points.",
    )


@lru_cache(maxsize=1)
def couple_rows() -> tuple[dict, ...]:
    """Gives what the page shows about each couple."""
    rows = []
    for number, couple in enumerate(COUPLES):
        bride, groom = moon_of(couple.bride), moon_of(couple.groom)
        should, otherwise = what_to_see(number, bride, groom)
        people = []
        for side, person, moon in (("Bride", couple.bride, bride),
                                   ("Groom", couple.groom, groom)):
            people.append({
                "side": side, "day": day_words(person.born),
                # So that the line never breaks between "7:15" and "AM".
                "time": clock(person.born).replace(" ", "\u00a0"),
                "city": person.city, "star": star_text(moon),
            })
        rows.append({
            "title": couple.title, "people": people, "should": should,
            "otherwise": otherwise,
        })
    return tuple(rows)


def add_app_check(app: Flask) -> None:
    """Takes the app. Adds the page and its address for the sitemap."""
    report = find_report(MILAN_ID)

    def check_path() -> list[str]:
        """Gives the address of the page, for the sitemap."""
        return [url_for("app_check")]

    app.extensions.setdefault("sitemap", []).append(check_path)

    @app.get("/guna-milan/check-your-app")
    def app_check():
        """Gives the page. It asks for nothing."""
        address = site_address(app) + url_for("app_check")
        return render_template(
            "app_check.html", couples=couple_rows(), report=report,
            most=MOST_POINTS, public_url=address,
            whatsapp=whatsapp_link(
                "Is your kundli matching app right? Four test couples to "
                f"type in: {address}"
            ),
        )
