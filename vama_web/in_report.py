# SPDX-License-Identifier: AGPL-3.0-or-later
"""What the paid report holds for the chart of a free answer.

A free check answers its question in short. In the paid offer below the
answer stand a few lines on what the report has worked out for the same chart: how many reasons,
how high the best months score, and what they are about. Each number comes
from the report's own calculate function, so nothing is made up, and a line is
left out when the chart has nothing for it. The lines never say what would go
wrong without the report, and they set no deadline.

The template shows them with the macro in_report (_free_tools.html).
"""

from datetime import datetime

from vama.chart import Chart
from vama.reports import find_report
from vama.topic_timing import Timing

MOST_LINES = 4  # a longer list is not read


def many(number: int, word: str) -> str:
    """Takes 1 and "rule". Gives "1 rule", or "2 rules" for 2."""
    return f"{number} {word}{'' if number == 1 else 's'}"


def best_line(timing: Timing, what: str) -> str:
    """Takes the scored months of a report and what they are for. Says how
    far the strongest six months stand out, without naming them."""
    scores = [month.score for month in timing.months]
    usual = sum(scores) / len(scores)
    return (
        f"Your strongest six months for {what}, by name. They score "
        f"{timing.best.average:.1f} of 10, and your average month "
        f"{usual:.1f}."
    )


def more_signs(left: int) -> str:
    """Takes how many signs of the chart the free answer did not explain.
    Says that the report does, or gives ""."""
    if left < 1:
        return ""
    each = "it means" if left == 1 else "each one means"
    return f"{many(left, 'more sign')} in your chart, and what {each} for you."


def spouse_lines(facts: dict) -> list[str]:
    """Takes the facts of the Marriage Timing Report."""
    return [
        best_line(facts["book"]["timing"], "marriage"),
        "The next 12 months one by one, and a look back at your last seven "
        "years, so that you can test the method.",
    ]


def love_lines(facts: dict) -> list[str]:
    """Takes the facts of the Love or Arranged Marriage Report."""
    return [
        "The months for meeting someone by yourself and those for an "
        "introduction, by name.",
        "Whom to tell first at home, and a plan for the family.",
    ]


def career_lines(facts: dict) -> list[str]:
    """Takes the facts of the Career Report."""
    return [
        best_line(facts["book"]["timing"], "work"),
        "The dated windows for a new job, for study and for a raise.",
    ]


def business_lines(facts: dict) -> list[str]:
    """Takes the facts of the Business or Job Report."""
    return [
        "Founder, partner, freelancer or side project: the points of each "
        "form in your chart.",
        "Both paths scored for 60 months, with months for a launch.",
    ]


def wealth_lines(facts: dict) -> list[str]:
    """Takes the facts of the Money and Wealth Report."""
    leaks = len(facts["leaks"])
    return [
        best_line(facts["timing"], "income"),
        "All seven ways to earn, ranked for your chart.",
        f"{many(leaks, 'place')} where money tends to slip away, each with a "
        "habit that helps." if leaks else "",
    ]


def yogas_lines(facts: dict) -> list[str]:
    """Takes the facts of the Kundli Yogas Report."""
    count, near = len(facts["yogas"]), len(facts["near"])
    return [
        f"{many(count, 'yoga')} in your chart, with its power out of 100 "
        "and its dates." if count == 1 else
        f"{many(count, 'yoga')} in your chart, each with its power out of "
        "100 and its dates." if count else "",
        f"{many(near, 'more yoga')} that your chart nearly has, and what is "
        "missing." if near else "",
    ]


def places_lines(facts: dict) -> list[str]:
    """Takes the facts of the report on life abroad (places.py)."""
    lines = []
    for theme, words in (("career", "work"), ("love", "love"),
                         ("calm", "calm")):
        count = facts["themes"].get(theme, {}).get("in_reach", 0)
        if count:
            lines.append(f"{count} for {words}")
    cities = ""
    if lines:
        cities = (
            "The cities near a helpful line of yours, by name: "
            f"{', '.join(lines)}."
        )
    periods = len(facts["abroad_periods"])
    return [
        f"{many(periods, 'period')} of your next five years "
        f"{'is' if periods == 1 else 'are'} linked with distant places. The "
        "report gives the dates." if periods else "",
        cities,
        "The travel windows of your next five years, with dates.",
    ]


def karmic_lines(facts: dict) -> list[str]:
    """Takes the facts of the Rahu Ketu Report."""
    return [
        "What comes easily to you, what you are learning, and how both ends "
        "can meet.",
    ]


def year_lines(facts: dict) -> list[str]:
    """Takes the facts of the Year Ahead Report."""
    count = sum(
        row["band"] == "stronger"
        for side in facts["sides"].values() for row in side["months"]
    )
    stronger = ""
    if count:
        stronger = (
            f"{many(count, 'stronger month')} in love, work and money taken "
            f"together, {'by name' if count == 1 else 'each by name'}."
        )
    return [
        stronger,
        f"{many(len(facts['plans']), 'everyday plan')}, each with the month "
        "that fits it best.",
    ]


def milan_lines(facts: dict) -> list[str]:
    """Takes the facts of the Kundli Matching Report."""
    timing = facts["timing"]
    scores = [month.score for month in timing.months]
    usual = sum(scores) / len(scores)
    return [
        "The six months in which both charts support marriage most, by name. "
        f"They score {timing.best.average:.1f} of 10, and the average month "
        f"{usual:.1f}.",
        "One page that you can send to both families.",
    ]


LINES = {
    "spouse": spouse_lines, "love": love_lines, "career": career_lines,
    "business": business_lines, "wealth": wealth_lines,
    "yogas": yogas_lines, "places": places_lines, "karmic": karmic_lines,
    "year": year_lines, "milan": milan_lines,
}


def lines_of(report_id: str, facts: dict, *first: str) -> list[str]:
    """Takes a report, its facts and the lines that belong to the question of
    the page. Gives those lines and then the report's own, without empty
    ones."""
    lines = [*first, *LINES[report_id](facts)]
    return [line for line in lines if line][:MOST_LINES]


def lines_for(report_id: str, chart: Chart, now: datetime,
              *first: str) -> list[str]:
    """Like lines_of, for a page that has a chart and not the facts."""
    facts = find_report(report_id).calculate(chart, now)
    return lines_of(report_id, facts, *first)
