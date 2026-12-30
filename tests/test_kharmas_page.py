"""The free page about Kharmas, and what the date pages say about it."""

import re
from datetime import date, datetime, timezone
from html import unescape

import pytest

from vama_web.app import create_app
from vama_web.kharmas_words import running_until, year_text

IN_KHARMAS = datetime(2026, 12, 24, 6, tzinfo=timezone.utc)
IN_JUNE = datetime(2027, 6, 3, 6, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def client_at(tmp_path_factory):
    """Gives a function that makes a test browser at a moment."""
    def make(now: datetime):
        """Takes the time. Gives the browser."""
        folder = tmp_path_factory.mktemp("kharmas")
        return create_app({
            "ORDERS_DB": folder / "orders.db", "NOW": lambda: now,
        }).test_client()
    return make


def words(page: str) -> str:
    """Takes a page. Gives its text without the tags."""
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", page)).split())


def shown_days(page: str) -> list[date]:
    """Gives the dates of the list of good dates."""
    return [date.fromisoformat(day)
            for day in re.findall(r'<time datetime="([^"]+)"', page)]


def test_the_page_while_kharmas_runs(client_at):
    client = client_at(IN_KHARMAS)
    page = client.get("/kharmas").text
    text = words(page)
    assert "Kharmas ends on 14 January 2027, 9:10 PM" in text
    assert "It began on 16 December 2026, 10:25 AM" in text
    assert "Kharmas 2026-27" in text
    assert "The first good dates after Kharmas in Delhi" in text
    days = shown_days(page)
    assert len(days) == 5
    assert min(days) > date(2027, 1, 14)
    # Every date stands on the page that its line leads to.
    section = page[page.index('id="after-title"'):page.index('id="times-t')]
    for link, day in re.findall(
        r'<li><a href="([^"]+)">.*?<time datetime="([^"]+)"', section
    ):
        assert f'datetime="{day}"' in client.get(link).text, link


def test_the_page_between_two_kharmas(client_at):
    page = client_at(IN_JUNE).get("/kharmas?city=chennai").text
    text = words(page)
    assert "No Kharmas now" in text
    assert "begins on 16 December 2027, 4:38 PM" in text
    assert "The next good dates in Chennai" in text
    assert all(date(2027, 6, 3) < day < date(2027, 12, 16)
               for day in shown_days(page))
    # An unknown city leads to the first one.
    assert "in Delhi" in words(client_at(IN_JUNE).get("/kharmas?city=x").text)


def test_the_dates_go_on_in_the_next_year(client_at):
    """At the end of a year the next first choice can be in the new one."""
    app_dates = client_at(datetime(2027, 12, 14, 6, tzinfo=timezone.utc))
    days = shown_days(app_dates.get("/kharmas").text)
    assert len(days) == 5
    assert max(days) > date(2028, 1, 14)


def test_the_good_date_pages_mark_kharmas(client_at):
    client = client_at(IN_KHARMAS)
    page = client.get("/muhurat/shop-opening/2027/delhi").text
    assert (
        "Kharmas 2027: until 14 January, from 15 March to 14 April and from "
        "16 December. Many families"
    ) in words(page)
    folded = "".join(re.findall(r"<details.*?</details>", page, re.S))
    rows = re.findall(
        r'<li><time datetime="([^"]+)">.*?<small>(.*?)</small>', page
    )
    marked = {day for day, note in rows if "In Kharmas" in note}
    assert marked
    for day, _ in rows:
        inside = (
            day <= "2027-01-14" or "2027-03-15" <= day <= "2027-04-14"
            or day >= "2027-12-16"
        )
        assert (day in marked) == inside, day
        if inside:
            assert f'datetime="{day}"' in folded
    # A naming ceremony follows the birth, and no family waits for weeks.
    naming = client.get("/muhurat/naming-ceremony/2027/delhi").text
    assert "Kharmas 2027" not in naming and "In Kharmas" not in naming


def test_a_day_of_the_panchang_says_that_kharmas_runs(client_at):
    client = client_at(IN_KHARMAS)
    assert "Kharmas runs until 14 January" in words(
        client.get("/panchang/delhi/2026-12-24").text
    )
    assert "Kharmas runs" not in client.get("/panchang/delhi/2027-01-20").text


def test_words():
    assert year_text(2026) == (
        "until 14 January, from 15 March to 14 April and from 16 December"
    )
    morning = datetime(2027, 1, 14, 2, tzinfo=timezone.utc)
    evening = datetime(2027, 1, 14, 12, tzinfo=timezone.utc)
    assert running_until(morning, evening) == "14 January"
