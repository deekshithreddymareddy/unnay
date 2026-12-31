"""Two sections that say how far the dates of a report can be trusted.

support_section   the named stretches, looked at in seven ways
clock_section     the main answer again for a birth some minutes away

The seven questions are asked in vama/cross_check.py. Both parts change no
score and no date. A report takes part by giving book_facts() an Again: how to
work out its timing for another chart. No AI changes these sections.
"""

from collections.abc import Callable
from dataclasses import dataclass
from functools import cache

from ..chart import Chart, moved_chart
from ..constants import NAKSHATRAS, SIGNS
from ..cross_check import count_found, look_at
from ..planet_rules import join_words
from ..spouse_timing import Link, ordinal
from ..time_check import Stays, TimeCheck, check_birth_time
from ..topic_timing import Stretch, Timing
from .base import (
    NO_POINTS, section, sign_name, unscored_place, with_the,
)

SEVEN = 7
# Of 100 stretches of six months picked at random, in 2,000 random charts and
# the houses of eight reports: 11 have five or more of the seven, 48 have
# three or four and 41 fewer. The average is 2.9 (tests/test_support.py).
MANY, SOME = 5, 3
MANY_OF_100 = 11
MIDDLE_COUNT = "about three"

# The birth is moved by so many minutes.
MOVES = (-15, -5, 5, 15)
# Stretches whose averages differ by less count as close together.
CLOSE_POINTS = 1
NEAR_MONTHS = 2  # a stretch that begins so close to the first one is the same

ROW_NAMES = {
    "mahadasha": "Long period (mahadasha)",
    "antardasha": "Shorter period (antardasha)",
    "moon": "The house from your Moon",
    "division": "D9 chart",
    "jupiter": "Jupiter in the sky",
    "saturn": "Saturn in the sky",
    "points": "Points of Jupiter's sign",
}
NUMBER_WORDS = (
    "none", "one", "two", "three", "four", "five", "six", "all seven",
)


@dataclass(frozen=True)
class Again:
    """How a report works out its main answer for another chart."""

    timing: Callable[[Chart], Timing]
    # An answer beside the dates, such as "58% business", with the name of
    # its column. "" and None: the dates are the answer.
    head: str = ""
    answer: Callable[[Chart], str] | None = None


# --- Facts -----------------------------------------------------------------

def support_facts(
    chart: Chart, timing: Timing, roles: list[dict],
    links: dict[str, list[Link]], house: int, division: str,
) -> list[dict]:
    """Takes the named windows of a report. Gives each with its seven
    answers and their number, in the order of time."""
    rows = []
    for role in roles:
        first = role["stretch"].first
        months = [
            row.month
            for row in timing.months[first:first + role["stretch"].length]
        ]
        looks = look_at(chart, months, house, links, division)
        rows.append({
            "role": role, "looks": looks, "count": count_found(looks),
        })
    return rows


def points_behind(timing: Timing, other: Stretch) -> float:
    """Takes the stretch that comes first for a moved birth. Gives how many
    points its months are behind the strongest stretch at the given time."""
    first = other.start - timing.months[0].month
    months = timing.months[first:first + other.length]
    mean = sum(row.score for row in months) / len(months)
    return timing.best.average - mean


def edges_near(chart: Chart, check: TimeCheck, born) -> list[str]:
    """Says when the sign or the star of the Moon becomes another one within
    a quarter of an hour of the birth: both are named all over a report."""
    moon = chart.planets["Moon"].point
    lines = []
    for stays, here, names, count in (
        (check.moon_sign, moon.sign_index, SIGNS, 12),
        (check.star, moon.nakshatra_index, NAKSHATRAS, 27),
    ):
        what = "sign" if count == 12 else "star"
        for edge, step in ((stays.since, -1), (stays.until, 1)):
            if edge is None:
                continue
            minutes = abs(int((edge - born).total_seconds() // 60))
            if minutes >= MOVES[-1]:
                continue
            other = names[(here + step) % count]
            name = names[here]
            if what == "sign":
                name, other = sign_name(name), sign_name(other)
            side = "later" if step > 0 else "earlier"
            room = "1 minute"
            if minutes:
                room = f"more than {minutes_count(minutes)}"
            lines.append(
                f"Your Moon stood close to the edge of its {what}: for a "
                f"birth {room} {side} it would be in {other}, not in {name}."
            )
    return lines


def clock_facts(chart: Chart, timing: Timing, again: Again) -> dict:
    """Works out the main answer for a birth 5 and 15 minutes away."""
    rows = []
    for minutes in sorted((*MOVES, 0)):
        other, found = chart, timing
        if minutes:
            other = moved_chart(chart, minutes)
            found = again.timing(other)
        rows.append({
            "minutes": minutes,
            "lagna": other.lagna.point.sign,
            "moon": other.planets["Moon"].point.sign,
            "best": found.best,
            "behind": points_behind(timing, found.best),
            "distance": abs(found.best.start - timing.best.start),
            "answer": again.answer(other) if again.answer else "",
        })
    check = check_birth_time(chart)
    born = chart.local_time
    return {
        "rows": rows, "head": again.head,
        "moon": chart.planets["Moon"].point.sign,
        "edges": edges_near(chart, check, born),
        "lagna": sides_of(check.lagna, born),
        "navamsa_lagna": sides_of(check.navamsa_lagna, born),
        "dasha_days": check.dasha_days,
    }


def clock_later(
    chart: Chart, timing: Timing, again: Again
) -> Callable[[], dict]:
    """Gives clock_facts as a function that works them out once, when a
    section first asks. The kundli page reads nine reports for one line
    each and never shows them, and they took 4 of every 10 seconds there."""
    return cache(lambda: clock_facts(chart, timing, again))


def clock_of(facts: dict) -> dict | None:
    """Takes the facts of a report. Gives its clock_facts, or None if the
    report has no such sections."""
    later = facts["clock"]
    return later() if later else None


def sides_of(stays: Stays, born) -> tuple[int, int] | None:
    """Gives how many full minutes a part of the chart lasts before and after
    the birth, or None if no change was found on one side."""
    if stays.since is None or stays.until is None:
        return None
    before = int((born - stays.since).total_seconds() // 60)
    after = int((stays.until - born).total_seconds() // 60)
    return max(0, before), max(0, after)


# --- How many methods agree ------------------------------------------------

def strongest_of(rows: list[dict]) -> dict:
    """Gives the row of the strongest stretch."""
    return next(row for row in rows if row["role"]["role"] == "strongest")


def main_name(facts: dict) -> str:
    """Gives the report's own name of its best window: "strongest stretch"."""
    name = facts["topic"].names.strongest
    return name[0].lower() + name[1:]


def division_name(facts: dict) -> str:
    """Gives "D9" or "D10", the chart of the fourth question."""
    return facts["topic"].division or "D9"


def period_words(facts: dict, look, name: str) -> str:
    """Says why the lord of a period counts or does not."""
    lords = [with_the(planet) for planet in look.planets]
    if not lords:
        return f"No {name} runs in these months."
    word = f"The {name} of {join_words(lords)}"
    links = sorted(
        facts["links"][look.planets[0]], key=lambda link: -link.points
    )
    if look.found and links and len(look.planets) == 1:
        return f"{word}: this planet {links[0].text}."
    if look.found:
        return f"{word}: clearly tied to your {facts['topic'].name}."
    if any(facts["links"][planet] for planet in look.planets):
        return f"{word}: only a light tie to your {facts['topic'].name}."
    return f"{word}: {no_tie_words(facts, look.planets)}."


def no_tie_words(facts: dict, planets: tuple) -> str:
    """Takes the lords of a period, none of which has points for the topic.
    Says that they have no tie to it, or names the house of the topic in
    which one of them sits or which it rules (unscored_place).

    "No tie to your income" beside a chapter on the same planet in the house
    of savings would read as a contradiction.
    """
    for planet in planets:
        place = unscored_place(facts, planet)
        if place and len(planets) == 1:
            return f"this planet {place}, {NO_POINTS}"
        if place:
            return f"no points in this count, though {with_the(planet)} {place}"
    return f"no tie to your {facts['topic'].name}"


def reason(facts: dict, look) -> str:
    """Takes one of the seven answers. Gives it as a sentence."""
    house = ordinal(facts["topic"].main_house)
    names = join_words([with_the(planet) for planet in look.planets])
    if look.key in ("mahadasha", "antardasha"):
        return period_words(facts, look, look.key)
    if look.key == "moon":
        sign = sign_name(SIGNS[look.signs[0]])
        start = f"From your Moon the {house} house is {sign}"
        if look.found:
            verb = "is" if len(look.planets) == 1 else "are"
            return f"{start}, and {names} {verb} tied to it."
        if not look.planets:
            return f"{start}, and no dasha runs."
        return f"{start}, with no lasting tie to the running dasha lords."
    if look.key == "division":
        name = division_name(facts)
        if facts["topic"].division:
            if look.found:
                verb = "is" if len(look.planets) == 1 else "are"
                return f"In {name}, {names} {verb} tied to the {house} house."
            return (
                f"In {name}, the running dasha lords do not rule the {house} "
                "house or sit in it for most of these months."
            )
        if look.found:
            verb = "stands" if len(look.planets) == 1 else "stand"
            return f"In D9, {names} {verb} well."
        return "In D9, the running dasha lords do not all stand well."
    if look.key in ("jupiter", "saturn"):
        if look.found:
            return (
                f"{look.planets[0]} passes or aspects your {house} house or "
                "its lord in most of these months."
            )
        return (
            f"{look.planets[0]} reaches your {house} house or its lord in "
            "fewer than four of these six months."
        )
    parts = [
        f"{sign_name(SIGNS[sign])} with {points}"
        for sign, points in zip(look.signs, look.points)
    ]
    return f"Jupiter passes {join_words(parts)} points; 28 is the average."


def level_line(facts: dict, row: dict) -> str:
    """Says what the number of the strongest stretch means."""
    count = row["count"]
    dates = row["role"]["stretch"].dates
    start = f"Your {main_name(facts)}, {dates}, has {NUMBER_WORDS[count]}"
    if count < SEVEN:
        start = f"{start} of the seven"
    if count >= MANY:
        return (
            f"{start} on its side. That is a lot: of 100 stretches picked at "
            f"random, only about {MANY_OF_100} reach five or more. Different "
            "ways of reading point to the same months here."
        )
    if count >= SOME:
        return (
            f"{start} on its side. A stretch picked at random has "
            f"{MIDDLE_COUNT}. So the months stand out by their score, while "
            "the other ways of reading agree only in part."
        )
    return (
        f"{start} on its side, and a stretch picked at random has "
        f"{MIDDLE_COUNT}. It comes first by its score, but the other ways of "
        "reading do not say the same. Take these dates as a wide hint."
    )


def compare_lines(rows: list[dict]) -> list[str]:
    """Compares the other named stretches with the strongest one."""
    best = strongest_of(rows)
    lines = []
    for row in rows:
        kind = row["role"]["role"]
        name = row["role"]["name"][0].lower() + row["role"]["name"][1:]
        dates = row["role"]["stretch"].dates
        if kind == "another":
            if row["count"] > best["count"]:
                lines.append(
                    f"Your {name}, {dates}, has more on its side: "
                    f"{row['count']} of 7. By this count it is worth at "
                    "least as much as the first one, so keep both in mind."
                )
            elif row["count"] == best["count"]:
                lines.append(
                    f"Your {name}, {dates}, has the same number. By this "
                    "count the two are equal."
                )
        elif kind in ("quiet", "least") and row["count"] >= best["count"]:
            lines.append(
                f"Even your {name}, {dates}, has {row['count']} of 7. Your "
                "months differ less than their scores suggest."
            )
    return lines


def support_section(facts: dict) -> dict | None:
    """Shows each named stretch with the seven answers."""
    rows = facts["support"]
    if not rows:
        return None
    best = strongest_of(rows)
    found = [
        f"{row['role']['name']}, {row['role']['stretch'].dates}: "
        f"{row['count']} of 7."
        for row in rows
    ]
    names = dict(ROW_NAMES, division=f"{division_name(facts)} chart")
    table = []
    for place, key in enumerate(names):
        table.append([
            names[key],
            *("Yes" if row["looks"][place].found else "No" for row in rows),
        ])
    table.append(["In all", *(f"{row['count']} of 7" for row in rows)])
    return section(
        "when-support", "How many methods agree on these dates",
        [
            "A date is worth more when several ways of reading a chart point "
            "to it. Your stretches were found with one way of counting. Here "
            "each of them is asked seven questions: two about the dashas, one "
            "about the same house counted from your Moon, one about your "
            f"{division_name(facts)} chart, two about Jupiter and Saturn in "
            "the sky, and one about the old points of the signs.",
            level_line(facts, best),
            *compare_lines(rows),
            "This count changes no score and no date. Even seven of seven "
            "would show a tendency and no event.",
        ],
        table={
            "head": ["Question", *(
                row["role"]["label"] for row in rows
            )],
            "rows": table,
        },
        rewrite=False, found=found,
        facts=[reason(facts, look) for look in best["looks"]],
        proof=f"Your {main_name(facts)}, question by question",
        helps=[
            "If you can choose between two dates, take the one that more "
            "methods agree on.",
        ],
    )


# --- The birth time --------------------------------------------------------

def minutes_words(minutes: int) -> str:
    """Takes a move of the birth. Gives "15 minutes earlier"."""
    if not minutes:
        return "Your time"
    return f"{abs(minutes)} minutes {'later' if minutes > 0 else 'earlier'}"


def moved_words(rows: list[dict]) -> str:
    """Takes rows whose stretch moved. Says when and where it goes."""
    moves = {}
    for row in rows:
        moves.setdefault(row["best"].dates, []).append(row["minutes"])
    parts = []
    for dates, minutes in moves.items():
        words = join_words([minutes_words(one) for one in minutes])
        if len(minutes) == 2 and minutes[0] * minutes[1] > 0:
            side = "later" if minutes[0] > 0 else "earlier"
            words = f"5 or 15 minutes {side}"
        parts.append(f"{words} it would be {dates}")
    return join_words(parts)


def why_moved(facts: dict, rows: list[dict]) -> str:
    """Says why the stretch moves in these rows: another lagna, another Moon
    sign, or dasha dates that move while the best stretches are close."""
    clock = clock_of(facts)
    groups = {"lagna": [], "moon": [], "dates": []}
    for row in rows:
        if row["lagna"] != facts["lagna_sign"]:
            groups["lagna"].append(row)
        elif row["moon"] != clock["moon"]:
            groups["moon"].append(row)
        else:
            groups["dates"].append(row)
    parts = []
    for key, found in groups.items():
        if not found:
            continue
        text = why_group(clock, key, found)
        if len(found) == len(rows):
            if key != "lagna":
                text = f"The lagna stays the same. {text}"
            parts.append(text)
            continue
        minutes = join_words([minutes_words(row["minutes"]) for row in found])
        parts.append(f"For {minutes}: {text[0].lower()}{text[1:]}")
    return " ".join(parts)


def why_group(clock: dict, key: str, rows: list[dict]) -> str:
    """Takes rows that move for one reason. Gives this reason."""
    if key == "dates":
        far = max(abs(row["minutes"]) for row in rows)
        if max(row["behind"] for row in rows) < CLOSE_POINTS:
            days = clock["dasha_days"]
            return (
                "Your best stretches lie close together in their scores, and "
                f"ten minutes move every dasha date by about {days} "
                f"{'day' if days == 1 else 'days'}, so another one can come "
                "first."
            )
        days = round(clock["dasha_days"] * far / 10)
        return (
            f"Your highest months hang on one dasha date, and {far} minutes "
            f"move every dasha date by about {days} days."
        )
    signs = join_words(list(dict.fromkeys(
        sign_name(row[key]) for row in rows
    )))
    if key == "lagna":
        return (
            f"The reason is the lagna: it becomes {signs} then, and every "
            "house moves with it."
        )
    return (
        f"The reason is the Moon: it stands in {signs} then, and the places "
        "of Jupiter and Saturn in the sky are counted from it."
    )


def clock_lines(facts: dict) -> list[str]:
    """Says how the strongest stretch behaves when the birth is moved."""
    moved = [row for row in clock_of(facts)["rows"] if row["minutes"]]
    far = [row for row in moved if row["distance"] > NEAR_MONTHS]
    near = [row for row in far if abs(row["minutes"]) == 5]
    most = max(row["distance"] for row in moved)
    name = main_name(facts)
    if not most:
        return [
            f"Your {name} stays exactly the same each time. A clock that was "
            "wrong by a quarter of an hour would not change it.",
        ]
    if not far:
        word = "month" if most == 1 else "months"
        return [
            f"Your {name} moves by {most} {word} at most. A clock that was "
            "wrong by a quarter of an hour would not change the picture.",
        ]
    if not near:
        return [
            f"With five minutes your {name} holds. With a birth "
            f"{moved_words(far)}. {why_moved(facts, far)}",
        ]
    return [
        f"Your {name} depends on an exact time. With a birth "
        f"{moved_words(far)}. {why_moved(facts, far)}",
    ]


def lagna_line(facts: dict) -> str:
    """Says how long the lagna and the lagna of D9 last around the birth."""
    clock = clock_of(facts)
    lagna = clock["lagna"]
    text = ""
    if lagna:
        text = (
            f"Your lagna, {sign_name(facts['lagna_sign'])}, was rising from "
            f"{minutes_count(lagna[0])} before to {minutes_count(lagna[1])} "
            "after the time you gave."
        )
    d9 = clock["navamsa_lagna"]
    if d9:
        more = (
            "The lagna of D9 changes much faster: yours lasts from "
            f"{minutes_count(d9[0])} before to {minutes_count(d9[1])} after."
        )
        text = f"{text} {more}".strip()
    return text


def minutes_count(number: int) -> str:
    """Gives "1 minute", "12 minutes" or "less than a minute"."""
    if number == 0:
        return "less than a minute"
    return "1 minute" if number == 1 else f"{number} minutes"


def clock_section(facts: dict) -> dict | None:
    """Shows the main answer for a birth some minutes earlier or later."""
    clock = clock_of(facts)
    if not clock:
        return None
    head = ["Born", "Lagna", facts["topic"].names.strongest]
    if clock["head"]:
        head.append(clock["head"])
    rows = []
    for row in clock["rows"]:
        line = [
            minutes_words(row["minutes"]), sign_name(row["lagna"]),
            row["best"].dates,
        ]
        if clock["head"]:
            line.append(row["answer"])
        rows.append(line)
    paragraphs = [
        "Many birth times are rounded, or were read from a clock that was a "
        "little wrong. So we worked out the main answer of this report four "
        "more times, for a birth 5 and 15 minutes earlier and later.",
        *clock_lines(facts), *answer_lines(clock),
    ]
    line = lagna_line(facts)
    if line:
        paragraphs.append(line)
    paragraphs.extend(clock["edges"])
    days = clock["dasha_days"]
    word = "day" if days == 1 else "days"
    return section(
        "when-clock", "If your birth time is a few minutes off",
        paragraphs, table={"head": head, "rows": rows}, rewrite=False,
        facts=[f"Ten minutes move your dasha dates by about {days} {word}"],
        helps=[
            "If you can, compare the time you gave with a birth certificate "
            "or an old family note.",
        ],
    )


def answer_lines(clock: dict) -> list[str]:
    """Says how the answer beside the dates behaves, if there is one."""
    if not clock["head"]:
        return []
    answers = {row["answer"] for row in clock["rows"]}
    mine = next(
        row["answer"] for row in clock["rows"] if not row["minutes"]
    )
    if len(answers) == 1:
        return [f"{clock['head']}: {mine}, the same each time."]
    return [
        f"{clock['head']}: {mine} for the time you gave. The table "
        "shows how this changes.",
    ]


# --- Short answers ---------------------------------------------------------

def time_words(facts: dict) -> str:
    """Says how much a wrong birth time would change, to go on after "and"."""
    rows = clock_of(facts)["rows"]
    most = max(row["distance"] for row in rows)
    minutes = 15
    if most > NEAR_MONTHS:
        minutes = 5
        most = max(
            row["distance"] for row in rows if abs(row["minutes"]) <= minutes
        )
    if most > NEAR_MONTHS:
        return "it needs an exact birth time"
    start = f"a birth time {minutes} minutes off would"
    if not most:
        return f"{start} not change it"
    return f"{start} move it by {most} month{'s' if most > 1 else ''} at most"


def answer_sure(facts: dict) -> str:
    """Answers "How sure are these dates?" from the two sections above."""
    row = strongest_of(facts["support"])
    return (
        f"{row['count']} of 7 methods agree on {row['role']['stretch'].dates},"
        f" and {time_words(facts)}. The chapter on dates shows both checks."
    )


def support_point(facts: dict) -> str:
    """Gives one short line on how firm the strongest stretch is."""
    if not facts["support"] or not clock_of(facts):
        return ""
    count = strongest_of(facts["support"])["count"]
    return (
        f"Your {main_name(facts)}: {count} of 7 methods agree, and "
        f"{time_words(facts)}."
    )
