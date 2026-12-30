"""One day of one Moon sign: where the Moon stands, counted from it.

This is the daily rashifal in its oldest form. The Moon stays in a sign for
about two and a quarter days, and the old books give a word for each of the
twelve places counted from the birth Moon (Phaladeepika 26.12). Helpful are 1,
3, 6, 7, 10 and 11 (Phaladeepika 26.2-4 and Muhurta Chintamani 4.1-4). The
places 2, 5 and 9 are good only in the bright half of the month for Muhurta
Chintamani, and are called mixed here. 4, 8 and 12 are called quiet.

A day runs from midnight to midnight in India. A sign that the Moon leaves
before 6 AM or enters after 10 PM is left out for the rashis, because hardly
anybody is awake for it.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from functools import lru_cache
from zoneinfo import ZoneInfo

from . import ephemeris, sky
from .meanings.moon_day import MOON_DAY, DayMeaning
from .muhurta import CLOSED_MOON, GOOD_MOON, LOW_MOON, STAR_KINDS
from .planet_rules import count_houses

ZONE = ZoneInfo("Asia/Kolkata")
HELPFUL, MIXED, QUIET = "helpful", "mixed", "quiet"
STAR = 360 / 27
WAKES, SLEEPS = 6, 22  # hours of the clock


@dataclass(frozen=True)
class MoonPart:
    """A part of a day in which the Moon stays in one sign."""

    sign_index: int
    start: datetime  # in India
    end: datetime


@dataclass(frozen=True)
class RashiPart:
    """The same part, seen from one Moon sign."""

    part: MoonPart
    house: int
    level: str  # HELPFUL, MIXED or QUIET
    meaning: DayMeaning
    alone: bool  # True if the day has no other part


def midnight(day: date) -> datetime:
    """Takes a date. Gives its first moment in India."""
    return datetime(day.year, day.month, day.day, tzinfo=ZONE)


@lru_cache(maxsize=64)
def moon_parts(day: date) -> tuple[MoonPart, ...]:
    """Takes a date. Gives the one or two signs of the Moon on that day."""
    stays = sky.stays("Moon", midnight(day), midnight(day + timedelta(days=1)))
    return tuple(
        MoonPart(stay.sign_index, stay.start.astimezone(ZONE),
                 stay.end.astimezone(ZONE))
        for stay in stays
    )


def level_of(house: int) -> str:
    """Takes the Moon's place from the birth Moon. Gives its level."""
    if house in GOOD_MOON:
        return HELPFUL
    if house in LOW_MOON or house == CLOSED_MOON:
        return QUIET
    return MIXED


def rashi_parts(sign_index: int, day: date) -> list[RashiPart]:
    """Takes a Moon sign, 0 = Aries, and a date. Gives the day for it."""
    wakes = midnight(day) + timedelta(hours=WAKES)
    sleeps = midnight(day) + timedelta(hours=SLEEPS)
    parts = [part for part in moon_parts(day)
             if part.end > wakes and part.start < sleeps]
    found = []
    for part in parts:
        house = count_houses(sign_index, part.sign_index)
        found.append(RashiPart(
            part, house, level_of(house), MOON_DAY[house], len(parts) == 1,
        ))
    return found


@lru_cache(maxsize=64)
def star_kind(day: date) -> tuple[int, str]:
    """Takes a date. Gives the Moon's star at noon in India, 0 to 26, and its
    kind, such as "fixed" (Muhurta Chintamani 2.2-2.8)."""
    noon = ephemeris.julian_day(sky.to_utc(
        midnight(day) + timedelta(hours=12)
    ))
    star = int(ephemeris.sidereal_longitude(noon, "Moon") // STAR)
    for kind, stars in STAR_KINDS.items():
        if star in stars:
            return star, kind
    raise ValueError(f"The star {star} has no kind.")
