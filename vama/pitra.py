"""Pitra dosh: which signs of it a birth chart holds, and how common they are.

Many families ask about it, and websites answer with very different lists. On
25 December 2026 we compared six Indian sites. All six name the Sun with Rahu
or Ketu, and no other sign is on all six lists. SIGNS holds the six signs that
two or more of them name.

None of them comes from an old book. Brihat Parashara Hora Shastra speaks of
the father in chapter 83 (verses 20 to 30), which is about couples without a
child, and each of those verses asks for several things at once. Unnay does
not check those verses, because no chart can know such a thing.

So the page that uses this (vama_web/pitra_page.py) shows the signs, says how
many charts in a hundred have each of them, and frightens nobody. The numbers
were counted in 16,000 random birth times in India from 1950 to 2007.
"""

from .chart import Chart
from .chart_rules import (
    aspects_house, lord_of_house, planets_in_house, with_or_aspected_by,
)
from .planet_rules import dignity

FATHER_HOUSE = 9  # the father, teachers and belief (BPHS 11.10)
HARD_HOUSES = (6, 8, 12)
SHADOWS = ("Rahu", "Ketu")
OWN_PLACES = ("exalted", "moolatrikona", "own")

# Each sign: its name, how many charts in 100 have it, and a calm reading of
# our own, as teachers of our time use these places.
SIGNS = {
    "sun_shadow": (
        "The Sun in one house with Rahu or Ketu", 17,
        "The Sun stands for the father and for confidence. With Rahu or Ketu "
        "beside it, people often find a way of their own instead of copying "
        "the one at home.",
    ),
    "shadow_ninth": (
        "Rahu or Ketu in the 9th house", 17,
        "The 9th house is about teachers, belief and long journeys. Here it "
        "tends to bring questions first and answers later.",
    ),
    "saturn_ninth": (
        "Saturn in the 9th house", 7,
        "Saturn takes belief and study seriously, so trust may grow slowly "
        "and then hold.",
    ),
    "sun_saturn": (
        "The Sun in one house with Saturn", 9,
        "Both planets like to lead, each in its own way. Duty may come early "
        "and praise late.",
    ),
    "lord_house": (
        "The 9th lord in the 6th, 8th or 12th house", 25,
        "Luck then tends to look like effort, or to come from far away.",
    ),
    "lord_with": (
        "The 9th lord in one house with Rahu, Ketu or Saturn", 20,
        "Help from elders and teachers may come after a wait, or with a "
        "condition.",
    ),
}
# What the same teachers say makes the signs milder: the name and the number
# of charts in 100.
SOFTER = {
    "jupiter_ninth": ("Jupiter in the 9th house or aspecting it", 33),
    "jupiter_sun": ("Jupiter with the Sun or aspecting it", 33),
    "lord_strong": ("The 9th lord exalted or in its own sign", 23),
    "sun_strong": ("The Sun in Aries or Leo, where it is strong", 17),
}
# Charts in 100 with at least so many of the six signs.
AT_LEAST = {1: 64, 2: 25, 3: 6}
# The narrow form: the Sun with Rahu or Ketu, and that in the 9th house.
NARROW_SHARE = 1.5


def found_signs(chart: Chart) -> list[str]:
    """Takes a chart. Gives the keys of the signs in it, out of SIGNS.

    Saturn as the lord of the 9th house guards its own house, so there it is
    not counted. When the Sun is that lord, its place with Rahu, Ketu or
    Saturn counts once, as a sign of the Sun.
    """
    sun = chart.planets["Sun"].house
    lord = lord_of_house(chart, FATHER_HOUSE)
    lord_house = chart.planets[lord].house
    inside = planets_in_house(chart, FATHER_HOUSE)
    shadow_houses = [chart.planets[name].house for name in SHADOWS]
    saturn = chart.planets["Saturn"].house
    beside_lord = [*shadow_houses, *([] if lord == "Saturn" else [saturn])]
    checks = {
        "sun_shadow": sun in shadow_houses,
        "shadow_ninth": FATHER_HOUSE in shadow_houses,
        "saturn_ninth": "Saturn" in inside and lord != "Saturn",
        "sun_saturn": sun == saturn,
        "lord_house": lord_house in HARD_HOUSES,
        "lord_with": lord != "Sun" and lord_house in beside_lord,
    }
    return [key for key in SIGNS if checks[key]]


def is_strong(chart: Chart, planet: str) -> bool:
    """True for a planet, Sun to Saturn, exalted or in its own sign."""
    point = chart.planets[planet].point
    level = dignity(planet, point.sign_index, point.longitude % 30)
    return level in OWN_PLACES


def softer_signs(chart: Chart) -> list[str]:
    """Takes a chart. Gives the keys out of SOFTER that it holds."""
    checks = {
        "jupiter_ninth": (
            "Jupiter" in planets_in_house(chart, FATHER_HOUSE)
            or aspects_house(chart, "Jupiter", FATHER_HOUSE)
        ),
        "jupiter_sun": with_or_aspected_by(chart, "Sun", "Jupiter"),
        "lord_strong": is_strong(chart, lord_of_house(chart, FATHER_HOUSE)),
        "sun_strong": is_strong(chart, "Sun"),
    }
    return [key for key in SOFTER if checks[key]]


def is_narrow(chart: Chart) -> bool:
    """True if the Sun stands with Rahu or Ketu in the 9th house itself."""
    inside = planets_in_house(chart, FATHER_HOUSE)
    return "Sun" in inside and any(name in inside for name in SHADOWS)


def common_text(count: int) -> str:
    """Takes how many of the six signs a chart holds. Says how common that
    is."""
    if count == 0:
        return (
            f"{100 - AT_LEAST[1]} of 100 charts have none of them, and yours "
            "is one of these."
        )
    if count == 1:
        return (
            f"{AT_LEAST[1]} of 100 charts have at least one, so this is the "
            "usual result."
        )
    if count == 2:
        return (
            f"{AT_LEAST[1]} of 100 charts have at least one of them, and "
            f"{AT_LEAST[2]} have two or more."
        )
    return (
        f"{AT_LEAST[3]} of 100 charts have three or more. That is less "
        "common, and it is still only a pattern of planets."
    )
