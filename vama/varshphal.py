"""The annual chart (varshphal): the sky when the Sun comes back to its place.

1. The year of life begins when the Sun has the same sidereal longitude as at
   birth. The chart of that moment is cast for the place of birth.
2. The Muntha is the birth lagna moved on by one sign for each completed year.
3. Five planets stand for the office of ruler of the year (varshesh): the
   lords of the Muntha, of the birth lagna and of the year's lagna, the
   triplicity lord of the year's lagna, and the lord of the Sun's sign by day
   or of the Moon's sign by night. Of those that see the year's lagna, the
   strongest rules. If none sees it, the lord of the Muntha rules.
4. The Moon hands the office on to the lord of its sign.
5. The strength has five parts (panchavargiya bala), at most 20 points.
6. The Mudda dasha is the Vimshottari order pressed into one year.

Points 1 to 5 follow the Hayanaratna of Balabhadra (17th century, edited by
M. Gansten, Brill 2020), chapters 2.5 and 5.1, 5.7, 5.8 and 5.9. The points
for a friend's, a neutral and an enemy's place are those that it quotes from
the Samjnatantra (1.40) of the Tajika Neelakanthi. It does not say there which
planets are friends; we use the natural friendships of planet_rules.py. Of the
several answers it gives when no planet sees the lagna, and when the Moon is
chosen, we use the simplest. Point 6 is the usual practice of today and is not
in that book. The tables were compared with those of PyJHora 5.0.8.5.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from . import ephemeris, sky
from .chart import Chart, calculate_chart
from .constants import DASHA_CYCLE_YEARS, DASHA_SEQUENCE, SIGN_LORDS
from .planet_rules import friendship

STAR_YEAR = 365.25636  # days from one return of the Sun to the next
ONE_SECOND = 1 / 86400
STAR_LENGTH = 360 / 27

# The five planets of each sign with the degrees that each holds (hadda).
HADDA = (
    (("Jupiter", 6), ("Venus", 6), ("Mercury", 8), ("Mars", 5), ("Saturn", 5)),
    (("Venus", 8), ("Mercury", 6), ("Jupiter", 8), ("Saturn", 5), ("Mars", 3)),
    (("Mercury", 6), ("Venus", 6), ("Jupiter", 5), ("Mars", 7), ("Saturn", 6)),
    (("Mars", 7), ("Venus", 6), ("Mercury", 6), ("Jupiter", 7), ("Saturn", 4)),
    (("Jupiter", 6), ("Venus", 5), ("Saturn", 7), ("Mercury", 6), ("Mars", 6)),
    (("Mercury", 7), ("Venus", 10), ("Jupiter", 4), ("Mars", 7),
     ("Saturn", 2)),
    (("Saturn", 6), ("Mercury", 8), ("Jupiter", 7), ("Venus", 7), ("Mars", 2)),
    (("Mars", 7), ("Venus", 4), ("Mercury", 8), ("Jupiter", 5), ("Saturn", 6)),
    (("Jupiter", 12), ("Venus", 5), ("Mercury", 4), ("Mars", 5),
     ("Saturn", 4)),
    (("Mercury", 7), ("Jupiter", 7), ("Venus", 8), ("Saturn", 4), ("Mars", 4)),
    (("Mercury", 7), ("Venus", 6), ("Jupiter", 7), ("Mars", 5), ("Saturn", 5)),
    (("Venus", 12), ("Jupiter", 4), ("Mercury", 3), ("Mars", 9),
     ("Saturn", 2)),
)
# The lords of the 36 thirds of a sign repeat in this order, from Aries on.
DECAN_ORDER = (
    "Mars", "Sun", "Venus", "Mercury", "Moon", "Saturn", "Jupiter",
)
# The triplicity lords of the signs, from Aries on.
TRIPLICITY_BY_DAY = (
    "Sun", "Venus", "Saturn", "Venus", "Jupiter", "Moon",
    "Mercury", "Mars", "Saturn", "Mars", "Jupiter", "Moon",
)
TRIPLICITY_BY_NIGHT = (
    "Jupiter", "Moon", "Mercury", "Mars", "Sun", "Venus",
    "Saturn", "Venus", "Saturn", "Mars", "Jupiter", "Moon",
)
# The degree of the zodiac opposite to each planet's highest point.
LOWEST = {
    "Sun": 190, "Moon": 213, "Mars": 118, "Mercury": 345, "Jupiter": 275,
    "Venus": 177, "Saturn": 20,
}
# The most points of four of the five parts, before the sum is divided by 4.
SIGN_POINTS, HADDA_POINTS, DECAN_POINTS, NINTH_POINTS = 30, 15, 10, 5
SHARE = {"own": 1.0, "friend": 0.75, "neutral": 0.5, "enemy": 0.25}
# Above these points of 20 the strength is called middle, and then full.
MIDDLE_FROM, FULL_FROM = 6, 12

# From a planet to the lagna, counted with both ends: these see nothing.
BLIND = (2, 6, 8, 12)

OFFICES = ("muntha", "year_lagna", "birth_lagna", "triplicity", "light")


@dataclass(frozen=True)
class Candidate:
    """One of the five offices and the planet that holds it."""
    office: str  # one of OFFICES
    planet: str
    strength: float  # 0 to 20
    sees: bool  # whether it sees the lagna of the year


@dataclass(frozen=True)
class ShortPeriod:
    """One period of the Mudda dasha."""
    lord: str
    start: datetime  # UTC, as is the end
    end: datetime


@dataclass(frozen=True)
class AnnualChart:
    """One year of life in the annual tradition."""
    chart: Chart  # for the moment of the return, at the place of birth
    start: datetime  # UTC
    end: datetime  # the next return
    years: int  # completed years of life at the start
    muntha_sign: int  # 0 for Aries
    muntha_house: int  # counted from the birth lagna
    by_day: bool
    candidates: tuple[Candidate, ...]
    ruler: str
    ruler_strength: float
    handed_on: bool  # True when the Moon was chosen and gave the office away
    unseen: bool  # True when none of the five saw the lagna
    periods: tuple[ShortPeriod, ...]


def sun_return(chart: Chart, start: datetime) -> tuple[datetime, int]:
    """Takes a chart and a moment. Gives the next moment after it when the
    Sun stands where it stood at birth, and the completed years of life then.
    """
    birth = ephemeris.julian_day(chart.utc_time)
    goal = chart.planets["Sun"].point.longitude
    begin = ephemeris.julian_day(sky.to_utc(start))
    years = int((begin - birth) // STAR_YEAR)
    while True:
        # The Sun is never more than about a day away from this guess.
        low = birth + years * STAR_YEAR - 3
        high = low + 6
        while high - low > ONE_SECOND:
            middle = (low + high) / 2
            ahead = ephemeris.sidereal_longitude(middle, "Sun") - goal
            if (ahead + 180) % 360 - 180 < 0:
                low = middle
            else:
                high = middle
        if years >= 1 and high >= begin:
            return ephemeris.moment_from_julian_day(high), years
        years += 1


def relation(planet: str, lord: str) -> str:
    """Gives "own", or how the planet sees the lord of its place."""
    if planet == lord:
        return "own"
    return friendship(planet, lord)


def hadda_lord(sign: int, degree: float) -> str:
    """Takes a sign (0 for Aries) and a degree in it. Gives its hadda lord."""
    reached = 0
    for planet, degrees in HADDA[sign]:
        reached += degrees
        if degree < reached:
            return planet
    return HADDA[sign][-1][0]


def decan_lord(sign: int, degree: float) -> str:
    """Takes a sign and a degree in it. Gives the lord of that third."""
    return DECAN_ORDER[(sign * 3 + int(degree // 10)) % 7]


def ninth_lord(longitude: float) -> str:
    """Takes a longitude. Gives the lord of the sign of its ninth part."""
    return SIGN_LORDS[int(longitude // (30 / 9)) % 12]


def five_parts(planet: str, longitude: float) -> dict[str, float]:
    """Takes a planet, Sun to Saturn, and its longitude. Gives the five
    parts of its strength before they are added and divided by four."""
    sign = int(longitude // 30)
    degree = longitude % 30
    from_lowest = abs((longitude - LOWEST[planet] + 180) % 360 - 180)
    return {
        "sign": SIGN_POINTS * SHARE[relation(planet, SIGN_LORDS[sign])],
        "exaltation": from_lowest / 9,
        "hadda": HADDA_POINTS * SHARE[
            relation(planet, hadda_lord(sign, degree))
        ],
        "decan": DECAN_POINTS * SHARE[
            relation(planet, decan_lord(sign, degree))
        ],
        "ninth": NINTH_POINTS * SHARE[relation(planet, ninth_lord(longitude))],
    }


def strength(planet: str, longitude: float) -> float:
    """Takes a planet and its longitude. Gives its strength, 0 to 20."""
    return sum(five_parts(planet, longitude).values()) / 4


def strength_class(points: float) -> str:
    """Takes a strength. Gives "full", "middle" or "little"."""
    if points > FULL_FROM:
        return "full"
    if points > MIDDLE_FROM:
        return "middle"
    return "little"


def sees_lagna(chart: Chart, planet: str) -> bool:
    """True if a planet sees the lagna in the Tajika way, by whole signs."""
    from_planet = (
        chart.lagna.point.sign_index
        - chart.planets[planet].point.sign_index
    ) % 12 + 1
    return from_planet not in BLIND


def is_day(chart: Chart) -> bool:
    """True if the Sun stands above the horizon in this chart."""
    ahead = (
        chart.planets["Sun"].point.longitude - chart.lagna.point.longitude
    ) % 360
    return ahead > 180


def find_candidates(chart: Chart, birth: Chart, muntha: int,
                    by_day: bool) -> tuple[Candidate, ...]:
    """Takes the year's chart, the birth chart, the sign of the Muntha and
    whether the year began by day. Gives the five offices, in the order of
    OFFICES."""
    lagna = chart.lagna.point.sign_index
    triplicity = TRIPLICITY_BY_DAY if by_day else TRIPLICITY_BY_NIGHT
    light = chart.planets["Sun" if by_day else "Moon"].point.sign_index
    planets = (
        SIGN_LORDS[muntha], SIGN_LORDS[lagna],
        SIGN_LORDS[birth.lagna.point.sign_index], triplicity[lagna],
        SIGN_LORDS[light],
    )
    found = []
    for office, planet in zip(OFFICES, planets):
        longitude = chart.planets[planet].point.longitude
        found.append(Candidate(
            office, planet, strength(planet, longitude),
            sees_lagna(chart, planet),
        ))
    return tuple(found)


def choose_ruler(candidates: tuple[Candidate, ...]) -> Candidate:
    """Takes the five offices. Gives the one that rules the year.

    Of equal strengths the planet with more offices rules, then the office
    that stands first in OFFICES. Without any planet that sees the lagna the
    lord of the Muntha rules.
    """
    seeing = [one for one in candidates if one.sees]
    if not seeing:
        return candidates[0]
    held = [one.planet for one in candidates]
    return max(
        seeing, key=lambda one: (one.strength, held.count(one.planet)),
    )


def mudda_periods(birth: Chart, start: datetime, end: datetime,
                  years: int) -> tuple[ShortPeriod, ...]:
    """Takes the birth chart, the two ends of a year of life and the years
    completed at its start. Gives the short periods of that year.

    The first lord is that of the birth star, moved on by one for each year.
    Of its period the same share has passed as of the star at birth, and
    that share comes at the end of the year.
    """
    longitude = birth.planets["Moon"].point.longitude
    star, inside = divmod(longitude, STAR_LENGTH)
    passed = inside / STAR_LENGTH
    first = (int(star) + years) % 9
    whole = end - start
    periods = []
    begin = start
    for number in range(10):
        lord, dasha_years = DASHA_SEQUENCE[(first + number) % 9]
        share = dasha_years / DASHA_CYCLE_YEARS
        if number == 0:
            share *= 1 - passed
        elif number == 9:
            share *= passed
        finish = begin + whole * share
        if number == 9:
            finish = end
        if finish > begin:
            periods.append(ShortPeriod(lord, begin, finish))
        begin = finish
    return tuple(periods)


def annual_chart(birth: Chart, after: datetime) -> AnnualChart:
    """Takes a birth chart and a moment. Gives the year of life that begins
    with the next return of the Sun after that moment."""
    start, years = sun_return(birth, after)
    end, _ = sun_return(birth, start + timedelta(days=30))
    chart = calculate_chart(
        start.astimezone(timezone.utc).replace(tzinfo=None),
        birth.latitude, birth.longitude, utc_offset=timedelta(0),
        node_type=birth.node_type,
    )
    muntha = (birth.lagna.point.sign_index + years) % 12
    by_day = is_day(chart)
    candidates = find_candidates(chart, birth, muntha, by_day)
    chosen = choose_ruler(candidates)
    ruler = chosen.planet
    if ruler == "Moon":
        ruler = SIGN_LORDS[chart.planets["Moon"].point.sign_index]
    return AnnualChart(
        chart=chart, start=start, end=end, years=years, muntha_sign=muntha,
        muntha_house=years % 12 + 1, by_day=by_day, candidates=candidates,
        ruler=ruler,
        ruler_strength=strength(
            ruler, chart.planets[ruler].point.longitude
        ),
        handed_on=ruler != chosen.planet,
        unseen=not any(one.sees for one in candidates),
        periods=mudda_periods(birth, start, end, years),
    )


def running_year(birth: Chart, moment: datetime) -> AnnualChart:
    """Takes a birth chart and a moment. Gives the year of life in which it
    lies. The person must be at least one year old then."""
    # Two returns can lie some minutes more or less than a year apart.
    year = annual_chart(birth, moment - timedelta(days=STAR_YEAR + 1))
    if year.end <= moment:
        year = annual_chart(birth, moment - timedelta(days=STAR_YEAR - 1))
    return year
