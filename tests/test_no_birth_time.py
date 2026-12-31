"""The free page "Kundli without birth time"."""

import re
from datetime import datetime, timezone
from html import unescape

import pytest
from test_free_tools import BIRTH, CHILD, Site, check_wording
from test_job_timing import people

from vama.constants import NAKSHATRAS, RASHIS
from vama.day_chart import read_day
from vama_web.birth_form import BirthForm
from vama_web.no_birth_time import (
    CHOICES, ONE_SIGN_A_DAY, ONE_SIGN_A_QUARTER, day_answer,
)

NOW = datetime(2026, 12, 25, tzinfo=timezone.utc)
PAGE = "/kundli-without-birth-time"
DAY = {name: value for name, value in BIRTH.items()
       if name not in ("hour", "minute", "ampm")}


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


def answer_for(chart, part="day"):
    """Gives the answer for the day of a chart."""
    form = BirthForm({})
    form.chart = chart
    return day_answer(form, part)


def test_the_shares_are_what_random_days_give():
    """The page prints these numbers, so they are counted again here."""
    charts = people(400, 71, NOW)
    for part, share in (("day", ONE_SIGN_A_DAY),
                        ("morning", ONE_SIGN_A_QUARTER)):
        found = sum(len(read_day(chart, part).signs) == 1
                    for chart in charts)
        assert abs(100 * found / len(charts) - share) < 6, part


def test_the_answer_names_what_holds_that_day():
    kinds = set()
    for chart in people(60, 72, NOW):
        day = read_day(chart)
        answer = answer_for(chart)
        assert [item["name"] for item in answer["rashis"]] == [
            RASHIS[span.value] for span in day.signs
        ]
        assert answer["stars"] == [
            NAKSHATRAS[span.value] for span in day.stars
        ]
        # The true Moon of the chart is one of the rows.
        moon = chart.planets["Moon"].point
        assert (moon.nakshatra, moon.pada, moon.rashi) in [
            (row["star"], row["pada"], row["rashi"]) for row in answer["rows"]
        ]
        assert answer["rows"][0]["hours"].startswith("Midnight to ")
        assert answer["rows"][-1]["hours"].endswith(" to midnight")
        assert answer["lagna_count"] >= 12
        kinds.add((len(day.signs), len(day.stars)))
        assert ("The rashi holds for the whole day" in answer["certain"]) == (
            len(day.signs) == 1 and len(day.stars) > 1
        )
    assert {(1, 2), (2, 2)} <= kinds


@pytest.mark.parametrize("part", [name for name, _words in CHOICES])
def test_the_page_for_each_part_of_the_day(site, part):
    page = unescape(site.client.post(PAGE, data=DAY | {"part": part}).text)
    check_wording(page)
    assert "What your birth date shows" in page and "None" not in page
    hours = re.findall(r'<th scope="row">([^<]+ to [^<]+)</th>', page)
    first = {"day": "Midnight", "night": "Midnight", "morning": "6:00\u00a0AM",
             "afternoon": "12:00\u00a0PM", "evening": "6:00\u00a0PM"}[part]
    assert hours[0].startswith(first)
    assert ("the whole day" in page) <= (part == "day")
    # Nothing is sold here, and nothing is saved.
    assert "/order" not in page and "₹" not in page
    assert site.chart_count() == 0


def test_the_form_asks_for_no_time(site):
    page = unescape(site.client.get(PAGE).text)
    check_wording(page)
    assert 'name="hour"' not in page and 'name="part"' in page
    assert "We do not sell a report without it." in page
    for share in (ONE_SIGN_A_DAY, ONE_SIGN_A_QUARTER):
        assert f"{share} of 100" in page


def test_every_birth_form_leads_here(site):
    """The link stands under the time on every form with a birth time."""
    for path in ("/", "/when-will-i-marry", "/guna-milan"):
        page = site.client.get(path).text
        assert f'<a href="{PAGE}">Not sure of the time?</a>' in page, path


def test_a_birth_of_today_and_of_a_child_is_fine(database):
    """Nothing is offered to buy, so there is no age limit."""
    site = Site(database, NOW=lambda: NOW)
    child = {name: value for name, value in CHILD.items() if name in DAY}
    assert site.client.post(PAGE, data=DAY | child).status_code == 200
    today = {"day": "25", "month": "12", "year": "2026"}
    answer = site.client.post(PAGE, data=DAY | today)
    assert answer.status_code == 200


def test_wrong_dates_and_parts(site):
    wrong = site.client.post(PAGE, data=DAY | {"day": "31", "month": "2"})
    assert wrong.status_code == 400 and 'role="alert"' in wrong.text
    kept = site.client.post(
        PAGE, data=DAY | {"day": "31", "month": "2", "part": "evening"}
    )
    assert '<option value="evening" selected>' in kept.text
    odd = site.client.post(PAGE, data=DAY | {"part": "<b>"})
    assert odd.status_code == 200 and "<b>" not in odd.text


def test_a_day_without_a_midnight(site):
    """In Beirut the clocks were moved from midnight to 1 AM."""
    beirut = {"day": "30", "month": "3", "year": "2003", "place": "",
              "place_text": "", "latitude": "33.89", "longitude": "35.50"}
    page = site.client.post(PAGE, data=DAY | beirut)
    assert page.status_code == 200
