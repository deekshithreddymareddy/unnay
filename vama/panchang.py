"""The birth panchang: weekday, tithi, nakshatra, yoga and karana.

These are the five parts of the Indian almanac. All of them are taken at the
moment of birth. A printed almanac gives them at sunrise, so it can differ.

Rules: Surya Siddhanta 2.64 (nakshatra), 2.65 (yoga), 2.66 (tithi) and 2.67-69
(karana). The order of the four fixed karanas is from Brihat Samhita 99.
"""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone

from . import ephemeris
from .chart import Chart

# Monday comes first, as in Python's own weekday numbers.
WEEKDAYS = (
    ("Monday", "Somavara"),
    ("Tuesday", "Mangalavara"),
    ("Wednesday", "Budhavara"),
    ("Thursday", "Guruvara"),
    ("Friday", "Shukravara"),
    ("Saturday", "Shanivara"),
    ("Sunday", "Ravivara"),
)

# The first 14 tithis have the same names in both halves of the month.
TITHIS = (
    "Pratipada", "Dwitiya", "Tritiya", "Chaturthi", "Panchami", "Shashthi",
    "Saptami", "Ashtami", "Navami", "Dashami", "Ekadashi", "Dwadashi",
    "Trayodashi", "Chaturdashi",
)
FULL_MOON = "Purnima"
NEW_MOON = "Amavasya"

YOGAS = (
    "Vishkambha", "Priti", "Ayushman", "Saubhagya", "Shobhana", "Atiganda",
    "Sukarma", "Dhriti", "Shula", "Ganda", "Vriddhi", "Dhruva", "Vyaghata",
    "Harshana", "Vajra", "Siddhi", "Vyatipata", "Variyana", "Parigha", "Shiva",
    "Siddha", "Sadhya", "Shubha", "Shukla", "Brahma", "Indra", "Vaidhriti",
)

# These seven repeat eight times in a lunar month.
MOVING_KARANAS = (
    "Bava", "Balava", "Kaulava", "Taitila", "Gara", "Vanija", "Vishti",
)
# These four come once. The number is the half tithi, from 1 to 60.
FIXED_KARANAS = {
    1: "Kimstughna",
    58: "Shakuni",
    59: "Chatushpada",
    60: "Naga",
}

KARANA_DEGREES = 6  # a karana is half a tithi, and a tithi has 12 degrees


@dataclass(frozen=True)
class Panchang:
    weekday: str  # of the Hindu day, from sunrise to sunrise
    weekday_indian: str
    civil_weekday: str  # of the calendar date, from midnight to midnight
    before_sunrise: bool  # True if the Hindu day is still the day before
    tithi_number: int  # 1 to 30, 15 is the full Moon and 30 the new Moon
    tithi: str
    paksha: str  # "Shukla" or "Krishna"
    paksha_meaning: str
    nakshatra: str
    nakshatra_lord: str
    pada: int
    yoga_number: int  # 1 to 27
    yoga: str
    karana_number: int  # 1 to 60, which half tithi of the lunar month
    karana: str
    # On the calendar date of birth, at the birth place, in its own time zone.
    # None if the Sun does not rise or set on that date.
    sunrise: datetime | None
    sunset: datetime | None


def karana_number(sun: float, moon: float) -> int:
    """Takes two longitudes. Gives the half tithi, from 1 to 60."""
    ahead = (moon - sun) % 360
    return int(ahead / KARANA_DEGREES) % 60 + 1


def karana_name(number: int) -> str:
    """Takes a half tithi, from 1 to 60. Gives the name of its karana."""
    if number in FIXED_KARANAS:
        return FIXED_KARANAS[number]
    # Number 2 is the first Bava.
    return MOVING_KARANAS[(number - 2) % 7]


def tithi_name(number: int) -> str:
    """Takes a tithi, from 1 to 30. Gives its name."""
    if number == 15:
        return FULL_MOON
    if number == 30:
        return NEW_MOON
    return TITHIS[(number - 1) % 15]


def yoga_number(sun: float, moon: float) -> int:
    """Takes two longitudes. Gives the nitya yoga, from 1 to 27."""
    total = (sun + moon) % 360
    return int(total * 27 / 360) % 27 + 1


def sun_times(
    chart: Chart, day: date
) -> tuple[datetime | None, datetime | None]:
    """Takes a chart and a calendar date. Gives sunrise and sunset.

    They are for the birth place, in its time zone. Far north or south one can
    be missing, and is None. There the Sun can also set just after midnight, so
    the sunset can come before the sunrise of the same date.
    """
    zone = chart.local_time.tzinfo
    midnight = datetime.combine(day, time(0), zone)
    next_midnight = datetime.combine(day + timedelta(days=1), time(0), zone)
    found = ephemeris.sunrise_and_sunset(
        ephemeris.julian_day(midnight.astimezone(timezone.utc)),
        ephemeris.julian_day(next_midnight.astimezone(timezone.utc)),
        chart.latitude,
        chart.longitude,
    )
    times = []
    for julian_day in found:
        if julian_day is None:
            times.append(None)
        else:
            moment = ephemeris.moment_from_julian_day(julian_day)
            times.append(moment.astimezone(zone))
    return times[0], times[1]


def calculate_panchang(chart: Chart) -> Panchang:
    """Takes a birth chart. Gives its panchang at the moment of birth."""
    sun = chart.planets["Sun"].point.longitude
    moon = chart.planets["Moon"].point

    # Tithi and karana come from one number, so they can never disagree.
    half = karana_number(sun, moon.longitude)
    tithi = (half + 1) // 2
    if tithi <= 15:
        paksha = "Shukla"
        paksha_meaning = "waxing Moon"
    else:
        paksha = "Krishna"
        paksha_meaning = "waning Moon"
    yoga = yoga_number(sun, moon.longitude)

    birth_date = chart.local_time.date()
    sunrise, sunset = sun_times(chart, birth_date)
    # Without a sunrise on that date, the calendar day is used.
    before_sunrise = False
    if sunrise is not None:
        # A typed birth time has no seconds. Someone born in the minute of the
        # sunrise therefore counts as born after it.
        sunrise_minute = sunrise.replace(second=0, microsecond=0)
        before_sunrise = chart.utc_time < sunrise_minute
    civil_day = birth_date.weekday()
    hindu_day = civil_day
    if before_sunrise:
        hindu_day = (civil_day - 1) % 7

    return Panchang(
        weekday=WEEKDAYS[hindu_day][0],
        weekday_indian=WEEKDAYS[hindu_day][1],
        civil_weekday=WEEKDAYS[civil_day][0],
        before_sunrise=before_sunrise,
        tithi_number=tithi,
        tithi=tithi_name(tithi),
        paksha=paksha,
        paksha_meaning=paksha_meaning,
        nakshatra=moon.nakshatra,
        nakshatra_lord=moon.nakshatra_lord,
        pada=moon.pada,
        yoga_number=yoga,
        yoga=YOGAS[yoga - 1],
        karana_number=half,
        karana=karana_name(half),
        sunrise=sunrise,
        sunset=sunset,
    )
