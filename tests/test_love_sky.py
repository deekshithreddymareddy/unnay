"""The month cards of the marriage books say what a planet's change of house
means for meeting somebody, where they used to say "its work turns to".
"""

from datetime import datetime, timezone

import pytest
from test_reports import build_text, random_adult_charts

from vama.meanings.sentence_tags import fits
from vama.meanings.transits import PASSING, SLOW_PASSING
from vama.reports import book, find_report
from vama.reports.topics import love, numerology, spouse
from vama.reports.topics.love_sky import MARRIAGE_PASSING, SEVENTH

NOW = datetime(2026, 12, 7, tzinfo=timezone.utc)
FAST = ("Sun", "Mercury", "Venus", "Mars")
SLOW = ("Jupiter", "Saturn")
# The houses a planet aspects, counted from its own as the 1st (Brihat
# Parashara Hora Shastra, chapter 26).
ASPECTS = {"Jupiter": (5, 7, 9), "Saturn": (3, 7, 10)}


def facts_of(topic) -> dict:
    """Takes a topic. Gives the facts that book.passing_words reads."""
    return {"topic": topic, "areas": {}}


def card_lines(text: dict) -> list[str]:
    """Takes the text of a report. Gives every list line of its cards."""
    lines = []
    for section in text["sections"]:
        for card in section.get("cards") or []:
            for part in card.get("lists") or []:
                lines.extend(part["items"])
    return lines


def test_the_lines_read_on_after_a_colon():
    for planet, houses in MARRIAGE_PASSING.items():
        for house, words in houses.items():
            assert 1 <= house <= 12
            assert words[0].islower(), words
            assert not words.endswith("."), words
            assert len(words) <= 120, words
            assert " will " not in f" {words} ", words


@pytest.mark.parametrize("topic", [spouse.TOPIC, love.TOPIC])
def test_no_house_is_left_with_the_bare_line(topic):
    """Each fast planet has words of this book or shared words that fit
    it, and Jupiter and Saturn have a line for all twelve houses."""
    for planet in FAST:
        for house in range(1, 13):
            own = topic.passing.get(planet, {}).get(house)
            assert own or fits(PASSING[planet][house], topic.keeps)
    for planet in SLOW:
        assert sorted(topic.passing[planet]) == list(range(1, 13))
    for planet in (*FAST, *SLOW):
        for house in range(1, 13):
            words = book.passing_words(facts_of(topic), planet, house)
            assert "work turns to" not in words


def test_the_look_at_the_seventh_house_is_named_where_it_is_true():
    for planet, steps in ASPECTS.items():
        for house in range(1, 13):
            looks = any((house + step - 2) % 12 + 1 == 7 for step in steps)
            words = MARRIAGE_PASSING[planet][house]
            assert words.endswith(SEVENTH) == looks, (planet, house)
        assert "house of marriage itself" in MARRIAGE_PASSING[planet][7]


def test_other_books_keep_their_own_words():
    """A book without words of its own prints the shared line when it fits
    and names the side of life otherwise, as before."""
    topic = numerology.TOPIC
    facts = facts_of(topic)
    assert not topic.passing
    kept = left = 0
    for planet in FAST:
        for house in range(1, 13):
            words = book.passing_words(facts, planet, house)
            if fits(PASSING[planet][house], topic.keeps):
                kept += 1
                assert words == PASSING[planet][house]
            else:
                left += 1
                assert words.startswith("its work turns to ")
    assert kept and left
    # Jupiter and Saturn have shared lines too, kept by the same rule.
    assert book.passing_words(facts, "Saturn", 4).startswith(
        "its slow work turns to "
    )
    assert book.passing_words(facts, "Saturn", 1) == SLOW_PASSING["Saturn"][1]
    assert book.passing_words(facts, "Rahu", 1).startswith(
        "its slow work turns to "
    )


@pytest.mark.parametrize("report_id", ["spouse", "love"])
def test_the_month_cards_of_real_reports(report_id):
    kind = find_report(report_id)
    lines = 0
    for number, chart in enumerate(random_adult_charts(6)):
        text = build_text(kind, chart, number)
        for line in card_lines(text):
            if " enters " not in line and " goes back into " not in line:
                continue
            if "Rahu" in line or "Ketu" in line:
                continue
            lines += 1
            assert "work turns to" not in line, line
    assert lines > 100
