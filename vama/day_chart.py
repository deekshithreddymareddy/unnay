# SPDX-License-Identifier: AGPL-3.0-or-later
"""What a birth date shows when nobody knows the time.

The kundli needs the minute of birth, because the lagna changes about every
two hours. But the Moon needs about 54 hours for a sign and a day for a
star. This file follows the Moon and the lagna through a day or a part of
it, so that a visitor sees which rashi and star are possible, and between
which hours each of them holds.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone

from . import ephemeris
from .chart import Chart
from .constants import PLANET_NAMES
from .time_check import MINUTE, first_change

PADA_DEGREES = 360 / 108
MOON_STEP = 60 * MINUTE  # the Moon needs at least five hours for a pada
LAGNA_STEP = 5 * MINUTE
# Parts of the day: the first hour and the hour after the last one.
PARTS = {
    "day": (0, 24), "night": (0, 6), "morning": (6, 12),
    "afternoon": (12, 18), "evening": (18, 24),
}


@dataclass(frozen=True)
class Span:
    """A time in which something keeps one value, in local time."""

    value: int
    start: datetime
    end: datetime


@dataclass(frozen=True)
class DayChart:
    """What holds during a day or a part of it."""

    start: datetime
    end: datetime
    padas: list[Span]  # 0 to 107 for the Moon, four for each star
    stars: list[Span]  # 0 to 26
    signs: list[Span]  # the Moon's sign, 0 to 11
    lagnas: list[Span]  # 0 to 11
    planets: dict[str, list[Span]]  # the sign of all planets but the Moon


def spans_of(
    state: Callable[[float], int], start: datetime, end: datetime, step: float
) -> list[Span]:
    """Takes what to read at a Julian day, two moments and a step in days.
    Gives the times in which the value stays the same, in order."""
    zone = start.tzinfo
    here = ephemeris.julian_day(start.astimezone(timezone.utc))
    last = ephemeris.julian_day(end.astimezone(timezone.utc))
    spans = []
    begin = start
    while True:
        value = state(here)
        edge = first_change(state, here, step, last - here + step)
        if edge is None or edge >= last:
            spans.append(Span(value, begin, end))
            return spans
        moment = ephemeris.moment_from_julian_day(edge).astimezone(zone)
        spans.append(Span(value, begin, moment))
        # A moment behind the change, where the next value holds.
        here, begin = edge + MINUTE / 60, moment


def merged(spans: list[Span], size: int) -> list[Span]:
    """Takes the padas of the Moon and how many of them make one larger part:
    4 for a star, 9 for a sign. Gives the spans of these larger parts."""
    found: list[Span] = []
    for span in spans:
        value = span.value // size
        if found and found[-1].value == value:
            found[-1] = Span(value, found[-1].start, span.end)
        else:
            found.append(Span(value, span.start, span.end))
    return found


def read_day(chart: Chart, part: str = "day") -> DayChart:
    """Takes any chart of that day, for its place and clock, and the name of
    a part of the day (PARTS). Gives what holds then."""
    zone = chart.local_time.tzinfo
    born: date = chart.local_time.date()
    first_hour, after = PARTS[part]
    midnight = datetime.combine(born, time(), zone)
    start = midnight.replace(hour=first_hour)
    if after == 24:
        end = datetime.combine(born + timedelta(days=1), time(), zone)
    else:
        end = midnight.replace(hour=after)

    def pada(day: float) -> int:
        """Gives the pada of the Moon at a Julian day."""
        moon = ephemeris.sidereal_longitude(day, "Moon")
        return int(moon / PADA_DEGREES) % 108

    def lagna(day: float) -> int:
        """Gives the rising sign at a Julian day."""
        rising = ephemeris.sidereal_positions(
            day, chart.latitude, chart.longitude, chart.node_type
        )[1]
        return int(rising // 30) % 12

    def sign_of(name: str) -> Callable[[float], int]:
        """Gives the function that reads the sign of a planet."""
        def sign(day: float) -> int:
            """Gives its sign at a Julian day."""
            planets = ephemeris.sidereal_positions(
                day, chart.latitude, chart.longitude, chart.node_type
            )[2]
            return int(planets[name][0] // 30) % 12
        return sign

    padas = spans_of(pada, start, end, MOON_STEP)
    return DayChart(
        start=start, end=end, padas=padas,
        stars=merged(padas, 4), signs=merged(padas, 9),
        lagnas=spans_of(lagna, start, end, LAGNA_STEP),
        planets={
            name: spans_of(sign_of(name), start, end, 12 * MOON_STEP)
            for name in PLANET_NAMES if name != "Moon"
        },
    )
