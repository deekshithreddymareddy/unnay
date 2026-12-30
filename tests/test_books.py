"""All paid reports as books: size, dates, no repeats, names and samples.

What one report must have is in book_checks.py. Here every report is made for
200 random charts, and its sample is printed as a PDF.
"""

import io
from datetime import date

import pytest
from book_checks import NOW, check_report, make_report, random_charts
from pypdf import PdfReader

from vama.reports import REPORTS, find_report
from vama.reports.base import (
    MAIN_PRICE, MATCHING_PRICE, MIDDLE_PRICE, MINIMUM_GRAPHICS, MINIMUM_PAGES,
    MINIMUM_WORDS, SHORT_PRICE, WORK_PRICE,
)
from vama_web.exports.report_file import report_pdf
from vama_web.samples import sample_chart, sample_partner, sample_report_for

CHARTS = 200
# How far the real sample PDF may be from the page count on the card.
PAGES_OFF = 4
# The plain names and prices that the owner chose on 9 December 2026.
NAMES = {
    "career": "Career Report (5 Years)",
    "spouse": "Marriage Timing Report",
    "milan": "Kundli Matching Report",
    "wealth": "Money and Wealth Report",
    "harmony": "Couple Compatibility Report",
    "love": "Love or Arranged Marriage Report",
    "business": "Business or Job Report",
    "karmic": "Rahu Ketu Report",
    "numerology": "Numerology Report",
    "yogas": "Kundli Yogas Report",
    "places": "Will I Settle Abroad? Report",
    "muhurta": "Muhurat Report (Good Dates)",
}
PRICES = {
    "spouse": 49900, "milan": 59900, "career": 69900, "wealth": 69900,
    "love": 29900, "harmony": 49900, "business": 39900, "yogas": 39900,
    "muhurta": 29900, "karmic": 29900, "numerology": 39900, "places": 49900,
}
each_report = pytest.mark.parametrize("kind", REPORTS, ids=lambda r: r.id)


@pytest.fixture(scope="module")
def charts():
    """Gives the same 200 random charts of adults to every test."""
    return random_charts(CHARTS)


def test_twelve_reports_with_their_plain_names():
    titles = {}
    for kind in REPORTS:
        titles[kind.id] = kind.title
    assert titles == NAMES
    assert list(titles) == list(NAMES)


def test_the_price_levels():
    assert (WORK_PRICE, MATCHING_PRICE, MAIN_PRICE) == (69900, 59900, 49900)
    assert (MIDDLE_PRICE, SHORT_PRICE) == (39900, 29900)
    prices = {}
    for kind in REPORTS:
        prices[kind.id] = kind.price
    assert prices == PRICES


@each_report
def test_every_report_says_plainly_what_it_is(kind):
    assert kind.price in (
        WORK_PRICE, MATCHING_PRICE, MAIN_PRICE, MIDDLE_PRICE, SHORT_PRICE)
    assert kind.title.endswith(")") or kind.title.endswith("Report")
    # A plain line that says what the report answers, without a full stop,
    # because the card adds one.
    assert kind.subtitle and not kind.subtitle.endswith(".")
    # The owner chose the question as the name of the report on life abroad.
    assert ("?" in kind.title) == (kind.id == "places")
    assert 3 <= len(kind.inside) <= 5
    assert kind.calculated
    assert find_report(kind.id) is kind


def test_minimum_sizes_are_those_that_were_asked_for():
    assert MINIMUM_WORDS == 5000
    assert MINIMUM_GRAPHICS == 12
    assert MINIMUM_PAGES == 30


@each_report
def test_200_random_charts(kind, charts):
    """Words, drawings, dates, "fits best with", and nothing said 3 times."""
    for number, chart in enumerate(charts):
        report = make_report(kind, chart, number)
        check_report(report)


@each_report
def test_the_sample_is_a_whole_book(kind):
    """The card names the pages and drawings, so they have to be true."""
    sample = sample_report_for(kind, NOW)
    check_report(sample)
    partner = None
    if kind.needs == "partner":
        partner = sample_partner()
    file = report_pdf(
        [sample], sample_chart(), "", date(2026, 12, 8), sample=True,
        partner=partner,
    )
    pages = len(PdfReader(io.BytesIO(file)).pages)
    assert pages >= MINIMUM_PAGES
    # The card gives a round number for an average chart: close is enough.
    assert abs(kind.pages - pages) <= PAGES_OFF, (kind.pages, pages)
    assert kind.graphics == sample.graphics_count >= MINIMUM_GRAPHICS
