"""The free page "When should I sit my exam?"."""

import re
from datetime import datetime, timezone
from html import unescape

import pytest
from test_free_tools import BIRTH, CHILD, NOW, Site, check_wording
from test_job_timing import MONTH_NAMES, PERSON, people

from vama.chart_rules import strength_total
from vama.reports import find_report
from vama.reports.career import NEXT_MONTHS
from vama_web.exam_timing import (
    EXAM_IN_ONE_YEAR, STUDY_IN_ONE_YEAR, WAYS_TO_STUDY, best_way, exam_answer,
    next_window, order_text, plan_of,
)
from vama_web.job_timing import half_year

PAGE = "/exam-timing"
PROMISES = re.compile(
    r"you will (get|find|clear|pass|crack)|guarantee|surely|100 ?%|remed|"
    r"\bfail|\bnever\b|\bpuja|gemstone|unlucky", re.I,
)


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


def test_the_shares_are_what_random_charts_give():
    """The page prints these numbers, so they are counted again here."""
    count = 400
    exam = study = 0
    for chart in people(count, 5, NOW):
        facts = find_report("career").calculate(chart, NOW)
        for plan_id in ("job", "study"):
            window = next_window(plan_of(facts, plan_id))
            soon = window is not None and window["first"] < NEXT_MONTHS
            exam += soon and plan_id == "job"
            study += soon and plan_id == "study"
    assert abs(100 * exam / count - EXAM_IN_ONE_YEAR) < 5
    assert abs(100 * study / count - STUDY_IN_ONE_YEAR) < 4


@pytest.mark.parametrize("now", [
    NOW, datetime(2027, 6, 30, 19, 0, tzinfo=timezone.utc),
    datetime(2028, 2, 29, 6, 0, tzinfo=timezone.utc),
])
def test_the_answer_agrees_with_the_report(now):
    for chart in people(40, now.month + 20, now):
        facts = find_report("career").calculate(chart, now)
        answer = exam_answer(chart, now)
        months = [row["month"] for row in facts["months"]]
        for side, plan_id in (("exam", "job"), ("study", "study")):
            plan = plan_of(facts, plan_id)
            part = answer[side]
            if plan["best"] is None:
                assert part is None
                continue
            window = plan["best"]
            if window["first"] >= NEXT_MONTHS and plan["near"]:
                window = plan["near"]
            assert part["half"] == half_year(months[window["first"]])
            assert part["open"] == (window["first"] == 0)
            best = half_year(months[plan["best"]["first"]])
            assert part["stronger"] in ("", best)
            assert (part["stronger"] == "") == (best == part["half"])
            assert ("in a sub-period" in part["reason"]) == bool(
                window["antar"]
            )
            assert "rests on ." not in part["reason"]
            assert "and on ." not in part["reason"]
            assert part["reason"].endswith(".")
            assert "daily work" not in part["reason"]


def test_the_order_of_the_two_windows():
    def text(exam, study):
        """Gives the sentence for two windows that open in these months."""
        return order_text(*(
            None if first is None else {"first": first, "open": first == 0}
            for first in (exam, study)
        ))

    assert "hand in hand" in text(0, 0)
    assert text(5, 0).startswith("The window for study opens first")
    assert text(5, 5).startswith("Both windows open at the same time")
    assert text(0, 5).startswith("The window for the exam opens first")
    assert text(None, 5) == text(5, None) == ""


def test_the_way_to_study_is_the_one_of_the_strongest_planet():
    """Of equal ones the page named the first and called it the strongest."""
    found = set()
    shared = 0
    for chart in people(60, 9, NOW):
        way = best_way(chart)
        points = {name: strength_total(chart, name) for name in WAYS_TO_STUDY}
        best = [name for name in points if points[name] == max(points.values())]
        found.update(best)
        shared += len(best) > 1
        assert way["texts"] == [WAYS_TO_STUDY[name][1] for name in best]
        assert ("is the strongest" in way["lead"]) == (len(best) == 1)
        for name in best:
            assert name in way["lead"]
    assert found == set(WAYS_TO_STUDY)
    assert shared > 2


# --- The page ----------------------------------------------------------------

def test_the_answer_leads_to_the_career_report(site):
    page = unescape(site.client.post(PAGE, data=BIRTH).text)
    check_wording(page)
    assert not PROMISES.search(page)
    answer = exam_answer(PERSON, NOW)
    assert answer["order"] in page and answer["way"]["texts"][0] in page
    for side in (answer["exam"], answer["study"]):
        assert side["reason"] in page
    # The months are only in the report.
    article = re.search(r"<article.*?</article>", page, re.S).group()
    for month in MONTH_NAMES:
        assert not re.search(rf"\b{month} 20\d\d", article), month
    assert 'name="report" value="career"' in page
    assert 'name="answer" value="exam_timing_answer"' in page
    assert site.chart_count() == 0


def test_the_form_tells_nobody_to_skip_an_exam(site):
    page = unescape(site.client.get(PAGE).text)
    check_wording(page)
    assert not PROMISES.search(page)
    assert "Sit it all the same." in page
    for share in (EXAM_IN_ONE_YEAR, STUDY_IN_ONE_YEAR):
        assert f"{share} of 100" in page


def test_a_chart_without_any_window_gets_calm_words(site, monkeypatch):
    calm = {
        "exam": None, "study": None, "order": "", "way": best_way(PERSON),
    }
    monkeypatch.setattr(
        "vama_web.exam_timing.exam_answer", lambda chart, now: calm
    )
    page = unescape(site.client.post(PAGE, data=BIRTH).text)
    check_wording(page)
    assert "no half-year stands out" in page and "None" not in page


def test_many_answers_read_well(site):
    """Every kind of answer, as the page shows it."""
    from flask import render_template

    kinds = set()
    for chart in people(60, 18, NOW):
        answer = exam_answer(chart, NOW)
        kinds.add(answer["order"])
        with site.client.application.test_request_context(PAGE):
            page = unescape(render_template(
                "exam_timing_answer.html", answer=answer, years="five",
                first=dict.fromkeys(("name", *BIRTH), "1"),
                report=find_report("career"), exam_share=EXAM_IN_ONE_YEAR,
            ))
        text = re.sub(r"<[^>]+>", " ", page)
        assert not PROMISES.search(text)
        assert "None" not in text and ".." not in text
        assert " ." not in re.sub(r"\s+\.", ".", text)
    assert len(kinds) >= 3


def test_children_and_bad_dates_get_the_form_again(site):
    for changes in (CHILD, {"day": "31", "month": "2"}):
        answer = site.client.post(PAGE, data=BIRTH | changes)
        assert answer.status_code == 400
        assert 'role="alert"' in answer.text
