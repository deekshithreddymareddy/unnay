"""Ashtakavarga: how many points each sign gets from the birth chart.

Every planet from the Sun to Saturn has its own table (bhinnashtakavarga). In
it the seven planets and the lagna each give one point to some signs, counted
from where they stand. The seven tables added up are the sarvashtakavarga.

Rule: Brihat Parashara Hora Shastra 66.43-60 (chapter 68 or 69 in some
editions) and 72.1-2. The tables were also compared with Phaladeepika 23.3-9
and Narada Purana 1.55.151-164, which differ in a few places of the Moon and
Venus. See tests/test_ashtakavarga.py.
"""

from dataclasses import dataclass

from .chart import Chart
from .constants import RASHIS, SIGNS

SEVEN_PLANETS = (
    "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn",
)
GIVERS = SEVEN_PLANETS + ("Lagna",)

# GOOD_PLACES["Sun"]["Moon"] = (3, 6, 10, 11) means: in the Sun's table, the
# Moon gives a point to the 3rd, 6th, 10th and 11th sign counted from itself.
GOOD_PLACES = {
    "Sun": {
        "Sun": (1, 2, 4, 7, 8, 9, 10, 11),
        "Moon": (3, 6, 10, 11),
        "Mars": (1, 2, 4, 7, 8, 9, 10, 11),
        "Mercury": (3, 5, 6, 9, 10, 11, 12),
        "Jupiter": (5, 6, 9, 11),
        "Venus": (6, 7, 12),
        "Saturn": (1, 2, 4, 7, 8, 9, 10, 11),
        "Lagna": (3, 4, 6, 10, 11, 12),
    },
    "Moon": {
        "Sun": (3, 6, 7, 8, 10, 11),
        "Moon": (1, 3, 6, 7, 9, 10, 11),
        "Mars": (2, 3, 5, 6, 10, 11),
        "Mercury": (1, 3, 4, 5, 7, 8, 10, 11),
        "Jupiter": (1, 2, 4, 7, 8, 10, 11),
        "Venus": (3, 4, 5, 7, 9, 10, 11),
        "Saturn": (3, 5, 6, 11),
        "Lagna": (3, 6, 10, 11),
    },
    "Mars": {
        "Sun": (3, 5, 6, 10, 11),
        "Moon": (3, 6, 11),
        "Mars": (1, 2, 4, 7, 8, 10, 11),
        "Mercury": (3, 5, 6, 11),
        "Jupiter": (6, 10, 11, 12),
        "Venus": (6, 8, 11, 12),
        "Saturn": (1, 4, 7, 8, 9, 10, 11),
        "Lagna": (1, 3, 6, 10, 11),
    },
    "Mercury": {
        "Sun": (5, 6, 9, 11, 12),
        "Moon": (2, 4, 6, 8, 10, 11),
        "Mars": (1, 2, 4, 7, 8, 9, 10, 11),
        "Mercury": (1, 3, 5, 6, 9, 10, 11, 12),
        "Jupiter": (6, 8, 11, 12),
        "Venus": (1, 2, 3, 4, 5, 8, 9, 11),
        "Saturn": (1, 2, 4, 7, 8, 9, 10, 11),
        "Lagna": (1, 2, 4, 6, 8, 10, 11),
    },
    "Jupiter": {
        "Sun": (1, 2, 3, 4, 7, 8, 9, 10, 11),
        "Moon": (2, 5, 7, 9, 11),
        "Mars": (1, 2, 4, 7, 8, 10, 11),
        "Mercury": (1, 2, 4, 5, 6, 9, 10, 11),
        "Jupiter": (1, 2, 3, 4, 7, 8, 10, 11),
        "Venus": (2, 5, 6, 9, 10, 11),
        "Saturn": (3, 5, 6, 12),
        "Lagna": (1, 2, 4, 5, 6, 7, 9, 10, 11),
    },
    "Venus": {
        "Sun": (8, 11, 12),
        "Moon": (1, 2, 3, 4, 5, 8, 9, 11, 12),
        "Mars": (3, 4, 6, 9, 11, 12),
        "Mercury": (3, 5, 6, 9, 11),
        "Jupiter": (5, 8, 9, 10, 11),
        "Venus": (1, 2, 3, 4, 5, 8, 9, 10, 11),
        "Saturn": (3, 4, 5, 8, 9, 10, 11),
        "Lagna": (1, 2, 3, 4, 5, 8, 9, 11),
    },
    "Saturn": {
        "Sun": (1, 2, 4, 7, 8, 10, 11),
        "Moon": (3, 6, 11),
        "Mars": (3, 5, 6, 10, 11, 12),
        "Mercury": (6, 8, 9, 10, 11, 12),
        "Jupiter": (5, 6, 11, 12),
        "Venus": (6, 11, 12),
        "Saturn": (3, 5, 6, 11),
        "Lagna": (1, 3, 4, 6, 10, 11),
    },
}

# A planet has the same number of points in every chart. Only their signs
# change.
TOTALS = {
    "Sun": 48, "Moon": 49, "Mars": 39, "Mercury": 54, "Jupiter": 56,
    "Venus": 52, "Saturn": 39,
}
GRAND_TOTAL = 337

# The limits are from Phaladeepika 24.37: 30 or more is good, 25 to 30 is in
# the middle, under 25 is weak. Brihat Parashara Hora Shastra 72.3-5 has the
# same three groups, but there it must be more than 30.
STRONG_FROM = 30
AVERAGE_FROM = 25
STRONG = "strong"
AVERAGE = "average"
MORE_EFFORT = "needs more effort"

NOTE = (
    "Each sign gets points from the seven planets and the lagna. All charts "
    "have 337 points in total, so a sign has 28 on average. More points mean "
    "that the matters of that house tend to move with less effort."
)
LEVELS_NOTE = (
    "30 points or more count as strong, 25 to 29 as average and fewer than 25 "
    "as needing more effort. These limits are from Phaladeepika, chapter 24. "
    "For houses 6, 8 and 12 the old books read the points in another way, so "
    "do not read the colours there as good or bad."
)
TABLES_DIFFER = (
    "Old books differ in a few places of the Moon and Venus tables, so another "
    "program can show a sign one to three points higher or lower."
)
TABLES_NOTE = (
    "Each planet has its own table. In it, the seven planets and the lagna "
    "each give a point to certain signs."
)


@dataclass(frozen=True)
class SignPoints:
    """One sign in the sarvashtakavarga."""

    sign_index: int  # 0 = Aries and 11 = Pisces
    house: int  # 1 to 12, counted from the lagna
    points: int
    level: str


@dataclass(frozen=True)
class Ashtakavarga:
    # The points of each planet's own table, for the signs Aries to Pisces.
    planets: dict[str, tuple[int, ...]]
    # The seven tables added up, also from Aries to Pisces.
    total: tuple[int, ...]
    # The same totals with house and level, in the order of the houses.
    signs: tuple[SignPoints, ...]


def planet_points(planet: str, sign_of: dict[str, int]) -> tuple[int, ...]:
    """Takes a planet, and the sign (0 to 11) of each planet and the lagna.

    Gives the points in that planet's own table, for Aries to Pisces.
    """
    points = [0] * 12
    for giver in GIVERS:
        for place in GOOD_PLACES[planet][giver]:
            # The 1st place is the giver's own sign.
            sign = (sign_of[giver] + place - 1) % 12
            points[sign] += 1
    return tuple(points)


def points_level(points: int) -> str:
    """Takes the total points of a sign. Gives one of the three levels."""
    if points >= STRONG_FROM:
        return STRONG
    if points >= AVERAGE_FROM:
        return AVERAGE
    return MORE_EFFORT


def calculate_ashtakavarga(chart: Chart) -> Ashtakavarga:
    """Takes a birth chart. Gives the seven tables and their sum."""
    lagna_sign = chart.lagna.point.sign_index
    sign_of = {"Lagna": lagna_sign}
    for name in SEVEN_PLANETS:
        sign_of[name] = chart.planets[name].point.sign_index

    planets = {}
    total = [0] * 12
    for name in SEVEN_PLANETS:
        planets[name] = planet_points(name, sign_of)
        for sign in range(12):
            total[sign] += planets[name][sign]

    signs = []
    for house in range(1, 13):
        sign = (lagna_sign + house - 1) % 12
        signs.append(SignPoints(
            sign_index=sign,
            house=house,
            points=total[sign],
            level=points_level(total[sign]),
        ))
    return Ashtakavarga(planets, tuple(total), tuple(signs))


def answer_ashtakavarga(chart: Chart) -> dict:
    """Takes a chart. Gives the texts and numbers for the page.

    The rows are in the order of the houses, starting with the lagna.
    """
    result = calculate_ashtakavarga(chart)
    rows = []
    for item in result.signs:
        by_planet = {}
        for name in SEVEN_PLANETS:
            by_planet[name] = result.planets[name][item.sign_index]
        rows.append({
            "house": item.house,
            "sign": SIGNS[item.sign_index],
            "rashi": RASHIS[item.sign_index],
            "points": item.points,
            "level": item.level,
            "by_planet": by_planet,
        })
    return {
        "rows": rows,
        "planets": list(SEVEN_PLANETS),
        "planet_totals": dict(TOTALS),
        "grand_total": GRAND_TOTAL,
        "note": NOTE,
        "levels_note": f"{LEVELS_NOTE} {TABLES_DIFFER}",
        "tables_note": TABLES_NOTE,
    }
