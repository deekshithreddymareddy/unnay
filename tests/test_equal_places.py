"""A sentence that says "the most" or "the fewest" is true.

Two houses or two planets can have the same points. The texts named the
first of them and said that it had the most: each such sentence was wrong in
4 to 22 of 100 charts (30 December 2026).
"""

import re
from datetime import datetime, timezone

import pytest
from book_checks import find_section, make_report, random_charts

from vama.reports import find_report
from vama.reports.answers import answer_care, answer_lean, points_of
from vama.reports.base import drop_repeated_facts, section_texts
from vama.reports.book import best_houses_text
from vama.reports.harmony import strongest_text
from vama.reports.shadbala_part import both_tables_text, compared

NOW = datetime(2026, 12, 8, tzinfo=timezone.utc)
PLANET = re.compile(r"\b(Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn)\b")


@pytest.fixture(scope="module")
def books():
    """The shared facts of two reports for 80 random charts."""
    found = []
    for chart in random_charts(80, seed=12):
        for name in ("year", "love"):
            found.append(find_report(name).calculate(chart, NOW)["book"])
    return found


def named(text: str) -> set[str]:
    return set(PLANET.findall(text))


def test_the_houses_with_the_most_points_are_all_named(books):
    shared = 0
    for facts in books:
        most = max(house["points"] for house in facts["houses"])
        best = {house["house"] for house in facts["houses"]
                if house["points"] == most}
        text = best_houses_text(facts)
        first = text.split(". ")[0]
        assert {int(number) for number in
                re.findall(r"(\d+)(?:st|nd|rd|th)", first)} == best
        assert (f"with {most} each" in text) == (len(best) > 1)
        assert ("share the most" in text) == (len(best) > 1)
        shared += len(best) > 1
    assert shared > 3


def test_the_planets_with_the_most_and_the_fewest_points(books):
    top = low = 0
    for facts in books:
        rows = points_of(facts)
        most = {row["name"] for row in rows
                if row["total"] == rows[0]["total"]}
        assert named(answer_lean(facts).split(". ")[0]) == most
        top += len(most) > 1
        if rows[-1]["total"] == rows[0]["total"]:
            assert "No house in this report has fewer" in answer_care(facts)
            continue
        fewest = {row["name"] for row in rows
                  if row["total"] == rows[-1]["total"]}
        assert named(answer_care(facts).split(". ")[0]) == fewest
        low += len(fewest) > 1
    assert top > 5 and low > 5


def test_the_planet_that_does_best_against_other_births(books):
    shared = 0
    for facts in books:
        text = both_tables_text(facts)
        match = re.search(r"([^.]+) (does|do) best of them", text)
        if not match:
            continue
        rows = {row["name"]: row for row in facts["shadbala"]}
        own = [rows[planet["name"]] for planet in facts["planets"]
               if planet["name"] in rows]
        most = max(row["tenths"] for row in own)
        best = {row["name"] for row in own if row["tenths"] == most}
        assert named(match[1]) == best
        assert (match[2] == "do") == (len(best) > 1)
        assert compared(next(row for row in own if row["name"] in best)) in text
        shared += len(best) > 1
    assert shared > 5


def test_the_order_of_the_classical_count_uses_more_than_the_percent(books):
    """Two planets can show the same percent. The table, the line above it
    and the card on remedies have to agree which is lowest."""
    for facts in books:
        shares = [row["share"] for row in facts["shadbala"]]
        assert shares == sorted(shares, reverse=True)


def test_equal_points_of_a_couple_are_named_together():
    """One of two friction points with the same weight was called the
    likeliest one (21 of 200 couples), and one of two agreements the
    strongest common ground (60 of 150)."""
    kind = find_report("harmony")
    shared = {"friction": 0, "ground": 0}
    for number, chart in enumerate(random_charts(60, seed=9)):
        report = make_report(kind, chart, number)
        rows = find_section(report, "rub")["table"]["rows"]
        most = [row[1] for row in rows if row[2] == rows[0][2]][:3]
        answer = find_section(report, "answer")
        (line,) = [text for text in answer["found"]
                   if text.startswith("Likeliest friction point")]
        assert ("points: " in line) == (len(most) > 1)
        assert all(title[1:] in line for title in most), (line, most)
        assert ("With just as much weight" in " ".join(answer["paragraphs"])
                ) == (len(most) > 1)
        shared["friction"] += len(most) > 1
        (key,) = [text for text in report.key_points
                  if text.startswith("Your best common ground")]
        shared["ground"] += " and " in key
    assert min(shared.values()) > 3


def test_the_strongest_planet_of_a_couple():
    you = {"Sun": 3, "Moon": 5, "Mars": 5}
    assert strongest_text(you, {"Sun": 6, "Moon": 1, "Mars": 2}) == (
        "Strongest in your table: the Moon and Mars. Strongest in your "
        "partner's: the Sun."
    )
    assert strongest_text(you, you) == (
        "The Moon and Mars are the strongest planets in both tables."
    )
    assert strongest_text({"Sun": 2, "Moon": 1}, {"Sun": 9, "Moon": 0}) == (
        "The Sun is the strongest planet in both tables."
    )


# --- Small words that pointed nowhere (30 December 2026) ---------------------

def test_a_line_loses_its_also_when_it_stands_alone():
    """"Mars also has a short period of focus" was the only dated line of 6
    in 100 planet sections: the line before it was a repeat and went away."""
    antar = "The antardasha of Mars runs now, until 5 May 2027."
    also = "Mars also has a short period of focus (a pratyantardasha) now."
    alone = "Mars has a short period of focus (a pratyantardasha) now."
    sections = []
    for _ in range(2):
        sections.append({"when": [antar], "facts": []})
    sections.append({"when": [antar, also], "facts": []})
    sections.append({"when": ["The Moon also has a short period of focus "
                              "from 1 to 9 May 2027."], "facts": []})
    drop_repeated_facts(sections)
    assert sections[2]["when"] == [alone]
    assert sections[3]["when"] == [
        "The Moon has a short period of focus from 1 to 9 May 2027."
    ]
    both = [{"when": [antar, also], "facts": []}]
    drop_repeated_facts(both)
    assert both[0]["when"] == [antar, also]


def test_the_old_rule_on_a_node_is_told_once():
    chart = random_charts(6, seed=31)[5]
    text = " ".join(section_texts(next(
        item for item in make_report(find_report("karmic"), chart, 5).sections
        if item["id"] == "company"
    )))
    assert text.count("There is also an old rule that favours you") == 1
    assert "The same old rule favours you with Ketu: it sits in" in text


def test_the_levels_are_those_of_the_ten_dates():
    chart = random_charts(3, seed=41)[2]
    report = make_report(find_report("muhurta"), chart, 2)
    dates = next(item for item in report.sections if item["id"] == "dates")
    assert dates["paragraphs"][0].startswith(
        "Of your ten dates, 7 are strong and 3 are good. "
    )
