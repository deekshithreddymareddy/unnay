"""The scores of the coming months, for any topic (vama/topic_timing.py)."""

from datetime import datetime, timezone

import pytest
from book_checks import random_charts
from made_up_charts import main_chart

from vama.chart_rules import (
    condition, sign_of_planet, sign_on_date,
)
from vama.planet_rules import count_houses
from vama.spouse_timing import Month, ordinal
from vama.topic_timing import (
    GAP, JUPITER_HELPS, MONTHS, SATURN_HELPS, SATURN_SLOWS, WINDOW,
    ScoredMonth, TopicRules, find_timing, level_of, link_total, score_months,
    topic_links, topic_timing, transit_points,
)

NOW = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
HOME = TopicRules(
    houses={4: (4, "home"), 11: (2, "gains")},
    planets={"Moon": (1, "is the planet of home")},
)


@pytest.fixture(scope="module")
def charts():
    """The main chart and 40 random adults."""
    return [main_chart(), *random_charts(40)]


def test_links_of_the_main_chart_by_hand():
    """Virgo lagna: the 4th is Sagittarius and the 11th is Cancer.

    Saturn sits in Sagittarius, and Jupiter looks at it from Gemini. Rahu is
    alone in Aquarius and gets half of Saturn's points.
    """
    found = {}
    for name, links in topic_links(main_chart(), HOME).items():
        for link in links:
            found.setdefault(name, []).append((link.points, link.text))
    assert found == {
        "Moon": [
            (2, "rules your 11th house of gains"), (1, "is the planet of home"),
        ],
        "Jupiter": [
            (4, "rules your 4th house of home"), (1, "aspects your 4th house"),
        ],
        "Saturn": [(3, "sits in your 4th house")],
        "Rahu": [(1.5, "acts for Saturn, the lord of its sign")],
    }


def test_the_nodes_rule_no_house_and_get_half(charts):
    for chart in charts:
        links = topic_links(chart, HOME)
        totals = {name: link_total(found) for name, found in links.items()}
        for node in ("Rahu", "Ketu"):
            for link in links[node]:
                assert "rules" not in link.text
                if link.text.startswith("acts for"):
                    halves = [total / 2 for total in totals.values()]
                    assert link.points in halves


def test_jupiter_and_saturn_are_counted_from_the_moon(charts):
    """At most half a point more comes from the main house and its lord."""
    for chart in charts:
        moon = sign_of_planet(chart, "Moon")
        for planet in ("Jupiter", "Saturn"):
            house = count_houses(moon, sign_on_date(planet, NOW))
            base = 0
            if planet == "Jupiter" and house in JUPITER_HELPS:
                base = 1
            if planet == "Saturn" and house in SATURN_HELPS:
                base = 1
            if planet == "Saturn" and house in SATURN_SLOWS:
                base = -1
            points = transit_points(chart, planet, NOW, 4)
            assert points in (base, base + 0.5)


def test_one_month_by_hand(charts):
    """The formula of the module, worked out again step by step."""
    for chart in charts:
        totals = {
            name: link_total(found)
            for name, found in topic_links(chart, HOME).items()
        }
        most = max(totals.values())
        month = score_months(chart, NOW, HOME, 1)[0]
        assert month.month == Month(2026, 12)
        middle = month.month.middle
        expected = 0
        running = chart.dasha.at(middle)
        for period, dasha_most, share in zip(running, (2, 3), (0.4, 0.6)):
            expected += dasha_most * totals[period.lord] / most
            strength = {"strong": 2, "medium": 1, "weak": 0}
            expected += share * strength[condition(chart, period.lord)]
        expected += transit_points(chart, "Jupiter", middle, 4)
        expected += transit_points(chart, "Saturn", middle, 4)
        expected = max(0, min(10, expected))
        assert month.score == pytest.approx(expected, abs=0.051)


@pytest.mark.parametrize("score, level", [
    (10, "good"), (5.5, "good"), (5.4, "steady"), (2.5, "steady"),
    (2.4, "careful"), (0, "careful"),
])
def test_levels(score, level):
    assert level_of(score) == level


def test_windows_do_not_overlap(charts):
    for chart in charts:
        timing = topic_timing(chart, NOW, HOME)
        assert len(timing.months) == MONTHS
        best, second, careful = timing.best, timing.second, timing.careful
        assert abs(best.first - second.first) >= WINDOW + GAP
        for other in (best, second):
            assert abs(careful.first - other.first) >= WINDOW
        assert best.average >= second.average
        for stretch in (best, second, careful):
            assert stretch.end - stretch.start == WINDOW - 1


def test_the_earliest_of_equal_windows_is_taken():
    months = []
    for offset in range(MONTHS):
        months.append(ScoredMonth(Month(2027, 1) + offset, 3.0, "steady"))
    timing = find_timing(months)
    assert timing.best.dates == "January 2027 to June 2027"
    assert timing.second.dates == "January 2028 to June 2028"
    assert timing.careful.dates == "July 2027 to December 2027"


@pytest.mark.parametrize("number, words", [
    (1, "1st"), (2, "2nd"), (3, "3rd"), (4, "4th"), (11, "11th"),
    (12, "12th"), (13, "13th"), (21, "21st"), (22, "22nd"), (23, "23rd"),
    (30, "30th"), (31, "31st"), (111, "111th"),
])
def test_the_ending_of_a_number(number, words):
    """The days of a month go up to the 31st, so "21th" must not come."""
    assert ordinal(number) == words
