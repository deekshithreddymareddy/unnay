"""The answer above the chart of a kundli page (vama_web/meeting.py)."""

import re
from datetime import datetime, timezone
from html import unescape

import pytest
from book_checks import random_charts
from test_ask_chart import birth_of
from test_free_tools import BIRTH, Site, check_wording

from vama.reports import find_report
from vama_web.find_love import love_answer
from vama_web.found import age_in, found_for
from vama_web.meeting import OLDEST_TO_ASK_FIRST

NOW = datetime(2026, 12, 24, 9, 30, tzinfo=timezone.utc)


def meet_part(page: str) -> str:
    """Takes a kundli page. Gives its answer above the chart, or ""."""
    if 'id="meet"' not in page:
        return ""
    return page.split('id="meet"')[1].split("</section>")[0]


def kundli_page(site: Site, **changes) -> str:
    """Makes a kundli. Gives its page."""
    made = site.client.post("/kundli", data=BIRTH | changes)
    return unescape(site.client.get(made.location).text)


def test_it_says_what_the_free_check_and_the_reports_say():
    seen = 0
    for chart in random_charts(40):
        meeting = found_for(birth_of(chart), NOW).meeting
        if meeting is None:
            continue
        seen += 1
        free = love_answer(chart, NOW)
        assert meeting["own"] == free["near"]["best"]
        assert meeting["family"] == free["family_near"]["best"]
        assert meeting["where"].lower() == ", or ".join(
            item["title"] for item in free["places"]).lower()
        facts = find_report("spouse").calculate(chart, NOW)
        age = age_in(chart, facts["main"]["start"])
        assert re.fullmatch(rf"Age (\d+ (or|to) )?{age}", meeting["ages"])
    assert seen >= 10


def test_it_stands_above_the_chart_and_names_no_month(database):
    site = Site(database)
    page = kundli_page(site)
    part = meet_part(page)
    assert "When may I meet my spouse?" in part
    assert page.index('id="meet"') < page.index('id="d1"')
    assert re.search(r"half of 202[67]", part)
    assert not re.search(
        r"January|February|March|April|June|July|August|September|October"
        r"|November|December", part)
    # The free answer has no price. The paid reports follow right below it,
    # marked as such, and begin with the one that goes on from this answer.
    assert "₹" not in part
    shelf = page.split('id="paid"')[1].split("</section>")[0]
    assert page.index('id="meet"') < page.index('id="paid"') < (
        page.index('id="d1"'))
    assert "Paid reports, ₹99 each" in shelf and "Optional." in shelf
    assert "In which months may I meet someone?" in shelf
    assert re.findall(r'name="report" value="(\w+)"', shelf) == [
        "love", "spouse", "career", "wealth"]
    assert 'href="#ask"' in part and 'id="ask"' in page
    check_wording(page)


def test_without_a_shop_it_leads_to_the_sample(database):
    part = meet_part(kundli_page(Site(database, PAYMENT_MODE="off")))
    assert "/sample-report/love" in part
    assert "₹" not in part


@pytest.mark.parametrize("year, shown", [
    (2015, False), (2000, True), (2026 - OLDEST_TO_ASK_FIRST, True),
    (2026 - OLDEST_TO_ASK_FIRST - 1, False),
])
def test_only_adults_up_to_an_age_read_it_first(database, year, shown):
    """NOW is in December 2026, after the birthday in June."""
    page = kundli_page(Site(database), year=str(year))
    assert bool(meet_part(page)) == shown


def test_the_first_page_begins_with_the_question_of_the_reel(database):
    """Only for the link of the reel. All others read the usual headline."""
    site = Site(database)
    question = "<h1>When will you meet your spouse?</h1>"
    asked = site.client.get("/?ask=spouse&ref=META-1").text
    assert question in asked and "Show my answer" in asked
    assert asked.index(question) < asked.index('name="day"') < asked.index("₹")
    # A search engine takes it for the first page.
    assert re.search(r'rel="canonical" href="[^"?]*/"', asked)
    for path in ("/", "/?ask=other"):
        usual = site.client.get(path).text
        assert question not in usual and "Show my kundli" in usual
    # A form with a mistake comes back with the same question.
    wrong = site.client.post("/kundli", data=BIRTH | {"ask": "spouse", "day": ""})
    assert wrong.status_code == 400 and question in wrong.text
    made = site.client.post("/kundli", data=BIRTH | {"ask": "spouse"})
    assert made.location.endswith("#meet")
    assert meet_part(unescape(site.client.get(made.location).text))
