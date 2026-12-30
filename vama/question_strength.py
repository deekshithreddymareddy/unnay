"""Free question 2: which is my strongest planet?

Each of the seven planets, Sun to Saturn, gets points from a fixed table. The
page shows the same table, so anyone can check the result by hand. No AI.
"""

from .chart import Chart
from .constants import SIGN_LORDS, SIGNS
from .navamsa import navamsa_sign_index
from .planet_rules import (
    DIGNITY_NAMES, areas_text, dignity, houses_touched, is_combust,
    is_debilitated, is_exalted, join_words, points_word, ruling_text,
    start_with_the,
)
from .spouse_timing import ordinal

SCORED_PLANETS = (
    "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn",
)

DIGNITY_POINTS = {
    "exalted": 5,
    "moolatrikona": 4,
    "own": 4,
    "friend": 2,
    "neutral": 0,
    "enemy": -2,
    "debilitated": -5,
}

# The 1st house is both a kendra and a trikona. It counts once.
HOUSE_POINTS = {
    1: 3, 4: 3, 7: 3, 10: 3,
    5: 3, 9: 3,
    11: 2,
    2: 1, 3: 1,
    6: -2, 8: -2, 12: -2,
}

DIRECTION_HOUSE = {
    "Sun": 10, "Mars": 10,
    "Jupiter": 1, "Mercury": 1,
    "Moon": 4, "Venus": 4,
    "Saturn": 7,
}
DIRECTION_POINTS = 2

SAME_SIGN_IN_D9_POINTS = 3
STRONG_IN_D9_POINTS = 2
DEBILITATED_IN_D9_POINTS = -2
COMBUST_POINTS = -3

# The same rules in words, for the page.
POINT_RULES = (
    {"rule": "Sign in D1", "points": (
        "exalted +5, moolatrikona +4, own sign +4, friend's sign +2, "
        "neutral 0, enemy's sign -2, debilitated -5. The Moon is exalted in "
        "Taurus up to 3° and moolatrikona after that. Mercury in Virgo is "
        "exalted up to 15°, moolatrikona up to 20°, then in its own sign"
    )},
    {"rule": "House from lagna", "points": (
        "1, 4, 7, 10 (kendra) +3; 5, 9 (trikona) +3; 11th +2; 2nd or 3rd +1; "
        "6, 8, 12 (dusthana) -2"
    )},
    {"rule": "Direction", "points": (
        "+2 for Sun or Mars in the 10th, Jupiter or Mercury in the 1st, Moon "
        "or Venus in the 4th, Saturn in the 7th"
    )},
    {"rule": "Sign in D9", "points": (
        "same sign as D1 (vargottama) +3; exalted or own sign +2; debilitated "
        "-2. If two of these fit, both count"
    )},
    {"rule": "Combust", "points": (
        "-3 when too close to the Sun: Moon 12°, Mars 17°, Mercury 14° (12° "
        "retrograde), Jupiter 11°, Venus 10° (8° retrograde), Saturn 15°"
    )},
)

# What each planet stands for, and how its strength often shows.
PLANET_MEANINGS = {
    "Sun": ("confidence, purpose and leadership",
            "a clear sense of direction and ease with responsibility"),
    "Moon": ("feelings, care and the mind",
             "understanding people and adapting to them"),
    "Mars": ("energy, courage and action",
             "starting things and seeing hard tasks through"),
    "Mercury": ("thinking, speech and trade",
                "quick learning and clear communication"),
    "Jupiter": ("learning, guidance and growth",
                "good judgement and a gift for teaching or advising"),
    "Venus": ("love, beauty and comfort",
              "charm, good taste and skill with people"),
    "Saturn": ("discipline, patience and long work",
               "steady effort that pays off with time"),
}


def signed(points: int) -> str:
    """Takes points. Gives "+3", "0" or "-2"."""
    if points > 0:
        return f"+{points}"
    return str(points)


def score_planet(chart: Chart, name: str) -> dict:
    """Takes a chart and a planet. Gives its total and the reason for each point.

    The sign and house are always listed. The other rules only when they apply.
    """
    planet = chart.planets[name]
    sign_index = planet.point.sign_index
    parts = []

    level = dignity(name, sign_index, planet.point.degree_in_sign)
    parts.append({
        "reason": f"{planet.point.sign}, {DIGNITY_NAMES[level]}",
        "points": DIGNITY_POINTS[level],
    })

    parts.append({
        "reason": f"{ordinal(planet.house)} house",
        "points": HOUSE_POINTS[planet.house],
    })

    if planet.house == DIRECTION_HOUSE[name]:
        parts.append({
            "reason": f"directional strength in the {ordinal(planet.house)}",
            "points": DIRECTION_POINTS,
        })

    d9_sign = navamsa_sign_index(planet.point.longitude)
    if d9_sign == sign_index:
        parts.append({
            "reason": "same sign in D9 (vargottama)",
            "points": SAME_SIGN_IN_D9_POINTS,
        })
    if is_exalted(name, d9_sign):
        parts.append({
            "reason": f"exalted in D9 ({SIGNS[d9_sign]})",
            "points": STRONG_IN_D9_POINTS,
        })
    elif SIGN_LORDS[d9_sign] == name:
        parts.append({
            "reason": f"own sign in D9 ({SIGNS[d9_sign]})",
            "points": STRONG_IN_D9_POINTS,
        })
    elif is_debilitated(name, d9_sign):
        parts.append({
            "reason": f"debilitated in D9 ({SIGNS[d9_sign]})",
            "points": DEBILITATED_IN_D9_POINTS,
        })

    if is_combust(planet, chart.planets["Sun"]):
        parts.append({
            "reason": "combust, close to the Sun",
            "points": COMBUST_POINTS,
        })

    total = 0
    for part in parts:
        total = total + part["points"]
        part["points_text"] = signed(part["points"])
    return {
        "name": name,
        "total": total,
        "total_text": signed(total),
        "parts": parts,
    }


def planets_with_total(scores: list[dict], total: int) -> list[str]:
    """Takes all scores and one total. Gives the planets that have it."""
    names = []
    for score in scores:
        if score["total"] == total:
            names.append(score["name"])
    return names


def place_in_ranking(title: str, scores: list[dict], total: int) -> dict:
    """Takes a title such as "Runner-up" and a total. Gives one result box."""
    names = planets_with_total(scores, total)
    if len(names) > 1:
        title = f"{title} (tied)"
    points_text = points_word(total)
    if total > 0:
        points_text = f"+{points_text}"
    return {
        "title": title,
        "planets": names,
        "names": join_words(names),
        "points_text": points_text,
    }


def explain_planet(chart: Chart, score: dict, is_tied: bool) -> list[str]:
    """Takes the score of a top planet. Gives four sentences about it."""
    name = score["name"]
    stands_for, shows_as = PLANET_MEANINGS[name]

    planet = start_with_the(name)
    opening = f"{planet} scores highest in your chart"
    if is_tied:
        opening = f"{planet} shares the highest score in your chart"

    gains = []
    for part in score["parts"]:
        if part["points"] > 0:
            gains.append(f"{part['reason']} ({part['points_text']})")

    sentences = [
        f"{opening}, with {points_word(score['total'])}.",
        f"It stands for {stands_for}, and its strength often shows as "
        f"{shows_as}.",
        f"{planet} {ruling_text(chart, name)}, so this strength tends to show "
        f"in: {areas_text(houses_touched(chart, name))}.",
    ]
    if gains:
        sentences.append(f"What lifts it: {'; '.join(gains)}.")
    return sentences


def answer_strength(chart: Chart) -> dict:
    """Takes a chart. Gives the ranking, all points and the explanation."""
    scores = []
    for name in SCORED_PLANETS:
        scores.append(score_planet(chart, name))
    # Highest first. Planets with equal totals keep the order Sun to Saturn.
    scores.sort(key=lambda score: score["total"], reverse=True)

    different_totals = []
    for score in scores:
        if score["total"] not in different_totals:
            different_totals.append(score["total"])

    highest = different_totals[0]
    lowest = different_totals[-1]
    ranking = [place_in_ranking("Strongest", scores, highest)]
    if len(different_totals) > 2:
        ranking.append(
            place_in_ranking("Runner-up", scores, different_totals[1])
        )
    if len(different_totals) > 1:
        ranking.append(place_in_ranking("Weakest", scores, lowest))

    top_planets = planets_with_total(scores, highest)
    is_tied = len(top_planets) > 1
    explanations = []
    for score in scores:
        if score["name"] in top_planets:
            explanations.append(explain_planet(chart, score, is_tied))

    return {
        "scores": scores,
        "ranking": ranking,
        "explanations": explanations,
        "rules": POINT_RULES,
    }
