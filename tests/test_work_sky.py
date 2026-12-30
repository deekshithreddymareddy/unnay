"""The month cards of the books on work and money say what a planet's change
of house means for work, where they used to say "its work turns to". Jupiter
and Saturn have a shared line for every house in the other books.
"""

from datetime import datetime, timezone

import pytest
from test_reports import build_text, random_adult_charts

from vama.meanings.sentence_tags import fits, tags_of
from vama.meanings.transits import PASSING, SLOW_PASSING
from vama.reports import book, find_report
from vama.reports.checks import FORBIDDEN
from vama.reports.topics import business, career, wealth, year, yogas
from vama.reports.topics.work_sky import TENTH, WORK_PASSING

NOW = datetime(2026, 12, 7, tzinfo=timezone.utc)
FAST = ("Sun", "Mercury", "Venus", "Mars")
SLOW = ("Jupiter", "Saturn")
WORK_TOPICS = [career.TOPIC, wealth.TOPIC, business.TOPIC, yogas.TOPIC]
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


@pytest.mark.parametrize("table", [WORK_PASSING, SLOW_PASSING])
def test_the_lines_read_on_after_a_colon(table):
    for houses in table.values():
        for house, words in houses.items():
            assert 1 <= house <= 12
            assert words[0].islower(), words
            assert not words.endswith("."), words
            assert len(words) <= 125, words
            assert " will " not in f" {words} ", words
            assert not FORBIDDEN.search(words), words


@pytest.mark.parametrize("topic", WORK_TOPICS)
def test_no_house_is_left_with_the_bare_line(topic):
    """Each fast planet has words of this book or shared words that fit
    it, and Jupiter and Saturn have a line for all twelve houses."""
    assert topic.passing is WORK_PASSING
    for planet in FAST:
        for house in range(1, 13):
            own = topic.passing.get(planet, {}).get(house)
            shared = fits(PASSING[planet][house], topic.keeps)
            # Words of the book stand only where the shared line is left out.
            assert bool(own) != shared, (planet, house)
    for planet in SLOW:
        assert sorted(topic.passing[planet]) == list(range(1, 13))
    for planet in (*FAST, *SLOW):
        for house in range(1, 13):
            words = book.passing_words(facts_of(topic), planet, house)
            assert "work turns to" not in words


def test_the_look_at_the_tenth_house_is_named_where_it_is_true():
    for planet, steps in ASPECTS.items():
        for house in range(1, 13):
            looks = any((house + step - 2) % 12 + 1 == 10 for step in steps)
            words = WORK_PASSING[planet][house]
            assert words.endswith(TENTH) == looks, (planet, house)
        assert "house of career itself" in WORK_PASSING[planet][10]


def test_the_shared_lines_of_jupiter_and_saturn():
    """Every house has one. A book for the whole year prints them all, and
    a book that keeps no topic prints only the general ones."""
    for planet in SLOW:
        assert sorted(SLOW_PASSING[planet]) == list(range(1, 13))
    facts = facts_of(year.TOPIC)
    for planet in SLOW:
        for house in range(1, 13):
            words = book.passing_words(facts, planet, house)
            assert words == SLOW_PASSING[planet][house]
    general = [
        (planet, house) for planet in SLOW for house in range(1, 13)
        if not tags_of(SLOW_PASSING[planet][house])
    ]
    assert len(general) >= 6


@pytest.mark.parametrize("report_id", ["career", "wealth", "year"])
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
