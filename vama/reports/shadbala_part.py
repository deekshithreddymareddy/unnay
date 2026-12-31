"""The Shadbala section: the classical six-fold strength of each planet.

It stands next to the strength table of our own points in every report with a
planets chapter. vama/shadbala.py does the count. Most planets of most charts
have what the books ask for, so the section also says how each one compares
with the same planet in other births.
"""

from bisect import bisect_right

from ..chart import Chart
from ..planet_rules import join_words, start_with_the, with_the
from ..shadbala import shadbala
from ..spouse_timing import ordinal
from .base import section

# How the share of each planet (what it has, divided by what it needs) spreads
# over 8,000 random births from 1950 to 2009 in ten Indian cities: one tenth of
# the births lies below the first number, two tenths below the second.
TENTHS = {
    "Sun": (0.79, 0.88, 0.95, 1.02, 1.08, 1.15, 1.21, 1.29, 1.40),
    "Moon": (1.00, 1.07, 1.12, 1.16, 1.21, 1.25, 1.30, 1.37, 1.45),
    "Mars": (1.02, 1.09, 1.15, 1.21, 1.26, 1.31, 1.37, 1.44, 1.55),
    "Mercury": (0.85, 0.91, 0.96, 1.00, 1.04, 1.08, 1.13, 1.19, 1.26),
    "Jupiter": (0.88, 0.96, 1.01, 1.07, 1.11, 1.16, 1.20, 1.26, 1.34),
    "Venus": (0.96, 1.04, 1.10, 1.16, 1.20, 1.25, 1.31, 1.37, 1.47),
    "Saturn": (0.91, 1.01, 1.08, 1.14, 1.20, 1.26, 1.32, 1.40, 1.51),
}

# Between these two numbers of virupas lies the middle of the same births: a
# fifth of them is below the first and a fifth above the second.
USUAL = {
    "Sun": {
        "place": (148, 216),
        "direction": (12, 48),
        "time": (94, 207),
        "aspects": (-10, 9),
    },
    "Moon": {
        "place": (144, 222),
        "direction": (12, 47),
        "time": (136, 223),
        "aspects": (-18, 4),
    },
    "Mars": {
        "place": (149, 219),
        "direction": (12, 48),
        "time": (78, 165),
        "movement": (10, 42),
        "aspects": (-9, 11),
    },
    "Mercury": {
        "place": (150, 222),
        "direction": (12, 48),
        "time": (134, 207),
        "movement": (10, 45),
        "aspects": (-11, 9),
    },
    "Jupiter": {
        "place": (145, 217),
        "direction": (12, 48),
        "time": (134, 205),
        "movement": (11, 47),
        "aspects": (-25, -0),
    },
    "Venus": {
        "place": (148, 216),
        "direction": (12, 48),
        "time": (84, 158),
        "movement": (9, 40),
        "aspects": (-12, 8),
    },
    "Saturn": {
        "place": (136, 207),
        "direction": (12, 48),
        "time": (82, 160),
        "movement": (12, 47),
        "aspects": (-11, 12),
    },
}

PART_WORDS = {
    "place": "the signs it stands in",
    "direction": "the side of the sky it stands on",
    "time": "your hour and day of birth",
    "movement": "its own movement in the sky",
    "aspects": "the aspects of the other planets",
}
NUMBER_WORDS = ("None", "One", "Two", "Three", "Four", "Five", "Six")
HIGH, LOW = 7, 2  # tenths of the births that lie below


def shadbala_facts(chart: Chart) -> list[dict]:
    """One row for each planet, the strongest first. Empty where the Sun did
    not rise or set around the birth."""
    found = shadbala(chart)
    if found is None:
        return []
    rows = []
    for name, strength in found.items():
        more, less = [], []
        for part, (low, high) in USUAL[name].items():
            if strength.parts[part] > high:
                more.append(part)
            elif strength.parts[part] < low:
                less.append(part)
        rows.append({
            "name": name,
            "rupas": round(strength.rupas, 1), "needed": strength.needed,
            "percent": round(strength.share * 100),
            # Two planets can show the same percent: this one ranks them.
            "share": strength.share,
            "tenths": bisect_right(TENTHS[name], strength.share),
            "more": more, "less": less,
        })
    rows.sort(key=lambda row: row["share"], reverse=True)
    return rows


def enough(row: dict) -> bool:
    return row["percent"] >= 100


def compared(row: dict) -> str:
    """How the planet compares with itself in other births."""
    tenths = row["tenths"]
    if tenths == 0:
        return "among the lowest 10%"
    if tenths == 9:
        return "among the highest 10%"
    return f"higher than {tenths}0%"


def reasons_text(row: dict) -> str:
    """Why this planet has more or less than usual."""
    name = start_with_the(row["name"])
    more = join_words([PART_WORDS[part] for part in row["more"]])
    less = join_words([PART_WORDS[part] for part in row["less"]])
    if more and less:
        return (
            f"{name} gets more than usual from {more}, and less than usual "
            f"from {less}."
        )
    if more:
        return f"{name} gets more than usual from {more}."
    if less:
        return f"{name} gets less than usual from {less}."
    return f"In each of the parts, {with_the(row['name'])} is close to usual."


def both_tables_text(facts: dict) -> str:
    """Compares the points of this site with Shadbala, for the planets of the
    topic."""
    rows = {row["name"]: row for row in facts["shadbala"]}
    high, low, apart, own = [], [], [], []
    for planet in facts["planets"]:
        row = rows.get(planet["name"])
        if row is None:
            continue
        own.append(row)
        name = with_the(planet["name"])
        level = planet["condition"]
        if level == "strong" and row["tenths"] >= HIGH:
            high.append(name)
        elif level == "weak" and row["tenths"] <= LOW:
            low.append(name)
        elif (level == "strong" and row["tenths"] <= LOW) or (
            level == "weak" and row["tenths"] >= HIGH
        ):
            apart.append(name)
    texts = []
    if high:
        texts.append(
            f"Both counts put {join_words(high)} high, so that is the surest "
            "support in this report."
        )
    if low:
        texts.append(
            f"Both counts put {join_words(low)} low, so give those matters "
            "more time and practice."
        )
    if apart:
        texts.append(
            f"The two counts disagree about {join_words(apart)}. Read "
            f"{'it' if len(apart) == 1 else 'them'} as ordinary: neither a "
            "special help nor a special burden."
        )
    if not texts and own:
        most = max(row["tenths"] for row in own)
        best = [row for row in own if row["tenths"] == most]
        names = join_words([with_the(row["name"]) for row in best])
        texts.append(
            "The two counts do not contradict each other about the planets of "
            f"this report. {names[0].upper()}{names[1:]} "
            f"{'does' if len(best) == 1 else 'do'} best of them "
            f"against other births: {compared(best[0])}."
        )
    return " ".join(texts)


def shadbala_section(facts: dict) -> dict | None:
    """The section, or None without rows."""
    rows = facts["shadbala"]
    if not rows:
        return None
    reach = [row for row in rows if enough(row)]
    if len(reach) == len(rows):
        count = "All seven of your planets reach what the books ask for."
    else:
        verb = "reaches" if len(reach) < 2 else "reach"
        count = (
            f"{NUMBER_WORDS[len(reach)]} of your seven planets {verb} what "
            "the books ask for."
        )
    top, last = rows[0], rows[-1]
    by_name = {row["name"]: row for row in rows}
    first = next(
        (by_name[planet["name"]] for planet in facts["planets"]
         if planet["name"] in by_name), top,
    )
    topic = facts["topic"]
    lord = ""
    if not topic.by_points:
        lord = f", the lord of your {ordinal(topic.main_house)} house"
    return section(
        "shadbala", "Shadbala: the classical count of strength",
        [
            "Shadbala means six-fold strength. It adds up the planet's place, "
            "direction, time, movement, nature and the aspects on it, and "
            "the old books name an amount that each planet should reach. The "
            "unit is the rupa. The strength table in this report is our short "
            "count, which you can check by hand. This is the long one.",
            f"For your {topic.name}, look first at "
            f"{with_the(first['name'])}{lord}: {first['rupas']} rupas, where "
            f"{first['needed']:g} are asked for. {reasons_text(first)}",
            both_tables_text(facts),
            "In most charts five or six planets reach their amount, so "
            "\"Compared with other births\" tells you more: it sets each "
            "planet beside the same planet in other charts.",
        ],
        found=[
            f"{count} {start_with_the(top['name'])} stands highest, with "
            f"{top['percent']}% of its amount, and {with_the(last['name'])} "
            f"lowest, with {last['percent']}%.",
        ],
        table={
            "head": ["Planet", "Has", "Needs", "Compared with other births"],
            "rows": [
                [row["name"], f"{row['rupas']} ({row['percent']}%)",
                 f"{row['needed']:g}", compared(row)]
                for row in rows
            ],
        },
        facts=[
            "Shadbala as in Brihat Parashara Hora Shastra, chapter 27, "
            "counted the way of B. V. Raman, without the war of planets",
            "Compared with 8,000 random births from 1950 to 2009 in India",
        ],
        proof="How we got this",
        rewrite=False,
    )
