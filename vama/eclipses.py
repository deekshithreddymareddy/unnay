"""Grahan: the eclipses of the Sun and the Moon, and what a city sees of them.

All times come from Swiss Ephemeris. Custom counts an eclipse only where it
can be seen, and leaves out the faint shade of a penumbral eclipse of the
Moon, which the eye hardly notices. So does this file. Sutak, the quiet hours
before an eclipse, is counted as most almanacs do today: twelve hours before
an eclipse of the Sun and nine before one of the Moon.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import lru_cache

import swisseph as swe

from . import ephemeris

SOLAR = "solar"
LUNAR = "lunar"
TOTAL = "total"
ANNULAR = "annular"
PARTIAL = "partial"
PENUMBRAL = "penumbral"
SUTAK = {SOLAR: timedelta(hours=12), LUNAR: timedelta(hours=9)}
# Houses from the Moon sign in which the custom calls an eclipse a good one.
GOOD_HOUSES = (3, 6, 10, 11)

DAYS_BETWEEN = 10  # two eclipses of one kind are never closer than a month
SAME_ECLIPSE = 0.5  # days between the middle for the world and for a city


@dataclass(frozen=True)
class Eclipse:
    """One eclipse, as it is for the whole Earth. All moments are in UTC."""

    kind: str  # SOLAR or LUNAR
    form: str  # TOTAL, ANNULAR, PARTIAL or PENUMBRAL
    middle: datetime
    longitude: float  # where the darkened Sun or Moon stands, by Lahiri
    # When the dark shadow is on the Moon, as Julian days. For the Sun these
    # times differ from place to place, so they are in Sight only.
    shadow: tuple[float, float] = (0.0, 0.0)

    @property
    def sign_index(self) -> int:
        """The sign of that place, 0 is Aries."""
        return int(self.longitude // 30) % 12

    @property
    def star_index(self) -> int:
        """The nakshatra of that place, 0 is Ashwini."""
        return int(self.longitude * 27 / 360) % 27

    @property
    def counts(self) -> bool:
        """False for a penumbral eclipse, which custom leaves out."""
        return self.form != PENUMBRAL


@dataclass(frozen=True)
class Sight:
    """What one place sees of an eclipse. All moments are in UTC."""

    start: datetime
    middle: datetime
    end: datetime
    covered: int  # percent of the Sun's or the Moon's face, at most 100
    rises: bool  # the eclipse has begun before the Sun or the Moon rises
    sets: bool  # it goes on after they set
    sutak: datetime


def form_of(flags: int) -> str:
    """Takes the flags of the library. Gives the form of the eclipse."""
    if flags & swe.ECL_PENUMBRAL:
        return PENUMBRAL
    if flags & (swe.ECL_TOTAL | swe.ECL_ANNULAR_TOTAL):
        return TOTAL
    if flags & swe.ECL_ANNULAR:
        return ANNULAR
    return PARTIAL


def eclipse_at(kind: str, flags: int, times: tuple) -> Eclipse:
    """Takes the kind, and the flags and times of the library. Gives the
    eclipse."""
    middle = times[0]
    shadow = (0.0, 0.0)
    if kind == LUNAR:
        shadow = (times[2], times[3])
    body = "Sun" if kind == SOLAR else "Moon"
    return Eclipse(
        kind, form_of(flags), ephemeris.moment_from_julian_day(middle),
        ephemeris.sidereal_longitude(middle, body), shadow,
    )


@lru_cache(maxsize=50)
def eclipses_between(start: datetime, end: datetime) -> tuple[Eclipse, ...]:
    """Takes two moments. Gives all eclipses between them in time order, also
    the penumbral ones."""
    first = ephemeris.julian_day(start)
    last = ephemeris.julian_day(end)
    found = []
    for kind, search in (
        (SOLAR, swe.sol_eclipse_when_glob), (LUNAR, swe.lun_eclipse_when),
    ):
        day = first
        while True:
            # ephemeris.py keeps the settings of the library behind this lock.
            with ephemeris._lock:
                ephemeris._prepare()
                flags, times = search(day)[:2]
            if times[0] >= last:
                break
            if times[0] >= first:
                found.append(eclipse_at(kind, flags, times))
            day = times[0] + DAYS_BETWEEN
    return tuple(sorted(found, key=lambda item: item.middle))


@lru_cache(maxsize=500)
def seen_from(
    eclipse: Eclipse, latitude: float, longitude: float
) -> Sight | None:
    """Takes an eclipse and a place. Gives what can be seen there, or None if
    it takes place below the horizon or does not count."""
    if not eclipse.counts:
        return None
    middle = ephemeris.julian_day(eclipse.middle)
    search = swe.sol_eclipse_when_loc
    if eclipse.kind == LUNAR:
        search = swe.lun_eclipse_when_loc
    with ephemeris._lock:
        ephemeris._prepare()
        times, facts = search(middle - 1, (longitude, latitude, 0.0))[1:3]
    if abs(times[0] - middle) > SAME_ECLIPSE:
        return None  # the search went on to a later eclipse
    if eclipse.kind == SOLAR:
        start, end, rise, sinks = times[1], times[4], times[5], times[6]
        covered = facts[2]
    else:
        start, end = eclipse.shadow
        rise, sinks = times[8], times[9]
        covered = facts[0]
    percent = min(100, round(covered * 100))
    if not percent:
        return None  # it lasts less than a minute there
    rises = start < rise < end
    sets = start < sinks < end
    shown_from = rise if rises else start
    shown_to = sinks if sets else end
    if rise >= end or 0 < sinks <= start:
        return None  # of the Moon only the faint shade can be seen here
    best = min(max(times[0], shown_from), shown_to)
    moments = []
    for day in (shown_from, best, shown_to):
        moments.append(ephemeris.moment_from_julian_day(day))
    begins = ephemeris.moment_from_julian_day(start)
    return Sight(
        *moments, percent, rises, sets,
        begins - SUTAK[eclipse.kind],
    )


def good_rashis(eclipse: Eclipse) -> list[int]:
    """Takes an eclipse. Gives the Moon signs for which the custom calls it a
    good one: it falls in the 3rd, 6th, 10th or 11th sign from them."""
    signs = []
    for house in GOOD_HOUSES:
        signs.append((eclipse.sign_index - house + 1) % 12)
    return sorted(signs)
