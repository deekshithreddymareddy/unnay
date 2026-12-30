"""The free checks on the page of a finished order (after_report.py)."""

import re
from datetime import datetime, timezone
from html import unescape

import pytest
from test_web_shop import Shop

from vama.reports import EVERY_REPORT, find_report
from vama_web.after_report import AFTER, MATCH, MOST_STEPS, after_steps
from vama_web.file_cache import day_in_india
from vama_web.payments import TestPayments
from vama_web.star_tools import first_year


def next_box(page: str) -> str:
    """Takes a page. Gives its box with the free checks, or ""."""
    match = re.search(r'<section[^>]*id="next".*?</section>', page, re.S)
    return unescape(match[0]) if match else ""


@pytest.mark.parametrize("report_id", AFTER)
def test_every_report_leads_to_free_checks_that_open(database, report_id):
    shop = Shop(database, TestPayments())
    order = shop.order(report_id)
    assert not next_box(shop.page(order))
    shop.client.post(shop.start(order), data={"result": "paid"})
    shop.page(order)
    shop.client.post(f"{order}/report")
    box = next_box(shop.page(order))
    links = re.findall(r'href="([^"]+)"', box)
    assert len(links) == MOST_STEPS
    for link in links:
        page = shop.client.get(link)
        assert page.status_code == 200
    # Nothing is sold here, and the box says so by naming no price.
    assert "₹" not in box and find_report(report_id).title not in box


def test_the_year_of_a_check_is_the_year_in_india(database):
    shop = Shop(database, TestPayments())
    # 01:00 on 2 November in India is 19:30 on 1 November UTC. From
    # 2 November on, the dates most visitors look for are next year's.
    shop.now = datetime(2026, 11, 1, 19, 30, tzinfo=timezone.utc)
    assert first_year(day_in_india(shop.now)) == 2027
    order = shop.order("business")
    shop.client.post(shop.start(order), data={"result": "paid"})
    shop.page(order)
    shop.client.post(f"{order}/report")
    box = next_box(shop.page(order))
    assert "Shop opening dates 2027" in box
    assert "/2027" in box and "2026" not in box


def test_a_set_of_reports_gets_two_checks_and_no_match_it_already_has():
    steps = after_steps(["spouse", "milan", "love"])
    assert len(steps) == MOST_STEPS and MATCH not in steps
    assert MATCH in after_steps(["spouse"])
    assert MATCH in after_steps(["love", "spouse"])


def test_no_report_is_forgotten():
    assert set(AFTER) == {report.id for report in EVERY_REPORT}
