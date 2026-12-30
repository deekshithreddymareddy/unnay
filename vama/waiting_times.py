"""The times of a year in which many families hold no wedding.

- Kharmas: the Sun in Sagittarius or Pisces (kharmas.py).
- Chaturmas: from Devshayani Ekadashi to Devutthana Ekadashi, about four
  months in which Vishnu is said to sleep.
- Pitru Paksha: the dark half of the month before Navratri, for the
  ancestors.
- Holashtak: the eight days before Holi, a custom of the North.
- Adhik maas: an extra lunar month. Muhurta Chintamani 1.34 (muhurta.py).
- Jupiter or Venus hidden by the Sun, with the limits of planet_rules.py.
  Muhurta Chintamani 1.46-47.
- Jupiter in Leo, the Simhastha Guru. Muhurta Chintamani 1.49-51: in its
  first part (the four quarters of Magha and the first of Purva Phalguni) no
  wedding is held anywhere; in the rest of Leo only the land between the Ganga
  and the Godavari waits, and a few old lands such as Kalinga; and while the
  Sun is in Aries nobody has to wait.

Our wedding dates (wedding_year.py) keep all of them but two. Holashtak has no
verse in our two books, and Jupiter in Leo only takes points away, because
families and almanacs differ. The pages mark those dates instead.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from functools import lru_cache

from . import ephemeris
from .fast_days import (
    BRIGHT_ELEVENTH, NEW_MOON, ancestors_day, day_of,
    ekadashis, sunrise_of, sunrise_days, tithi_spans,
)
from .festivals import HOLIKA, festivals
from .muhurta import JUPITER_IN_LEO, Place, local_time, lunar_month
from .planet_rules import (
    COMBUST_WITHIN, COMBUST_WITHIN_RETROGRADE, degrees_apart,
)

ARIES = 0
LEO = (120.0, 150.0)
EARLY, LATER = "early", "later"  # the two parts of Leo
ONE_SECOND = 1 / 86400
BRIGHT_EIGHTH = 8
FIRST_TITHI = 1


@dataclass(frozen=True)
class Span:
    """One waiting time that begins and ends at a moment, both in UTC."""

    start: datetime
    end: datetime


@dataclass(frozen=True)
class Days:
    """One waiting time that is counted in whole days, the last one
    included."""

    first: date
    last: date


# --- Times that follow a planet ----------------------------------------------

def spans_where(
    is_so: Callable[[float], bool], start: datetime, end: datetime,
    longest: int,
) -> list[Span]:
    """Takes a question about a Julian day, two moments and the most days that
    the answer can stay "yes". Gives every time with "yes" that touches the
    days between them, in full length, to the second."""
    first = ephemeris.julian_day(start) - longest
    last = ephemeris.julian_day(end) + longest
    changes = []
    before, was = first, is_so(first)
    while before < last:
        after = before + 1
        now = is_so(after)
        if now != was:
            low, high = before, after
            while high - low > ONE_SECOND:
                middle = (low + high) / 2
                if is_so(middle) == was:
                    low = middle
                else:
                    high = middle
            changes.append((high, now))
        before, was = after, now
    spans = []
    for (begins, starts), (ends, _) in zip(changes, changes[1:]):
        if not starts:
            continue
        span = Span(ephemeris.moment_from_julian_day(begins),
                    ephemeris.moment_from_julian_day(ends))
        if span.start < end and span.end > start:
            spans.append(span)
    return spans


def is_hidden(planet: str, moment: float) -> bool:
    """Takes "Jupiter" or "Venus" and a Julian day. True if the planet is too
    close to the Sun to be seen."""
    sun = ephemeris.sidereal_longitude(moment, "Sun")
    place, speed = ephemeris.longitude_and_speed(moment, planet)
    limit = COMBUST_WITHIN[planet]
    if speed < 0:
        limit = COMBUST_WITHIN_RETROGRADE.get(planet, limit)
    return degrees_apart(place, sun) <= limit


def hidden_times(planet: str, start: datetime, end: datetime) -> list[Span]:
    """Takes "Jupiter" or "Venus" and two moments. Gives the times in which it
    is hidden by the Sun."""
    return spans_where(
        lambda moment: is_hidden(planet, moment), start, end, 90
    )


def jupiter_between(
    limits: tuple[float, float], start: datetime, end: datetime
) -> list[Span]:
    """Takes two places in the zodiac and two moments. Gives the times in
    which Jupiter stands between these places."""
    def is_there(moment: float) -> bool:
        """True if Jupiter is there at this Julian day."""
        place = ephemeris.sidereal_longitude(moment, "Jupiter")
        return limits[0] <= place < limits[1]

    return spans_where(is_there, start, end, 400)


@lru_cache(maxsize=20)
def leo_times(start: datetime, end: datetime) -> tuple[Span, ...]:
    """Takes two moments. Gives the times with Jupiter in Leo."""
    return tuple(jupiter_between(LEO, start, end))


@lru_cache(maxsize=20)
def early_leo_times(start: datetime, end: datetime) -> tuple[Span, ...]:
    """Takes two moments. Gives the times with Jupiter in the first part of
    Leo, in which the old book holds no wedding anywhere."""
    return tuple(jupiter_between(JUPITER_IN_LEO, start, end))


@lru_cache(maxsize=2000)
def leo_part(place: Place, day: date) -> str:
    """Takes a place and a day. Gives EARLY or LATER if Jupiter is in Leo and
    the Sun not in Aries, else "". Like muhurta.py it counts at midday."""
    noon = sunrise_of(place, day) + 0.25
    jupiter = ephemeris.sidereal_longitude(noon, "Jupiter")
    if not LEO[0] <= jupiter < LEO[1]:
        return ""
    if int(ephemeris.sidereal_longitude(noon, "Sun") // 30) == ARIES:
        return ""
    return EARLY if jupiter < JUPITER_IN_LEO[1] else LATER


# --- Times that follow the Moon ----------------------------------------------

def chaturmas(place: Place, year: int) -> Days:
    """Takes a place and a year. Gives its Chaturmas: from the day of
    Devshayani Ekadashi to the day of Devutthana Ekadashi."""
    days = {
        item.name: item.fast.day
        for item in ekadashis(place, date(year, 6, 1), date(year, 12, 15))
    }
    return Days(days["Devshayani"], days["Devutthana"])


def pitru_paksha(place: Place, year: int) -> Days:
    """Takes a place and a year. Gives its Pitru Paksha: from the day after
    the full Moon to the new Moon of the ancestors."""
    first = next(
        item.day
        for item in festivals(place, date(year, 8, 25), date(year, 10, 15))
        if item.name == "Pitru Paksha begins"
    )
    begins = sunrise_of(place, first)
    moon = next(
        span for span in tithi_spans(NEW_MOON, begins, begins + 20)
        if span[0] > begins
    )
    return Days(first, ancestors_day(place, moon))


def holashtak(place: Place, year: int) -> Days:
    """Takes a place and a year. Gives its Holashtak: from the eighth tithi of
    the bright half to the evening of Holika Dahan."""
    last = next(
        item.day
        for item in festivals(place, date(year, 2, 10), date(year, 4, 15))
        if item.name == HOLIKA.name
    )
    evening = sunrise_of(place, last)
    eighth = [
        span for span in tithi_spans(BRIGHT_EIGHTH, evening - 12, evening)
    ][-1]
    days = sunrise_days(place, *eighth)
    return Days(days[0] if days else day_of(place, eighth[0]), last)


def extra_months(place: Place, start: date, end: date) -> list[Span]:
    """Takes a place and two days. Gives every extra month that touches the
    time between them, from new Moon to new Moon."""
    begins, ends = sunrise_of(place, start), sunrise_of(place, end)
    firsts = tithi_spans(FIRST_TITHI, begins - 32, ends + 32)
    found = []
    for (moment, _), (following, _) in zip(firsts, firsts[1:]):
        middle = local_time(moment + 10, place.zone)
        _, _, is_extra = lunar_month(middle, BRIGHT_ELEVENTH)
        if is_extra and following > begins and moment < ends:
            found.append(Span(ephemeris.moment_from_julian_day(moment),
                              ephemeris.moment_from_julian_day(following)))
    return found


def next_extra_month(place: Place, day: date) -> Span:
    """Takes a place and a day. Gives the extra month that runs on it, or the
    next one. There is one about every 33 months."""
    return extra_months(place, day, day + timedelta(days=1100))[0]
