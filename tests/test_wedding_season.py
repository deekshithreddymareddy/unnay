"""The block about weddings on the first page (vama_web/wedding_season.py)."""

import re
from datetime import date, datetime, timedelta, timezone
from html import unescape

import pytest
from test_free_tools import Site, check_wording

from vama_web import year_dates
from vama_web.places import default_index
from vama_web.star_tools import city_places
from vama_web.wedding_season import (
    DATES_SHOWN, DAYS_AHEAD, FEWEST, coming_dates, wedding_season,
)

TITLE = "A wedding in the family?"


@pytest.fixture(scope="module")
def delhi():
    """Gives Delhi, with the dates of 2027 to 2029 ready."""
    place = city_places(default_index())["delhi"]
    for year in (2027, 2028, 2029):
        year_dates.months_of("wedding", place, year)
    return place


def first_page(database, day: date) -> str:
    """Gives the first page as it is at noon of this day in India."""
    noon = datetime(day.year, day.month, day.day, 6, 30, tzinfo=timezone.utc)
    return unescape(Site(database, NOW=lambda: noon).client.get("/").text)


def test_the_dates_are_those_of_the_wedding_page(delhi):
    """Every day of two years: only listed dates that lie ahead, without
    those while Jupiter is in Leo."""
    listed = {}
    for year in (2027, 2028, 2029):
        for month in year_dates.months_of("wedding", delhi, year):
            for row in month["rows"]:
                listed[date.fromisoformat(row["iso"])] = row
    shown_days = 0
    for number in range(730):
        today = date(2027, 1, 1) + timedelta(days=number)
        rows = wedding_season(delhi, today)
        days = [date.fromisoformat(row["iso"]) for row in rows]
        assert days == sorted(days)
        assert not rows or FEWEST <= len(rows) <= DATES_SHOWN
        for day in days:
            assert today < day <= today + timedelta(days=DAYS_AHEAD)
            assert listed[day]["note"] == ""
        shown_days += bool(rows)
    assert 250 < shown_days < 600


@pytest.mark.parametrize("day, shown", [
    (date(2027, 1, 14), False), (date(2027, 1, 15), True),
    (date(2027, 2, 14), True), (date(2027, 5, 1), True),
    # Jupiter is in Leo from 26 June, and Chaturmas runs until November.
    (date(2027, 6, 24), False), (date(2027, 8, 15), False),
    (date(2027, 11, 15), False), (date(2027, 12, 24), False),
])
def test_when_the_first_page_has_the_block(database, delhi, day, shown):
    page = first_page(database, day)
    assert (f"{TITLE}</h2>" in page) == shown
    if shown:
        block = page.split('id="wedding-season-title"')[1]
        block = block.split("</section>")[0]
        links = re.findall(r'href="([^"]+)"', block)
        assert links[0] == f"/wedding-dates/{day.year}/delhi"
        assert "/wedding-dates/for-two" in links and "/guna-milan" in links
        check_wording(page)


def test_nobody_waits_for_dates_that_are_not_ready(monkeypatch, delhi):
    """The first page never works out a year by itself."""
    monkeypatch.setattr(year_dates, "kept_years", {})
    monkeypatch.setattr(year_dates, "wedding_year", None)
    assert coming_dates(delhi, date(2027, 2, 1)) == []


def test_the_last_weeks_of_a_year_look_into_the_next(delhi):
    rows = coming_dates(delhi, date(2027, 12, 1))
    assert {row["year"] for row in rows} <= {2027, 2028}
    assert any(row["year"] == 2028 for row in rows)
