"""Durmuhurtam and Varjyam, the two times that Telugu and Tamil almanacs print.

Both are worked out in vama/muhurta.py. They never close a window; the report
shows them and the part of a window that is clear of both. The numbers are
compared with PyJHora (tests/pyjhora/make_muhurta.py saved its answers in
muhurta.json): 75 days in five cities.

Our sunrise is the upper edge of the Sun with refraction, PyJHora's is its
middle without refraction, 3 to 8 minutes apart (test_muhurta.py). So the
tables are compared twice: with PyJHora's own sunrise and sunset, to within
a few seconds, and with ours, to within 8 minutes.
"""

import json
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from vama import ephemeris, muhurta
from vama.muhurta import Place, read_day

FILE = Path(__file__).parent / "pyjhora" / "muhurta.json"
PYJHORA = json.loads(FILE.read_text("utf-8"))
MYSURU = Place(12.2958, 76.6394, "Asia/Kolkata", "Mysuru, India")
# Our sunrise and PyJHora's differ by up to this many minutes (see above).
SUNRISE_TOLERANCE = 8
# PyJHora finds the start of a star by interpolation, we by halving the
# time to the second.
STAR_TOLERANCE = 2


def midnight_of(day: date, zone: str) -> float:
    """Takes a date and a time zone. Gives its local midnight as a Julian
    day."""
    local = datetime(day.year, day.month, day.day, tzinfo=ZoneInfo(zone))
    return ephemeris.julian_day(local.astimezone(timezone.utc))


def clock(julian_day: float) -> str:
    """Takes a Julian day. Gives the clock time in Mysuru, "12:11"."""
    return f"{muhurta.local_time(julian_day, MYSURU.zone):%H:%M}"


# --- Golden tests ------------------------------------------------------------

def test_the_weekday_table_by_hand():
    """Sunrise 6:00, sunset 18:00 and sunrise again at 30:00: each muhurta
    is 48 minutes, day and night."""
    expected = {
        0: [(12.4, 13.2), (14.8, 15.6)],  # Monday: 9th and 12th
        1: [(8.4, 9.2), (22.8, 23.6)],  # Tuesday: 4th, and 7th of the night
        2: [(11.6, 12.4)],  # Wednesday: 8th
        3: [(10.0, 10.8), (14.8, 15.6)],  # Thursday: 6th and 12th
        4: [(8.4, 9.2), (12.4, 13.2)],  # Friday: 4th and 9th
        5: [(6.0, 7.6)],  # Saturday: 1st and 2nd
        6: [(16.4, 17.2)],  # Sunday: 14th
    }
    for weekday, spans in expected.items():
        found = muhurta.durmuhurta_times(weekday, 6.0, 18.0, 30.0)
        assert len(found) == len(spans), weekday
        for (start, end), (good_start, good_end) in zip(found, spans):
            assert abs(start - good_start) < 1e-9, weekday
            assert abs(end - good_end) < 1e-9, weekday


def test_varjyam_by_hand():
    """A star of 60 hours: Varjyam begins at its ghati and lasts 4 hours.
    Mula (star 18) has two."""
    assert muhurta.varjyam_of(0, 0.0, 60.0) == [(0, 50.0, 54.0)]
    assert muhurta.varjyam_of(16, 0.0, 60.0) == [(16, 10.0, 14.0)]
    assert muhurta.varjyam_of(18, 0.0, 60.0) == [
        (18, 20.0, 24.0), (18, 56.0, 60.0),
    ]
    # A shorter star shortens its Varjyam by the same share.
    star, start, end = muhurta.varjyam_of(3, 100.0, 154.0)[0]
    assert (star, start, end) == (3, 136.0, 139.6)
    assert len(muhurta.VARJYAM_GHATIS) == 27


def test_golden_day_in_mysuru():
    """Wednesday, 20 January 2027, the golden person's best date: one
    Durmuhurtam, the 8th muhurta, and no Varjyam in daylight. Its best
    window, 2:11 PM to 3:38 PM, is clear of both."""
    day = read_day(MYSURU, date(2027, 1, 20))
    spans = muhurta.durmuhurtam_spans(MYSURU, day)
    assert [(clock(start), clock(end)) for start, end in spans] == [
        ("12:11", "12:57"),
    ]
    assert muhurta.varjyam_spans(day.sunrise, day.sunset) == ()


def test_a_tuesday_with_a_varjyam_in_mysuru():
    """Tuesday, 26 January 2027: two Durmuhurtams, the second the 7th
    muhurta of the night (it ends after midnight), and
    the Varjyam of Uttara Phalguni in the morning."""
    day = read_day(MYSURU, date(2027, 1, 26))
    spans = muhurta.durmuhurtam_spans(MYSURU, day)
    assert [(clock(start), clock(end)) for start, end in spans] == [
        ("09:07", "09:54"), ("23:21", "00:11"),
    ]
    found = muhurta.varjyam_spans(day.sunrise, day.sunset)
    found = [(star, clock(start), clock(end)) for star, start, end in found]
    assert found == [(11, "07:58", "09:30")]


def test_the_clear_part_of_a_window():
    """The longest part outside the spans, in whole minutes inside the
    window; nothing left gives an empty part."""
    zone = MYSURU.zone
    nine = midnight_of(date(2027, 1, 26), zone) + 0.375
    start = muhurta.local_time(nine, zone)
    window = muhurta.Window(
        start=start, end=start.replace(hour=11), score=90, lagna=0,
        piece=None, judgement=None, pieces=(), breaks=(),
    )
    day = read_day(MYSURU, date(2027, 1, 26))
    spans = [*muhurta.durmuhurtam_spans(MYSURU, day)]
    for _, first, last in muhurta.varjyam_spans(day.sunrise, day.sunset):
        spans.append((first, last))
    first, last = muhurta.clear_part(window, spans, zone)
    # Varjyam ends at 9:30:43 and Durmuhurtam at 9:54:07, so the clear part
    # begins at 9:55 and keeps the window's own end.
    assert (f"{first:%H:%M}", f"{last:%H:%M}") == ("09:55", "11:00")
    whole = [(midnight_of(date(2027, 1, 26), zone), 1e9)]
    first, last = muhurta.clear_part(window, whole, zone)
    assert first == last


# --- Next to PyJHora ---------------------------------------------------------

def test_durmuhurtam_is_that_of_drik_panchang():
    """Golden test against a printed panchang: Drik Panchang for Vijayawada,
    Monday 8 to Sunday 14 February 2027, read on 10 December 2026. Every
    Durmuhurtam it prints, the Tuesday night one included, within 2
    minutes (its sunrise is a minute away from ours), and its Varjyams too.
    """
    vijayawada = Place(16.5062, 80.6480, "Asia/Kolkata", "Vijayawada")
    printed = {
        8: [("12:45", "13:31"), ("15:03", "15:49")],
        9: [("08:54", "09:40"), ("23:07", "23:57")],
        10: [("11:59", "12:45")],
        11: [("10:26", "11:12"), ("15:03", "15:49")],
        12: [("08:54", "09:40"), ("12:45", "13:31")],
        13: [("06:34", "08:07")],
        14: [("16:37", "17:23")],
    }
    varjyam = {
        8: ("07:39", "09:23"), 9: ("08:48", "10:31"), 10: ("13:46", "15:27"),
        11: ("17:19", "18:58"), 13: ("15:24", "16:59"),
        14: ("17:11", "18:44"),
    }

    def minutes(text: str) -> int:
        """Takes "13:31". Gives the minutes after midnight."""
        hours, mins = text.split(":")
        return int(hours) * 60 + int(mins)

    def local(julian_day: float) -> int:
        """Takes a Julian day. Gives the minutes after midnight in
        Vijayawada."""
        moment = muhurta.local_time(julian_day, vijayawada.zone)
        return moment.hour * 60 + moment.minute

    for number, spans in printed.items():
        day = read_day(vijayawada, date(2027, 2, number))
        ours = muhurta.durmuhurtam_spans(vijayawada, day)
        assert len(ours) == len(spans), number
        for (start, end), (their_start, their_end) in zip(ours, spans):
            assert abs(local(start) - minutes(their_start)) <= 2, number
            assert abs(local(end) - minutes(their_end)) <= 2, number
        if number in varjyam:
            found = muhurta.varjyam_spans(day.sunrise, day.sunset)
            assert len(found) == 1, number
            _, start, end = found[0]
            assert abs(local(start) - minutes(varjyam[number][0])) <= 2
            assert abs(local(end) - minutes(varjyam[number][1])) <= 2


def test_durmuhurtam_is_that_of_pyjhora():
    """With PyJHora's sunrise to the second, with ours within 8 minutes, on
    75 days in five cities, for the weekdays on which the two tables agree.

    PyJHora 5.0.6 uses another weekday table for Thursday (4th and 7th),
    Friday (2nd and 9th) and the Tuesday night one (5th); printed panchangs
    use 6th and 12th, 4th and 9th, and the 7th of the night (golden test
    above). There only the length is compared. PyJHora also places the
    second daytime Durmuhurtam of Monday with the length of a night muhurta
    (drik.durmuhurtam uses night_m_len for i == 1), so there only the
    length is the same as well.
    """
    compared = 0
    for city in PYJHORA["places"]:
        place = Place(city["latitude"], city["longitude"], city["zone"])
        for row in city["days"]:
            theirs = row["durmuhurtam"]
            same_sun = muhurta.durmuhurta_times(
                row["weekday"], row["sunrise"], row["sunset"],
                row["next_sunrise"],
            )
            assert len(same_sun) * 2 == len(theirs), (city["name"], row)
            day = date.fromisoformat(row["day"])
            midnight = midnight_of(day, city["zone"])
            own = muhurta.durmuhurtam_spans(place, read_day(place, day))
            for number, (start, end) in enumerate(same_sun):
                their_start, their_end = theirs[2 * number:2 * number + 2]
                assert abs((end - start) - (their_end - their_start)) < 1e-3
                if row["weekday"] in (3, 4):
                    continue
                if number == 1 and row["weekday"] in (0, 1):
                    continue
                assert abs(start - their_start) * 60 < 0.05, (city, row)
                assert abs(end - their_end) * 60 < 0.05, (city, row)
                own_start = (own[number][0] - midnight) * 24
                assert abs(own_start - their_start) * 60 < SUNRISE_TOLERANCE
            compared += 1
    assert compared == 75


def test_varjyam_is_that_of_pyjhora():
    """Each star that PyJHora gives with a start equal to the end of the
    star before it: 42 stars on 75 days in five cities, Mula among them
    with its two Varjyams.

    PyJHora counts the start of a star from the star that ran 24 hours
    earlier (drik.nakshatra), which is only right when that was the star
    just before. Its Varjyam for the other stars is left out.
    """
    compared = 0
    mula = 0
    for city in PYJHORA["places"]:
        for row in city["days"]:
            day = date.fromisoformat(row["day"])
            midnight = midnight_of(day, city["zone"])
            ours = muhurta.varjyam_spans(midnight - 1, midnight + 4)
            stars = row["varjyam"]
            for before, star in zip(stars, stars[1:]):
                if abs(star["start"] - before["end"]) > 0.01:
                    continue
                theirs = star["varjyam"]
                mine = []
                for number, start, end in ours:
                    if number != star["star"]:
                        continue
                    hours = ((start - midnight) * 24, (end - midnight) * 24)
                    if star["start"] - 1 < hours[0] < star["end"] + 1:
                        mine.extend(hours)
                assert len(mine) == len(theirs), (city["name"], row["day"])
                for ours_value, their in zip(mine, theirs):
                    assert abs(ours_value - their) * 60 < STAR_TOLERANCE, (
                        city["name"], row["day"], star["star"],
                    )
                compared += 1
                mula += star["star"] == 18
    assert compared >= 40 and mula >= 1


def test_a_varjyam_from_the_night_before_is_kept():
    """A star that began before sunrise can carry its Varjyam into the
    daylight. Over 120 days in Mysuru this happens on several days, and each
    such Varjyam is kept for the day."""
    from_the_night = 0
    for offset in range(120):
        day = read_day(MYSURU, date.fromordinal(
            date(2027, 1, 1).toordinal() + offset
        ))
        for _, start, end in muhurta.varjyam_spans(day.sunrise, day.sunset):
            assert end > day.sunrise and start < day.sunset
            from_the_night += start < day.sunrise
    assert from_the_night >= 3
