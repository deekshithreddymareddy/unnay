"""What a free answer says about the paid report (vama_web/in_report.py)."""

import re
from html import unescape

import pytest
from test_free_tools import (
    BIRTH, NOW, PARTNER, Site, chart_of, check_wording,
)
from test_next_step import ANSWERS
from test_work_checks import charts

from vama.reports import find_report
from vama_web.in_report import LINES, MOST_LINES, lines_for, lines_of

BLOCK = re.compile(r'<section class="in-report".*?</section>', re.S)
FOR_ONE = [name for name in LINES if name != "milan"]
MONTH = re.compile(
    r"\b(January|February|March|April|May|June|July|August|September|October"
    r"|November|December) 20\d\d"
)


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


@pytest.mark.parametrize("report_id", FOR_ONE)
def test_the_lines_keep_the_months_for_the_report(report_id):
    """They read well for many charts, and none of them names a month."""
    for chart in charts(12):
        lines = lines_for(report_id, chart, NOW)
        assert 1 <= len(lines) <= MOST_LINES
        for line in lines:
            assert line.endswith((".", "?")) and "None" not in line
            assert "  " not in line and not MONTH.search(line), line
            assert not re.search(r"\b1 (yogas|cities|places|months)\b", line)


def test_the_numbers_are_those_of_the_report():
    for chart in charts(6):
        facts = find_report("spouse").calculate(chart, NOW)
        timing = facts["book"]["timing"]
        line = lines_of("spouse", facts)[0]
        best, usual = re.findall(r"\d+\.\d", line)
        assert best == f"{timing.best.average:.1f}"
        scores = [month.score for month in timing.months]
        assert usual == f"{sum(scores) / len(scores):.1f}"
        assert float(best) >= float(usual)
        facts = find_report("yogas").calculate(chart, NOW)
        text = " ".join(lines_of("yogas", facts))
        for number in (len(facts["yogas"]), len(facts["near"])):
            assert not number or f"{number} " in text


def test_the_lines_for_two_charts():
    facts = find_report("milan").calculate(
        chart_of(BIRTH), NOW, {"chart": chart_of(PARTNER), "buyer_is": "bride"}
    )
    lines = lines_of("milan", facts)
    assert f"{facts['timing'].best.average:.1f} of 10" in lines[0]
    assert not MONTH.search(" ".join(lines))


# The answers with the lines, and those whose report is about something else.
@pytest.mark.parametrize("path", [
    path for path in ANSWERS if path not in (
        "/rashi-nakshatra", "/mangal-dosha")
])
def test_each_offer_says_what_it_holds_for_the_chart(site, path):
    page = unescape(site.client.post(path, data=BIRTH).text)
    blocks = BLOCK.findall(page)
    assert len(blocks) == 1, path
    assert blocks[0].count("<li>") <= MOST_LINES
    assert page.index("Optional, paid") < page.index(blocks[0])
    assert not MONTH.search(blocks[0].replace("on 1 June 2027", ""))
    check_wording(page)


@pytest.mark.parametrize("path, words", [
    ("/future-spouse", "Marriage Timing Report, ₹499"),
    ("/love-or-arranged", "Love or Arranged Marriage Report, ₹299"),
    ("/numerology", "Numerology Report, ₹399"),
    ("/kundli-not-matching", "Kundli Matching Report, ₹599"),
])
def test_the_form_says_what_is_free_and_what_is_paid(site, path, words):
    page = unescape(site.client.get(path).text)
    free, paid = page.index("Free</span> You see"), page.index(
        f"Optional, paid:</strong> the {words}, adds")
    assert free < page.index('type="submit">', free) < paid


def test_nothing_is_offered_that_cannot_be_bought(database):
    closed = Site(database, PAYMENT_MODE="", PAYMENTS=None)
    page = closed.client.post("/future-spouse", data=BIRTH).text
    assert "in-report" not in page
    assert "Optional, paid" not in closed.client.get("/future-spouse").text
