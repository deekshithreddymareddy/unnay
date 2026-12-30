"""The birth panchang, sunrise and sunset.

Expected values are copied from published almanacs, never from our own output.
tests/test_against_pyjhora.py compares the same things with PyJHora.
"""

import math
from datetime import date, datetime, timedelta, timezone

import pytest

from made_up_charts import main_chart
from test_against_pyjhora import CHART_NAMES, REFERENCES, our_chart
from vama import calculate_chart, ephemeris
from vama.panchang import (
    YOGAS, calculate_panchang, karana_name, karana_number, sun_times,
    tithi_name, yoga_number,
)

MINUTE = timedelta(minutes=1)
INDIA = timedelta(hours=5, minutes=30)


def saved_chart(name):
    """Takes a name from reference.json. Gives that chart from our engine."""
    return our_chart(REFERENCES[CHART_NAMES.index(name)])


# --- Against a published almanac -------------------------------------------

# From prokerala.com/astrology/panchang, for the day of each made-up birth. The
# site gives Indian time, which is the same moment everywhere: when the part
# that runs at birth started and ended, as day of the month, hours, minutes.
# The main chart is not here. It is compared with PyJHora only.
PUBLISHED = {
    "New York 2004": {
        "month": (2004, 4),
        "tithi": ("Chaturthi", "Shukla", (23, 0, 47), (24, 3, 18)),
        "nakshatra": ("Rohini", (22, 14, 33), (23, 17, 32)),
        "yoga": ("Shobhana", (22, 23, 17), (24, 0, 15)),
        "karana": ("Vanija", (23, 0, 47), (23, 14, 2)),
    },
    "Sao Paulo 1949": {
        "month": (1949, 1),
        "tithi": ("Dwitiya", "Krishna", (16, 0, 35), (16, 21, 30)),
        "nakshatra": ("Ashlesha", (16, 4, 37), (17, 2, 15)),
        "yoga": ("Ayushman", (16, 16, 13), (17, 12, 27)),
        "karana": ("Gara", (16, 11, 4), (16, 21, 30)),
    },
    "Delhi 1999": {
        "month": (1999, 4),
        "tithi": ("Shashthi", "Shukla", None, (21, 14, 37)),
        "nakshatra": ("Ardra", None, (21, 16, 22)),
        # The page lists Sukarma from 5:08, eleven minutes after this birth.
        "yoga": ("Atiganda", None, (21, 5, 8)),
        "karana": ("Taitila", (21, 3, 39), (21, 14, 37)),
    },
    "London 1950": {
        "month": (1950, 10),
        "tithi": ("Tritiya", "Shukla", (13, 12, 30), (14, 9, 8)),
        "nakshatra": ("Vishakha", (13, 12, 10), (14, 9, 35)),
        "yoga": ("Priti", (13, 7, 52), (14, 3, 56)),
        "karana": ("Taitila", (13, 12, 30), (13, 22, 48)),
    },
    "Sydney 2007": {
        "month": (2007, 8),
        "tithi": ("Amavasya", "Krishna", (12, 4, 42), (13, 4, 32)),
        "nakshatra": ("Ashlesha", (12, 11, 30), (13, 12, 11)),
        "yoga": ("Vyatipata", (11, 21, 0), (12, 19, 42)),
        "karana": ("Naga", (12, 16, 33), (13, 4, 32)),
    },
}


def panchang_at(moment):
    """Takes a moment in UTC. Gives its panchang, for a place in India."""
    return calculate_panchang(calculate_chart(
        moment.replace(tzinfo=None), 23.18, 75.78, utc_offset=timedelta(0)
    ))


@pytest.mark.parametrize("name", PUBLISHED)
def test_published_almanac_at_birth(name):
    """The right names, and the birth lies between the published times."""
    chart = saved_chart(name)
    ours = calculate_panchang(chart)
    published = PUBLISHED[name]
    assert (ours.tithi, ours.paksha) == published["tithi"][:2]
    for part in ("tithi", "nakshatra", "yoga", "karana"):
        assert getattr(ours, part) == published[part][0]
        start, end = published[part][-2:]
        birth = (chart.utc_time + INDIA).replace(tzinfo=None)
        if start:
            assert datetime(*published["month"], *start) < birth
        assert birth < datetime(*published["month"], *end)


@pytest.mark.parametrize("name", PUBLISHED)
@pytest.mark.parametrize("part", ["tithi", "nakshatra", "yoga", "karana"])
def test_published_almanac_at_the_changes(name, part):
    """Each part begins and ends within three minutes of the almanac."""
    published = PUBLISHED[name]
    start, end = published[part][-2:]
    value = published[part][0]
    if end:
        local = datetime(*published["month"], *end, tzinfo=timezone(INDIA))
        moment = local.astimezone(timezone.utc)
        assert getattr(panchang_at(moment - 3 * MINUTE), part) == value
        assert getattr(panchang_at(moment + 3 * MINUTE), part) != value
    if start:
        local = datetime(*published["month"], *start, tzinfo=timezone(INDIA))
        moment = local.astimezone(timezone.utc)
        assert getattr(panchang_at(moment - 3 * MINUTE), part) != value
        assert getattr(panchang_at(moment + 3 * MINUTE), part) == value


# --- Names and numbers -----------------------------------------------------

def test_karanas_are_in_the_right_places():
    """Surya Siddhanta 2.67-69: four come once, seven come eight times."""
    names = [karana_name(number) for number in range(1, 61)]
    assert names[0] == "Kimstughna"
    assert names[1:8] == [
        "Bava", "Balava", "Kaulava", "Taitila", "Gara", "Vanija", "Vishti",
    ]
    assert names[8] == "Bava"
    assert names[56] == "Vishti"
    assert names[57:] == ["Shakuni", "Chatushpada", "Naga"]
    for name in names[1:8]:
        assert names.count(name) == 8


def test_tithi_names():
    assert tithi_name(1) == "Pratipada"
    assert tithi_name(14) == "Chaturdashi"
    assert tithi_name(15) == "Purnima"
    assert tithi_name(16) == "Pratipada"
    assert tithi_name(29) == "Chaturdashi"
    assert tithi_name(30) == "Amavasya"


def test_yogas():
    assert len(set(YOGAS)) == 27
    assert YOGAS[0] == "Vishkambha"
    assert YOGAS[-1] == "Vaidhriti"


@pytest.mark.parametrize("sun, moon, expected", [
    (100.0, 100.0, 1),  # new Moon
    (100.0, 106.0, 2),
    (350.0, 2.0, 3),  # over 0 degrees Aries
    (100.0, 279.99, 30),  # just before the full Moon
    (100.0, 280.0, 31),
    (100.0, 99.99, 60),
    (0.0, math.nextafter(0.0, -1), 1),  # a hair before: either end is fine
])
def test_karana_number_at_the_edges(sun, moon, expected):
    assert karana_number(sun, moon) == expected


@pytest.mark.parametrize("sun, moon, expected", [
    (0.0, 0.0, 1),
    (0.0, 13.34, 2),
    (6.0, 7.0, 1),
    (200.0, 159.99, 27),
    (200.0, 160.0, 1),
])
def test_yoga_number_at_the_edges(sun, moon, expected):
    assert yoga_number(sun, moon) == expected


def test_tithi_and_karana_never_disagree():
    for step in range(3600):
        half = karana_number(0.0, step / 10)
        tithi = (half + 1) // 2
        assert tithi == int(step / 10 / 12) + 1


# --- Sunrise and sunset ----------------------------------------------------

# From timeanddate.com/sun, for the five made-up births.
PUBLISHED_SUN = {
    "New York 2004": ("06:06", "19:43"),
    "Sao Paulo 1949": ("05:33", "18:58"),
    "Delhi 1999": ("05:50", "18:50"),
    "London 1950": ("07:20", "18:12"),
    "Sydney 2007": ("06:38", "17:22"),
}


def minutes_apart(moment, text):
    """Takes a local time and a text such as "06:06". Gives the minutes."""
    hours, minutes = text.split(":")
    printed = moment.replace(
        hour=int(hours), minute=int(minutes), second=0, microsecond=0
    )
    return abs(moment - printed) / MINUTE


@pytest.mark.parametrize("name", PUBLISHED_SUN)
def test_published_sunrise_and_sunset(name):
    panchang = calculate_panchang(saved_chart(name))
    sunrise, sunset = PUBLISHED_SUN[name]
    assert minutes_apart(panchang.sunrise, sunrise) < 1
    assert minutes_apart(panchang.sunset, sunset) < 1


def simple_sun_times(day, latitude, longitude):
    """Takes a date and a place. Gives sunrise and sunset in UTC.

    This is the formula of the NOAA Solar Calculator. It is simpler than Swiss
    Ephemeris and good to about a minute, so it is an independent check.
    """
    noon = datetime(day.year, day.month, day.day, 12, tzinfo=timezone.utc)
    result = []
    for direction in (1, -1):
        moment = noon - timedelta(hours=longitude / 15)
        for _ in range(4):  # each round starts from a better time
            days = ephemeris.julian_day(moment) - 2451545.0
            century = days / 36525
            mean = 280.46646 + 36000.76983 * century
            anomaly = math.radians(357.52911 + 35999.05029 * century)
            centre = (
                1.914602 * math.sin(anomaly)
                + 0.019993 * math.sin(2 * anomaly)
                + 0.000289 * math.sin(3 * anomaly)
            )
            node = math.radians(125.04 - 1934.136 * century)
            seen = math.radians(
                mean + centre - 0.00569 - 0.00478 * math.sin(node)
            )
            tilt = math.radians(
                23.439291 - 0.0130042 * century + 0.00256 * math.cos(node)
            )
            declination = math.asin(math.sin(tilt) * math.sin(seen))
            y = math.tan(tilt / 2) ** 2
            double = math.radians(2 * mean)
            e = 0.016708634 - 0.000042037 * century
            equation_of_time = 4 * math.degrees(
                y * math.sin(double)
                - 2 * e * math.sin(anomaly)
                + 4 * e * y * math.sin(anomaly) * math.cos(double)
                - 0.5 * y * y * math.sin(2 * double)
                - 1.25 * e * e * math.sin(2 * anomaly)
            )
            north = math.radians(latitude)
            hour_angle = math.degrees(math.acos(
                math.cos(math.radians(90.833))
                / (math.cos(north) * math.cos(declination))
                - math.tan(north) * math.tan(declination)
            ))
            minutes = 4 * (-longitude - direction * hour_angle)
            moment = noon + timedelta(minutes=minutes - equation_of_time)
        result.append(moment)
    return result


@pytest.mark.parametrize("name", CHART_NAMES)
def test_sunrise_agrees_with_a_simple_formula(name):
    """Also for the main chart, which is not in the almanac test."""
    chart = saved_chart(name)
    panchang = calculate_panchang(chart)
    sunrise, sunset = simple_sun_times(
        chart.local_time.date(), chart.latitude, chart.longitude
    )
    assert abs(panchang.sunrise - sunrise) < MINUTE
    assert abs(panchang.sunset - sunset) < MINUTE


def test_sun_times_are_on_the_date_of_birth_in_the_birth_time_zone():
    for reference in REFERENCES:
        chart = our_chart(reference)
        panchang = calculate_panchang(chart)
        for moment in (panchang.sunrise, panchang.sunset):
            assert moment.tzinfo is chart.local_time.tzinfo
            assert moment.date() == chart.local_time.date()


# --- The Hindu day ---------------------------------------------------------

def test_birth_just_before_and_just_after_sunrise():
    """21 April 1999 was a Wednesday. The Sun rose at 5:50 in Delhi.

    A typed time has no seconds, so 5:50 itself counts as after sunrise.
    """
    days = []
    for minute in (49, 50, 51):
        panchang = calculate_panchang(calculate_chart(
            datetime(1999, 4, 21, 5, minute), 28.65195, 77.23149,
            tz="Asia/Kolkata",
        ))
        assert panchang.civil_weekday == "Wednesday"
        days.append((
            panchang.weekday, panchang.weekday_indian, panchang.before_sunrise
        ))
    assert days == [
        ("Tuesday", "Mangalavara", True),
        ("Wednesday", "Budhavara", False),
        ("Wednesday", "Budhavara", False),
    ]


def test_seven_weekdays():
    """14 January 2024 was a Sunday."""
    names = []
    for day in range(14, 21):
        panchang = calculate_panchang(calculate_chart(
            datetime(2024, 1, day, 12), 28.65, 77.23, tz="Asia/Kolkata"
        ))
        assert panchang.weekday == panchang.civil_weekday
        names.append((panchang.weekday, panchang.weekday_indian))
    assert names == [
        ("Sunday", "Ravivara"), ("Monday", "Somavara"),
        ("Tuesday", "Mangalavara"), ("Wednesday", "Budhavara"),
        ("Thursday", "Guruvara"), ("Friday", "Shukravara"),
        ("Saturday", "Shanivara"),
    ]


def test_sunday_before_sunrise_is_still_saturday():
    panchang = calculate_panchang(calculate_chart(
        datetime(2024, 1, 14, 2), 28.65, 77.23, tz="Asia/Kolkata"
    ))
    assert panchang.civil_weekday == "Sunday"
    assert panchang.weekday == "Saturday"


# --- Births close to a change ----------------------------------------------

def test_birth_near_a_change_of_tithi():
    """The full Moon of 25 January 2024 was at 17:54 UTC (NASA)."""
    before = panchang_at(datetime(2024, 1, 25, 17, 52))
    after = panchang_at(datetime(2024, 1, 25, 17, 56))
    assert (before.tithi, before.paksha) == ("Purnima", "Shukla")
    assert before.paksha_meaning == "waxing Moon"
    assert (after.tithi, after.paksha) == ("Pratipada", "Krishna")
    assert after.paksha_meaning == "waning Moon"
    assert (before.tithi_number, after.tithi_number) == (15, 16)
    assert (before.karana, after.karana) == ("Bava", "Balava")


def test_birth_near_the_new_moon():
    """The new Moon of 11 January 2024 was at 11:57 UTC (NASA)."""
    before = panchang_at(datetime(2024, 1, 11, 11, 55))
    after = panchang_at(datetime(2024, 1, 11, 11, 59))
    assert (before.tithi_number, before.karana) == (30, "Naga")
    assert (after.tithi_number, after.karana) == (1, "Kimstughna")
    assert (before.paksha, after.paksha) == ("Krishna", "Shukla")


# --- Far north and south ---------------------------------------------------

def test_midnight_sun_at_latitude_65_9():
    """The Sun does not set there in June, so the calendar day is used."""
    for hour in (0, 1, 12, 23):
        panchang = calculate_panchang(calculate_chart(
            datetime(2020, 6, 21, hour, 30), 65.9, 29.18, tz="Europe/Helsinki"
        ))
        assert panchang.sunrise is None
        assert panchang.sunset is None
        assert not panchang.before_sunrise
        assert panchang.weekday == panchang.civil_weekday == "Sunday"


def test_short_nights_of_kuusamo():
    """timeanddate.com for Kuusamo, Finland, which lies at 65.97 degrees.

    On 10 June 2020 the Sun set at 0:32, before it rose at 1:33. This close to
    the midnight Sun a few metres of height change the time by minutes.
    """
    chart = calculate_chart(
        datetime(2020, 6, 1, 12), 65.9667, 29.1833, tz="Europe/Helsinki"
    )
    sunrise, sunset = sun_times(chart, date(2020, 6, 1))
    assert minutes_apart(sunrise, "02:15") < 3
    assert minutes_apart(sunset, "23:50") < 3

    sunrise, sunset = sun_times(chart, date(2020, 6, 10))
    assert minutes_apart(sunrise, "01:33") < 5
    assert minutes_apart(sunset, "00:32") < 5
    assert sunset < sunrise


def test_sunset_just_after_midnight():
    """timeanddate.com for Reykjavik: the Sun set at 0:03 on 21 June 2000."""
    chart = calculate_chart(
        datetime(2000, 6, 21, 12), 64.1355, -21.8954, tz="Atlantic/Reykjavik"
    )
    sunrise, sunset = sun_times(chart, date(2000, 6, 21))
    assert minutes_apart(sunset, "00:03") < 3
    assert minutes_apart(sunrise, "02:55") < 3


@pytest.mark.parametrize("latitude", [65.9, -65.9, 66.0, -66.0])
def test_high_latitudes_never_crash(latitude):
    """Every day of a year. Sunrise and sunset are None or on that date."""
    chart = calculate_chart(
        datetime(2021, 1, 1, 12), latitude, 25.0, utc_offset=timedelta(hours=2)
    )
    missing = 0
    for number in range(365):
        day = date(2021, 1, 1) + timedelta(days=number)
        for moment in sun_times(chart, day):
            if moment is None:
                missing += 1
            else:
                assert moment.date() == day
    assert 0 < missing < 100


def test_southern_hemisphere():
    """In December the days are long in Sydney and short in London."""
    long_day = calculate_panchang(calculate_chart(
        datetime(2020, 12, 21, 12), -33.87, 151.21, tz="Australia/Sydney"
    ))
    short_day = calculate_panchang(calculate_chart(
        datetime(2020, 12, 21, 12), 51.51, -0.13, tz="Europe/London"
    ))
    assert long_day.sunset - long_day.sunrise > timedelta(hours=14)
    assert short_day.sunset - short_day.sunrise < timedelta(hours=8)


def test_a_date_whose_midnight_was_skipped():
    """In Sao Paulo the clocks jumped from 0:00 to 1:00 on 4 November 2018."""
    panchang = calculate_panchang(calculate_chart(
        datetime(2018, 11, 4, 12), -23.5475, -46.63611, tz="America/Sao_Paulo"
    ))
    assert panchang.sunrise.hour == 6
    assert panchang.sunset.hour == 19
    assert panchang.weekday == "Sunday"


def test_main_chart_is_the_first_saved_chart():
    """So the comparison with PyJHora is about the same birth."""
    assert calculate_panchang(main_chart()) == calculate_panchang(
        our_chart(REFERENCES[0])
    )
