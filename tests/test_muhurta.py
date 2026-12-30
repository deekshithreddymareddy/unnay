"""The search for good dates: its tables, its limits, and the dates it finds.

PyJHora has no such search, so its parts are compared with the file that
tests/pyjhora/make_muhurta.py saved. The dates of the search were first found
with a separate trial program, from the same tables, while the rules were
collected. Its results are in TRIAL.
"""

import json
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from made_up_charts import main_chart

from vama import ephemeris, muhurta
from vama.constants import PLANET_NAMES
from vama.muhurta import Person, Place, find_dates, read_day
from vama.panchang import karana_name

FILE = Path(__file__).parent / "pyjhora" / "muhurta.json"
PYJHORA = json.loads(FILE.read_text("utf-8"))
DELHI = Place(28.6139, 77.2090, "Asia/Kolkata", "Delhi, India")
MYSURU = Place(12.2958, 76.6394, "Asia/Kolkata", "Mysuru, India")
# Star Chitra, Moon in Virgo, lagna Libra. Nobody real.
TRIAL_PERSON = Person(13, 5, 6)
FIRST = date(2026, 12, 8)
ALL_LISTS = list(muhurta.LISTS)


def julian_day(local: datetime, zone: str) -> float:
    """Takes a local time. Gives its Julian day."""
    moment = local.replace(tzinfo=ZoneInfo(zone))
    return ephemeris.julian_day(moment.astimezone(timezone.utc))


def piece_at(day: muhurta.Day, moment: float) -> muhurta.Piece:
    """Takes a day and a Julian day. Gives the piece around it, or fails."""
    for piece in day.pieces:
        if piece.start <= moment <= piece.end:
            return piece
    raise AssertionError("Not in the daylight")


@pytest.fixture(scope="module")
def trial() -> dict:
    """Gives the search of 90 days in Delhi for every list."""
    found = {}
    for activity in ALL_LISTS:
        found[activity] = find_dates(
            activity, TRIAL_PERSON, DELHI, FIRST, whole_day=True
        )
    return found


# --- PyJHora -----------------------------------------------------------------

def test_the_panchang_at_many_moments_is_that_of_pyjhora():
    """75 days in five cities, three times a day."""
    compared = 0
    for city in PYJHORA["places"]:
        place = Place(city["latitude"], city["longitude"], city["zone"])
        for row in city["days"]:
            day = date.fromisoformat(row["day"])
            read = read_day(place, day)
            assert read.weekday == row["weekday"]
            for moment in row["moments"]:
                local = datetime(day.year, day.month, day.day, moment["hour"])
                at = julian_day(local, city["zone"])
                if not read.sunrise < at < read.sunset:
                    continue  # at 4 PM it is dark in London in December
                piece = piece_at(read, at)
                for name in ("tithi", "half", "yoga", "star", "moon_sign",
                             "lagna"):
                    assert getattr(piece, name) == moment[name], (local, name)
                compared += 1
    assert compared > 200


def test_the_panchang_changes_at_the_same_moment_as_in_pyjhora():
    """Tithi, yoga and star: within 5 seconds.

    PyJHora cuts a tithi into two karanas at the middle of its time, the Surya
    Siddhanta (2.67) after 6 degrees. So the second half can differ by some
    minutes there, and only the karanas that begin with a tithi are exact.
    """
    parts = {"half": 0, "yoga": 1}
    exact = 0
    for city in PYJHORA["places"]:
        for row in city["days"]:
            zone = city["zone"]
            day = datetime.fromisoformat(row["day"])
            start = julian_day(day + timedelta(hours=6), zone)
            half = muhurta.panchang_state(start)[0]
            ours = {}
            for name, part in parts.items():
                ours[name] = muhurta.next_change(start, part)
                if name == "yoga":
                    # The end of the part that is left out is no new yoga.
                    while (
                        muhurta.panchang_state(ours[name] + 1e-5)[1]
                        == muhurta.panchang_state(start)[1]
                    ):
                        ours[name] = muhurta.next_change(ours[name], 1)
            ours["tithi"] = ours["half"]
            if half % 2 == 1:
                ours["tithi"] = muhurta.next_change(ours["half"] + 1e-5, 0)
            quarter = muhurta.panchang_state(start)[3]
            ours["star"] = start
            for _ in range(4 - quarter % 4):
                ours["star"] = muhurta.next_change(ours["star"] + 1e-5, 3)
            for name, text in row["changes"].items():
                # PyJHora works with one offset for the whole day.
                offset = timedelta(seconds=row["offset"])
                theirs = ephemeris.julian_day(
                    datetime.fromisoformat(text) - offset
                )
                seconds = abs(ours[name] - theirs) * 86400
                if name == "half" and half % 2 == 1:
                    assert seconds < 20 * 60, (city["name"], row["day"])
                else:
                    assert seconds < 5, (city["name"], row["day"], name)
                    exact += 1
    assert exact > 230


def test_parts_of_the_day_and_sunrise_next_to_pyjhora():
    """PyJHora's sunrise is the middle of the Sun without refraction.

    So ours is a few minutes earlier, and the sunset later. The eighths have
    the same numbers.
    """
    for city in PYJHORA["places"]:
        place = Place(city["latitude"], city["longitude"], city["zone"])
        for row in city["days"]:
            day = date.fromisoformat(row["day"])
            read = read_day(place, day)
            midnight = julian_day(
                datetime(day.year, day.month, day.day), city["zone"]
            )
            rise = (read.sunrise - midnight) * 24
            sunset = (read.sunset - midnight) * 24
            assert 3 < (row["sunrise"] - rise) * 60 < 8, (city["name"], day)
            assert 3 < (sunset - row["sunset"]) * 60 < 8, (city["name"], day)
            for name, part in row["parts"].items():
                assert muhurta.DAY_PARTS[name][read.weekday] == part
            assert muhurta.DIRECTIONS[read.weekday] == row["direction"]
            start, end = muhurta.abhijit_times(read)
            their_start, their_end = row["abhijit"]
            for ours, text in ((start, their_start), (end, their_end)):
                hours, minutes, seconds = text.split(":")
                theirs = int(hours) * 60 + int(minutes) + int(seconds) / 60
                assert abs((ours - midnight) * 1440 - theirs) < 1.5


def test_tara_and_lunar_month_are_those_of_pyjhora():
    birth_star = PYJHORA["birth_star"] - 1
    months = set()
    for city in PYJHORA["places"]:
        place = Place(city["latitude"], city["longitude"], city["zone"])
        for row in city["days"]:
            day = date.fromisoformat(row["day"])
            noon = julian_day(
                datetime(day.year, day.month, day.day, 12), city["zone"]
            )
            piece = piece_at(read_day(place, day), noon)
            tara, _ = muhurta.tara_of(birth_star, piece.star)
            assert (tara in muhurta.GOOD_TARAS) == row["good_tara"]
            # PyJHora names the month at sunrise. In Sydney the new Moon of 9
            # December 2026 came later that morning, so the first piece counts.
            number, is_extra = row["lunar_month"]
            first = read_day(place, day).pieces[0]
            assert (first.month + 1, first.extra_month) == (number, is_extra)
            months.add(first.month)
    assert len(months) >= 4


def test_both_siddhi_tables_are_those_of_pyjhora():
    for weekday in range(7):
        ours = sorted(muhurta.SARVARTHA_SIDDHI[weekday])
        assert ours == PYJHORA["sarvartha_siddhi"][weekday]
    assert list(muhurta.AMRITA_SIDDHI) == PYJHORA["amrita_siddhi"]


# --- The tables --------------------------------------------------------------

def test_the_lists_are_complete_and_do_not_overlap():
    for activity, lists in muhurta.LISTS.items():
        for good, fair, numbers in (
            (lists.good_stars, lists.fair_stars, range(27)),
            (lists.good_tithis, lists.fair_tithis, range(1, 31)),
            (lists.good_weekdays, lists.fair_weekdays, range(7)),
            (lists.good_lagnas, lists.fair_lagnas, range(12)),
        ):
            assert good, activity
            assert len(set(good + fair)) == len(good + fair), activity
            assert set(good + fair) <= set(numbers), activity
        # The empty tithis and the new Moon are in no list.
        for tithi in (*muhurta.EMPTY_TITHIS, 30):
            assert tithi not in lists.good_tithis + lists.fair_tithis
        for source in (lists.star_source, lists.tithi_source,
                       lists.weekday_source, lists.lagna_source):
            assert source, activity
    assert set(muhurta.LISTS) == {
        *muhurta.ACTIVITIES, *muhurta.NOT_FOR_ORDERS,
    }
    assert not set(muhurta.ACTIVITIES) & set(muhurta.NOT_FOR_ORDERS)
    stars = []
    for kind in muhurta.STAR_KINDS.values():
        stars.extend(kind)
    assert sorted(stars) == list(range(27))


def test_some_entries_word_for_word():
    """Muhurta Chintamani 2.17 for a shop, 2.42 for a treaty, 6.55 a wedding."""
    business = muhurta.LISTS["business"]
    assert business.good_stars == (0, 3, 4, 7, 11, 12, 13, 16, 20, 25, 26)
    assert 1 not in business.good_weekdays + business.fair_weekdays
    assert 10 not in business.good_lagnas + business.fair_lagnas
    assert muhurta.LISTS["contract"].good_stars == (7, 10, 16)
    assert 8 in muhurta.LISTS["contract"].good_tithis
    assert muhurta.LISTS["wedding"].good_stars == (
        3, 4, 9, 11, 12, 14, 16, 18, 20, 25, 26,
    )
    assert muhurta.LISTS["new home"].lunar_months == (1, 2, 10, 11)


def test_the_list_for_a_job_is_almanac_custom_for_the_free_page_only():
    """The swift and the gentle stars, and no rule for the rising sign."""
    job = muhurta.LISTS["job"]
    kinds = muhurta.STAR_KINDS
    assert job.good_stars == tuple(sorted(kinds["swift"] + kinds["gentle"]))
    assert job.good_stars == (0, 4, 7, 12, 13, 16, 26)
    assert job.fair_stars == kinds["fixed"] == (3, 11, 20, 25)
    assert (job.good_weekdays, job.fair_weekdays) == ((2, 3, 4, 6), (0,))
    assert job.good_tithis == muhurta.GOOD_TITHIS
    assert job.fair_tithis == muhurta.FAIR_TITHIS
    assert job.tithi_source == muhurta.TITHI_SOURCE
    assert job.good_lagnas == muhurta.ALL_SIGNS and job.fair_lagnas == ()
    assert job.lagna_source == muhurta.NO_LAGNA_RULE
    # No verse is named for the rule itself.
    for source in (job.star_source, job.weekday_source, job.lagna_source):
        assert not any(letter.isdigit() for letter in source)
        assert "Chintamani" not in source
    assert "job" in muhurta.NOT_FOR_ORDERS
    assert "job" not in muhurta.ACTIVITIES
    assert "job" in muhurta.OFFICE_ACTIVITIES


def test_vishti_comes_where_the_verse_says():
    """MC 1.43: bright 4 and 11 second half, 8 and 15 first half; dark 3 and 10
    second half, 7 and 14 first half."""
    expected = [(4, 2), (8, 1), (11, 2), (15, 1), (18, 2), (22, 1), (25, 2),
                (29, 1)]
    found = []
    for half in muhurta.VISHTI_HALVES:
        assert karana_name(half) == "Vishti"
        found.append(((half + 1) // 2, (half + 1) % 2 + 1))
    assert found == expected


def test_taras():
    assert muhurta.tara_of(14, 14) == (1, 1)
    assert muhurta.tara_of(14, 13) == (9, 3)
    assert muhurta.tara_of(26, 0) == (2, 1)
    assert muhurta.tara_of(0, 11) == (3, 2)
    # Round one: the whole star. Round two: one quarter. Round three: open.
    for pada in (1, 2, 3, 4):
        for tara, quarter in ((3, 1), (5, 4), (7, 3)):
            assert muhurta.tara_is_closed(tara, 1, pada)
            assert muhurta.tara_is_closed(tara, 2, pada) == (pada == quarter)
            assert not muhurta.tara_is_closed(tara, 3, pada)
        for tara in (1, 2, 4, 6, 8, 9):
            assert not muhurta.tara_is_closed(tara, 1, pada)
    assert [muhurta.tara_points(tara) for tara in range(1, 10)] == [
        4, 10, 4, 10, 4, 10, 4, 10, 10,
    ]


def test_points_for_the_moon():
    bright = [muhurta.moon_points(place, 5) for place in range(1, 13)]
    dark = [muhurta.moon_points(place, 20) for place in range(1, 13)]
    assert bright == [10, 10, 10, 0, 10, 10, 10, 0, 10, 10, 10, 0]
    assert dark == [10, 3, 10, 0, 3, 10, 10, 0, 3, 10, 10, 0]


def test_siddhi_yogas():
    assert muhurta.siddhi_of(3, 7, 2) == "Amrita Siddhi"  # Thursday, Pushya
    assert muhurta.siddhi_of(3, 7, 9) == ""  # not on the 9th
    assert muhurta.siddhi_of(3, 7, 24) == ""  # of either half
    assert muhurta.siddhi_of(3, 0, 9) == "Sarvartha Siddhi"
    assert muhurta.siddhi_of(1, 5, 2) == ""


# --- The trial: the same dates as a separate program ------------------------

# Dates that keep every rule: all, strong, good, usable; then the best window.
# The trial program found the first numbers. On 9 December 2026 two rules
# changed: a window keeps 10 minutes from Rahu Kaal, Yamaganda and Gulika,
# and the 45 minutes are counted on the rounded times. These are the numbers since then; test_windows_keep_every_rule and
# the tests of the margin below check each window straight from the sky.
TRIAL = {
    "business": (33, 12, 14, 7, "2027-01-04 16:07 17:37", 2, 94),
    "new home": (7, 3, 3, 1, "2027-02-11 08:42 09:39", 11, 90),
    "home": (16, 7, 5, 4, "2027-02-19 06:57 08:09", 10, 100),
    "vehicle": (34, 12, 15, 7, "2026-12-30 16:27 17:33", 2, 94),
    "property": (30, 14, 14, 2, "2026-12-12 11:14 12:40", 10, 100),
    "contract": (23, 7, 10, 6, "2027-01-04 16:07 17:37", 2, 100),
    "journey": (11, 2, 6, 3, "2027-03-05 14:26 15:18", 3, 93),
    "study": (25, 9, 11, 5, "2027-02-18 08:32 09:36", 11, 100),
    "wedding": (11, 3, 3, 5, "2027-02-27 12:35 13:50", 2, 87),
}


@pytest.mark.parametrize("activity", TRIAL)
def test_the_search_gives_the_dates_of_the_trial(trial, activity):
    found = trial[activity]
    levels = {"strong": 0, "good": 0, "usable": 0}
    for result in found.days:
        if result.windows:
            levels[muhurta.level_of(result.score)] += 1
    best = found.choices[0].best
    assert (
        found.standard, levels["strong"], levels["good"], levels["usable"],
        f"{best.start:%Y-%m-%d %H:%M} {best.end:%H:%M}", best.lagna, best.score,
    ) == TRIAL[activity]
    assert len(found.to_leave_out) == 31


# --- What must be true for every window --------------------------------------

def test_windows_keep_every_rule(trial):
    """Reads each offered minute border again, straight from the sky."""
    for activity, found in trial.items():
        lists = muhurta.LISTS[activity]
        for result in found.days:
            for window in result.windows:
                assert window.minutes >= muhurta.LEAST_MINUTES
                assert window.start.date() == result.day.day
                assert window.score >= 50 and not window.breaks
                for moment in (
                    window.start + timedelta(seconds=1),
                    window.end - timedelta(seconds=1),
                ):
                    at = ephemeris.julian_day(moment.astimezone(timezone.utc))
                    half, _, left_out, quarter = muhurta.panchang_state(at)
                    tithi = (half + 1) // 2
                    assert half not in muhurta.VISHTI_HALVES
                    assert not left_out
                    assert tithi in lists.good_tithis + lists.fair_tithis
                    assert quarter // 4 in lists.good_stars + lists.fair_stars
                    assert (quarter // 9 - 5) % 12 + 1 != 8
                    for name in muhurta.DAY_PARTS:
                        start, end = muhurta.part_times(result.day, name)
                        assert not start < at < end
                    rising = ephemeris.sidereal_positions(
                        at, DELHI.latitude, DELHI.longitude, "mean"
                    )[1]
                    assert int(rising // 30) == window.lagna


def test_points_add_up(trial):
    for found in trial.values():
        for choice in found.choices:
            for window in choice.windows:
                judgement = window.judgement
                total = sum(part.points for part in judgement.parts)
                total += sum(points for _, points in judgement.extras)
                assert window.score == min(max(total, 0), 100)
                assert sum(part.most for part in judgement.parts) == 100
                for piece in window.pieces:
                    other = muhurta.judge(
                        found.activity, found.person, choice.result.day, piece
                    )
                    assert other.score >= window.score


def test_the_ten_dates_are_in_order_and_compromises_come_last(trial):
    for found in trial.values():
        keys = [muhurta.window_order(c.best) for c in found.choices]
        assert keys == sorted(keys)
        assert len(found.choices) == 10
        for place, choice in enumerate(found.choices):
            assert choice.is_compromise == (place >= found.standard)
            # A compromise keeps the general rules and the hours.
            assert not choice.best.judgement.closed
            assert not choice.best.judgement.hours
    assert trial["new home"].choices[-1].best.breaks == ("weekday",)


def test_dates_to_leave_out_are_closed_all_day(trial):
    for found in trial.values():
        for result in found.to_leave_out:
            assert not result.windows and result.compromise is None
            for piece in result.day.pieces:
                assert muhurta.closed_by(found.person, result.day, piece)


# --- The golden person --------------------------------------------------------

# Worked out by hand from the tables for the first one: star Mrigashira 30,
# Taurus 20, Wednesday 10, bright 13th 10, tara 8 10, Moon 9th in the bright
# half 10, Jupiter in the 4th 4, 8th house empty 3, and Sarvartha Siddhi 3.
# Its window began at 2:01 PM, when Rahu Kaal ends, so it now begins 10
# minutes later. The second one ended at 3:33 PM, when Yamaganda begins. The
# third one (22 February, 12:38 PM to 1:28 PM) began when Yamaganda ends and
# is shorter than 45 minutes after the margin.
GOLDEN = (34, [
    ("2027-01-20 14:11 15:38", 1, 4, 13, 8, 9, 100),
    ("2027-02-12 14:09 15:23", 2, 0, 6, 4, 7, 94),
    ("2027-01-28 15:53 16:57", 2, 13, 22, 8, 1, 93),
])


def test_golden_person():
    """6 September 1989, 8:40 AM, Mysuru: star Vishakha, Moon in Libra,
    lagna Virgo. The search is for Mysuru from 9 December 2026 on."""
    person = muhurta.person_of(main_chart())
    assert person == Person(star=15, moon_sign=6, lagna=5)
    now = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
    found = muhurta.find_for_chart("business", main_chart(), MYSURU, now)
    assert found.days[0].day.day == date(2026, 12, 9)
    assert found.days[-1].day.day == date(2027, 3, 8)
    rows = []
    for choice in found.choices[:3]:
        best = choice.best
        rows.append((
            f"{best.start:%Y-%m-%d %H:%M} {best.end:%H:%M}", best.lagna,
            best.piece.star, best.piece.tithi, best.judgement.tara,
            best.judgement.moon_place, best.score,
        ))
    assert (found.standard, rows) == GOLDEN


# --- Seasons, slow planets and eclipses --------------------------------------

def test_the_wedding_season_is_closed_while_the_sun_is_in_four_signs():
    """MC 6.13: no weddings from Karka to Tula, mid July to mid November."""
    spans = muhurta.season_spans("wedding", DELHI, date(2028, 7, 20), 150)
    assert spans[0][0] == date(2028, 11, 16)
    found = find_dates("wedding", TRIAL_PERSON, DELHI, date(2028, 7, 25), 90)
    assert found.standard == 0
    assert len(found.choices) == 10
    for choice in found.choices:
        assert "sun_sign" in choice.best.breaks


def test_combust_venus_closes_a_new_home_and_costs_a_journey_points():
    """Venus is close to the Sun from July to September 2027."""
    day = date(2027, 8, 10)
    assert muhurta.combust_near(day) == ("Venus",)
    assert muhurta.combust_near(date(2027, 2, 1)) == ()
    read = read_day(DELHI, day)
    piece = read.pieces[0]
    for activity, closes in (
        ("new home", True), ("wedding", True), ("home", False),
        ("journey", False), ("business", False),
    ):
        judgement = muhurta.judge(activity, TRIAL_PERSON, read, piece)
        assert ("combust" in judgement.breaks) == closes
        minus = ("combust", -10) in judgement.extras
        assert minus == (activity == "journey")


def test_an_eclipse_that_can_be_seen_closes_its_day():
    """2 August 2027: seen in London at 10:00 in the morning."""
    london = Place(51.5085, -0.1257, "Europe/London")
    first = ephemeris.julian_day(datetime(2027, 6, 1))
    found = muhurta.eclipses_seen(first, 51.5085, -0.1257)
    assert [kind for kind, _ in found] == ["solar"]
    middle = muhurta.local_time(found[0][1], "Europe/London")
    assert f"{middle:%Y-%m-%d %H:%M}" == "2027-08-02 10:00"
    assert read_day(london, date(2027, 8, 2)).eclipse == "day"
    assert read_day(london, date(2027, 7, 30)).eclipse == "near"
    assert read_day(london, date(2027, 8, 9)).eclipse == "near"
    assert read_day(london, date(2027, 8, 10)).eclipse == ""
    result = muhurta.judge_day(
        "business", TRIAL_PERSON, london, date(2027, 8, 2)
    )
    assert result.is_closed and not result.windows


def test_sankranti_closes_the_hours_around_it():
    """The Sun enters Capricorn on 14 January 2027 in the evening in Delhi."""
    read = read_day(DELHI, date(2027, 1, 14))
    states = [piece.near_sankranti for piece in read.pieces]
    assert states[0] is False and states[-1] is True


def test_an_extra_month_is_found():
    """In 2026 the month Jyeshtha came twice: 17 May to 15 June."""
    moment = datetime(2026, 5, 25, 12, tzinfo=timezone.utc)
    assert muhurta.lunar_month(moment, 9) == (2, 2, True)
    later = datetime(2026, 6, 20, 12, tzinfo=timezone.utc)
    assert muhurta.lunar_month(later, 6) == (2, 2, False)


# --- Places -----------------------------------------------------------------

def test_days_with_a_clock_change():
    """London goes to summer time on 28 March 2027, New York on 14 March."""
    for latitude, longitude, zone, day in (
        (51.5085, -0.1257, "Europe/London", date(2027, 3, 28)),
        (40.7143, -74.006, "America/New_York", date(2027, 3, 14)),
    ):
        place = Place(latitude, longitude, zone)
        before = read_day(place, day - timedelta(days=1))
        after = read_day(place, day)
        assert after.has_sun
        early = muhurta.local_time(before.sunrise, zone)
        late = muhurta.local_time(after.sunrise, zone)
        minutes = (late.hour - early.hour) * 60 + late.minute - early.minute
        assert 55 < minutes < 60  # one hour later by the clock
        assert late.date() == day


def test_where_the_sun_does_not_rise():
    """Tromso has no sunrise in December. All its dates are still read."""
    tromso = Place(69.6492, 18.9553, "Europe/Oslo")
    found = find_dates("study", TRIAL_PERSON, tromso, date(2026, 12, 9), 90)
    dark = [result for result in found.days if not result.day.has_sun]
    assert 30 < len(dark) < 45
    for result in dark:
        assert not result.windows
        rise = muhurta.local_time(result.day.sunrise, tromso.zone)
        assert (rise.hour, rise.minute) == (6, 0)
        if result.compromise:
            assert "sunless" in result.compromise.breaks
    assert len(found.choices) == 10


@pytest.mark.parametrize("latitude, first", [
    (78.22, date(2026, 11, 5)), (-89.9, date(2027, 5, 1)),
    (66.0, date(2027, 5, 20)), (89.9, date(2027, 5, 20)),
])
def test_far_north_and_south_still_give_ten_dates(latitude, first):
    place = Place(latitude, 15.0, "Europe/Oslo")
    for activity in ("wedding", "journey"):
        found = find_dates(activity, Person(3, 1, 8), place, first)
        assert len(found.choices) == 10


def test_office_hours():
    """Nobody registers a property at seven in the morning."""
    for activity in muhurta.OFFICE_ACTIVITIES:
        found = find_dates(activity, TRIAL_PERSON, DELHI, date(2027, 5, 1), 60)
        for result in found.days:
            for window in result.windows:
                assert window.start.hour >= 9
                assert (window.end.hour, window.end.minute) <= (18, 0)


# --- What is not offered ----------------------------------------------------

@pytest.mark.parametrize("activity", ["surgery", "", "medical", "Business"])
def test_other_activities_are_refused(activity):
    with pytest.raises(ValueError, match="follow your doctor"):
        find_dates(activity, TRIAL_PERSON, DELHI, FIRST)


def test_impossible_places_are_refused():
    with pytest.raises(ValueError):
        find_dates("study", TRIAL_PERSON, Place(95, 0, "UTC"), FIRST)


def test_planet_order():
    """The houses in a piece are in the order of PLANET_NAMES."""
    read = read_day(DELHI, date(2027, 1, 4))
    piece = read.pieces[3]
    places = dict(zip(PLANET_NAMES, piece.houses))
    assert (places["Rahu"] - places["Ketu"]) % 12 == 6
    assert (piece.lagna + places["Moon"] - 1) % 12 == piece.moon_sign
    assert (piece.lagna + places["Sun"] - 1) % 12 == piece.sun_sign


# --- The margin, the rounded minutes and the morning --------------------------

def test_windows_keep_ten_minutes_from_the_three_parts(trial):
    """Modern method: another almanac's sunrise may shift Rahu Kaal,
    Yamaganda and Gulika by a few minutes, so no window comes closer than 10
    minutes to them. Compromises too."""
    margin = timedelta(minutes=muhurta.EDGE_MARGIN) - timedelta(seconds=1)
    checked = 0
    for found in trial.values():
        for result in found.days:
            windows = list(result.windows)
            if result.compromise is not None:
                windows.append(result.compromise)
            for window in windows:
                for name in muhurta.DAY_PARTS:
                    start, end = muhurta.part_times(result.day, name)
                    zone = window.start.tzinfo.key
                    part_start = muhurta.local_time(start, zone)
                    part_end = muhurta.local_time(end, zone)
                    assert (
                        window.end <= part_start - margin
                        or window.start >= part_end + margin
                    ), (window.start, name)
                checked += 1
    assert checked > 500


def test_keep_margin_by_hand():
    """A start 4 minutes after the end of Rahu Kaal moves to 10 minutes; an
    end 12 minutes before Gulika stays."""
    minute = muhurta.MINUTE
    parts = ((10.0, 10.1), (10.5, 10.6))
    start, end = muhurta.keep_margin(10.1 + 4 * minute, 10.5 - 12 * minute,
                                     parts)
    assert abs(start - (10.1 + 10 * minute)) < 1e-9
    assert end == 10.5 - 12 * minute
    start, end = muhurta.keep_margin(10.1, 10.5, parts)
    assert abs(start - (10.1 + 10 * minute)) < 1e-9
    assert abs(end - (10.5 - 10 * minute)) < 1e-9


def test_45_minutes_are_counted_on_the_rounded_times():
    """A stretch of 45 minutes and 10 seconds that starts at 10:00:40 is
    10:01 to 10:45 on the clock: 44 minutes, so it is not offered."""
    zone = "Asia/Kolkata"
    start = julian_day(datetime(2027, 1, 4, 10, 0, 40), zone)
    end = start + (45 * 60 + 10) / 86400
    day = read_day(DELHI, date(2027, 1, 4))
    piece = replace_piece(day.pieces[0], start, end)
    judgement = muhurta.judge("business", TRIAL_PERSON, day, piece)
    assert muhurta.make_window([(piece, judgement)], (0, 1e9), zone) is None
    longer = replace_piece(piece, start, end + 60 / 86400)
    window = muhurta.make_window([(longer, judgement)], (0, 1e9), zone)
    assert window.minutes == 45


def replace_piece(piece: muhurta.Piece, start: float, end: float):
    """Takes a piece. Gives the same piece with other start and end."""
    return replace(piece, start=start, end=end)


def test_the_morning_window_is_the_best_one_before_noon(trial):
    found = 0
    for search in trial.values():
        for result in search.days:
            mornings = []
            for window in result.windows:
                if window.start.hour < muhurta.MORNING_ENDS:
                    mornings.append(window)
            if result.morning is None:
                assert not mornings
                continue
            found += 1
            assert result.morning.start.hour < muhurta.MORNING_ENDS
            assert not result.morning.breaks
            if mornings:
                assert result.morning is mornings[0]
    assert found > 50


def test_windows_that_follow_each_other():
    """Two windows less than 3 minutes apart read as one span."""
    golden = muhurta.find_for_chart(
        "business", main_chart(), MYSURU,
        datetime(2026, 12, 8, 12, tzinfo=timezone.utc),
    )
    second = golden.choices[1]
    assert muhurta.follows(*second.windows[:2])
    first = golden.choices[0]
    assert len(first.windows) == 1 or not muhurta.follows(*first.windows[:2])


def test_a_birth_star_can_close_a_date_that_the_sky_leaves_open():
    """Chitra (TRIAL_PERSON) and another star: the days that pass without
    the personal rules are the same for both, and each person's own passing
    dates are among them."""
    other = Person(0, 0, 0)
    first = date(2027, 1, 1)
    closed_by_star = 0
    for offset in range(20):
        day = first + timedelta(days=offset)
        open_for_sky = muhurta.opens_without_person(
            "business", TRIAL_PERSON, DELHI, day
        )
        assert open_for_sky == muhurta.opens_without_person(
            "business", other, DELHI, day
        )
        own = muhurta.judge_day("business", TRIAL_PERSON, DELHI, day)
        if own.windows:
            assert open_for_sky
        elif open_for_sky:
            closed_by_star += 1
    assert closed_by_star >= 1
