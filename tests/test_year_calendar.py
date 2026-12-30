"""The calendar file of the Year Ahead Report (exports/calendar_file.py)."""

import re
from datetime import date, datetime, timedelta, timezone

import pytest

from book_checks import make_report, random_charts
from test_web_shop import Shop, TestPayments
from vama.reports import find_report
from vama.reports.year import calculate
from vama_web.exports import year_calendar

NOW = datetime(2026, 12, 24, 8, tzinfo=timezone.utc)
YEAR = find_report("year")


def read_events(data: bytes) -> list[dict]:
    """Takes a calendar file. Gives its entries, {name: value}, after it
    checked the rules of the format for lines."""
    text = data.decode()
    assert text.endswith("\r\n") and "\n" not in text.replace("\r\n", "")
    assert all(len(line.encode()) <= 75 for line in text.split("\r\n"))
    events = []
    for line in text.replace("\r\n ", "").split("\r\n")[:-1]:
        name, value = line.split(":", 1)
        if line == "BEGIN:VEVENT":
            events.append({})
        elif events and name != "END":
            events[-1][name.split(";")[0]] = value
    return events


def test_the_calendar_says_what_the_report_says():
    for number, chart in enumerate(random_charts(30)):
        facts = calculate(chart, NOW)
        report = make_report(YEAR, chart, number, now=NOW)
        events = read_events(year_calendar(report, NOW))
        assert len(events) == 12 + len(facts["changes"]) + 1
        assert len({event["UID"] for event in events}) == len(events)
        days = [event["DTSTART"] for event in events]
        assert days == sorted(days)
        assert "20270101" in days and "20271201" in days
        told = " ".join(event["DESCRIPTION"] for event in events)
        for plan in facts["plans"]:
            assert plan["name"].replace(",", "\\,") in told
        for event in events:
            first, last = (
                datetime.strptime(event[name], "%Y%m%d").date()
                for name in ("DTSTART", "DTEND")
            )
            assert last - first == timedelta(days=1)
            assert date(2027, 1, 1) <= first <= date(2027, 12, 31)


def test_the_same_report_has_the_same_ids():
    chart = random_charts(1)[0]
    report = make_report(YEAR, chart, 0, now=NOW)
    later = NOW + timedelta(days=9)
    assert [event["UID"] for event in read_events(year_calendar(report, NOW))
            ] == [event["UID"]
                  for event in read_events(year_calendar(report, later))]


@pytest.fixture
def shop(database):
    """Gives the website with test payments."""
    return Shop(database, TestPayments())


def test_a_buyer_gets_the_file(shop):
    order = shop.order("year")
    assert shop.client.get(f"{order}/year.ics").status_code == 404
    shop.client.post(shop.start(order), data={"result": "paid"})
    shop.page(order)
    early = shop.client.get(f"{order}/year.ics")
    if early.status_code != 200:
        assert early.status_code == 303 and early.location == order
        shop.client.post(f"{order}/report")
    page = shop.client.get(order).text
    assert f'href="{order}/year.ics"' in page
    answer = shop.client.get(f"{order}/year.ics")
    assert answer.status_code == 200
    assert answer.mimetype == "text/calendar"
    assert "no-store" in answer.headers["Cache-Control"]
    assert "attachment" in answer.headers["Content-Disposition"]
    token = order.rsplit("/", 1)[1]
    assert token not in answer.text
    assert read_events(answer.data)


def test_other_orders_and_reports_have_none(shop):
    assert shop.client.get("/order/nobody/year.ics").status_code == 404
    order = shop.order("career")
    shop.client.post(shop.start(order), data={"result": "paid"})
    shop.page(order)
    shop.client.post(f"{order}/report")
    assert "year.ics" not in shop.client.get(order).text
    assert shop.client.get(f"{order}/year.ics").status_code == 303


def test_the_sample_has_one_too(shop):
    page = shop.client.get("/sample-report/year").text
    link = re.search(r'href="([^"]+\.ics)"', page).group(1)
    answer = shop.client.get(link)
    assert answer.status_code == 200 and len(read_events(answer.data)) > 12
    assert ".ics" not in shop.client.get("/sample-report/career").text
