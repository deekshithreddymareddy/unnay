"""Kharmas, the time in which many families begin nothing new."""

from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from vama import sky
from vama.ephemeris import julian_day
from vama.kharmas import (
    KHARMAS_SIGNS, PISCES, SAGITTARIUS, WAITING, is_kharmas, kharmas_between,
)
from vama.muhurta import ACTIVITIES, LISTS, NOT_FOR_ORDERS

INDIA = ZoneInfo("Asia/Kolkata")


def local(year: int, month: int, day: int) -> datetime:
    """Gives midnight in India."""
    return datetime(year, month, day, tzinfo=INDIA)


def test_the_times_are_those_of_other_almanacs():
    """panchangbodh.com and astrotalk.com, read on 24 December 2026: from 16
    December 2026, 10:25 AM, to 14 January 2027, 9:10 PM, and from 15 March
    2027, 7:00 AM, to 14 April 2027, 3:28 PM."""
    found = kharmas_between(local(2027, 1, 1), local(2027, 12, 1))
    times = []
    for item in found:
        for moment in (item.start, item.end):
            times.append(f"{moment.astimezone(INDIA):%Y-%m-%d %H:%M}")
    assert [item.sign_index for item in found] == [SAGITTARIUS, PISCES]
    assert times == ["2026-12-16 10:25", "2027-01-14 21:10",
                     "2027-03-15 07:00", "2027-04-14 15:28"]


def test_there_are_two_in_every_year_and_the_sun_is_there():
    for year in range(2020, 2040):
        found = kharmas_between(local(year, 2, 1), local(year + 1, 2, 1))
        assert [item.sign_index for item in found] == [PISCES, SAGITTARIUS]
        for item in found:
            assert timedelta(days=29) < item.end - item.start < timedelta(31)
            middle = item.start + (item.end - item.start) / 2
            assert sky.sign_at(julian_day(middle), "Sun") == item.sign_index


def test_only_a_time_that_touches_the_days_is_given():
    end = datetime(2027, 1, 14, 15, 41, tzinfo=timezone.utc)
    assert kharmas_between(end, local(2027, 3, 15)) == []
    assert len(kharmas_between(end - timedelta(hours=1), end)) == 1


def test_which_occasions_wait():
    """A wedding has its own list of signs, without these two."""
    for activity in (*ACTIVITIES, *NOT_FOR_ORDERS):
        for sign in range(12):
            waits = activity in WAITING and sign in KHARMAS_SIGNS
            assert is_kharmas(activity, sign) == waits
    assert not set(LISTS["wedding"].sun_signs) & set(KHARMAS_SIGNS)
    assert not is_kharmas("journey", SAGITTARIUS)
