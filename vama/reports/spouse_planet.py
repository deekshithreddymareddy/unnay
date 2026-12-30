"""The Darakaraka, the planet of the spouse, as a chapter of the Marriage
Timing Report and for the free page /future-spouse.

The Jaimini school ranks the seven planets by how far each has gone through
its sign. The last of them stands for the spouse (Jaimini Sutras 1.1, "tasya
darash cha"; Brihat Parashara Hora Shastra 32.13-17). The rule is in
vama/karakas.py. The books give the planet its name only. What each planet
may say about a partner is written here in our own words, a modern reading.

It adds no points to the months of the report, which follow Parashara.
"""

from ..chart import Chart
from ..chart_rules import (
    LIFE_AREAS, lord_of_house, planets_in_house, sign_of_planet,
)
from ..constants import RASHIS, SIGNS
from ..karakas import find_darakaraka
from ..navamsa import navamsa_sign_index
from ..planet_rules import join_words
from ..spouse_timing import ordinal
from ..zodiac import format_degree
from .base import section, start_with_the, with_the

# What each planet may say about a partner as the Darakaraka: (the nature,
# what does the two of you good). Never looks, income, religion or gender.
SPOUSE_PLANETS = {
    "Sun": (
        "someone with self-respect, who likes to lead and stands by a given "
        "word",
        "Say thank you in front of others, and leave each other a field in "
        "which one of you decides.",
    ),
    "Moon": (
        "someone caring, whose mood you can often read in the face",
        "Ask how the day was before you talk about plans.",
    ),
    "Mars": (
        "someone active and direct, who would rather act than wait",
        "Say plainly what you mean, and let a quick word pass as quickly as "
        "it came.",
    ),
    "Mercury": (
        "someone witty and curious, who likes to talk things over",
        "Keep talking. A short message in the middle of a busy day counts "
        "for a lot.",
    ),
    "Jupiter": (
        "someone fair and encouraging, who likes to learn or to teach",
        "Learn something together, and ask for each other's advice.",
    ),
    "Venus": (
        "someone affectionate, with a sense for beauty and comfort",
        "Make time for the pleasant things, such as music, good food or an "
        "evening out.",
    ),
    "Saturn": (
        "someone serious and dependable, who shows love through deeds more "
        "than through words",
        "Give trust time to grow, and notice what is done, not only what is "
        "said.",
    ),
}

PLACES = ("1st, the Atmakaraka", "2nd", "3rd", "4th", "5th", "6th",
          "7th, the Darakaraka")


def spouse_planet_facts(chart: Chart) -> dict:
    """Takes a chart. Gives its Darakaraka, where it stands, and how it is
    tied to the 7th house."""
    found = find_darakaraka(chart)
    planet = found.planet
    longitude = chart.planets[planet].point.longitude
    rows = []
    for number, row in enumerate(found.ranking):
        rows.append({
            "planet": row.planet, "place": PLACES[number],
            "degree": format_degree(row.degree)[:6],
            "sign": SIGNS[sign_of_planet(chart, row.planet)],
        })
    return {
        "planet": planet, "planets": list(found.planets),
        "degree": format_degree(found.ranking[-1].degree)[:6],
        "sign": sign_of_planet(chart, planet),
        "house": chart.planets[planet].house,
        "d9_sign": navamsa_sign_index(longitude),
        "rules_seventh": lord_of_house(chart, 7) == planet,
        "in_seventh": planet in planets_in_house(chart, 7),
        "rahu_would_win": found.rahu_would_win,
        "moon_is_close": found.moon_is_close,
        "rows": rows,
    }


def ties_text(facts: dict) -> str:
    """Says if the planet of the spouse is tied to the 7th house as well."""
    name = start_with_the(facts["planet"])
    if facts["rules_seventh"] and facts["in_seventh"]:
        return (
            f"{name} also rules your 7th house and sits in it. Two schools "
            "point to the same planet, so this voice counts more."
        )
    if facts["rules_seventh"]:
        return (
            f"{name} is also the lord of your 7th house. Two schools point to "
            "the same planet, so this voice counts more."
        )
    if facts["in_seventh"]:
        return (
            f"{name} also sits in your 7th house, so both schools give it a "
            "say in marriage."
        )
    if facts["planet"] == "Venus":
        return (
            "Venus is the planet of love in every chart, so here both "
            "schools listen to the same planet."
        )
    return (
        f"{name} neither rules your 7th house nor sits in it, so the two "
        "schools give you two different voices. That is common."
    )


def nature_text(facts: dict) -> str:
    """Gives "The Moon as Darakaraka points to someone caring, ..."."""
    parts = []
    for planet in facts["planets"]:
        nature, _ = SPOUSE_PLANETS[planet]
        parts.append(
            f"{start_with_the(planet)} as Darakaraka points to {nature}."
        )
    return " ".join(parts)


def notes(facts: dict) -> list[str]:
    """Gives what the reader has to know about how sure the result is."""
    found = []
    if len(facts["planets"]) > 1:
        found.append(
            f"{join_words(facts['planets'])} stand at the same degree, "
            "minute and second. This is very rare, and they share the place."
        )
    if facts["moon_is_close"]:
        found.append(
            "The Moon moves quickly, and here it is close to the point where "
            "another planet would take this place. A birth time that is half "
            "an hour off could change this result."
        )
    if facts["rahu_would_win"]:
        found.append(
            "Some schools also count Rahu. They would name Rahu here, which "
            "they read as a partner from another background or with other "
            "ideas."
        )
    return found


def spouse_planet_section(facts: dict, dashas: list[dict]) -> dict:
    """Takes the facts of spouse_planet_facts and the dasha rows of the
    report. Gives the section on the Darakaraka."""
    planet = facts["planet"]
    name = with_the(planet)
    house = facts["house"]
    paragraphs = [
        "The Jaimini school has a planet for the spouse that changes from "
        "chart to chart. It ranks the seven planets by how far each has gone "
        "through its sign. The last one is called the Darakaraka, the one "
        "that stands for the spouse.",
        nature_text(facts),
        f"It sits in your {ordinal(house)} house, the house of "
        f"{LIFE_AREAS[house]}. In a modern reading, this is a side of life "
        "that the two of you may share.",
        ties_text(facts),
        *notes(facts),
        "It is one voice among several and adds no points to your months. "
        "Where it agrees with the sketch before this section, give that "
        "trait more weight.",
    ]
    when = []
    for row in dashas:
        if row["lords"][1] == planet:
            when.append(
                f"{start_with_the(planet)}, your Darakaraka, runs its "
                f"antardasha: {row['dates']}."
            )
    rows = []
    for row in facts["rows"]:
        rows.append([row["place"], row["planet"], row["degree"], row["sign"]])
    helps = [SPOUSE_PLANETS[one][1] for one in facts["planets"]]
    return section(
        "darakaraka", f"Your Darakaraka: {join_words(facts['planets'])}",
        paragraphs,
        ["Method: seven planets, Jaimini Sutras 1.1"],
        rewrite=False,  # the exact degrees would give away the birth date
        table={
            "head": ["Place", "Planet", "Gone through its sign", "Sign"],
            "rows": rows,
        },
        found=[
            f"Your Darakaraka is {name}, at {facts['degree']} of "
            f"{RASHIS[facts['sign']]} ({SIGNS[facts['sign']]}).",
        ],
        when=when, helps=helps,
    )
