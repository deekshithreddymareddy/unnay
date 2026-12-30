"""The dates of the shared WHEN chapter (vama/reports/book.py and
book_facts.py): the month of today, the score of today, the tips, and which
antardasha owns which month.

All months are months at the birth place, as everywhere in this project.
"""

from dataclasses import replace
from datetime import datetime, timezone

import pytest
from book_checks import NOW, random_charts

from vama import calculate_chart
from vama.reports import find_report, spouse, wealth
from vama.reports.book import (
    HOW_SCORED, NO_LORDS, next_section, window_tips, windows_section,
)
from vama.reports.marriage_months import HOW_MARRIAGE
from vama.reports.timing_words import WAIT_WORDS, wait_is_free, window_roles
from vama.spouse_timing import Month
from vama.topic_timing import Stretch, local_month, topic_timing

# 1 January 2027, 01:30 in India, but still 31 December 2026 in UTC.
INDIA_NEW_YEAR = datetime(2026, 12, 31, 20, tzinfo=timezone.utc)
# 1 January 2027 in UTC, but still 31 December 2026, 22:00 in New York.
NEW_YORK_OLD_YEAR = datetime(2027, 1, 1, 3, tzinfo=timezone.utc)


def hyderabad_chart():
    """Gives a made-up birth: 5 May 1990, 10:30 AM, Hyderabad."""
    return calculate_chart(
        datetime(1990, 5, 5, 10, 30), 17.38, 78.48, tz="Asia/Kolkata"
    )


def new_york_chart():
    """Gives a made-up birth: 5 May 1990, 10:30 AM, New York."""
    return calculate_chart(
        datetime(1990, 5, 5, 10, 30), 40.7, -74.0, tz="America/New_York"
    )


def stretch_from(month: Month) -> Stretch:
    """Takes a month. Gives a window of six months that begins in it."""
    return Stretch(month, month + 5, 0, 6, 5.0)


# --- The month of today ----------------------------------------------------

def test_the_month_of_today_is_that_of_the_birth_place():
    assert local_month(hyderabad_chart(), INDIA_NEW_YEAR) == Month(2027, 1)
    assert local_month(new_york_chart(), NEW_YORK_OLD_YEAR) == Month(2026, 12)


def test_topic_months_begin_with_this_month_at_the_birth_place():
    """In UTC the months would begin with December 2026 in Hyderabad, a
    month that is already over there, and with January 2027 in New York.
    """
    rules = wealth.TOPIC.rules
    india = topic_timing(hyderabad_chart(), INDIA_NEW_YEAR, rules)
    assert india.months[0].month == Month(2027, 1)
    for stretch in (india.best, india.second, india.careful):
        assert stretch.start - Month(2027, 1) >= 0, stretch.dates

    usa = topic_timing(new_york_chart(), NEW_YORK_OLD_YEAR, rules)
    assert usa.months[0].month == Month(2026, 12)


def test_today_has_the_score_of_this_month_at_the_birth_place():
    book = wealth.calculate(new_york_chart(), NEW_YORK_OLD_YEAR)["book"]
    assert book["today"] == Month(2026, 12)
    found = windows_section(book, HOW_SCORED)["found"]
    assert found[-1].startswith(
        "Today is 31 December 2026. December 2026 is "
    ), found[-1]


# --- Reports whose months begin with next month ----------------------------

def test_marriage_months_do_not_give_next_month_as_today():
    """The marriage months begin in January 2027. December 2026 has no score
    there, so the sentence does not pretend that January is today.
    """
    book = spouse.calculate(random_charts(1)[0], NOW)["book"]
    found = windows_section(book, HOW_MARRIAGE)["found"]
    assert found[-1] == (
        "Today is 8 December 2026. The months of this report begin with "
        "January 2027, an ordinary month for you."
    )


def test_a_window_of_next_month_is_not_open_already():
    """The third random chart has its best marriage window from January 2027.
    On 8 December 2026 that window is near, but not open.
    """
    book = spouse.calculate(random_charts(3)[2], NOW)["book"]
    assert book["timing"].best.start == Month(2027, 1)
    assert book["timing"].best.first == 0
    helps = windows_section(book, HOW_MARRIAGE)["helps"]
    assert helps[0] == (
        "Your strongest stretch opens in January 2027. Choose the one step "
        "that matters most and get it ready now."
    )


def first_tip(book: dict, start: Month, today: Month) -> str:
    """Gives the first tip of the WHEN chapter for a strongest stretch that
    begins in start, seen from today.
    """
    timing = replace(book["timing"], best=stretch_from(start))
    return window_tips({**book, "timing": timing, "today": today})[0]


def test_window_tips_compare_months():
    """Open, next month, within NEAR_MONTHS, and further away: the far tip
    never asks the reader to wait.
    """
    book = wealth.calculate(random_charts(1)[0], NOW)["book"]
    today = Month(2026, 12)
    open_now = "Your strongest stretch is open already."
    assert first_tip(book, Month(2026, 12), today).startswith(open_now)
    assert first_tip(book, Month(2026, 11), today).startswith(open_now)
    assert first_tip(book, Month(2027, 1), today).startswith(
        "Your strongest stretch opens in January 2027."
    )
    assert first_tip(book, Month(2027, 6), today).startswith(
        "Note June 2027, the first month of your strongest stretch"
    )
    far = first_tip(book, Month(2028, 9), today)
    assert "plan backwards" not in far
    # "Nothing here asks you to wait" only when it is true.
    timing = replace(book["timing"], best=stretch_from(Month(2028, 9)))
    if wait_is_free(timing, today):
        assert far.startswith(WAIT_WORDS), far
    else:
        assert WAIT_WORDS not in far, far


@pytest.mark.parametrize("report_id", ["wealth", "career", "yogas"])
def test_nothing_asks_to_wait_only_when_a_good_stretch_is_close(report_id):
    """Final check of round 2: "Nothing here asks you to wait" stood before
    "No calmer month falls in the next twelve months". On 30 random charts,
    each seen from many days, the far tip says it only when a good stretch
    opens within WAIT_FREE_MONTHS.
    """
    kind = find_report(report_id)
    said = kept_out = 0
    for chart in random_charts(30, seed=4242):
        book = kind.calculate(chart, NOW)["book"]
        for step in range(0, 24, 3):
            today = book["timing"].months[0].month + step
            # A strongest stretch 20 months ahead, so the far tip is used.
            timing = replace(book["timing"], best=stretch_from(today + 20))
            tip = window_tips({**book, "timing": timing, "today": today})[0]
            if wait_is_free(timing, today):
                assert tip.startswith(WAIT_WORDS), tip
                said += 1
            else:
                assert WAIT_WORDS not in tip, tip
                kept_out += 1
    assert said and kept_out


def test_the_year_ahead_only_takes_months_that_have_a_score():
    """In New York on 31 December the marriage months, counted in UTC, begin
    in February 2027. The year chapter used to look for January and fail.
    """
    book = spouse.calculate(new_york_chart(), NEW_YORK_OLD_YEAR)["book"]
    assert len(book["year"]) == 12
    for row in book["year"]:
        assert book["timing"].find(row["month"]) is not None, row["month"]


# --- The antardashas of the coming months -----------------------------------

def test_an_antardasha_that_has_ended_is_left_out():
    """Born 11 July 2005 (the 13th random chart). On 8 December 2026 the
    Moon within the Sun has ended (7 December), and Mars within the Sun runs.
    """
    book = wealth.calculate(random_charts(13)[12], NOW)["book"]
    rows = book["antardashas"]
    first = rows[0]
    assert (first["maha"], first["lord"]) == ("Sun", "Mars")
    assert first["start"] == "7 December 2026"
    assert first["runs_now"]
    for row in rows:
        assert (row["maha"], row["lord"]) != ("Sun", "Moon")
    running = []
    for row in rows:
        if row["runs_now"]:
            running.append(row)
    assert running == [first]

    changes = next_section(book)
    assert changes["when"][0] == (
        "The antardasha of Rahu begins on 14 April 2027."
    )
    for item in changes["cards"]:
        assert item["title"] != "Antardasha of the Moon"


def test_a_month_belongs_to_the_antardasha_of_its_15th():
    """Born in the second random chart, Saturn within Mercury ends on
    16 March 2028. The 15th of March is still Saturn's, so March scores for
    Saturn, and Ketu within Ketu begins with April.
    """
    book = wealth.calculate(random_charts(2)[1], NOW)["book"]
    months = book["timing"].months
    owners = {}
    for row in book["antardashas"]:
        owners[(row["maha"], row["lord"])] = row
    saturn = owners[("Mercury", "Saturn")]
    ketu = owners[("Ketu", "Ketu")]
    assert ketu["start"] == "16 March 2028"
    assert months[saturn["last"]].month == Month(2028, 3)
    assert months[ketu["first"]].month == Month(2028, 4)


@pytest.mark.parametrize("number", range(0, 40, 4))
def test_every_month_of_a_row_was_scored_for_that_row(number):
    chart = random_charts(40)[number]
    book = wealth.calculate(chart, NOW)["book"]
    months = book["timing"].months
    owned = []
    for row in book["antardashas"]:
        assert row["first"] <= row["last"]
        for place in range(row["first"], row["last"] + 1):
            maha, antar = chart.dasha.at(months[place].month.middle)
            assert (maha.lord, antar.lord) == (row["maha"], row["lord"])
            assert place not in owned
            owned.append(place)


# --- After the 120 years of dashas ------------------------------------------

def test_windows_after_the_120_year_cycle_read_well():
    """Born 1 January 1900 in Delhi: no antardasha runs in any window."""
    chart = calculate_chart(
        datetime(1900, 1, 1, 0, 5), 28.6139, 77.209, tz="Asia/Kolkata"
    )
    book = wealth.calculate(chart, NOW)["book"]
    assert book["antardashas"] == []
    paragraphs = windows_section(book, HOW_SCORED)["paragraphs"]
    roles = window_roles(book["timing"], book["topic"].names)
    assert len(roles) >= 2
    # After the rules, one paragraph for each window in the order of the
    # dates; what is said of the lead of the strongest one may follow it as
    # a paragraph of its own.
    assert tuple(paragraphs[:len(HOW_SCORED)]) == HOW_SCORED
    about = [
        text for text in paragraphs[len(HOW_SCORED):]
        if any(text.startswith(f"{role['name']}, ") for role in roles)
    ]
    assert len(about) == len(roles)
    for role, text in zip(roles, about):
        assert text.startswith(f"{role['name']}, "), text
        assert NO_LORDS[role["role"]] in text, text
    for text in paragraphs:
        assert "none" not in text
        assert "that of ." not in text


def test_a_month_card_names_the_antardasha_that_begins_that_day():
    """On the day an antardasha begins, the month card said only "a short
    period of the Sun (pratyantardasha) begins", although the same report
    calls that day the next change of antardasha (30 December 2026). The
    first short period of an antardasha is that of its own lord, so the line
    now names the longer period: in twelve of the paid reports."""
    from vama.reports import wealth as report
    from vama.reports.book import date_line, longer_period
    from vama.reports.book_facts import coming_pratyantars

    seen = set()
    for chart in random_charts(40, seed=3):
        # The facts: a short period that opens a longer one has its lord.
        starts = {}
        for maha in chart.dasha.mahadashas:
            starts[maha.start] = "mahadasha"
            for antar in maha.antardashas:
                starts.setdefault(antar.start, "antardasha")
        for part in coming_pratyantars(chart, NOW, 40)[1:]:
            item = {"planet": part["lord"], "antar": part["antar"],
                    "maha": part["maha"]}
            assert longer_period(item) == starts.get(part["start"], "")
        book = report.calculate(chart, NOW)["book"]
        for row in book["year"]:
            for day in row["dates"]:
                if day["kind"] != "dasha":
                    continue
                line = date_line(book, day)
                longer = longer_period(day)
                seen.add(longer)
                if longer:
                    assert f", the {longer} of " in line
                    assert "with a short period of its own first: " in line
                else:
                    assert ", a short period of " in line
                    assert "(pratyantardasha) begins: " in line
    assert {"", "antardasha"} <= seen
    # A day kept by an order from before this fact reads as it did.
    old = {"kind": "dasha", "date": "29 July", "planet": "Sun"}
    assert longer_period(old) == ""

