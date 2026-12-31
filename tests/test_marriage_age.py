"""The line on the age for a marriage in India, for buyers under 21."""

from datetime import date, datetime

import pytest

from book_checks import NOW, section_texts
from vama import calculate_chart
from vama.reports import find_report
from vama.reports.base import birthday_of, create_report, marriage_age_lines
from vama.writer import SampleWriter

LAW = "In India the law lets a man marry from 21"
HYDERABAD = (17.385, 78.4867)
WEDDING = {
    "activity": "wedding", "latitude": HYDERABAD[0],
    "longitude": HYDERABAD[1], "zone": "Asia/Kolkata",
    "place": "Hyderabad, Telangana, India",
}


def chart_of(year: int):
    return calculate_chart(
        datetime(year, 11, 3, 9, 20), *HYDERABAD, tz="Asia/Kolkata"
    )


def words_of(name: str, year: int, details=None) -> str:
    report = create_report(
        find_report(name), chart_of(year), NOW, SampleWriter(), details
    )
    lines = []
    for item in report.sections:
        lines.extend(section_texts(item))
    return "\n".join(lines)


def test_the_line_ends_with_the_twenty_first_birthday():
    born = date(2008, 11, 3)
    assert LAW in marriage_age_lines(born, date(2029, 11, 2))[0]
    assert marriage_age_lines(born, date(2029, 11, 3)) == []


def test_a_birthday_on_29_february_is_on_1_march_in_other_years():
    assert birthday_of(date(2008, 2, 29), 21) == date(2029, 3, 1)
    assert birthday_of(date(2008, 2, 29), 20) == date(2028, 2, 29)


@pytest.mark.parametrize("name, details", [
    ("spouse", None),
    ("love", None),
    ("muhurta", WEDDING),
])
def test_only_buyers_under_21_read_the_line(name, details):
    assert words_of(name, 2008, details).count(LAW) == 1
    assert LAW not in words_of(name, 1995, details)


def pair(buyer_is: str, by: str = "couple") -> dict:
    return {
        "chart": chart_of(1999), "buyer_is": buyer_is,
        "answers": {"ordered_by": by},
    }


def test_kundli_matching_names_the_day_of_a_young_groom():
    text = words_of("milan", 2008, pair("groom"))
    assert (
        "You are 18 on the day of this report. In India the law lets a man "
        "marry from 21, here from 3 November 2029, and a woman from 18."
    ) in text
    family = words_of("milan", 2008, pair("groom", "family"))
    assert "The groom is 18 on the day of this report." in family


def test_a_young_bride_of_an_older_groom_needs_no_line():
    assert "the law lets a man" not in words_of("milan", 2008, pair("bride"))
