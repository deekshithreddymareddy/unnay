"""Sade Sati and marriage: the section of the Marriage Timing Report and the
free page "Can I marry during Sade Sati?"."""

from datetime import datetime, timezone
from html import unescape

import pytest
from test_free_tools import BIRTH, CHILD, Site, check_wording
from test_job_timing import people

from vama.reports.spouse import book_timing
from vama.reports.spouse_saturn import (
    BEST_INSIDE, HIGHER_INSIDE, MONTHS_INSIDE, SADE_SATI, best_text,
    compare_text, months_inside, saturn_facts, saturn_section,
)
from vama.sade_sati import find_cycles
from vama_web.sade_sati_marriage import big_text, sade_sati_answer

NOW = datetime(2026, 12, 25, tzinfo=timezone.utc)
PAGE = "/marriage-in-sade-sati"


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database, NOW=lambda: NOW)


def facts_of(chart, now=NOW):
    """Gives the facts of a chart as the report works them out."""
    return saturn_facts(chart, book_timing(chart, now), now)


def test_the_shares_are_what_random_charts_give():
    """The page and the report print these numbers. Saturn stands in other
    signs at other dates, so four dates are counted."""
    best = months = higher = both = count = 0
    for number, month in enumerate((12, 3, 6, 9)):
        now = datetime(2026 + number, month, 20, tzinfo=timezone.utc)
        for chart in people(500, 81 + number, now):
            facts = facts_of(chart, now)
            count += 1
            months += facts["inside"] / facts["months"]
            best += facts["best_inside"] * 2 > facts["best_length"]
            if 0 < facts["inside"] < facts["months"]:
                both += 1
                higher += facts["average_inside"] > facts["average_outside"]
    assert abs(100 * best / count - BEST_INSIDE) < 4
    assert abs(100 * months / count - MONTHS_INSIDE) < 3
    assert abs(100 * higher / both - HIGHER_INSIDE) < 6


def test_the_months_lie_in_the_cycles_of_the_kundli():
    """The report and the kundli page must name the same Sade Sati."""
    for chart in people(60, 82, NOW):
        months = [item.month for item in book_timing(chart, NOW).months]
        cycles = find_cycles(chart, NOW)
        for month, inside in zip(months, months_inside(chart, months)):
            in_stay = any(
                stay.contains(month.middle)
                for cycle in cycles for stay in cycle.stays
            )
            assert inside == in_stay, month


def test_the_section_fits_the_chart():
    seen = set()
    for chart in people(80, 83, NOW):
        facts = facts_of(chart)
        item = saturn_section(facts)
        text = " ".join(item["paragraphs"])
        assert item["own_words"] == [SADE_SATI]
        touches = facts["inside"] > 0
        assert text.startswith("Yes, you can marry") == touches
        assert ("average" in text) == bool(compare_text(facts))
        assert "None" not in text + " ".join(item["when"])
        assert len(item["when"]) == bool(facts["cycle"]) + touches
        seen.add((touches, facts["best_inside"] > 0))
        assert ("outside" in best_text(facts)) == (
            facts["best_inside"] * 2 <= facts["best_length"]
        )
    assert seen == {(True, True), (True, False), (False, False)}


@pytest.mark.parametrize("inside, words", [
    (6, "lie in it."), (4, "lie mostly in it."), (3, "at least half outside"),
    (0, "lie outside it."),
])
def test_the_words_for_the_best_months(inside, words):
    assert words in best_text({"best_inside": inside, "best_length": 6})


def test_a_single_month_is_not_a_plural():
    facts = {"months": 84, "average_inside": 0.3, "average_outside": 5.1}
    assert compare_text(facts | {"inside": 1}).startswith(
        "Your one month in it averages 0.3 of 10 points, and your other 83 "
        "months 5.1."
    )
    assert compare_text(facts | {"inside": 83}).startswith(
        "Your 83 months in it average 0.3 of 10 points, and your other month "
        "5.1."
    )


def test_the_line_in_large_letters():
    cycle = {"start": "3 June 2027", "end": "13 July 2034", "runs": True}
    assert big_text({"cycle": cycle}) == "Your Sade Sati runs until " \
        "13 July 2034"
    assert "next begins on 3 June 2027" in big_text(
        {"cycle": cycle | {"runs": False}}
    )
    assert big_text({"cycle": None}) == "No Sade Sati lies ahead of you"


def test_every_kind_of_answer_reads_well(site):
    """Three births with other Moon signs: Sade Sati runs, comes, is far."""
    found = set()
    for year in range(1980, 2000):
        page = unescape(
            site.client.post(PAGE, data=BIRTH | {"year": str(year)}).text
        )
        check_wording(page)
        assert "None" not in page
        found.add("Your Sade Sati runs until" in page)
        # The months are in the report only.
        assert "Your months in it:" not in page
    assert found == {True, False}
    assert site.chart_count() == 0


def test_the_answer_uses_the_report():
    chart = people(1, 84, NOW)[0]
    facts, answer = facts_of(chart), sade_sati_answer(chart, NOW)
    assert answer["inside"] == facts["inside"]
    assert answer["inside"] + answer["outside"] == facts["months"]


def test_the_form_page(site):
    page = unescape(site.client.get(PAGE).text)
    check_wording(page)
    for share in (BEST_INSIDE, MONTHS_INSIDE, HIGHER_INSIDE):
        assert f"{share} of 100" in page
    for path in ("/sade-sati", "/sade-sati/mesha"):
        assert f'href="{PAGE}"' in site.client.get(path).text


def test_a_child_and_a_very_old_person_get_no_answer(site):
    for change in (CHILD, {"year": "1920"}):
        answer = site.client.post(PAGE, data=BIRTH | change)
        assert answer.status_code == 400
        assert "This check is for ages" in answer.text
