# SPDX-License-Identifier: AGPL-3.0-or-later
"""The days of Ekadashi, Purnima and Amavasya for one place.

A tithi begins at any hour, so a rule has to say which day counts. These are
the rules of today's almanacs. Our days for Delhi agree with the lists of two
published almanacs for the whole of 2027 (tests/test_fast_days.py).

Ekadashi, the 11th tithi of each half:
- Normally the day that has the tithi at sunrise. If two sunrises have it,
  the second one.
- The fast is broken in the 12th tithi (Dwadashi). If the 12th is already over
  at the sunrise after that day, families (Smarta) fast one day earlier.
- If no sunrise has the tithi, families fast on the day in which it runs.
- Vaishnavas want a day whose dawn, 96 minutes before sunrise, is free of the
  10th tithi. With the last two rules this can give them the next day. Some
  temples also move a few fasts to Dwadashi (Mahadwadashi). That is not
  counted here, and the page says so.
- The fast is broken on the next day, after the first quarter of the 12th
  tithi (Hari Vasara): in the first fifth of the daylight, or else in the
  fourth fifth, after midday, or else in the last one. It should be done
  before the 12th tithi ends.

Purnima, the full Moon:
- The bath and giving belong to the day that has the tithi at sunrise.
- The fast is on that day too, but on the day before if the tithi began there
  before the midday part (the third fifth of the daylight) was over.

Amavasya, the new Moon:
- The day of the bath and giving has the tithi at sunrise.
- The day for the ancestors (Darsha) has more of the tithi in the afternoon
  part, the fourth fifth of the daylight.

Where no sunrise has a full or new Moon tithi, the day in which it begins
counts.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta

from . import ephemeris, sky
from .muhurta import LUNAR_MONTHS, Place, daylight, local_time, lunar_month

EKADASHI = "ekadashi"
PURNIMA = "purnima"
AMAVASYA = "amavasya"

BRIGHT_ELEVENTH = 11
FULL_MOON = 15
DARK_ELEVENTH = 26
NEW_MOON = 30

TITHI_DEGREES = 12
DEGREES_A_DAY = 360 / 29.530589  # how fast the Moon leaves the Sun, on average
LUNATION = 29.530589
DAWN = 96 / 1440  # Arunodaya: four ghatis before sunrise
FIFTHS = 5
MONDAY = 0
SATURDAY = 5

# The names by lunar month, counted to the full Moon, from Chaitra.
BRIGHT_NAMES = (
    "Kamada", "Mohini", "Nirjala", "Devshayani", "Shravana Putrada",
    "Parivartini", "Papankusha", "Devutthana", "Mokshada", "Pausha Putrada",
    "Jaya", "Amalaki",
)
DARK_NAMES = (
    "Papamochani", "Varuthini", "Apara", "Yogini", "Kamika", "Aja", "Indira",
    "Rama", "Utpanna", "Saphala", "Shattila", "Vijaya",
)
EXTRA_NAMES = ("Padmini", "Parama")  # bright and dark half of an extra month


@dataclass(frozen=True)
class FastDay:
    """A day of fasting, and when the fast is broken on the next day."""

    day: date
    break_from: datetime
    break_until: datetime


@dataclass(frozen=True)
class Ekadashi:
    """One Ekadashi. The times are local."""

    name: str
    month: str  # the lunar month, counted to the full Moon
    bright: bool
    start: datetime
    end: datetime
    fast: FastDay
    vaishnava: FastDay | None  # None if it is the same day


@dataclass(frozen=True)
class MoonTithi:
    """One Purnima or Amavasya. The times are local."""

    month: str  # the lunar month, counted to the full Moon
    extra: bool  # True in an extra month (Adhik Maas)
    start: datetime
    end: datetime
    day: date  # the day of the bath and giving
    other_day: date  # the day of the fast, or of the rite for the ancestors
    moonrise: datetime | None  # on the evening of the fast, only for Purnima


# --- The tithis --------------------------------------------------------------

def moment_at(angle: float, near: float) -> float:
    """Takes an angle from the Sun to the Moon and a Julian day. Gives the
    moment nearest to it when the Moon is that far ahead of the Sun."""
    moment = near
    for _ in range(12):
        left = (angle - sky.moon_ahead(moment) + 180) % 360 - 180
        moment += left / DEGREES_A_DAY
        if abs(left) < 1e-7:
            break
    return moment


def tithi_spans(
    number: int, start: float, end: float
) -> list[tuple[float, float]]:
    """Takes a tithi, 1 to 30, and two Julian days. Gives the start and end of
    each such tithi that touches the time between them."""
    angle = (number - 1) * TITHI_DEGREES
    left = (angle - sky.moon_ahead(start)) % 360
    near = start + left / DEGREES_A_DAY - LUNATION
    spans = []
    while near < end + 2:
        begins = moment_at(angle, near)
        ends = moment_at(angle + TITHI_DEGREES, begins + 1)
        if ends > start and begins < end:
            spans.append((begins, ends))
        near = begins + LUNATION
    return spans


# --- The days ----------------------------------------------------------------

def sunrise_of(place: Place, day: date) -> float:
    """Takes a place and a date. Gives the sunrise as a Julian day."""
    return daylight(place, day)[0]


def day_of(place: Place, moment: float) -> date:
    """Takes a place and a Julian day. Gives the day it belongs to, counted
    from sunrise to sunrise."""
    day = local_time(moment, place.zone).date()
    if moment < sunrise_of(place, day):
        day -= timedelta(days=1)
    return day


def sunrise_days(place: Place, start: float, end: float) -> list[date]:
    """Takes a place and a tithi. Gives the days that have it at sunrise."""
    days = []
    day = day_of(place, start)
    while sunrise_of(place, day) < end:
        if sunrise_of(place, day) >= start:
            days.append(day)
        day += timedelta(days=1)
    return days


def fifth_of(place: Place, day: date, part: int) -> tuple[float, float]:
    """Takes a day and a part of its daylight, 1 to 5. Gives its times."""
    sunrise, sunset, _ = daylight(place, day)
    length = (sunset - sunrise) / FIFTHS
    return sunrise + (part - 1) * length, sunrise + part * length


# --- Ekadashi ----------------------------------------------------------------

def broken_after(place: Place, day: date, twelfth: tuple) -> FastDay:
    """Takes a day of fasting and the start and end of the 12th tithi. Gives
    the day with the time to break the fast."""
    begins, ends = twelfth
    vasara = begins + (ends - begins) / 4
    # Hari Vasara can even last into the fourth or the last fifth of the day.
    first, last = vasara, ends
    for part in (1, 4, 5):
        begin, end = fifth_of(place, day + timedelta(days=1), part)
        if vasara < end:
            first, last = max(begin, vasara), end
            break
    if first < ends < last:
        last = ends
    return FastDay(
        day, local_time(first, place.zone), local_time(last, place.zone)
    )


def family_day(place: Place, eleventh: tuple, twelfth: tuple) -> date:
    """Takes the start and end of the 11th and of the 12th tithi. Gives the
    day on which families fast."""
    days = sunrise_days(place, *eleventh)
    if not days:
        return day_of(place, eleventh[0])
    day = days[-1]
    if twelfth[1] <= sunrise_of(place, day + timedelta(days=1)):
        return day - timedelta(days=1)
    return day


def vaishnava_day(place: Place, eleventh: tuple) -> date:
    """Takes the start and end of the 11th tithi. Gives the day whose dawn is
    free of the 10th: the second of two with the 11th at sunrise."""
    days = sunrise_days(place, *eleventh)
    if len(days) > 1:
        return days[-1]
    day = day_of(place, eleventh[0])
    while sunrise_of(place, day) - DAWN < eleventh[0]:
        day += timedelta(days=1)
    return day


def ekadashi_name(month: int, bright: bool, extra: bool) -> str:
    """Takes a lunar month, 0 to 11, counted to the full Moon. Gives the name
    of its Ekadashi in one half."""
    if extra:
        return EXTRA_NAMES[0 if bright else 1]
    return (BRIGHT_NAMES if bright else DARK_NAMES)[month]


def ekadashis(place: Place, start: date, end: date) -> list[Ekadashi]:
    """Takes a place, its first day and the day after the last one. Gives
    every Ekadashi whose fast is on one of these days, in order."""
    found = []
    since = sunrise_of(place, start) - 3
    until = sunrise_of(place, end) + 1
    for number in (BRIGHT_ELEVENTH, DARK_ELEVENTH):
        bright = number == BRIGHT_ELEVENTH
        for eleventh in tithi_spans(number, since, until):
            twelfth = (
                eleventh[1],
                moment_at(number * TITHI_DEGREES + 12, eleventh[1] + 1),
            )
            day = family_day(place, eleventh, twelfth)
            if not start <= day < end:
                continue
            other = vaishnava_day(place, eleventh)
            begins = local_time(eleventh[0], place.zone)
            _, month, extra = lunar_month(begins, number)
            found.append(Ekadashi(
                name=ekadashi_name(month, bright, extra),
                month=LUNAR_MONTHS[month], bright=bright, start=begins,
                end=local_time(eleventh[1], place.zone),
                fast=broken_after(place, day, twelfth),
                vaishnava=None if other == day else broken_after(
                    place, other, twelfth
                ),
            ))
    return sorted(found, key=lambda item: item.start)


# --- Purnima and Amavasya ----------------------------------------------------

def bath_day(place: Place, span: tuple) -> date:
    """Takes the start and end of a tithi. Gives the day that has it at
    sunrise, the first of two, or else the day in which it begins."""
    days = sunrise_days(place, *span)
    return days[0] if days else day_of(place, span[0])


def full_moon_fast(place: Place, span: tuple) -> date:
    """Takes the start and end of a Purnima. Gives the day of the fast."""
    first = day_of(place, span[0])
    if span[0] < fifth_of(place, first, 3)[1]:
        return first
    return bath_day(place, span)


def ancestors_day(place: Place, span: tuple) -> date:
    """Takes the start and end of an Amavasya. Gives the day with more of it
    in the afternoon part, the first of two equal ones."""
    best = bath_day(place, span)
    most = 0.0
    day = day_of(place, span[0])
    while sunrise_of(place, day) < span[1]:
        begins, ends = fifth_of(place, day, 4)
        shared = min(ends, span[1]) - max(begins, span[0])
        if shared > most:
            best, most = day, shared
        day += timedelta(days=1)
    return best


def moonrise_on(place: Place, day: date) -> datetime | None:
    """Takes a place and a date. Gives the moonrise between noon and midnight
    of that day, or None."""
    sunrise, sunset, _ = daylight(place, day)
    noon = (sunrise + sunset) / 2
    found = ephemeris.moonrise(
        noon, noon + 0.5, place.latitude, place.longitude
    )
    return None if found is None else local_time(found, place.zone)


def moon_tithis(
    kind: str, place: Place, start: date, end: date
) -> list[MoonTithi]:
    """Takes PURNIMA or AMAVASYA, a place, its first day and the day after the
    last one. Gives every such tithi whose bath is on one of these days."""
    number = FULL_MOON if kind == PURNIMA else NEW_MOON
    found = []
    for span in tithi_spans(
        number, sunrise_of(place, start) - 3, sunrise_of(place, end) + 1
    ):
        day = bath_day(place, span)
        if not start <= day < end:
            continue
        begins = local_time(span[0], place.zone)
        _, month, extra = lunar_month(begins, number)
        moonrise = None
        if kind == PURNIMA:
            other = full_moon_fast(place, span)
            moonrise = moonrise_on(place, other)
        else:
            other = ancestors_day(place, span)
        found.append(MoonTithi(
            month=LUNAR_MONTHS[month], extra=extra, start=begins,
            end=local_time(span[1], place.zone), day=day, other_day=other,
            moonrise=moonrise,
        ))
    return found
