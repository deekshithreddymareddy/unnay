"""The free checks "Job or business?" and "Which career suits me?"."""

import re
from datetime import datetime
from html import unescape

import pytest
from test_free_tools import BIRTH, CHILD, NOW, Site, check_wording

from vama import calculate_chart
from vama.reports import find_report
from vama.reports.business import find_flips
from vama.reports.career import MODERN_FIELDS
from vama_web.work_checks import business_facts, career_facts, changes_text

BUSINESS = "/job-or-business"
CAREER = "/which-career"
PAGES = (BUSINESS, CAREER)
OF_BIRTH = calculate_chart(
    datetime(1995, 6, 1, 14, 30), 17.38405, 78.45636, tz="Asia/Kolkata"
)


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


def made_chart(number):
    """Takes a number. Gives one made-up chart of 1970 to 2006."""
    return calculate_chart(
        datetime(
            1970 + number * 7 % 37, 1 + number * 5 % 12, 1 + number * 11 % 28,
            number * 13 % 24, number * 17 % 60,
        ),
        19.07, 72.88, tz="Asia/Kolkata",
    )


def charts(count):
    """Takes a number. Gives that many made-up charts."""
    return [made_chart(number) for number in range(count)]


# --- Job or business? --------------------------------------------------------

@pytest.mark.parametrize("chart", charts(10))
def test_the_lean_is_the_one_of_the_report(chart):
    report = find_report("business")
    facts = report.calculate(chart, NOW)
    text = report.build_text(facts)
    answer = business_facts(chart, NOW)
    for name in ("small", "big"):
        assert answer[name] == text["highlight"][name]
    told = " ".join(
        paragraph for part in text["sections"] if part["id"] == "reasons"
        for paragraph in part["paragraphs"]
    )
    if answer["reason"]:
        assert answer["reason"]["text"] in told
    assert answer["changes"] == changes_text(len(find_flips(facts)))


def test_the_changes_are_counted_in_words():
    assert "stays on this side" in changes_text(0)
    assert "changes once in" in changes_text(1)
    assert "changes twice in" in changes_text(2)
    assert "changes 5 times in" in changes_text(5)


def test_the_page_keeps_the_dates_of_a_change_for_the_report(site):
    page = unescape(site.client.post(BUSINESS, data=BIRTH).text)
    check_wording(page)
    facts = find_report("business").calculate(OF_BIRTH, NOW)
    for period in find_flips(facts)[1:]:
        assert period["from"] not in page
    # The percentage is only in the report too.
    article = re.search(r"<article.*?</article>", page, re.S).group()
    assert "%" not in article
    assert 'name="report" value="business"' in page
    assert 'name="answer" value="job_or_business_answer"' in page


# --- Which career suits me? --------------------------------------------------

@pytest.mark.parametrize("chart", charts(10))
def test_the_field_is_the_one_of_the_report(chart):
    facts = find_report("career").calculate(chart, NOW)
    answer = career_facts(chart, NOW)
    first = facts["fields"][0]["planet"]
    assert answer["field"]["planet"] == first
    assert answer["field"]["today"].lower() == MODERN_FIELDS[first].lower()


def test_the_page_keeps_the_months_for_the_report(site):
    page = unescape(site.client.post(CAREER, data=BIRTH).text)
    check_wording(page)
    assert re.search(r"half-year for work begins at age \d\d\.", page)
    highlight = find_report("career").build_text(
        find_report("career").calculate(OF_BIRTH, NOW))["highlight"]
    assert highlight["big"] not in page
    assert 'name="report" value="career"' in page


# --- Both pages --------------------------------------------------------------

@pytest.mark.parametrize("path", PAGES)
def test_a_child_or_a_wrong_form_gets_no_answer(site, path):
    for data in (CHILD, BIRTH | {"year": "1930"}):
        answer = site.client.post(path, data=data)
        assert answer.status_code == 400
        assert "This check is for ages 18 to 90." in answer.text
        assert 'class="window"' not in answer.text
    empty = site.client.post(path, data={})
    assert empty.status_code == 400
    assert 'content="noindex"' in empty.text
    assert site.client.post(path, data=BIRTH).status_code == 200
    assert site.chart_count() == 0


@pytest.mark.parametrize("path", PAGES)
def test_the_form_is_a_page_for_search_engines(site, path):
    page = site.client.get(path).text
    check_wording(page)
    assert 'content="noindex"' not in page and '"WebApplication"' in page
    assert f"{path}</loc>" in site.client.get("/sitemap.xml").text
    assert f'href="{path}"' in site.client.get("/free-tools").text


def test_no_price_without_sales(database):
    without = Site(database, PAYMENT_MODE="off")
    for path in PAGES:
        assert "₹" not in without.client.post(path, data=BIRTH).text
