"""Finds the yogas of a chart and gives each one a power from 0 to 100.

The conditions come from Brihat Parashara Hora Shastra (BPHS) and Phaladeepika
(PD). The chapter and verse are in YOGA_TYPES. The power points are our own
weighting. They are plain numbers, so an astrologer can review and change them.

"With or aspected by" is one way, because the verses say so. Where a verse asks
for a connection between two lords, the shared meaning of "related" is used.
"""

from datetime import datetime

from .chart import Chart
from .chart_rules import (
    aspects_planet, exchange_signs, good_planets, lord_of_house,
    planet_for_condition, planets_in_house, reaches_sign, relation_text,
    same_sign, sign_of_planet, sign_on_date, strength_total,
    with_or_aspected_by,
)
from .constants import PLANET_NAMES, SIGN_LORDS, SIGNS
from .planet_rules import (
    EXALTED_IN, count_houses, dignity, houses_ruled, is_combust,
    is_debilitated, is_exalted, join_words,
)
from .question_strength import SCORED_PLANETS, signed
from .spouse_timing import ordinal

KENDRAS = (1, 4, 7, 10)
TRIKONAS = (5, 9)
HARD_HOUSES = (6, 8, 12)
# Two lords in one sign form a Raja yoga only in these houses.
RAJA_HOUSES = (1, 4, 5, 7, 9, 10)

# The five planets that count for the yogas around the Moon.
FIVE_PLANETS = ("Mars", "Mercury", "Jupiter", "Venus", "Saturn")

# "share" is the percentage of charts with the yoga, counted by
# scripts/count_yogas.py in 1,500 random births in India from 1965 to 2009.
YOGA_TYPES = {
    "gajakesari": {
        "name": "Gajakesari yoga", "share": 8,
        "source": "Brihat Parashara Hora Shastra 36.3-4",
        "about": "Gajakesari means \"elephant and lion\". It forms when "
                 "Jupiter stands in an angle (house 1, 4, 7 or 10) from the "
                 "lagna or the Moon and a kind planet supports it.",
        "shows": "The texts link it with good judgement, a respected name and "
                 "words that people remember. In daily life it may show as "
                 "people asking for your opinion, and as calm when others "
                 "rush.",
    },
    "ruchaka": {
        "name": "Ruchaka yoga", "share": 8,
        "source": "Brihat Parashara Hora Shastra 75.1-2",
        "about": "Ruchaka is one of the five Mahapurusha (\"great person\") "
                 "yogas. Mars forms it when it is in its own or exaltation "
                 "sign and in an angle from the lagna.",
        "shows": "The texts describe courage, energy and the will to lead. It "
                 "may show as quick action under pressure and a liking for "
                 "hard, practical tasks.",
    },
    "bhadra": {
        "name": "Bhadra yoga", "share": 5,
        "source": "Brihat Parashara Hora Shastra 75.1-2",
        "about": "Bhadra is one of the five Mahapurusha (\"great person\") "
                 "yogas. Mercury forms it when it is in its own sign and in "
                 "an angle from the lagna.",
        "shows": "The texts describe a sharp mind, clear speech and skill in "
                 "learning. It may show as ease with words, numbers or "
                 "bargaining.",
    },
    "hamsa": {
        "name": "Hamsa yoga", "share": 7,
        "source": "Brihat Parashara Hora Shastra 75.1-2",
        "about": "Hamsa, the swan, is one of the five Mahapurusha (\"great "
                 "person\") yogas. Jupiter forms it when it is in its own or "
                 "exaltation sign and in an angle from the lagna.",
        "shows": "The texts describe fairness, learning and a good name. It "
                 "may show as a gift for teaching or guiding, and as trust "
                 "that people place in you.",
    },
    "malavya": {
        "name": "Malavya yoga", "share": 9,
        "source": "Brihat Parashara Hora Shastra 75.1-2",
        "about": "Malavya is one of the five Mahapurusha (\"great person\") "
                 "yogas. Venus forms it when it is in its own or exaltation "
                 "sign and in an angle from the lagna.",
        "shows": "The texts describe charm, good taste and comfort. It may "
                 "show as an eye for beauty, and as ease in making people "
                 "feel welcome.",
    },
    "sasa": {
        "name": "Sasa yoga", "share": 6,
        "source": "Brihat Parashara Hora Shastra 75.1-2",
        "about": "Sasa is one of the five Mahapurusha (\"great person\") "
                 "yogas. Saturn forms it when it is in its own or exaltation "
                 "sign and in an angle from the lagna.",
        "shows": "The texts describe authority that is built slowly. It may "
                 "show as patience, skill in organising people, and results "
                 "that last.",
    },
    "raja": {
        "name": "Raja yoga", "share": 31,
        "source": "Brihat Parashara Hora Shastra 34.11-15 and 39.33-37",
        "about": "A Raja yoga joins the lord of an angle (house 1, 4, 7 or "
                 "10), which stands for action, with the lord of a trine "
                 "(house 5 or 9), which stands for good fortune. The lords of "
                 "the 5th and 9th can also form it together.",
        "shows": "The old texts speak of kings. Today it is read as effort "
                 "and opportunity meeting: responsibility, recognition, or a "
                 "rise in standing that you work for.",
    },
    "raja_weaker": {
        "name": "Raja yoga, weaker form", "share": 44,
        "source": "Brihat Parashara Hora Shastra 34.15",
        "about": "This is a Raja yoga: the lord of an angle joined with the "
                 "lord of a trine, or the lords of the 5th and 9th joined "
                 "with each other. Here at least one of the two planets also "
                 "rules the 6th, 8th or 12th house. Parashara says this "
                 "reduces the yoga, so we take 15 points off.",
        "shows": "It may still bring responsibility and recognition. The road "
                 "tends to be less direct, with more effort or a change of "
                 "plan on the way.",
    },
    "yogakaraka": {
        "name": "Yogakaraka planet", "share": 50,
        "source": "Brihat Parashara Hora Shastra 34.13",
        "about": "A Yogakaraka is one planet that rules both an angle (4th, "
                 "7th or 10th) and a trine (5th or 9th). It does alone what "
                 "two planets do in a Raja yoga.",
        "shows": "It is read as the most helpful planet for your lagna. "
                 "Everyone with this rising sign has it, so what is personal "
                 "to you is its strength and its house.",
    },
    "dhana": {
        "name": "Dhana yoga", "share": 36,
        "source": "Brihat Parashara Hora Shastra 41.16 and 22.9",
        "about": "A Dhana yoga connects the houses of money. It forms when "
                 "the lord of the 5th or 9th shares a sign with the lord of "
                 "the 2nd or 11th, or when the lords of the 2nd and 11th sit "
                 "in each other's signs.",
        "shows": "It is read as a natural link between talent or good fortune "
                 "and income. It may show as several ways to earn, or as "
                 "savings that grow through steady habits.",
    },
    "dhana_special": {
        "name": "Special Dhana yoga", "share": 1,
        "source": "Brihat Parashara Hora Shastra 41.2-15",
        "about": "Parashara lists fourteen special Dhana yogas. In each one a "
                 "planet sits in its own sign in the 1st or 5th house, and "
                 "certain other planets support it.",
        "shows": "It is read as a clear talent that can be turned into "
                 "income, most of all when the planet behind it has its turn "
                 "in the dasha.",
    },
    "harsha": {
        "name": "Harsha yoga", "share": 25,
        "source": "Phaladeepika 6.57-69",
        "about": "Harsha is one of three Viparita (\"reversed\") yogas. The "
                 "lord of the 6th house sits in the 6th, 8th or 12th.",
        "shows": "The texts describe a person who does well in competition. "
                 "It may show as calm in an argument and a habit of outlasting "
                 "rivals.",
    },
    "sarala": {
        "name": "Sarala yoga", "share": 25,
        "source": "Phaladeepika 6.57-69",
        "about": "Sarala is one of three Viparita (\"reversed\") yogas. The "
                 "lord of the 8th house sits in the 6th, 8th or 12th.",
        "shows": "The texts describe firmness and learning. It may show as a "
                 "steady head when plans change suddenly.",
    },
    "vimala": {
        "name": "Vimala yoga", "share": 25,
        "source": "Phaladeepika 6.57-69",
        "about": "Vimala is one of three Viparita (\"reversed\") yogas. The "
                 "lord of the 12th house sits in the 6th, 8th or 12th.",
        "shows": "The texts describe careful spending and independence. It "
                 "may show as a simple style of living and freedom to choose "
                 "your own work.",
    },
    "neecha_bhanga": {
        "name": "Neecha Bhanga yoga", "share": 45,
        "source": "Phaladeepika 7.26-30",
        "about": "Neecha Bhanga means that a debilitation is cancelled. A "
                 "planet sits in its weakest sign, but the lord of that sign, "
                 "or of the sign where it is exalted, lifts it, so the "
                 "weakness turns around.",
        "shows": "It is read as a slow start that becomes a strength. The "
                 "subject of that planet may need practice early on and "
                 "become something you are good at.",
    },
    "budhaditya": {
        "name": "Budhaditya yoga", "share": 54,
        "source": "Phaladeepika 18.1",
        "about": "The Sun (Aditya) and Mercury (Budha) share a sign. The pair "
                 "is described in Phaladeepika, while the name came later. "
                 "Mercury is never far from the Sun, so this yoga is common.",
        "shows": "It is read as skill in work that needs thinking and "
                 "explaining. It may show as ease in planning, writing or "
                 "presenting.",
    },
    "chandra_mangal": {
        "name": "Chandra-Mangal yoga", "share": 8,
        "source": "modern custom. The old text on this pair is "
                  "Phaladeepika 18.2",
        "about": "The Moon and Mars share a sign. Reading this as a yoga for "
                 "earning is a modern custom. The old text describes a person "
                 "with this pair mainly as a trader.",
        "shows": "It may show as drive in buying, selling or building "
                 "something of your own, with strong feelings behind it.",
    },
    "sunapha": {
        "name": "Sunapha yoga", "share": 22,
        "source": "Brihat Parashara Hora Shastra 37.7-10",
        "about": "Sunapha forms when Mars, Mercury, Jupiter, Venus or Saturn "
                 "sits in the 2nd sign from the Moon and none of them in the "
                 "12th.",
        "shows": "The texts describe someone who earns by their own effort "
                 "and has a good name. It may show as self-reliance with "
                 "money.",
    },
    "anapha": {
        "name": "Anapha yoga", "share": 22,
        "source": "Brihat Parashara Hora Shastra 37.7-10",
        "about": "Anapha forms when Mars, Mercury, Jupiter, Venus or Saturn "
                 "sits in the 12th sign from the Moon and none of them in the "
                 "2nd.",
        "shows": "The texts describe good manners, comfort and a pleasant "
                 "name. It may show as poise, and as care in how you present "
                 "yourself.",
    },
    "durudhara": {
        "name": "Durudhara yoga", "share": 11,
        "source": "Brihat Parashara Hora Shastra 37.7-10",
        "about": "Durudhara forms when Mars, Mercury, Jupiter, Venus or Saturn "
                 "sit on both sides of the Moon, in the 2nd and the 12th sign "
                 "from it.",
        "shows": "The texts describe comfort, generosity and people who "
                 "stand by you. It may show as support that comes from more "
                 "than one direction.",
    },
    "adhi": {
        "name": "Adhi yoga", "share": 5,
        "source": "Brihat Parashara Hora Shastra 37.5",
        "about": "Adhi forms when Mercury, Jupiter and Venus are all in the "
                 "6th, 7th or 8th sign from the Moon.",
        "shows": "The texts describe a leader, a minister or a trusted head. "
                 "It may show as people giving you charge of a team or a "
                 "family matter.",
    },
    "amala": {
        "name": "Amala yoga", "share": 21,
        "source": "Brihat Parashara Hora Shastra 36.5-6",
        "about": "Amala means \"spotless\". It forms when only kind planets "
                 "sit in the 10th house from the lagna or from the Moon.",
        "shows": "The texts describe a clean and lasting reputation. It may "
                 "show as work that helps others, and as a name people trust.",
    },
    "kemadruma": {
        "name": "Kemadruma", "share": 5,
        "source": "Brihat Parashara Hora Shastra 37.11-13",
        "about": "Kemadruma is the name for a Moon that stands by itself. "
                 "None of Mars, Mercury, Jupiter, Venus and Saturn is with "
                 "it, in the signs next to it, or in an angle from the lagna.",
        "shows": "Read it gently: there are fewer supports around the Moon, "
                 "so you may like to settle your feelings alone and build "
                 "your own circle by choice.",
    },
}

# BPHS 41.2-8: the planet in its own sign in the 5th, the others in the 11th.
DHANA_FROM_FIFTH = {
    "Venus": ("Mars",),
    "Mercury": ("Moon", "Mars", "Jupiter"),
    "Sun": ("Saturn", "Moon", "Jupiter"),
    "Saturn": ("Sun", "Moon"),
    "Jupiter": ("Mercury",),
    "Mars": ("Venus",),
    "Moon": ("Saturn",),
}

# BPHS 41.9-15: the planet in its own sign in the lagna, with or aspected by
# all the others.
DHANA_FROM_LAGNA = {
    "Sun": ("Mars", "Jupiter"),
    "Moon": ("Mercury", "Jupiter"),
    "Mars": ("Mercury", "Venus", "Saturn"),
    "Mercury": ("Saturn", "Jupiter"),
    "Jupiter": ("Mercury", "Mars"),
    "Venus": ("Saturn", "Mercury"),
    "Saturn": ("Mars", "Jupiter"),
}

MAHAPURUSHA = {
    "Mars": "ruchaka",
    "Mercury": "bhadra",
    "Jupiter": "hamsa",
    "Venus": "malavya",
    "Saturn": "sasa",
}
VIPARITA = {6: "harsha", 8: "sarala", 12: "vimala"}

# --- Power ---
MOST_HELP = 2  # at most this many kind, and as many harsh, planets count
DEBILITATED_POINTS = 5  # given back when the debilitation is cancelled
HARD_HOUSE_POINTS = 2  # given back in a Viparita yoga, where it is the point
WEAKER_RAJA_LESS = 15
EXTRA_CONDITION = 5
STRONG_POWER = 50
MEDIUM_POWER = 30

# --- Active now ---
MAHADASHA_EXTRA = 15
ANTARDASHA_EXTRA = 10
TRANSIT_EXTRA = 5
SLOW_PLANETS = ("Jupiter", "Saturn")


# --- Small helpers ---------------------------------------------------------

def found(yoga_id: str, planets: list[str], how: str, **more) -> dict:
    """Takes a yoga's id, its planets and how it forms. Gives its entry.

    "conditions" is the number of conditions met. Only Neecha Bhanga can have
    more than one.
    """
    entry = {
        "id": yoga_id, "planets": planets, "how": how, "conditions": 1,
    }
    entry.update(more)
    return entry


def in_angle(chart: Chart, planet: str, from_sign: int) -> bool:
    """True if the planet is in the 1st, 4th, 7th or 10th from a sign."""
    return count_houses(from_sign, sign_of_planet(chart, planet)) in KENDRAS


def in_order(names: set[str] | list[str]) -> list[str]:
    """Takes planets. Gives them in the order Sun to Ketu, each one once."""
    ordered = []
    for name in PLANET_NAMES:
        if name in names:
            ordered.append(name)
    return ordered


def is_at_home(chart: Chart, planet: str) -> bool:
    """True if the planet sits in a sign it rules."""
    return SIGN_LORDS[sign_of_planet(chart, planet)] == planet


# --- One function for each group of yogas ----------------------------------

def angle_points(chart: Chart, planet: str) -> list[str]:
    """Gives the points from which the planet is in an angle: lagna, Moon."""
    points = []
    if in_angle(chart, planet, chart.lagna.point.sign_index):
        points.append("the lagna")
    if in_angle(chart, planet, sign_of_planet(chart, "Moon")):
        points.append("the Moon")
    return points


def find_gajakesari(chart: Chart) -> list[dict]:
    """Gives the Gajakesari yoga in Parashara's strict form, or nothing."""
    angles = angle_points(chart, "Jupiter")
    if not angles:
        return []

    jupiter = chart.planets["Jupiter"]
    level = dignity(
        "Jupiter", jupiter.point.sign_index, jupiter.point.degree_in_sign
    )
    if level in ("enemy", "debilitated"):
        return []
    if is_combust(jupiter, chart.planets["Sun"]):
        return []

    helpers = []
    for name in good_planets(chart):
        if with_or_aspected_by(chart, "Jupiter", name):
            helpers.append(name)
    if not helpers:
        return []

    planets = ["Jupiter"]
    if "the Moon" in angles:
        planets = ["Moon", "Jupiter"]
    how = (
        f"Jupiter is in an angle from {join_words(angles)}, and "
        f"{join_words(in_order(helpers))} is with it or aspects it"
    )
    if len(helpers) > 1:
        how = how.replace(" is with it or aspects it",
                          " are with it or aspect it")
    return [found("gajakesari", planets, how)]


def has_popular_gajakesari_only(chart: Chart) -> bool:
    """True if only the popular version holds: Jupiter in an angle from Moon."""
    if find_gajakesari(chart):
        return False
    return "the Moon" in angle_points(chart, "Jupiter")


def find_mahapurusha(chart: Chart) -> list[dict]:
    """Gives Ruchaka, Bhadra, Hamsa, Malavya and Sasa yogas."""
    result = []
    for planet, yoga_id in MAHAPURUSHA.items():
        sign = sign_of_planet(chart, planet)
        house = chart.planets[planet].house
        if house not in KENDRAS:
            continue
        if is_at_home(chart, planet):
            kind = "its own sign"
        elif is_exalted(planet, sign):
            kind = "its exaltation sign"
        else:
            continue
        result.append(found(
            yoga_id, [planet],
            f"{planet} is in {kind}, {SIGNS[sign]}, in the {ordinal(house)} "
            "house",
        ))
    return result


def raja_house_pairs() -> list[tuple[int, int]]:
    """Gives every pair of houses whose lords can form a Raja yoga."""
    pairs = []
    for angle in KENDRAS:
        for trine in TRIKONAS:
            pairs.append((angle, trine))
    pairs.append((5, 9))
    return pairs


def find_raja(chart: Chart) -> list[dict]:
    """Gives the Raja yogas, one for each pair of planets."""
    by_planets = {}
    for first_house, second_house in raja_house_pairs():
        first = lord_of_house(chart, first_house)
        second = lord_of_house(chart, second_house)
        relation = relation_text(chart, first, second)
        if not relation:
            continue
        if same_sign(chart, first, second):
            if chart.planets[first].house not in RAJA_HOUSES:
                continue
        pair = tuple(in_order([first, second]))
        by_planets.setdefault(pair, relation)

    result = []
    for pair, relation in by_planets.items():
        yoga_id = "raja"
        rules = []
        for planet in pair:
            houses = houses_ruled(chart, planet)
            names = []
            for house in houses:
                names.append(ordinal(house))
                if house in HARD_HOUSES:
                    yoga_id = "raja_weaker"
            rules.append(f"{planet} rules the {join_words(names)}")
        how = f"{relation}. {rules[0]}, and {rules[1]}"
        result.append(found(yoga_id, list(pair), how))
    return result


def find_yogakaraka(chart: Chart) -> list[dict]:
    """Gives the planet that rules both an angle and a trine, if any."""
    result = []
    for planet in SCORED_PLANETS:
        houses = houses_ruled(chart, planet)
        angles = [house for house in houses if house in (4, 7, 10)]
        trines = [house for house in houses if house in TRIKONAS]
        if angles and trines:
            result.append(found(
                "yogakaraka", [planet],
                f"{planet} rules the {ordinal(angles[0])} and the "
                f"{ordinal(trines[0])} house",
            ))
    return result


def find_dhana(chart: Chart) -> list[dict]:
    """Gives the general Dhana yogas, one for each pair of planets."""
    by_planets = {}
    for fortune_house in TRIKONAS:
        for money_house in (2, 11):
            first = lord_of_house(chart, fortune_house)
            second = lord_of_house(chart, money_house)
            if same_sign(chart, first, second):
                pair = tuple(in_order([first, second]))
                by_planets.setdefault(pair, (
                    f"{first}, lord of the {ordinal(fortune_house)}, and "
                    f"{second}, lord of the {ordinal(money_house)}, share the "
                    f"sign {SIGNS[sign_of_planet(chart, first)]}"
                ))

    second_lord = lord_of_house(chart, 2)
    eleventh_lord = lord_of_house(chart, 11)
    if exchange_signs(chart, second_lord, eleventh_lord):
        pair = tuple(in_order([second_lord, eleventh_lord]))
        by_planets.setdefault(pair, (
            f"{second_lord}, lord of the 2nd, and {eleventh_lord}, lord of "
            "the 11th, sit in each other's signs"
        ))

    result = []
    for pair, how in by_planets.items():
        result.append(found("dhana", list(pair), how))
    return result


def find_special_dhana(chart: Chart) -> list[dict]:
    """Gives the fourteen special Dhana yogas that the chart has."""
    result = []
    for planet, others in DHANA_FROM_FIFTH.items():
        if chart.planets[planet].house != 5 or not is_at_home(chart, planet):
            continue
        all_there = True
        for other in others:
            if chart.planets[other].house != 11:
                all_there = False
        if all_there:
            verb = "is" if len(others) == 1 else "are"
            result.append(found(
                "dhana_special", in_order([planet, *others]),
                f"{planet} is in its own sign in the 5th house, and "
                f"{join_words(in_order(list(others)))} {verb} in the 11th",
            ))

    for planet, others in DHANA_FROM_LAGNA.items():
        if chart.planets[planet].house != 1 or not is_at_home(chart, planet):
            continue
        all_help = True
        for other in others:
            if not with_or_aspected_by(chart, planet, other):
                all_help = False
        if all_help:
            result.append(found(
                "dhana_special", in_order([planet, *others]),
                f"{planet} is in its own sign in the 1st house, and "
                f"{join_words(in_order(list(others)))} are with it or aspect "
                "it",
            ))
    return result


def find_viparita(chart: Chart) -> list[dict]:
    """Gives the Harsha, Sarala and Vimala yogas."""
    result = []
    for house, yoga_id in VIPARITA.items():
        lord = lord_of_house(chart, house)
        sits_in = chart.planets[lord].house
        if sits_in in HARD_HOUSES:
            result.append(found(
                yoga_id, [lord],
                f"{lord}, lord of the {ordinal(house)} house, sits in the "
                f"{ordinal(sits_in)}",
            ))
    return result


def angle_reason(chart: Chart, planet: str, role: str) -> str:
    """Takes a planet and its role, such as "the lord of its sign Cancer".

    Gives why it cancels a debilitation, or "" if it is in no angle.
    """
    points = angle_points(chart, planet)
    if not points:
        return ""
    # The Moon is always in the 1st sign from itself, and we count that as an
    # angle. The text does not call it "in an angle from the Moon".
    if planet == "Moon":
        points.remove("the Moon")
        if not points:
            return (
                f"Moon, {role}, is itself one of the two points that angles "
                "are counted from"
            )
    return f"{planet}, {role}, is in an angle from {join_words(points)}"


def cancellation_reasons(chart: Chart, planet: str) -> list[str]:
    """Takes a debilitated planet. Gives the reasons that cancel it."""
    sign = sign_of_planet(chart, planet)
    host = SIGN_LORDS[sign]
    exaltation_sign = SIGNS.index(EXALTED_IN[planet])
    lifter = SIGN_LORDS[exaltation_sign]

    reasons = []
    for role, lord, its_sign in (
        ("the lord of its sign", host, sign),
        ("the lord of its exaltation sign", lifter, exaltation_sign),
    ):
        reason = angle_reason(chart, lord, f"{role} {SIGNS[its_sign]}")
        if reason:
            reasons.append(reason)
    if in_angle(chart, lifter, sign_of_planet(chart, host)):
        reasons.append(f"{host} and {lifter} are in an angle from each other")
    if aspects_planet(chart, host, planet):
        reasons.append(f"{host} aspects {planet}")
    return reasons


def lifting_planet(chart: Chart, planet: str) -> str:
    """Takes a cancelled planet. Gives the planet that lifts it.

    That is the lord of its sign, unless only the lord of its exaltation sign
    meets a condition. Mercury is its own exaltation lord, and one planet
    alone is no combination, so then the lord of the sign stays.
    """
    host = SIGN_LORDS[sign_of_planet(chart, planet)]
    lifter = SIGN_LORDS[SIGNS.index(EXALTED_IN[planet])]
    host_helps = (
        angle_points(chart, host)
        or in_angle(chart, lifter, sign_of_planet(chart, host))
        or aspects_planet(chart, host, planet)
    )
    if host_helps or lifter == planet:
        return host
    return lifter


def find_neecha_bhanga(chart: Chart) -> list[dict]:
    """Gives one entry for each debilitated planet that is cancelled."""
    result = []
    for planet in SCORED_PLANETS:
        sign = sign_of_planet(chart, planet)
        if not is_debilitated(planet, sign):
            continue
        reasons = cancellation_reasons(chart, planet)
        if reasons:
            cancelled = f"this is cancelled because {reasons[0]}"
            if len(reasons) > 1:
                cancelled = (
                    f"{len(reasons)} conditions cancel this: "
                    f"{'; '.join(reasons)}"
                )
            result.append(found(
                "neecha_bhanga", [planet, lifting_planet(chart, planet)],
                f"{planet} is debilitated in {SIGNS[sign]}, and {cancelled}",
                conditions=len(reasons),
            ))
    return result


def find_pairs(chart: Chart) -> list[dict]:
    """Gives the Budhaditya and Chandra-Mangal yogas."""
    result = []
    if same_sign(chart, "Sun", "Mercury"):
        result.append(found(
            "budhaditya", ["Sun", "Mercury"],
            relation_text(chart, "Sun", "Mercury"),
        ))
    if same_sign(chart, "Moon", "Mars"):
        result.append(found(
            "chandra_mangal", ["Moon", "Mars"],
            relation_text(chart, "Moon", "Mars"),
        ))
    return result


def five_at(chart: Chart, distance: int) -> list[str]:
    """Takes 2 for the sign after the Moon. Gives which of the five are there."""
    moon_sign = sign_of_planet(chart, "Moon")
    names = []
    for name in FIVE_PLANETS:
        if count_houses(moon_sign, sign_of_planet(chart, name)) == distance:
            names.append(name)
    return names


def names_with_verb(names: list[str]) -> str:
    """Takes planets. Gives "Venus is" or "Venus and Mars are"."""
    if len(names) == 1:
        return f"{names[0]} is"
    return f"{join_words(names)} are"


def find_moon_yogas(chart: Chart) -> list[dict]:
    """Gives Sunapha, Anapha, Durudhara, Kemadruma and Adhi."""
    after = five_at(chart, 2)
    before = five_at(chart, 12)
    result = []
    if after and before:
        result.append(found(
            "durudhara", in_order(after + before),
            f"{names_with_verb(after)} in the 2nd sign from the Moon, and "
            f"{names_with_verb(before)} in the 12th",
        ))
    elif after:
        result.append(found(
            "sunapha", after,
            f"{names_with_verb(after)} in the 2nd sign from the Moon",
        ))
    elif before:
        result.append(found(
            "anapha", before,
            f"{names_with_verb(before)} in the 12th sign from the Moon",
        ))
    else:
        supports = five_at(chart, 1)
        for name in FIVE_PLANETS:
            if chart.planets[name].house in KENDRAS:
                supports.append(name)
        if not supports:
            result.append(found(
                "kemadruma", ["Moon"],
                "None of Mars, Mercury, Jupiter, Venus and Saturn is with the "
                "Moon, in the 2nd or 12th sign from it, or in house 1, 4, 7 "
                "or 10",
            ))

    moon_sign = sign_of_planet(chart, "Moon")
    all_near = True
    for name in ("Mercury", "Jupiter", "Venus"):
        distance = count_houses(moon_sign, sign_of_planet(chart, name))
        if distance not in (6, 7, 8):
            all_near = False
    if all_near:
        result.append(found(
            "adhi", ["Mercury", "Jupiter", "Venus"],
            "Mercury, Jupiter and Venus are all in the 6th, 7th or 8th sign "
            "from the Moon",
        ))
    return result


def find_amala(chart: Chart) -> list[dict]:
    """Gives the Amala yoga, from the lagna or else from the Moon."""
    moon_house = chart.planets["Moon"].house
    tenth_from_moon = (moon_house + 8) % 12 + 1
    good = good_planets(chart)
    for house, point in ((10, "the lagna"), (tenth_from_moon, "the Moon")):
        inside = planets_in_house(chart, house)
        only_good = len(inside) > 0
        for name in inside:
            if name not in good:
                only_good = False
        if only_good:
            return [found(
                "amala", inside,
                f"Only {names_with_verb(inside)} in the 10th house from "
                f"{point}",
            )]
    return []


def find_yogas(chart: Chart) -> list[dict]:
    """Takes a chart. Gives every yoga it has, without power."""
    result = []
    result.extend(find_gajakesari(chart))
    result.extend(find_mahapurusha(chart))
    result.extend(find_raja(chart))
    result.extend(find_yogakaraka(chart))
    result.extend(find_dhana(chart))
    result.extend(find_special_dhana(chart))
    result.extend(find_viparita(chart))
    result.extend(find_neecha_bhanga(chart))
    result.extend(find_pairs(chart))
    result.extend(find_moon_yogas(chart))
    result.extend(find_amala(chart))
    return result


# --- Power -----------------------------------------------------------------

def keep_between(value: float, lowest: float, highest: float) -> float:
    """Takes a number. Gives it back, or the limit it has passed."""
    return max(lowest, min(highest, value))


def cancelled_planets(yogas: list[dict]) -> list[str]:
    """Takes all yogas of a chart. Gives the planets Neecha Bhanga lifts."""
    names = []
    for yoga in yogas:
        if yoga["id"] == "neecha_bhanga":
            names.append(yoga["planets"][0])
    return names


def planet_power(
    chart: Chart, planet: str, yoga: dict, cancelled: list[str]
) -> dict:
    """Takes one forming planet. Gives its power, 0 to 100, and the working."""
    total = strength_total(chart, planet)
    working = [f"{signed(total)} in the strength table"]

    if planet in cancelled:
        total += DEBILITATED_POINTS
        working.append(
            f"+{DEBILITATED_POINTS} because its debilitation is cancelled"
        )
    if yoga["id"] in VIPARITA.values():
        total += HARD_HOUSE_POINTS
        working.append(
            f"+{HARD_HOUSE_POINTS} because its house is what forms this yoga"
        )

    good = good_planets(chart)
    helpers = []
    harsh = []
    for other in PLANET_NAMES:
        if other in yoga["planets"]:
            continue
        if not with_or_aspected_by(chart, planet, other):
            continue
        if other in good:
            helpers.append(other)
        else:
            harsh.append(other)
    help_points = min(len(helpers), MOST_HELP)
    harsh_points = min(len(harsh), MOST_HELP)
    total = total + help_points - harsh_points
    if helpers:
        working.append(
            f"+{help_points} for kind {join_words(helpers)} with it or "
            "aspecting it"
        )
    if harsh:
        working.append(
            f"-{harsh_points} for harsh {join_words(harsh)} with it or "
            "aspecting it"
        )

    power = keep_between((total + 5) * 5, 0, 100)
    return {"planet": planet, "power": power, "working": working}


def add_power(chart: Chart, yoga: dict, cancelled: list[str]) -> None:
    """Takes a yoga and writes its power and the working into it.

    Kemadruma is not a gift that can be strong, so it gets no power.
    """
    if yoga["id"] == "kemadruma":
        yoga["power"] = None
        yoga["parts"] = []
        yoga["adjustment"] = ""
        return

    parts = []
    total = 0
    for planet in yoga["planets"]:
        part = planet_power(chart, planet, yoga, cancelled)
        parts.append(part)
        total += part["power"]
    power = total / len(parts)

    adjustment = ""
    if yoga["id"] == "raja_weaker":
        power -= WEAKER_RAJA_LESS
        adjustment = f"-{WEAKER_RAJA_LESS} for the weaker form"
    extra_conditions = yoga["conditions"] - 1
    if extra_conditions:
        extra = extra_conditions * EXTRA_CONDITION
        power += extra
        adjustment = (
            f"+{extra} because {yoga['conditions']} cancelling conditions "
            "are met"
        )
    # A half is always rounded up, 42.5 to 43. Python's round() goes to the
    # nearest even number: 42.5 to 42, but 43.5 to 44.
    yoga["power"] = int(keep_between(power, 0, 100) + 0.5)
    yoga["parts"] = parts
    yoga["adjustment"] = adjustment


def power_level(power: int) -> str:
    """Takes a power. Gives "strong", "medium" or "mild"."""
    if power >= STRONG_POWER:
        return "strong"
    if power >= MEDIUM_POWER:
        return "medium"
    return "mild"


# --- Active now ------------------------------------------------------------

def wakes_yoga(chart: Chart, lord: str, yoga: dict) -> bool:
    """Takes a dasha lord and a yoga. True if its period brings up the yoga.

    The lord must form the yoga. Rahu and Ketu form none themselves, so the
    planet they act for is used: the lord of the sign they sit in.
    """
    return planet_for_condition(chart, lord) in yoga["planets"]


def running_text(chart: Chart, lord: str, period: str) -> str:
    """Takes a dasha lord and "mahadasha" or "antardasha". Gives the reason."""
    text = f"the {lord} {period} is running"
    acts_for = planet_for_condition(chart, lord)
    if acts_for == lord:
        return text
    if acts_for in ("Sun", "Moon"):
        acts_for = f"the {acts_for}"
    return f"{text} ({lord} acts for {acts_for})"


def touch_texts(touched: dict) -> list[str]:
    """Takes {"Jupiter": (passed, aspected), "Saturn": ...}, lists of planets.

    Gives one clause for each slow planet that touches something, such as
    "Jupiter in the sky passes over your Moon and aspects your Sun and Mars".
    If both touch the same planets in the same way, they share one clause.
    """
    if touched["Jupiter"] == touched["Saturn"]:
        passed, aspected = touched["Jupiter"]
        if not passed and not aspected:
            return []
        what = touch_words(passed, aspected, "pass over", "aspect")
        return [f"Jupiter and Saturn in the sky both {what}"]
    clauses = []
    for slow, (passed, aspected) in touched.items():
        if passed or aspected:
            what = touch_words(passed, aspected, "passes over", "aspects")
            clauses.append(f"{slow} in the sky {what}")
    return clauses


def touch_words(
    passed: list[str], aspected: list[str], pass_over: str, aspect: str
) -> str:
    """Takes the touched planets and the two verbs. Gives "aspects your Sun"."""
    parts = []
    if passed:
        parts.append(f"{pass_over} your {join_words(passed)}")
    if aspected:
        parts.append(f"{aspect} your {join_words(aspected)}")
    if len(passed) > 1:
        return ", and ".join(parts)
    return " and ".join(parts)


def add_activity(chart: Chart, yoga: dict, now: datetime) -> None:
    """Takes a yoga with its power. Adds what makes it active at this time."""
    reasons = []
    extra = 0
    in_dasha = False
    running = chart.dasha.at(now)
    if running:
        maha, antar = running
        if wakes_yoga(chart, maha.lord, yoga):
            extra += MAHADASHA_EXTRA
            in_dasha = True
            reasons.append(running_text(chart, maha.lord, "mahadasha"))
        if wakes_yoga(chart, antar.lord, yoga):
            extra += ANTARDASHA_EXTRA
            in_dasha = True
            reasons.append(running_text(chart, antar.lord, "antardasha"))

    touched = {}
    for slow in SLOW_PLANETS:
        sky_sign = sign_on_date(slow, now)
        passed = []
        aspected = []
        for planet in yoga["planets"]:
            natal_sign = sign_of_planet(chart, planet)
            if sky_sign == natal_sign:
                passed.append(planet)
            elif reaches_sign(slow, sky_sign, natal_sign):
                aspected.append(planet)
        touched[slow] = (passed, aspected)
    touches = touch_texts(touched)
    if touches:
        extra += TRANSIT_EXTRA
        reasons.extend(touches)

    yoga["active_reasons"] = reasons
    yoga["in_dasha"] = in_dasha
    yoga["extra"] = extra
    yoga["power_now"] = None
    if yoga["power"] is not None:
        yoga["power_now"] = min(yoga["power"] + extra, 100)


def next_active_period(chart: Chart, yoga: dict, now: datetime) -> dict | None:
    """Gives the next antardasha that brings up the yoga, or None.

    That is one ruled by a forming planet, or by Rahu or Ketu acting for one.
    If a forming planet rules a coming mahadasha, its first antardasha counts,
    because that one has the same lord.
    """
    for maha in chart.dasha.mahadashas:
        for antar in maha.antardashas:
            if antar.start > now and wakes_yoga(chart, antar.lord, yoga):
                return {
                    "maha": maha.lord, "antar": antar.lord,
                    "start": antar.start, "end": antar.end,
                }
    return None


def end_of_turn(chart: Chart, yoga: dict, now: datetime) -> datetime | None:
    """Gives when the yoga stops being active, or None if it is not active.

    Periods that follow each other without a break count as one turn. A period
    belongs to it if its mahadasha or its antardasha wakes the yoga.
    """
    end = None
    for maha in chart.dasha.mahadashas:
        for antar in maha.antardashas:
            if antar.end <= now:
                continue
            if not (wakes_yoga(chart, maha.lord, yoga)
                    or wakes_yoga(chart, antar.lord, yoga)):
                return end
            end = antar.end
    return end


def rank_yogas(chart: Chart, now: datetime) -> list[dict]:
    """Takes a chart. Gives its yogas with power and activity, best first.

    Kemadruma has no power and always comes last.
    """
    yogas = find_yogas(chart)
    cancelled = cancelled_planets(yogas)
    for yoga in yogas:
        add_power(chart, yoga, cancelled)
        add_activity(chart, yoga, now)
        yoga["turn_end"] = end_of_turn(chart, yoga, now)
        yoga["next"] = next_active_period(chart, yoga, now)

    def place(yoga: dict) -> tuple:
        """Gives what the list is sorted by: power now, then power."""
        if yoga["power"] is None:
            return (-1, -1)
        return (yoga["power"] + yoga["extra"], yoga["power"])

    yogas.sort(key=place, reverse=True)
    return yogas
