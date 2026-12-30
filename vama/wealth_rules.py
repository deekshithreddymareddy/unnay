"""The old rules about money that vama/yogas.py does not have.

yogas.py finds the Dhana yogas. This file adds 17 more rules on the 2nd, 9th
and 11th houses from Brihat Parashara Hora Shastra (BPHS) and Phaladeepika
(PD). Where a verse can be read in two ways, the narrower way is used, and the
comment at the rule says so.

Only supportive rules are here. The verses on hardship (BPHS 13.6-8 and 22.11)
are left out on purpose. A chart without a rule simply has other supports.
"""

from .ashtakavarga import calculate_ashtakavarga
from .chart import Chart
from .chart_rules import (
    condition, exchange_signs, good_planets, lord_of_house, planets_in_house,
    same_sign, sign_of_planet, with_or_aspected_by,
)
from .constants import SIGNS
from .planet_rules import count_houses, dignity, join_words, with_the
from .spouse_timing import ordinal

ANGLES = (1, 4, 7, 10)
TRINES = (5, 9)
ANGLES_AND_TRINES = (1, 4, 5, 7, 9, 10)

# "rule" is the condition in plain words and "means" how it is read today.
# "share" is the percentage of charts that have it, counted in 1,500 random
# births in India from 1965 to 2009, the same ones as for the yogas. 0 stands
# for less than half a percent.
WEALTH_RULES = {
    "second_lord_well_placed": {
        "name": "The lord of savings stands well", "share": 58,
        "source": "Brihat Parashara Hora Shastra 13.1-2",
        "rule": "The 2nd lord sits in the 2nd house, an angle or a trine",
        "means": "What you earn tends to find a place to stay. Saving may "
                 "feel natural to you once a simple habit is set up, even if "
                 "the sums are small at first.",
    },
    "benefic_in_second": {
        "name": "A kind planet in the house of savings", "share": 20,
        "source": "Brihat Parashara Hora Shastra 13.1-2",
        "rule": "A kind planet sits in the 2nd house",
        "means": "Pleasant speech and goodwill may work like capital here. "
                 "People tend to like settling money matters with you, "
                 "because the tone stays friendly.",
    },
    "jupiter_second": {
        "name": "Jupiter guards the purse", "share": 2,
        "source": "Brihat Parashara Hora Shastra 13.3",
        "rule": "Jupiter sits in the 2nd house and rules it, or sits there "
                "with Mars",
        "means": "The planet of plenty stands right where savings are read. "
                 "Knowledge, good judgement and a trusted word may be what "
                 "people pay you for.",
    },
    "second_lord_dignified": {
        "name": "The lord of savings is at home", "share": 21,
        "source": "Brihat Parashara Hora Shastra 13.10",
        "rule": "The 2nd lord is in its own sign or exalted",
        "means": "The verse links this with helping others and a good name. "
                 "In daily life you may be the one whose word about money is "
                 "simply believed.",
    },
    "second_lord_in_lagna": {
        "name": "Earnings through your own person", "share": 2,
        "source": "Phaladeepika 16.5",
        "rule": "The 2nd lord sits in the lagna and a kind planet in the 2nd "
                "house",
        "means": "You yourself are the shop window. Your manner, voice and "
                 "personal skill may bring in more than any title, and "
                 "customers tend to come back for you.",
    },
    "eleventh_lord_well_placed": {
        "name": "The lord of income stands well", "share": 62,
        "source": "Brihat Parashara Hora Shastra 22.2",
        "rule": "The 11th lord sits in the 11th house, an angle or a trine, "
                "or is exalted",
        "means": "Work that you put in tends to find its way back to you. "
                 "Payment may follow effort with fewer detours than for many "
                 "others.",
    },
    "eleventh_with_benefic": {
        "name": "Income in good company", "share": 13,
        "source": "Brihat Parashara Hora Shastra 22.5",
        "rule": "The 11th lord shares an angle or a trine with a kind planet",
        "means": "Friendly people often stand near your income: a mentor, a "
                 "loyal client or a colleague who mentions your name at the "
                 "right moment.",
    },
    "eleventh_in_second": {
        "name": "Income walks into savings", "share": 0,
        "source": "Brihat Parashara Hora Shastra 22.3",
        "rule": "The 11th lord sits in the 2nd house, and the 2nd lord is "
                "with Jupiter in an angle",
        "means": "What comes in and what stays are joined, with Jupiter as "
                 "the helper. Regular income may turn into reserves almost by "
                 "itself.",
    },
    "sav_order": {
        "name": "The points run the right way", "share": 37,
        "source": "Brihat Parashara Hora Shastra 72.7-8 and Phaladeepika "
                  "24.38",
        "rule": "The 11th house has more points than the 10th and the 12th, "
                "and the lagna more than the 12th",
        "means": "More seems to come in than the work alone would suggest, "
                 "and less goes out again. Effort and reward may stand in a "
                 "pleasant relation.",
    },
    "exchange_1_11": {
        "name": "You and your income trade places", "share": 2,
        "source": "Brihat Parashara Hora Shastra 22.8",
        "rule": "The lagna lord and the 11th lord sit in each other's signs",
        "means": "Personal growth and income push each other forward. A skill "
                 "you learn for yourself may become paid work sooner than "
                 "planned.",
    },
    "ninth_lord_in_ninth": {
        "name": "Fortune in its own house", "share": 8,
        "source": "Brihat Parashara Hora Shastra 20.1",
        "rule": "The 9th lord sits in the 9th house",
        "means": "Good timing and good advice may reach you more often than "
                 "average. Teachers, elders or a long journey can open a door "
                 "that effort alone had not moved.",
    },
    "jupiter_ninth": {
        "name": "Jupiter in the house of fortune", "share": 1,
        "source": "Brihat Parashara Hora Shastra 20.2",
        "rule": "Jupiter sits in the 9th house, the 9th lord in an angle, and "
                "the lagna lord is strong",
        "means": "Three supports meet: a helpful place for Jupiter, a firm "
                 "9th lord and a strong ruler of your own sign. Trust in you "
                 "tends to grow with the years.",
    },
    "three_in_ninth": {
        "name": "Three helpers in the 9th", "share": 0,
        "source": "Brihat Parashara Hora Shastra 22.7",
        "rule": "Jupiter, Mercury and the Moon share the 9th house",
        "means": "Judgement, skill with words and a feeling for people work "
                 "in one room. Income from knowledge may come easily to such "
                 "a chart.",
    },
    "jupiter_moon_venus": {
        "name": "Three planets on three money houses", "share": 0,
        "source": "Brihat Parashara Hora Shastra 22.6",
        "rule": "Jupiter sits in the 11th, the Moon in the 2nd and Venus in "
                "the 9th house",
        "means": "Each of three gentle planets watches one door of your "
                 "money. It is a rare picture, and it is read as support from "
                 "several sides at once.",
    },
    "join_2_11": {
        "name": "Income and savings sit together", "share": 4,
        "source": "Brihat Parashara Hora Shastra 13.4",
        "rule": "The 2nd and the 11th lord share an angle or a trine",
        "means": "Earning and keeping are not two jobs for you. A plan that "
                 "covers both at once, such as a fixed part set aside from "
                 "each payment, may work better than good intentions.",
    },
    "second_angle_eleventh_trine": {
        "name": "A well-built frame around savings", "share": 4,
        "source": "Brihat Parashara Hora Shastra 13.5",
        "rule": "The 2nd lord sits in an angle, with the 11th lord in a trine "
                "from it, or with Jupiter and Venus both joining or "
                "aspecting it",
        "means": "Your savings have a firm place, and help reaches them from "
                 "a friendly distance. Such a frame often shows its worth "
                 "slowly, over several years of even habits.",
    },
    "exchange_2_9": {
        "name": "Savings and fortune trade places", "share": 2,
        "source": "Brihat Parashara Hora Shastra 20.10",
        "rule": "The 2nd and the 9th lord sit in each other's signs",
        "means": "Learning, travel or a good teacher may feed your savings, "
                 "and savings in turn may pay for learning. The verse expects "
                 "this more in the later part of working life.",
    },
}


def is_dignified(chart: Chart, planet: str) -> bool:
    """Takes a planet, Sun to Saturn. True if in its own sign or exalted."""
    point = chart.planets[planet].point
    level = dignity(planet, point.sign_index, point.degree_in_sign)
    return level in ("exalted", "moolatrikona", "own")


def all_named(planets: list[str]) -> str:
    """Takes planets. Gives "Venus and the Moon"."""
    names = []
    for planet in planets:
        names.append(with_the(planet))
    return join_words(names)


def place_text(chart: Chart, planet: str, role: str) -> str:
    """Takes a planet and "2nd lord". Gives a sentence about it.

    Such as "Mars, your 2nd lord, sits in your 4th house".
    """
    house = ordinal(chart.planets[planet].house)
    return f"{with_the(planet)}, your {role}, sits in your {house} house"


def found(rule_id: str, planets: list[str], how: str) -> dict:
    """Takes a rule, its planets and the facts. Gives its entry.

    how is a sentence without its full stop. Its first letter becomes large.
    """
    names = []
    for name in planets:
        if name not in names:
            names.append(name)
    return {"id": rule_id, "planets": names,
            "how": how[0].upper() + how[1:]}


# --- The 2nd house ---------------------------------------------------------

def find_second_house(chart: Chart) -> list[dict]:
    """Gives the rules on savings, the 2nd house, that the chart fulfils."""
    lord = lord_of_house(chart, 2)
    house = chart.planets[lord].house
    kind_there = []
    for name in planets_in_house(chart, 2):
        if name in good_planets(chart):
            kind_there.append(name)

    result = []
    if house == 2 or house in ANGLES_AND_TRINES:
        result.append(found(
            "second_lord_well_placed", [lord],
            place_text(chart, lord, "2nd lord"),
        ))
    if kind_there:
        verb = "sits" if len(kind_there) == 1 else "sit"
        result.append(found(
            "benefic_in_second", kind_there,
            f"{all_named(kind_there)} {verb} in your 2nd house",
        ))
    # The narrow reading: Jupiter is in the 2nd house in both cases. A
    # translator's note lets Jupiter with Mars count in any house.
    if chart.planets["Jupiter"].house == 2:
        if lord == "Jupiter":
            result.append(found(
                "jupiter_second", ["Jupiter"],
                "Jupiter rules your 2nd house and sits in it",
            ))
        elif chart.planets["Mars"].house == 2:
            result.append(found(
                "jupiter_second", ["Jupiter", "Mars"],
                "Jupiter and Mars sit together in your 2nd house",
            ))
    if is_dignified(chart, lord):
        sign = SIGNS[sign_of_planet(chart, lord)]
        result.append(found(
            "second_lord_dignified", [lord],
            f"{with_the(lord)}, your 2nd lord, is in {sign}, where it is at "
            "home or exalted",
        ))
    if house == 1 and kind_there:
        result.append(found(
            "second_lord_in_lagna", [lord, *kind_there],
            f"{with_the(lord)}, your 2nd lord, sits in the lagna, with "
            f"{all_named(kind_there)} in the 2nd house",
        ))
    return result


# --- The 11th house --------------------------------------------------------

def house_points(chart: Chart) -> dict[int, int]:
    """Takes a chart. Gives the sarvashtakavarga points of the 12 houses."""
    points = {}
    for item in calculate_ashtakavarga(chart).signs:
        points[item.house] = item.points
    return points


def find_eleventh_house(chart: Chart) -> list[dict]:
    """Gives the rules on income, the 11th house, that the chart fulfils."""
    lord = lord_of_house(chart, 11)
    house = chart.planets[lord].house
    second_lord = lord_of_house(chart, 2)
    lagna_lord = lord_of_house(chart, 1)

    result = []
    point = chart.planets[lord].point
    level = dignity(lord, point.sign_index, point.degree_in_sign)
    if house == 11 or house in ANGLES_AND_TRINES or level == "exalted":
        how = place_text(chart, lord, "11th lord")
        if level == "exalted":
            how += f", exalted in {SIGNS[point.sign_index]}"
        result.append(found("eleventh_lord_well_placed", [lord], how))
    company = []
    for name in good_planets(chart):
        if same_sign(chart, lord, name):
            company.append(name)
    if house in ANGLES_AND_TRINES and company:
        result.append(found(
            "eleventh_with_benefic", [lord, *company],
            f"{with_the(lord)}, your 11th lord, shares the {ordinal(house)} "
            f"house with {all_named(company)}",
        ))
    # Jupiter has to be a second planet here. Jupiter as the 2nd lord itself
    # does not count, because the verse asks for company.
    if (house == 2 and chart.planets[second_lord].house in ANGLES
            and same_sign(chart, second_lord, "Jupiter")):
        result.append(found(
            "eleventh_in_second", [lord, second_lord, "Jupiter"],
            f"{with_the(lord)}, your 11th lord, sits in the 2nd house, and "
            f"{with_the(second_lord)}, your 2nd lord, shares an angle with "
            "Jupiter",
        ))
    points = house_points(chart)
    if (points[11] > points[10] and points[11] > points[12]
            and points[1] > points[12]):
        result.append(found(
            "sav_order", [],
            f"Points: 11th house {points[11]}, 10th {points[10]}, 12th "
            f"{points[12]} and lagna {points[1]}",
        ))
    if exchange_signs(chart, lagna_lord, lord):
        result.append(found(
            "exchange_1_11", [lagna_lord, lord],
            f"{with_the(lagna_lord)}, your lagna lord, and {with_the(lord)}, "
            "your 11th lord, sit in each other's signs",
        ))
    return result


# --- The 9th house ---------------------------------------------------------

def find_ninth_house(chart: Chart) -> list[dict]:
    """Gives the rules on fortune, the 9th house, that the chart fulfils."""
    lord = lord_of_house(chart, 9)
    lagna_lord = lord_of_house(chart, 1)
    houses = {}
    for name, planet in chart.planets.items():
        houses[name] = planet.house

    result = []
    if houses[lord] == 9:
        result.append(found(
            "ninth_lord_in_ninth", [lord],
            f"{with_the(lord)} rules your 9th house and sits in it",
        ))
    if (houses["Jupiter"] == 9 and houses[lord] in ANGLES
            and condition(chart, lagna_lord) == "strong"):
        result.append(found(
            "jupiter_ninth", ["Jupiter", lord, lagna_lord],
            f"Jupiter sits in your 9th house, {with_the(lord)}, the 9th lord, "
            f"in the {ordinal(houses[lord])}, and {with_the(lagna_lord)}, "
            "your lagna lord, is strong",
        ))
    if houses["Jupiter"] == houses["Mercury"] == houses["Moon"] == 9:
        result.append(found(
            "three_in_ninth", ["Jupiter", "Mercury", "Moon"],
            "Jupiter, Mercury and the Moon share your 9th house",
        ))
    if (houses["Jupiter"] == 11 and houses["Moon"] == 2
            and houses["Venus"] == 9):
        result.append(found(
            "jupiter_moon_venus", ["Jupiter", "Moon", "Venus"],
            "Jupiter sits in your 11th house, the Moon in the 2nd and Venus "
            "in the 9th",
        ))
    return result


# --- Links between the money houses ----------------------------------------

def find_links(chart: Chart) -> list[dict]:
    """Gives the rules that join two money houses."""
    second = lord_of_house(chart, 2)
    ninth = lord_of_house(chart, 9)
    eleventh = lord_of_house(chart, 11)
    second_house = chart.planets[second].house

    result = []
    if (same_sign(chart, second, eleventh)
            and second_house in ANGLES_AND_TRINES):
        result.append(found(
            "join_2_11", [second, eleventh],
            f"{with_the(second)}, your 2nd lord, and {with_the(eleventh)}, "
            f"your 11th lord, share the {ordinal(second_house)} house",
        ))
    # The strict reading: the 2nd lord is in an angle in both cases. "Join or
    # aspect" leaves out Jupiter or Venus itself as the 2nd lord, because a
    # planet cannot join itself.
    if second_house in ANGLES:
        distance = count_houses(
            sign_of_planet(chart, second), sign_of_planet(chart, eleventh)
        )
        both_help = (
            with_or_aspected_by(chart, second, "Jupiter")
            and with_or_aspected_by(chart, second, "Venus")
        )
        if distance in TRINES:
            result.append(found(
                "second_angle_eleventh_trine", [second, eleventh],
                f"{with_the(second)}, your 2nd lord, sits in an angle, and "
                f"{with_the(eleventh)}, your 11th lord, in the "
                f"{ordinal(distance)} sign from it",
            ))
        elif both_help:
            result.append(found(
                "second_angle_eleventh_trine", [second, "Jupiter", "Venus"],
                f"{with_the(second)}, your 2nd lord, sits in an angle, and "
                "both Jupiter and Venus join or aspect it",
            ))
    if exchange_signs(chart, second, ninth):
        result.append(found(
            "exchange_2_9", [second, ninth],
            f"{with_the(second)}, your 2nd lord, and {with_the(ninth)}, your "
            "9th lord, sit in each other's signs",
        ))
    return result


def find_wealth_rules(chart: Chart) -> list[dict]:
    """Takes a chart. Gives every one of the 17 rules that it fulfils.

    Each entry has the "id" of the rule, its "planets" and "how" it is met.
    """
    return [
        *find_second_house(chart), *find_eleventh_house(chart),
        *find_ninth_house(chart), *find_links(chart),
    ]
