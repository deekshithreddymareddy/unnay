"""The free page "When will I get a job?"."""

import random
import re
from datetime import datetime, timedelta, timezone
from html import unescape

import pytest
from test_free_tools import BIRTH, CHILD, NOW, Site, check_wording

from vama import calculate_chart
from vama.reports import find_report
from vama.reports.career import MONTHS, NEXT_MONTHS, YEARS
from vama.spouse_timing import Month
from vama_web.job_timing import (
    ANY_IN_ONE_YEAR, IN_FIVE, SUB_PERIOD_IN_FIVE_YEARS, SUB_PERIOD_IN_ONE_YEAR,
    half_year, job_answer, window_answer,
)

PAGE = "/when-will-i-get-a-job"
PERSON = calculate_chart(
    datetime(1995, 6, 1, 14, 30), 17.38405, 78.45636, tz="Asia/Kolkata"
)
PROMISES = re.compile(
    r"you will (get|find|clear|be hired)|guarantee|surely|100 ?%|remed|"
    r"\bfail|unemploy|\bnever\b", re.I,
)
MONTH_NAMES = (
    "January", "February", "March", "April", "May", "June", "July", "August",
    "September", "October", "November", "December",
)


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


def people(count: int, seed: int, now: datetime) -> list:
    """Gives the charts of made-up people from 19 to 60 in India."""
    dice = random.Random(seed)
    result = []
    for _ in range(count):
        born = datetime(now.year - 60, 1, 1) + timedelta(
            minutes=dice.randrange(41 * 365 * 1440)
        )
        result.append(calculate_chart(
            born, dice.uniform(9, 31), dice.uniform(70, 92),
            tz="Asia/Kolkata",
        ))
    return result


def job_plan(facts: dict) -> dict:
    """Gives the plan "A new job or role" of the Career Report."""
    return next(plan for plan in facts["plans"] if plan["id"] == "job")


def test_a_year_has_two_halves():
    assert half_year(Month(2027, 1)) == "first half of 2027"
    assert half_year(Month(2027, 6)) == "first half of 2027"
    assert half_year(Month(2027, 7)) == "second half of 2027"
    assert IN_FIVE == "five" and YEARS == 5


def test_the_shares_are_what_random_charts_give():
    """The page prints these numbers, so they are counted again here."""
    count = 400
    five = one = some = 0
    for chart in people(count, 3, NOW):
        plan = job_plan(find_report("career").calculate(chart, NOW))
        five += any(row["antar"] for row in plan["rows"])
        best = plan["best"]
        near = best if best and best["first"] < NEXT_MONTHS else plan["near"]
        one += bool(near and near["antar"])
        some += near is not None
    assert abs(100 * five / count - SUB_PERIOD_IN_FIVE_YEARS) < 7
    assert abs(100 * one / count - SUB_PERIOD_IN_ONE_YEAR) < 7
    assert abs(100 * some / count - ANY_IN_ONE_YEAR) < 5


@pytest.mark.parametrize("now", [
    NOW, datetime(2027, 6, 30, 19, 0, tzinfo=timezone.utc),
    datetime(2028, 2, 29, 6, 0, tzinfo=timezone.utc),
])
def test_the_answer_agrees_with_the_report(now):
    for chart in people(40, now.month, now):
        facts = find_report("career").calculate(chart, now)
        plan = job_plan(facts)
        answer = job_answer(chart, now)
        months = [row["month"] for row in facts["months"]]
        best = plan["best"]
        assert answer["best"]["half"] == half_year(months[best["first"]])
        assert answer["same"] == (best["first"] < NEXT_MONTHS)
        near = best if answer["same"] else plan["near"]
        assert (answer["near"] is None) == (near is None)
        if near:
            assert near["first"] < NEXT_MONTHS
            assert answer["near"]["open"] == (near["first"] == 0)
            text = answer["near_text"]
            strong = "A sub-period for work runs" in text
            assert strong == bool(near["antar"])
            assert "rests on ." not in text and text.endswith(".")
        rows = plan["rows"][best["first"]:best["last"] + 1]
        signs = answer["signs"]
        assert signs[0]["counts"] == all(row["antar"] for row in rows)
        assert signs[1]["counts"] == any(row["part"] for row in rows)
        assert answer["count"] == sum(sign["counts"] for sign in signs) >= 1
        for sign in signs:
            assert bool(sign["why"]) == sign["counts"]


def test_how_long_a_window_stays_open():
    months = [{"month": Month(2026, 12) + place}
              for place in range(MONTHS)]
    facts = {"months": months}

    def text(first, last, peak=None, runs_to=None):
        """Gives the sentences for a window from first to last."""
        window = {"first": first, "last": last, "peak": peak}
        if runs_to is not None:
            window["runs_to"] = runs_to
        return window_answer(facts, window)["text"]

    assert text(0, 1) == "It closes within the next three months."
    assert text(0, 9) == "It stays open into the second half of 2027."
    assert text(0, 9, (2, 4)) == (
        "It stays open into the second half of 2027. "
        "Its strongest part begins in the first half of 2027."
    )
    assert text(0, 9, (0, 2)) == (
        "It stays open into the second half of 2027. "
        "Its strongest part runs now."
    )
    assert text(2, 5) == ""
    assert text(2, 5, (3, 4)) == ""
    assert text(2, 8, (7, 8)) == (
        "It lasts into the second half of 2027. "
        "Its strongest part begins in the second half of 2027."
    )
    # A window of the next twelve months is cut off there, and it goes on.
    assert text(10, 11, None, 30) == "It lasts into the first half of 2029."
    assert text(40, 59) == (
        "It lasts to the end of the five years we looked at."
    )


def test_a_chart_without_any_window_gets_calm_words(site, monkeypatch):
    calm = {
        "near": None, "near_text": "", "best": None, "same": False,
        "signs": [], "count": 0,
        "tenth": job_answer(PERSON, NOW)["tenth"],
    }
    monkeypatch.setattr(
        "vama_web.job_timing.job_answer", lambda chart, now: calm
    )
    page = unescape(site.client.post(PAGE, data=BIRTH).text)
    check_wording(page)
    assert "No half-year stands out" in page
    assert "signs come together" not in page and "None " in page


# --- The page ----------------------------------------------------------------

def test_the_answer_leads_to_the_career_report(site):
    page = unescape(site.client.post(PAGE, data=BIRTH).text)
    check_wording(page)
    assert not PROMISES.search(page)
    answer = job_answer(PERSON, NOW)
    assert answer["best"]["half"] in page or "Open now" in page
    assert answer["tenth"]["text"] in page
    assert f"{answer['count']} of 3 signs come together" in page
    # The months are only in the report.
    article = re.search(r"<article.*?</article>", page, re.S).group()
    for month in MONTH_NAMES:
        assert not re.search(rf"\b{month} 20\d\d", article), month
    assert 'name="report" value="career"' in page
    assert 'name="answer" value="job_timing_answer"' in page
    assert site.chart_count() == 0


def test_the_form_tells_nobody_to_wait(site):
    page = unescape(site.client.get(PAGE).text)
    check_wording(page)
    assert not PROMISES.search(page)
    assert "Do not wait for a window" in page
    for share in (SUB_PERIOD_IN_FIVE_YEARS, SUB_PERIOD_IN_ONE_YEAR,
                  ANY_IN_ONE_YEAR):
        assert f"{share} of 100" in page


def test_many_answers_read_well(site):
    """Every kind of answer, as the page shows it."""
    from flask import render_template

    kinds = set()
    for chart in people(60, 8, NOW):
        answer = job_answer(chart, NOW)
        kinds.add((answer["same"], answer["near"] is None,
                   bool(answer["near"] and answer["near"]["open"])))
        with site.client.application.test_request_context(PAGE):
            page = unescape(render_template(
                "job_timing_answer.html", answer=answer, years="five",
                first=dict.fromkeys(
                    ("name", *BIRTH), "1"), report=find_report("career"),
                five_years=SUB_PERIOD_IN_FIVE_YEARS,
                any_window=ANY_IN_ONE_YEAR,
            ))
        text = re.sub(r"<[^>]+>", " ", page)
        assert not PROMISES.search(text)
        assert "None" not in text and ".." not in text
        assert " ." not in re.sub(r"\s+\.", ".", text)
    assert len(kinds) >= 4


def test_children_and_bad_dates_get_the_form_again(site):
    for changes in (CHILD, {"day": "31", "month": "2"}):
        answer = site.client.post(PAGE, data=BIRTH | changes)
        assert answer.status_code == 400
        assert 'role="alert"' in answer.text
