"""Fixed rules about planets and houses, shared by the free questions.

Only tables and small look-ups. Schools differ on some of these, so the choice
made here is written next to each table.
"""

from .chart import Chart, Placement
from .constants import SIGN_LORDS, SIGNS
from .spouse_timing import ordinal

HOUSE_AREAS = {
    1: "self",
    2: "family and money",
    3: "effort and siblings",
    4: "home and mother",
    5: "study, children and love",
    6: "work, health routines and competition",
    7: "partner",
    8: "change and research",
    9: "luck and teachers",
    10: "career",
    11: "gains and friends",
    12: "expenses and time abroad",
}

# The whole sign counts as exalted, not only the exact degree. For the Moon and
# Mercury, see EXALTED_UNTIL. A planet is debilitated in the opposite sign.
EXALTED_IN = {
    "Sun": "Aries",
    "Moon": "Taurus",
    "Mars": "Capricorn",
    "Mercury": "Virgo",
    "Jupiter": "Cancer",
    "Venus": "Pisces",
    "Saturn": "Libra",
}

# The Moon and Mercury are exalted and moolatrikona in the same sign. They are
# exalted only up to this degree (Brihat Parashara Hora Shastra 3.51-53).
EXALTED_UNTIL = {"Moon": 3, "Mercury": 15}

# The sign, and the degrees where the moolatrikona part starts and ends (Brihat
# Parashara Hora Shastra 3.51-54). The rest of the sign is the planet's own.
MOOLATRIKONA = {
    "Sun": ("Leo", 0, 20),
    "Moon": ("Taurus", 3, 30),
    "Mars": ("Aries", 0, 12),
    "Mercury": ("Virgo", 15, 20),
    "Jupiter": ("Sagittarius", 0, 10),
    "Venus": ("Libra", 0, 15),
    "Saturn": ("Aquarius", 0, 20),
}

# The natural friendship table. A planet in neither list is neutral.
FRIENDS = {
    "Sun": ("Moon", "Mars", "Jupiter"),
    "Moon": ("Sun", "Mercury"),
    "Mars": ("Sun", "Moon", "Jupiter"),
    "Mercury": ("Sun", "Venus"),
    "Jupiter": ("Sun", "Moon", "Mars"),
    "Venus": ("Mercury", "Saturn"),
    "Saturn": ("Mercury", "Venus"),
}
ENEMIES = {
    "Sun": ("Venus", "Saturn"),
    "Moon": (),
    "Mars": ("Mercury",),
    "Mercury": ("Moon",),
    "Jupiter": ("Mercury", "Venus"),
    "Venus": ("Sun", "Moon"),
    "Saturn": ("Sun", "Moon", "Mars"),
}

# A planet this close to the Sun, in degrees, is combust. These are the
# Surya Siddhanta values. Mercury and Venus have a smaller one when retrograde.
COMBUST_WITHIN = {
    "Moon": 12,
    "Mars": 17,
    "Mercury": 14,
    "Jupiter": 11,
    "Venus": 10,
    "Saturn": 15,
}
COMBUST_WITHIN_RETROGRADE = {"Mercury": 12, "Venus": 8}

DIGNITY_NAMES = {
    "exalted": "exalted",
    "moolatrikona": "moolatrikona sign",
    "own": "own sign",
    "friend": "friend's sign",
    "neutral": "neutral sign",
    "enemy": "enemy's sign",
    "debilitated": "debilitated",
}


def with_the(planet: str) -> str:
    """Takes a planet. Gives it for the middle of a sentence: "the Sun"."""
    if planet in ("Sun", "Moon"):
        return f"the {planet}"
    return planet


def start_with_the(planet: str) -> str:
    """Takes a planet. Gives it for the start of a sentence: "The Sun"."""
    if planet in ("Sun", "Moon"):
        return f"The {planet}"
    return planet


def join_words(words: list[str]) -> str:
    """Takes ["a", "b", "c"]. Gives "a, b and c"."""
    if len(words) == 0:
        return ""
    if len(words) == 1:
        return words[0]
    first_words = ", ".join(words[:-1])
    return f"{first_words} and {words[-1]}"


def friendship(planet: str, other: str) -> str:
    """Takes two of the seven planets, Sun to Saturn.

    Gives how the first one sees the second: "friend", "neutral" or "enemy".
    """
    if other in FRIENDS[planet]:
        return "friend"
    if other in ENEMIES[planet]:
        return "enemy"
    return "neutral"


def is_exalted(planet: str, sign_index: int) -> bool:
    """Takes a planet, Sun to Saturn, and a sign. True if it is exalted there."""
    return SIGNS[sign_index] == EXALTED_IN[planet]


def is_debilitated(planet: str, sign_index: int) -> bool:
    """Takes a planet, Sun to Saturn, and a sign. True if debilitated there."""
    opposite_sign = (sign_index + 6) % 12
    return SIGNS[opposite_sign] == EXALTED_IN[planet]


def dignity(planet: str, sign_index: int, degree_in_sign: float) -> str:
    """Takes a planet, Sun to Saturn, and its place. Gives its sign dignity.

    The answer is one of the keys of DIGNITY_NAMES.
    """
    if is_exalted(planet, sign_index):
        exalted_until = EXALTED_UNTIL.get(planet, 30)
        if degree_in_sign < exalted_until:
            return "exalted"
    if is_debilitated(planet, sign_index):
        return "debilitated"

    moolatrikona_sign, start_degree, end_degree = MOOLATRIKONA[planet]
    if SIGNS[sign_index] == moolatrikona_sign:
        if start_degree <= degree_in_sign < end_degree:
            return "moolatrikona"

    sign_lord = SIGN_LORDS[sign_index]
    if sign_lord == planet:
        return "own"
    return friendship(planet, sign_lord)


def houses_ruled(chart: Chart, planet: str) -> list[int]:
    """Takes a chart and a planet. Gives the houses it rules from the lagna.

    Rahu and Ketu rule no sign, so they get an empty list.
    """
    lagna_sign = chart.lagna.point.sign_index
    houses = []
    for house in range(1, 13):
        sign_index = (lagna_sign + house - 1) % 12
        if SIGN_LORDS[sign_index] == planet:
            houses.append(house)
    return houses


def houses_touched(chart: Chart, planet: str) -> list[int]:
    """Takes a chart and a planet. Gives the houses it rules or sits in."""
    houses = houses_ruled(chart, planet)
    own_house = chart.planets[planet].house
    if own_house not in houses:
        houses.append(own_house)
    houses.sort()
    return houses


def areas_text(houses: list[int]) -> str:
    """Takes houses such as [2, 10]. Gives "family and money (2nd); career (10th)".

    Semicolons are used because the areas themselves hold commas and "and".
    """
    parts = []
    for house in houses:
        parts.append(f"{HOUSE_AREAS[house]} ({ordinal(house)})")
    return "; ".join(parts)


def ruling_text(chart: Chart, planet: str) -> str:
    """Takes a chart and a planet, Sun to Saturn.

    Gives words such as "rules your 2nd and 5th houses and sits in your 10th".
    """
    ruled = houses_ruled(chart, planet)
    house = chart.planets[planet].house

    names = []
    for number in ruled:
        names.append(ordinal(number))
    word = "house"
    if len(ruled) > 1:
        word = "houses"
    rules = f"rules your {join_words(names)} {word}"

    if ruled == [house]:
        return f"{rules} and sits in it"
    return f"{rules} and sits in your {ordinal(house)}"


def degrees_apart(first: float, second: float) -> float:
    """Takes two longitudes. Gives the shorter distance between them."""
    distance = abs(first - second) % 360
    if distance > 180:
        distance = 360 - distance
    return distance


def is_combust(planet: Placement, sun: Placement) -> bool:
    """Takes a planet and the Sun. Gives True if it is too close to the Sun."""
    if planet.name not in COMBUST_WITHIN:
        return False
    limit = COMBUST_WITHIN[planet.name]
    if planet.retrograde and planet.name in COMBUST_WITHIN_RETROGRADE:
        limit = COMBUST_WITHIN_RETROGRADE[planet.name]
    distance = degrees_apart(planet.point.longitude, sun.point.longitude)
    return distance <= limit


def count_houses(from_sign: int, to_sign: int) -> int:
    """Takes two signs, 0 to 11. Gives 1 for the same sign, 2 for the next..."""
    return (to_sign - from_sign) % 12 + 1


def points_word(total: float) -> str:
    """Takes 1 or 2.5. Gives "1 point" or "2.5 points"."""
    number = f"{total:g}"
    if total == 1 or total == -1:
        return f"{number} point"
    return f"{number} points"
