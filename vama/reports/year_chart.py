"""The varshphal chapter of the Year Ahead Report.

The twelve months of the report nearly always lie in two years of life, one
until the return of the Sun and one after it. Both annual charts are worked
out (vama/varshphal.py). The one that covers more of the twelve months is
drawn and read in full; of the other one the report gives the ruler.
"""

from datetime import datetime

from ..chart import Chart
from ..constants import SIGNS
from ..planet_rules import join_words
from ..spouse_timing import ordinal
from ..varshphal import (
    AnnualChart, annual_chart, running_year, strength_class,
)
from .base import section, start_with_the, with_the
from .book import area, sign_name
from .book_facts import day_text
from .scenes import SHORT_PLANETS, chart_scene
from .topics.year import RULERS, TOPIC

CORNERS = (1, 4, 7, 10)
OFFICE_NAMES = {
    "muntha": "Lord of the Muntha",
    "year_lagna": "Lord of the year's rising sign",
    "birth_lagna": "Lord of your birth lagna",
}
STRENGTH_WORDS = {
    "full": "Its strength in this chart is full, {points} of 20 points, so "
            "these themes tend to be easy to notice.",
    "middle": "Its strength in this chart is in the middle, {points} of 20 "
              "points, so these themes usually come when you work for them.",
    "little": "Its strength in this chart is small, {points} of 20 points, "
              "so take these themes in small steps.",
}


# --- Calculation -----------------------------------------------------------

def points_text(points: float) -> str:
    """Takes a strength of 0 to 20. Gives it with one decimal place."""
    return f"{points:.1f}"


def office_name(office: str, by_day: bool) -> str:
    """Gives the name of one of the five offices, for the table."""
    if office == "triplicity":
        return f"Triplicity lord, by {'day' if by_day else 'night'}"
    if office == "light":
        if by_day:
            return "Lord of the Sun's sign, by day"
        return "Lord of the Moon's sign, by night"
    return OFFICE_NAMES[office]


def one_year(birth: Chart, year: AnnualChart) -> dict:
    """Takes the birth chart and one annual chart. Gives its facts."""
    lagna = year.chart.lagna.point
    birth_lagna = birth.lagna.point.sign_index
    houses = {name: planet.house
              for name, planet in year.chart.planets.items()}
    offices = []
    for one in year.candidates:
        offices.append({
            "name": office_name(one.office, year.by_day),
            "planet": one.planet, "points": points_text(one.strength),
            "sees": one.sees,
        })
    return {
        "start": day_text(birth, year.start), "end": day_text(birth, year.end),
        "lagna": lagna.sign, "lagna_sign": lagna.sign_index,
        "rises": (lagna.sign_index - birth_lagna) % 12 + 1,
        "houses": houses, "offices": offices,
        "corners": [name for name, house in houses.items()
                    if house in CORNERS],
        "ruler": year.ruler, "points": points_text(year.ruler_strength),
        "strength": strength_class(year.ruler_strength),
        "handed_on": year.handed_on, "unseen": year.unseen,
    }


def period_rows(birth: Chart, years: list[AnnualChart], start: datetime,
                end: datetime) -> list[dict]:
    """Takes the two years and the ends of the report. Gives the short
    periods that touch the report, each with the house of its planet."""
    rows = []
    for year in years:
        for period in year.periods:
            if period.end <= start or period.start >= end:
                continue
            rows.append({
                "lord": period.lord,
                "start": day_text(birth, period.start),
                "end": day_text(birth, period.end),
                "house": year.chart.planets[period.lord].house,
                "rules": period.lord == year.ruler,
            })
    return rows


def year_chart_facts(birth: Chart, start: datetime, end: datetime) -> dict:
    """Takes the birth chart and the ends of the twelve months. Gives the
    facts of this chapter: "main" and "other" are the two years, and
    "main_first" says which one comes first."""
    first = running_year(birth, start)
    second = annual_chart(birth, start)
    main_first = second.start - start >= end - second.start
    main, other = (first, second) if main_first else (second, first)
    return {
        "main": one_year(birth, main), "other": one_year(birth, other),
        "main_first": main_first, "turns": day_text(birth, second.start),
        "periods": period_rows(birth, [first, second], start, end),
    }


# --- Text ------------------------------------------------------------------

def span_words(year: dict) -> str:
    """Gives "4 November 2026 to 4 November 2027"."""
    return f"{year['start']} to {year['end']}"


def chart_section(facts: dict) -> dict:
    """Writes about the annual chart that covers most of the report."""
    year = facts["main"]
    sign = sign_name(year["lagna"])
    if year["corners"]:
        verb = "stands" if len(year["corners"]) == 1 else "stand"
        names = join_words([with_the(name) for name in year["corners"]])
        corners = (
            f"In the four corner houses of this chart (1, 4, 7 and 10) {verb} "
            f"{names}. Planets there are read as the loud voices of a year."
        )
    else:
        corners = (
            "No planet stands in the four corner houses of this chart (1, 4, "
            "7 and 10). Such a year is read as a quiet one, moved from behind."
        )
    rows = []
    for house in range(1, 13):
        inside = [name for name, place in year["houses"].items()
                  if place == house]
        if inside:
            place = (year["lagna_sign"] + house - 1) % 12
            rows.append([
                f"{ordinal(house)} house", sign_name(SIGNS[place]),
                ", ".join(inside),
                area(house).capitalize(),
            ])
    return section(
        "year-chart", f"Your varshphal chart: {sign} rising",
        [
            "Varshphal means the fruit of the year. For the exact moment of "
            "the Sun's return the annual books cast a whole new chart, at the "
            "place of your birth. The drawing shows the one that covers most "
            f"of this report, {span_words(year)}.",
            f"The sign that rises in it is {sign}. In your birth chart this "
            f"is the {ordinal(year['rises'])} house, so the year tends to "
            f"look at life from the side of {area(year['rises'])}.",
            corners,
        ],
        table={
            "head": ["In this chart", "Sign", "Planets there",
                     "Side of life"],
            "rows": rows,
        },
        rewrite=False,
        found=[
            f"{sign} rises in the chart of this year, your "
            f"{ordinal(year['rises'])} house at birth.",
        ],
        when=[f"This chart covers {span_words(year)}."],
        helps=[
            "Read the houses of this chart as the rooms of one year. Your "
            "birth chart stays the house itself.",
        ],
        facts=[
            f"Chart of the year: {sign} lagna, cast for the return of the Sun "
            f"on {year['start']} at your birth place",
        ],
    )


def ruler_paragraphs(year: dict, opening: str) -> list[str]:
    """Takes the facts of one year and the words for its dates. Gives the
    lines about its ruler."""
    lines = []
    ruler = RULERS[year["ruler"]]
    lines.append(
        f"{opening} your ruler of the year is {with_the(year['ruler'])}: a "
        f"year of {ruler.theme}. {ruler.long}"
    )
    lines.append(STRENGTH_WORDS[year["strength"]].format(
        points=year["points"]
    ))
    if year["handed_on"]:
        lines.append(
            "The Moon was the strongest of the five here. The old books let "
            "it hand the office on to the lord of its sign, and that is "
            f"{with_the(year['ruler'])}."
        )
    elif year["unseen"]:
        lines.append(
            "Not one of the five sees the rising sign of this year. The "
            "books give several answers for that; here the lord of the "
            "Muntha takes the office."
        )
    return lines


def ruler_section(facts: dict) -> dict:
    """Writes about the rulers of the two years."""
    main = facts["main"]
    other = facts["other"]
    until, after = f"Until {facts['turns']}", f"From {facts['turns']} on"
    if facts["main_first"]:
        opening, second = until, after
    else:
        opening, second = after, until
    same = main["ruler"] == other["ruler"]
    if same:
        last = (
            f"{second} {with_the(other['ruler'])} is the ruler as well, with "
            f"{other['points']} of 20 points, so both years speak with one "
            "voice."
        )
    else:
        last = (
            f"{second} it is {with_the(other['ruler'])}, with "
            f"{other['points']} of 20 points: a year of "
            f"{RULERS[other['ruler']].theme}."
        )
    rows = []
    for office in main["offices"]:
        rows.append([
            office["name"], office["planet"], office["points"],
            "yes" if office["sees"] else "no",
        ])
    helps = [RULERS[main["ruler"]].helps]
    if not same:
        helps.append(RULERS[other["ruler"]].helps)
    return section(
        "year-ruler", f"The ruler of your year: {main['ruler']}",
        [
            "Five planets stand for the office of ruler of the year "
            "(varshesh). Of those that see the rising sign of the year, the "
            "strongest one takes it. The table shows all five, so that you "
            "can compare them with another varshphal.",
            *ruler_paragraphs(main, opening),
            last,
        ],
        table={
            "head": ["Office", "Planet", "Points of 20",
                     "Sees the rising sign"],
            "rows": rows,
        },
        rewrite=False,
        found=[
            f"{start_with_the(main['ruler'])} rules the year from "
            f"{span_words(main)}.",
            f"{start_with_the(other['ruler'])} rules the year from "
            f"{span_words(other)}.",
        ],
        when=[f"The next year of life begins on {facts['turns']}."]
        if same else [f"The office changes hands on {facts['turns']}."],
        helps=helps,
    )


def periods_section(facts: dict) -> dict:
    """Writes about the short periods of the annual charts."""
    rows = []
    own = []
    for row in facts["periods"]:
        rows.append([
            f"{row['start']} to {row['end']}", row["lord"],
            f"{TOPIC.roles[row['lord']].short}, in the "
            f"{ordinal(row['house'])} house",
        ])
        if row["rules"]:
            own.append(row)
    when = [
        f"Period of {with_the(row['lord'])}, a ruler of the year: "
        f"{row['start']} to {row['end']}."
        for row in own
    ]
    if not when:
        when = [
            f"The first of these periods in this report ends on "
            f"{facts['periods'][0]['end']}."
        ]
    return section(
        "year-periods", "The short periods of your varshphal",
        [
            "The annual chart has a small clock of its own, the Mudda dasha. "
            "It takes the nine planets in the order of your long dashas and "
            "lets them pass in a single year. The first one depends on your "
            "birth star and your age.",
            "A period of the planet that rules the year is read as the time "
            "in which its themes come to the front. The table names the "
            "theme of each planet and its house in the chart of that year.",
            "This clock is a second opinion. It has no part in the scores of "
            "your months, so the two may tell different stories.",
        ],
        table={
            "head": ["Dates", "Planet", "Theme and house"],
            "rows": rows,
        },
        rewrite=False,
        found=[f"{len(rows)} short periods touch the twelve months of this "
               "report."],
        when=when,
        helps=[
            "Look for a stronger month of yours that falls into a period you "
            "like. Where both agree, plan with more trust.",
        ],
    )


def varshphal_sections(facts: dict) -> list[dict]:
    """Takes the facts of this chapter. Gives its three sections."""
    return [chart_section(facts), ruler_section(facts),
            periods_section(facts)]


# --- Drawing ---------------------------------------------------------------

def varshphal_scene(facts: dict) -> dict:
    """Draws the annual chart that covers most of the report."""
    year = facts["main"]
    return chart_scene(
        "year-chart", f"Your varshphal chart, {span_words(year)}",
        "North Indian style: the rising sign stands at the top in the middle, "
        "and the small numbers are the signs, 1 for Aries. The ruler of the "
        f"year, {SHORT_PLANETS[year['ruler']]}, is marked.",
        year["lagna_sign"], year["houses"], year["ruler"],
    )
