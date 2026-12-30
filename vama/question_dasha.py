"""Free question 1: what does my current dasha period mean for me?

The answer is built from fixed sentences and the facts of the chart. No AI.
"""

from datetime import datetime

from .chart import Chart
from .dasha import Period, exact_date
from .planet_rules import (
    DIGNITY_NAMES, areas_text, dignity, friendship, houses_ruled,
    houses_touched, join_words, ruling_text, start_with_the, with_the,
)
from .spouse_timing import NODES, ordinal

# What a sign dignity means, for the end of "Jupiter is in Leo, ...".
DIGNITY_MEANINGS = {
    "exalted": "its sign of exaltation, where it tends to give its best",
    "moolatrikona": "its moolatrikona sign, where it is strong and steady",
    "own": "its own sign, where it is at home",
    "friend": "a friend's sign, where it usually works with ease",
    "neutral": "a neutral sign, where it is neither helped nor held back",
    "enemy": "an enemy's sign, so its areas may take some extra effort",
    "debilitated": "its sign of debilitation, so its areas may ask for more "
                   "patience and care",
}

FRIENDSHIP_WORDS = {
    "friend": "friendly",
    "neutral": "neutral",
    "enemy": "unfriendly",
}


def period_row(chart: Chart, period: Period) -> dict:
    """Takes a dasha period. Gives its planet and its dates as texts."""
    zone = chart.local_time.tzinfo
    start = exact_date(period.start, zone)
    # The first period began before birth, so its real start is not known here.
    if period.start <= chart.utc_time:
        start = "birth"
    return {
        "lord": period.lord,
        "start": start,
        "end": exact_date(period.end, zone),
    }


def next_antardasha(chart: Chart, running: Period) -> dict | None:
    """Takes the running antardasha. Gives the one after it, or None."""
    found_running = False
    for maha in chart.dasha.mahadashas:
        for antar in maha.antardashas:
            if found_running:
                row = period_row(chart, antar)
                row["mahadasha"] = maha.lord
                return row
            if antar is running:
                found_running = True
    return None


def acting_planet(chart: Chart, planet: str) -> str:
    """Takes a dasha lord. Gives the planet whose friendships are used.

    Rahu and Ketu are not in the friendship table, so the lord of the sign
    they sit in is used for them.
    """
    if planet in NODES:
        return chart.planets[planet].point.sign_lord
    return planet


def lord_sentences(chart: Chart, planet: str, time_words: str) -> list[str]:
    """Takes a dasha lord, and words such as "this long period".

    Gives two sentences: its houses with their life areas, and its strength.
    """
    placement = chart.planets[planet]
    sign = placement.point.sign

    if planet in NODES:
        sign_lord = placement.point.sign_lord
        lord_houses = houses_touched(chart, sign_lord)
        return [
            f"{planet} rules no house of its own and sits in your "
            f"{ordinal(placement.house)}, so {time_words} tends to bring up: "
            f"{areas_text([placement.house])}.",
            f"{planet} is read through {with_the(sign_lord)}, the lord of its "
            f"sign {sign}, which adds the areas {with_the(sign_lord)} rules "
            f"or sits in: {areas_text(lord_houses)}.",
        ]

    level = dignity(
        planet, placement.point.sign_index, placement.point.degree_in_sign
    )
    return [
        f"{start_with_the(planet)} {ruling_text(chart, planet)}, so "
        f"{time_words} tends to bring up: "
        f"{areas_text(houses_touched(chart, planet))}.",
        f"{start_with_the(planet)} is in {sign}, {DIGNITY_MEANINGS[level]}.",
    ]


def friendship_result(first_view: str, second_view: str) -> str:
    """Takes how two planets see each other. Gives what that tends to mean."""
    views = (first_view, second_view)
    if "friend" in views and "enemy" in views:
        return "so expect a mix of support and friction between their areas"
    if "friend" in views:
        return "so their areas tend to support each other"
    if "enemy" in views:
        return "so their areas may pull in different directions at times"
    return "so their areas mostly run side by side"


def relation(chart: Chart, maha: str, antar: str) -> dict:
    """Takes the two dasha lords. Gives a sentence and the facts behind it."""
    if maha == antar:
        sentence = (
            f"Both periods belong to {with_the(maha)}, so its areas tend to "
            "stand out more than usual until this antardasha ends."
        )
        return {"sentence": sentence, "facts": [f"Both periods: {maha}"]}

    maha_house = chart.planets[maha].house
    pair = f"{start_with_the(maha)} and {with_the(antar)}"
    antar_house = chart.planets[antar].house
    if maha_house == antar_house:
        place = (
            f"{pair} sit together in your {ordinal(maha_house)} "
            "house"
        )
    else:
        place = (
            f"{pair} sit in different houses "
            f"({ordinal(maha_house)} and {ordinal(antar_house)})"
        )

    facts = [place]
    maha_acting = acting_planet(chart, maha)
    antar_acting = acting_planet(chart, antar)
    for planet, acting in ((maha, maha_acting), (antar, antar_acting)):
        if planet != acting:
            facts.append(
                f"{planet} is not in the friendship table, so "
                f"{with_the(acting)}, the lord of its sign, is used"
            )

    if maha_acting == antar_acting:
        sentence = (
            f"{place}, and both act through {with_the(maha_acting)}, so their "
            "areas tend to support each other."
        )
        return {"sentence": sentence, "facts": facts}

    maha_view = friendship(maha_acting, antar_acting)
    antar_view = friendship(antar_acting, maha_acting)
    views = (
        f"{with_the(maha_acting)} is {FRIENDSHIP_WORDS[maha_view]} to "
        f"{with_the(antar_acting)} while {with_the(antar_acting)} is "
        f"{FRIENDSHIP_WORDS[antar_view]} to {with_the(maha_acting)}"
    )
    facts.append(f"Friendship table: {views}")
    result = friendship_result(maha_view, antar_view)
    sentence = f"{place}, and {views}, {result}."
    return {"sentence": sentence, "facts": facts}


def lord_facts(chart: Chart, role: str, planet: str) -> dict:
    """Takes a dasha lord. Gives the facts shown under "Why we say this"."""
    placement = chart.planets[planet]
    sign = placement.point.sign
    ruled = []
    for house in houses_ruled(chart, planet):
        ruled.append(ordinal(house))

    if planet in NODES:
        rules = "no house"
        sign_text = f"{sign}, dignity not rated because schools disagree"
    else:
        rules = join_words(ruled)
        level = dignity(
            planet, placement.point.sign_index, placement.point.degree_in_sign
        )
        sign_text = f"{sign}, {DIGNITY_NAMES[level]}"
    return {
        "role": role,
        "planet": planet,
        "rules": rules,
        "sits_in": ordinal(placement.house),
        "sign": sign_text,
    }


def answer_dasha(chart: Chart, now: datetime) -> dict | None:
    """Takes a chart and the current time. Gives the whole answer.

    Gives None if no period is running, which needs a birth 120 years ago.
    """
    running = chart.dasha.at(now)
    if running is None:
        return None
    maha, antar = running
    maha_row = period_row(chart, maha)
    antar_row = period_row(chart, antar)

    sentences = [
        f"You are in the {maha.lord} mahadasha until {maha_row['end']}, and "
        f"inside it the {antar.lord} antardasha until {antar_row['end']}."
    ]
    sentences.extend(lord_sentences(chart, maha.lord, "this long period"))
    if antar.lord != maha.lord:
        sentences.extend(
            lord_sentences(chart, antar.lord, "this shorter period")
        )
    link = relation(chart, maha.lord, antar.lord)
    sentences.append(link["sentence"])

    facts = [lord_facts(chart, "Mahadasha", maha.lord)]
    if antar.lord != maha.lord:
        facts.append(lord_facts(chart, "Antardasha", antar.lord))
    return {
        "maha": maha_row,
        "antar": antar_row,
        "next": next_antardasha(chart, antar),
        "sentences": sentences,
        "facts": facts,
        "relation_facts": link["facts"],
    }
