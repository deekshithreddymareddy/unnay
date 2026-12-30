"""Sade Sati and Dhaiya in the Year Ahead Report (vama/reports/year_saturn.py).

The dates are compared with the free Sade Sati answer of the kundli and with
the free pages, which have code of their own.
"""

from datetime import datetime, timedelta, timezone

import pytest

from book_checks import make_report, random_charts
from vama.reports.year import REPORT, calculate
from vama.reports.year_saturn import (
    DHAIYA, SADE_SATI, answer_text, saturn_facts, saturn_section, stay_line,
)
from vama.rashi_year import rashi_year
from vama.sade_sati import answer_sade_sati

NOW = datetime(2026, 12, 24, 8, tzinfo=timezone.utc)
INDIA = timezone(timedelta(hours=5, minutes=30))
YEAR = (datetime(2027, 1, 1, tzinfo=INDIA), datetime(2028, 1, 1, tzinfo=INDIA))


@pytest.fixture(scope="module")
def by_moon():
    """Gives one chart for each of the twelve Moon signs."""
    found = {}
    for chart in random_charts(120):
        found.setdefault(chart.planets["Moon"].point.sign_index, chart)
    assert len(found) == 12
    return found


def test_the_names_are_those_of_the_free_rashifal(by_moon):
    for moon, chart in by_moon.items():
        facts = saturn_facts(chart, *YEAR)
        free = {name for name, _phase, _spans
                in rashi_year(moon, 2027).saturn_names}
        assert {stay["name"] for stay in facts["stays"]} - {""} == free


def test_the_whole_sade_sati_is_that_of_the_free_kundli(by_moon):
    for chart in by_moon.values():
        facts = saturn_facts(chart, *YEAR)
        named = [stay for stay in facts["stays"] if stay["name"] == SADE_SATI]
        assert facts["cycle"]["runs"] == bool(named)
        ends = [row["end"] for row in answer_sade_sati(chart, NOW)["cycles"]]
        # "13 July 2034" in the report is "13 Jul 2034" there.
        end = datetime.strptime(facts["cycle"]["end"], "%d %B %Y")
        assert f"{end.day} {end:%b %Y}" in ends


def test_the_answers_for_2027(by_moon):
    def answer(moon: int) -> str:
        """Takes a Moon sign. Gives the first sentence of its section."""
        return answer_text(saturn_facts(by_moon[moon], *YEAR))

    assert answer(0) == "Sade Sati runs through all of your twelve months."
    assert answer(1) == "Sade Sati runs in a part of your twelve months."
    assert answer(2) == (
        "Neither Sade Sati nor Dhaiya runs in your twelve months."
    )
    assert answer(4) == "Dhaiya runs in a part of your twelve months."


def test_the_lines_have_dates_and_the_section_no_fear(by_moon):
    for chart in by_moon.values():
        facts = saturn_facts(chart, *YEAR)
        item = saturn_section(facts)
        lines = [stay_line(stay) for stay in facts["stays"] if stay["name"]]
        assert item["when"][:len(lines)] == lines
        assert "Sade Sati" in item["when"][-1]  # the whole one, or the next
        words = " ".join(item["paragraphs"] + item["helps"]).lower()
        for bad in ("danger", "bad", "suffer", "loss", "remed", "gem"):
            assert bad not in words, bad


def test_a_planet_on_its_way_back_goes_back(by_moon):
    words = [item["words"] for item in calculate(by_moon[0], NOW)["changes"]]
    assert any(line.startswith("Saturn goes back into Pisces")
               for line in words)
    assert any(line.startswith("Saturn enters Aries") for line in words)


def test_the_report_has_the_section(by_moon):
    report = make_report(REPORT, by_moon[3], 1, now=NOW)
    ids = [item["id"] for item in report.sections]
    assert ids.index("year-saturn") + 1 == ids.index("year-eclipses")
    assert DHAIYA in str(report.sections)
