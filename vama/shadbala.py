"""Shadbala: the six-fold strength of the seven planets.

Brihat Parashara Hora Shastra 27 names six sources of strength and the total
that each planet needs. The way of counting is that of B. V. Raman, "Graha and
Bhava Balas". All values are in virupas, and 60 virupas are one rupa.

1. place      exaltation, seven divisional charts, odd and even signs, angles,
              thirds of the sign
2. direction  how near the planet is to the angle that suits it
3. time       day and night, the Moon's half of the month, thirds of the day,
              the lords of the year, month, day and hour, the declination
4. movement   how near the planet is to the middle of its backward movement
5. nature     a fixed amount for each planet
6. aspects    a quarter of the helpful looks less the difficult ones

Raman's worked example is one of the tests. The war of two planets (yuddha) is
left out: the books differ about it, and it touches few charts.
"""

import math
from dataclasses import dataclass
from datetime import date, timedelta

from . import ephemeris
from .chart import Chart
from .constants import SIGN_LORDS, SIGNS
from .navamsa import navamsa_sign_index
from .panchang import sun_times
from .planet_rules import EXALTED_IN, MOOLATRIKONA, friendship

PLANETS = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")
RUPA = 60
# What each planet needs, in rupas (Brihat Parashara Hora Shastra 27.32-33).
NEEDED = {
    "Sun": 6.5, "Moon": 6.0, "Mars": 5.0, "Mercury": 7.0, "Jupiter": 6.5,
    "Venus": 5.5, "Saturn": 5.0,
}
PARTS = ("place", "direction", "time", "movement", "nature", "aspects")

# The degree of the sign where a planet is exalted most.
DEEPEST = {
    "Sun": 10, "Moon": 3, "Mars": 28, "Mercury": 15, "Jupiter": 5,
    "Venus": 27, "Saturn": 20,
}
# For a planet in a sign of its own, and of a great friend down to a great
# enemy, in each of the seven charts.
MOOLATRIKONA_SHARE, OWN_SHARE = 45, 30
FRIEND_SHARE = {2: 22.5, 1: 15, 0: 7.5, -1: 3.75, -2: 1.875}

LIKES_EVEN_SIGNS = ("Moon", "Venus")
# The third of the sign, 0 to 2, that suits each planet.
BEST_THIRD = {
    "Sun": 0, "Mars": 0, "Jupiter": 0, "Mercury": 1, "Saturn": 1,
    "Moon": 2, "Venus": 2,
}
# Each planet has no strength of direction at this angle and most of it at the
# opposite one.
WEAKEST_ANGLE = {
    "Sun": "nadir", "Mars": "nadir", "Moon": "midheaven",
    "Venus": "midheaven", "Mercury": "descendant", "Jupiter": "descendant",
    "Saturn": "ascendant",
}
OF_THE_DAY = ("Sun", "Jupiter", "Venus")
THIRDS_OF_DAY = ("Mercury", "Sun", "Saturn")
THIRDS_OF_NIGHT = ("Moon", "Venus", "Mars")
WEEKDAY_LORDS = (  # Monday first, as Python counts
    "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Sun",
)
# The lords of the hours follow each other in this order.
HOUR_ORDER = (
    "Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon",
)
YEAR_LORD, MONTH_LORD, DAY_LORD, HOUR_LORD = 15, 30, 45, 60
# The years here have 360 days and the months 30, counted without a break from
# the creation in the Surya Siddhanta. The lord of a year or month is the lord
# of its first day. On this Wednesday, 714,404,096,640 days after the start, a
# year and a month began.
A_FIRST_DAY = date(1827, 5, 2)
# Mean longitudes at the start of 2000 and their growth in 36,525 days, from
# the Sun's place at the equinox (Meeus, "Astronomical Algorithms", table
# 31.A; for the Sun the Earth's value and 180 degrees).
MEAN_LONGITUDES = {
    "Sun": (280.466457, 36000.7698278), "Mercury": (252.250906, 149474.0722491),
    "Venus": (181.979801, 58519.2130302), "Mars": (355.433, 19141.6964471),
    "Jupiter": (34.351519, 3036.3027748), "Saturn": (50.077444, 1223.5110686),
}
START_OF_2000, CENTURY = 2451545.0, 36525

LIKES_SOUTH = ("Moon", "Saturn")
WIDEST_DECLINATION = 24  # degrees
NATURE = {
    name: RUPA * sevenths / 7
    for name, sevenths in {
        "Sun": 7, "Moon": 6, "Venus": 5, "Jupiter": 4, "Mercury": 3,
        "Mars": 2, "Saturn": 1,
    }.items()
}
# The strength that an aspect gains when it falls in these degrees.
SPECIAL_ASPECTS = {
    "Mars": ((90, 120), (210, 240), 15),
    "Jupiter": ((120, 150), (240, 270), 30),
    "Saturn": ((60, 90), (270, 300), 45),
}


@dataclass(frozen=True)
class Sky:
    """What the count needs to know about the moment. Angles in degrees."""

    longitudes: dict[str, float]  # sidereal, of the seven planets
    declinations: dict[str, float]
    mean: dict[str, float]  # sidereal mean longitudes, of the seven
    ascendant: float
    midheaven: float
    from_midnight: float  # how far the Sun is from its midnight, 0 to 180
    third: int  # which third of the day or the night, 0 to 2
    by_day: bool
    year_lord: str
    month_lord: str
    day_lord: str
    hour_lord: str


@dataclass(frozen=True)
class Strength:
    name: str
    parts: dict[str, float]  # one of PARTS to virupas

    @property
    def rupas(self) -> float:
        return sum(self.parts.values()) / RUPA

    @property
    def needed(self) -> float:
        return NEEDED[self.name]

    @property
    def share(self) -> float:
        """1.0 is just what the planet needs."""
        return self.rupas / self.needed


def arc(first: float, second: float) -> float:
    """The shorter way between two points of the circle, 0 to 180."""
    apart = abs(first - second) % 360
    return min(apart, 360 - apart)


def seven_signs(longitude: float) -> tuple[int, ...]:
    """The sign in D1, D2, D3, D7, D9, D12 and D30 (BPHS 6)."""
    sign, degree = int(longitude // 30) % 12, longitude % 30
    odd = sign % 2 == 0  # Aries, the first sign, is 0
    leo, cancer = 4, 3
    hora = leo if (degree < 15) == odd else cancer
    drekkana = (sign + int(degree // 10) * 4) % 12
    saptamsa = (sign + (0 if odd else 6) + int(degree * 7 / 30)) % 12
    dwadasamsa = (sign + int(degree / 2.5)) % 12
    if odd:
        ends = ((5, 0), (10, 10), (18, 8), (25, 2), (30, 6))
    else:
        ends = ((5, 1), (12, 5), (20, 11), (25, 9), (30, 7))
    trimsamsa = next(target for end, target in ends if degree < end)
    return (
        sign, hora, drekkana, saptamsa, navamsa_sign_index(longitude),
        dwadasamsa, trimsamsa,
    )


def full_friendship(planet: str, other: str, signs: dict[str, int]) -> int:
    """From 2, a great friend, to -2, a great enemy.

    It joins the natural friendship with the one of this chart: a planet in
    the three signs before or after another is its friend here.
    """
    natural = {"friend": 1, "neutral": 0, "enemy": -1}[
        friendship(planet, other)
    ]
    apart = (signs[other] - signs[planet]) % 12
    return natural + (1 if apart in (1, 2, 3, 9, 10, 11) else -1)


def place_strength(name: str, sky: Sky) -> float:
    longitude = sky.longitudes[name]
    signs = {n: int(at // 30) % 12 for n, at in sky.longitudes.items()}
    deepest = SIGNS.index(EXALTED_IN[name]) * 30 + DEEPEST[name]
    total = (180 - arc(longitude, deepest)) / 3

    for number, sign in enumerate(seven_signs(longitude)):
        root, start, end = MOOLATRIKONA[name]
        if (
            number == 0 and SIGNS[sign] == root
            and start <= longitude % 30 < end
        ):
            total += MOOLATRIKONA_SHARE
        elif SIGN_LORDS[sign] == name:
            total += OWN_SHARE
        else:
            lord = SIGN_LORDS[sign]
            total += FRIEND_SHARE[full_friendship(name, lord, signs)]

    for sign in (signs[name], navamsa_sign_index(longitude)):
        even = sign % 2 == 1
        if even == (name in LIKES_EVEN_SIGNS):
            total += 15

    house = (signs[name] - int(sky.ascendant // 30)) % 12 + 1
    total += {1: 60, 2: 30, 0: 15}[house % 3]
    if int(longitude % 30 // 10) == BEST_THIRD[name]:
        total += 15
    return total


def direction_strength(name: str, sky: Sky) -> float:
    weakest = {
        "ascendant": sky.ascendant, "descendant": sky.ascendant + 180,
        "midheaven": sky.midheaven, "nadir": sky.midheaven + 180,
    }[WEAKEST_ANGLE[name]]
    return arc(sky.longitudes[name], weakest) / 3


def helpful_planets(sky: Sky) -> tuple[str, ...]:
    """The planets whose nature is helpful in this chart.

    The Moon counts from the 8th day of its bright half to the 8th day of its
    dark half. Mercury counts when it shares its sign with no difficult planet.
    """
    helpful = ["Jupiter", "Venus"]
    ahead = (sky.longitudes["Moon"] - sky.longitudes["Sun"]) % 360
    if 84 <= ahead < 276:
        helpful.append("Moon")
    at = int(sky.longitudes["Mercury"] // 30)
    if not any(
        int(sky.longitudes[name] // 30) == at
        for name in ("Sun", "Moon", "Mars", "Saturn") if name not in helpful
    ):
        helpful.append("Mercury")
    return tuple(helpful)


def time_strength(name: str, sky: Sky, helpful: tuple[str, ...]) -> float:
    if name == "Mercury":
        total = RUPA
    elif name in OF_THE_DAY:
        total = sky.from_midnight / 3
    else:
        total = RUPA - sky.from_midnight / 3

    light = arc(sky.longitudes["Moon"], sky.longitudes["Sun"]) / 3
    half = light if name in helpful else RUPA - light
    total += 2 * half if name == "Moon" else half

    thirds = THIRDS_OF_DAY if sky.by_day else THIRDS_OF_NIGHT
    if name == "Jupiter" or name == thirds[sky.third]:
        total += RUPA

    total += YEAR_LORD * (name == sky.year_lord)
    total += MONTH_LORD * (name == sky.month_lord)
    total += DAY_LORD * (name == sky.day_lord)
    total += HOUR_LORD * (name == sky.hour_lord)
    return total + declination_strength(name, sky)


def declination_strength(name: str, sky: Sky) -> float:
    north = sky.declinations[name]
    if name == "Mercury":
        north = abs(north)
    elif name in LIKES_SOUTH:
        north = -north
    share = (WIDEST_DECLINATION + north) / (2 * WIDEST_DECLINATION) * RUPA
    return 2 * share if name == "Sun" else share


def movement_strength(name: str, sky: Sky) -> float:
    """The Sun and the Moon have none, as in Raman's tables."""
    if name in ("Sun", "Moon"):
        return 0.0
    if name in ("Mercury", "Venus"):
        fast, slow = sky.mean[name], sky.mean["Sun"]
    else:
        fast, slow = sky.mean["Sun"], sky.mean[name]
    true = sky.longitudes[name]
    # The point halfway between the two, on their nearer side.
    middle = slow + ((true - slow + 180) % 360 - 180) / 2
    return arc(fast, middle) / 3


def aspect(name: str, apart: float) -> float:
    """How strongly a planet looks at a point so many degrees ahead of it."""
    if 30 <= apart < 60:
        value = (apart - 30) / 2
    elif 60 <= apart < 90:
        value = apart - 45
    elif 90 <= apart < 120:
        value = (120 - apart) / 2 + 30
    elif 120 <= apart < 150:
        value = 150 - apart
    elif 150 <= apart < 180:
        value = (apart - 150) * 2
    elif 180 <= apart < 300:
        value = (300 - apart) / 2
    else:
        value = 0.0
    if name in SPECIAL_ASPECTS:
        first, second, more = SPECIAL_ASPECTS[name]
        if any(start <= apart < end for start, end in (first, second)):
            value += more
    return value


def aspect_strength(name: str, sky: Sky, helpful: tuple[str, ...]) -> float:
    total = 0.0
    for other in PLANETS:
        if other == name:
            continue
        apart = (sky.longitudes[name] - sky.longitudes[other]) % 360
        value = aspect(other, apart)
        total += value if other in helpful else -value
    return total / 4


def strengths(sky: Sky) -> dict[str, Strength]:
    helpful = helpful_planets(sky)
    return {
        name: Strength(name, {
            "place": place_strength(name, sky),
            "direction": direction_strength(name, sky),
            "time": time_strength(name, sky, helpful),
            "movement": movement_strength(name, sky),
            "nature": NATURE[name],
            "aspects": aspect_strength(name, sky, helpful),
        })
        for name in PLANETS
    }


def lord_of_period(day: date, length: int) -> str:
    """The lord of the year of 360 days, or month of 30, around this day."""
    since = (day - A_FIRST_DAY).days
    first = day - timedelta(days=since % length)
    return WEEKDAY_LORDS[first.weekday()]


def sky_of(chart: Chart) -> Sky | None:
    """None where the Sun did not rise or set around the birth."""
    birth = chart.local_time
    today = birth.date()
    sunrise, sunset = sun_times(chart, today)
    if sunrise is None or sunset is None or sunset < sunrise:
        return None
    # A day of the almanac lasts from sunrise to sunrise.
    day = today
    if birth < sunrise:
        day = today - timedelta(days=1)
        sunrise, sunset = sun_times(chart, day)
        if sunrise is None or sunset is None or sunset < sunrise:
            return None
    by_day = birth < sunset
    if by_day:
        start, end = sunrise, sunset
    else:
        start, end = sunset, sun_times(chart, day + timedelta(days=1))[0]
        if end is None:
            return None
    third = min(2, int((birth - start) / (end - start) * 3))
    day_lord = WEEKDAY_LORDS[day.weekday()]
    hours = int((birth - sunrise) / timedelta(hours=1))
    hour_lord = HOUR_ORDER[(HOUR_ORDER.index(day_lord) + hours) % 7]

    jd = ephemeris.julian_day(chart.utc_time)
    midheaven, in_the_south, tilt = ephemeris.turning_sky(
        jd, chart.latitude, chart.longitude
    )
    longitudes = {
        name: chart.planets[name].point.longitude for name in PLANETS
    }
    sun = math.radians(longitudes["Sun"] + chart.ayanamsha)
    sun_ascension = math.degrees(math.atan2(
        math.sin(sun) * math.cos(math.radians(tilt)), math.cos(sun)
    ))
    return Sky(
        longitudes=longitudes,
        # As the books do, for the planet's place on the Sun's path.
        declinations={
            name: math.degrees(math.asin(
                math.sin(math.radians(tilt))
                * math.sin(math.radians(longitude + chart.ayanamsha))
            ))
            for name, longitude in longitudes.items()
        },
        mean={
            name: (at + growth * (jd - START_OF_2000) / CENTURY
                   - chart.ayanamsha) % 360
            for name, (at, growth) in MEAN_LONGITUDES.items()
        },
        ascendant=chart.lagna.point.longitude,
        midheaven=midheaven,
        from_midnight=180 - arc(in_the_south, sun_ascension),
        third=third,
        by_day=by_day,
        year_lord=lord_of_period(day, 360),
        month_lord=lord_of_period(day, 30),
        day_lord=day_lord,
        hour_lord=hour_lord,
    )


def shadbala(chart: Chart) -> dict[str, Strength] | None:
    """Takes a birth chart. Gives the strength of each of the seven planets.

    None where the Sun did not rise or set around the birth (far north or
    south), because day and night, and so the third part, have no meaning.
    """
    sky = sky_of(chart)
    return None if sky is None else strengths(sky)
