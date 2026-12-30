"""The free checks "When will I get married?" and "Mangal dosha"."""

import re
from datetime import datetime, timezone
from html import unescape

import pytest
from test_free_tools import BIRTH, CHILD, NOW, Site, check_wording

from vama import calculate_chart
from vama.question_manglik import (
    CANCELLED, MILD, MILD_CANCELLED, NOT_MANGLIK, PRESENT, answer_manglik,
)
from vama.reports import find_report
from vama_web.found import age_in, found_for
from vama_web.quick_checks import marriage_facts

MARRY = "/when-will-i-marry"
MARS = "/mangal-dosha"


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


def charts(count):
    """Takes a number. Gives that many made-up charts, 1970 to 2006."""
    found = []
    for number in range(count):
        found.append(calculate_chart(
            datetime(
                1970 + number * 7 % 37, 1 + number * 5 % 12,
                1 + number * 11 % 28, number * 13 % 24, number * 17 % 60,
            ),
            12.97, 77.59, tz="Asia/Kolkata",
        ))
    return found


# --- When will I get married? ------------------------------------------------

@pytest.mark.parametrize("chart", charts(12))
def test_the_age_is_the_one_of_the_report(chart):
    facts = marriage_facts(chart, NOW)
    report = find_report("spouse").calculate(chart, NOW)
    assert facts["age"] == age_in(chart, report["main"]["start"])
    assert f"when you are {facts['age']}." in facts["sentence"]
    assert len(facts["signs"]) == 4
    # Over six months at least as many signs as in the best of them.
    assert facts["count"] >= max(report["main"]["monthly_signals"])
    for sign in facts["signs"]:
        assert sign["counts"] or not sign["why"]


def test_only_planets_with_a_clear_link_are_named():
    """A stretch can hold two sub-periods, and one of them without a link:
    here Mercury, which left the reason "Mercury ." on the page."""
    chart = calculate_chart(
        datetime(1954, 11, 14, 10, 38), 13.7667, -4.8,
        tz="Africa/Bamako",
    )
    for made in [chart, *charts(60)]:
        for sign in marriage_facts(made, NOW)["signs"]:
            assert bool(sign["why"]) == sign["counts"], sign
            assert " ." not in sign["why"], sign


def test_the_page_keeps_the_months_for_the_report(site):
    page = unescape(site.client.post(MARRY, data=BIRTH).text)
    check_wording(page)
    age = re.search(r'class="dates">Age (\d+)<', page)[1]
    assert f"begins when you are {age}." in page
    birth = {"local_time": "1995-06-01T14:30:00", "latitude": 17.38405,
             "longitude": 78.45636, "tz": "Asia/Kolkata"}
    assert f"when you are {age}." in found_for(birth, NOW).lines["spouse"]
    main = find_report("spouse").calculate(calculate_chart(
        datetime(1995, 6, 1, 14, 30), 17.38405, 78.45636, tz="Asia/Kolkata"
    ), NOW)["main"]
    assert main["dates"] not in page
    assert "Marriage Timing Report" in page
    assert 'name="report" value="spouse"' in page
    assert site.chart_count() == 0


@pytest.mark.parametrize("path", [MARRY, MARS])
def test_a_child_or_a_wrong_form_gets_no_answer(site, path):
    answer = site.client.post(path, data=CHILD)
    assert answer.status_code == 400
    assert "This check is for" in answer.text
    assert 'class="window"' not in answer.text
    empty = site.client.post(path, data={})
    assert empty.status_code == 400
    assert 'content="noindex"' in empty.text
    assert site.chart_count() == 0


def test_nobody_over_90_gets_an_age(site):
    answer = site.client.post(MARRY, data=BIRTH | {"year": "1930"})
    assert answer.status_code == 400
    assert "This check is for ages 18 to 90." in answer.text
    assert site.client.post(
        MARS, data=BIRTH | {"year": "1930"}
    ).status_code == 200


# --- Mangal dosha ------------------------------------------------------------

def test_the_result_is_the_one_of_the_kundli_page(site):
    page = unescape(site.client.post(MARS, data=BIRTH).text)
    check_wording(page)
    token = site.client.post("/kundli", data=BIRTH).location
    kundli = unescape(site.client.get(token.split("#")[0]).text)
    result = re.search(r'class="result">([^<]+)<', page)[1]
    part = kundli.split('id="question-manglik"')[1]
    assert re.search(r'class="result">([^<]+)<', part)[1] == result
    assert "Kundli Matching Report" in page


def test_every_level_has_calm_words(site):
    """Finds a birth for each of the five levels."""
    wanted = {NOT_MANGLIK, MILD, MILD_CANCELLED, PRESENT, CANCELLED}
    for number, chart in enumerate(charts(60)):
        level = answer_manglik(chart)["level"]
        if level not in wanted:
            continue
        wanted.remove(level)
        born = chart.local_time
        page = site.client.post(MARS, data={
            "day": born.day, "month": born.month, "year": born.year,
            "hour": born.hour % 12 or 12, "minute": born.minute,
            "ampm": "PM" if born.hour >= 12 else "AM",
            "latitude": "12.97", "longitude": "77.59",
        }).text
        check_wording(page)
        assert level.split(",")[0] in unescape(page)
        assert ("no exception is needed" in page) == (level == NOT_MANGLIK)
    assert not wanted


# --- Both pages --------------------------------------------------------------

@pytest.mark.parametrize("path", [MARRY, MARS])
def test_the_form_is_a_page_for_search_engines(site, path):
    page = site.client.get(path).text
    check_wording(page)
    assert 'content="noindex"' not in page
    assert '"WebApplication"' in page
    assert f"{path}</loc>" in site.client.get("/sitemap.xml").text
    assert f'href="{path}"' in site.client.get("/free-tools").text


def test_no_price_without_sales(database):
    without = Site(database, PAYMENT_MODE="off")
    for path in (MARRY, MARS):
        assert "₹" not in without.client.post(path, data=BIRTH).text


def test_the_answer_holds_all_year_round(database):
    """The search starts next month, so the age never lies in the past."""
    for month in range(1, 13):
        now = datetime(2027, month, 28, 20, tzinfo=timezone.utc)
        for chart in charts(3):
            facts = marriage_facts(chart, now)
            born = chart.local_time
            assert facts["age"] >= now.year - born.year - 1
