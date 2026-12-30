"""The Darakaraka and the free page "What will my future spouse be like?"."""

import re
from dataclasses import replace
from datetime import datetime, timedelta
from html import unescape

import pytest
from test_free_tools import BIRTH, CHILD, NOW, Site, check_wording

from vama import calculate_chart
from vama.karakas import find_atmakaraka, find_darakaraka
from vama.kala_sarpa import SEVEN_PLANETS
from vama.reports import find_report
from vama.reports.spouse import partner_ranking
from vama.reports.spouse_planet import (
    SPOUSE_PLANETS, notes, spouse_planet_facts, ties_text,
)
from vama_web.future_spouse import spouse_answer

PAGE = "/future-spouse"
# Words that a chart cannot know, or that would judge a person.
NEVER = re.compile(
    r"\b(fair|dark|tall|beautiful|handsome|rich|caste|religion|dowry|"
    r"divorce|widow|death|virgin|obedient)\b", re.I,
)


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


def charts(count):
    """Takes a number. Gives that many made-up charts from 1970 on."""
    found = []
    for number in range(count):
        found.append(calculate_chart(
            datetime(1970, 1, 3) + timedelta(hours=7919 * number),
            12.97, 77.59, tz="Asia/Kolkata",
        ))
    return found


# --- The rule ----------------------------------------------------------------

@pytest.mark.parametrize("chart", charts(12))
def test_the_darakaraka_has_gone_the_least_way(chart):
    found = find_darakaraka(chart)
    degrees = {
        name: chart.planets[name].point.longitude % 30
        for name in SEVEN_PLANETS
    }
    assert found.planet == min(degrees, key=degrees.get)
    assert found.ranking == find_atmakaraka(chart).ranking
    rahu = 30 - chart.planets["Rahu"].point.longitude % 30
    assert found.rahu_would_win == (rahu < min(degrees.values()))


def moved(chart, planet, longitude):
    """Gives the chart with one planet at another place."""
    planets = dict(chart.planets)
    point = replace(planets[planet].point, longitude=longitude)
    planets[planet] = replace(planets[planet], point=point)
    return replace(chart, planets=planets)


def test_a_moon_that_may_change_the_result_is_named():
    """At the end of a sign the Moon is about to start again at 0."""
    chart = moved(charts(1)[0], "Moon", 29.9)
    for name in SEVEN_PLANETS:
        if name != "Moon":
            chart = moved(chart, name, 12.0 + len(name) / 3)
    assert find_darakaraka(chart).moon_is_close
    assert find_darakaraka(moved(chart, "Moon", 0.1)).moon_is_close
    assert not find_darakaraka(moved(chart, "Moon", 20.0)).moon_is_close
    assert not find_darakaraka(moved(chart, "Moon", 5.0)).moon_is_close
    lowest = min(
        chart.planets[name].point.longitude for name in SEVEN_PLANETS
    )
    assert find_darakaraka(moved(chart, "Moon", lowest - .1)).moon_is_close


def test_two_planets_at_one_place_share_it():
    chart = moved(moved(charts(1)[0], "Sun", 0.001), "Mars", 60.001)
    assert set(find_darakaraka(chart).planets) == {"Sun", "Mars"}
    facts = spouse_planet_facts(chart)
    assert "share the place" in notes(facts)[0]


# --- The report --------------------------------------------------------------

@pytest.mark.parametrize("chart", charts(8))
def test_the_report_and_the_page_agree(chart):
    facts = find_report("spouse").calculate(chart, NOW)
    answer = spouse_answer(chart, NOW)
    first = partner_ranking(facts)[0]
    assert answer["words"].lower() == first["words"].lower()
    text = find_report("spouse").build_text(facts)
    part = next(one for one in text["sections"] if one["id"] == "darakaraka")
    planet = find_darakaraka(chart).planet
    assert part["heading"] == f"Your Darakaraka: {planet}"
    assert SPOUSE_PLANETS[planet][0] in " ".join(part["paragraphs"])
    assert planet in answer["planet"] and planet in answer["lines"][0]
    assert not part["rewrite"]


def test_the_two_schools_are_compared():
    texts = set()
    for chart in charts(60):
        facts = spouse_planet_facts(chart)
        text = ties_text(facts)
        texts.add(text.split(" ", 1)[1])
        assert ("lord of your 7th" in text or "rules your 7th house and"
                in text) == facts["rules_seventh"]
    assert len(texts) >= 3


def test_no_word_judges_a_person():
    for nature, tip in SPOUSE_PLANETS.values():
        found = NEVER.findall(f"{nature} {tip}")
        # "fair" may only mean just, as in "fair and encouraging".
        assert not found or "fair and encouraging" in nature


# --- The page ----------------------------------------------------------------

def test_the_answer_leads_to_the_marriage_report(site):
    page = unescape(site.client.post(PAGE, data=BIRTH).text)
    check_wording(page)
    chart = calculate_chart(
        datetime(1995, 6, 1, 14, 30), 17.38405, 78.45636, tz="Asia/Kolkata"
    )
    assert "Your Darakaraka is" in page
    assert find_darakaraka(chart).planet in page
    # What the Darakaraka says is only in the report.
    assert SPOUSE_PLANETS[find_darakaraka(chart).planet][0] not in page
    main = find_report("spouse").calculate(chart, NOW)["main"]
    assert main["dates"] not in page  # the months are only in the report
    assert 'name="report" value="spouse"' in page
    assert 'name="answer" value="future_spouse_answer"' in page
    assert site.chart_count() == 0


def test_a_child_or_a_wrong_form_gets_no_answer(site):
    answer = site.client.post(PAGE, data=CHILD)
    assert answer.status_code == 400 and 'class="window"' not in answer.text
    empty = site.client.post(PAGE, data={})
    assert empty.status_code == 400
    assert 'content="noindex"' in empty.text
    assert site.chart_count() == 0


def test_the_form_is_a_page_for_search_engines(site):
    page = site.client.get(PAGE).text
    check_wording(page)
    assert 'content="noindex"' not in page
    assert '"WebApplication"' in page
    assert f"{PAGE}</loc>" in site.client.get("/sitemap.xml").text
    for path in ("/free-tools", "/when-will-i-marry"):
        assert f'href="{PAGE}"' in site.client.get(path).text


def test_no_price_without_sales(database):
    without = Site(database, PAYMENT_MODE="off")
    assert "₹" not in without.client.post(PAGE, data=BIRTH).text
