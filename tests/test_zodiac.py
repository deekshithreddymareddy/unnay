import math

import pytest

from vama.zodiac import format_degree, locate


@pytest.mark.parametrize("longitude, sign, nakshatra, pada, lord", [
    (0.0, "Aries", "Ashwini", 1, "Ketu"),
    (13.34, "Aries", "Bharani", 1, "Venus"),
    (29.99, "Aries", "Krittika", 1, "Sun"),
    (30.0, "Taurus", "Krittika", 2, "Sun"),
    (93.983, "Cancer", "Pushya", 1, "Saturn"),
    (120.0, "Leo", "Magha", 1, "Ketu"),
    (240.0, "Sagittarius", "Mula", 1, "Ketu"),
    (359.99, "Pisces", "Revati", 4, "Mercury"),
])
def test_locate(longitude, sign, nakshatra, pada, lord):
    point = locate(longitude)
    assert (point.sign, point.nakshatra, point.pada, point.nakshatra_lord) == (
        sign, nakshatra, pada, lord
    )


def test_every_pada_start_is_consistent():
    for index in range(108):
        point = locate(index * 360 / 108 + 1e-9)
        assert point.sign_index == index // 9
        assert point.nakshatra_index == index // 4
        assert point.pada == index % 4 + 1


@pytest.mark.parametrize("longitude", [
    -1e-20, 360.0, 720.0, math.nextafter(360.0, 0.0),
])
def test_wraparound_stays_in_range(longitude):
    point = locate(longitude)
    assert 0 <= point.longitude < 360
    assert 0 <= point.sign_index < 12
    assert 0 <= point.nakshatra_index < 27
    assert 1 <= point.pada <= 4


def test_format_degree_never_rounds_up_to_thirty():
    assert format_degree(29.999999) == "29°59'59\""
    assert format_degree(0.0) == "00°00'00\""
