"""How far a birth time may be wrong before the chart changes.

Many people know their birth time only to the quarter of an hour. This file
looks earlier and later than the given time, and finds the moment at which
the lagna, the D9 lagna, the Moon sign and the birth star become another one.
"""

import math
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from . import ephemeris
from .chart import Chart
from .constants import DASHA_SEQUENCE
from .navamsa import navamsa_sign_index

MINUTE = 1 / 1440  # in days
TINY = MINUTE / 6000  # how exactly a change is found: 0.01 seconds
STAR_DEGREES = 360 / 27
# From this many minutes on, a usual small error of a clock does no harm.
ENOUGH_ROOM = 15


@dataclass(frozen=True)
class Stays:
    """How long one part of the chart stays as it is around the birth."""

    name: str
    since: datetime | None  # full minutes, local time. None: not found
    until: datetime | None

    def room(self, born: datetime) -> int | None:
        """Takes the birth time. Gives how many minutes it may be wrong in
        either direction, or None if no change was found."""
        sides = []
        if self.since is not None:
            sides.append(born - self.since)
        if self.until is not None:
            sides.append(self.until - born)
        if not sides:
            return None
        return max(0, int(min(sides).total_seconds() // 60))


@dataclass(frozen=True)
class TimeCheck:
    """The four parts, and how much ten minutes move the dasha dates."""

    lagna: Stays
    moon_sign: Stays
    star: Stays
    navamsa_lagna: Stays
    dasha_days: int  # that ten minutes move every dasha date


def first_change(
    state: Callable[[float], int], start: float, step: float, limit: float
) -> float | None:
    """Takes what to read at a Julian day, where to begin, and a step in days
    (negative to look back) with a limit.

    Gives the last moment before the first change, or None if
    nothing changes within the limit.
    """
    here = state(start)
    same = start
    for number in range(1, int(limit / abs(step)) + 1):
        other = start + number * step
        if state(other) == here:
            same = other
            continue
        while abs(other - same) > TINY:
            middle = (same + other) / 2
            if state(middle) == here:
                same = middle
            else:
                other = middle
        return same
    return None


def check_birth_time(chart: Chart) -> TimeCheck:
    """Takes a birth chart. Gives how exact its birth time has to be."""
    born = ephemeris.julian_day(chart.utc_time)
    zone = chart.local_time.tzinfo

    def rising(julian_day: float) -> float:
        """Gives the longitude of the lagna at a moment."""
        return ephemeris.sidereal_positions(
            julian_day, chart.latitude, chart.longitude, chart.node_type
        )[1]

    def moon(julian_day: float) -> float:
        """Gives the longitude of the Moon at a moment."""
        return ephemeris.sidereal_longitude(julian_day, "Moon")

    def stays(name: str, state: Callable[[float], int], step: float,
              limit: float) -> Stays:
        """Looks to both sides of the birth. Full minutes, rounded towards
        the birth, so the whole time in between is safe."""
        edges = []
        for direction in (-1, 1):
            edge = first_change(state, born, direction * step, limit)
            if edge is None:
                edges.append(None)
                continue
            minutes = abs(edge - born) / MINUTE
            whole = timedelta(minutes=direction * math.floor(minutes))
            moment = chart.utc_time + whole
            edges.append(moment.astimezone(zone))
        return Stays(name, *edges)

    ten_minutes = (moon(born + 10 * MINUTE) - moon(born)) % 360
    years = dict(DASHA_SEQUENCE)[chart.dasha.birth_lord]
    days = years * chart.dasha.year_days
    return TimeCheck(
        lagna=stays(
            "Lagna", lambda day: int(rising(day) // 30) % 12, 5 * MINUTE, 0.5
        ),
        moon_sign=stays(
            "Moon sign", lambda day: int(moon(day) // 30) % 12, 0.25, 3
        ),
        star=stays(
            "Birth star", lambda day: int(moon(day) / STAR_DEGREES) % 27,
            0.25, 3,
        ),
        navamsa_lagna=stays(
            "D9 lagna", lambda day: navamsa_sign_index(rising(day)), MINUTE,
            0.2,
        ),
        dasha_days=round(ten_minutes / STAR_DEGREES * days),
    )
