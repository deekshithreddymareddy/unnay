"""Tests of the Gana table that some apps use, and of the line about it in
the Kundli Milan report. Everybody here is made up.

The table WEBSITE_GANA_POINTS of vama/matching.py is the gana_array of
PyJHora 5.0.6 (jhora/horoscope/match/compatibility.py), which names the
Saravali website as its source. tests/pyjhora/matching.json holds PyJHora's
Gana points of all 11,664 pairs of padas, so this file needs no PyJHora.
"""

import json
from pathlib import Path

import pytest
from book_checks import NOW, find_section, random_charts
from made_up_charts import main_chart

from vama.matching import (
    GANA_POINTS, MOST_POINTS, WEBSITE_GANA_POINTS, match_moons, place_of_pada,
    website_gana_points, website_total,
)
from vama.reports import milan
from vama.reports.base import create_report
from vama.writer import SampleWriter

PYJHORA_FILE = Path(__file__).parent / "pyjhora" / "matching.json"


def all_places() -> list:
    """Gives the 108 Moons, star by star and pada by pada."""
    places = []
    for number in range(108):
        places.append(place_of_pada(number // 4, number % 4 + 1))
    return places


@pytest.fixture(scope="module")
def pyjhora_gana() -> list[str]:
    """Gives PyJHora's Gana points: 108 rows (bride) of 108 digits (groom)."""
    with open(PYJHORA_FILE, encoding="utf-8") as file:
        return json.load(file)["tables"]["gana"]


def test_the_table_is_pyjhoras_for_all_pairs_of_padas(pyjhora_gana):
    places = all_places()
    for bride_number, bride in enumerate(places):
        row = pyjhora_gana[bride_number]
        for groom_number, groom in enumerate(places):
            expected = float(row[groom_number])
            assert website_gana_points(bride, groom) == expected, (
                bride.star_name, bride.pada, groom.star_name, groom.pada,
            )


def test_the_table_is_not_a_turned_copy_of_ours():
    """Both tables have the same diagonal but differ off it."""
    turned = tuple(zip(*GANA_POINTS))
    assert WEBSITE_GANA_POINTS != GANA_POINTS
    assert WEBSITE_GANA_POINTS != turned
    for number in range(3):
        assert WEBSITE_GANA_POINTS[number][number] == 6


def test_golden_website_totals():
    """Worked out by hand.

    Ashwini (Deva) as bride, Bharani (Manushya) as groom: our table gives 4
    for Deva and Manushya ([bride][groom] = GANA_POINTS[0][1]), the other
    table 6. Krittika (Rakshasa) as bride, Ashwini (Deva) as groom: ours 0,
    theirs 1. Two Deva Moons: 6 in both.
    """
    first = match_moons(place_of_pada(0, 1), place_of_pada(1, 1))
    assert first.find("gana").points == 4
    assert website_total(first) == first.total + 2
    second = match_moons(place_of_pada(2, 1), place_of_pada(0, 1))
    assert second.find("gana").points == 0
    assert website_total(second) == second.total + 1
    same = match_moons(place_of_pada(0, 1), place_of_pada(0, 2))
    assert website_total(same) == same.total
    for match in (first, second, same):
        assert 0 <= website_total(match) <= MOST_POINTS


def test_the_report_shows_the_other_total_only_when_it_differs():
    seen = set()
    for number in range(30):
        details = {
            "chart": random_charts(1, seed=1000 + number)[0],
            "buyer_is": ("groom", "bride")[number % 2],
        }
        chart = random_charts(number + 1)[number]
        facts = milan.calculate(chart, NOW, details)
        report = create_report(milan.REPORT, chart, NOW, SampleWriter(),
                               details)
        answer = find_section(report, "answer")
        table = find_section(report, "score")["table"]
        differs = facts["website_total"] != facts["match"].total
        seen.add(differs)
        text = " ".join(answer["paragraphs"])
        if differs:
            other = f"{facts['website_total']:g}"
            assert f"with that one change their total would read {other}" in (
                text
            )
            assert "Some apps" in text
            assert table["head"][-1] == "Some apps"
            assert table["rows"][-1][-1] == f"{other} of {MOST_POINTS}"
            gana = [row for row in table["rows"] if row[0] == "Gana"][0]
            assert gana[-1]
        else:
            assert "Some apps" not in text
            assert "Some apps" not in table["head"]
        for words in ("most websites", "printed edition"):
            assert words not in text.lower()
    assert seen == {True, False}


def test_the_main_pair_of_two_strong_willed_moons_has_no_other_total():
    facts = milan.calculate(
        main_chart(), NOW,
        {"chart": main_chart(), "buyer_is": "groom"},
    )
    assert facts["website_total"] == facts["match"].total
    assert milan.website_line(facts) == ""
