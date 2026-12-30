"""Charts for the tests: the main one, and simple ones with chosen signs.

None of them belongs to a real person.
"""

from datetime import datetime
from types import SimpleNamespace

from vama import calculate_chart
from vama.constants import PLANET_NAMES, SIGNS


def main_chart():
    """Gives the chart of a made-up birth: 6 September 1989, 8:40 AM, Mysuru.

    Virgo lagna. Mercury and Venus in Virgo, Moon in Libra, Saturn in
    Sagittarius, Rahu in Aquarius, Jupiter in Gemini, Sun, Mars and Ketu in Leo.
    """
    return calculate_chart(
        datetime(1989, 9, 6, 8, 40), 12.29791, 76.63925, tz="Asia/Kolkata"
    )


def simple_chart(lagna, **places):
    """Takes sign names, such as simple_chart("Aries", Sun="Leo", Moon=...).

    A place can also be ("Leo", 3) for 3 degrees; otherwise it is 15 degrees.
    Planets that are left out sit in the 3rd house, where few rules look.
    """
    lagna_sign = SIGNS.index(lagna)
    planets = {}
    for name in PLANET_NAMES:
        place = places.pop(name, SIGNS[(lagna_sign + 2) % 12])
        degree = 15
        if isinstance(place, tuple):
            place, degree = place
        sign = SIGNS.index(place)
        planets[name] = SimpleNamespace(
            name=name,
            house=(sign - lagna_sign) % 12 + 1,
            retrograde=False,
            point=SimpleNamespace(
                sign_index=sign, sign=place, degree_in_sign=degree,
                longitude=sign * 30 + degree,
            ),
        )
    assert not places, places
    return SimpleNamespace(
        lagna=SimpleNamespace(point=SimpleNamespace(sign_index=lagna_sign)),
        planets=planets,
    )
