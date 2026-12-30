"""Sade Sati and Dhaiya in the twelve months of the Year Ahead Report.

Both are counted from the birth Moon: Sade Sati is Saturn in the sign before
the Moon sign, in it and in the sign after it (vama/sade_sati.py), and Dhaiya
is the custom of naming Saturn in the 4th and the 8th sign from it. The section
gives the dates, and says plainly when neither of them runs.
"""

from datetime import datetime

from .. import sky
from ..chart import Chart
from ..constants import SIGNS
from ..planet_rules import count_houses, join_words
from ..rashi_year import SATURN_NAMES
from ..sade_sati import find_cycles
from .base import section
from .book import sign_name
from .book_facts import day_text

SADE_SATI, DHAIYA = "Sade Sati", "Dhaiya"
# The free kundli calls the three phases rising, peak and setting.
PHASES = {12: "first (rising) phase", 1: "middle (peak) phase",
          2: "last (setting) phase", 4: "Saturn in the 4th sign",
          8: "Saturn in the 8th sign"}


def saturn_facts(chart: Chart, start: datetime, end: datetime) -> dict:
    """Takes a chart and the twelve months. Gives Saturn's stays in them, each
    with its name if it has one, and the dates of the Sade Sati that runs in
    them or comes next."""
    moon = chart.planets["Moon"].point.sign_index
    stays = []
    for stay in sky.stays("Saturn", start, end):
        place = count_houses(moon, stay.sign_index)
        name = SATURN_NAMES[place][0] if place in SATURN_NAMES else ""
        stays.append({
            "name": name, "phase": PHASES.get(place, ""),
            "sign": sign_name(SIGNS[stay.sign_index]),
            "from": day_text(chart, stay.start),
            "until": day_text(chart, stay.end),
            "from_start": stay.start == start, "to_end": stay.end == end,
        })
    cycle = None
    for found in find_cycles(chart, start):
        if found.end > start:
            cycle = found
            break
    dates = None
    if cycle:
        dates = {"start": day_text(chart, cycle.start),
                 "end": day_text(chart, cycle.end),
                 "runs": cycle.start < end}
    return {
        "moon_sign": sign_name(chart.planets["Moon"].point.sign),
        "stays": stays, "cycle": dates,
    }


def stay_line(stay: dict) -> str:
    """Takes a stay with a name. Says when it runs in these months."""
    if stay["from_start"] and stay["to_end"]:
        dates = "All twelve months"
    elif stay["from_start"]:
        dates = f"Until {stay['until']}"
    elif stay["to_end"]:
        dates = f"From {stay['from']}"
    else:
        dates = f"{stay['from']} to {stay['until']}"
    return f"{dates}: {stay['name']}, {stay['phase']}, in {stay['sign']}."


def answer_text(facts: dict) -> str:
    """Takes the facts. Says at once whether one of the two runs."""
    names = [stay["name"] for stay in facts["stays"]]
    found = [name for name in (SADE_SATI, DHAIYA) if name in names]
    if not found:
        return "Neither Sade Sati nor Dhaiya runs in your twelve months."
    if all(names):
        if len(found) == 1:
            return f"{found[0]} runs through all of your twelve months."
        return "Sade Sati and Dhaiya share your twelve months."
    return f"{join_words(found)} runs in a part of your twelve months."


def cycle_line(facts: dict) -> str:
    """Takes the facts. Gives the dates of the whole Sade Sati, or ""."""
    cycle = facts["cycle"]
    if not cycle:
        return ""
    if cycle["runs"]:
        return (f"This Sade Sati as a whole: {cycle['start']} to "
                f"{cycle['end']}.")
    return (f"Your next Sade Sati: {cycle['start']} to {cycle['end']}.")


def saturn_section(facts: dict) -> dict:
    """Takes the result of saturn_facts. Gives the section."""
    named = [stay for stay in facts["stays"] if stay["name"]]
    paragraphs = [
        answer_text(facts),
        "In Sade Sati Saturn passes the sign before your Moon sign, the Moon "
        "sign itself and the sign after it. That takes about seven and a "
        "half years and comes back about every 30 years. Dhaiya is the "
        "custom's name for Saturn in the 4th or the 8th sign from the Moon.",
    ]
    if named:
        paragraphs.append(
            "Such a time is read as one of duty, patience and slower "
            "results. At any time five of the twelve Moon signs are in one "
            "of the two, so it is an ordinary part of life."
        )
        helps = [
            "Choose one long task and give it the same hours every week. "
            "Steady work is what this time is said to reward.",
            "Nothing has to be bought or feared because of these dates.",
        ]
    else:
        paragraphs.append(
            "By custom Saturn asks nothing extra of you in these months."
        )
        helps = ["Take up one long task now, while Saturn leaves you room."]
    when = [stay_line(stay) for stay in named]
    if cycle_line(facts):
        when.append(cycle_line(facts))
    return section(
        "year-saturn", "Sade Sati and Dhaiya in your year", paragraphs,
        rewrite=False,
        found=[f"Your Moon sign is {facts['moon_sign']}. Both are counted "
               "from it."],
        when=when, helps=helps,
        # Other reports avoid this word; here it is the question itself.
        own_words=(SADE_SATI,),
        facts=["Saturn's sign changes from Swiss Ephemeris, in whole signs "
               "from the Moon"],
    )
