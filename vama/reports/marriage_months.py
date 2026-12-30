"""The months of the marriage timing, in the form of the shared chapters.

The rules are those of vama/spouse_timing.py, so every report that speaks about
marriage names the same windows. There a month has up to four signals: the
mahadasha lord, the antardasha lord, Jupiter and Saturn. Here each signal gives
two points, and the strength behind them up to two more, so a month has 0 to 10
points like in the other reports.
"""

from datetime import datetime

from ..chart import Chart
from ..spouse_timing import (
    DASHA_MAX, TRANSIT_POINTS, WINDOW_MONTHS, Link, MonthScore, find_windows,
    marriage_links, score_months,
)
from ..topic_timing import (
    ScoredMonth, Timing, find_timing, level_of, make_stretch,
)
from .timing_words import HOW_NAMED

SIGNAL_POINTS = 2
STRENGTH_POINTS = 2

# How the months of the chapter on dates are scored, in every book on
# marriage. Six months are named by their average (book_timing), not by the
# order of spouse_timing.py, which counts signals first.
HOW_MARRIAGE = (
    "Each month is checked for four signals: the planet of the mahadasha, the "
    "planet of the antardasha, Jupiter and Saturn. A signal counts when that "
    "planet is clearly linked with your 7th house of marriage, or touches it "
    "in the sky. Each gives two points, and the strength behind them up to "
    "two more, so a month has 0 to 10 points. Six months in a row are ranked "
    "by their average.",
    HOW_NAMED,
)


def most_possible() -> float:
    """Gives the highest score that a month can have in spouse_timing.py."""
    most = DASHA_MAX
    for main, other in TRANSIT_POINTS.values():
        most += main + 2 * other
    return most


def points_of(month: MonthScore) -> float:
    """Takes a month of the marriage timing. Gives its points, 0 to 10."""
    strength = min(month.score / most_possible(), 1)
    return round(month.signals * SIGNAL_POINTS + strength * STRENGTH_POINTS, 1)


def marriage_timing(chart: Chart, now: datetime) -> Timing:
    """Takes a chart and the time. Gives the next 84 months and the windows."""
    found = find_windows(chart, now)
    months = []
    for month in score_months(chart, now):
        points = points_of(month)
        months.append(ScoredMonth(month.month, points, level_of(points)))
    windows = []
    for window in (found.main, found.second, found.quietest):
        first = window.start - months[0].month
        windows.append(make_stretch(months, first, WINDOW_MONTHS))
    return Timing(tuple(months), *windows)


def book_timing(chart: Chart, now: datetime) -> Timing:
    """Takes a chart and the time. Gives the marriage months, 0 to 10 points
    each, and the windows of a book, ranked by their average.

    spouse_timing.py ranks six months by their signals first. A book
    prints averages on the 0 to 10 scale, so it ranks by them as well, with
    the rule of the other books (topic_timing.find_timing). Then the stretch
    called strongest always has the highest average the reader sees, and the
    quietest one the lowest that is free of the other two.

    Every book on marriage takes its windows from here, so that one person
    reads the same strongest stretch for marriage in each of them. Marriage
    Timing and Love or Arranged named different ones in 41 of 200 charts
    while the second still ranked by signals (30 December 2026).
    """
    return find_timing(list(marriage_timing(chart, now).months))


def marriage_link_texts(chart: Chart) -> dict[str, list[Link]]:
    """Takes a chart. Gives each planet's links with marriage.

    The texts go on after the name of the planet, as book_facts needs them:
    "rules your 7th house (marriage)".
    """
    result = {}
    for planet, links in marriage_links(chart).items():
        result[planet] = []
        for link in links:
            words = link.text.removeprefix(f"{planet} ")
            result[planet].append(Link(link.points, words))
    return result
