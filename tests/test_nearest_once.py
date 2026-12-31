"""One good time is not named twice with two sets of dates (30 December 2026).

The time near the top is counted over six months in a row, the nearest good
stretch in single stronger months. For the same good time the first gave
"September 2027 to April 2028" and the second "December 2027 to February
2028", one below the other: on the first page of 7 of 80 Kundli Matching
reports, and in Marriage Timing and Love or Arranged as well. A list that
names the time near the top, or the next strongest stretch around it, now
leaves the second line out.
"""

import re

import pytest
from book_checks import find_section, make_report, random_charts
from test_timing_words import timing_of

from vama.reports import EVERY_REPORT, career
from vama.reports.base import section_texts
from vama.reports.timing_words import (
    nearest_is_listed, nearest_is_the_top, nearest_stretch, span_places,
    window_roles,
)
from vama.spouse_timing import Month

CHARTS = random_charts(25, seed=606)
MONTHS = {
    name: number for number, name in enumerate(
        ("January", "February", "March", "April", "May", "June", "July",
         "August", "September", "October", "November", "December")
    )
}
TOP = re.compile(r"close to its highest|close to it from|almost as strong from")
NEAREST = re.compile(r"[Nn]earest (?:good|run)")
DATES = re.compile(r"from (\w+)(?: (\d{4}))? to (\w+) (\d{4})"
                   r"|is (\w+)(?: (\d{4}))? to (\w+) (\d{4})")
# The stretches that the answer of the Career Report names before the run.
STRETCH = re.compile(r"(?:support|level|high|runs) (from \w+ \d{4} to \w+ \d{4})")


def months_of(line: str) -> tuple[int, int]:
    """Takes a line with "from June to November 2027". Gives both months as
    numbers that can be compared."""
    found = DATES.search(line)
    assert found, line
    parts = found.groups()[:4] if found.group(1) else found.groups()[4:]
    first, year, last, end = parts
    return (int(year or end) * 12 + MONTHS[first],
            int(end) * 12 + MONTHS[last])


def test_dates_are_read():
    assert months_of("It runs from June to November 2027.") == (24329, 24334)
    assert months_of("It is June 2027 to May 2028.") == (24329, 24340)


@pytest.mark.parametrize("kind", EVERY_REPORT, ids=lambda kind: kind.id)
def test_the_time_near_the_top_is_named_once(kind):
    for number, chart in enumerate(CHARTS):
        report = make_report(kind, chart, number)
        lists = [report.key_points]
        for item in report.sections:
            lists.append(item["when"])
        for lines in lists:
            tops = [months_of(line) for line in lines
                    if TOP.search(line) and DATES.search(line)]
            for line in lines:
                if not NEAREST.search(line) or not DATES.search(line):
                    continue
                first, _ = months_of(line)
                for low, high in tops:
                    assert not low - 1 <= first <= high, lines


def test_an_earlier_run_really_comes_earlier():
    """The answer of the Career Report said "next strongest stretch from
    March 2028 to August 2028. A run of your stronger months comes earlier,
    from March 2028 to July 2028"."""
    seen = 0
    for number, chart in enumerate(random_charts(60, seed=606)):
        report = make_report(career.REPORT, chart, number)
        answer = " ".join(
            section_texts(find_section(report, "answer"))
        )
        found = re.search(r"A run of your stronger months comes earlier, "
                          r"(from [^.]+)\.", answer)
        if not found:
            continue
        seen += 1
        first, _ = months_of(found.group(1))
        before = answer[:found.start()]
        for low, high in map(months_of, STRETCH.findall(before)):
            assert not low <= first <= high, before
    assert seen >= 5


def test_a_nearest_stretch_well_before_the_top_is_still_named():
    """A good time long before the top is news for the reader."""
    today = Month(2026, 12)
    early = timing_of([3.0] * 6 + [7.0] * 3 + [1.0] * 15 + [8.0] * 12
                      + [1.0] * 12)
    assert nearest_stretch(early, today) is not None
    assert not nearest_is_the_top(early, today)
    assert not nearest_is_listed(early, today, [])


def test_the_top_itself_is_not_called_the_nearest_stretch():
    today = Month(2026, 12)
    top = timing_of([1.0] * 8 + [6.8] + [8.0] * 7 + [1.0] * 32)
    low, _ = span_places(top)
    near = nearest_stretch(top, today)
    assert near is not None and near.first >= low - 1
    assert nearest_is_the_top(top, today)


def test_a_stretch_inside_the_next_strongest_one_is_listed():
    """"Next strongest stretch from June to November" says enough."""
    today = Month(2026, 12)
    timing = timing_of([1.0] * 6 + [4.0] + [7.0] * 4 + [4.0] + [1.0] * 18
                       + [8.0] * 8 + [1.0] * 10)
    roles = window_roles(timing)
    assert not nearest_is_the_top(timing, today)
    assert nearest_is_listed(timing, today, roles)
    assert not nearest_is_listed(timing, today, [])
