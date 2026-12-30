"""The seven questions of "Ask your chart" (vama_web/ask_chart.py)."""

import re
from datetime import datetime, timezone
from html import unescape

import pytest
from book_checks import random_charts
from test_free_tools import BIRTH, Site, check_wording

from vama.constants import SIGN_LORDS
from vama.reports import find_report
from vama_web.ask_chart import clearest, lord_place
from vama_web.found import found_for

NOW = datetime(2026, 12, 24, 9, 30, tzinfo=timezone.utc)
QUESTIONS = ("marriage", "love", "work", "business", "money", "year",
             "learning")


def birth_of(chart):
    """Takes a chart. Gives its birth details as the site saves them."""
    return {
        "local_time": chart.local_time.replace(tzinfo=None).isoformat(),
        "latitude": chart.latitude, "longitude": chart.longitude,
        "tz": "Asia/Kolkata",
    }


@pytest.fixture(scope="module")
def answered():
    """Gives 40 random charts with their answers."""
    return [
        (chart, found_for(birth_of(chart), NOW).answers)
        for chart in random_charts(40)
    ]


def test_every_chart_gets_all_seven_answers(answered):
    for _, answers in answered:
        assert tuple(item["id"] for item in answers) == QUESTIONS
        for item in answers:
            assert item["text"].endswith((".", "!"))
            assert "None" not in item["text"] + item["why"]
            assert ".." not in item["text"]
            assert find_report(item["report"]) is not None


def test_the_lords_are_those_of_the_chart(answered):
    for chart, answers in answered:
        for item, house in zip(answers[::2], (7, 10, 11)):
            sign = (chart.lagna.point.sign_index + house - 1) % 12
            lord, place = lord_place(chart, house)
            assert lord == SIGN_LORDS[sign]
            assert place == chart.planets[lord].house
            assert lord in item["why"]


def test_an_answer_never_gives_the_months_away(answered):
    """The dates are what the paid report adds."""
    for _, answers in answered:
        for item in answers:
            shown = item["text"] + item["number"] + item["why"]
            assert not re.search(r"\b20[2-9]\d\b", shown), shown


def test_a_medium_planet_is_no_clear_sign():
    rows = [
        {"reason": "Sun is strong; Saturn is weak", "points": 4},
        {"reason": "Mars aspects your 7th house", "points": 1},
    ]
    assert clearest(rows) is rows[1]
    assert clearest(rows[:1]) is None
    assert clearest([]) is None


def test_the_kundli_page_asks_and_links(database):
    site = Site(database)
    page = unescape(site.client.get(
        site.client.post("/kundli", data=BIRTH).location
    ).text)
    part = page.split('id="ask"')[1].split("</section>")[0]
    assert part.count("<details") == part.count("<summary>") == 7
    assert part.count('href="#report-') == 7
    for card in re.findall(r'href="#(report-\w+)"', part):
        assert f'id="{card}"' in page
    for link in re.findall(r'href="(/learn/[^"]+)"', part):
        assert site.client.get(link).status_code == 200
    check_wording(page)


def test_without_a_shop_the_answers_lead_to_the_samples(database):
    site = Site(database, PAYMENT_MODE="off")
    page = site.client.get(
        site.client.post("/kundli", data=BIRTH).location
    ).text
    part = page.split('id="ask"')[1].split("</section>")[0]
    assert part.count("/sample-report") == 7
    assert "₹" not in part


def test_a_child_is_not_asked_about_marriage(database):
    site = Site(database)
    kundli = site.client.post("/kundli", data=BIRTH | {"year": "2015"})
    assert 'id="ask"' not in site.client.get(kundli.location).text


@pytest.mark.parametrize("year, asked", [("1936", True), ("1935", False),
                                         ("1905", False)])
def test_a_very_old_birth_date_gets_no_ages(database, year, asked):
    """NOW is in December 2026, so 1936 is 90 years ago and 1935 is 91."""
    site = Site(database)
    kundli = site.client.post("/kundli", data=BIRTH | {"year": year}).location
    page = unescape(site.client.get(kundli).text)
    assert ('id="ask"' in page) == asked
    assert ("Your most favourable half-year begins" in page) == asked
    assert 'id="reports"' in page
