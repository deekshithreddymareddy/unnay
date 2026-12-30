"""The page with four couples to test a matching app
(vama_web/app_check.py). Everybody here is made up."""

import json
from datetime import date
from html import unescape
from pathlib import Path

import pytest
from test_free_tools import Site, check_wording
from test_matching import saved_points

from vama import calculate_chart
from vama.matching import BRIDE, match_charts, match_moons
from vama.reports.base import MINIMUM_AGE, age_on
from vama_web.app_check import (
    COUPLES, couple_rows, moon_of, moon_without_summer_time, three_totals,
)

PAGE = "/guna-milan/check-your-app"
PADA = 360 / 108
FAR = 1.4  # degrees from a border: more than any common ayanamsa differs
PYJHORA_FILE = Path(__file__).parent / "pyjhora" / "matching.json"


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


@pytest.fixture(scope="module")
def tables() -> dict:
    """Gives the points of PyJHora for every pair of padas."""
    with open(PYJHORA_FILE, encoding="utf-8") as file:
        return json.load(file)["tables"]


def moons(number: int) -> tuple:
    """Takes a couple's number, from 0. Gives the Moons of bride and groom."""
    return moon_of(COUPLES[number].bride), moon_of(COUPLES[number].groom)


def pyjhora_total(tables: dict, number: int) -> float:
    """Takes a couple's number. Gives the total of PyJHora's own tables."""
    match = match_moons(*moons(number))
    return sum(saved_points(tables[koota.id], match) for koota in match.kootas)


def degrees_to_a_border(person) -> float:
    """Gives how far the Moon of a person is from the next pada."""
    chart = calculate_chart(
        person.born, person.latitude, person.longitude, tz=person.zone
    )
    inside = chart.planets["Moon"].point.longitude % PADA
    return min(inside, PADA - inside)


def test_all_are_adults_and_the_places_differ():
    for couple in COUPLES:
        assert couple.bride.city != couple.groom.city
        for person in (couple.bride, couple.groom):
            age = age_on(person.born.date(), date(2026, 12, 25))
            assert age >= MINIMUM_AGE


def test_only_the_bride_from_london_stands_near_a_border():
    for number, couple in enumerate(COUPLES):
        assert degrees_to_a_border(couple.groom) > FAR
        near = degrees_to_a_border(couple.bride) < FAR
        assert near == (number == 3)
    assert degrees_to_a_border(COUPLES[3].bride) > 0.3


def test_the_first_couple_gives_one_total_everywhere(tables):
    assert set(three_totals(*moons(0))) == {"31.5"}
    assert pyjhora_total(tables, 0) == 31.5


def test_the_second_couple_has_a_nadi_dosha_that_is_set_aside(tables):
    match = match_moons(*moons(1))
    assert match.find("nadi").points == 0
    assert [rule.id for rule in match.set_aside] == ["N1"]
    # PyJHora gives the Tara points the other way round.
    assert match.total - pyjhora_total(tables, 1) == 3
    assert match.find("tara").points == 3


def test_the_third_couple_shows_who_was_taken_for_the_bride(tables):
    assert three_totals(*moons(2)) == ("25.5", "24.5", "23.5")
    assert pyjhora_total(tables, 2) == 24.5
    bride, groom = moons(2)
    assert three_totals(groom, bride)[:2] == ("23.5", "23.5")


def test_the_last_couple_needs_the_summer_time(tables):
    bride, groom = moons(3)
    wrong = moon_without_summer_time(COUPLES[3].bride)
    assert (bride.star_name, wrong.star_name) == ("Bharani", "Krittika")
    assert match_moons(bride, groom).total == 23.5
    assert set(three_totals(wrong, groom)[:2]) == {"10"}
    assert pyjhora_total(tables, 3) == 23.5


def test_the_free_score_counts_the_same():
    for couple in COUPLES:
        charts = [calculate_chart(
            person.born, person.latitude, person.longitude, tz=person.zone
        ) for person in (couple.bride, couple.groom)]
        assert match_charts(*charts, BRIDE).total == match_moons(
            moon_of(couple.bride), moon_of(couple.groom)
        ).total


def test_the_page_shows_every_couple_and_what_to_see(site):
    page = site.client.get(PAGE)
    text = unescape(page.get_data(as_text=True))
    assert page.status_code == 200
    for row in couple_rows():
        for words in (row["title"], row["should"], row["otherwise"]):
            assert words in text
        for person in row["people"]:
            assert f"{person['day']}, {person['time']}" in text
            assert person["star"] in text
    assert "24 August 1997, 6:30\u00a0AM, London" in text
    assert text.count("<strong>Here:</strong>") == 7
    check_wording(text)


def test_the_page_names_no_other_company(site):
    text = site.client.get(PAGE).get_data(as_text=True).lower()
    for name in ("astrotalk", "astrosage", "clickastro", "ganeshaspeaks",
                 "astroyogi", "drikpanchang"):
        assert name not in text


def test_other_pages_lead_to_it(site):
    for path in ("/guna-milan", "/guna-milan/meaning", "/free-tools",
                 "/sitemap.xml"):
        assert PAGE in site.client.get(path).get_data(as_text=True), path


def test_the_price_is_missing_while_nothing_is_sold(database):
    closed = Site(database, PAYMENT_MODE="", PAYMENTS=None)
    text = closed.client.get(PAGE).get_data(as_text=True)
    assert "₹" not in text
