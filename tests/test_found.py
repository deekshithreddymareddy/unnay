"""The line about the visitor's own chart on each report card (found.py)."""

import re
from datetime import datetime, timezone

import pytest

from vama.reports import find_report, support
from vama.reports.places import OF_FIVE_SIGNS
from vama_web import create_app
from vama_web.found import (
    FROM_REPORTS, business_line, found_for, love_line,
)
from vama_web.saved_charts import chart_from_birth

NOW = datetime(2026, 12, 24, 8, 20, tzinfo=timezone.utc)
# Made-up births: years, places and hours that differ a lot.
BIRTHS = [
    {"local_time": moment, "latitude": latitude, "longitude": longitude,
     "tz": zone}
    for moment, latitude, longitude, zone in (
        ("1995-06-01T14:30:00", 17.38, 78.46, "Asia/Kolkata"),
        ("1950-01-20T04:10:00", 28.65, 77.23, "Asia/Kolkata"),
        ("2008-11-30T23:55:00", 51.5, -0.12, "Europe/London"),
        ("1988-03-09T09:00:00", -33.87, 151.2, "Australia/Sydney"),
    )
]


@pytest.mark.parametrize("birth", BIRTHS)
def test_the_ages_are_those_of_the_reports(birth):
    chart = chart_from_birth(birth)
    lines = found_for(birth, NOW).lines
    for report_id in ("spouse", "career", "wealth"):
        kind = find_report(report_id)
        facts = kind.calculate(chart, NOW)
        if report_id == "spouse":
            start = facts["main"]["start"]
        else:
            start = facts["book"]["timing"].best.start
        born = chart.local_time
        not_yet = (start.month, 1) < (born.month, born.day)
        age = start.year - born.year - not_yet
        assert re.search(rf"\b{age}\b", lines[report_id])


@pytest.mark.parametrize("birth", BIRTHS)
def test_no_line_gives_away_a_date(birth):
    lines = found_for(birth, NOW).lines
    assert set(lines) <= {*FROM_REPORTS, "milan", "places"}
    assert len(lines) >= 7
    for line in lines.values():
        assert not re.search(r"\b(19|20)\d\d\b", line)
        assert line.endswith(".")
        assert len(line) <= 120


def test_the_lines_stand_on_the_kundli_page_of_an_adult_only(database):
    app = create_app({
        "TESTING": True, "NOW": lambda: NOW, "ORDERS_DB": database,
        "PAYMENT_MODE": "test",
    })
    client = app.test_client()
    form = {"day": "1", "month": "6", "year": "1995", "hour": "2",
            "minute": "30", "ampm": "PM", "place": "1269843"}
    adult = client.post("/kundli", data=form, follow_redirects=True).text
    child = client.post(
        "/kundli", data=form | {"year": "2015"}, follow_redirects=True
    ).text
    assert adult.count('class="found"') >= 7
    assert 'id="questions"' in child and 'class="found"' not in child
    assert 'class="found"' not in client.get("/").text


@pytest.mark.parametrize("birth", BIRTHS)
def test_the_line_about_abroad_is_that_of_the_report(birth):
    chart = chart_from_birth(birth)
    facts = find_report("places").calculate(chart, NOW)
    line = found_for(birth, NOW).lines["places"]
    assert line.startswith(OF_FIVE_SIGNS[facts["abroad"]["count"]])


def test_the_kundli_page_does_not_test_the_birth_time_of_each_report(
    monkeypatch
):
    """That test is for the reports that are read. For the lines of the
    kundli page it doubled the work of each new kundli."""
    asked = []
    real = support.clock_facts
    monkeypatch.setattr(
        support, "clock_facts", lambda *args: asked.append(1) or real(*args)
    )
    birth = BIRTHS[0] | {"local_time": "1983-04-05T06:07:00"}
    found_for(birth, NOW)
    assert not asked
    chart = chart_from_birth(birth)
    facts = find_report("career").calculate(chart, NOW)
    first = support.clock_of(facts["book"])
    assert len(first["rows"]) == 5
    assert support.clock_of(facts["book"]) is first and len(asked) == 1



def test_a_side_without_a_rule_is_not_counted_as_0_rules():
    """One chart in twelve read "0 rules for your own choice and 3 rules
    for family involvement"."""
    def rows(*points):
        return [{"points": number} for number in points]

    love = {"love_rows": rows(0, 0), "family_rows": rows(2, 1, 0, 3)}
    assert love_line(love) == (
        "No rule for your own choice and 3 rules for family involvement."
    )
    love = {"love_rows": rows(1, 0), "family_rows": rows(0)}
    assert love_line(love) == (
        "1 rule for your own choice and no rule for family involvement."
    )
    work = {"business_rows": rows(0), "job_rows": rows(3, 2, 2)}
    assert business_line(work) == (
        "No rule for your own business and 3 rules for a job."
    )
    work = {"business_rows": rows(3, 1), "job_rows": rows(0, 0)}
    assert business_line(work) == (
        "2 rules for your own business and no rule for a job."
    )
