import math
from datetime import datetime, timedelta, timezone

import pytest

from vama.constants import DASHA_SEQUENCE
from vama.dasha import pratyantardashas, vimshottari
from vama.zodiac import locate

BIRTH = datetime(1990, 1, 1, tzinfo=timezone.utc)


def test_moon_at_nakshatra_start_gives_full_first_dasha():
    result = vimshottari(0.0, BIRTH)
    assert result.birth_lord == "Ketu"
    assert result.balance_years == 7
    assert result.mahadashas[0].end == BIRTH + timedelta(days=7 * 365.25)


def test_moon_halfway_through_nakshatra_gives_half_the_dasha():
    # Middle of Bharani, ruled by Venus (20 years).
    result = vimshottari(20.0, BIRTH)
    assert result.birth_lord == "Venus"
    assert result.balance_years == pytest.approx(10)


def test_lords_follow_the_fixed_order():
    lords = [m.lord for m in vimshottari(0.0, BIRTH).mahadashas]
    assert lords == [
        "Ketu", "Venus", "Sun", "Moon", "Mars", "Rahu", "Jupiter", "Saturn",
        "Mercury", "Ketu",
    ]


@pytest.mark.parametrize("moon", [0.0, 5.5, 93.98, 200.0, 359.999])
def test_timeline_has_no_gaps_and_covers_120_years(moon):
    result = vimshottari(moon, BIRTH)
    assert result.mahadashas[0].start == BIRTH
    for maha, following in zip(result.mahadashas, result.mahadashas[1:]):
        assert maha.end == following.start
    for maha in result.mahadashas:
        assert maha.antardashas[0].start == maha.start
        assert abs(maha.antardashas[-1].end - maha.end) < timedelta(seconds=1)
        for antar, following in zip(maha.antardashas, maha.antardashas[1:]):
            assert antar.end == following.start
    cover = result.mahadashas[-1].end - BIRTH
    assert cover >= timedelta(days=120 * 365.25 - 1)


def test_full_mahadasha_starts_with_its_own_antardasha():
    for maha in vimshottari(93.98, BIRTH).mahadashas[1:]:
        assert len(maha.antardashas) == 9
        assert maha.antardashas[0].lord == maha.lord


def test_antardasha_length():
    # Venus-Venus lasts 20 * 20 / 120 years.
    venus = vimshottari(0.0, BIRTH).mahadashas[1]
    first = venus.antardashas[0]
    expected = 20 * 20 / 120 * 365.25
    assert (first.end - first.start).total_seconds() / 86400 == pytest.approx(
        expected
    )


def test_birth_lord_always_matches_the_nakshatra_lord():
    for index in range(28):
        edge = index * 360 / 27
        for moon in (
            edge, math.nextafter(edge, -1), math.nextafter(edge, 400)
        ):
            result = vimshottari(moon, BIRTH)
            assert result.birth_lord == locate(moon).nakshatra_lord
            assert result.mahadashas[0].start == BIRTH
            assert result.at(BIRTH + timedelta(days=1)) is not None


def test_lookup_by_date():
    result = vimshottari(0.0, BIRTH)
    maha, antar = result.at(BIRTH)
    assert (maha.lord, antar.lord) == ("Ketu", "Ketu")
    assert result.at(BIRTH - timedelta(days=1)) is None


# --- Pratyantardashas, the third level -------------------------------------

def test_nine_pratyantardashas_start_with_the_antardasha_lord():
    """Brihat Parashara Hora Shastra 51.2."""
    maha = vimshottari(0.0, BIRTH).mahadashas[1]
    antar = maha.antardashas[3]
    assert (maha.lord, antar.lord) == ("Venus", "Mars")
    lords = [period.lord for period in pratyantardashas(maha, antar)]
    assert lords == [
        "Mars", "Rahu", "Jupiter", "Saturn", "Mercury", "Ketu", "Venus", "Sun",
        "Moon",
    ]


def test_pratyantardasha_length():
    """Venus-Venus-Venus: 20 x 20 x 20 / (120 x 120) years (verse 61.1)."""
    maha = vimshottari(0.0, BIRTH).mahadashas[1]
    first = pratyantardashas(maha, maha.antardashas[0])[0]
    expected = 20 * 20 * 20 / (120 * 120) * 365.25
    days = (first.end - first.start).total_seconds() / 86400
    assert days == pytest.approx(expected)


@pytest.mark.parametrize("moon", [0.0, 5.5, 93.98, 200.0, 359.999])
def test_pratyantardashas_fill_every_antardasha(moon):
    """No gaps, and each planet has its own share."""
    years_of = dict(DASHA_SEQUENCE)
    result = vimshottari(moon, BIRTH)
    for maha in result.mahadashas:
        for antar in maha.antardashas:
            periods = pratyantardashas(maha, antar, result.year_days)
            assert periods[0].start == antar.start
            assert periods[-1].end == antar.end
            for period, following in zip(periods, periods[1:]):
                assert period.start < period.end == following.start
            if antar.start == BIRTH:
                continue
            assert len(periods) == 9
            for period in periods:
                share = (period.end - period.start) / (antar.end - antar.start)
                assert share == pytest.approx(years_of[period.lord] / 120)


def test_first_antardasha_of_a_life_is_counted_from_its_full_start():
    """Moon at 0.1 of Ashwini: 0.7 years of the Ketu mahadasha are over.

    Ketu-Ketu took 7 x 7 / 120 = 0.408 years, so Ketu-Venus (1.167 years) began
    0.292 years before birth. Its first parts are Venus (20/120 of it, 0.194
    years) and the Sun (6/120, 0.058 years), together 0.253 years. Both were
    over. The Moon's part (10/120) was running and ends 0.350 years after the
    start, which is 0.058 years after birth.
    """
    result = vimshottari(0.1 * 360 / 27, BIRTH)
    maha = result.mahadashas[0]
    antar = maha.antardashas[0]
    assert (maha.lord, antar.lord) == ("Ketu", "Venus")
    assert antar.start == BIRTH

    periods = pratyantardashas(maha, antar, result.year_days)
    lords = [period.lord for period in periods]
    assert lords == [
        "Moon", "Mars", "Rahu", "Jupiter", "Saturn", "Mercury", "Ketu",
    ]
    assert periods[0].start == BIRTH
    years = (periods[0].end - BIRTH).total_seconds() / 86400 / 365.25
    assert years == pytest.approx(0.35 - (0.7 - 49 / 120), abs=1e-6)


def test_first_antardasha_gives_the_same_parts_as_an_uncut_one():
    """Two births in the same dasha, the second one 100 days later."""
    later = BIRTH + timedelta(days=100)
    first = vimshottari(0.0, BIRTH)
    second = vimshottari(100 / (7 * 365.25) * 360 / 27, later)
    uncut = pratyantardashas(
        first.mahadashas[0], first.mahadashas[0].antardashas[0]
    )
    cut = pratyantardashas(
        second.mahadashas[0], second.mahadashas[0].antardashas[0]
    )
    still_running = [period for period in uncut if period.end > later]
    assert len(cut) == len(still_running) < 9
    for mine, full in zip(cut, still_running):
        assert mine.lord == full.lord
        assert abs(mine.end - full.end) < timedelta(seconds=1)
    assert cut[0].start == later


def test_another_year_length_is_respected():
    result = vimshottari(93.98, BIRTH, year_days=360.0)
    maha = result.mahadashas[2]
    periods = pratyantardashas(maha, maha.antardashas[4], result.year_days)
    assert len(periods) == 9
    assert periods[0].start == maha.antardashas[4].start
    share = (periods[0].end - periods[0].start) / (
        maha.antardashas[4].end - maha.antardashas[4].start
    )
    years_of = dict(DASHA_SEQUENCE)
    assert share == pytest.approx(years_of[periods[0].lord] / 120)
