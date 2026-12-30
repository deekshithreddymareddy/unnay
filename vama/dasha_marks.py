"""What the old book looks at in the lord of a mahadasha.

Brihat Parashara Hora Shastra 47.5-7 judges a dasha by the sign and the house
of its lord and by the planets that share its sign. Some planets have houses
of their own that count as good (verses 21, 28, 39, 54 and 74).

Two points are choices of ours: only Jupiter and Venus count as benefic
company, because the Moon and Mercury change sides, and Rahu and Ketu get no
mark for their sign, because schools disagree on it.
"""

from .chart import Chart
from .chart_rules import planets_in_house
from .planet_rules import dignity, is_combust, start_with_the, with_the
from .spouse_timing import NODES, ordinal

GOOD_HOUSES = {
    1: "an angle and a trine", 4: "an angle", 5: "a trine", 7: "an angle",
    9: "a trine", 10: "an angle", 11: "the house of gains",
}
OWN_GOOD_HOUSES = {
    "Moon": (2,), "Mars": (2, 3), "Rahu": (3,), "Saturn": (3,),
    "Ketu": (3, 6),
}
CARE_HOUSES = (6, 8, 12)
BENEFICS = ("Jupiter", "Venus")
MALEFICS = ("Mars", "Saturn", "Rahu", "Ketu")

GOOD_SIGNS = {
    "exalted": "its sign of exaltation",
    "moolatrikona": "its moolatrikona sign",
    "own": "its own sign",
    "friend": "the sign of a friend",
}
CARE_SIGNS = {
    "enemy": "the sign of an enemy",
    "debilitated": "its sign of debilitation",
}


def dasha_marks(chart: Chart, planet: str) -> dict[str, list[str]]:
    """Takes the lord of a dasha. Gives short sentences on what helps it and
    on what asks for care: {"helps": [...], "care": [...]}. Both lists can be
    empty."""
    placement = chart.planets[planet]
    point = placement.point
    house = placement.house
    name = start_with_the(planet)
    helps, care = [], []

    if planet not in NODES:
        level = dignity(planet, point.sign_index, point.degree_in_sign)
        if level in GOOD_SIGNS:
            helps.append(f"{name} is in {point.sign}, {GOOD_SIGNS[level]}")
        if level in CARE_SIGNS:
            care.append(f"{name} is in {point.sign}, {CARE_SIGNS[level]}")
        if is_combust(placement, chart.planets["Sun"]):
            care.append(f"{name} is combust, which means close to the Sun")

    place = f"{name} sits in your {ordinal(house)} house"
    if house in GOOD_HOUSES:
        helps.append(f"{place}, {GOOD_HOUSES[house]}")
    elif house in OWN_GOOD_HOUSES.get(planet, ()):
        helps.append(f"{place}, which the book counts as good for it")
    elif house in CARE_HOUSES:
        care.append(f"{place}, one of the three hard houses")

    for other in planets_in_house(chart, house):
        if other == planet:
            continue
        shares = f"{name} shares its sign with {with_the(other)}"
        if other in BENEFICS:
            helps.append(f"{shares}, a benefic")
        elif other in MALEFICS:
            care.append(f"{shares}, a malefic")
    return {"helps": helps, "care": care}


def marks_text(marks: dict[str, list[str]]) -> str:
    """Takes the marks. Says in one sentence which side has more."""
    helps, care = len(marks["helps"]), len(marks["care"])
    if not helps and not care:
        return (
            "None of the marks of the old book applies, so this period takes "
            "its colour from the houses above."
        )
    if not care:
        return "All that the old book looks at speaks for this period."
    if not helps:
        return (
            "What the old book looks at asks for care here. That means more "
            "work for the same result, not a bad period."
        )
    if helps > care:
        return "More speaks for this period than against it."
    if helps < care:
        return "More asks for care than helps, so plan with some reserve."
    return "Yours is evenly mixed, so expect both easy and slow stretches."
