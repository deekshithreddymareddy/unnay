"""The honest words for our own month scores (vama/reports/timing_words.py),
and the parts of the shared WHEN and year chapters that use them.

The golden tests use made-up lists of scores, so every number can be checked
by hand. The tests on random charts check the rules that must hold for every
buyer: house visits and dasha dates stay inside the months of the report,
the month cards open with the band of their month, and no shared chapter uses
the old window words.
"""

import importlib
import re
from dataclasses import replace
from datetime import date, datetime, timedelta
from types import SimpleNamespace

import pytest
from book_checks import (
    NOW, all_lines, check_banned_phrases, check_drawing_notes,
    check_no_age_for_ai, check_report, details_for, make_report,
    random_charts,
)

from vama import sky
from vama.chart_rules import sign_of_house
from vama.reports import REPORTS, find_report
from vama.reports.book import WHEN, YEAR, YEAR_AROUND
from vama.reports.book_facts import (
    day_text, end_of_month, house_visits, month_text, next_times,
)
from vama.reports.book import (
    band_count_line, running_maha_text, stretch_part, strongest_text,
)
from vama.reports.timing_words import (
    KEY_POINT_MAX, NAMES, SHORT_ROOM, WAIT_WORDS, as_high_line, beats_best,
    bands,
    close_span, edge_line, far_tip_text, full_span_places, is_even,
    lead_is_clear, span_is_wider, span_places, low_support_line,
    maha_change_lines, maha_change_points, age_at, age_text, WindowNames,
    best_months_of_year, month_lead, main_run, months_text, nearest_stretch,
    next_year_line, number_text, rivals, score_words, wait_is_free, window_roles, overlaps,
    total_of,
)
from vama.spouse_timing import Month
from vama.topic_timing import (
    WINDOW, ScoredMonth, Timing, find_timing, level_of, make_stretch,
    one_decimal,
)

FIRST = Month(2027, 1)


def timing_of(scores: list[float], first: Month = FIRST):
    """Takes month scores. Gives a Timing that begins with first.

    A short list has no room for three windows: then all three are its first
    six months, which is enough for the tests of bands and lines.
    """
    months = []
    for offset, score in enumerate(scores):
        months.append(ScoredMonth(first + offset, score, level_of(score)))
    if len(months) < 4 * WINDOW:
        stretch = make_stretch(months, 0, min(WINDOW, len(months)))
        return Timing(tuple(months), stretch, stretch, stretch)
    return find_timing(months)


# Design A, 36 months: a strongest stretch (6.0), a close stretch right after
# it (5.6), a separate close stretch (5.7) and a very quiet end (1.0).
DESIGN_A = [2.0] * 6 + [6.0] * 6 + [5.6] * 6 + [2.0] * 6 + [5.7] * 6 + [1.0] * 6
# Design B, 48 months: the coming year is low, and the only stronger months
# lie 30 months away.
DESIGN_B = [2, 2, 4, 4, 2, 2, 2, 2, 2, 2, 2, 2] + [2.0] * 18 + [9.0] * 6 + (
    [2.0] * 12
)
# Design C, 48 months: support grows to the very end.
DESIGN_C = [1.0] * 36 + [3.0] * 6 + [7.0] * 6


# --- Bands -------------------------------------------------------------------

def test_bands_are_thirds_of_the_own_range():
    """Range 1 to 7: a third is 2, so stronger from 5 and quieter up to 3."""
    timing = timing_of([1.0, 4.0, 7.0, 2.5, 5.5, 6.9])
    assert bands(timing) == [
        "quieter", "ordinary", "stronger", "quieter", "stronger", "stronger",
    ]


def test_months_within_one_point_are_even():
    even = timing_of([3.0, 3.5, 3.9, 3.2, 3.1, 3.0])
    assert is_even(even)
    assert set(bands(even)) == {"ordinary"}
    spread = timing_of([3.0, 3.5, 4.0, 3.2, 3.1, 3.0])
    assert not is_even(spread)


# --- Near ties ---------------------------------------------------------------

def test_close_span_rivals_and_roles_of_design_a():
    timing = timing_of(DESIGN_A)
    assert timing.best.first == 6
    # Every six months from 6 to 12 average within 0.5 of the best, so the
    # span runs from the 7th to the 18th month.
    assert close_span(timing) == (FIRST + 6, FIRST + 17)
    assert [rival.first for rival in rivals(timing)] == [12, 24]
    assert not lead_is_clear(timing)
    roles = window_roles(timing)
    assert [role["role"] for role in roles] == ["strongest", "another", "quiet"]
    assert [role["stretch"].first for role in roles] == [6, 24, 30]
    assert [role["name"] for role in roles] == [
        "Strongest stretch", "Next strongest stretch", "Quietest stretch",
    ]


def test_a_clear_lead_has_no_rivals():
    timing = timing_of([1.0] * 12 + [8.0] * 6 + [1.0] * 12)
    assert rivals(timing) == []
    assert lead_is_clear(timing)


def test_the_second_window_never_lies_inside_the_span():
    """find_timing puts its second window 12 months from the best one. Here
    that one lies inside the span, so the best stretch outside is named.
    """
    scores = [1.0] * 6 + [6.0] * 6 + [5.8] * 12 + [3.0] * 6 + [1.0] * 12
    timing = timing_of(scores)
    low, high = close_span(timing)
    for role in window_roles(timing):
        if role["role"] == "strongest":
            continue
        start = role["stretch"].start
        end = role["stretch"].end
        assert end - low < 0 or start - high > 0, role


# Design D, 30 months, range 2 to 6, so a month up to 3.33 is quieter. The
# strongest stretch is the 7th to 12th month. Five more stretches have the
# same 36 points. The six months that begin one month earlier (3.2 and five
# times 6.0) average 5.53, and so do the six that end with the second 3.2.
DESIGN_D = [2.0] * 5 + [3.2] + [6.0] * 11 + [3.2] + [2.0] * 12


def test_the_printed_span_neither_begins_nor_ends_with_a_quieter_month():
    """Six months can average close to the best although one of them is
    low. A report said "support stays close to its highest from February to
    November 2027" and called November 2027 one of the quieter months on
    its own card: 64 of 200 Career reports (30 December 2026)."""
    timing = timing_of(DESIGN_D)
    assert timing.best.first == 6
    assert full_span_places(timing) == (5, 17)
    assert [bands(timing)[place] for place in (5, 17)] == ["quieter"] * 2
    assert span_places(timing) == (6, 16)
    assert close_span(timing) == (FIRST + 6, FIRST + 16)
    assert span_is_wider(timing)
    # The other stretches are chosen outside the span that is printed.
    for role in window_roles(timing):
        if role["role"] != "strongest":
            first = role["stretch"].first
            assert first + WINDOW - 1 < 6 or first > 16, role


def test_the_printed_span_neither_begins_nor_ends_with_an_ordinary_month():
    """Range 1 to 6: a month of 3.5 is ordinary. The six months that begin
    with it average 5.58, close to the best."""
    timing = timing_of([1.0] * 5 + [3.5] + [6.0] * 8 + [3.5] + [1.0] * 15)
    assert timing.best.first == 6
    assert full_span_places(timing) == (5, 14)
    assert [bands(timing)[place] for place in (5, 14)] == ["ordinary"] * 2
    assert span_places(timing) == (6, 13)
    # With all months within one point there is no lower month to leave out.
    even = timing_of([5.0] * 5 + [5.2] + [5.6] * 8 + [5.2] + [5.0] * 15)
    assert is_even(even)
    assert span_places(even) == full_span_places(even)


def test_six_months_with_the_same_points_are_just_as_high():
    """Six months with exactly the points of the strongest stretch were
    called "almost as high" (21 of 500 results, 30 December 2026)."""
    timing = timing_of(
        [6.0] * 6 + [2.0] * 6 + [6.0] * 6 + [2.0] * 6 + [5.8] * 6
    )
    assert span_places(timing) == (0, 5)
    assert as_high_line(timing, rivals(timing)) == (
        "Support is just as high from January 2028 to June 2028, and almost "
        "as high from January 2029 to June 2029."
    )
    assert as_high_line(timing, rivals(timing)[1:]) == (
        "Support is almost as high from January 2029 to June 2029."
    )
    assert as_high_line(timing, []) == ""


def test_the_strongest_stretch_and_its_equals_are_never_cut():
    """Range 2 to 9, quieter up to 4.33. The strongest six months begin
    with a 3.0, and the six months after the first one end with a 2.0."""
    timing = timing_of([2.0] * 6 + [3.0] + [9.0] * 5 + [2.0] * 18)
    assert timing.best.first == 6
    assert bands(timing)[6] == "quieter"
    assert full_span_places(timing) == (6, 12)
    assert span_places(timing) == (6, 11)
    assert not span_is_wider(timing)
    # Two stretches with the same points: both stay, with their low months.
    equal = timing_of(
        [2.0] * 6 + [3.0] * 3 + [9.0] * 3 + [3.0] * 3 + [2.0] * 15
    )
    assert equal.best.first == 6
    assert bands(equal)[14] == "quieter"
    assert span_places(equal) == (6, 14)


def test_the_printed_span_stops_at_a_quieter_month_inside_it():
    """Range 2 to 6. After the strongest stretch come four months of 6.0,
    one quieter month of 3.2 and five more months of 6.0: every six months
    there average within 0.5 of the best, but support does not stay."""
    timing = timing_of(
        [2.0] * 6 + [6.0] * 10 + [3.2] + [6.0] * 5 + [2.0] * 14
    )
    assert timing.best.first == 6
    assert full_span_places(timing) == (6, 21)
    assert span_places(timing) == (6, 15)
    # The six months from the quieter month on are named as a stretch of
    # their own: "Support is almost as high from ...". Six months that
    # straddle it (the 13th to 18th) do not take their place.
    clear = [rival.first for rival in rivals(timing) if rival.first > 15]
    assert clear == [16]
    # They are the next strongest stretch as well, not the six months a
    # year after the strongest one that the timing gives (the 19th on).
    assert timing.second.first == 18
    (another,) = [
        role["stretch"] for role in window_roles(timing)
        if role["role"] == "another"
    ]
    assert another.first == 16


def test_six_months_called_almost_as_high_are_the_next_strongest_stretch():
    """The strongest six months average 7.0. After a dip of three months
    come six with 6.8. They begin nine months after the strongest stretch,
    so the timing passes them over for six months that begin a year after
    it and average 4.9. A report said "Support is almost as high from ..."
    and then called the weaker months its next strongest stretch: 8 to 25
    of 200 reports (30 December 2026)."""
    timing = timing_of(
        [3.0] * 12 + [7.0] * 6 + [3.0] * 3 + [6.8] * 6 + [3.0] * 9
    )
    assert timing.best.first == 12
    assert timing.second.first == 24
    assert [rival.first for rival in rivals(timing)] == [21]
    (another,) = [
        role for role in window_roles(timing) if role["role"] == "another"
    ]
    assert another["stretch"].first == 21
    assert another["name"] == NAMES.another


@pytest.mark.parametrize("report_id", ("career", "love", "yogas"))
def test_no_close_stretch_has_more_than_the_next_strongest(report_id):
    kind = find_report(report_id)
    found = 0
    for number, chart in enumerate(random_charts(40, seed=91)):
        book = kind.calculate(chart, NOW)["book"]
        timing = book["timing"]
        low, high = span_places(timing)
        roles = {
            role["role"]: role["stretch"]
            for role in window_roles(timing, book["topic"].names)
        }
        for rival in rivals(timing):
            if overlaps(rival.first, rival.length, low, high):
                continue
            found += 1
            another = roles["another"]
            assert total_of(timing, rival.first, WINDOW) <= total_of(
                timing, another.first, WINDOW
            ) + 1e-6, (number, rival.dates, another.dates)
    assert found > 10


def test_the_quietest_stretch_is_not_one_called_almost_as_high():
    """The six months with the least support begin with a month of 2.0.
    The five months after it are part of six that average 5.0, within 0.5
    of the strongest stretch, and a report names those as almost as high.
    So the quietest stretch is looked for away from them."""
    timing = timing_of(
        [5.4] * 6 + [3.0] + [5.0] * 11 + [5.1] * 6 + [2.0] + [5.0] * 11
        + [4.6] * 12
    )
    assert timing.best.first == 0
    assert span_places(timing) == (0, 5)
    assert timing.careful.first == 24
    assert [rival.first for rival in rivals(timing)] == [7, 18, 25, 31]
    (lowest,) = [
        role["stretch"] for role in window_roles(timing)
        if role["role"] in ("quiet", "least")
    ]
    assert lowest.first == 37


SPAN_LINE = re.compile(
    r"^Support stays close to its highest from (\w+ \d{4}) to (\w+ \d{4})\.$"
)


@pytest.mark.parametrize("report_id", ("career", "wealth", "yogas"))
def test_a_report_has_only_stronger_months_in_its_span(report_id):
    """An ordinary month was let through at both ends: "support stays close
    to its highest from November 2028", and that November had 3 points of
    10, the top 6 (111 of 160 results, 30 December 2026)."""
    kind = find_report(report_id)
    found = 0
    for number, chart in enumerate(random_charts(40, seed=91)):
        timing = kind.calculate(chart, NOW)["book"]["timing"]
        names = [str(scored.month) for scored in timing.months]
        best_total = sum(
            scored.score for scored in
            timing.months[timing.best.first:timing.best.first + WINDOW]
        )
        kept = set()
        for first in range(len(timing.months) - WINDOW + 1):
            total = sum(
                scored.score for scored in timing.months[first:first + WINDOW]
            )
            if total >= best_total - 1e-6:
                kept.update(range(first, first + WINDOW))
        report = make_report(kind, chart, number)
        (when,) = [item for item in report.sections if item["id"] == "when"]
        for line in when["when"]:
            match = SPAN_LINE.match(line)
            if not match:
                continue
            found += 1
            first, last = (names.index(name) for name in match.groups())
            for place in range(first, last + 1):
                assert (
                    place in kept or is_even(timing)
                    or bands(timing)[place] == "stronger"
                ), (number, line, names[place])
    assert found > 20


MISSED = re.compile(r"This report names (.+?), and it looks only as far as")


@pytest.mark.parametrize("report_id", ("career", "wealth", "year", "harmony"))
def test_the_answer_on_missed_months_names_stretches_of_the_report(report_id):
    """It named the second stretch of the timing. The report names another
    one when that lies in the close span, so the answer had dates that no
    other page had: 28 to 38 of 200 reports (30 December 2026). And a calm
    stretch of one month was "June 2027 to June 2027"."""
    kind = find_report(report_id)
    two = 0
    for number, chart in enumerate(random_charts(30, seed=91)):
        lines = all_lines(make_report(kind, chart, number))
        (answer,) = [line for line in lines if MISSED.search(line)]
        others = "\n".join(line for line in lines if line != answer)
        named = MISSED.search(answer).group(1).split(" and also ")
        assert len(named) in (1, 2), answer
        two += len(named) == 2
        for dates in named:
            start, _, end = dates.partition(" to ")
            assert start != end, answer
            short = dates
            if end and start.split()[-1] == end.split()[-1]:
                short = f"{start.split()[0]} to {end}"
            assert dates in others or short in others, (number, answer)
    assert two > 10


def test_a_window_with_more_points_is_not_called_next_strongest():
    """A report may rank its windows by its own rule (the marriage timing).
    Then the second window can have more points than the strongest one.
    """
    timing = timing_of(DESIGN_A)
    swapped = type(timing)(
        timing.months, timing.second, timing.best, timing.careful,
    )
    assert beats_best(swapped, swapped.second)
    names = [role["name"] for role in window_roles(swapped)]
    assert NAMES.also in names
    assert NAMES.another not in names


def test_several_higher_stretches_share_one_sentence():
    """A timing may rank its stretches by a rule of its own. Then others
    can average a little more than its strongest one. They are named in
    one sentence; before, the same sentence came once for each of them."""
    plain = timing_of(
        [8.0] * 6 + [3.0] * 8 + [8.0] * 6 + [3.0] * 6 + [7.8] * 6 + [3.0] * 4
    )
    own = Timing(
        plain.months, make_stretch(list(plain.months), 26, WINDOW),
        plain.second, plain.careful,
    )
    facts = {"timing": own, "topic": SimpleNamespace(names=NAMES)}
    (role,) = [
        role for role in window_roles(own) if role["role"] == "strongest"
    ]
    text = strongest_text(facts, role)
    assert text.count("a little higher on our scale") == 1
    first, second = (rival.dates for rival in rivals(own))
    assert f"{first} and {second} score a little higher" in text


def test_the_least_supported_stretch_is_not_called_quiet():
    """The lowest stretch outside the others averages in the middle third."""
    scores = [5.0] * 12 + [9.0] * 6 + [5.0] * 12 + [8.0] * 6 + [1.0] * 2
    timing = timing_of(scores)
    lowest = window_roles(timing)[0]
    assert lowest["stretch"].first == 0
    assert (lowest["role"], lowest["band"]) == ("least", "ordinary")
    assert lowest["name"] == NAMES.least


# --- The next twelve months ---------------------------------------------------

def test_nearest_stretch_and_next_year_line_branch_a():
    timing = timing_of(DESIGN_A)
    near = nearest_stretch(timing, FIRST)
    assert (near.first, near.length) == (6, 12)
    assert next_year_line(timing, FIRST, {}) == (
        "Your nearest good stretch runs from July 2027 to June 2028."
    )


def test_a_strongest_stretch_that_is_near_is_not_named_twice():
    timing = timing_of(DESIGN_A)
    today = FIRST + 5
    assert nearest_stretch(timing, today) is None
    assert next_year_line(timing, today, {}) == (
        "Your strongest stretch is near: it opens in July 2027."
    )
    assert next_year_line(timing, FIRST + 7, {}) == (
        "Your strongest stretch is open now, until December 2027."
    )


def test_next_year_line_branch_b_compares_the_coming_year():
    # Scores 4 and 4 lie in the lowest third of 2 to 9, so March and April
    # are quieter months: they are "the least quiet", never "more support".
    timing = timing_of(DESIGN_B)
    assert nearest_stretch(timing, FIRST) is None
    assert next_year_line(timing, FIRST, {}) == (
        "Your next 12 months are quieter; March and April 2027 are the least "
        "quiet, good for preparing."
    )


def test_next_year_line_says_more_support_only_for_ordinary_months():
    # 2 to 9 again, but March and April score 5: ordinary months for this
    # person, so "a little more support" is true.
    scores = [2, 2, 5, 5, 2, 2, 2, 2, 2, 2, 2, 2] + [2.0] * 18 + [9.0] * 6 + (
        [2.0] * 12
    )
    timing = timing_of(scores)
    assert nearest_stretch(timing, FIRST) is None
    assert next_year_line(timing, FIRST, {}) == (
        "Of your next 12 months, March and April 2027 have a little more "
        "support than the rest."
    )


def test_the_best_months_leave_out_no_month_that_is_as_good():
    """January alone and October to November stand out: all three are named.
    A weaker neighbour (February, 2) is never named beside January, as it
    was before 25 December 2026."""
    scores = [6, 2, 2, 2, 2, 2, 4, 4, 2, 6, 6, 2] + [2.0] * 18 + [9.0] * 6 + (
        [2.0] * 12
    )
    timing = timing_of(scores)
    year = list(timing.months[:12])
    best = best_months_of_year(year)
    assert [str(month.month) for month in best] == [
        "January 2027", "October 2027", "November 2027",
    ]
    assert next_year_line(timing, FIRST, {}) == (
        "Of your next 12 months, January, October and November 2027 have a "
        "little more support than the rest."
    )
    lowest_named = min(month.score for month in best)
    for month in year:
        assert month in best or month.score < lowest_named


def test_a_level_year_names_its_few_lower_months():
    """Eleven months of twelve are not "the best months": the one lower
    month says more."""
    scores = [5.0] * 11 + [2.0] + [2.0] * 18 + [9.0] * 6 + [2.0] * 12
    assert next_year_line(timing_of(scores), FIRST, {}, short=True) == (
        "In the next 12 months, December 2027 has a little less support than "
        "the rest."
    )
    scores = [3.5] * 11 + [1.0] + [1.0] * 18 + [9.0] * 6 + [1.0] * 12
    assert next_year_line(timing_of(scores), FIRST, {}, short=True) == (
        "Your coming year is quieter, good for preparing; December 2027 is "
        "the quietest."
    )


def test_one_best_month_stands_alone():
    timing = timing_of([5] + [2.0] * 29 + [9.0] * 6 + [2.0] * 12)
    assert next_year_line(timing, FIRST, {}, short=True) == (
        "In the next 12 months, January 2027 has a little more support than "
        "the rest."
    )


def test_a_long_list_of_months_is_cut_to_the_highest():
    """Three groups of months are too long for a key point, so the short
    line names the months with the highest score only."""
    scores = [2, 2, 5, 5, 5, 2, 2, 6, 6, 6, 2, 5] + [2.0] * 18 + [9.0] * 6 + (
        [2.0] * 12
    )
    timing = timing_of(scores)
    best = best_months_of_year(list(timing.months[:12]))
    assert len(best) == 7
    assert [str(month.month) for month in main_run(best)] == [
        "August 2027", "September 2027", "October 2027",
    ]
    assert next_year_line(timing, FIRST, {}, short=True) == (
        "In the next 12 months, August to October 2027 have the most support."
    )
    assert main_run([]) == []


def test_next_year_line_branch_c_names_the_next_change():
    timing = timing_of([2.0] * 30 + [9.0] * 6 + [2.0] * 12)
    facts = {"antardashas": [
        {"lord": "Saturn", "maha": "Saturn", "start": "1 March 2026",
         "runs_now": True},
        {"lord": "Venus", "maha": "Saturn", "start": "14 November 2027",
         "runs_now": False},
    ]}
    assert next_year_line(timing, FIRST, facts) == (
        "The months from January 2027 to December 2027 are even. Your next "
        "change comes on 14 November 2027, when the antardasha of Venus "
        "begins."
    )
    assert next_year_line(timing, FIRST, facts, short=True) == (
        "Your months stay even until 14 November 2027, when the antardasha "
        "of Venus begins."
    )
    facts["antardashas"][1]["lord"] = "Saturn"
    facts["antardashas"][1]["maha"] = "Saturn"
    assert next_year_line(timing, FIRST, facts).endswith(
        "when your Saturn mahadasha begins."
    )


def test_the_short_line_leaves_out_the_frame_of_the_year():
    """The key-point form says "In the next 12 months", so that it always
    fits a key point.
    """
    scores = [2, 2, 5, 5, 2, 2, 2, 2, 2, 2, 2, 2] + [2.0] * 18 + [9.0] * 6 + (
        [2.0] * 12
    )
    assert next_year_line(timing_of(scores), FIRST, {}, short=True) == (
        "In the next 12 months, March and April 2027 have a little more "
        "support than the rest."
    )


def test_the_short_line_names_the_highest_months_if_not_all_fit():
    """Too many groups of good months for a key point: the highest are named,
    so the line agrees with "November 2027 has the most support" further on.
    Before 25 December 2026 it named the run with the best average."""
    rest = [2.0] * 18 + [9.0] * 6 + [2.0] * 12
    year = [2.8, 2.8, 2, 2, 2, 2, 2.7, 2, 2.7, 2.7, 2, 3.0]
    assert next_year_line(timing_of(year + rest), FIRST, {}, short=True) == (
        "Your next 12 months are quieter; December 2027 is the least quiet."
    )
    year = [5.6, 5.6, 2, 2, 2, 2, 5.4, 2, 5.4, 5.4, 2, 6.0]
    assert next_year_line(timing_of(year + rest), FIRST, {}, short=True) == (
        "In the next 12 months, December 2027 has the most support."
    )


# The longest short line a book may receive: every key point keeps
# SHORT_ROOM characters for the book's own words.
SHORT_LIMIT = KEY_POINT_MAX - SHORT_ROOM
# Window names of 30 characters, longer than those of any book.
LONG_NAMES = replace(NAMES, strongest="A" * 30)


def check_short(line: str) -> None:
    """Takes a short line. Checks that it is one sentence that fits."""
    assert len(line) <= SHORT_LIMIT, (len(line), line)
    assert line.endswith(".") and not re.search(r"[.!?] [A-Z]", line), line


def test_every_short_line_fits_a_key_point_for_every_month():
    """Every short form, built for every first month of two years and every
    run of months in the coming year: the month names are the only parts
    that change, so this covers all of them (by construction).
    """
    rest = [2.0] * 18 + [9.0] * 6 + [2.0] * 12
    for offset in range(24):
        first = FIRST + offset
        for start in range(11):
            for length in range(2, 13 - start):
                # 5 is ordinary in a range of 2 to 9 ("more support"), 3 is
                # quieter ("the least quiet").
                for value in (5.0, 3.0):
                    year = [2.0] * 12
                    year[start:start + length] = [value] * length
                    timing = timing_of(year + rest, first)
                    for today in (first, first + -1):
                        check_short(next_year_line(
                            timing, today, {}, LONG_NAMES, short=True,
                        ))
        # The nearest good stretch, from 3 to 17 months away, and the
        # strongest stretch when it is open or near.
        for start in range(18):
            for length in (2, 6, 12):
                scores = [2.0] * start + [9.0] * length + [2.0] * 40
                timing = timing_of(scores, first)
                for today in (first, first + 1, first + 6):
                    check_short(next_year_line(
                        timing, today, {}, LONG_NAMES, short=True,
                    ))
    # An even year with the longest change: "the antardasha of the Moon".
    even = timing_of([2.0] * 30 + [9.0] * 6 + [2.0] * 12)
    facts = {"antardashas": [
        {"lord": "Moon", "maha": "Mercury", "start": "28 September 2027",
         "runs_now": False},
    ]}
    check_short(next_year_line(even, FIRST, facts, LONG_NAMES, short=True))
    check_short(next_year_line(even, FIRST, {}, LONG_NAMES, short=True))


# The books whose key points use the short line about the next 12 months.
SHORT_USERS = ("career", "love", "milan", "numerology", "places", "spouse",
               "wealth")


@pytest.mark.parametrize("report_id", SHORT_USERS)
def test_short_lines_of_random_charts_fit_a_key_point(report_id):
    """30 random charts, each seen from 16 days of purchase over 30 months,
    with the window names of the book.
    """
    kind = find_report(report_id)
    for number, chart in enumerate(random_charts(30, seed=4242)):
        details = details_for(kind, number)
        facts = kind.calculate(chart, NOW, details) if details else (
            kind.calculate(chart, NOW)
        )
        book = facts["book"]
        timing = facts.get("timing", book["timing"])
        names = book["topic"].names
        for step in range(-1, 31, 2):
            today = timing.months[0].month + step
            check_short(next_year_line(timing, today, book, names,
                                       short=True))


# --- Nothing asks you to wait, only when it is true -------------------------

def test_wait_words_only_when_a_good_stretch_opens_soon():
    """Strongest stretch 30 months away. A nearest good stretch 2 months
    away keeps "Nothing here asks you to wait"; one 8 months away gets the
    months to get ready; none in 18 months gets the line alone.
    """
    soon = timing_of([2.0] * 2 + [7.0] * 3 + [2.0] * 25 + [9.0] * 6 + (
        [2.0] * 12))
    line = next_year_line(soon, FIRST, {})
    assert wait_is_free(soon, FIRST)
    assert far_tip_text(soon, FIRST, NAMES, line) == f"{WAIT_WORDS}{line}"

    later = timing_of([2.0] * 8 + [7.0] * 3 + [2.0] * 19 + [9.0] * 6 + (
        [2.0] * 12))
    line = next_year_line(later, FIRST, {})
    assert not wait_is_free(later, FIRST)
    assert far_tip_text(later, FIRST, NAMES, line) == (
        "Your nearest good stretch opens in September 2027; use the months "
        "before it to get ready."
    )

    none = timing_of(DESIGN_B)
    line = next_year_line(none, FIRST, {})
    assert not wait_is_free(none, FIRST)
    assert far_tip_text(none, FIRST, NAMES, line) == line
    # A book's own far tip without the wait words is kept as it is.
    own = replace(NAMES, far_tip="Plan ahead. {line}")
    assert far_tip_text(none, FIRST, own, line) == f"Plan ahead. {line}"


# --- Lists of months ----------------------------------------------------------

def test_months_in_a_row_in_a_list_are_a_range():
    """Customer read: "December 2026, January 2027, ..., May 2027 and
    November 2027" is written as a range.
    """
    six = [Month(2026, 12)] + [Month(2027, month) for month in range(1, 6)]
    assert months_text(six + [Month(2027, 11)]) == (
        "December 2026 to May 2027 and November 2027"
    )
    in_2027 = [Month(2027, month) for month in (1, 2, 3, 6, 8)]
    assert months_text(in_2027) == "January to March, June and August 2027"
    # Two months in a row stay a list; one run is a span as before.
    pairs = [Month(2027, month) for month in (1, 2, 6)]
    assert months_text(pairs) == "January, February and June 2027"
    assert months_text(six) == "December 2026 to May 2027"
    assert months_text([Month(2027, 3), Month(2027, 4)]) == (
        "March and April 2027"
    )


# --- The shared year chapter ------------------------------------------------

class Topic:
    """A stand-in for a book's Topic: only its window names."""

    def __init__(self, names):
        """Keeps the window names."""
        self.names = names


def test_one_band_for_all_twelve_months_reads_naturally():
    """"these twelve are twelve stronger for you" was printed when all
    twelve months fell in one band.
    """
    timing = timing_of([1.0] * 12 + [8.0] * 12 + [1.0] * 12)
    facts = {"timing": timing, "topic": Topic(NAMES)}
    strong = [{"score": 8.0}] * 12
    assert band_count_line(facts, strong) == (
        "Measured against all the months of this report, all twelve of "
        "these months are stronger for you."
    )
    mixed = [{"score": 8.0}] * 3 + [{"score": 1.0}] * 9
    assert band_count_line(facts, mixed) == (
        "Measured against all the months of this report, these twelve are "
        "three stronger and nine quieter for you."
    )


def test_card_tags_use_the_name_of_the_nearest_stretch_of_the_book():
    """The tag of a month card and the key point use one name for the
    nearest run of stronger months (WindowNames.nearest).
    """
    timing = timing_of(DESIGN_A)
    own = replace(NAMES, nearest="nearest run of stronger months")
    for names, words in ((NAMES, "in your nearest good stretch"),
                         (own, "in your nearest run of stronger months")):
        facts = {"timing": timing, "today": FIRST, "topic": Topic(names)}
        # July 2027 opens the strongest stretch, January 2028 lies in the
        # nearest run of stronger months after it.
        assert stretch_part(facts, FIRST + 6) == "in your strongest stretch"
        assert stretch_part(facts, FIRST + 12) == words


# --- Lines -------------------------------------------------------------------

def test_score_words_name_the_own_range():
    timing = timing_of([1.5, 6.3, 4.0, 2.0, 3.0, 5.0])
    assert score_words(6.1, timing) == (
        "6.1, where your months run from 1.5 to 6.3"
    )
    assert score_words(0.4, timing) == "very quiet"


def test_low_support_line():
    assert low_support_line(timing_of(DESIGN_A)) == ""
    even = timing_of([3.0, 3.5, 3.9, 3.2, 3.1, 3.0, 3.4])
    assert low_support_line(even) == NAMES.low_even
    assert "fairly even" in NAMES.low_even
    wide = timing_of([1.0, 4.0, 5.0, 4.5, 1.0, 1.0, 1.0])
    assert low_support_line(wide) == NAMES.low_spread
    assert "fairly even" not in NAMES.low_spread


def test_edge_line_only_when_support_reaches_the_end():
    assert edge_line(timing_of(DESIGN_A)) == ""
    assert edge_line(timing_of(DESIGN_B)) == ""
    assert edge_line(timing_of(DESIGN_C)) == (
        "Support may continue after December 2030; this report looks 4 years "
        "ahead."
    )


# --- Ages and mahadashas ----------------------------------------------------

def test_age_on_the_15th_of_the_month():
    facts = {"born": date(1995, 5, 20)}
    assert age_at(facts, Month(2027, 5)) == 31
    assert age_at(facts, Month(2027, 6)) == 32
    assert age_text(facts, Month(2027, 6)) == "age 32"
    assert age_text({"born": date(1940, 1, 1)}, Month(2027, 6)) == ""
    assert age_text({}, Month(2027, 6)) == ""


class Roles(dict):
    """A stand-in for Topic.roles: every planet has the same short text."""

    def __missing__(self, planet):
        """Gives a role with a short text for any planet."""
        return type("Role", (), {"short": "new fields and new people"})()


def test_mahadasha_lines_show_only_the_start_age():
    topic = type("Topic", (), {"name": "career", "roles": Roles()})()
    changes = [
        {"lord": "Rahu", "start": "14 November 2027", "end_year": 2045,
         "age": 30},
        {"lord": "Jupiter", "start": "2 March 2029", "end_year": 2045,
         "age": 80},
    ]
    facts = {"topic": topic, "maha_changes": changes}
    lines = maha_change_lines(facts)
    assert lines[0] == (
        "On 14 November 2027, at age 30, a new long period begins: the Rahu "
        "mahadasha, until 2045. For your career it tends to bring new "
        "fields and new people."
    )
    assert "age" not in lines[1]
    points = maha_change_points(facts)
    assert points == [
        "Your Rahu mahadasha begins on 14 November 2027, at age 30.",
        "Your Jupiter mahadasha begins on 2 March 2029.",
    ]
    for line in lines + points:
        assert not re.search(r"age \d+ to \d+|to age", line)
    for point in points:
        assert len(point) <= 120 and point.count(".") == 1


# --- House visits and dasha dates on random charts ----------------------------

LAST = Month(2031, 11)


@pytest.mark.parametrize("number", range(6))
def test_house_visits_name_every_stay_inside_the_months(number):
    chart = random_charts(6)[number]
    until = end_of_month(chart, LAST)
    for house in (1, 7, 10):
        lines = house_visits(chart, house, NOW, LAST)
        sign = sign_of_house(chart, house)
        for planet in ("Jupiter", "Saturn"):
            own = [line for line in lines if line.startswith(planet)]
            assert own, (planet, house)
            later = until + timedelta(days=4 * 365)
            inside = []
            for stay in sky.stays(planet, NOW, later):
                if stay.sign_index != sign:
                    continue
                if stay.start < until:
                    inside.append(stay)
                    if stay.start <= NOW:
                        assert any("now" in line for line in own), own
                        continue
                    day = day_text(chart, stay.start)
                    month = month_text(chart, stay.start)
                    assert any(day in line or f"to {month}" in line
                               for line in own), (day, own)
                else:
                    # A visit after the months is never named by its start.
                    assert not any(
                        f"from {day_text(chart, stay.start)}" in line
                        for line in own
                    ), own
            if not inside:
                assert own == [
                    f"{planet} does not pass through this house before the "
                    f"end of {LAST}."
                ]


def dates_in(line: str) -> list[datetime]:
    """Gives the days named in a line, such as "25 March 2027"."""
    found = []
    for text in re.findall(r"\d{1,2} [A-Z][a-z]+ \d{4}", line):
        found.append(datetime.strptime(text, "%d %B %Y"))
    return found


@pytest.mark.parametrize("number", range(10))
def test_next_times_stay_inside_the_months(number):
    chart = random_charts(10)[number]
    last = Month(2029, 12)
    for planet in chart.planets:
        lines = next_times(chart, planet, NOW, last)
        assert lines, planet
        for line in lines:
            assert "Sooner than that" not in line
            assert line.split()[0] not in ("This", "It", "That"), line
            if " begins on " in line or " from " in line:
                first = dates_in(line)[0]
                assert first < datetime(2030, 1, 1), line
    # The old call without the last month still works.
    assert isinstance(next_times(chart, "Venus", NOW), list)
    assert isinstance(house_visits(chart, 7, NOW), list)


# --- Whole books -------------------------------------------------------------

def month_cards(report) -> list[dict]:
    """Gives the twelve month cards of a report."""
    for item in report.sections:
        if item["id"] == "year-months":
            return item["cards"]
    raise AssertionError("no year-months section")


@pytest.mark.parametrize("report_id", ["career", "wealth", "spouse"])
def test_month_cards_open_with_their_band(report_id):
    kind = find_report(report_id)
    # Each book may word its leads for its own theme (wealth: "for income").
    module = importlib.import_module(f"vama.reports.{report_id}")
    leads = module.TOPIC.names.month_leads
    again = module.TOPIC.names.month_again
    openings = 0
    for number, chart in enumerate(random_charts(30)):
        report = make_report(kind, chart, number)
        band = None
        for card in month_cards(report):
            before, band = band, card["tag"].split(",")[0]
            head, tail = leads[band].split("{dasha}")
            first = card["paragraphs"][0]
            if first.startswith(again[band].format(month=card["title"])):
                # A month that goes on like the one before is compared with
                # it and does not say the same sentence once more.
                assert band == before, first
                assert re.search(
                    r", with (the same support as|(a little )?(more|less) "
                    r"support than) \w+ \d{4}\.$", first,
                ), first
            else:
                openings += 1
                assert first.startswith(head.format(month=card["title"]))
                assert first.endswith(tail), first
            suns = 0
            for paragraph in card["paragraphs"]:
                suns += len(re.findall(r"(?:^|\. )The Sun ", paragraph))
            assert suns <= 1, card["paragraphs"]
    assert openings >= 30


def test_a_month_like_the_one_before_is_compared_with_it():
    """Seven of the twelve cards opened with the same sentence in a mean
    year (30 December 2026)."""
    names = WindowNames()
    venus = ", in the antardasha of Venus"
    before = {
        "month": Month(2027, 5), "score": 3.4, "band": "quieter",
        "dasha": venus,
    }

    def lead(score, band="quieter", dasha=venus):
        """Gives the lead of June 2027 after that May."""
        row = {"month": Month(2027, 6), "score": score}
        return month_lead(names, row, band, dasha, before)

    start = "June 2027 is still one of your quieter months, with "
    assert lead(3.4) == f"{start}the same support as May 2027."
    assert lead(3.9) == f"{start}a little more support than May 2027."
    assert lead(2.4) == f"{start}less support than May 2027."
    # Another band or another antardasha gets the whole sentence.
    assert lead(5, "ordinary") == (
        "June 2027 gives ordinary support, in the antardasha of Venus: "
        "steady work on this theme pays."
    )
    assert "antardasha of the Sun" in lead(3.4, dasha=venus.replace(
        "Venus", "the Sun"
    ))


SHARED_CHAPTERS = (WHEN, YEAR, YEAR_AROUND)
# The sections of book.py in those chapters. A report may add its own
# sections to them; those are checked in the report's own tests.
SHARED_IDS = ("when", "when-now", "when-next", "when-sky", "year",
              "year-months")


@pytest.mark.parametrize("kind", REPORTS, ids=lambda kind: kind.id)
def test_every_book_passes_the_checks_after_the_timing_words(kind):
    """All twelve books on ten charts: the usual checks, no age in a part an
    AI may rewrite, and no old window words or wrong colour words in the
    shared WHEN and year chapters.
    """
    for number, chart in enumerate(random_charts(10)):
        report = make_report(kind, chart, number)
        check_report(report)
        check_no_age_for_ai(report)
        shared = [item for item in report.sections
                  if item["chapter"] in SHARED_CHAPTERS
                  and item["id"] in SHARED_IDS]
        ids = {item["id"] for item in shared}
        view = replace(
            report, sections=shared,
            more_graphics=[graphic for graphic in report.more_graphics
                           if graphic["after"] in ids],
        )
        check_banned_phrases(view)
        check_drawing_notes(view)


@pytest.mark.parametrize("average, shown", [
    (5.47, 5.4), (5.45, 5.4), (5.5, 5.5), (5.44, 5.4), (5.56, 5.6), (3.25, 3.2),
])
def test_an_average_under_the_mark_is_never_rounded_up_to_it(average, shown):
    """The Career Report gave the same six months 5.5 on one page and 5.4 on
    another, because one page had rounded before.
    """
    assert one_decimal(average) == shown
    assert number_text(one_decimal(average)) == number_text(average)


def test_the_first_mahadasha_of_a_life_has_no_first_day():
    born = date(2008, 11, 3)
    first = {"lord": "Venus", "start": "3 November 2008", "end": "27 July 2027"}
    assert running_maha_text(first, born) == (
        "You were born in the mahadasha of Venus, and it still runs. It ends "
        "on 27 July 2027."
    )
    later = {"lord": "Sun", "start": "27 July 2027", "end": "27 July 2033"}
    assert running_maha_text(later, born) == (
        "You are in the mahadasha of the Sun, which began on 27 July 2027 and "
        "ends on 27 July 2033."
    )
