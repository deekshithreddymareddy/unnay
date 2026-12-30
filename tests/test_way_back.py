"""A planet that moves backwards over the edge of a sign "goes back into" it.

The month lists of the reports said "enters" for it, while the page of the
year and the transit pages said "goes back into" for the same day.
"""

from datetime import datetime, timezone

import pytest
from book_checks import NOW, make_report, random_charts

from vama import sky
from vama.reports import love, milan, places


@pytest.mark.parametrize("planet, day, words", [
    ("Saturn", (2027, 6, 3), "enters"),
    ("Saturn", (2027, 10, 20), "goes back into"),
    ("Jupiter", (2027, 1, 25), "goes back into"),
    ("Jupiter", (2027, 6, 26), "enters"),
    ("Mars", (2027, 3, 10), "goes back into"),
    ("Mercury", (2027, 2, 24), "goes back into"),
    ("Rahu", (2026, 12, 5), "enters"),  # it always moves backwards
])
def test_words_of_known_days(planet, day, words):
    moment = datetime(*day, 12, tzinfo=timezone.utc)
    assert sky.entry_words(planet, moment) == words


@pytest.mark.parametrize("report", [love, places, milan])
def test_the_month_lists_say_it(report):
    # The matching report lists only the days that touch a 7th house or its
    # lord, so more than one pair is needed.
    texts = ""
    for number, chart in enumerate(random_charts(3)):
        made = make_report(report.REPORT, chart, number, now=NOW)
        texts += str(made.sections)
    assert "goes back into Karka" in texts
    assert "Jupiter enters Karka" not in texts
