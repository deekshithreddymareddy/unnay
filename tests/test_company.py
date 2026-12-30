"""The shared parts of vama/reports/answers.py: what planets add to each
other, the plan in four steps and the questions people ask.
"""

from itertools import combinations

import pytest
from book_checks import (
    ADVICE, NOW, PROMISE_OR_FEAR, find_section, make_report, random_charts,
)

from vama.chart_rules import aspects_planet, same_sign
from vama.constants import PLANET_NAMES
from vama.meanings import company
from vama.meanings.sentence_tags import split_sentences, tags_of
from vama.reports import EVERY_REPORT, find_report
from vama.reports.answers import answer_begin, company_lines
from vama.reports.book_facts import book_facts
from vama.reports.checks import FORBIDDEN
from vama.reports.topics.career import TOPIC
from vama.reports.timing_words import bands, place_of, runs_of
from vama.reports.topics.questions import QUESTIONS, TALKS, talk_for_date
from vama.topic_timing import topic_timing

BANDS = {"stronger", "ordinary", "quieter"}


def company_texts() -> list[str]:
    """Gives every text of vama/meanings/company.py."""
    texts = [
        *company.PAIRS.values(), *company.RETROGRADE.values(),
        *company.COMBUST.values(),
    ]
    for table in (company.ON_PLANET, company.ON_HOUSE, company.LORD_STRENGTH):
        for wordings in table.values():
            texts.extend(wordings)
    return texts


def all_talks() -> list:
    """Gives the questions and steps of every report."""
    return [*TALKS.values(), talk_for_date("new home")]


def test_every_pair_of_planets_has_a_text():
    for first, second in combinations(PLANET_NAMES, 2):
        if {first, second} == {"Rahu", "Ketu"}:
            continue  # always opposite each other
        assert company.PAIRS[company.pair(first, second)]
    assert set(company.ON_PLANET) == set(PLANET_NAMES)
    assert set(company.ON_HOUSE) == set(PLANET_NAMES)


def test_the_texts_fit_every_book():
    """A sentence with a topic tag would be wrong in some of the books."""
    for text in company_texts():
        for sentence in split_sentences(text):
            assert not tags_of(sentence), sentence


def test_no_text_promises_frightens_or_gives_advice():
    texts = company_texts()
    for talk in all_talks():
        for question, closing in talk.questions.values():
            assert question.endswith("?")
            texts.extend([question, closing])
        for steps in talk.steps.values():
            texts.extend(steps)
    for text in texts:
        for pattern in (FORBIDDEN, ADVICE, PROMISE_OR_FEAR):
            assert not pattern.search(text), text
    assert len(texts) == len(set(texts))


def test_every_talk_is_complete():
    for talk in all_talks():
        assert set(talk.questions) <= set(QUESTIONS)
        if talk.steps:
            assert set(talk.steps) == BANDS
            for steps in talk.steps.values():
                assert len(set(steps)) == 4  # one for each quarter


def test_company_lines_name_only_planets_that_are_there():
    for chart in random_charts(12, seed=5):
        facts = book_facts(
            chart, NOW, TOPIC, topic_timing(chart, NOW, TOPIC.rules)
        )
        told = []
        for planet in facts["planets"]:
            name = planet["name"]
            for other in planet["companions"]:
                assert same_sign(chart, name, other)
            for other in planet["aspected_by"]:
                assert aspects_planet(chart, other, name)
            told.extend(company_lines(facts, planet))
        assert len(told) == len(set(told))  # each pair is told once


@pytest.mark.parametrize("kind", EVERY_REPORT, ids=lambda kind: kind.id)
def test_every_report_has_its_plan_and_its_questions(kind):
    report = make_report(kind, random_charts(1, seed=8)[0], 1)
    if kind.id != "year":  # it has quarters of its own
        assert len(find_section(report, "year-plan")["cards"]) == 4
    if kind.id == "milan":
        cards = find_section(report, "talks")["cards"]
        assert len(cards) == 4
        return
    cards = find_section(report, "questions")["cards"]
    # Where seven methods are asked about the dates, "How sure are these
    # dates?" is one of the questions.
    sure = any(item["id"] == "when-support" for item in report.sections)
    assert len(cards) == (3 if kind.id == "numerology" else 6 + sure)
    assert any("How sure" in card["title"] for card in cards) == sure


def test_a_single_stronger_month_is_named_before_the_next_run():
    """The first answer said "The next stronger time is July 2029" although
    the card of July 2027 calls that month stronger: a run has two months or
    more, and a single month was passed over."""
    seen = {"single": 0, "run": 0, "none": 0}
    for chart in random_charts(60, seed=29):
        facts = find_report("wealth").calculate(chart, NOW)["book"]
        timing = facts["timing"]
        all_bands = bands(timing)
        here = max(place_of(timing, facts["today"]), 0)
        text = answer_begin(facts)
        runs = [run for run in runs_of(all_bands, "stronger") if run[1] >= here]
        if runs and runs[0][0] <= here:
            assert "this run covers" in text
            continue
        end = runs[0][0] if runs else len(all_bands)
        singles = [
            place for place in range(here + 1, end)
            if all_bands[place] == "stronger"
        ]
        if not singles:
            seen["run" if runs else "none"] += 1
            assert "by itself" not in text
            continue
        seen["single"] += 1
        month = timing.months[singles[0]].month
        assert f"{month} is your next stronger month, by itself." in text
        if runs:
            assert "The next run of them is " in text
        else:
            assert "No longer run of stronger months follows" in text
    assert seen["single"] > 2 and seen["run"] > 10, seen
