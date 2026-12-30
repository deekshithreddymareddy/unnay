"""Sade Sati for the whole life.

Saturn's dates are compared with published ones here, and with PyJHora in
tests/test_against_pyjhora.py.
"""

import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import pytest

from made_up_charts import main_chart
from vama import calculate_chart, ephemeris
from vama.constants import SIGNS
from vama.sade_sati import (
    BREAK_NOW, NOT_NOW, YEAR, answer_sade_sati, changes_in_decade,
    find_cycles, saturn_stays, three_signs,
)

INDIA = timezone(timedelta(hours=5, minutes=30))
NOW = datetime(2026, 12, 8, 9, tzinfo=timezone.utc)


def chart_with_moon_in(sign, year, month, day=1):
    """Gives a made-up birth from that day on, when the Moon is in the sign."""
    moment = datetime(year, month, day, 12)
    for _ in range(30):
        chart = calculate_chart(moment, 28.65, 77.23, tz="Asia/Kolkata")
        moon = chart.planets["Moon"].point
        # Not at the edge of the sign, so that nothing depends on minutes.
        if moon.sign == sign and 3 < moon.degree_in_sign < 27:
            return chart
        moment += timedelta(days=1)
    raise ValueError("The Moon visits every sign within 30 days")


# --- Saturn's dates --------------------------------------------------------

# Indian time, Lahiri, New Delhi. From astromitra.com/transit/
# saturn-ingress-dates, pages 1902 to 2022, and the last two from
# panchangbodh.com/en/planets/saturn-transit.
PUBLISHED_ENTRIES = [
    ("Capricorn", datetime(1902, 2, 11, 14, 55)),
    ("Capricorn", datetime(1902, 11, 5, 23, 14)),
    ("Aries", datetime(1909, 7, 9, 8, 20)),
    ("Pisces", datetime(1909, 9, 1, 23, 17)),
    ("Leo", datetime(1921, 2, 23, 13, 30)),
    ("Virgo", datetime(1921, 8, 8, 14, 8)),
    ("Capricorn", datetime(1931, 4, 12, 3, 57)),
    ("Capricorn", datetime(1931, 12, 24, 20, 33)),
    ("Cancer", datetime(1946, 6, 8, 17, 13)),
    ("Leo", datetime(1948, 7, 26, 14, 3)),
    ("Virgo", datetime(1950, 9, 20, 5, 59)),
    ("Virgo", datetime(2012, 5, 16, 8, 12)),
    ("Libra", datetime(2012, 8, 4, 7, 0)),
    ("Scorpio", datetime(2014, 11, 2, 20, 40)),
    ("Sagittarius", datetime(2017, 1, 26, 19, 56)),
    ("Scorpio", datetime(2017, 6, 21, 3, 45)),
    ("Sagittarius", datetime(2017, 10, 26, 16, 24)),
    ("Aquarius", datetime(2022, 4, 29, 9, 36)),
    ("Capricorn", datetime(2022, 7, 12, 13, 19)),
    ("Pisces", datetime(2025, 3, 29, 21, 44)),
    ("Aries", datetime(2027, 6, 3, 5, 28)),
]


@pytest.mark.parametrize("sign, published", PUBLISHED_ENTRIES)
def test_published_sign_entries(sign, published):
    """Within a few hours. Saturn is so slow that 10 seconds of arc, about the
    difference between two ways to use the ayanamsa, can take it two hours.
    """
    published = published.replace(tzinfo=INDIA)
    gaps = []
    for stay in saturn_stays(published - 3 * YEAR, published + 3 * YEAR):
        if SIGNS[stay.sign_index] == sign:
            gaps.append(abs(stay.start - published))
    assert min(gaps) < timedelta(hours=4)


def test_table_against_the_ephemeris_day_by_day():
    """Saturn is in the sign of the table on every tenth day of 120 years."""
    for stay in saturn_stays(
        datetime(1950, 1, 1), datetime(2069, 12, 31)
    ):
        moment = stay.start + timedelta(minutes=1)
        while moment < stay.end:
            longitude = ephemeris.sidereal_longitude(
                ephemeris.julian_day(moment), "Saturn"
            )
            assert int(longitude // 30) == stay.sign_index
            moment += timedelta(days=10)


def test_changes_are_exact_to_a_minute():
    minute = timedelta(minutes=1)
    for decade in (1990, 2000, 2010):
        for moment, sign in changes_in_decade(decade):
            signs = []
            for at in (moment - minute, moment + minute):
                longitude = ephemeris.sidereal_longitude(
                    ephemeris.julian_day(at), "Saturn"
                )
                signs.append(int(longitude // 30))
            assert signs[0] != signs[1]
            assert signs[1] == sign


def test_no_gaps_between_stays():
    stays = saturn_stays(datetime(1900, 1, 1), datetime(2100, 1, 1))
    for stay, following in zip(stays, stays[1:]):
        assert stay.end == following.start
        step = (following.sign_index - stay.sign_index) % 12
        assert step in (1, 11)  # one sign ahead, or one back


# --- The cycles ------------------------------------------------------------

def test_first_cycle_has_the_published_dates():
    """Moon in Libra, so Saturn in Virgo, Libra and Scorpio."""
    answer = answer_sade_sati(main_chart(), NOW)
    assert answer["moon_sign"] == "Libra"
    assert answer["signs"] == ["Virgo", "Libra", "Scorpio"]
    first = answer["cycles"][0]
    assert first["end"] == "26 Oct 2017"
    assert first["state"] == "past"
    assert not first["at_birth"]
    names = [phase["phase"] for phase in first["phases"]]
    assert names == ["Rising", "Peak", "Setting"]
    dates = []
    for phase in first["phases"]:
        dates.append([(s["start"], s["end"]) for s in phase["stays"]])
    # Saturn turned back over 0 Libra in 2012 and over 0 Sagittarius in 2017.
    assert dates[0][1] == ("16 May 2012", "4 Aug 2012")
    assert dates[1] == [
        ("15 Nov 2011", "16 May 2012"), ("4 Aug 2012", "2 Nov 2014"),
    ]
    assert dates[2] == [
        ("2 Nov 2014", "26 Jan 2017"), ("21 Jun 2017", "26 Oct 2017"),
    ]


def test_every_cycle_is_complete_and_about_30_years_apart():
    for sign in SIGNS:
        cycles = find_cycles(chart_with_moon_in(sign, 1990, 1))
        assert 3 <= len(cycles) <= 4
        for cycle in cycles:
            signs = {stay.sign_index for stay in cycle.stays}
            assert len(signs) == 3
            assert 6.5 * YEAR < cycle.end - cycle.start < 9 * YEAR
            assert cycle.start == cycle.stays[0].start
            assert cycle.end == cycle.stays[-1].end
        for cycle, following in zip(cycles, cycles[1:]):
            assert 28 * YEAR < following.start - cycle.start < 31 * YEAR


def test_cycles_start_before_age_100():
    chart = chart_with_moon_in("Aries", 1990, 1)
    for cycle in find_cycles(chart):
        assert cycle.end > chart.utc_time
        assert cycle.start < chart.utc_time + 100 * YEAR


def test_birth_during_sade_sati():
    """Saturn was in Libra in 2013, the sign of this Moon."""
    chart = chart_with_moon_in("Libra", 2013, 3)
    answer = answer_sade_sati(chart, chart.utc_time + timedelta(days=1))
    first, second = answer["cycles"][:2]
    assert first["at_birth"]
    assert first["state"] == "now"
    assert first["number"] == 1
    assert first["end"] == "26 Oct 2017"
    assert first["years"] == "2009 to 2017"
    assert answer["result"] == "Peak phase now"
    # The rising phase was over before this birth.
    for stay in first["phases"][0]["stays"]:
        assert stay["before_birth"]
    assert not first["phases"][2]["stays"][0]["before_birth"]
    assert not second["at_birth"]


def test_birth_while_saturn_has_stepped_out():
    """Saturn left Libra on 16 May 2012 and came back on 4 August."""
    chart = chart_with_moon_in("Scorpio", 2012, 6)
    answer = answer_sade_sati(chart, chart.utc_time + timedelta(days=1))
    assert answer["cycles"][0]["at_birth"]
    assert answer["cycles"][0]["start"] == "15 Nov 2011"
    assert answer["result"] == BREAK_NOW
    assert "comes back to Libra on 4 Aug 2012" in answer["now_text"]


def test_birth_before_saturns_last_short_visit():
    """Saturn was in Sagittarius in March 2017, then in Scorpio once more."""
    chart = chart_with_moon_in("Libra", 2017, 3)
    cycles = find_cycles(chart)
    assert cycles[0].start < chart.utc_time < cycles[0].end
    answer = answer_sade_sati(chart, chart.utc_time)
    assert answer["result"] == BREAK_NOW
    assert "on 21 Jun 2017" in answer["now_text"]


def test_births_one_minute_before_and_after_the_moon_changes_sign():
    """The three signs move by one, and so do the stays of Saturn."""
    before = chart_with_moon_in("Aries", 1990, 1).utc_time
    after = before + timedelta(days=3)
    while after - before > timedelta(seconds=1):
        middle = before + (after - before) / 2
        day = ephemeris.julian_day(middle)
        if ephemeris.sidereal_longitude(day, "Moon") < 30:
            before = middle
        else:
            after = middle

    charts = []
    for moment in (
        before - timedelta(minutes=1), after + timedelta(minutes=1),
    ):
        charts.append(calculate_chart(
            moment.replace(tzinfo=None), 20.0, 78.0, utc_offset=timedelta(0)
        ))
    first, second = charts
    assert first.planets["Moon"].point.sign == "Aries"
    assert second.planets["Moon"].point.sign == "Taurus"
    assert three_signs(first) == [11, 0, 1]
    assert three_signs(second) == [0, 1, 2]
    # The second person's cycle begins when Saturn first enters Aries.
    for ours, theirs in zip(find_cycles(first), find_cycles(second)):
        in_aries = [stay for stay in ours.stays if stay.sign_index == 0]
        assert theirs.start == in_aries[0].start


# --- Where the person is now -----------------------------------------------

def test_now_agrees_with_saturns_real_sign():
    """Every month from birth to age 110."""
    chart = main_chart()
    signs = three_signs(chart)
    found = set()
    for month in range(110 * 12):
        now = chart.utc_time + timedelta(days=month * 30.4)
        longitude = ephemeris.sidereal_longitude(
            ephemeris.julian_day(now), "Saturn"
        )
        sign = int(longitude // 30)
        result = answer_sade_sati(chart, now)["result"]
        found.add(result)
        if sign in signs:
            phase = ("Rising", "Peak", "Setting")[signs.index(sign)]
            assert result == f"{phase} phase now"
        else:
            assert result in (NOT_NOW, BREAK_NOW)
    assert len(found) == 5


def test_people_over_100_get_the_right_answer_too():
    """Born on 9 March 1924 with the Moon in Aries. Saturn is in Pisces."""
    chart = calculate_chart(
        datetime(1924, 3, 9, 10), 17.38405, 78.45636, tz="Asia/Kolkata"
    )
    assert chart.rashi == "Mesha"
    answer = answer_sade_sati(chart, NOW)
    assert answer["result"] == "Rising phase now"
    assert "Saturn is in Pisces" in answer["now_text"]
    assert answer["cycles"][-1]["state"] == "now"
    # Without today's date the list ends at age 100.
    assert len(find_cycles(chart)) == len(answer["cycles"]) - 1


def test_states_and_the_current_stay():
    chart = main_chart()
    now = datetime(2012, 6, 1, tzinfo=timezone.utc)
    answer = answer_sade_sati(chart, now)
    states = [cycle["state"] for cycle in answer["cycles"]]
    assert states[0] == "now"
    assert set(states[1:]) == {"future"}
    current = []
    for cycle in answer["cycles"]:
        for phase in cycle["phases"]:
            for stay in phase["stays"]:
                if stay["current"]:
                    current.append((phase["phase"], stay["start"]))
    assert current == [("Rising", "16 May 2012")]
    assert answer["now_text"] == (
        "You are in the rising phase of Sade Sati. Saturn is in Virgo until "
        "4 Aug 2012, and this Sade Sati ends on 26 Oct 2017."
    )


def test_text_between_two_cycles():
    answer = answer_sade_sati(main_chart(), NOW)
    following = answer["cycles"][1]
    assert answer["result"] == NOT_NOW
    assert answer["now_text"] == (
        "You are not in Sade Sati now. The next one starts on "
        f"{following['start']} and ends on {following['end']}."
    )


def test_nobody_reads_that_there_will_be_no_next_one():
    """The list ends at age 100, but a page must not hint at the end of a life."""
    chart = chart_with_moon_in("Taurus", 1900, 2)
    answer = answer_sade_sati(chart, NOW)
    assert answer["result"] == NOT_NOW
    assert answer["now_text"] == (
        "You are not in Sade Sati now. The most recent one ended on "
        f"{answer['cycles'][-1]['end']}."
    )


# --- Calm words, speed and limits ------------------------------------------

def test_words_are_calm():
    """No fear, no remedies, and the note says where the rule comes from."""
    texts = []
    for year in (2010, 2013, 2016, 2026):
        now = datetime(year, 12, 1, tzinfo=timezone.utc)
        texts.append(json.dumps(answer_sade_sati(main_chart(), now)))
    text = " ".join(texts).lower()
    for word in (
        "death", "die", "illness", "disease", "accident", "danger", "suffer",
        "loss", "bad", "evil", "afflict", "remedy", "gemstone", "puja", "fear",
        "misfortune",
    ):
        assert not re.search(rf"\b{word}", text), word
    assert "about a quarter" in text
    assert "phaladeepika" in text
    assert "came later" in text


def test_it_is_fast_enough_for_a_page():
    chart = main_chart()
    changes_in_decade.cache_clear()
    start = time.perf_counter()
    answer_sade_sati(chart, NOW)
    first_time = time.perf_counter() - start
    start = time.perf_counter()
    answer_sade_sati(chart, NOW)
    second_time = time.perf_counter() - start
    # The first page after a start was measured at 0.08 seconds. The limit is
    # wide because the computer may be busy.
    assert first_time < 1
    assert second_time < 0.05


def test_many_pages_at_the_same_time():
    chart = main_chart()
    expected = answer_sade_sati(chart, NOW)
    changes_in_decade.cache_clear()
    with ThreadPoolExecutor(8) as pool:
        tasks = [
            pool.submit(answer_sade_sati, chart, NOW) for _ in range(24)
        ]
        for task in tasks:
            assert task.result() == expected


@pytest.mark.parametrize("year", [1801, 1805, 2290, 2340, 2398])
def test_the_ends_of_the_planet_data_never_crash(year):
    chart = calculate_chart(
        datetime(year, 6, 1, 12), 28.65, 77.23, utc_offset=timedelta(hours=5.5)
    )
    for age in (0, 40, 99):
        answer = answer_sade_sati(chart, chart.utc_time + age * YEAR)
        assert answer["now_text"]
