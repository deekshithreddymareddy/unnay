"""The dates of the sky that all paid reports use, compared with PyJHora."""

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from vama import sky
from vama.constants import PLANET_NAMES

ANSWERS = json.loads(
    (Path(__file__).resolve().parent / "pyjhora" / "sky.json").read_text(
        encoding="utf-8"
    )
)
SLOW = ("Jupiter", "Saturn", "Rahu", "Ketu")
FIRST = datetime(2026, 1, 1, tzinfo=timezone.utc)
MOST_APART = timedelta(seconds=3)


def last_day(planet: str) -> datetime:
    """Takes a planet. Gives the moment at which its saved answers stop."""
    if planet in SLOW:
        return datetime(2033, 1, 1, tzinfo=timezone.utc)
    return datetime(2027, 1, 1, tzinfo=timezone.utc)


def utc(text: str) -> datetime:
    """Takes a saved moment. Gives it in UTC."""
    return datetime.fromisoformat(text).replace(tzinfo=timezone.utc)


@pytest.mark.parametrize("planet", PLANET_NAMES)
def test_sign_changes_are_those_of_pyjhora(planet):
    ours = sky.sign_changes(planet, FIRST, last_day(planet))
    theirs = ANSWERS["signs"][planet]
    assert len(ours) == len(theirs)
    for change, (moment, sign) in zip(ours, theirs):
        assert change.sign_index == sign
        assert abs(change.moment - utc(moment)) <= MOST_APART


@pytest.mark.parametrize("planet", sky.TURNING)
def test_turns_are_those_of_pyjhora(planet):
    ours = sky.turns(planet, FIRST, last_day(planet))
    theirs = ANSWERS["turns"][planet]
    assert len(ours) == len(theirs)
    for turn, (moment, backwards) in zip(ours, theirs):
        assert turn.backwards == bool(backwards)
        assert abs(turn.moment - utc(moment)) <= MOST_APART


def test_new_and_full_moons_are_those_of_pyjhora():
    ours = sky.moon_days(FIRST, datetime(2027, 1, 1, tzinfo=timezone.utc))
    assert len(ours) == len(ANSWERS["moons"])
    for moon, (moment, half) in zip(ours, ANSWERS["moons"]):
        assert moon.kind == (sky.FULL_MOON if half else sky.NEW_MOON)
        assert abs(moon.moment - utc(moment)) <= MOST_APART


def test_stays_have_no_gap():
    end = last_day("Jupiter")
    for planet in SLOW:
        stays = sky.stays(planet, FIRST, end)
        assert stays[0].start == FIRST and stays[-1].end == end
        for before, after in zip(stays, stays[1:]):
            assert before.end == after.start
            assert before.sign_index != after.sign_index


def test_rahu_and_ketu_are_always_opposite():
    end = last_day("Rahu")
    rahu = sky.sign_changes("Rahu", FIRST, end)
    ketu = sky.sign_changes("Ketu", FIRST, end)
    for one, other in zip(rahu, ketu, strict=True):
        assert one.moment == other.moment
        assert (one.sign_index + 6) % 12 == other.sign_index
