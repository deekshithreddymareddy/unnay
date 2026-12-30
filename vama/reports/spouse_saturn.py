"""Sade Sati and the months for marriage, as a section of the Marriage Timing
Report and for the free page /marriage-in-sade-sati.

Sade Sati is Saturn in the sign before the birth Moon, in it and in the sign
after it (vama/sade_sati.py). Some families wait until it is over before they
fix a wedding. Neither the four signals of this report nor our rules for
wedding dates ask for that, so nothing here changes a score. The section only
says which of the reader's months lie in it, and how they score.

The shares were counted in 16,000 random charts at four dates from 2026 to
2029 (tests/test_spouse_saturn.py counts again). The strongest six months lie
mostly in Sade Sati about as often as any month does, and where a chart has
months of both kinds, those inside it score higher nearly every second time.
"""

from datetime import datetime

from .. import ephemeris
from ..chart import Chart
from ..sade_sati import find_cycles, three_signs
from .base import section
from .book import sign_name
from .book_facts import day_text
from .timing_words import runs_in, span_text

SADE_SATI = "Sade Sati"
# Of 100 charts: most of the strongest six months lie in Sade Sati.
BEST_INSIDE = 25
# Of 100 months, so many lie in it for anybody.
MONTHS_INSIDE = 25
# Of 100 charts with months in it and outside it: the months in it score
# higher on average.
HIGHER_INSIDE = 47
# Two averages closer than this are called equal.
SAME = 0.1

NO_RULE = (
    "Neither the four signals of this report nor our rules for wedding dates "
    "ask you to wait until it is over."
)
COUNTED = (
    f"We counted it in 16,000 random charts. In {BEST_INSIDE} of 100 the "
    "strongest six months for marriage lie in Sade Sati, and about "
    f"{MONTHS_INSIDE} of 100 months lie in it anyway. So by this method it "
    "neither brings the strong months nor blocks them."
)


def months_inside(chart: Chart, months: list) -> list[bool]:
    """Takes a chart and months. Says for each month whether Saturn is in one
    of the three signs around the birth Moon in the middle of it."""
    signs = three_signs(chart)
    found = []
    for month in months:
        day = ephemeris.julian_day(month.middle)
        longitude = ephemeris.sidereal_longitude(day, "Saturn")
        found.append(int(longitude // 30) in signs)
    return found


def average(values: list[float]) -> float | None:
    """Gives the average with one decimal place, or None for no values."""
    return round(sum(values) / len(values), 1) if values else None


def saturn_facts(chart: Chart, timing, now: datetime) -> dict:
    """Takes a chart, the timing of the report and the time. Gives the Sade
    Sati that runs or comes next, and how the months in it score."""
    months = [item.month for item in timing.months]
    flags = months_inside(chart, months)
    best = timing.best
    inside = [month for month, flag in zip(months, flags) if flag]
    cycle = None
    for found in find_cycles(chart, now):
        if found.end > now:
            cycle = {
                "start": day_text(chart, found.start),
                "end": day_text(chart, found.end),
                "runs": found.start <= now,
            }
            break
    return {
        "moon_sign": sign_name(chart.planets["Moon"].point.sign),
        "cycle": cycle, "months": len(months), "inside": len(inside),
        "best_length": best.length,
        "best_inside": sum(flags[best.first:best.first + best.length]),
        "average_inside": average([
            item.score for item, flag in zip(timing.months, flags) if flag
        ]),
        "average_outside": average([
            item.score for item, flag in zip(timing.months, flags) if not flag
        ]),
        "runs": [span_text(run[0], run[-1]) for run in runs_in(inside)],
    }


def best_text(facts: dict) -> str:
    """Says how the strongest six months lie to Sade Sati."""
    inside, length = facts["best_inside"], facts["best_length"]
    if inside == length:
        return "Your strongest six months for marriage lie in it."
    if inside * 2 > length:
        return "Your strongest six months for marriage lie mostly in it."
    if inside:
        return ("Your strongest six months for marriage lie at least half "
                "outside it.")
    return "Your strongest six months for marriage lie outside it."


def compare_text(facts: dict) -> str:
    """Compares the reader's months in Sade Sati with the others, or gives ""
    if there is only one kind."""
    inside, outside = facts["average_inside"], facts["average_outside"]
    if inside is None or outside is None:
        return ""
    number = facts["inside"]
    others = facts["months"] - number
    mine = "one month in it averages"
    if number > 1:
        mine = f"{number} months in it average"
    rest = f"{others} months" if others > 1 else "month"
    start = (f"Your {mine} {inside} of 10 points, and your other {rest} "
             f"{outside}.")
    if abs(inside - outside) < SAME:
        return f"{start} That is the same."
    return (f"{start} The four signals make this difference, and Sade Sati "
            "is not one of them.")


def cycle_text(facts: dict) -> str:
    """Says when Sade Sati runs, or comes next, or gives ""."""
    cycle = facts["cycle"]
    if cycle is None:
        return ""
    if cycle["runs"]:
        return f"Your Sade Sati runs until {cycle['end']}."
    return (f"Your next Sade Sati begins on {cycle['start']} and ends on "
            f"{cycle['end']}.")


def answer_text(facts: dict) -> str:
    """Gives the answer to "can I marry during Sade Sati?" for this chart."""
    if not facts["inside"]:
        return ("Sade Sati does not touch the seven years of this report, so "
                "it takes no part in your choice of a date.")
    return f"Yes, you can marry during Sade Sati. {best_text(facts)}"


def saturn_section(facts: dict) -> dict:
    """Takes the result of saturn_facts. Gives the section."""
    paragraphs = [
        answer_text(facts),
        "Sade Sati is Saturn in the sign before your Moon sign, in it and in "
        "the sign after it, about seven and a half years in all. Some "
        f"families wait for its end before they fix a wedding. {NO_RULE}",
        COUNTED,
    ]
    if compare_text(facts):
        paragraphs.append(compare_text(facts))
    when = [cycle_text(facts)] if facts["cycle"] else []
    if facts["runs"]:
        when.append(f"Your months in it: {', '.join(facts['runs'])}.")
    return section(
        "sade-sati-marriage", "Sade Sati and your months for marriage",
        paragraphs,
        ["Saturn's sign in the middle of each month, in whole signs from the "
         "Moon"],
        rewrite=False,
        found=[f"Your Moon sign is {facts['moon_sign']}. Sade Sati is counted "
               "from it."],
        when=when,
        helps=["If someone at home worries about Sade Sati, show them this "
               "page and the reasons behind your window."],
        # Other reports avoid this word; here it is the question itself.
        own_words=(SADE_SATI,),
    )
