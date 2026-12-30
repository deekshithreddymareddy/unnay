"""The annual chart (vama/varshphal.py) and the free page /varshphal."""

import re
from datetime import datetime, timedelta, timezone
from html import unescape

import pytest
from test_free_tools import BIRTH, CHILD, NOW, Site, check_wording

from vama import calculate_chart
from vama.constants import DASHA_SEQUENCE, SIGN_LORDS
from vama.reports import find_report
from vama.varshphal import (
    DECAN_ORDER, FULL_FROM, HADDA, LOWEST, MIDDLE_FROM, STAR_YEAR, Candidate,
    annual_chart, choose_ruler, decan_lord, five_parts, hadda_lord, ninth_lord,
    running_year, sees_lagna, strength, strength_class,
)

PAGE = "/varshphal"
RULERS_OF_YEARS = {
    "Sun", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Moon",
}
CAPRICORN = 270


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


def chart_number(number):
    """Takes a number. Gives a made-up birth chart from 1950 to 2006."""
    return calculate_chart(
        datetime(
            1950 + number * 7 % 57, 1 + number * 5 % 12,
            1 + number * 11 % 28, number * 13 % 24, number * 17 % 60,
        ),
        8 + number * 3 % 25, 70 + number * 5 % 20, tz="Asia/Kolkata",
    )


CHARTS = [chart_number(number) for number in range(16)]


# --- Strength ----------------------------------------------------------------

def test_the_tables_are_whole():
    five = {"Mars", "Mercury", "Jupiter", "Venus", "Saturn"}
    for row in HADDA:
        assert {planet for planet, _ in row} == five
        assert sum(degrees for _, degrees in row) == 30
    assert set(DECAN_ORDER) == set(LOWEST)


def test_strength_worked_out_by_hand():
    # Mars at 28 Capricorn: the sign of Saturn (neutral, 30 / 2), at its
    # highest point (20), in its own hadda (15), in the third of the Sun
    # (friend, 10 x 3/4), in the ninth part of Mercury (enemy, 5 / 4).
    longitude = CAPRICORN + 28
    parts = five_parts("Mars", longitude)
    assert hadda_lord(9, 28) == "Mars"
    assert decan_lord(9, 28) == "Sun"
    assert ninth_lord(longitude) == "Mercury"
    assert parts == pytest.approx({
        "sign": 15, "exaltation": 20, "hadda": 15, "decan": 7.5,
        "ninth": 1.25,
    })
    assert strength("Mars", longitude) == pytest.approx(58.75 / 4)


def test_no_planet_leaves_the_scale():
    for planet, lowest in LOWEST.items():
        assert five_parts(planet, lowest)["exaltation"] == 0
        assert five_parts(planet, (lowest + 180) % 360)["exaltation"] == 20
        for longitude in range(360):
            assert 0 < strength(planet, longitude + 0.5) <= 20


@pytest.mark.parametrize("points, word", [
    (0, "little"), (MIDDLE_FROM, "little"), (6.1, "middle"),
    (FULL_FROM, "middle"), (12.1, "full"), (20, "full"),
])
def test_words_for_the_strength(points, word):
    assert strength_class(points) == word


# --- Ruler of the year -------------------------------------------------------

def office(name, planet, points, sees=True):
    """Gives one candidate."""
    return Candidate(name, planet, points, sees)


def test_the_strongest_that_sees_the_lagna_rules():
    offices = (
        office("muntha", "Mars", 8), office("year_lagna", "Venus", 11),
        office("birth_lagna", "Saturn", 19, sees=False),
    )
    assert choose_ruler(offices).planet == "Venus"


def test_the_lord_of_the_muntha_rules_if_none_sees_the_lagna():
    offices = (
        office("muntha", "Mars", 3, sees=False),
        office("year_lagna", "Venus", 11, sees=False),
    )
    assert choose_ruler(offices).planet == "Mars"


def test_more_offices_settle_an_equal_strength():
    offices = (
        office("muntha", "Mars", 9), office("year_lagna", "Venus", 9),
        office("birth_lagna", "Venus", 9),
    )
    assert choose_ruler(offices).planet == "Venus"
    assert choose_ruler(offices[:2]).planet == "Mars"


@pytest.mark.parametrize("birth", CHARTS)
def test_one_year_of_life(birth):
    year = running_year(birth, NOW)
    assert year.start <= NOW < year.end
    assert year.end - year.start == pytest.approx(
        timedelta(days=STAR_YEAR), abs=timedelta(minutes=30)
    )
    sun, birth_sun = (
        chart.planets["Sun"].point.longitude for chart in (year.chart, birth)
    )
    assert abs((sun - birth_sun + 180) % 360 - 180) < 0.0005
    assert year.muntha_sign == (
        birth.lagna.point.sign_index + year.years) % 12
    assert year.muntha_house == year.years % 12 + 1
    # The horizon and the houses agree about day and night.
    if year.chart.planets["Sun"].house in (8, 9, 10, 11, 12):
        assert year.by_day
    if year.chart.planets["Sun"].house in (2, 3, 4, 5, 6):
        assert not year.by_day
    assert len(year.candidates) == 5
    assert year.ruler in RULERS_OF_YEARS
    for one in year.candidates:
        assert one.sees == (
            year.chart.planets[one.planet].house not in (2, 6, 8, 12))


@pytest.mark.parametrize("birth", CHARTS)
def test_years_follow_each_other(birth):
    now = running_year(birth, NOW)
    following = annual_chart(birth, NOW)
    assert abs(following.start - now.end) < timedelta(seconds=5)
    assert following.years == now.years + 1
    # One second before and after the return.
    second = timedelta(seconds=2)
    assert running_year(birth, now.end - second).years == now.years
    assert running_year(birth, now.end + second).years == now.years + 1


def test_the_moon_hands_the_office_on():
    seen = 0
    for number in range(80):
        year = annual_chart(chart_number(number), NOW)
        chosen = choose_ruler(year.candidates)
        if chosen.planet == "Moon":
            seen += 1
            sign = year.chart.planets["Moon"].point.sign_index
            assert year.ruler == SIGN_LORDS[sign]
            assert year.handed_on == (year.ruler != "Moon")
        else:
            assert year.ruler == chosen.planet and not year.handed_on
    assert seen


def test_a_planet_sees_the_lagna_by_the_count_of_signs():
    for birth in CHARTS:
        for planet in RULERS_OF_YEARS:
            house = birth.planets[planet].house
            assert sees_lagna(birth, planet) == (house not in (2, 6, 8, 12))


# --- Short periods -----------------------------------------------------------

@pytest.mark.parametrize("birth", CHARTS)
def test_short_periods_fill_the_year(birth):
    year = annual_chart(birth, NOW)
    periods = year.periods
    assert periods[0].start == year.start and periods[-1].end == year.end
    for one, after in zip(periods, periods[1:]):
        assert one.end == after.start and one.start < one.end
    order = [lord for lord, _ in DASHA_SEQUENCE]
    first = (order.index(birth.dasha.birth_lord) + year.years) % 9
    assert [one.lord for one in periods] == [
        order[(first + number) % 9] for number in range(10)]
    # The first and the last piece are one whole period together.
    share = (periods[0].end - periods[0].start
             + periods[-1].end - periods[-1].start) / (year.end - year.start)
    assert share == pytest.approx(dict(DASHA_SEQUENCE)[order[first]] / 120)


# --- The free page -----------------------------------------------------------

def test_the_page_agrees_with_the_report(site):
    page = unescape(site.client.post(PAGE, data=BIRTH).text)
    check_wording(page)
    birth = calculate_chart(
        datetime(1995, 6, 1, 14, 30), 17.38405, 78.45636, tz="Asia/Kolkata")
    facts = find_report("year").calculate(birth, NOW)["year_chart"]
    first, second = facts["main"], facts["other"]
    if not facts["main_first"]:
        first, second = second, first
    assert f'<p class="dates">{first["ruler"]}</p>' in page
    assert f"{second['start']}, " in page
    # The Muntha and the chart of the year are only in the report.
    assert not re.search(r"Muntha in your \w+ house", page)
    assert "of your year on " + second["start"] in page


def test_the_page_keeps_the_rest_for_the_report(site):
    page = unescape(site.client.post(PAGE, data=BIRTH).text)
    assert 'name="report" value="year"' in page
    assert "of 20 points" not in page and "Triplicity" not in page
    assert site.client.get("/owner/stats").status_code != 200


def test_the_page_asks_again(site):
    answer = site.client.post(PAGE, data=BIRTH | {"day": ""})
    assert answer.status_code == 400
    assert 'id="form-error"' in answer.text


def test_the_page_is_for_adults(site):
    answer = site.client.post(PAGE, data=BIRTH | CHILD)
    assert answer.status_code == 400
    assert "18 or older" in answer.text


def test_the_form_names_the_year_that_people_look_for(site):
    page = site.client.get(PAGE).text
    check_wording(unescape(page))
    assert re.search(r"<h1>Varshphal 20\d\d</h1>", page)


def test_other_pages_lead_here(site):
    for path in ("/rashifal", "/sade-sati/mesha"):
        page = site.client.get(path, follow_redirects=True).text
        assert f'href="{PAGE}"' in page


def test_the_form_uses_the_day_in_india(database):
    # 19:00 UTC on 1 November is already 2 November in India, and from then
    # on the next year is the one that people look for.
    late = datetime(2026, 11, 1, 19, 0, tzinfo=timezone.utc)
    page = Site(database, NOW=lambda: late).client.get(PAGE).text
    assert "<h1>Varshphal 2027</h1>" in page
