"""No wall of text in a report: the long paragraphs of the dates chapter.

The chapter on dates began with one paragraph of 100 to 200 words on how a
month is scored, and what the book says of the lead of the strongest stretch
stood at the end of a paragraph of up to 150 words. Both are now cut where
the subject changes. The words are the same.
"""

import pytest
from book_checks import find_section, make_report, random_charts

from vama.reports import EVERY_REPORT
from vama.reports import (
    book, business, career, harmony, karmic, marriage_months, milan, muhurta,
    places, wealth, yogas,
)
from vama.reports.book import LONGEST_JOINED, SHORTEST_OWN, in_paragraphs
from vama.reports.numerology import FIVE, FIVE_NOTE

CHARTS = random_charts(12, seed=61)
# The paragraphs that open the chapter on dates, in every book.
HOW = {
    "shared": book.HOW_SCORED, "marriage": marriage_months.HOW_MARRIAGE,
    "karmic": karmic.HOW_ACTIVE, "muhurta": muhurta.HOW_MONTHS,
    "places": places.HOW_TRAVEL, "yogas": yogas.HOW_SCORED,
    "no yogas": yogas.HOW_SCORED_WITHOUT, "business": business.HOW_SCORED,
    "wealth": wealth.HOW, "milan": milan.HOW_TOGETHER,
    "harmony": harmony.HOW_CALM,
}
# One step of the rules is at most this long, in words.
LONGEST_STEP = 80
# No paragraph of the chapter on dates is longer than this. The longest is
# one of Kundli Matching on a quiet window of two charts.
LONGEST_ON_DATES = 100
# The rules page of the Career Report: its longest paragraph.
LONGEST_RULE = 110


def words(text: str) -> int:
    """Takes a text. Gives its number of words."""
    return len(text.split())


def test_a_short_text_stays_one_paragraph():
    assert in_paragraphs("One.", "") == ["One."]
    assert in_paragraphs("One two.", "Three four.") == ["One two. Three four."]
    text = " ".join(["word"] * (LONGEST_JOINED - SHORTEST_OWN))
    more = " ".join(["more"] * SHORTEST_OWN)
    assert in_paragraphs(text, more) == [f"{text} {more}"]


def test_a_long_text_is_cut_where_the_rest_begins():
    text = " ".join(["word"] * LONGEST_JOINED)
    more = " ".join(["more"] * SHORTEST_OWN)
    assert in_paragraphs(text, more) == [text, more]
    # A few words stay with their text: "it" has its meaning there.
    few = " ".join(["more"] * (SHORTEST_OWN - 1))
    assert in_paragraphs(text, few) == [f"{text} {few}"]


@pytest.mark.parametrize("name", sorted(HOW))
def test_the_rules_of_the_months_come_step_by_step(name):
    steps = HOW[name]
    assert isinstance(steps, tuple) and len(steps) >= 2
    for step in steps:
        assert words(step) <= LONGEST_STEP, step
        assert step == step.strip() and step.endswith(".")


@pytest.mark.parametrize("kind", EVERY_REPORT, ids=lambda kind: kind.id)
def test_the_chapter_on_dates_has_no_long_paragraph(kind):
    steps = set()
    for group in HOW.values():
        steps.update(group)
    for number, chart in enumerate(CHARTS):
        report = make_report(kind, chart, number)
        paragraphs = find_section(report, "when")["paragraphs"]
        # It opens with the rules, each step a paragraph of its own.
        assert paragraphs[0] in steps and paragraphs[1] in steps
        for text in paragraphs:
            assert words(text) <= LONGEST_ON_DATES, text
        # An earlier stretch that scores almost as high is not said at the
        # end of a long paragraph.
        for text in paragraphs:
            if "comes first, so there is no need to wait" in text:
                assert words(text) <= LONGEST_STEP, text


def test_the_lead_of_the_strongest_stretch_has_both_forms():
    """With its window when both are short, and as a paragraph of its own."""
    kind = [kind for kind in EVERY_REPORT if kind.id == "career"][0]
    forms = set()
    for number, chart in enumerate(random_charts(30, seed=91)):
        report = make_report(kind, chart, number)
        for text in find_section(report, "when")["paragraphs"]:
            if text.startswith("Strongest stretch,"):
                forms.add("support stays close" in text)
            if text.startswith("From ") and "support stays close" in text:
                forms.add("own")
                assert words(text) >= SHORTEST_OWN
    assert forms == {True, False, "own"}


def test_the_rules_of_the_career_plans_are_four_paragraphs():
    rules = career.METHOD_TEXT
    first = [
        number for number, text in enumerate(rules)
        if text.startswith("Your plans, dated:")
    ]
    assert len(first) == 1
    plans = rules[first[0]:first[0] + 4]
    assert plans[1].startswith("A month gets 2")
    assert plans[2].startswith("A window is")
    assert plans[3].startswith("When the chosen window")
    for text in rules:
        assert words(text) <= LONGEST_RULE, text


def test_a_five_reads_the_verdict_on_the_name_first():
    kind = [kind for kind in EVERY_REPORT if kind.id == "numerology"][0]
    fives = 0
    for number, chart in enumerate(random_charts(60, seed=91)):
        report = make_report(kind, chart, number)
        paragraphs = find_section(report, "answer")["paragraphs"]
        for text in paragraphs:
            assert words(text) <= LONGEST_ON_DATES, text
        if f"Your main number is {FIVE}." not in paragraphs[0]:
            continue
        fives += 1
        assert paragraphs[1].startswith("Your name, ")
        assert FIVE_NOTE not in paragraphs[1]
        assert paragraphs[2].startswith(FIVE_NOTE)
        table = [
            place for place, text in enumerate(paragraphs)
            if text.endswith("does not choose a spelling for you.")
        ]
        assert table in ([2], [3])
    assert fives >= 3


def test_wealth_says_how_far_its_strongest_months_lead_by_itself():
    kind = [kind for kind in EVERY_REPORT if kind.id == "wealth"][0]
    own = 0
    for number, chart in enumerate(random_charts(30, seed=91)):
        report = make_report(kind, chart, number)
        paragraphs = find_section(report, "answer")["paragraphs"]
        for place, text in enumerate(paragraphs):
            assert words(text) <= LONGEST_STEP, text
            if text.startswith("Support stays close to this level"):
                own += 1
                assert paragraphs[place - 1].startswith(
                    "Your strongest six months for income are"
                )
    assert own >= 3
