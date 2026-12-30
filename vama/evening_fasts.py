# SPDX-License-Identifier: AGPL-3.0-or-later
"""The days of Pradosh and Sankashti Chaturthi for one place.

Both fasts end in the evening, so their day hangs on the evening and not on
the sunrise. These are the rules of today's almanacs. Our days for Delhi agree
with the lists of two published almanacs for the whole of 2027
(tests/test_evening_fasts.py).

Pradosh, the 13th tithi of each half, for Shiva:
- Pradosh kaal is the first fifth of the night, from sunset on.
- The fast is on the day that has the 13th tithi in this time. If two evenings
  have it, the one with more of it counts, and of two equal ones the later.
- If no evening has it, the day counts in which the tithi ends.

Sankashti, the 4th tithi after the full Moon, for Ganesha:
- The fast ends when the Moon has risen, so the day counts that has the tithi
  at moonrise. If two moonrises have it, the first one.
- If no moonrise has it, the day that has it at sunrise counts.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta

from . import ephemeris
from .fast_days import bath_day, day_of, sunrise_of, tithi_spans
from .muhurta import LUNAR_MONTHS, Place, daylight, local_time, lunar_month

PRADOSH = "pradosh"
SANKASHTI = "sankashti"

BRIGHT_THIRTEENTH = 13
DARK_FOURTH = 19
DARK_THIRTEENTH = 28
NIGHT_PARTS = 5
TUESDAY = 1
SAME = 1 / 1440  # a Julian day has 1,440 minutes

# The form of Ganesha for each lunar month, counted to the full Moon, from
# Chaitra, and the one for an extra month.
GANESHA_NAMES = (
    "Bhalachandra", "Vikata", "Ekadanta", "Krishnapingala", "Gajanana",
    "Heramba", "Vighnaraja", "Vakratunda", "Ganadhipa", "Akhuratha",
    "Lambodara", "Dwijapriya",
)
EXTRA_GANESHA = "Vibhuvana"


@dataclass(frozen=True)
class Pradosh:
    """One Pradosh. The times are local."""

    month: str  # the lunar month, counted to the full Moon
    bright: bool
    day: date
    worship_from: datetime  # pradosh kaal, as far as the tithi reaches
    worship_until: datetime
    start: datetime  # of the tithi
    end: datetime


@dataclass(frozen=True)
class Sankashti:
    """One Sankashti Chaturthi. The times are local."""

    name: str  # the form of Ganesha
    month: str
    extra: bool  # True in an extra month (Adhik Maas)
    day: date
    moonrise: datetime | None
    start: datetime
    end: datetime


def pradosh_time(place: Place, day: date) -> tuple[float, float]:
    """Takes a place and a date. Gives the first fifth of the night after
    that day, as two Julian days."""
    sunset = daylight(place, day)[1]
    night = sunrise_of(place, day + timedelta(days=1)) - sunset
    return sunset, sunset + night / NIGHT_PARTS


def days_of(place: Place, span: tuple) -> list[date]:
    """Takes the start and end of a tithi. Gives each day, from sunrise to
    sunrise, that it touches."""
    days = []
    day = day_of(place, span[0])
    while sunrise_of(place, day) < span[1]:
        days.append(day)
        day += timedelta(days=1)
    return days


def pradosh_day(place: Place, span: tuple) -> date:
    """Takes the start and end of a 13th tithi. Gives the day of the fast."""
    days = days_of(place, span)
    best, most = days[-1], 0.0
    for day in days:
        begins, ends = pradosh_time(place, day)
        shared = min(ends, span[1]) - max(begins, span[0])
        if shared > 0 and shared >= most - SAME:
            best, most = day, max(shared, most)
    return best


def pradoshes(place: Place, start: date, end: date) -> list[Pradosh]:
    """Takes a place, its first day and the day after the last one. Gives
    every Pradosh on one of these days, in order."""
    found = []
    since = sunrise_of(place, start) - 3
    until = sunrise_of(place, end) + 1
    for number in (BRIGHT_THIRTEENTH, DARK_THIRTEENTH):
        for span in tithi_spans(number, since, until):
            day = pradosh_day(place, span)
            if not start <= day < end:
                continue
            opens, closes = pradosh_time(place, day)
            if opens < span[1] and closes > span[0]:
                opens, closes = max(opens, span[0]), min(closes, span[1])
            begins = local_time(span[0], place.zone)
            _, month, _ = lunar_month(begins, number)
            found.append(Pradosh(
                month=LUNAR_MONTHS[month],
                bright=number == BRIGHT_THIRTEENTH, day=day,
                worship_from=local_time(opens, place.zone),
                worship_until=local_time(closes, place.zone),
                start=begins, end=local_time(span[1], place.zone),
            ))
    return sorted(found, key=lambda item: item.start)


def moonrise_after(place: Place, day: date) -> datetime | None:
    """Takes a place and a date. Gives the moonrise between midday of that
    day and the next sunrise, or None. Far north it can be after midnight."""
    sunrise, sunset, _ = daylight(place, day)
    found = ephemeris.moonrise(
        (sunrise + sunset) / 2, sunrise_of(place, day + timedelta(days=1)),
        place.latitude, place.longitude,
    )
    return None if found is None else local_time(found, place.zone)


def sankashti_day(place: Place, span: tuple) -> date:
    """Takes the start and end of a 4th tithi of the dark half. Gives the day
    of the fast."""
    begins = local_time(span[0], place.zone)
    ends = local_time(span[1], place.zone)
    for day in days_of(place, span):
        rise = moonrise_after(place, day)
        if rise is not None and begins <= rise < ends:
            return day
    return bath_day(place, span)


def sankashtis(place: Place, start: date, end: date) -> list[Sankashti]:
    """Takes a place, its first day and the day after the last one. Gives
    every Sankashti Chaturthi on one of these days, in order."""
    found = []
    for span in tithi_spans(
        DARK_FOURTH, sunrise_of(place, start) - 3, sunrise_of(place, end) + 1
    ):
        day = sankashti_day(place, span)
        if not start <= day < end:
            continue
        begins = local_time(span[0], place.zone)
        _, month, extra = lunar_month(begins, DARK_FOURTH)
        found.append(Sankashti(
            name=EXTRA_GANESHA if extra else GANESHA_NAMES[month],
            month=LUNAR_MONTHS[month], extra=extra, day=day,
            moonrise=moonrise_after(place, day), start=begins,
            end=local_time(span[1], place.zone),
        ))
    return found
