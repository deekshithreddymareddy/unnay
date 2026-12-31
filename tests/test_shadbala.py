"""Shadbala: the worked example of B. V. Raman's book, and the section.

The example is his own birth, 16 October 1918, 2:26 PM Indian time at 13° N,
77° 35' E, with the ayanamsa of his book. The parts are those printed by
panchangbodh.com/shadbala-calculator for the same birth, a program of others;
the totals in rupas are those of the book, "Graha and Bhava Balas".
"""

import math
import random
from datetime import datetime, timedelta

import pytest
import swisseph as swe

from vama import calculate_chart, ephemeris, shadbala
from vama.reports import shadbala_part

BIRTH = datetime(1918, 10, 16, 14, 26)
LATITUDE, LONGITUDE = 13.0, 77 + 35 / 60
RAMAN_LESS_LAHIRI = -1.4463  # degrees between the two ayanamsas
PARTS = {
    "Sun": (198.03, 48.09, 103.23, 0, 60, 15.87),
    "Moon": (126.51, 31.55, 201.83, 0, 51.43, -21.75),
    "Mars": (172.15, 55.73, 30.67, 22.16, 17.14, 0.98),
    "Mercury": (279.50, 21.03, 192.62, 6.60, 25.71, 15.64),
    "Jupiter": (157.58, 11.47, 209.97, 35.72, 34.29, -16.02),
    "Venus": (178.20, 15.16, 115.61, 6.67, 42.86, 18.45),
    "Saturn": (177.29, 58.02, 117.03, 21.00, 8.57, 7.21),
}
IN_THE_BOOK = {
    "Sun": 7.08, "Moon": 6.50, "Mars": 4.97, "Mercury": 8.95,
    "Jupiter": 7.23, "Venus": 6.27, "Saturn": 6.49,
}


def example() -> dict:
    """Counts the example with Raman's ayanamsa in place of Lahiri's."""
    chart = calculate_chart(BIRTH, LATITUDE, LONGITUDE, tz="Asia/Kolkata")
    sky = shadbala.sky_of(chart)
    day = ephemeris.julian_day(chart.utc_time)
    swe.set_sid_mode(swe.SIDM_RAMAN)
    shift = chart.ayanamsha - swe.get_ayanamsa_ut(day)
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    assert shift == pytest.approx(-RAMAN_LESS_LAHIRI, abs=0.01)

    def moved(angles):
        return {name: (at + shift) % 360 for name, at in angles.items()}

    return shadbala.strengths(shadbala.Sky(**{
        **vars(sky), "longitudes": moved(sky.longitudes),
        "mean": moved(sky.mean), "ascendant": (sky.ascendant + shift) % 360,
        "midheaven": (sky.midheaven + shift) % 360,
    }))


@pytest.mark.parametrize("name", shadbala.PLANETS)
def test_every_part_of_ramans_example(name):
    strength = example()[name]
    for part, theirs in zip(shadbala.PARTS, PARTS[name]):
        assert strength.parts[part] == pytest.approx(theirs, abs=0.03), part
    assert strength.rupas == pytest.approx(IN_THE_BOOK[name], abs=0.08)


def test_lords_of_the_example():
    chart = calculate_chart(BIRTH, LATITUDE, LONGITUDE, tz="Asia/Kolkata")
    sky = shadbala.sky_of(chart)
    assert (sky.year_lord, sky.month_lord, sky.day_lord, sky.hour_lord) == (
        "Saturn", "Mercury", "Mercury", "Moon"
    )


def test_first_day_of_the_count():
    """The Surya Siddhanta's days: a year, a month and a Wednesday begin."""
    from_the_start = 714_404_096_640
    assert from_the_start % 360 == 0
    assert from_the_start % 7 == 3  # the first day was a Sunday
    assert shadbala.A_FIRST_DAY.weekday() == 2


def test_day_begins_at_sunrise():
    """At 3 in the night of a Thursday it is still Wednesday."""
    chart = calculate_chart(
        datetime(2026, 12, 31, 3, 0), 17.385, 78.4867, tz="Asia/Kolkata"
    )
    sky = shadbala.sky_of(chart)
    assert sky.day_lord == "Mercury"
    assert not sky.by_day
    assert sky.third == 2


def test_no_count_without_a_sunrise():
    chart = calculate_chart(
        datetime(1990, 6, 21, 3, 5), 65.95, 18.96, tz="Europe/Oslo"
    )
    assert shadbala.shadbala(chart) is None
    assert shadbala_part.shadbala_facts(chart) == []


@pytest.fixture(scope="module")
def many():
    """Random births, not those that made the table of tenths."""
    chance = random.Random(5)
    start = datetime(1950, 1, 1)
    return [
        calculate_chart(
            start + timedelta(minutes=chance.randrange(60 * 365 * 1440)),
            chance.uniform(9, 32), chance.uniform(71, 90), tz="Asia/Kolkata",
        )
        for _ in range(1500)
    ]


def test_tenths_and_usual_parts(many):
    """The last column of the table tells the truth about other births."""
    found = [shadbala.shadbala(chart) for chart in many]
    for name in shadbala.PLANETS:
        shares = [strengths[name].share for strengths in found]
        for number, limit in enumerate(shadbala_part.TENTHS[name], 1):
            below = sum(share < limit for share in shares) / len(shares)
            assert below == pytest.approx(number / 10, abs=0.05), name
        for part, (low, high) in shadbala_part.USUAL[name].items():
            values = [strengths[name].parts[part] for strengths in found]
            below = sum(value < low for value in values) / len(values)
            above = sum(value > high for value in values) / len(values)
            assert below == pytest.approx(0.2, abs=0.05), (name, part)
            assert above == pytest.approx(0.2, abs=0.05), (name, part)


def test_most_charts_have_five_or_six(many):
    counts = [
        sum(
            shadbala_part.enough(row)
            for row in shadbala_part.shadbala_facts(chart)
        )
        for chart in many
    ]
    assert sum(count in (5, 6) for count in counts) / len(counts) > 0.6


def test_parts_stay_in_their_bounds(many):
    for chart in many[:300]:
        for name, strength in shadbala.shadbala(chart).items():
            assert 0 <= strength.parts["direction"] <= 60
            assert 0 <= strength.parts["movement"] <= 60
            assert math.isfinite(strength.rupas)
            if chart.planets[name].retrograde:
                assert strength.parts["movement"] > 20


def row_of(name, percent, tenths, more=(), less=()):
    return {
        "name": name, "rupas": 6.0, "needed": 6.0, "percent": percent,
        "tenths": tenths, "more": list(more), "less": list(less),
    }


def facts_of(*rows, levels):
    return {
        "shadbala": list(rows),
        "planets": [
            {"name": name, "condition": level} for name, level in levels
        ],
        "topic": type("Topic", (), {
            "name": "career", "by_points": False, "main_house": 10,
        }),
    }


def test_words_when_the_counts_agree_or_not():
    text = shadbala_part.both_tables_text(facts_of(
        row_of("Moon", 140, 8), row_of("Mars", 130, 8),
        row_of("Venus", 90, 1), row_of("Sun", 80, 1),
        levels=[("Moon", "strong"), ("Mars", "weak"), ("Venus", "weak"),
                ("Sun", "strong"), ("Rahu", "strong")],
    ))
    assert "Both counts put the Moon high" in text
    assert "Both counts put Venus low" in text
    assert "disagree about Mars and the Sun" in text
    quiet = shadbala_part.both_tables_text(facts_of(
        row_of("Moon", 110, 5), levels=[("Moon", "medium")],
    ))
    assert "do not contradict" in quiet
    assert "higher than 50%" in quiet


def test_words_for_none_and_all():
    for percent, words in ((120, "All seven of your planets reach"),
                           (80, "None of your seven planets reaches")):
        rows = [row_of(name, percent, 5) for name in shadbala.PLANETS]
        section = shadbala_part.shadbala_section(
            facts_of(*rows, levels=[("Moon", "medium")])
        )
        assert section["found"][0].startswith(words)
        assert len(section["table"]["rows"]) == 7


def test_reasons():
    assert shadbala_part.reasons_text(
        row_of("Moon", 100, 5, more=["time"], less=["direction"])
    ) == (
        "The Moon gets more than usual from your hour and day of birth, and "
        "less than usual from the side of the sky it stands on."
    )
    assert "close to usual" in shadbala_part.reasons_text(row_of("Sun", 1, 1))
