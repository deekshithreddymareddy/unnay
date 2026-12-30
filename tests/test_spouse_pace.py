"""What slows and what helps a marriage, the look back in the Marriage Timing
Report, and the free page "Why is my marriage delayed?"."""

import random
from collections import Counter
from datetime import datetime, timedelta
from html import unescape

import pytest
from test_free_tools import BIRTH, CHILD, NOW, Site, check_wording
from test_future_spouse import charts, moved

from vama import calculate_chart
from vama.chart_rules import lord_of_house, planets_in_house
from vama.reports import find_report
from vama.reports.spouse_pace import (
    AT_LEAST, HELP, NUMBERS, SLOW, ahead_text, balance_text, common_text,
    help_signs, look_back_facts, look_back_section, no_look_back,
    no_look_back_section, pace_facts, pace_section, past_months, slow_signs,
)
from vama_web.marriage_delay import delay_answer

PAGE = "/marriage-delay"
PERSON = calculate_chart(
    datetime(1995, 6, 1, 14, 30), 17.38405, 78.45636, tz="Asia/Kolkata"
)


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


# --- The signs ---------------------------------------------------------------

def test_each_share_is_what_random_charts_give():
    """The page prints these numbers, so they are counted again here."""
    dice = random.Random(7)
    slow, helps, numbers = Counter(), Counter(), Counter()
    count = 3000
    for _ in range(count):
        born = datetime(1950, 1, 1) + timedelta(
            minutes=dice.randrange(58 * 365 * 1440)
        )
        chart = calculate_chart(
            born, dice.uniform(9, 31), dice.uniform(70, 92),
            tz="Asia/Kolkata",
        )
        found = slow_signs(chart)
        slow.update(found)
        helps.update(help_signs(chart))
        for number in range(1, len(found) + 1):
            numbers[number] += 1
    for signs, counted in ((SLOW, slow), (HELP, helps)):
        for key, words in signs.items():
            assert abs(100 * counted[key] / count - words[1]) < 3.5, key
    for number, share in AT_LEAST.items():
        assert abs(100 * numbers[number] / count - share) < 3.5, number


@pytest.mark.parametrize("chart", charts(40))
def test_the_signs_fit_the_chart(chart):
    slow, helps = slow_signs(chart), help_signs(chart)
    lord = lord_of_house(chart, 7)
    house = chart.planets[lord].house
    inside = planets_in_house(chart, 7)
    assert ("nodes" in slow) == bool({"Rahu", "Ketu"} & set(inside))
    assert ("lord_house" in slow) == (house in (6, 8, 12))
    assert not {"lord_house", "lord_open"} <= {*slow, *helps}
    if "Saturn" in inside:
        assert ("saturn" in slow) == (lord != "Saturn")
    if lord == "Saturn":
        assert "saturn" not in slow
    if lord == "Jupiter":
        assert "jupiter" not in helps
    if lord in inside:
        assert "lord_looks" in helps
    facts = pace_facts(chart)
    texts = [one["text"] for one in facts["slow"] + facts["helps"]]
    assert len(set(texts)) == len(slow) + len(helps)
    assert sum(row[2] for row in facts["rows"]) == len(texts)


def test_a_planet_near_the_sun_counts_as_weak():
    chart = charts(1)[0]
    sun = chart.planets["Sun"].point.longitude
    near = moved(chart, "Venus", (sun + 1) % 360)
    assert "venus" in slow_signs(near) or "lord_weak" in slow_signs(near)


def test_no_chart_is_called_unusual_without_reason():
    assert "only 23 have none" in common_text(0)
    assert "nothing unusual" in common_text(1)
    assert "38 have two or more" in common_text(2)
    assert "1 have four or more" in common_text(5)


def test_a_look_of_jupiter_is_named():
    slow = [{"key": "nodes"}]
    assert balance_text({"slow": slow, "helps": []}) == ""
    assert "Jupiter does that" in balance_text(
        {"slow": slow, "helps": [{"key": "jupiter"}]}
    )
    assert "Jupiter" not in balance_text(
        {"slow": slow, "helps": [{"key": "lord_open"}]}
    )


@pytest.mark.parametrize("chart", charts(20))
def test_the_section_names_each_sign_once(chart):
    facts = pace_facts(chart)
    item = pace_section(facts)
    text = " ".join(item["paragraphs"])
    for one in facts["slow"] + facts["helps"]:
        assert text.count(f"{one['text']}. ") == 1
    assert len(item["table"]["rows"]) == 10
    assert NUMBERS[len(facts["slow"])] in item["found"][0]
    assert "modern reading" in text


# --- The look back -----------------------------------------------------------

def test_the_months_behind_end_with_this_month():
    months = past_months(PERSON, NOW)
    assert len(months) == 84
    assert (months[-1].month.year, months[-1].month.month) == (
        NOW.year, NOW.month
    )
    first = find_report("spouse").calculate(PERSON, NOW)["first_month"]
    assert str(months[-1].month + 1) == first


def test_nothing_from_before_the_age_of_18_is_scored():
    young = calculate_chart(
        datetime(NOW.year - 22, 3, 10, 6, 0), 28.6, 77.2, tz="Asia/Kolkata"
    )
    first = past_months(young, NOW)[0].month
    assert (first.year, first.month) == (NOW.year - 4, 4)
    younger = calculate_chart(
        datetime(NOW.year - 20, 3, 10, 6, 0), 28.6, 77.2, tz="Asia/Kolkata"
    )
    assert look_back_facts(younger, NOW) is None
    assert look_back_section(None, {}) is None


def test_a_buyer_too_young_for_the_look_back_is_told_so():
    """The sales page promises "A test on your own past years". A buyer
    under 21 has fewer than 36 scored months behind them and got no such
    section, and no word on it (7 of 150 random charts, 30 December 2026).
    The report now says why, in the place of the test."""
    from book_checks import make_report

    kind = find_report("spouse")
    younger = calculate_chart(
        datetime(NOW.year - 20, 3, 10, 6, 0), 28.6, 77.2, tz="Asia/Kolkata"
    )
    assert no_look_back(younger, NOW) == "young"
    ids = {item["id"]: item for item in make_report(kind, younger).sections}
    assert "look_back" not in ids
    told = ids["look_back_none"]
    assert told["heading"] == "Look back: too early to test"
    assert "three years after the 18th birthday" in told["paragraphs"][0]
    older = calculate_chart(
        datetime(NOW.year - 30, 3, 10, 6, 0), 28.6, 77.2, tz="Asia/Kolkata"
    )
    assert no_look_back(older, NOW) == ""
    ids = [item["id"] for item in make_report(kind, older).sections]
    assert "look_back" in ids and "look_back_none" not in ids
    # Nothing is said where nothing is missing, or in an order from before.
    assert no_look_back_section("") is None
    even = no_look_back_section("even")
    assert "too even" in even["heading"]
    assert "within one point of each other" in even["paragraphs"][0]


@pytest.mark.parametrize("chart", charts(12))
def test_the_look_back_is_true(chart):
    facts = look_back_facts(chart, NOW)
    if facts is None:
        return
    months = [month.score for month in past_months(chart, NOW)]
    sums = [sum(months[at:at + 6]) / 6 for at in range(len(months) - 5)]
    best, second, least = facts["rows"]
    assert best["average"] == pytest.approx(max(sums))
    assert best["average"] >= second["average"] >= least["average"]
    main = find_report("spouse").calculate(chart, NOW)["main"]
    item = look_back_section(facts, main)
    assert [row[2] for row in item["table"]["rows"]].count("Next best") == 1
    assert best["dates"] in item["found"][0]


def test_the_past_is_never_a_missed_chance():
    dates = "May 2030 to October 2030"
    texts = [ahead_text(5.0, ahead, dates) for ahead in (7.0, 5.1, 3.0)]
    assert "more than any six months" in texts[0]
    assert "about as much" in texts[1]
    assert "Nothing is used up" in texts[2]
    for text in texts:
        assert "missed" not in text and "too late" not in text


# --- The page ----------------------------------------------------------------

def test_the_answer_leads_to_the_marriage_report(site):
    page = unescape(site.client.post(PAGE, data=BIRTH).text)
    check_wording(page)
    answer = delay_answer(PERSON, NOW)
    # One sign is explained, and the others are only in the report.
    first, *others = answer["slow"] + answer["helps"]
    assert first["text"] in page and first["means"] in page
    for one in others:
        assert one["text"] not in page
    main = find_report("spouse").calculate(PERSON, NOW)["main"]
    assert main["dates"] not in page  # the months are only in the report
    assert 'name="report" value="spouse"' in page
    assert 'name="answer" value="marriage_delay_answer"' in page
    assert site.chart_count() == 0


def test_the_form_says_late_is_not_never(site):
    page = unescape(site.client.get(PAGE).text)
    check_wording(page)
    assert "Late is not the same as never" in page
    for words in (*SLOW.values(), *HELP.values()):
        assert words[0] in page
    assert "remed" not in page.lower()


def test_children_and_bad_dates_get_the_form_again(site):
    for changes in (CHILD, {"day": "31", "month": "2"}):
        answer = site.client.post(PAGE, data=BIRTH | changes)
        assert answer.status_code == 400
        assert 'role="alert"' in answer.text
