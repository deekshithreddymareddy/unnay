"""A count that ends with one month says "month", not "months"."""

import re

import pytest

from book_checks import all_lines, make_report, random_charts
from vama.reports import find_report
from vama.reports.wealth import band_counts

WORDS = {"stronger": "stronger", "ordinary": "ordinary", "quieter": "quieter"}
ONE_MONTHS = re.compile(r"\b(?:1|one) (?:stronger|ordinary|quieter) months\b")


def test_a_year_that_ends_with_one_month():
    counts = {"stronger": 11, "ordinary": 1, "quieter": 0}
    assert band_counts(counts, WORDS) == "eleven stronger and one ordinary month"
    counts = {"stronger": 1, "ordinary": 11, "quieter": 0}
    assert band_counts(counts, WORDS) == "one stronger and eleven ordinary months"


@pytest.mark.parametrize("name", ["year", "wealth", "career"])
def test_no_report_says_one_months(name):
    for number, chart in enumerate(random_charts(8, seed=41)):
        report = make_report(find_report(name), chart, number)
        for line in all_lines(report):
            assert not ONE_MONTHS.search(line), line
