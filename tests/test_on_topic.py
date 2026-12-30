"""The topic filter of the shared chapters (vama/reports/book.py).

The meaning tables are written for every reader. Each book keeps only the
sentences whose topic tags it names (Topic.keeps, PLAN 1.3), so a career book
does not talk about the bride and a marriage book does not talk about clients.
These tests make the shared chapters for a test topic with each set of keeps
on 10 random charts and check that:

- no table sentence carries a tag the book does not keep,
- no kept sentence leans on one that was left out ("This ...", "They ..."),
- every planet and house section still has text and something that helps,
- the D9 marriage reading stands only in marriage books,

and that all twelve books still pass check_report with the keeps they have.
"""

import importlib
import re
from dataclasses import replace
from types import SimpleNamespace

import pytest
from book_checks import (
    NOW, check_on_topic, check_report, details_for, make_report,
    random_charts,
)

from vama.meanings.nakshatras import NAKSHATRA_MEANINGS
from vama.meanings.sentence_tags import pick, split_sentences, tags_of
from vama.meanings.signs import SIGN_MEANINGS
from vama.reports import REPORTS
from vama.reports.book import (
    D9_STAYING, D9_WORDS, GENERAL_HELPS, POINTS_WORDS, leans_back,
    shared_chapters, star_and_d9,
)
from vama.reports.book_facts import book_facts
from vama.reports.topics.career import TOPIC as CAREER
from vama.reports.topics.karmic import make_topic
from vama.reports.topics.places import TOPIC as PLACES
from vama.reports.topics.spouse import TOPIC as SPOUSE
from vama.topic_timing import topic_timing

CHARTS = 10
ALL_TAGS = frozenset({"work", "money", "love", "home"})
# The keeps of PLAN 1.3, each with a topic of that kind of book: marriage
# books, work and money books, and books that keep general sentences only.
TEST_TOPICS = {
    "love and home": replace(
        SPOUSE, keeps=frozenset({"love", "home"}), marriage=True,
        areas={7: "marriage and partnership"},
    ),
    "work and money": replace(
        CAREER, keeps=frozenset({"work", "money"}), marriage=False,
    ),
    "general only": replace(PLACES, keeps=frozenset(), marriage=False),
}
POINTS_LINE = (
    r"On the old count of helpful points \(sarvashtakavarga\) your "
    r"\d+(st|nd|rd|th) house has \d+, where 28 is the average: [a-z]"
)


@pytest.fixture(scope="module")
def charts():
    """Gives the same 10 random charts of adults to every test."""
    return random_charts(CHARTS, seed=31)


def shared_sections(chart, topic) -> tuple[list[dict], list[dict], dict]:
    """Takes a chart and a topic. Gives the sections and drawings of the
    shared chapters, and the facts behind them.
    """
    timing = topic_timing(chart, NOW, topic.rules)
    facts = book_facts(chart, NOW, topic, timing)
    chapters, drawings = shared_chapters(facts)
    sections = []
    for part in chapters.values():
        sections.extend(part)
    return sections, drawings, facts


def as_report(name: str, sections: list[dict]) -> SimpleNamespace:
    """Takes sections. Gives them in the shape check_on_topic reads."""
    return SimpleNamespace(report_id=name, sections=sections)


def book_keeps(kind, number: int) -> frozenset:
    """Takes a report type and the number of its made-up answers. Gives the
    keeps of the topic its shared chapters use.
    """
    module = importlib.import_module(f"vama.reports.topics.{kind.id}")
    if hasattr(module, "TOPIC"):
        return frozenset(module.TOPIC.keeps)
    if kind.id == "muhurta":
        activity = details_for(kind, number)["activity"]
        return frozenset(module.TOPICS[activity].keeps)
    if kind.id == "karmic":
        return frozenset(make_topic(1, ("Sun",)).keeps)
    raise AssertionError(f"No topic found for {kind.id}")


@pytest.mark.parametrize("name", TEST_TOPICS)
def test_no_off_topic_sentence_and_every_section_keeps_text(charts, name):
    topic = TEST_TOPICS[name]
    for chart in charts:
        sections, _drawings, _facts = shared_sections(chart, topic)
        check_on_topic(as_report(name, sections), topic.keeps)
        for item in sections:
            if item["id"].startswith(("planet-", "house-", "lagna", "moon")):
                assert item["paragraphs"], (name, item["id"])
                assert all(item["paragraphs"]), (name, item["id"])
                assert item["helps"], (name, item["id"])
            if item["id"].startswith("house-"):
                # The topic's own sentence and the points line, at least.
                assert len(item["paragraphs"]) >= 2, (name, item["id"])
            for one_card in item["cards"]:
                assert one_card["paragraphs"], (name, item["id"])


def test_the_filter_takes_sentences_out(charts):
    """The general-only book prints fewer table sentences than a book that
    keeps every tag, so the filter really works on these charts.
    """
    every = replace(PLACES, keeps=ALL_TAGS)
    general = TEST_TOPICS["general only"]
    left_out = 0
    for chart in charts[:3]:
        full = shared_sections(chart, every)[0]
        kept = shared_sections(chart, general)[0]
        for wide, narrow in zip(full, kept):
            assert wide["id"] == narrow["id"]
            left_out += len(" ".join(wide["paragraphs"])) - len(
                " ".join(narrow["paragraphs"])
            )
    assert left_out > 0


def test_a_back_reference_never_leans_on_nothing():
    # Golden: the second sentence leans on the first, which is about money.
    text = "You earn well through your own shop. This takes patience."
    assert pick(text, frozenset()) == ""
    assert pick(text, {"work", "money"}) == text
    assert leans_back("This takes patience.")
    assert leans_back("They tend to stay.")
    assert not leans_back("Thistle grows here.")


def test_general_helps_lines_carry_no_tag():
    # The house line names the house of its own section, which may carry a
    # tag; the words around it must not.
    lines = [
        GENERAL_HELPS["lagna"], GENERAL_HELPS["moon"],
        GENERAL_HELPS["planet"].format(planet="the Sun"),
        GENERAL_HELPS["house"].format(area="self and body"),
    ]
    for line in lines:
        for sentence in split_sentences(line):
            assert not tags_of(sentence), sentence


def test_d9_reads_marriage_only_in_marriage_books(charts):
    chart = charts[0]
    for name, topic in TEST_TOPICS.items():
        sections, drawings, facts = shared_sections(chart, topic)
        d9 = next(item for item in sections if item["id"] == "d9")
        slope = next(drawing for drawing in drawings
                     if drawing["after"] == "d9")
        marriage_text = SIGN_MEANINGS[facts["d9_lagna"]].d9_lagna
        first = split_sentences(marriage_text)[0]
        printed = " ".join(d9["paragraphs"])
        if topic.marriage:
            assert first in printed, name
            assert D9_STAYING not in d9["heading"]
            assert slope["title"] == "From the birth chart to D9"
        else:
            assert first not in printed, name
            assert d9["heading"].startswith(f"Your D9 chart, {D9_STAYING}: ")
            assert slope["title"] == (
                f"From the birth chart to D9, {D9_STAYING}"
            )
            assert printed.startswith("The navamsa, or D9, divides")
        assert "need care to last" not in printed


def test_d9_and_points_words():
    assert D9_WORDS["neutral"] == (
        "a neutral sign, so it neither adds nor takes away, and the birth "
        "chart sets the tone"
    )
    assert POINTS_WORDS["strong"] == "Things tend to come more easily"
    for words in POINTS_WORDS.values():
        assert "push" not in words


def test_the_points_line_and_house_names(charts):
    topic = TEST_TOPICS["love and home"]
    for chart in charts[:3]:
        sections = shared_sections(chart, topic)[0]
        for item in sections:
            if not item["id"].startswith("house-"):
                continue
            assert re.match(POINTS_LINE, item["paragraphs"][-1]), (
                item["paragraphs"][-1]
            )
            if item["id"] == "house-7":
                assert item["heading"] == (
                    "Your 7th house: marriage and partnership"
                )
                assert item["paragraphs"][-1].endswith(
                    "in matters of marriage and partnership."
                )


def planet_of(chart, name: str) -> tuple[dict, dict]:
    """Takes a chart and a planet. Gives the facts of a work and money
    book and the planet as book_facts has it.
    """
    facts = shared_sections(chart, TEST_TOPICS["work and money"])[2]
    return facts, facts["all_planets"][name]


def test_star_sentence_names_the_lord_and_the_way(charts):
    facts, planet = planet_of(charts[0], "Mars")
    star = NAKSHATRA_MEANINGS[planet["star"]]
    text = star_and_d9(facts, planet)
    lord = planet["star_lord"]
    if lord in ("Sun", "Moon"):
        lord = f"the {lord}"
    assert text.startswith(
        f"Mars stands in {planet['star']}, whose lord is {lord}."
    )
    assert f"The star itself tends to work {star.way}." in text
    assert ", so its themes" not in text
    assert "In D9, Mars " in text


def test_the_life_lesson_book_leaves_the_star_of_the_nodes_out(charts):
    facts, rahu = planet_of(charts[1], "Rahu")
    life = dict(facts, topic=make_topic(1, ("Sun",)))
    assert life["topic"].name == "life lesson"
    assert star_and_d9(life, rahu).startswith("In D9, Rahu ")
    assert "stands in" in star_and_d9(facts, rahu).split("In D9")[0]
    mars = life["all_planets"]["Mars"]
    assert star_and_d9(life, mars).startswith("Mars stands in ")


@pytest.mark.parametrize("kind", REPORTS, ids=lambda r: r.id)
def test_every_book_passes_with_its_own_keeps(kind):
    for number, chart in enumerate(random_charts(3, seed=47)):
        report = make_report(kind, chart, number)
        check_report(report)
        check_on_topic(report, book_keeps(kind, number))
