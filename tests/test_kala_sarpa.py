"""Kala Sarpa: all seven planets on one side of the Rahu-Ketu line."""

import json
import random
import re
from datetime import datetime, timedelta

import pytest

from made_up_charts import main_chart, simple_chart
from vama import calculate_chart
from vama.kala_sarpa import (
    CLOSE, KETU_SIDE, NOT_PRESENT, PRESENT, RAHU_SIDE, answer_kala_sarpa,
    side_of,
)

# Rahu at 10 degrees Aries and Ketu at 10 degrees Libra.
NODES = {"Rahu": ("Aries", 10), "Ketu": ("Libra", 10)}
# All seven from Rahu to Ketu. Two of them are close to the line.
INSIDE = {
    "Sun": ("Aries", 11), "Moon": "Taurus", "Mars": "Gemini",
    "Mercury": "Cancer", "Jupiter": "Leo", "Venus": "Virgo",
    "Saturn": ("Libra", 9),
}


def opposite(places):
    """Takes places of planets. Gives the same ones half a zodiac further."""
    signs = {
        "Aries": "Libra", "Taurus": "Scorpio", "Gemini": "Sagittarius",
        "Cancer": "Capricorn", "Leo": "Aquarius", "Virgo": "Pisces",
        "Libra": "Aries",
    }
    moved = {}
    for planet, place in places.items():
        if isinstance(place, tuple):
            moved[planet] = (signs[place[0]], place[1])
        else:
            moved[planet] = signs[place]
    return moved


def test_present_from_rahu_to_ketu():
    answer = answer_kala_sarpa(simple_chart("Aries", **NODES, **INSIDE))
    assert answer["result"] == PRESENT
    assert answer["side"] == RAHU_SIDE
    assert answer["outside"] == []
    assert "from Rahu to Ketu" in answer["meaning"]
    assert len(answer["rows"]) == 7
    for row in answer["rows"]:
        assert row["side"] == RAHU_SIDE
        assert not row["outside"]


def test_present_from_ketu_to_rahu():
    planets = opposite(INSIDE)
    answer = answer_kala_sarpa(simple_chart("Aries", **NODES, **planets))
    assert answer["result"] == PRESENT
    assert answer["side"] == KETU_SIDE


@pytest.mark.parametrize("place", [("Aries", 9), ("Libra", 11), "Capricorn"])
def test_one_planet_outside_is_only_close(place):
    """Also when it shares the sign of Rahu or Ketu: degrees count."""
    planets = INSIDE | {"Saturn": place}
    answer = answer_kala_sarpa(simple_chart("Aries", **NODES, **planets))
    assert answer["result"] == CLOSE
    assert answer["outside"] == ["Saturn"]
    assert "Saturn is on the other side" in answer["meaning"]
    outside = [row["planet"] for row in answer["rows"] if row["outside"]]
    assert outside == ["Saturn"]


def test_two_planets_outside_is_not_present():
    planets = INSIDE | {"Saturn": "Capricorn", "Moon": "Pisces"}
    answer = answer_kala_sarpa(simple_chart("Aries", **NODES, **planets))
    assert answer["result"] == NOT_PRESENT
    assert answer["outside"] == ["Moon", "Saturn"]


def test_the_lagna_does_not_matter():
    results = set()
    for lagna in ("Cancer", "Capricorn"):
        chart = simple_chart(lagna, **NODES, **INSIDE)
        results.add(answer_kala_sarpa(chart)["result"])
    assert results == {PRESENT}


def test_sides_over_zero_degrees_aries():
    assert side_of(5, 350) == RAHU_SIDE
    assert side_of(340, 350) == KETU_SIDE
    assert side_of(169, 350) == RAHU_SIDE
    assert side_of(171, 350) == KETU_SIDE


def test_main_chart():
    """Only Jupiter, in Gemini, is outside Leo 1 to Aquarius 1 degrees."""
    answer = answer_kala_sarpa(main_chart())
    assert answer["result"] == CLOSE
    assert answer["side"] == KETU_SIDE
    assert answer["outside"] == ["Jupiter"]


def test_words_are_calm_and_rules_differ():
    text = json.dumps(answer_kala_sarpa(main_chart())).lower()
    assert "rules differ" in text
    assert "not in brihat parashara hora shastra" in text
    for word in (
        "death", "die", "illness", "danger", "suffer", "loss", "evil", "curse",
        "dosha", "afflict", "remedy", "puja", "fear", "snake",
    ):
        assert not re.search(rf"\b{word}", text), word


def test_about_7_in_100_charts_have_it():
    """The number in the note, with 4,000 random births of 100 years."""
    chance = random.Random(7)
    start = datetime(1926, 1, 1)
    present = 0
    for _ in range(4000):
        birth = start + timedelta(minutes=chance.randrange(100 * 525960))
        chart = calculate_chart(birth, 20.0, 78.0, utc_offset=timedelta(0))
        if answer_kala_sarpa(chart)["result"] == PRESENT:
            present += 1
    assert 0.055 < present / 4000 < 0.09
