"""Birth time conversion and rejection of unusable input."""

import json
import zoneinfo
from datetime import datetime, timedelta, timezone
from importlib.resources import files
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from vama import calculate_chart, ephemeris
from vama.birthtime import (
    OLD_CLOCKS_FILE, SHARED_CLOCKS, clock_at, offset_text, to_utc,
)

DELHI = (28.6139, 77.2090)
PLACES = Path(__file__).resolve().parent.parent / "vama_web/data/places.tsv"


def test_ist_is_five_and_a_half_hours_ahead():
    assert to_utc(datetime(1995, 6, 1, 5, 30), tz="Asia/Kolkata") == datetime(
        1995, 6, 1, tzinfo=timezone.utc
    )


def test_indian_war_time_is_six_and_a_half_hours_ahead():
    assert to_utc(datetime(1943, 6, 1, 6, 30), tz="Asia/Kolkata") == datetime(
        1943, 6, 1, tzinfo=timezone.utc
    )


@pytest.mark.parametrize("year, expected", [
    (1943, True), (1947, False), (1995, False),
])
def test_war_time_is_pointed_out(year, expected):
    chart = calculate_chart(datetime(year, 6, 1, 12), *DELHI, tz="Asia/Kolkata")
    assert any("war time" in w for w in chart.warnings) == expected


@pytest.mark.parametrize("year, tz, offset", [
    (1945, "Europe/Stockholm", "UTC+1:00"),
    (1960, "Africa/Dar_es_Salaam", "UTC+2:45"),
    (1950, "America/Curacao", "UTC-4:30"),
    (1970, "Europe/Stockholm", None),
    (1945, "America/New_York", None),
    (1945, "Asia/Kolkata", None),
])
def test_borrowed_clocks_are_pointed_out(year, tz, offset):
    chart = calculate_chart(datetime(year, 6, 15, 12), 12, 12, tz=tz)
    found = [w for w in chart.warnings if "not fully recorded" in w]
    if offset is None:
        assert found == []
    else:
        assert len(found) == 1 and f"We used {offset}." in found[0]


def test_borrowed_clocks_are_those_of_the_installed_data():
    """A new version of tzdata can merge more zones."""
    merged = set()
    rules = files("tzdata").joinpath("zoneinfo/tzdata.zi").read_text()
    for line in rules.splitlines():
        if line.startswith("L "):
            merged.add(line.split()[2])
    used = set()
    lines = PLACES.read_text(encoding="utf-8").splitlines()
    for line in lines[1:]:
        used.add(line.split("	")[5])
    assert SHARED_CLOCKS == merged & used


def test_the_clocks_do_not_depend_on_the_computer():
    """A home computer and a server must make the same chart."""
    assert zoneinfo.TZPATH == ()


def test_old_clocks_join_the_installed_data():
    """From 1970 on, and in every zone, both must say the same."""
    clocks = json.loads(OLD_CLOCKS_FILE.read_text(encoding="utf-8"))
    assert set(clocks) == SHARED_CLOCKS
    for name in SHARED_CLOCKS:
        old, new = clock_at(name, 1969), ZoneInfo(name)
        for month in range(12 * 55):
            moment = datetime(1970 + month // 12, month % 12 + 1, 15)
            assert (moment.replace(tzinfo=old).utcoffset()
                    == moment.replace(tzinfo=new).utcoffset()), (name, moment)


def test_offset_text():
    assert offset_text(timedelta(hours=5, minutes=30)) == "UTC+5:30"
    assert offset_text(timedelta(hours=-3, minutes=-30)) == "UTC-3:30"
    assert offset_text(timedelta(0)) == "UTC+0:00"


@pytest.mark.parametrize("latitude, longitude", [
    (51.5085, -0.1257), (64.1355, -21.8954), DELHI,
], ids=["London", "Reykjavik", "Delhi"])
def test_lagna_that_may_change_is_pointed_out(latitude, longitude):
    """Far north, a sign can rise so fast that one degree takes a minute."""
    warned = 0
    for number in range(400):
        birth = datetime(1990, 1, 1) + timedelta(minutes=number * 1327)
        signs = []
        for minutes in (0, -3, 3):
            chart = calculate_chart(
                birth + timedelta(minutes=minutes), latitude, longitude,
                utc_offset=timedelta(0),
            )
            signs.append(chart.lagna.point.sign)
            if minutes == 0:
                is_warned = any("Lagna is close" in w for w in chart.warnings)
        warned += is_warned
        if len(set(signs)) > 1:
            assert is_warned
    assert 0 < warned < 80


def test_explicit_offset_matches_timezone():
    local = datetime(1995, 6, 1, 12)
    assert to_utc(local, utc_offset=timedelta(hours=5.5)) == to_utc(
        local, tz="Asia/Kolkata"
    )


@pytest.mark.parametrize("local, message", [
    (datetime(2021, 3, 14, 2, 30), "did not exist"),
    (datetime(2021, 11, 7, 1, 30), "happened twice"),
])
def test_clock_change_times_are_rejected(local, message):
    with pytest.raises(ValueError, match=message):
        to_utc(local, tz="America/New_York")


@pytest.mark.parametrize("arguments", [
    {},
    {"tz": "Asia/Kolkata", "utc_offset": timedelta(hours=5.5)},
    {"tz": "Asia/Atlantis"},
])
def test_bad_timezone_arguments(arguments):
    with pytest.raises(ValueError):
        to_utc(datetime(1995, 6, 1), **arguments)


@pytest.mark.parametrize("local, latitude, longitude", [
    (datetime(1800, 12, 31), *DELHI),
    (datetime(2399, 1, 1), *DELHI),
    (datetime(1995, 6, 1), 80.0, 20.0),
    (datetime(1995, 6, 1), 28.6, 181.0),
    (datetime(1995, 6, 1), float("nan"), 77.2),
    (datetime(1995, 6, 1), 28.6, float("nan")),
])
def test_out_of_range_input(local, latitude, longitude):
    with pytest.raises(ValueError):
        calculate_chart(local, latitude, longitude, tz="Asia/Kolkata")


def test_first_and_last_supported_moments_work():
    for local in (datetime(1801, 1, 1), datetime(2398, 12, 31, 23, 59)):
        calculate_chart(local, *DELHI, utc_offset=timedelta(hours=14))
        calculate_chart(local, *DELHI, utc_offset=timedelta(hours=-12))


def test_missing_data_files_are_an_error(monkeypatch):
    monkeypatch.setattr(
        ephemeris, "EPHE_DIR", ephemeris.EPHE_DIR / "does-not-exist"
    )
    with pytest.raises(ephemeris.EphemerisError):
        calculate_chart(datetime(1995, 6, 1), *DELHI, tz="Asia/Kolkata")
