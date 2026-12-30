"""Kala Sarpa: are all seven planets on one side of the Rahu-Ketu line?

Rahu and Ketu are always opposite each other, so a line between them cuts the
zodiac into two halves. The exact degrees of the planets are used here.

This rule is not in Brihat Parashara Hora Shastra, Brihat Jataka or
Phaladeepika. It is a later idea, and the page says so. No AI.
"""

from .chart import Chart
from .planet_rules import join_words, with_the
from .zodiac import format_degree

SEVEN_PLANETS = (
    "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn",
)

# The two halves, always counted in the order of the signs.
RAHU_SIDE = "From Rahu to Ketu"
KETU_SIDE = "From Ketu to Rahu"

NOT_PRESENT = "Not present"
PRESENT = "Present"
CLOSE = "Not present, but close"

# The names of custom, by the house of Rahu. Ketu is always in the opposite
# house. ishvaram.com and onlinejyotish.com give the same twelve (read in
# December 2026). They are in none of the old standard books either.
TYPE_NAMES = {
    1: "Anant", 2: "Kulik", 3: "Vasuki", 4: "Shankhpal", 5: "Padma",
    6: "Mahapadma", 7: "Takshak", 8: "Karkotak", 9: "Shankhchud",
    10: "Ghatak", 11: "Vishdhar", 12: "Sheshnag",
}

# The number is our own count: 40,000 random moments from 1926 to 2025 gave
# 7.2 percent.
NOTE = (
    "This is a pattern in the sky, not a verdict on your life. About 7 in 100 "
    "birth charts have it. It is sometimes read as a life with a strong focus "
    "on a few things."
)
RULES_DIFFER = (
    "Rules differ. Kala Sarpa is not in Brihat Parashara Hora Shastra or the "
    "other old standard books, and many astrologers do not use it. Of those "
    "who do, some count by whole signs, some want the lagna inside as well, "
    "and some still accept it with one planet outside. We use the exact "
    "degrees of the seven planets."
)


def side_of(longitude: float, rahu: float) -> str:
    """Takes a planet's longitude and Rahu's. Gives the planet's side."""
    after_rahu = (longitude - rahu) % 360
    if after_rahu < 180:
        return RAHU_SIDE
    return KETU_SIDE


def position_text(point) -> str:
    """Takes a point of the zodiac. Gives a text such as "Aquarius 00°56'"."""
    return f"{point.sign} {format_degree(point.degree_in_sign)[:6]}"


def named(planets: list[str]) -> str:
    """Takes ["Moon", "Mars"]. Gives "the Moon and Mars"."""
    return join_words([with_the(planet) for planet in planets])


def result_sentence(result: str, side: str, outside: list[str]) -> str:
    """Takes the result, the fuller side and the planets on the other side.

    Gives one sentence that explains the result.
    """
    side_words = side[0].lower() + side[1:]
    if result == PRESENT:
        return (
            "All seven planets are on one side of the Rahu-Ketu line, "
            f"{side_words}."
        )
    if result == CLOSE:
        name = named(outside)
        return (
            "Six planets are on one side of the Rahu-Ketu line, "
            f"{side_words}. {name[0].upper()}{name[1:]} is on the other "
            "side, so by the usual rule it is not Kala Sarpa."
        )
    return (
        "The planets are on both sides of the Rahu-Ketu line, with "
        f"{named(outside)} on the side with fewer planets."
    )


def answer_kala_sarpa(chart: Chart) -> dict:
    """Takes a chart. Gives the result, the side and a row for each planet."""
    rahu = chart.planets["Rahu"].point
    ketu = chart.planets["Ketu"].point

    planets_on = {RAHU_SIDE: [], KETU_SIDE: []}
    for name in SEVEN_PLANETS:
        longitude = chart.planets[name].point.longitude
        planets_on[side_of(longitude, rahu.longitude)].append(name)

    # Seven planets can never be shared equally, so one side has more.
    if len(planets_on[RAHU_SIDE]) > len(planets_on[KETU_SIDE]):
        full_side = RAHU_SIDE
        outside = planets_on[KETU_SIDE]
    else:
        full_side = KETU_SIDE
        outside = planets_on[RAHU_SIDE]

    if len(outside) == 0:
        result = PRESENT
    elif len(outside) == 1:
        result = CLOSE
    else:
        result = NOT_PRESENT

    rows = []
    for name in SEVEN_PLANETS:
        point = chart.planets[name].point
        rows.append({
            "planet": name,
            "position": position_text(point),
            "side": side_of(point.longitude, rahu.longitude),
            "outside": name in outside,
        })
    return {
        "result": result,
        "meaning": result_sentence(result, full_side, outside),
        "side": full_side,
        "outside": outside,
        "rows": rows,
        "rahu": position_text(rahu),
        "ketu": position_text(ketu),
        "note": NOTE,
        "rules_differ": RULES_DIFFER,
    }
