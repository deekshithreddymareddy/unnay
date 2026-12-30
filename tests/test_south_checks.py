"""Papasamyam and Dasa Sandhi (vama/south_checks.py) and their two sections
in the Kundli Matching Report. Everybody here is made up."""

import random
from datetime import datetime, timedelta, timezone

import pytest
from book_checks import NOW, find_section, random_charts

from vama import calculate_chart
from vama.reports import milan
from vama.reports.base import create_report
from vama.reports.milan_south import (
    BALANCED_SHARE, NEAR_SHARE, SOUTH_CHAPTER, WIDE_SHARE, months_apart,
    papa_facts, sandhi_facts,
)
from vama.south_checks import (
    MOST_PAPA, NEAR_DAYS, PAPA_HOUSES, PAPA_PLANETS, SANDHI_YEARS, WIDE_DAYS,
    is_balanced, maha_changes, nearest_seam, papa_rows, papa_total,
)
from vama.writer import SampleWriter

CITIES = ((28.61, 77.2), (19.07, 72.88), (17.38, 78.48), (13.08, 80.27))


@pytest.fixture(scope="module")
def couples():
    """Gives 700 made-up couples, born from 1988 to 2005."""
    dice = random.Random(3)

    def person(first_year: int):
        """Gives one chart from 16 years after first_year."""
        born = datetime(first_year, 1, 1) + timedelta(
            minutes=dice.randrange(16 * 525960)
        )
        return calculate_chart(born, *dice.choice(CITIES), tz="Asia/Kolkata")

    return [(person(1988), person(1989)) for _ in range(700)]


def test_the_count_by_hand():
    """Lucknow, 20 April 2000, 15:35: each house is counted on the signs."""
    chart = calculate_chart(
        datetime(2000, 4, 20, 15, 35), 26.8467, 80.9462, tz="Asia/Kolkata"
    )
    signs = {name: chart.planets[name].point.rashi
             for name in (*PAPA_PLANETS, "Moon", "Venus")}
    order = ["Mesha", "Vrishabha", "Mithuna", "Karka", "Simha", "Kanya",
             "Tula", "Vrischika", "Dhanu", "Makara", "Kumbha", "Meena"]
    total = 0
    for start, points in ((chart.lagna.point.rashi, 1),
                          (signs["Moon"], 0.5), (signs["Venus"], 0.25)):
        for name in PAPA_PLANETS:
            house = (order.index(signs[name]) - order.index(start)) % 12 + 1
            total += points * (house in (1, 2, 4, 7, 8, 12))
    assert papa_total(chart) == total


def test_the_rows_add_up(couples):
    assert MOST_PAPA == 7
    for chart, _ in couples[:200]:
        rows = papa_rows(chart)
        assert [row.start for row in rows] == ["Lagna", "Moon", "Venus"]
        for row, points in zip(rows, (1, 0.5, 0.25)):
            assert row.points == points * len(row.placed)
            assert all(house in PAPA_HOUSES for _, house in row.placed)
        assert 0 <= papa_total(chart) <= MOST_PAPA


def test_the_shares_in_the_text_are_right(couples):
    """The text names shares of 12,000 couples. 700 come close to them."""
    now = datetime(2026, 12, 25, tzinfo=timezone.utc)
    met = near = wide = 0
    for groom, bride in couples:
        met += is_balanced(groom, bride)
        seam = nearest_seam(groom, bride, now)
        if seam:
            near += seam.days <= NEAR_DAYS
            wide += seam.days <= WIDE_DAYS
    count = len(couples) / 100
    assert met / count == pytest.approx(BALANCED_SHARE, abs=6)
    assert near / count == pytest.approx(NEAR_SHARE, abs=4)
    assert wide / count == pytest.approx(WIDE_SHARE, abs=5)


def test_the_nearest_seam_is_the_nearest(couples):
    end = NOW + timedelta(days=SANDHI_YEARS * 365.25)
    for first, second in couples[:150]:
        seam = nearest_seam(first, second, NOW)
        days = [abs(other - own).days
                for own, _ in maha_changes(first, NOW, end)
                for other, _ in maha_changes(second, NOW, end)]
        assert (seam.days if seam else None) == min(days, default=None)
        for chart in (first, second):
            for day, (old, new) in maha_changes(chart, NOW, end):
                assert NOW <= day < end
                before = chart.dasha.at(day - timedelta(days=1))[0].lord
                after = chart.dasha.at(day + timedelta(days=1))[0].lord
                assert (before, after) == (old, new)


def test_swapping_the_sides_swaps_the_custom(couples):
    for first, second in couples[:100]:
        one = papa_facts(first, second, "groom")
        other = papa_facts(second, first, "bride")
        assert (one["groom"], one["bride"], one["met"]) == (
            other["groom"], other["bride"], other["met"]
        )
        if not one["equal"]:
            assert papa_facts(first, second, "bride")["met"] != one["met"]


def test_months_in_words():
    assert months_apart(0) == "less than a month"
    assert months_apart(33) == "1 month"
    assert months_apart(91) == "3 months"
    assert months_apart(700) == "23 months"
    assert months_apart(77 * 30.44) == "about 6 years"


def test_both_sections_say_what_the_numbers_say():
    charts = random_charts(24)
    levels = set()
    for number in range(0, 24, 2):
        chart, partner = charts[number], charts[number + 1]
        side = ("groom", "bride")[number // 2 % 2]
        report = create_report(milan.REPORT, chart, NOW, SampleWriter(), {
            "chart": partner, "buyer_is": side,
        })
        papa = find_section(report, "papasamyam")
        assert papa["chapter"] == SOUTH_CHAPTER
        groom, bride = (chart, partner) if side == "groom" else (
            partner, chart
        )
        text = " ".join(papa["paragraphs"])
        assert ("custom is not met" in text) != is_balanced(groom, bride)
        assert papa["table"]["rows"][-1] == [
            "Sum", f"{papa_total(chart):g} of 7",
            f"{papa_total(partner):g} of 7",
        ]
        sandhi = find_section(report, "dasa-sandhi")
        facts = sandhi_facts(chart, partner, NOW)
        levels.add(facts["level"])
        text = " ".join(sandhi["paragraphs"])
        assert ("would speak of Dasa Sandhi" in text) == (
            facts["level"] == "near"
        )
        for day in facts["days"]:
            assert day in text
    assert len(levels) >= 2
