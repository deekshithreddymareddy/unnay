"""A named stretch and the months inside it (30 December 2026).

A stretch is named by the total of its six months, so the strongest or the
next strongest stretch can hold months that the table of all months calls
quieter: 2 to 5 of 100 strongest stretches and 20 of 100 next strongest
ones. In 3 of 100 reports the whole next strongest stretch lies in the
quieter third of the range. The chapter on dates now says so, and no first
page offers such a stretch as a second choice. The quietest stretch can hold
a stronger month in the same way (1 or 2 of 100), and its paragraph names it.
"""

import re

import pytest
from book_checks import (
    NOW, details_for, find_section, make_report, random_charts,
)
from test_timing_words import timing_of

from vama.reports import EVERY_REPORT, find_report
from vama.reports.timing_words import (
    band_inside, bands, inside_line, is_quiet_second, months_text,
    quiet_inside, window_roles,
)
from vama.reports.topics.karmic import NAMES as KARMIC_NAMES
from vama.spouse_timing import Month

CHARTS = random_charts(40, seed=501)
# Reports whose chapter on dates is the shared one or follows its windows.
WITH_WINDOWS = [
    kind for kind in EVERY_REPORT if kind.id != "harmony"
]
FEWEST = {"spouse": 1, "love": 1}
INSIDE = re.compile(
    r"Of its months, (.+?) (?:is one of|are among) (?:your|the) "
    r"(quieter|quiet|stronger|most active)(?: common)? months by "
    r"(?:itself|themselves)(?:; the (?:support|activity) lies in (.+?))?\."
)


def role_of(timing, name: str) -> dict:
    """Takes a timing and "strongest" or "another". Gives that role."""
    for role in window_roles(timing):
        if role["role"] == name:
            return role
    raise AssertionError(name)


# 48 months that run from 1 to 8, so a month of 3 is a quieter one. Five
# strong months: the strongest six begin one month before them. Later four
# good months: the next strongest six end two months after them.
EDGE = (
    [3.0] * 6 + [8.0] * 5 + [1.0] + [3.0] * 18 + [1.0, 1.0] + [6.0] * 4
    + [3.0] * 12
)


def test_a_quieter_month_at_the_edge_is_named():
    timing = timing_of(EDGE)
    best = role_of(timing, "strongest")
    assert best["stretch"].first == 5 and best["band"] == "stronger"
    assert quiet_inside(timing, best["stretch"]) == [Month(2027, 6)]
    assert inside_line(timing, best) == (
        "Of its months, June 2027 is one of your quieter months by itself; "
        "the support lies in July to November 2027."
    )


def test_two_quieter_months_are_named_together():
    timing = timing_of(EDGE)
    second = role_of(timing, "another")
    quiet = quiet_inside(timing, second["stretch"])
    assert quiet == [Month(2030, 1), Month(2030, 2)]
    assert inside_line(timing, second) == (
        "Of its months, January and February 2030 are among your quieter "
        "months by themselves; the support lies in September to December "
        "2029."
    )


def test_a_stretch_of_good_months_has_no_such_line():
    timing = timing_of([2.0] * 12 + [7.0] * 6 + [2.0] * 14 + [6.0] * 6
                       + [2.0] * 10)
    for name in ("strongest", "another"):
        role = role_of(timing, name)
        assert quiet_inside(timing, role["stretch"]) == []
        assert inside_line(timing, role) == ""
    for role in window_roles(timing):
        if role["role"] in ("quiet", "least"):
            assert inside_line(timing, role) == ""


def test_a_stronger_month_in_the_quietest_stretch_is_named():
    # 48 months from 1 to 8: the lowest six in a row hold one month of 8.
    scores = [4.0] * 12 + [7.0] * 6 + [4.0] * 10 + [1.0] * 3 + [8.0] + (
        [1.0] * 2 + [4.0] * 14
    )
    timing = timing_of(scores)
    (quiet,) = [
        role for role in window_roles(timing)
        if role["role"] in ("quiet", "least")
    ]
    inside = band_inside(timing, quiet["stretch"], "stronger")
    assert len(inside) == 1
    assert inside_line(timing, quiet) == (
        f"Of its months, {inside[0]} is one of your stronger months by "
        "itself."
    )
    assert inside_line(timing, quiet, KARMIC_NAMES) == (
        f"Of its months, {inside[0]} is one of your most active months by "
        "itself."
    )


def test_a_quieter_month_in_the_middle_gets_no_dates_for_the_support():
    scores = [2.0] * 12 + [8.0, 8.0, 1.0, 8.0, 8.0, 8.0] + [2.0] * 30
    timing = timing_of(scores)
    best = role_of(timing, "strongest")
    assert inside_line(timing, best) == (
        "Of its months, March 2028 is one of your quieter months by itself."
    )


def test_a_next_strongest_stretch_in_the_quieter_third_is_called_that():
    # All support stands in one place: the rest is low and level.
    scores = [1.0] * 20 + [9.0] * 6 + [1.0] * 10 + [2.0] * 6 + [1.0] * 6
    timing = timing_of(scores)
    second = role_of(timing, "another")
    assert second["band"] == "quieter" and is_quiet_second(second)
    assert not is_quiet_second(role_of(timing, "strongest"))
    line = inside_line(timing, second)
    assert line.startswith("It has the most support apart from the strongest")
    assert "the quieter third of your own range" in line
    assert "Of its months" not in line


def test_the_book_on_rahu_and_ketu_uses_its_own_words():
    timing = timing_of(EDGE)
    best = role_of(timing, "strongest")
    assert inside_line(timing, best, KARMIC_NAMES) == (
        "Of its months, June 2027 is one of your quiet months by itself; "
        "the activity lies in July to November 2027."
    )
    scores = [1.0] * 20 + [9.0] * 6 + [1.0] * 10 + [2.0] * 6 + [1.0] * 6
    second = role_of(timing_of(scores), "another")
    line = inside_line(timing_of(scores), second, KARMIC_NAMES)
    assert "the quiet third of your own range" in line
    assert "support" not in line


def timing_of_report(kind, facts: dict):
    """Gives the timing that the chapter on dates of a report shows."""
    if kind.id == "milan":
        return facts["timing"]
    return facts["book"]["timing"]


@pytest.mark.parametrize("kind", WITH_WINDOWS, ids=lambda kind: kind.id)
def test_the_chapter_on_dates_agrees_with_the_table_of_months(kind):
    """What the chapter says of the months inside a named stretch is what
    the bands of the months say, in every report and for every chart."""
    seen = 0
    for number, chart in enumerate(CHARTS):
        details = details_for(kind, number)
        if kind.needs or kind.asks:
            facts = kind.calculate(chart, NOW, details)
        else:
            facts = kind.calculate(chart, NOW)
        timing = timing_of_report(kind, facts)
        names = facts["book"]["topic"].names
        report = make_report(kind, chart, number)
        section = find_section(report, "when")
        kinds = bands(timing)
        for role in window_roles(timing, names):
            stretch = role["stretch"]
            inside = kinds[stretch.first:stretch.first + stretch.length]
            # Kundli Matching puts the note of a quiet window after its name.
            heads = (f"{role['name']}, ", f"{role['name']} (")
            about = [
                text for text in section["paragraphs"]
                if text.startswith(heads)
            ]
            assert len(about) == 1, (number, role["name"])
            found = INSIDE.search(about[0])
            if role["role"] in ("quiet", "least"):
                strong = band_inside(timing, stretch, "stronger")
                if not strong:
                    assert found is None, about[0]
                    continue
                assert found is not None, about[0]
                assert found.group(1) == months_text(strong)
                assert found.group(2) == names.bands["stronger"]
                assert found.group(3) is None
                continue
            quiet = quiet_inside(timing, stretch)
            if "quieter" not in inside:
                assert found is None and "third of" not in about[0]
                continue
            seen += 1
            if role["band"] == "quieter":
                assert found is None
                assert "third of" in about[0], about[0]
                continue
            assert found is not None, about[0]
            assert found.group(1) == months_text(quiet)
            assert found.group(2) == names.bands["quieter"]
    # The books on marriage rank by signals too, so it is rarer there.
    assert seen >= FEWEST.get(kind.id, 3), seen


def quiet_second_charts(report_id: str, most: int = 2) -> list:
    """Gives charts whose next strongest stretch lies in the quieter third
    of the range, with their numbers."""
    kind = find_report(report_id)
    found = []
    for number, chart in enumerate(random_charts(300, seed=501)):
        facts = kind.calculate(chart, NOW)
        book = facts["book"]
        for role in window_roles(book["timing"], book["topic"].names):
            if is_quiet_second(role):
                found.append((number, chart, role))
        if len(found) == most:
            break
    assert found
    return found


def test_the_box_of_findings_says_of_what_kind_the_second_stretch_is():
    kind = find_report("career")
    for number, chart, role in quiet_second_charts("career"):
        report = make_report(kind, chart, number)
        box = find_section(report, "when")["found"]
        lines = [line for line in box if line.startswith(role["name"])]
        assert len(lines) == 1
        assert lines[0].endswith("of 10, in the quieter part of your range.")


def test_wealth_offers_no_quiet_stretch_as_a_second_choice():
    kind = find_report("wealth")
    for number, chart, role in quiet_second_charts("wealth"):
        report = make_report(kind, chart, number)
        answer = find_section(report, "answer")
        dates = role["stretch"].dates
        for line in answer["when"]:
            assert "Second choice" not in line and "Also good" not in line
            assert dates not in line
        named = [text for text in answer["paragraphs"] if dates in text]
        assert len(named) == 1
        assert named[0].endswith("in the quieter part of your range.")


def test_yogas_gives_no_quiet_stretch_for_trying_a_new_role():
    kind = find_report("yogas")
    for number, chart, role in quiet_second_charts("yogas"):
        report = make_report(kind, chart, number)
        lines = [
            line for section in report.sections
            for line in section.get("when", [])
            if "for trying a new role" in line
        ]
        assert len(lines) == 1 and lines[0].startswith("Strongest stretch")


def test_business_leaves_a_quiet_second_stretch_out_of_its_box():
    from vama.reports.business import windows_text, windows_when

    scores = [1.0] * 20 + [9.0] * 6 + [1.0] * 10 + [2.0] * 6 + [1.0] * 18
    timing = timing_of(scores)
    second = role_of(timing, "another")
    assert is_quiet_second(second)
    assert ", then " not in windows_when(timing, "Own business")
    text = windows_text(timing, "own business")
    assert (
        f"{second['name']}: {second['stretch'].dates}, in the quieter part "
        "of your range."
    ) in text
    good = timing_of([2.0] * 12 + [7.0] * 6 + [2.0] * 14 + [6.0] * 6
                     + [2.0] * 22)
    assert ", then " in windows_when(good, "Own business")
    assert "quieter part" not in windows_text(good, "own business")


def test_marriage_timing_calls_no_quiet_stretch_another_good_time():
    kind = find_report("spouse")
    seen = {"quiet": 0, "other": 0}
    for number, chart in enumerate(random_charts(300, seed=501)):
        if seen["quiet"] and seen["other"]:
            break
        facts = kind.calculate(chart, NOW)
        second = facts["second"]
        if second is None:
            continue
        quiet = second["band"] == "quieter"
        if seen["quiet" if quiet else "other"]:
            continue
        seen["quiet" if quiet else "other"] += 1
        report = make_report(kind, chart, number)
        lines = [
            line for section in report.sections
            for line in section.get("when", [])
            if "another good time" in line
        ]
        assert len(lines) == (0 if quiet else 1), (number, lines)
    assert seen == {"quiet": 1, "other": 1}
