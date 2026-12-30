"""Asks seven questions about a stretch of months, each in another way.

A report finds its strongest months with one method. Here the same months are
looked at from seven sides, so that a reader sees how many of them agree:

1. mahadasha    the lord of the long period is clearly tied to the topic
2. antardasha   the lord of the shorter period is clearly tied to it
3. moon         one of the two is tied to the same house counted from the Moon
4. division     the two lords are well placed for it in D9 (work: in D10)
5. jupiter      Jupiter in the sky touches the main house or its lord
6. saturn       Saturn in the sky touches the main house or its lord
7. points       Jupiter passes a sign with more than 28 points of the
                sarvashtakavarga

1 and 2: a planet gives the results of its houses in its dasha (Brihat
Parashara Hora Shastra 47). 3: the Moon's sign is read like a second lagna.
4: the divisions are read as in chapters 6 and 7. 5 and 6 together are the
"double transit", a rule of our time. 7: Phaladeepika 23.20. That the seven
are counted, and that four of six months are enough, is our own method. The
count changes no score and no date of a report.
"""

from dataclasses import dataclass

from .ashtakavarga import calculate_ashtakavarga
from .chart import Chart
from .chart_rules import (
    lord_of_house, planet_for_condition, reaches_sign, sign_of_house,
    sign_of_planet, sign_on_date,
)
from .constants import SIGN_LORDS
from .dashamsa import dashamsa_sign_index
from .navamsa import navamsa_sign_index
from .planet_rules import dignity
from .spouse_timing import MOST_MONTHS, Link, Month
from .topic_timing import link_total

KEYS = (
    "mahadasha", "antardasha", "moon", "division", "jupiter", "saturn",
    "points",
)
CLEAR_LINK = 3  # points for a clear tie, as in spouse_timing.py
AVERAGE_POINTS = 28  # of a sign in the sarvashtakavarga
AT_HOME = ("exalted", "moolatrikona", "own", "friend")


@dataclass(frozen=True)
class Look:
    """The answer of one of the seven questions for a stretch of months."""

    key: str
    found: bool
    # The planets or the planet and its sign behind the answer.
    planets: tuple[str, ...] = ()
    signs: tuple[int, ...] = ()
    points: tuple[int, ...] = ()


def in_most(answers: list[bool]) -> bool:
    """True if at least four of six months say yes."""
    return sum(answers) * 6 >= MOST_MONTHS * len(answers)


def tied_from(chart: Chart, planet: str, house_sign: int) -> bool:
    """True if the planet rules the sign, stands in it or aspects it. Rahu
    and Ketu rule no sign and cast no aspect."""
    own = sign_of_planet(chart, planet)
    return (
        SIGN_LORDS[house_sign] == planet or own == house_sign
        or reaches_sign(planet, own, house_sign)
    )


def tied_in_division(
    chart: Chart, planet: str, house: int, sign_index
) -> bool:
    """True if the planet rules or sits in the house of a divisional chart.
    sign_index gives the sign of a longitude in it."""
    lagna = sign_index(chart.lagna.point.longitude)
    sign = (lagna + house - 1) % 12
    place = sign_index(chart.planets[planet].point.longitude)
    return SIGN_LORDS[sign] == planet or place == sign


def at_home_in_d9(chart: Chart, planet: str) -> bool:
    """True if the planet stands in D9 in a sign that suits it. Rahu and Ketu
    are read through the lord of their sign."""
    name = planet_for_condition(chart, planet)
    longitude = chart.planets[name].point.longitude
    sign = navamsa_sign_index(longitude)
    if sign == chart.planets[name].point.sign_index:
        return True
    return dignity(name, sign, 0) in AT_HOME


def touches(planet: str, sky_sign: int, targets: tuple[int, ...]) -> bool:
    """True if a planet in the sky passes or aspects one of the signs."""
    return any(
        sky_sign == target or reaches_sign(planet, sky_sign, target)
        for target in targets
    )


def look_at(
    chart: Chart, months: list[Month], house: int,
    links: dict[str, list[Link]], division: str = "",
) -> list[Look]:
    """Takes a chart, some months in a row, the main house of a topic and the
    links of the planets to it. Gives the seven answers.

    division is "D9" for marriage and "D10" for work: there the house itself
    is read in that chart. Without it, the two lords have to stand well in D9.
    """
    lords = []  # (mahadasha lord, antardasha lord) of each month
    for month in months:
        running = chart.dasha.at(month.middle)
        lords.append(
            (running[0].lord, running[1].lord) if running else ("", "")
        )
    looks = []

    def names(place: int) -> tuple[str, ...]:
        """Gives the lords at this place, each once, in the order of time."""
        return tuple(dict.fromkeys(
            pair[place] for pair in lords if pair[place]
        ))

    for place, key in enumerate(("mahadasha", "antardasha")):
        answers = [
            bool(pair[place]) and link_total(links[pair[place]]) >= CLEAR_LINK
            for pair in lords
        ]
        looks.append(Look(key, in_most(answers), names(place)))

    from_moon = (sign_of_planet(chart, "Moon") + house - 1) % 12

    def of_division(planet: str) -> bool:
        """Answers the fourth question for one planet."""
        if division == "D9":
            return tied_in_division(chart, planet, house, navamsa_sign_index)
        if division == "D10":
            return tied_in_division(chart, planet, house, dashamsa_sign_index)
        return at_home_in_d9(chart, planet)

    every = tuple(dict.fromkeys(names(0) + names(1)))
    tied = tuple(name for name in every if tied_from(chart, name, from_moon))
    answers = [bool(set(pair) & set(tied)) for pair in lords]
    looks.append(Look("moon", in_most(answers), tied or every, (from_moon,)))

    good = tuple(name for name in every if of_division(name))
    if division:
        answers = [bool(set(pair) & set(good)) for pair in lords]
    else:
        answers = [bool(pair[0]) and set(pair) <= set(good) for pair in lords]
    looks.append(Look("division", in_most(answers), good or every))

    lord_sign = sign_of_planet(chart, lord_of_house(chart, house))
    targets = (sign_of_house(chart, house), lord_sign)
    skies = {}
    for planet in ("Jupiter", "Saturn"):
        skies[planet] = [sign_on_date(planet, m.middle) for m in months]
        looks.append(Look(
            planet.lower(),
            in_most([touches(planet, sign, targets) for sign in skies[planet]]),
            (planet,), tuple(dict.fromkeys(skies[planet])),
        ))

    totals = calculate_ashtakavarga(chart).total
    signs = tuple(dict.fromkeys(skies["Jupiter"]))
    looks.append(Look(
        "points",
        in_most([totals[s] > AVERAGE_POINTS for s in skies["Jupiter"]]),
        ("Jupiter",), signs, tuple(totals[sign] for sign in signs),
    ))
    return looks


def count_found(looks: list[Look]) -> int:
    """Gives how many of the seven say yes."""
    return sum(look.found for look in looks)
