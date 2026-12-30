"""The D9 (Navamsa) chart."""

import pytest

from test_golden import golden_chart
from vama.constants import SIGNS
from vama.navamsa import calculate_navamsa, navamsa_sign_index
from vama.zodiac import locate


def degrees(sign, d, m):
    return SIGNS.index(sign) * 30 + d + m / 60


@pytest.mark.parametrize("longitude, expected", [
    (degrees("Leo", 19, 48), "Virgo"),
    (degrees("Libra", 24, 28), "Taurus"),
    (0.0, "Aries"),
    (degrees("Taurus", 0, 0), "Capricorn"),
    (359.999, "Pisces"),
])
def test_navamsa_sign(longitude, expected):
    assert SIGNS[navamsa_sign_index(longitude)] == expected


def test_agrees_with_the_nakshatra_pada_everywhere():
    # Each nakshatra pada is one navamsa, and they run on from Aries.
    for step in range(36000):
        longitude = step / 100 + 0.005
        point = locate(longitude)
        pada_number = point.nakshatra_index * 4 + point.pada - 1
        assert navamsa_sign_index(longitude) == pada_number % 12


def test_golden_chart():
    navamsa = calculate_navamsa(golden_chart())
    signs = {p.name: SIGNS[p.sign_index] for p in navamsa.planets}
    assert SIGNS[navamsa.lagna_sign_index] == "Leo"
    assert signs["Sun"] == "Virgo"
    assert signs["Moon"] == "Taurus"
    for planet in navamsa.planets:
        assert planet.house == (
            planet.sign_index - navamsa.lagna_sign_index
        ) % 12 + 1
