"""The D10 (Dashamsa) chart. test_against_pyjhora.py compares six charts."""

import math

import pytest

from made_up_charts import main_chart
from vama.constants import SIGNS
from vama.dashamsa import calculate_dashamsa, dashamsa_sign_index


def degrees(sign, d, m=0):
    return SIGNS.index(sign) * 30 + d + m / 60


# Brihat Parashara Hora Shastra 6.13-14: an odd sign starts from itself, an
# even sign from the 9th sign from it, in parts of three degrees.
FIRST_PART = {
    "Aries": "Aries", "Taurus": "Capricorn", "Gemini": "Gemini",
    "Cancer": "Pisces", "Leo": "Leo", "Virgo": "Taurus", "Libra": "Libra",
    "Scorpio": "Cancer", "Sagittarius": "Sagittarius", "Capricorn": "Virgo",
    "Aquarius": "Aquarius", "Pisces": "Scorpio",
}


@pytest.mark.parametrize("sign", SIGNS)
def test_ten_parts_of_every_sign(sign):
    first = SIGNS.index(FIRST_PART[sign])
    for part in range(10):
        expected = SIGNS[(first + part) % 12]
        for inside in (0, 1.5, 2.999):
            longitude = degrees(sign, part * 3 + inside)
            assert SIGNS[dashamsa_sign_index(longitude)] == expected


@pytest.mark.parametrize("longitude, expected", [
    (0.0, "Aries"),
    (degrees("Aries", 29, 59), "Capricorn"),
    (degrees("Taurus", 0), "Capricorn"),
    (degrees("Taurus", 2, 59), "Capricorn"),
    (degrees("Taurus", 3), "Aquarius"),
    (359.999, "Leo"),
])
def test_edges(longitude, expected):
    assert SIGNS[dashamsa_sign_index(longitude)] == expected


def test_a_hair_before_every_edge_is_the_part_before():
    for number in range(1, 120):
        edge = number * 3.0
        before = dashamsa_sign_index(math.nextafter(edge, 0))
        assert before == dashamsa_sign_index(edge - 1)


def test_houses_are_counted_from_the_d10_lagna():
    chart = main_chart()
    dashamsa = calculate_dashamsa(chart)
    assert [planet.name for planet in dashamsa.planets] == list(chart.planets)
    for planet in dashamsa.planets:
        assert planet.house == (
            planet.sign_index - dashamsa.lagna_sign_index
        ) % 12 + 1
        assert planet.retrograde == chart.planets[planet.name].retrograde


def test_main_chart_by_hand():
    """Worked out with the rule, from the positions that PyJHora gives.

    Mercury at 15°18' Virgo is in the 6th part. Virgo is even, so count from
    Taurus: Taurus, Gemini, Cancer, Leo, Virgo, Libra. The Sun at 19°48' Leo
    is in the 7th part. Leo is odd, so count from Leo: the 7th is Aquarius.
    The Moon at 24°28' Libra is in the 9th part. The 9th from Libra is Gemini.
    """
    signs = {}
    for planet in calculate_dashamsa(main_chart()).planets:
        signs[planet.name] = SIGNS[planet.sign_index]
    assert signs["Mercury"] == "Libra"
    assert signs["Sun"] == "Aquarius"
    assert signs["Moon"] == "Gemini"
