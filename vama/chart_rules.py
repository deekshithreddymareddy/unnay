"""Rules about how planets and houses are connected, shared by the paid reports.

Every report uses the same meaning for these words:

- related: two planets share a sign, exchange signs, or BOTH aspect each other.
- linked: two house lords are related, are the same planet, or one of them
  sits in the house of the other.

Mars rules Scorpio and Saturn rules Aquarius. Rahu and Ketu rule no sign and
cast no aspects.
"""

from datetime import datetime

from . import ephemeris
from .chart import Chart
from .constants import PLANET_NAMES, SIGN_LORDS, SIGNS
from .planet_rules import count_houses, join_words, points_word
from .question_strength import score_planet
from .spouse_timing import ASPECTS, DEFAULT_ASPECTS, NODES, ordinal

# What each house stands for. The wording keeps to the subjects of the reports.
LIFE_AREAS = {
    1: "self and personality",
    2: "family and savings",
    3: "effort and new skills",
    4: "home and property",
    5: "study, creativity and romance",
    6: "daily work and competition",
    7: "partnership and trade",
    8: "change and shared money",
    9: "luck, teachers and higher learning",
    10: "career and public role",
    11: "gains and friends",
    12: "expenses, rest and distant places",
}

# A planet's total in the free "strongest planet" table gives its condition.
STRONG_FROM = 6
MEDIUM_FROM = 1

# Mercury is a harsh planet when it shares a sign with one of these.
SPOILS_MERCURY = ("Sun", "Mars", "Saturn", "Rahu", "Ketu")


# --- Houses and aspects ----------------------------------------------------

def sign_of_house(chart: Chart, house: int) -> int:
    """Takes a house, 1 to 12. Gives its sign, 0 = Aries and 11 = Pisces."""
    return (chart.lagna.point.sign_index + house - 1) % 12


def lord_of_house(chart: Chart, house: int) -> str:
    """Takes a house, 1 to 12. Gives the planet that rules it."""
    return SIGN_LORDS[sign_of_house(chart, house)]


def sign_of_planet(chart: Chart, planet: str) -> int:
    """Takes a planet. Gives the sign it sits in, 0 to 11."""
    return chart.planets[planet].point.sign_index


def planets_in_house(chart: Chart, house: int) -> list[str]:
    """Takes a house. Gives the planets that sit in it, out of all nine."""
    names = []
    for name in PLANET_NAMES:
        if chart.planets[name].house == house:
            names.append(name)
    return names


def reaches_sign(planet: str, from_sign: int, to_sign: int) -> bool:
    """Takes a planet in from_sign. True if its aspect falls on to_sign."""
    if planet in NODES:
        return False
    distance = count_houses(from_sign, to_sign)
    return distance in ASPECTS.get(planet, DEFAULT_ASPECTS)


def aspects_planet(chart: Chart, planet: str, other: str) -> bool:
    """True if planet aspects the sign in which other sits. One way only."""
    from_sign = sign_of_planet(chart, planet)
    to_sign = sign_of_planet(chart, other)
    return reaches_sign(planet, from_sign, to_sign)


def aspects_house(chart: Chart, planet: str, house: int) -> bool:
    """True if the planet aspects the house from where it sits."""
    from_sign = sign_of_planet(chart, planet)
    return reaches_sign(planet, from_sign, sign_of_house(chart, house))


def with_or_aspected_by(chart: Chart, planet: str, other: str) -> bool:
    """True if other shares the planet's sign or aspects it. One way only."""
    if planet == other:
        return False
    if same_sign(chart, planet, other):
        return True
    return aspects_planet(chart, other, planet)


# --- Related and linked ----------------------------------------------------

def same_sign(chart: Chart, first: str, second: str) -> bool:
    """True if two different planets sit in one sign."""
    if first == second:
        return False
    return sign_of_planet(chart, first) == sign_of_planet(chart, second)


def exchange_signs(chart: Chart, first: str, second: str) -> bool:
    """True if each of the two planets sits in a sign the other one rules."""
    if first == second:
        return False
    first_host = SIGN_LORDS[sign_of_planet(chart, first)]
    second_host = SIGN_LORDS[sign_of_planet(chart, second)]
    return first_host == second and second_host == first


def aspect_each_other(chart: Chart, first: str, second: str) -> bool:
    """True if both planets aspect each other. One way is not enough."""
    if first == second:
        return False
    if not aspects_planet(chart, first, second):
        return False
    return aspects_planet(chart, second, first)


def relation_words(chart: Chart, first: str, second: str) -> str:
    """Takes two planets. Gives how they are related, or "" if they are not.

    The words go after the names, such as "share the sign Leo". This is the
    only place that decides what "related" means.
    """
    if same_sign(chart, first, second):
        return f"share the sign {SIGNS[sign_of_planet(chart, first)]}"
    if exchange_signs(chart, first, second):
        return "sit in each other's signs"
    if aspect_each_other(chart, first, second):
        return "aspect each other"
    return ""


def relation_text(chart: Chart, first: str, second: str) -> str:
    """Takes two planets. Gives "Sun and Mars share the sign Leo", or ""."""
    words = relation_words(chart, first, second)
    if not words:
        return ""
    return f"{name_at_start(first)} and {name_in_middle(second)} {words}"


def are_related(chart: Chart, first: str, second: str) -> bool:
    """True if two planets share a sign, exchange signs or aspect each other."""
    return relation_words(chart, first, second) != ""


def name_at_start(planet: str) -> str:
    """Takes a planet. Gives it for the start of a sentence: "The Sun"."""
    if planet in ("Sun", "Moon"):
        return f"The {planet}"
    return planet


def name_in_middle(planet: str) -> str:
    """Takes a planet. Gives it for the middle of a sentence: "the Sun"."""
    if planet in ("Sun", "Moon"):
        return f"the {planet}"
    return planet


def link_text(chart: Chart, first_house: int, second_house: int) -> str:
    """Takes two houses. Gives how their lords are linked, or ""."""
    first = lord_of_house(chart, first_house)
    second = lord_of_house(chart, second_house)
    if first == second:
        return (
            f"{name_at_start(first)} rules both the {ordinal(first_house)} "
            f"and the {ordinal(second_house)} house"
        )
    words = relation_words(chart, first, second)
    if words:
        return (
            f"{name_at_start(first)}, lord of the {ordinal(first_house)}, and "
            f"{name_in_middle(second)}, lord of the {ordinal(second_house)}, "
            f"{words}"
        )
    if chart.planets[first].house == second_house:
        return (
            f"{name_at_start(first)}, lord of the {ordinal(first_house)}, "
            f"sits in the {ordinal(second_house)} house"
        )
    if chart.planets[second].house == first_house:
        return (
            f"{name_at_start(second)}, lord of the {ordinal(second_house)}, "
            f"sits in the {ordinal(first_house)} house"
        )
    return ""


# --- Good and harsh planets, and condition ---------------------------------

def moon_is_waxing(chart: Chart) -> bool:
    """True if the Moon is less than 180 degrees ahead of the Sun."""
    moon = chart.planets["Moon"].point.longitude
    sun = chart.planets["Sun"].point.longitude
    return (moon - sun) % 360 < 180


def good_planets(chart: Chart) -> list[str]:
    """Takes a chart. Gives its natural benefics.

    Always Jupiter and Venus. Also a waxing Moon, and Mercury unless it shares
    a sign with the Sun, Mars, Saturn, Rahu or Ketu.
    """
    names = ["Jupiter", "Venus"]
    if moon_is_waxing(chart):
        names.append("Moon")
    mercury_is_good = True
    for name in SPOILS_MERCURY:
        if same_sign(chart, "Mercury", name):
            mercury_is_good = False
    if mercury_is_good:
        names.append("Mercury")
    return names


def strength_total(chart: Chart, planet: str) -> int:
    """Takes a planet, Sun to Saturn. Gives its "strongest planet" total."""
    return score_planet(chart, planet)["total"]


def planet_for_condition(chart: Chart, planet: str) -> str:
    """Takes any planet. Gives the one whose total is used for it.

    Rahu and Ketu are not scored, so the lord of their sign is used.
    """
    if planet in NODES:
        return SIGN_LORDS[sign_of_planet(chart, planet)]
    return planet


def condition(chart: Chart, planet: str) -> str:
    """Takes any planet. Gives "strong", "medium" or "weak"."""
    total = strength_total(chart, planet_for_condition(chart, planet))
    if total >= STRONG_FROM:
        return "strong"
    if total >= MEDIUM_FROM:
        return "medium"
    return "weak"


def condition_text(chart: Chart, planet: str) -> str:
    """Takes any planet. Gives "Mars is strong (7 points)" for a facts list."""
    level = condition(chart, planet)
    used = planet_for_condition(chart, planet)
    total = points_word(strength_total(chart, used))
    # "The Sun" and "the Moon" take an article, the other planets do not.
    first = name_at_start(planet)
    used_name = name_in_middle(used)
    if used != planet:
        return f"{first} is read through {used_name}, which is {level} ({total})"
    return f"{first} is {level} in the strength table ({total})"


# --- The sky on a date -----------------------------------------------------

def sign_on_date(planet: str, moment: datetime) -> int:
    """Takes a planet and a time. Gives the sign it passes through then."""
    day = ephemeris.julian_day(moment)
    return int(ephemeris.sidereal_longitude(day, planet) // 30) % 12


def ordinals_text(houses: list[int]) -> str:
    """Takes [2, 10]. Gives "2nd and 10th"."""
    names = []
    for house in houses:
        names.append(ordinal(house))
    return join_words(names)
