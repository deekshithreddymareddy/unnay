"""The times of a year in which many families hold no wedding, and Jupiter in
Leo on the pages and in the report of the wedding dates."""

from datetime import date, datetime, timedelta
from html import unescape
from zoneinfo import ZoneInfo

import pytest
from book_checks import NOW as REPORT_NOW
from book_checks import find_section
from made_up_charts import main_chart
from test_free_tools import Site, check_wording
from test_muhurta_report import occasion, report_for

from vama.muhurta import (
    BREAK_WEIGHTS, Place, in_chaturmas, read_day, season_spans,
)
from vama.reports import muhurta as report
from vama.waiting_times import (
    EARLY, LATER, Days, chaturmas, early_leo_times, extra_months, hidden_times,
    holashtak, leo_part, leo_times, next_extra_month, pitru_paksha,
)
from vama.wedding_year import wedding_days
from vama_web.leo_words import leo_year
from vama_web.waiting_page import KINDS, month_rows, waiting_rows
from vama_web.year_dates import months_of, open_wedding_dates

INDIA = ZoneInfo("Asia/Kolkata")
DELHI = Place(28.6358, 77.2245, "Asia/Kolkata")


def local(year: int, month: int, day: int) -> datetime:
    """Gives midnight in India."""
    return datetime(year, month, day, tzinfo=INDIA)


def texts(spans) -> list[tuple[str, str]]:
    """Gives the start and the end of each time, in Indian time."""
    return [
        tuple(f"{moment.astimezone(INDIA):%Y-%m-%d %H:%M}"
              for moment in (span.start, span.end))
        for span in spans
    ]


# --- The times, next to published ones ---------------------------------------

def test_hidden_planets_are_those_of_other_almanacs():
    """astromitra.com, combust planets 2027, read on 25 December 2026."""
    year = local(2027, 1, 1), local(2028, 1, 1)
    assert texts(hidden_times("Venus", *year)) == [
        ("2027-07-06 20:42", "2027-09-17 22:48"),
    ]
    assert texts(hidden_times("Jupiter", *year)) == [
        ("2027-08-16 19:42", "2027-09-15 03:12"),
    ]


def test_jupiter_in_leo_is_as_in_other_almanacs():
    """onlinejyotish.com on the Godavari Pushkaralu of 2027, read on 25
    December 2026: 31 October 2026 to 25 January 2027, 26 June (5:19 AM) to 26
    November 2027, 28 February to 24 July 2028, and the first part of Leo
    until 15 September 2027, 9:56 AM."""
    ahead = local(2026, 12, 1), local(2028, 12, 1)
    assert texts(leo_times(*ahead)) == [
        ("2026-10-31 12:02", "2027-01-25 01:31"),
        ("2027-06-26 05:19", "2027-11-26 18:44"),
        ("2028-02-28 19:17", "2028-07-24 15:36"),
    ]
    assert texts(early_leo_times(*ahead))[1] == (
        "2027-06-26 05:19", "2027-09-15 09:56"
    )


def test_the_times_of_the_moon_are_those_of_other_almanacs():
    """jagannathhora.com for 2027, and bhaktibharat.com for the beginning of
    Holashtak, read on 25 December 2026."""
    assert chaturmas(DELHI, 2027) == Days(
        date(2027, 7, 14), date(2027, 11, 10)
    )
    assert pitru_paksha(DELHI, 2027) == Days(
        date(2027, 9, 16), date(2027, 9, 29)
    )
    assert holashtak(DELHI, 2026) == Days(date(2026, 2, 24), date(2026, 3, 3))
    assert holashtak(DELHI, 2027).first == date(2027, 3, 16)


def test_extra_months_are_the_known_ones():
    found = extra_months(DELHI, date(2020, 1, 1), date(2030, 1, 1))
    assert [text[0][:10] for text in texts(found)] == [
        "2020-09-17", "2023-07-18", "2026-05-17", "2029-03-15",
    ]
    assert next_extra_month(DELHI, date(2026, 12, 25)) == found[-1]
    # A year with an extra month still has one Chaturmas, five months long.
    long = chaturmas(DELHI, 2023)
    assert timedelta(days=140) < long.last - long.first < timedelta(days=155)


@pytest.mark.parametrize("year", range(2026, 2036))
def test_the_times_come_every_year(year):
    long = chaturmas(DELHI, year)
    assert long.first.month in (6, 7) and long.last.month in (10, 11)
    for ancestors in (pitru_paksha(DELHI, year),):
        assert 12 <= (ancestors.last - ancestors.first).days <= 15
        assert ancestors.first > long.first and ancestors.last < long.last
    before = holashtak(DELHI, year)
    assert 5 <= (before.last - before.first).days <= 8


# --- Jupiter in Leo on a day -------------------------------------------------

def test_the_part_of_leo_on_a_day():
    assert leo_part(DELHI, date(2026, 12, 10)) == EARLY
    assert leo_part(DELHI, date(2027, 1, 24)) == EARLY
    assert leo_part(DELHI, date(2027, 1, 27)) == ""
    assert leo_part(DELHI, date(2027, 6, 27)) == EARLY
    assert leo_part(DELHI, date(2027, 11, 21)) == LATER
    # The Sun in Aries lifts the rule (Muhurta Chintamani 1.49).
    assert leo_part(DELHI, date(2028, 4, 20)) == ""
    assert leo_part(DELHI, date(2028, 5, 20)) == LATER


def test_the_mark_agrees_with_the_points_of_the_search():
    """muhurta.py takes 10 points from a wedding in early Leo."""
    for day in range(0, 400, 9):
        day = date(2026, 12, 1) + timedelta(days=day)
        if read_day(DELHI, day).jupiter_in_leo:
            assert leo_part(DELHI, day) == EARLY
        else:
            assert leo_part(DELHI, day) != EARLY


def test_the_words_of_a_year():
    assert leo_year(2025) is None and leo_year(2029) is None
    assert leo_year(2027) == {
        "times": "until 25 January and from 26 June to 26 November",
        "early": "until 25 January and from 26 June to 15 September",
        "free": "between 25 January and 26 June",
    }
    assert leo_year(2026)["free"] == "until 31 October"
    assert leo_year(2028)["early"] == ""


# --- The pages ---------------------------------------------------------------

@pytest.fixture
def site(database):
    """Gives the website with an empty database, on 25 December 2026."""
    return Site(database, NOW=lambda: datetime(2026, 12, 25, 9, tzinfo=INDIA))


def test_the_wedding_page_marks_its_dates(site):
    page = unescape(site.client.get("/wedding-dates/2027/delhi").text)
    assert "Jupiter in Leo: do weddings wait in 2027?" in page
    marked = [
        row["iso"] for month in months_of("wedding", DELHI, 2027)
        for row in month["rows"] if row["note"]
    ]
    for iso in marked:
        assert leo_part(DELHI, date.fromisoformat(iso)) != ""
    assert "2027-06-27" in marked and "2027-02-11" not in marked
    assert page.count('href="#jupiter-in-leo"') == len(marked)


def test_the_page_for_two_marks_them_as_well(site):
    page = site.client.get(
        "/wedding-dates/for-two?one=rohini-1&two=hasta-2&city=delhi"
    ).text
    rows = page.split('class="dates-list"')[1].split("</ul>")[0]
    if "Jupiter in" in rows:
        assert "Read when and why" in page


# --- The Muhurat Report ------------------------------------------------------

def test_the_report_explains_jupiter_in_leo_for_a_wedding_only():
    item = find_section(report_for("wedding"), "jupiter-in-leo")
    assert "1.49 to 1.51" in " ".join(item["facts"])
    assert "nobody has to wait" in " ".join(item["paragraphs"])
    with pytest.raises(AssertionError):
        find_section(report_for("business"), "jupiter-in-leo")


def test_the_best_date_names_jupiter_in_leo_and_a_way_out():
    facts = report.calculate(main_chart(), REPORT_NOW, occasion("wedding"))
    best = report.best_choice(facts).result.day.day
    lines = report.leo_answer(facts)
    assert bool(lines) == bool(leo_part(facts["search"].place, best))
    assert bool(report.leo_point(facts)) == bool(lines)


# --- The page of all waiting times -------------------------------------------

def test_the_page_lists_every_kind_with_its_dates(site):
    page = unescape(site.client.get("/chaturmas").text)
    check_wording(page)
    assert "14 July 2027 to 10 November 2027" in page
    assert "16 September 2027 to 29 September 2027" in page
    assert "16 March 2027 to 21 March 2027" in page
    assert "The next Adhik maas begins on 15 March 2029" in page
    for kind in KINDS.values():
        assert f'id="{kind.anchor}"' in page
    # Kharmas and Jupiter in Leo run on 25 December 2026.
    now = page.split("Running today:")[1].split("</p>")[0]
    assert "Dhanu Kharmas until 14 January 2027" in now
    assert "Simhastha Guru) until 25 January 2027" in now
    assert "Chaturmas" not in now


def test_no_wedding_date_lies_in_a_time_that_closes_it():
    """Holashtak and Jupiter in Leo are customs that we only mark."""
    rows = waiting_rows(DELHI, date(2027, 1, 1), date(2028, 12, 31))
    closed = [row for row in rows
              if row["anchor"] not in ("holashtak", "jupiter-in-leo")]
    assert len(closed) >= 12
    for year in (2027, 2028):
        for day in open_wedding_dates(DELHI, year):
            for row in closed:
                assert not row["day"] < day < row["last"], (day, row["name"])


def test_no_wedding_in_chaturmas_while_the_sun_is_still_in_gemini():
    """In 2028 and 2030 Chaturmas begins two weeks before the Sun leaves
    Gemini, and in 2031 it ends a week after the Sun enters Scorpio. Our list
    had 14 July 2028, which other almanacs do not have."""
    assert not in_chaturmas(3, 10) and in_chaturmas(3, 11)
    assert in_chaturmas(3, 26) and in_chaturmas(7, 10)
    assert not in_chaturmas(7, 11) and not in_chaturmas(2, 30)
    days = [found.day for found in wedding_days(DELHI, date(2028, 6, 25), 25)]
    assert days and max(days) == date(2028, 7, 1)
    spans = season_spans("wedding", DELHI, date(2031, 11, 10), 30)
    assert spans[0][0] == date(2031, 11, 24)


def test_every_rule_that_can_break_has_a_weight_and_words():
    """A new rule without them would stop the report of somebody whose
    dates are all compromises."""
    assert set(BREAK_WEIGHTS) == set(report.BREAK_SENTENCES)
    named_by_hand = {"star", "weekday", "tithi", "lagna", "combust",
                     "moon_place"}
    assert set(BREAK_WEIGHTS) - named_by_hand == set(report.BREAK_LINES)


def test_the_months_count_the_wedding_dates(site):
    rows = month_rows(DELHI, 2027, date(2026, 12, 25))
    assert len(rows) == 12
    assert sum(row["count"] for row in rows) == len(
        open_wedding_dates(DELHI, 2027)
    )
    assert all(row["count"] or row["why"] for row in rows)
    assert len(month_rows(DELHI, 2027, date(2027, 5, 3))) == 8


def test_another_city_and_a_wrong_one(site):
    page = site.client.get("/chaturmas?city=chennai").text
    assert "wedding dates in Chennai" in page
    assert "wedding dates in Delhi" in site.client.get(
        "/chaturmas?city=atlantis"
    ).text


def test_the_calendar_file_has_every_row(site):
    answer = site.client.get("/chaturmas.ics?city=pune")
    assert answer.mimetype == "text/calendar"
    rows = waiting_rows(DELHI, date(2026, 12, 25), date(2027, 12, 31))
    assert answer.text.count("BEGIN:VEVENT") == len(rows)
    assert "Pitru Paksha" in answer.text


@pytest.mark.parametrize("day", [
    datetime(2027, 3, 18, 9, tzinfo=INDIA),
    datetime(2027, 8, 20, 9, tzinfo=INDIA),
    datetime(2028, 11, 30, 9, tzinfo=INDIA),
    datetime(2029, 4, 1, 9, tzinfo=INDIA),
])
def test_the_page_works_on_other_days(database, day):
    answer = Site(database, NOW=lambda: day).client.get("/chaturmas")
    assert answer.status_code == 200
    page = unescape(answer.text)
    check_wording(page)
    if day.year == 2027:
        assert "Running today:" in page
