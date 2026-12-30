"""The Pitra dosh check: its signs, their shares and the free page."""

import re
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from html import unescape
from random import Random

import pytest
from test_free_tools import BIRTH, CHILD, Site, check_wording

from vama import calculate_chart
from vama.chart_rules import lord_of_house
from vama.muhurta import Place
from vama.pitra import (
    AT_LEAST, NARROW_SHARE, SIGNS, SOFTER, common_text, found_signs,
    is_narrow, softer_signs,
)
from vama_web.pitra_page import day_words, next_pitru_paksha, pitra_answer

PAGE = "/pitra-dosh"
DELHI = Place(28.65195, 77.23149, "Asia/Kolkata")
PERSON = calculate_chart(
    datetime(1995, 6, 1, 14, 30), 17.38405, 78.45636, tz="Asia/Kolkata"
)
# Other sites threaten with these, and no page of ours does.
HARSH = re.compile(
    r"\bcurse|\bdead\b|\bdeath|illness|disease|\banger|\bangry|unhappy|"
    r"\bsin\b|\bsins\b|\bdebt|remed|gemstone|\bmust\b", re.I,
)


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


def people(count: int, seed: int) -> list:
    """Gives the charts of made-up people in India, born 1950 to 2007."""
    dice = Random(seed)
    result = []
    for _ in range(count):
        born = datetime(1950, 1, 1) + timedelta(
            minutes=dice.randrange(58 * 365 * 1440)
        )
        result.append(calculate_chart(
            born, dice.uniform(9, 31), dice.uniform(70, 92),
            tz="Asia/Kolkata",
        ))
    return result


# --- The signs ---------------------------------------------------------------

def test_each_share_is_what_random_charts_give():
    """The page prints these numbers, so they are counted again here."""
    charts = people(4000, 21)
    signs, softer, numbers = Counter(), Counter(), Counter()
    narrow = 0
    for chart in charts:
        found = found_signs(chart)
        signs.update(found)
        softer.update(softer_signs(chart))
        narrow += is_narrow(chart)
        for number in range(1, len(found) + 1):
            numbers[number] += 1
    for key, words in {**SIGNS, **SOFTER}.items():
        share = 100 * (signs[key] + softer[key]) / len(charts)
        assert abs(share - words[1]) < 3, key
    for number, share in AT_LEAST.items():
        assert abs(100 * numbers[number] / len(charts) - share) < 3, number
    assert abs(100 * narrow / len(charts) - NARROW_SHARE) < 1


def test_the_signs_fit_the_houses():
    for chart in people(300, 4):
        house = {name: spot.house for name, spot in chart.planets.items()}
        lord = lord_of_house(chart, 9)
        found = found_signs(chart)
        shadows = {house["Rahu"], house["Ketu"]}
        assert ("sun_shadow" in found) == (house["Sun"] in shadows)
        assert ("shadow_ninth" in found) == (9 in shadows)
        assert ("sun_saturn" in found) == (house["Sun"] == house["Saturn"])
        assert ("lord_house" in found) == (house[lord] in (6, 8, 12))
        assert ("saturn_ninth" in found) == (
            house["Saturn"] == 9 and lord != "Saturn"
        )
        if lord == "Sun":
            assert "lord_with" not in found  # counted once, for the Sun
        elif "lord_with" in found:
            beside = set(shadows)
            if lord != "Saturn":
                beside.add(house["Saturn"])
            assert house[lord] in beside
        assert is_narrow(chart) == (
            house["Sun"] == 9 and house["Sun"] in shadows
        )
        if is_narrow(chart):
            assert {"sun_shadow", "shadow_ninth"} <= set(found)


def test_no_count_sounds_like_a_warning():
    assert "none of them" in common_text(0)
    assert "usual result" in common_text(1)
    for number in range(len(SIGNS) + 1):
        assert not HARSH.search(common_text(number))
    for name, _, means in SIGNS.values():
        assert not HARSH.search(f"{name} {means}")


# --- The page ----------------------------------------------------------------

@pytest.mark.parametrize("now, first, last", [
    # The full Moon is on 26 September 2026, so the fortnight begins the day
    # after it and ends on Sarva Pitru Amavasya.
    (datetime(2026, 9, 1, tzinfo=timezone.utc), date(2026, 9, 27),
     date(2026, 10, 10)),
    (datetime(2026, 10, 10, 12, tzinfo=timezone.utc), date(2026, 9, 27),
     date(2026, 10, 10)),
])
def test_the_fortnight_that_runs_or_comes_next(now, first, last):
    days = next_pitru_paksha(DELHI, now)
    assert days == {"first": day_words(first), "last": day_words(last)}


def test_after_the_last_day_the_next_year_is_named():
    late = datetime(2026, 12, 25, tzinfo=timezone.utc)
    days = next_pitru_paksha(DELHI, late)
    assert days["first"].endswith("2027") and days["last"].endswith("2027")


def test_the_answer_leads_to_the_yogas_report(site):
    page = unescape(site.client.post(PAGE, data=BIRTH).text)
    check_wording(page)
    assert not HARSH.search(re.sub(r"<[^>]+>", " ", page))
    answer = pitra_answer(PERSON)
    for sign in answer["found"]:
        assert sign["name"] in page and sign["means"] in page
    assert answer["common"] in page and answer["ninth"]["text"] in page
    assert "do not need to buy a ritual" in page
    assert 'name="report" value="yogas"' in page
    assert 'name="answer" value="pitra_dosh_answer"' in page
    assert site.chart_count() == 0


def test_every_number_of_signs_reads_well(site):
    from flask import render_template

    from vama.reports import find_report

    seen = set()
    for chart in people(150, 6):
        answer = pitra_answer(chart)
        state = (answer["count"], answer["narrow"], bool(answer["softer"]))
        if state in seen:
            continue
        seen.add(state)
        with site.client.application.test_request_context(PAGE):
            page = unescape(render_template(
                "pitra_dosh_answer.html", answer=answer, narrow_share=1.5,
                first=dict.fromkeys(BIRTH, "1"), report=find_report("yogas"),
                fortnight={"first": "1 May 2027", "last": "2 May 2027"},
            ))
        check_wording(page)
        text = re.sub(r"<[^>]+>", " ", page)
        assert not HARSH.search(text)
        found = len(answer["found"])
        assert ("The signs in your chart" in page) == bool(found)
        assert page.count('<tr class="current">') == found
    assert len(seen) >= 6


def test_the_form_says_what_the_old_book_says(site):
    page = unescape(site.client.get(PAGE).text)
    check_wording(page)
    assert not HARSH.search(re.sub(r"<[^>]+>", " ", page))
    assert "chapter 83" in page and "You do not need to buy a ritual" in page
    for words in (*SIGNS.values(), *SOFTER.values()):
        assert words[0] in page


def test_children_and_bad_dates_get_the_form_again(site):
    for changes in (CHILD, {"day": "31", "month": "2"}):
        answer = site.client.post(PAGE, data=BIRTH | changes)
        assert answer.status_code == 400
        assert 'role="alert"' in answer.text
