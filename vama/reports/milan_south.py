"""Papasamyam and Dasa Sandhi, two sections of the Kundli Matching Report and
the words of the free page /papasamyam.

The rules, with where they come from, are in vama/south_checks.py. Both are
customs of Kerala and Tamil Nadu without a verse that we know, so the text
says so, gives the numbers and leaves the decision to the family. They add
nothing to the 36 points.

The shares of couples were counted in 12,000 random couples, born in six
Indian cities from 1988 to 2005.
"""

from datetime import datetime, timedelta

from ..chart import Chart
from ..south_checks import (
    MOST_PAPA, NEAR_DAYS, SANDHI_YEARS, WIDE_DAYS, PapaRow, Seam,
    maha_changes, nearest_seam, papa_rows,
)
from ..spouse_timing import ordinal
from .base import section, with_the
from .book_facts import day_text

AVERAGE_PAPA = "3.6"  # of a random chart
BALANCED_SHARE = 53  # of 100 random couples
NEAR_SHARE = 15
WIDE_SHARE = 27
START_NAMES = {"Lagna": "the lagna", "Moon": "the Moon", "Venus": "Venus"}
DAYS_IN_MONTH = 30.44
SOUTH_CHAPTER = "The checks of South India"


# --- Papasamyam --------------------------------------------------------------

def placed_text(row: PapaRow) -> str:
    """Takes one count. Gives "Mars 7th, Rahu 12th: 2" or "none: 0"."""
    names = ", ".join(
        f"{name} {ordinal(house)}" for name, house in row.placed
    )
    return f"{names or 'none'}: {row.points:g}"


def papa_facts(first: Chart, second: Chart, first_is: str) -> dict:
    """Takes two charts and the side of the first, "groom" or "bride". Gives
    the rows of the table, both sums and whether the custom is met."""
    first_rows, second_rows = papa_rows(first), papa_rows(second)
    totals = [sum(row.points for row in rows)
              for rows in (first_rows, second_rows)]
    groom, bride = totals if first_is == "groom" else reversed(totals)
    return {
        "rows": [
            [f"From {START_NAMES[own.start]}", placed_text(own),
             placed_text(other)]
            for own, other in zip(first_rows, second_rows)
        ] + [["Sum", f"{totals[0]:g} of {MOST_PAPA:g}",
              f"{totals[1]:g} of {MOST_PAPA:g}"]],
        "first": f"{totals[0]:g}", "second": f"{totals[1]:g}",
        "groom": f"{groom:g}", "bride": f"{bride:g}",
        "equal": groom == bride, "met": groom >= bride,
    }


def papa_result(papa: dict) -> str:
    """Takes papa_facts. Says whether the custom is met."""
    if papa["equal"]:
        return (
            f"Both charts have a sum of {papa['groom']}, so the custom is met "
            "exactly."
        )
    if papa["met"]:
        return (
            f"The groom's chart has {papa['groom']} and the bride's "
            f"{papa['bride']}, so the custom is met."
        )
    return (
        f"The groom's chart has {papa['groom']} and the bride's "
        f"{papa['bride']}, so the custom is not met. That is so for "
        f"{100 - BALANCED_SHARE} of 100 random couples."
    )


PAPA_PARAGRAPHS = (
    "Families in Kerala and Tamil Nadu often ask for Papasamyam, an equal "
    "share of papa. Papa is the old name for a group of planets: Mars, "
    "Saturn, the Sun and Rahu. It is not a word about a person. They count in "
    "the 1st, 2nd, 4th, 7th, 8th and 12th house, the same six houses in "
    "which families look at Mars.",
    "Counted from the lagna each of them gets a full point, from the Moon "
    "half a point and from Venus a quarter. The highest sum is "
    f"{MOST_PAPA:g}, and the average chart has {AVERAGE_PAPA}. Custom asks "
    "that the groom's sum is not lower than the bride's.",
)
PAPA_LIMITS = (
    "We found no old book with a table of these points. This is the count "
    "that several South Indian sites describe in the same way. Others add "
    "Ketu or weigh the Sun as half, so another sum elsewhere is no mistake. "
    "It says where four planets stand, and not who is easier to live with."
)


def papa_section(facts: dict) -> dict:
    """Writes about the four planets of Papasamyam in both charts."""
    who = facts["who"]
    papa = papa_facts(facts["charts"]["you"], facts["charts"]["partner"],
                      facts["side"])
    helps = (
        "If a relative asks for Papasamyam, show the table, and say which "
        "count it uses."
    )
    if not papa["met"]:
        helps = (
            "If a relative asks for Papasamyam, show the table, and look at "
            "the whole chapter together, never at this one line."
        )
    return section(
        "papasamyam", "Papasamyam: four planets in both charts",
        [*PAPA_PARAGRAPHS, papa_result(papa), PAPA_LIMITS],
        table={"head": ["Counted", f"{who['you']['Of']} chart",
                        f"{who['partner']['Of']} chart"],
               "rows": papa["rows"]},
        rewrite=False,
        found=[
            f"The sum is {papa['first']} in {who['you']['of']} chart and "
            f"{papa['second']} in {who['partner']['of']} chart.",
        ],
        when=["These places belong to the birth charts and never change."],
        helps=[helps],
        facts=["Papasamyam as counted today in Kerala and Tamil Nadu: a "
               "custom without a verse that we know"],
    )


# --- Dasa Sandhi -------------------------------------------------------------

def months_apart(days: int) -> str:
    """Takes days. Gives "3 months", "1 month", "less than a month" or, from
    two years on, "about 6 years"."""
    months = round(days / DAYS_IN_MONTH)
    if months >= 24:
        return f"about {round(months / 12)} years"
    if days < DAYS_IN_MONTH:
        return "less than a month"
    return "1 month" if months == 1 else f"{months} months"


def sandhi_facts(first: Chart, second: Chart, now: datetime) -> dict:
    """Takes two charts and the time. Gives every change of mahadasha of the
    coming years, for the table, and the two that lie closest together.

    "level" is "near" (within six months), "wide" (within a year), "clear" or
    "none" (one of the two has no change in that time).
    """
    end = now + timedelta(days=SANDHI_YEARS * 365.25)
    lists = []
    for chart in (first, second):
        lists.append([
            f"{lords[1]}, from {day_text(chart, day)}"
            for day, lords in maha_changes(chart, now, end)
        ])
    longest = max(len(texts) for texts in lists)
    rows = []
    for place in range(longest):
        rows.append([str(place + 1)] + [
            texts[place] if place < len(texts) else "" for texts in lists
        ])
    seam = nearest_seam(first, second, now)
    level = "none"
    if seam:
        level = "clear"
        if seam.days <= NEAR_DAYS:
            level = "near"
        elif seam.days <= WIDE_DAYS:
            level = "wide"
    days = ()
    if seam:
        days = (day_text(first, seam.first), day_text(second, seam.second))
    return {"rows": rows, "seam": seam, "level": level, "days": days}


def seam_text(seam: Seam, days: tuple, own: str, other: str) -> str:
    """Takes the closest changes, their two days and whose they are ("your",
    "the bride's"). Says when they are and how far apart."""
    return (
        f"The two closest changes are {months_apart(seam.days)} apart: "
        f"{own} mahadasha of {with_the(seam.first_lords[1])} begins on "
        f"{days[0]}, and {other} mahadasha of "
        f"{with_the(seam.second_lords[1])} on {days[1]}."
    )


def sandhi_result(sandhi: dict) -> str:
    """Takes sandhi_facts. Says how the custom reads them."""
    return {
        "near": (
            "That is within six months, so a family that asks for this check "
            f"would speak of Dasa Sandhi. {NEAR_SHARE} of 100 random couples "
            "have it."
        ),
        "wide": (
            "That is more than six months and less than a year. The usual "
            "rule is met, the stricter one of many families in Kerala is not."
        ),
        "clear": (
            "That is more than a year, so both forms of the custom are met."
        ),
        "none": (
            f"One of the two charts has no change of mahadasha in the next "
            f"{SANDHI_YEARS} years, so there is no pair of changes to compare "
            "and the custom is met."
        ),
    }[sandhi["level"]]


SANDHI_PARAGRAPH = (
    "Sandhi means a seam, the place where one mahadasha ends and the next one "
    "begins. Such a change is read as a time of getting used to something "
    "new. Custom in Kerala and Tamil Nadu asks that the two of a couple do "
    "not both reach a seam within six months, in Kerala often within a year, "
    f"in the next {SANDHI_YEARS} years."
)
SANDHI_LIMITS = (
    "We know no old verse for this rule, and some teachers of our time do not "
    "use it. Two changes close together can also be read kindly: both start "
    "something new, and neither of them has to wait for the other."
)


def sandhi_section(facts: dict) -> dict:
    """Writes about the changes of mahadasha in both charts."""
    who = facts["who"]
    sandhi = sandhi_facts(facts["charts"]["you"], facts["charts"]["partner"],
                          facts["now"])
    paragraphs = [SANDHI_PARAGRAPH]
    when = ["No common date belongs to this check."]
    found = "There is no pair of changes to compare."
    if sandhi["seam"]:
        seam = sandhi["seam"]
        paragraphs.append(seam_text(
            seam, sandhi["days"], who["you"]["of"], who["partner"]["of"]
        ))
        found = (
            "The closest changes of the two mahadashas are "
            f"{months_apart(seam.days)} apart."
        )
        when = [
            f"{who['you']['Name']}: {with_the(seam.first_lords[1])} from "
            f"{sandhi['days'][0]}.",
            f"{who['partner']['Name']}: {with_the(seam.second_lords[1])} from "
            f"{sandhi['days'][1]}.",
        ]
    paragraphs += [sandhi_result(sandhi), SANDHI_LIMITS]
    helps = "Write the next change of each chart into one shared calendar."
    if sandhi["level"] == "near":
        year = sandhi["seam"].first.year
        helps = (
            f"Around {year}, leave room for both to get used to the new "
            "tone, and do not plan every other big change for the same months."
        )
    return section(
        "dasa-sandhi", "Dasa Sandhi: when the mahadashas change",
        paragraphs,
        table={"head": ["No.", f"{who['you']['Of']} mahadashas",
                        f"{who['partner']['Of']} mahadashas"],
               "rows": sandhi["rows"]},
        rewrite=False, found=[found], when=when, helps=[helps],
        facts=["Vimshottari dasha, counted from the Moon star of each chart",
               "The distance of six months or a year is a custom without a "
               "verse that we know"],
    )
