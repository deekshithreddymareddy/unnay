# SPDX-License-Identifier: AGPL-3.0-or-later
"""The days of the larger Hindu festivals for one place.

Each festival belongs to a tithi of a lunar month and to a part of the day,
as in the Dharmasindhu and in today's almanacs: Ram Navami needs the ninth
tithi at midday, Diwali the new Moon in the evening, Karwa Chauth the fourth
at moonrise. The festival is on the day that has more of its tithi in that
part. If two days have all of it, "later" says which one counts. If no day
has any, the day that has the tithi at sunrise counts.

Five follow a rule of their own:
- Makar Sankranti: the day on which the Sun enters Capricorn, or the next one
  if that is after sunset.
- Holika Dahan: the evening with the full Moon. If this evening is in Bhadra
  (the first half of the tithi) and the tithi goes on for three and a half
  quarters of the next daylight, the next evening counts.
- Akshaya Tritiya: the later day, if the tithi lasts there for at least three
  muhurtas (2 h 24 min) after sunrise, or else the day before.
- Raksha Bandhan: the same, and only after Bhadra is over.
- Holi, the day of colours, is the day after Holika Dahan.

Almanacs do not agree on every festival in every year. So a page has to say
that a family follows its own almanac or temple. tests/test_festivals.py
compares four years with published lists.
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta

from . import ephemeris, sky
from .fast_days import (
    bath_day, day_of, fifth_of, moonrise_on, sunrise_of, tithi_spans,
)
from .muhurta import LUNAR_MONTHS, Place, daylight, local_time, lunar_month

SUNRISE = "sunrise"
FORENOON = "forenoon"
MIDDAY = "midday"
AFTERNOON = "afternoon"
SUNSET = "sunset"
EVENING = "evening"
MIDNIGHT = "midnight"
MOONRISE = "moonrise"

SANKRANTI = "Makar Sankranti and Pongal"
HOLI = "Holi"
CAPRICORN = 9
HALF_TITHI = 6  # degrees between the Sun and the Moon
MUHURTAS = 15  # of the daylight, and again of the night
LEAST_MORNING = 3 * 48 / 1440  # three muhurtas, in days
HOLI_QUARTERS = 3.5 / 4  # of the daylight


@dataclass(frozen=True)
class Festival:
    """A festival: its lunar month (counted to the full Moon), its tithi, 1 to
    30, and the part of the day that it needs."""

    name: str
    month: str
    tithi: int
    part: str
    later: bool = True


@dataclass(frozen=True)
class FestivalDay:
    """A festival in one year. The times are local."""

    name: str
    day: date
    part: str
    # When its tithi runs in the part of the day that it needs, or None.
    hours: tuple[datetime, datetime] | None
    # The moonrise of Karwa Chauth, the entry of the Sun for Makar Sankranti,
    # and the end of Bhadra for Holika Dahan and Raksha Bandhan.
    moment: datetime | None = None


AKSHAYA = Festival("Akshaya Tritiya", "Vaishakha", 3, FORENOON)
HOLIKA = Festival("Holika Dahan", "Phalguna", 15, EVENING)
RAKHI = Festival("Raksha Bandhan", "Shravana", 15, SUNRISE)

FESTIVALS = (
    Festival("Vasant Panchami", "Magha", 5, FORENOON),
    Festival("Maha Shivaratri", "Phalguna", 29, MIDNIGHT),
    HOLIKA,
    Festival("Chaitra Navratri, Ugadi and Gudi Padwa", "Chaitra", 1,
             SUNRISE, later=False),
    Festival("Ram Navami", "Chaitra", 9, MIDDAY),
    Festival("Hanuman Jayanti", "Chaitra", 15, SUNRISE, later=False),
    AKSHAYA,
    Festival("Buddha Purnima", "Vaishakha", 15, SUNRISE, later=False),
    Festival("Vat Savitri", "Jyeshtha", 30, AFTERNOON, later=False),
    Festival("Guru Purnima", "Ashadha", 15, SUNRISE, later=False),
    Festival("Hariyali Teej", "Shravana", 3, SUNRISE, later=False),
    Festival("Nag Panchami", "Shravana", 5, SUNRISE, later=False),
    RAKHI,
    Festival("Janmashtami", "Bhadrapada", 23, MIDNIGHT),
    Festival("Ganesh Chaturthi", "Bhadrapada", 4, MIDDAY, later=False),
    Festival("Pitru Paksha begins", "Ashwina", 16, SUNRISE, later=False),
    Festival("Sharad Navratri begins", "Ashwina", 1, SUNRISE, later=False),
    Festival("Durga Ashtami", "Ashwina", 8, SUNRISE, later=False),
    Festival("Dussehra", "Ashwina", 10, AFTERNOON, later=False),
    Festival("Karwa Chauth", "Kartika", 19, MOONRISE, later=False),
    Festival("Dhanteras", "Kartika", 28, EVENING),
    Festival("Diwali", "Kartika", 30, EVENING),
    Festival("Govardhan Puja", "Kartika", 1, SUNRISE, later=False),
    Festival("Bhai Dooj", "Kartika", 2, AFTERNOON),
    Festival("Chhath Puja", "Kartika", 6, SUNSET),
)


# --- Parts of the day --------------------------------------------------------

def part_of(place: Place, day: date, part: str) -> tuple[float, float]:
    """Takes a place, a date and a part of the day. Gives its start and end as
    Julian days. The night belongs to the day before it."""
    sunrise, sunset, _ = daylight(place, day)
    if part == SUNRISE:
        return sunrise, sunset
    if part == FORENOON:
        return sunrise, (sunrise + sunset) / 2
    if part == MIDDAY:
        return fifth_of(place, day, 3)
    if part == AFTERNOON:
        return fifth_of(place, day, 4)
    muhurta = (sunrise_of(place, day + timedelta(days=1)) - sunset) / MUHURTAS
    if part == EVENING:
        return sunset, sunset + 3 * muhurta
    if part == MIDNIGHT:
        return sunset + 7 * muhurta, sunset + 8 * muhurta
    if part == SUNSET:
        return sunset - muhurta / 2, sunset + muhurta / 2
    # Moonrise, in the evening after a full Moon.
    rise = ephemeris.moonrise(
        sunset, sunset + 0.4, place.latitude, place.longitude
    )
    rise = sunset if rise is None else rise
    return rise, rise + 5 / 1440


def shared(first: tuple, second: tuple) -> float:
    """Takes two times with start and end. Gives how long both run."""
    return max(0.0, min(first[1], second[1]) - max(first[0], second[0]))


def day_with(place: Place, festival: Festival, span: tuple) -> date:
    """Takes a festival and the start and end of its tithi. Gives its day."""
    if festival.part == SUNRISE:
        return bath_day(place, span)
    best = bath_day(place, span)
    most = 0.0
    day = day_of(place, span[0])
    while sunrise_of(place, day) < span[1]:
        length = shared(part_of(place, day, festival.part), span)
        # Two days that have the whole part differ by seconds only.
        is_more = length > most + 1 / 1440
        is_equal = most > 0 and abs(length - most) <= 1 / 1440
        if is_more or (is_equal and festival.later):
            best, most = day, length
        day += timedelta(days=1)
    return best


def holika_day(place: Place, span: tuple, bhadra_ends: float) -> date:
    """Takes a full Moon tithi and the end of its first half. Gives the day of
    Holika Dahan (see the top of this file)."""
    first = day_with(place, HOLIKA, span)
    evening = part_of(place, first, EVENING)
    following = first + timedelta(days=1)
    sunrise, sunset, _ = daylight(place, following)
    lasts = span[1] - sunrise
    if bhadra_ends >= evening[1] and (
        lasts >= HOLI_QUARTERS * (sunset - sunrise)
    ):
        return following
    return first


def morning_day(place: Place, end: float) -> date:
    """Takes the time until which a festival can be kept. Gives its last day
    if that has three muhurtas after sunrise, or else the day before."""
    last = day_of(place, end)
    if end - sunrise_of(place, last) >= LEAST_MORNING:
        return last
    return last - timedelta(days=1)


# --- The festivals of a time -------------------------------------------------

def hours_in(place: Place, day: date, part: str, span: tuple):
    """Takes a day, a part of it and a tithi. Gives when both run, or None."""
    begins, ends = part_of(place, day, part)
    begins, ends = max(begins, span[0]), min(ends, span[1])
    if begins >= ends:
        return None
    return local_time(begins, place.zone), local_time(ends, place.zone)


def festival_day(place: Place, festival: Festival, span: tuple) -> FestivalDay:
    """Takes a festival and its tithi. Gives its day and its hours."""
    half = span[0] + (span[1] - span[0]) / 2
    if festival is HOLIKA:
        day = holika_day(place, span, half)
        begins, ends = part_of(place, day, EVENING)
        hours = (local_time(begins, place.zone), local_time(ends, place.zone))
        return FestivalDay(
            festival.name, day, festival.part, hours,
            local_time(half, place.zone),
        )
    if festival is RAKHI:
        day = morning_day(place, span[1])
        begins = max(sunrise_of(place, day), half)
        ends = min(part_of(place, day, EVENING)[1], span[1])
        if ends <= begins:  # Bhadra lasts until late in the evening
            ends = min(span[1], begins + LEAST_MORNING)
        hours = (local_time(begins, place.zone), local_time(ends, place.zone))
        return FestivalDay(
            festival.name, day, festival.part, hours,
            local_time(half, place.zone),
        )
    if festival is AKSHAYA:
        day = morning_day(place, span[1])
    else:
        day = day_with(place, festival, span)
    if festival.part == MOONRISE:
        return FestivalDay(
            festival.name, day, festival.part, None, moonrise_on(place, day)
        )
    return FestivalDay(
        festival.name, day, festival.part,
        hours_in(place, day, festival.part, span),
    )


def sankranti_day(place: Place, moment: datetime) -> FestivalDay:
    """Takes the moment when the Sun enters Capricorn. Gives the day of Makar
    Sankranti."""
    entry = ephemeris.julian_day(moment)
    day = day_of(place, entry)
    if entry > daylight(place, day)[1]:
        day += timedelta(days=1)
    return FestivalDay(
        SANKRANTI, day, FORENOON, None, local_time(entry, place.zone)
    )


def festivals(place: Place, start: date, end: date) -> list[FestivalDay]:
    """Takes a place, its first day and the day after the last one. Gives
    every festival on one of these days, in order."""
    found = []
    since = sunrise_of(place, start) - 3
    until = sunrise_of(place, end) + 3
    for change in sky.sign_changes(
        "Sun", ephemeris.moment_from_julian_day(since),
        ephemeris.moment_from_julian_day(until),
    ):
        if change.sign_index == CAPRICORN:
            found.append(sankranti_day(place, change.moment))
    for number in sorted({item.tithi for item in FESTIVALS}):
        for span in tithi_spans(number, since, until):
            # In the middle of the tithi: tithi 1 begins with the new Moon.
            _, month, extra = lunar_month(
                local_time((span[0] + span[1]) / 2, place.zone), number
            )
            for item in FESTIVALS:
                if extra or item.tithi != number:
                    continue
                if item.month != LUNAR_MONTHS[month]:
                    continue
                day = festival_day(place, item, span)
                found.append(day)
                if item is HOLIKA:
                    found.append(FestivalDay(
                        HOLI, day.day + timedelta(days=1), SUNRISE, None
                    ))
    inside = [item for item in found if start <= item.day < end]
    return sorted(inside, key=lambda item: item.day)
