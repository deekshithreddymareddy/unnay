"""The reports suit a grown-up of any age: a buyer of 78 is not told to win
over their parents, and no birth year that the form takes breaks a report."""

from datetime import datetime

import pytest

from book_checks import make_report
from vama import calculate_chart
from vama.reports import EVERY_REPORT

LOVE = next(kind for kind in EVERY_REPORT if kind.id == "love")
BIRTHS = (
    datetime(1905, 7, 7, 12, 0), datetime(1936, 5, 5, 5, 5),
    datetime(1948, 3, 19, 13, 15), datetime(1964, 8, 2, 4, 40),
)


def chart_of(birth):
    """Takes a local birth time in Hyderabad. Gives the chart."""
    return calculate_chart(birth, 17.385, 78.4867, tz="Asia/Kolkata")


@pytest.mark.parametrize("birth", BIRTHS, ids=lambda birth: str(birth.year))
def test_love_report_speaks_of_family_and_not_of_parents(birth):
    for number in range(3):
        text = str(make_report(LOVE, chart_of(birth), number).sections)
        for words in (
            "talk with parents", "worry of your parents",
            "surprise parents", "that your parents use",
            "the parent easiest",
        ):
            assert words not in text


@pytest.mark.parametrize("kind", EVERY_REPORT, ids=lambda kind: kind.id)
def test_a_very_old_birth_still_gives_a_whole_report(kind):
    report = make_report(kind, chart_of(BIRTHS[0]), 0)
    assert len(report.sections) > 10
