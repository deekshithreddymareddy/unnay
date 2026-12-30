"""The Upapada lagna: the image (arudha pada) of the 12th house.

How it is found (Brihat Parashara Hora Shastra 29.2-5 and 30.1-3): count the
signs from the 12th house to the sign of its lord, both included, and then as
many signs on from the lord. A pada cannot fall in its own house or in the 7th
from it. If the count ends in one of them, the 10th sign from there is taken.

Scorpio and Aquarius have a second lord in the Jaimini school, Ketu and Rahu,
and 29.7 lets the stronger of the two decide. We use Mars and Saturn, as in
all other parts of Unnay, and the page says so where it matters.

The Upapada follows the lagna, so it can change when the birth time is off.
"""

from dataclasses import dataclass

from .chart import Chart
from .chart_rules import (
    good_planets, lord_of_house, reaches_sign, sign_of_house, sign_of_planet,
)
from .constants import PLANET_NAMES, SIGN_LORDS
from .planet_rules import count_houses

SCORPIO, AQUARIUS = 7, 10
# The signs whose lords are friendly by nature: the Moon, Mercury, Venus and
# Jupiter.
GOOD_SIGN_LORDS = ("Moon", "Mercury", "Venus", "Jupiter")
HARSH = ("Sun", "Mars", "Saturn", "Rahu", "Ketu")


@dataclass(frozen=True)
class Upapada:
    """The Upapada of a chart and the count that leads to it."""

    sign: int  # 0 = Aries
    house: int  # counted from the lagna, 1 to 12
    twelfth: int  # the sign on the 12th house
    twelfth_lord: str
    lord_sign: int  # the sign in which that lord sits
    count: int  # from the 12th house to its lord, 1 to 12
    first_end: int  # the sign in which the second count ends
    moved: bool  # True if that sign was not allowed
    two_lords: bool  # True if the Jaimini school knows a second lord here


@dataclass(frozen=True)
class SignReading:
    """What stands in one sign and what looks at it."""

    sign: int
    lord: str
    inside: tuple[str, ...]
    looks: tuple[str, ...]  # all planets that aspect it
    good_inside: tuple[str, ...]
    good_looks: tuple[str, ...]  # friendly planets that aspect it
    harsh_inside: tuple[str, ...]
    harsh_looks: tuple[str, ...]
    good_sign: bool  # its lord is friendly by nature

    @property
    def is_helped(self) -> bool:
        """True if a friendly planet sits in the sign or aspects it."""
        return bool(self.good_inside or self.good_looks)


def pada_sign(house_sign: int, lord_sign: int) -> tuple[int, bool]:
    """Takes the sign of a house and the sign of its lord. Gives the sign of
    the pada, and True if the count had to be moved."""
    count = count_houses(house_sign, lord_sign)
    end = (lord_sign + count - 1) % 12
    if count_houses(house_sign, end) in (1, 7):
        return (end + 9) % 12, True
    return end, False


def find_upapada(chart: Chart) -> Upapada:
    """Takes a chart. Gives its Upapada."""
    twelfth = sign_of_house(chart, 12)
    lord = lord_of_house(chart, 12)
    lord_sign = sign_of_planet(chart, lord)
    count = count_houses(twelfth, lord_sign)
    sign, moved = pada_sign(twelfth, lord_sign)
    return Upapada(
        sign=sign, house=count_houses(chart.lagna.point.sign_index, sign),
        twelfth=twelfth, twelfth_lord=lord, lord_sign=lord_sign, count=count,
        first_end=(lord_sign + count - 1) % 12, moved=moved,
        two_lords=twelfth in (SCORPIO, AQUARIUS),
    )


def read_sign(chart: Chart, sign: int) -> SignReading:
    """Takes a sign. Gives the planets in it and those that aspect it. The
    aspects are those of Parashara, as in the rest of the report."""
    good = good_planets(chart)
    inside, looks = [], []
    for name in PLANET_NAMES:
        place = sign_of_planet(chart, name)
        if place == sign:
            inside.append(name)
        elif reaches_sign(name, place, sign):
            looks.append(name)
    return SignReading(
        sign=sign, lord=SIGN_LORDS[sign],
        inside=tuple(inside), looks=tuple(looks),
        good_inside=tuple(name for name in inside if name in good),
        good_looks=tuple(name for name in looks if name in good),
        harsh_inside=tuple(name for name in inside if name in HARSH),
        harsh_looks=tuple(name for name in looks if name in HARSH),
        good_sign=SIGN_LORDS[sign] in GOOD_SIGN_LORDS,
    )
