"""Paid report: money style, money strengths, leaks and income windows.

Rules, with their sources (BPHS is Brihat Parashara Hora Shastra, PD is
Phaladeepika):

1. The money houses are the 11th, 2nd, 9th and 5th (BPHS 11 and 34.2-7), with
   Jupiter and Venus as natural planets (PD 15.16 and 2.6).
2. The Dhana yogas come from vama/yogas.py, and 17 more old rules from
   vama/wealth_rules.py.
3. The D2 chart is the Hora of Parashara (vama/hora.py).
4. The 60 months are scored by vama/topic_timing.py, as for every topic.
5. The name of the money style, the leaks and the seven ways to earn are a
   modern method of our own. The points are in this file.

The report never names an amount, and never says what to buy or sell, or when.
The verses on hardship are not used.
"""

from datetime import datetime

from ..chart import Chart
from ..chart_rules import (
    aspects_house, condition, condition_text, link_text, lord_of_house,
    planets_in_house, reaches_sign, sign_of_house,
    sign_of_planet, sign_on_date, strength_total,
)
from ..constants import PLANET_NAMES, SIGN_LORDS, SIGNS
from ..drawing import Scene
from ..hora import MOON, SUN, calculate_hora
from ..navamsa import navamsa_sign_index
from ..planet_rules import count_houses, houses_ruled, join_words
from ..question_strength import score_planet
from ..spouse_timing import NODES, ordinal
from ..topic_timing import (
    GAP, JUPITER_HELPS, SATURN_HELPS, SATURN_SLOWS, Stretch, Timing,
    link_total, node_acts_for, one_decimal, topic_links, topic_timing,
    transit_points,
)
from ..wealth_rules import WEALTH_RULES, find_wealth_rules
from ..yogas import YOGA_TYPES, power_level, rank_yogas
from .base import (
    WORK_PRICE, ReportType, card, chapter, join_reasons, pick_focus,
    section, start_with_the, with_the,
)
from .book import (
    BAND_LOOKS, CONDITION_LOOKS, COUNT_WORDS, FITS, HOW_SCORED, area,
    best_links, capital, houses_text, in_paragraphs, names_text,
    shared_chapters, sign_name, unscored_place,
)
from .book_facts import book_facts, day_text
from .remedies import remedies_chapter
from .scenes import (
    BAND_FILLS, LEFT, SHORT_MONTHS, SHORT_PLANETS, band_legend, bars_scene,
)
from .support import Again, support_point
from .timing_words import (
    CLOSE_MARGIN, TINY, as_high_line, average_of, band_of, best_outside,
    best_months_of_year, coming_year, from_to, full_name, highest_months,
    is_even, is_quiet_second, lead_is_clear, low_support_line, main_run,
    maha_change_lines, maha_change_points,
    months_text, nearest_stretch, next_good_run, next_year_line, number_text,
    overlaps, run_is_quieter, runs_in,
    rivals, score_range, sooner_note, span_is_wider, span_places,
    stretch_band,
    strongest_is_soon, total_of, window_roles,
)
from .topics.wealth import (
    ANCHOR_CLIENTS, BEST_HOUSE, BEST_PLANET, CAREFUL_STEPS, DASHA_WORDS,
    ELEMENT_WORDS, ELEMENTS, ELEVENTH_LORD_HARD, FEW_HORAS, GOOD_STEPS,
    HORA_LEVELS, HORA_WORDS, INCOME_BY_LORD, INCOME_STYLES,
    JUPITER_QUIET_STAY, JUPITER_QUIET_YEAR, LIGHT_HOUSE, LORD_WORDS,
    MONEY_STYLES, MORE_OUT, PLENTY_WORDS, ROOF_IDEA, SAVING_BY_SIGN,
    SECOND_LORD_HARD, SPENDING, TOPIC, WEAK_PLENTY, YEAR_IDEAS,
)

# The owner of the site asked for this sentence word for word, near the top and
# at the end.
NOT_ADVICE = "Not financial advice. No buy, sell, loan or investment timing."

MAIN_HOUSE = 11
MONEY_HOUSES = (11, 2, 9, 5)
ROOM_NAMES = {11: "Income", 2: "Savings", 9: "Fortune", 5: "Judgement"}
HARD_HOUSES = (6, 8, 12)
YEARS = 5
# From this many of the seven planets on, one hora has the clear majority. With
# 4 and 3 planets it is a blend.
CLEAR_HORA = 5
MANY_HORAS = 6  # planets that do well in their hora
FEW_HORA = 2
MOST_PERIODS = 6  # antardashas with a card of their own
MOST_LEAKS = 5
MOST_MONTHS = 3  # of the six in a window, for a planet to be named
CLOSE_TIE = 0.6  # of the points of the planet with the most ties to income
FAIR_TIE = 0.3
MOST_STYLE_CARDS = 4
FAIR_AVERAGE = 4.0  # below this a steady window is called modest
NUMBER_WORDS = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six",
                7: "seven"}
AVERAGE_POINTS = 25  # below this a house "needs more effort" (PD 24.37)
# A year in which Jupiter touches the 2nd or 11th house in at least this many
# of its twelve months is a "Jupiter year" for the tone of its card.
JUPITER_YEAR = 6
# The tone of a year card, by the band of the year for this person. A quieter
# year that is also a Jupiter year gets the "contacts" tone instead.
BAND_TONES = {"stronger": "good", "ordinary": "steady", "quieter": "careful"}
# Where each named window of timing_words.window_roles is kept in the facts.
WINDOW_KEYS = {"strongest": "strongest", "another": "another",
               "quiet": "quiet", "least": "quiet"}
SHORT_KEY_POINT = 120  # the longest key point, in characters
LONGEST_MONTHS = 35  # the longest names of months in a key point

# The 19 old rules in four groups, in the order of the drawing. The last two
# are the Dhana yogas of vama/yogas.py.
RULE_GROUPS = (
    ("Savings, the 2nd house", (
        "second_lord_well_placed", "benefic_in_second", "jupiter_second",
        "second_lord_dignified", "second_lord_in_lagna",
    )),
    ("Income, the 11th house", (
        "eleventh_lord_well_placed", "eleventh_with_benefic",
        "eleventh_in_second", "sav_order", "exchange_1_11",
    )),
    ("Fortune, the 9th house", (
        "ninth_lord_in_ninth", "jupiter_ninth", "three_in_ninth",
        "jupiter_moon_venus",
    )),
    ("Links between them", (
        "join_2_11", "second_angle_eleventh_trine", "exchange_2_9", "dhana",
        "dhana_special",
    )),
)
DHANA = ("dhana", "dhana_special")
DHANA_RULES = {
    "dhana": "The 5th or 9th lord shares a sign with the 2nd or 11th lord, or "
             "the 2nd and 11th lords exchange signs (Dhana yoga)",
    "dhana_special": "One of fourteen special Dhana yogas around the 1st or "
                     "5th house",
}

# --- Points for the seven ways to earn (modern method) ---
STYLE_CONDITION = {"strong": 3, "medium": 1, "weak": 0}
STYLE_LIVELIHOOD = 3  # rules the D9 sign of the 10th lord (PD 5.1-8)
STYLE_TOUCH = 2  # rules, sits in or aspects the 2nd or 11th house
STYLE_LORD_THERE = 2  # the 2nd or 11th lord sits in one of its two houses
STYLE_HOUSE = 1  # one of its houses has 30 points or more
STRONG_POINTS = 30  # in the sarvashtakavarga (PD 24.37)

# --- How clear a leak is ---
CLEAR_SIGN = 3
SOME_SIGN = 2
MILD_SIGN = 1
LEAK_TAGS = {
    CLEAR_SIGN: ("clear sign", "careful"), SOME_SIGN: ("some sign", "steady"),
    MILD_SIGN: ("mild sign", "plain"),
}


# --- Calculation: rooms and doors ------------------------------------------

def find_doors(chart: Chart) -> list[dict]:
    """Takes a chart. Gives the six pairs of money houses and their links.

    "how" says how the two lords are linked, or is "". One planet that rules
    both houses counts as a link.
    """
    doors = []
    for place, first in enumerate(MONEY_HOUSES):
        for second in MONEY_HOUSES[place + 1:]:
            doors.append({
                "houses": (first, second),
                "how": link_text(chart, first, second),
            })
    return doors


def open_doors(facts: dict) -> list[dict]:
    """Takes the facts. Gives the pairs of money houses that are linked."""
    result = []
    for door in facts["doors"]:
        if door["how"]:
            result.append(door)
    return result


# --- Calculation: the money style and D2 -----------------------------------

def style_facts(chart: Chart) -> dict:
    """Takes a chart. Gives its money style and what it is made of.

    The element of the sign on the 2nd house is joined with the half of D2 in
    which most of the seven planets stand. This is a modern method.
    """
    hora = calculate_hora(chart)
    in_sun = []
    in_moon = []
    for planet in hora.planets:
        if planet.name in NODES:
            continue
        if planet.hora == SUN:
            in_sun.append(planet.name)
        else:
            in_moon.append(planet.name)
    side = "both"
    if len(in_sun) >= CLEAR_HORA:
        side = SUN
    elif len(in_moon) >= CLEAR_HORA:
        side = MOON

    second_sign = sign_of_house(chart, 2)
    element = ELEMENTS[second_sign % 4]
    name, text, habit = MONEY_STYLES[(element, side)]
    return {
        "hora": hora, "in_sun": in_sun, "in_moon": in_moon, "side": side,
        "element": element, "second_sign": SIGNS[second_sign],
        "name": name, "text": text, "habit": habit,
    }


# --- Calculation: the ways to earn -----------------------------------------

def touch_words(chart: Chart, planet: str) -> str:
    """Takes a planet. Says how it touches the 2nd or 11th house, or ""."""
    for house in (11, 2):
        name = f"your {ordinal(house)} house"
        if lord_of_house(chart, house) == planet:
            return f"rules {name}"
        if chart.planets[planet].house == house:
            return f"sits in {name}"
    for house in (11, 2):
        if aspects_house(chart, planet, house):
            return f"aspects your {ordinal(house)} house"
    return ""


def score_style(chart: Chart, planet: str, points: dict[int, int]) -> dict:
    """Takes the planet of a way to earn. Gives its points and the reasons.

    points are the sarvashtakavarga points of the houses.
    """
    style = INCOME_STYLES[planet]
    reasons = []  # (points, words)
    level = condition(chart, planet)
    if STYLE_CONDITION[level]:
        reasons.append((
            STYLE_CONDITION[level],
            f"{start_with_the(planet)} is {level} in your chart",
        ))
    tenth_lord = lord_of_house(chart, 10)
    d9_sign = navamsa_sign_index(chart.planets[tenth_lord].point.longitude)
    if SIGN_LORDS[d9_sign] == planet:
        reasons.append((
            STYLE_LIVELIHOOD,
            f"{start_with_the(planet)} rules {sign_name(SIGNS[d9_sign])}, "
            "where your 10th lord stands in D9",
        ))
    touch = touch_words(chart, planet)
    if touch:
        reasons.append((STYLE_TOUCH, f"{start_with_the(planet)} {touch}"))
    for house in (2, 11):
        lord = lord_of_house(chart, house)
        place = chart.planets[lord].house
        if place in style["houses"]:
            reasons.append((
                STYLE_LORD_THERE,
                f"{start_with_the(lord)}, your {ordinal(house)} lord, sits in "
                f"your {ordinal(place)} house",
            ))
    for house in style["houses"]:
        if points[house] >= STRONG_POINTS:
            reasons.append((
                STYLE_HOUSE,
                f"your {ordinal(house)} house has {points[house]} points",
            ))
    total = 0
    for worth, _ in reasons:
        total += worth
    # The reason with the most points comes first.
    reasons.sort(key=lambda reason: -reason[0])
    return {
        "planet": planet, "name": style["name"], "points": total,
        "reasons": reasons, "strength": strength_total(chart, planet),
    }


def score_styles(chart: Chart, points: dict[int, int]) -> list[dict]:
    """Takes a chart. Gives the seven ways to earn, the best one first.

    With equal points, the one with the stronger planet comes first. The text
    still calls them equal.
    """
    rows = []
    for planet in INCOME_STYLES:
        rows.append(score_style(chart, planet, points))
    rows.sort(key=lambda row: (row["points"], row["strength"]), reverse=True)
    return rows


# --- Calculation: strengths and leaks --------------------------------------

def money_planets(chart: Chart) -> list[str]:
    """Gives the lords of the four money houses, Jupiter and Venus."""
    names = []
    for house in MONEY_HOUSES:
        names.append(lord_of_house(chart, house))
    names.extend(("Jupiter", "Venus"))
    return list(dict.fromkeys(names))


def leak(
    parts: tuple[str, str, str], weight: int, why: str, more: str = ""
) -> dict:
    """Takes a title, a text and a habit. Gives the entry of one leak."""
    title, text, habit = parts
    return {
        "title": title, "text": text, "habit": habit, "weight": weight,
        "why": why, "more": more,
    }


def find_leaks(chart: Chart, points: dict[int, int], hora) -> list[dict]:
    """Takes a chart. Gives the money leaks to watch, the clearest one first.

    This is a modern method. The houses of effort and expense are classical,
    but the old verses on hardship are not used.
    """
    leaks = []
    second = lord_of_house(chart, 2)
    eleventh = lord_of_house(chart, 11)
    house = chart.planets[second].house
    if house in HARD_HOUSES:
        leaks.append(leak(
            SECOND_LORD_HARD[house], CLEAR_SIGN,
            f"2nd lord {second} in the {ordinal(house)} house",
        ))
    # In two lagnas one planet rules both houses. It is only named once.
    house = chart.planets[eleventh].house
    if house in HARD_HOUSES and eleventh != second:
        leaks.append(leak(
            ELEVENTH_LORD_HARD[house], CLEAR_SIGN,
            f"11th lord {eleventh} in the {ordinal(house)} house",
        ))
    if points[12] > points[11]:
        leaks.append(leak(
            MORE_OUT, CLEAR_SIGN,
            f"support count of the 12th house {points[12]}, of the 11th "
            f"{points[11]}",
        ))

    in_twelfth = planets_in_house(chart, 12)
    for name in in_twelfth[:2]:
        leaks.append(leak(
            SPENDING[name], SOME_SIGN,
            f"{start_with_the(name)} in the 12th house",
        ))
    if not in_twelfth:
        lord = lord_of_house(chart, 12)
        leaks.append(leak(
            SPENDING[lord], MILD_SIGN,
            f"{start_with_the(lord)} rules the 12th house, which is empty",
        ))

    for name in ("Jupiter", "Venus"):
        if condition(chart, name) == "weak":
            leaks.append(leak(
                WEAK_PLENTY[name], SOME_SIGN, condition_text(chart, name)
            ))

    lowest = min(points[house] for house in MONEY_HOUSES)
    lightest = []
    for house in MONEY_HOUSES:
        if points[house] == lowest:
            lightest.append(house)
    weight = MILD_SIGN
    if lowest < AVERAGE_POINTS:
        weight = SOME_SIGN
    more = ""
    if len(lightest) > 1:
        more = (
            f"The {houses_text(lightest[1:])} "
            f"{'has' if len(lightest) == 2 else 'have'} just as few."
        )
    leaks.append(leak(
        LIGHT_HOUSE[lightest[0]], weight,
        f"{ordinal(lightest[0])} house with a support count of {lowest}, "
        "where 28 is average",
        more,
    ))
    if len(hora.doing_well()) <= FEW_HORA:
        leaks.append(leak(
            FEW_HORAS, MILD_SIGN,
            f"{len(hora.doing_well())} of 7 planets in a hora they like",
        ))
    leaks.sort(key=lambda item: -item["weight"])
    return leaks[:MOST_LEAKS]


def rule_numbers() -> dict[str, int]:
    """Gives the number of each old rule, 1 to 19, as in the drawing."""
    numbers = {}
    for _, rule_ids in RULE_GROUPS:
        for rule_id in rule_ids:
            numbers[rule_id] = len(numbers) + 1
    return numbers


# --- Calculation: the five years -------------------------------------------

def jupiter_visits(chart: Chart, sky_sign: int) -> list[str]:
    """Takes a sign. Says what Jupiter does from there to the two doors.

    The doors are the 11th house of income and the 2nd of savings. Jupiter can
    pass through one of them and aspect the other. Modern practice, leaning on
    PD 16.31-32.
    """
    words = []
    for house in (11, 2):
        target = sign_of_house(chart, house)
        if sky_sign == target:
            words.append(f"passes through your {ordinal(house)} house")
        elif reaches_sign("Jupiter", sky_sign, target):
            words.append(f"aspects your {ordinal(house)} house")
    return words


def year_tone(band: str, jupiter_months: int) -> str:
    """Takes the band of a year and the number of its months in which
    Jupiter touches the 2nd or 11th house. Gives the tone of its card:
    "good", "steady", "careful" or "contacts".

    A quieter year in which Jupiter touches a money house in at least
    JUPITER_YEAR months is read as a year of openings through contacts and
    small wins, never as a year to sit out. Our own wording rule, a modern
    method: the score and Jupiter are read together.
    """
    if band == "quieter" and jupiter_months >= JUPITER_YEAR:
        return "contacts"
    return BAND_TONES[band]


def year_rows(chart: Chart, timing: Timing) -> list[dict]:
    """Takes the 60 months. Gives the five years with their averages.

    "band" compares the average of the year with all the months of the
    report (timing_words), and "bands" counts the months of each band.
    """
    rows = []
    for number in range(YEARS):
        months = timing.months[number * 12:number * 12 + 12]
        total = 0
        visited = []
        counts = {"stronger": 0, "ordinary": 0, "quieter": 0}
        for month in months:
            total += month.score
            counts[band_of(timing, month.score)] += 1
            sky_sign = sign_on_date("Jupiter", month.month.middle)
            visited.append(bool(jupiter_visits(chart, sky_sign)))
        average = one_decimal(total / len(months))
        band = band_of(timing, total / len(months))
        rows.append({
            "number": number + 1, "months": months, "average": average,
            "band": band, "bands": counts,
            "tone": year_tone(band, sum(visited)),
            "dates": f"{months[0].month} to {months[-1].month}",
            "visited": visited,
        })
    return rows


def best_years(facts: dict) -> list[dict]:
    """Gives the year with the highest average, or all that share it."""
    highest = max(year["average"] for year in facts["years"])
    result = []
    for year in facts["years"]:
        if year["average"] == highest:
            result.append(year)
    return result


def sky_counts(chart: Chart, planet: str, months: tuple) -> dict:
    """Takes Jupiter or Saturn and some months. Counts what it adds to them.

    "helps", "slows" and "touches" are numbers of months. The two lists are the
    places from the Moon that help and that slow.
    """
    counts = {"helps": 0, "slows": 0, "touches": 0, "help_places": [],
              "slow_places": []}
    moon = sign_of_planet(chart, "Moon")
    for month in months:
        middle = month.month.middle
        place = count_houses(moon, sign_on_date(planet, middle))
        from_moon = 0
        places = []
        if planet == "Jupiter" and place in JUPITER_HELPS:
            from_moon = 1
        elif planet == "Saturn" and place in SATURN_HELPS:
            from_moon = 1
        elif planet == "Saturn" and place in SATURN_SLOWS:
            from_moon = -1
        if from_moon == 1:
            counts["helps"] += 1
            places = counts["help_places"]
        if from_moon == -1:
            counts["slows"] += 1
            places = counts["slow_places"]
        if from_moon and place not in places:
            places.append(place)
        # The rest of the points is for touching the 11th house or its lord.
        if transit_points(chart, planet, middle, MAIN_HOUSE) > from_moon:
            counts["touches"] += 1
    return counts


def window_facts(chart: Chart, book: dict, stretch: Stretch) -> dict:
    """Takes a window. Gives what stands behind it: its dasha lords, the
    antardasha lord in its middle and what Jupiter and Saturn add.
    """
    months = book["timing"].months
    inside = months[stretch.first:stretch.first + stretch.length]
    lords = []
    for month in inside:
        running = chart.dasha.at(month.month.middle)
        if running:
            for period in running:
                if period.lord not in lords:
                    lords.append(period.lord)
    middle = inside[len(inside) // 2].month.middle
    running = chart.dasha.at(middle)
    antar = ""
    if running:
        antar = running[1].lord
    return {
        "stretch": stretch, "lords": lords, "antar": antar,
        "Jupiter": sky_counts(chart, "Jupiter", inside),
        "Saturn": sky_counts(chart, "Saturn", inside),
    }


def all_windows(chart: Chart, book: dict) -> dict[str, dict]:
    """Gives the named windows of the book with their facts.

    The windows are those of timing_words.window_roles, the same ones that
    the shared chapters, the key points and the drawings name. The keys
    are "strongest", "another" and "quiet" (the quietest or the least
    supported stretch). A window that the book does not name is missing:
    "another" when every other six months overlap the strongest stretch,
    "quiet" when the months are even.
    """
    windows = {}
    for role in window_roles(book["timing"], book["topic"].names):
        key = WINDOW_KEYS[role["role"]]
        windows[key] = {
            **window_facts(chart, book, role["stretch"]), "role": role,
        }
    return windows


def period_rows(chart: Chart, book: dict) -> list[dict]:
    """Gives the antardashas of the five years with what their lords rule.

    "from_maha" is the place of the antardasha lord counted from the mahadasha
    lord (PD 20.29). A lord that comes twice is only shown the first time.
    """
    rows = []
    seen = []
    for period in book["antardashas"]:
        lord = period["lord"]
        # A period that ends in the first month is as good as over.
        if period["runs_now"] and period["last"] == 0:
            continue
        if lord in seen or len(rows) == MOST_PERIODS:
            continue
        seen.append(lord)
        acts_for = ""
        if lord in NODES:
            acts_for = node_acts_for(chart, book["links"], lord)[0]
        rows.append({
            **period, "ruled": houses_ruled(chart, lord),
            "house": chart.planets[lord].house,
            "condition": condition(chart, lord), "acts_for": acts_for,
            "from_maha": count_houses(
                sign_of_planet(chart, period["maha"]),
                sign_of_planet(chart, lord),
            ),
        })
    return rows


def yoga_rows(chart: Chart, now: datetime) -> list[dict]:
    """Gives the Dhana yogas of the chart, with power and dates as texts."""
    rows = []
    for yoga in rank_yogas(chart, now):
        if yoga["id"] not in DHANA:
            continue
        when = ""
        if yoga["turn_end"]:
            when = (
                f"The yoga of {names_text(yoga['planets'])} has its turn now, "
                f"until {day_text(chart, yoga['turn_end'])}."
            )
        elif yoga["next"]:
            start = day_text(chart, yoga["next"]["start"])
            end = day_text(chart, yoga["next"]["end"])
            when = (
                f"The yoga of {names_text(yoga['planets'])} has its next turn "
                f"from {start} to {end}, in the antardasha of "
                f"{with_the(yoga['next']['antar'])}."
            )
        rows.append({
            "id": yoga["id"], "planets": yoga["planets"], "how": yoga["how"],
            "power": yoga["power"], "level": power_level(yoga["power"]),
            "when": when,
        })
    return rows


def stay_places(timing: Timing, stay: dict) -> tuple[int, int]:
    """Takes a stay of Jupiter. Gives the places of the first and the last
    month of the report that it overlaps.

    "from" and "to" of a stay count months from the first month of the
    report, so a stay from 2.4 to 5.1 overlaps the months 2 to 5.
    """
    first = max(0, int(stay["from"]))
    last = min(len(timing.months) - 1, int(stay["to"] - TINY))
    return first, last


def stay_band(timing: Timing, stay: dict) -> str:
    """Takes a stay of Jupiter. Gives the band of the months it overlaps:
    "stronger", "ordinary" or "quieter" for this person.
    """
    first, last = stay_places(timing, stay)
    scores = []
    for month in timing.months[first:last + 1]:
        scores.append(month.score)
    if not scores:
        return "ordinary"
    return band_of(timing, sum(scores) / len(scores))


def visit_rows(chart: Chart, book: dict) -> list[dict]:
    """Gives each stay of Jupiter in a sign, which money door it touches
    and the band of the months it overlaps.
    """
    rows = []
    for stay in book["slow"]["Jupiter"]:
        if stay["is_over"]:
            continue
        rows.append({
            **stay, "words": jupiter_visits(chart, stay["sign"]),
            "band": stay_band(book["timing"], stay),
        })
    return rows


def most_tied(links: dict) -> list[str]:
    """Takes the ties to income of the nine planets. Gives the planet with
    the most points, or all that share them, in the order of PLANET_NAMES.
    """
    most = max(link_total(links[name]) for name in PLANET_NAMES)
    names = []
    for name in PLANET_NAMES:
        if link_total(links[name]) == most:
            names.append(name)
    return names


def calculate(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the time. Gives all facts of the report."""
    timing = topic_timing(chart, now, TOPIC.rules)
    links = topic_links(chart, TOPIC.rules)
    book = book_facts(
        chart, now, TOPIC, timing, links,
        again=Again(lambda other: topic_timing(other, now, TOPIC.rules)),
    )
    points = {}
    for row in book["points"]:
        points[row["house"]] = row["points"]
    rooms = {}
    for house in book["houses"]:
        rooms[house["house"]] = house

    twelfth = lord_of_house(chart, 12)
    style = style_facts(chart)
    yogas = yoga_rows(chart, now)
    rules = find_wealth_rules(chart)
    met = []
    for rule in [*rules, *yogas]:
        if rule["id"] not in met:
            met.append(rule["id"])
    strongest = max(
        money_planets(chart), key=lambda name: strength_total(chart, name)
    )
    plenty = {}
    for name in ("Jupiter", "Venus"):
        plenty[name] = {
            **score_planet(chart, name), "condition": condition(chart, name),
            "touch": touch_words(chart, name),
        }
    return {
        "book": book, "timing": timing, "points": points, "rooms": rooms,
        "doors": find_doors(chart), "style": style, "plenty": plenty,
        "rules": rules, "yogas": yogas, "met": met,
        "strongest": strongest,
        "strongest_text": condition_text(chart, strongest),
        "most_ties": most_tied(links),
        "leaks": find_leaks(chart, points, style["hora"]),
        "twelfth_lord": (twelfth, chart.planets[twelfth].house),
        "styles": score_styles(chart, points),
        "years": year_rows(chart, timing),
        "windows": all_windows(chart, book),
        "periods": period_rows(chart, book),
        "visits": visit_rows(chart, book),
    }


# --- Drawings --------------------------------------------------------------

def map_scene(facts: dict) -> dict:
    """Draws the four money houses as rooms, with a line for each link."""
    scene = Scene(312)
    wide = 120
    tall = 70
    centres = {9: (160, 40), 5: (66, 152), 11: (254, 152), 2: (160, 264)}
    number = 0
    for door in facts["doors"]:
        first, second = door["houses"]
        if not door["how"]:
            scene.line(*centres[first], *centres[second], "line-dots", 2)
    for door in facts["doors"]:
        first, second = door["houses"]
        if door["how"]:
            scene.line(*centres[first], *centres[second], "line-marigold", 6,
                       "trace", number * 2)
            number += 1
    texts = []
    for place, (house, (x, y)) in enumerate(centres.items()):
        room = facts["rooms"][house]
        look = "pale"
        if house == MAIN_HOUSE:
            look = "marigold"
        left = x - wide / 2
        top = y - tall / 2
        scene.box(left, top, wide, tall, look, 10)
        # The lord of the room, with its short name under it.
        scene.planet(room["lord"], left + 23, y - 8, 26, "pop", place + 2)
        scene.words(left + 23, y + 24, SHORT_PLANETS[room["lord"]], 13,
                    bold=True)
        scene.words(left + 44, top + 22, ROOM_NAMES[house], 14, bold=True,
                    side="start")
        scene.words(left + 44, top + 40, f"{ordinal(house)} house",
                    side="start")
        scene.words(left + 44, top + 58, f"support {room['points']}",
                    side="start")
        texts.append(
            f"{ROOM_NAMES[house]}, {ordinal(house)} house: lord "
            f"{room['lord']}, support count {room['points']}"
        )
    scene.circle(160, 152, 25, "white", 1.5, "pop", 8)
    scene.circle(160, 152, 25, "line-ink", 1.5, "trace", 8)
    scene.words(160, 151, f"{number} of 6", 14, bold=True)
    scene.words(160, 166, "open")
    return scene.finish(
        "map", "Your four money houses",
        "Four rooms with the planet that rules each, by its short name. The "
        "support count of a house comes from the sarvashtakavarga; 28 is the "
        "average.",
        f"{'. '.join(texts)}. {number} of 6 pairs are linked.",
        legend=[
            ("line-marigold", "An open door: the two lords are linked"),
            ("line-dots", "The two lords work apart"),
            ("marigold", "Income, the main room"),
        ],
    )


def hora_scene(facts: dict) -> dict:
    """Draws D2: the Sun's half as day and the Moon's half as night."""
    hora = facts["style"]["hora"]
    columns = []
    for half in (SUN, MOON):
        names = []
        if hora.lagna == half:
            names.append("Lagna")
        names.extend(hora.in_hora(half))
        columns.append((half, names))
    rows = max((len(names) + 1) // 2 for _, names in columns)
    height = 52 + rows * 56
    scene = Scene(height)
    well = hora.doing_well()
    texts = []
    for number, (half, names) in enumerate(columns):
        left = 6 + number * 157
        look = "pale" if half == SUN else "night"
        ink = "text" if half == SUN else "light"
        scene.box(left, 4, 151, height - 8, look, 12)
        scene.words(left + 75, 26, f"The {half}'s hora", 15, ink, bold=True)
        for place, name in enumerate(names):
            x = left + 38 + place % 2 * 75
            y = 58 + place // 2 * 56
            step = place + number * 2
            if name == "Lagna":
                scene.circle(x, y, 13, "line-red", 2.5, "trace", step)
                scene.words(x, y + 5, "1", 14, ink, bold=True)
            else:
                scene.planet(name, x, y, 26, "pop", step)
            if name in well:
                scene.circle(x, y, 17, "line-marigold", 3, "trace", step + 1)
            scene.words(x, y + 31, name, 13, ink)
        texts.append(f"The {half}'s hora: {', '.join(names) or 'empty'}")
    return scene.finish(
        "hora", "Your D2 chart: day side and night side",
        "The Hora chart has only two halves: the Sun's half in pale gold and "
        "the Moon's half filled.",
        f"{'. '.join(texts)}. In a half they like: {', '.join(well)}.",
        legend=[
            ("line-marigold", "A planet in the half it likes"),
            ("line-red", "Your lagna, marked 1"),
        ],
    )


def ledger_scene(facts: dict) -> dict:
    """Draws the points of Jupiter and Venus like two pages of a cash book."""
    lines = 0
    for planet in facts["plenty"].values():
        lines += len(planet["parts"])
    height = 2 * 78 + lines * 24 + 6
    scene = Scene(height)
    top = 2
    texts = []
    step = 0
    for name, planet in facts["plenty"].items():
        tall = 70 + len(planet["parts"]) * 24
        scene.box(4, top, 312, tall, "paper", 8)
        scene.planet(name, 28, top + 22, 30, "pop", step)
        scene.words(52, top + 27, name, 16, bold=True, side="start")
        scene.words(306, top + 27, planet["condition"], 14, "muted",
                    side="end")
        y = top + 44
        for part in planet["parts"]:
            step += 1
            scene.line(14, y, 306, y, "line-soft", 1)
            reason = capital(part["reason"].replace("Cancer",
                                                    "Karka (Cancer)"))
            scene.words(14, y + 17, reason, side="start")
            # The bar shows the same number: to the right is a gain.
            length = abs(part["points"]) * 5
            if part["points"] > 0:
                scene.box(252, y + 7, length, 10, "marigold", 2, "stretch",
                          step)
            elif part["points"] < 0:
                scene.box(252, y + 7, length, 10, "field", 2, "stretch", step)
            scene.words(306, y + 17, part["points_text"], bold=True,
                        side="end")
            y += 24
        scene.line(14, y, 306, y, "line-ink", 1.5, "trace", step)
        scene.words(14, y + 18, "Balance", 14, bold=True, side="start")
        scene.words(306, y + 18, planet["total_text"], 15, bold=True,
                    side="end")
        texts.append(f"{name}: {planet['total_text']}, {planet['condition']}")
        top += tall + 8
    return scene.finish(
        "plenty", "The cash book of Jupiter and Venus",
        "Each line is one part of the strength of the planet, and the "
        "balance is its strength in total.",
        f"{'. '.join(texts)}.",
        legend=[
            ("marigold", "Adds strength"), ("field", "Costs strength"),
        ],
    )


def coins_scene(facts: dict) -> dict:
    """Draws the 19 old rules as coins. Those of the chart are yellow."""
    numbers = rule_numbers()
    scene = Scene(len(RULE_GROUPS) * 66)
    present = []
    for row, (title, rule_ids) in enumerate(RULE_GROUPS):
        top = row * 66
        scene.words(LEFT, top + 16, title, 14, bold=True, side="start")
        for place, rule_id in enumerate(rule_ids):
            x = 30 + place * 62
            y = top + 42
            number = numbers[rule_id]
            if rule_id in facts["met"]:
                present.append(number)
                step = min(len(present), 12)
                scene.circle(x, y, 17, "marigold", 1.5, "pop", step)
                scene.circle(x, y, 13, "line-ink", 1.2, "trace", step)
                scene.words(x, y + 5, str(number), 14, bold=True)
            else:
                scene.circle(x, y, 17, "soft", 1.5)
                scene.words(x, y + 5, str(number), 14, "muted")
    named = join_words([str(number) for number in present]) or "none"
    return scene.finish(
        "strengths", "Nineteen old rules, as coins",
        "One coin for each rule. The numbers are explained in the last "
        "chapter.",
        f"Rules found in this chart: {named}.",
        legend=[
            ("marigold", "A rule that your chart fulfils"),
            ("soft", "A rule that it does not"),
        ],
    )


def stacks_scene(facts: dict) -> dict:
    """Draws what comes in, stays and goes out as three stacks of coins."""
    scene = Scene(218)
    floor = 164
    texts = []
    for number, (house, name) in enumerate((
        (11, "Comes in"), (2, "Stays"), (12, "Goes out"),
    )):
        x = 58 + number * 102
        points = facts["points"][house]
        look = "field" if house == 12 else "marigold"
        # One coin stands for two points.
        for coin in range(round(points / 2)):
            scene.box(x - 32, floor - 5 * (coin + 1), 64, 4, look, 2, "fade",
                      coin // 2)
        top = floor - 5 * round(points / 2)
        scene.words(x, top - 8, str(points), 17, bold=True)
        scene.words(x, floor + 20, name, 14, bold=True)
        scene.words(x, floor + 38, f"{ordinal(house)} house", look="muted")
        texts.append(
            f"{name}, {ordinal(house)} house: support count {points}"
        )
    # The line of the average runs between the stacks only. Then it never
    # crosses the number on top of a small stack.
    average = floor - 5 * 14
    for left, right in ((10, 24), (92, 126), (194, 228), (296, 310)):
        scene.line(left, average, right, average, "line-dots", 2)
    scene.line(LEFT, floor, 310, floor, "line-ink", 1.5)
    return scene.finish(
        "leaks", "What comes in, what stays, what goes out",
        "The support count of three houses in the sarvashtakavarga, one "
        "coin for two.",
        f"{', '.join(texts)}.",
        legend=[
            ("marigold", "Comes in or stays"), ("field", "Goes out"),
            ("line-dots", "The average, 28"),
        ],
    )


def calendar_scene(facts: dict) -> dict:
    """Draws the 60 months as tiles, one row for each year.

    Each tile is filled by the band of its month for this person, as the
    bars of the income timeline are.
    """
    scene = Scene(204)
    start = 58
    wide = 18
    texts = []
    timing = facts["timing"]
    first = timing.months[0].month
    for place in range(12):
        letter = SHORT_MONTHS[(first + place).month - 1][0]
        scene.words(start + place * wide + wide / 2, 16, letter, bold=True)
    for row, year in enumerate(facts["years"]):
        top = 24 + row * 36
        scene.words(LEFT, top + 20, f"Year {year['number']}", side="start")
        for place, month in enumerate(year["months"]):
            x = start + place * wide
            step = row + place // 2
            scene.box(x + 1.5, top + 1, wide - 3, 28,
                      BAND_FILLS[band_of(timing, month.score)], 4, "fade",
                      step)
            if year["visited"][place]:
                scene.circle(x + wide / 2, top + 15, 4, "marigold", 1, "pop",
                             step + 1)
        scene.words(312, top + 20, number_text(year["average"]), 15,
                    bold=True, side="end")
        texts.append(f"Year {year['number']}, {year['dates']}: "
                     f"{number_text(year['average'])} of 10")
    scene.box(start, 24, wide, 30, "soft", 5)
    scene.line(start + 2, 57, start + wide - 2, 57, "line-red", 3, "trace", 0)
    return scene.finish(
        "years", "Sixty months of income weather",
        "Each tile is one month, compared with your own range. The number is "
        "the average of the year, out of 10.",
        f"{'. '.join(texts)}.",
        legend=[
            *band_legend(facts["book"]["topic"].names),
            ("marigold", "Jupiter reaches your 2nd or 11th house"),
            ("line-red", "This month"),
        ],
    )


# --- Chapter 1: your answer ------------------------------------------------

# How the strongest stretch is described, by its band for this person.
BEST_BANDS = {
    "stronger": "That is clearly above most of your months, so a step you "
                "have prepared may find it easier there.",
    "ordinary": "Measured against your own range this is ordinary support, so "
                "good preparation counts for more than the date.",
    "quieter": "Even this stretch is quiet for you, so treat the dates as a "
               "loose guide and rely on preparation.",
}


def years_text(years: list[dict]) -> str:
    """Takes one or more years. Gives "Year 2" or "Years 2 and 4"."""
    numbers = []
    for year in years:
        numbers.append(str(year["number"]))
    if len(numbers) == 1:
        return f"Year {numbers[0]}"
    return f"Years {join_words(numbers)}"


def top_styles(facts: dict) -> list[dict]:
    """Gives the way to earn with the most points, or all that share it."""
    result = []
    for row in facts["styles"]:
        if row["points"] == facts["styles"][0]["points"]:
            result.append(row)
    return result


def style_names(rows: list[dict]) -> str:
    """Takes ways to earn. Gives "a steady salary, and trade and dealing".

    Some names hold an "and" of their own, so a comma stands between them.
    """
    names = []
    for row in rows:
        names.append(row["name"][0].lower() + row["name"][1:])
    if len(names) == 1:
        return names[0]
    return f"{', '.join(names[:-1])}, and {names[-1]}"


def names_of(facts: dict):
    """Gives the window names of the book (timing_words.WindowNames)."""
    return facts["book"]["topic"].names


def named_window(facts: dict, key: str) -> dict | None:
    """Takes "strongest", "another" or "quiet". Gives that window with its
    facts and its role, or None if the book does not name it.
    """
    return facts["windows"].get(key)


def average_text(facts: dict, stretch: Stretch) -> str:
    """Takes a stretch. Gives its average for running text: "4.7", or
    "under 1" for a very quiet one.
    """
    return number_text(average_of(facts["timing"], stretch))


def range_text(facts: dict) -> str:
    """Gives "where your months run from 1.1 to 4.9"."""
    low, high = score_range(facts["timing"])
    return (
        f"where your months run from {number_text(low)} to "
        f"{number_text(high)}"
    )


def soon_text(facts: dict) -> str:
    """Says that the strongest stretch is open now or opens soon, or ""."""
    timing = facts["timing"]
    today = facts["book"]["today"]
    best = timing.best
    if not strongest_is_soon(timing, today):
        return ""
    if best.start - today <= 0:
        return f"It is open now, until {best.end}."
    return f"It opens soon, in {best.start}."


def quiet_year(facts: dict) -> str:
    """Says how quiet the coming twelve months are for this person, so that
    the first lines of the book never call quieter months "the most
    support", which their month cards would contradict.

    "all" when every month of the year is quieter and its best months are
    too; "most" when its best months are quieter on average, or hold a
    quieter month while more than half of the year is quieter; "even" when
    the months of the year lie within one point of each other and all of
    them are quieter; "" in every other case.
    """
    timing = facts["timing"]
    year = coming_year(timing, facts["book"]["today"])
    if not year:
        return ""
    quiet = 0
    for month in year:
        if band_of(timing, month.score) == "quieter":
            quiet += 1
    run = best_months_of_year(year)
    if not run:
        if quiet == len(year):
            return "even"
        return ""
    run_quiet = run_is_quieter(timing, run)
    for month in run:
        if band_of(timing, month.score) == "quieter":
            run_quiet = run_quiet or quiet * 2 > len(year)
    if not run_quiet:
        return ""
    if quiet == len(year):
        return "all"
    return "most"


def first_good(facts: dict) -> Stretch | None:
    """Gives the first good stretch that the top of the book names: the
    nearest run of stronger months within NEAR_MONTHS, or after a quiet
    coming year the next run of stronger months at any distance.

    None when the strongest stretch is open or near, because then it is the
    first good stretch itself, and None when no run of stronger months lies
    ahead.
    """
    timing = facts["timing"]
    today = facts["book"]["today"]
    if strongest_is_soon(timing, today):
        return None
    near = nearest_stretch(timing, today)
    if near is not None:
        return near
    if quiet_year(facts):
        return next_good_run(timing, today)
    return None


def touches(stretch: Stretch, other: Stretch | None) -> bool:
    """True if two stretches share at least one month."""
    if other is None:
        return False
    return overlaps(stretch.first, stretch.length, other.first,
                    other.first + other.length - 1)


def lies_within(stretch: Stretch, other: Stretch) -> bool:
    """True if every month of a stretch is also one of the other."""
    return (other.first <= stretch.first and stretch.first + stretch.length
            <= other.first + other.length)


def separate_good(facts: dict) -> Stretch | None:
    """Gives the first good stretch (first_good) when it shares no month
    with the strongest stretch, else None. The answer then names it apart,
    before the strongest stretch, as the nearest time to act.
    """
    good = first_good(facts)
    if good is None or touches(good, facts["timing"].best):
        return None
    return good


def shorter_is_higher(facts: dict) -> bool:
    """True if the first good stretch (first_good) has a higher average than
    the strongest stretch, as the reader sees both numbers.

    That happens with a short run of high months: the strongest stretch is
    always counted over six months in a row. The texts then say so, because
    "next good stretch 6.5, strongest stretch 6.4" reads like a mistake.
    """
    good = first_good(facts)
    if good is None:
        return False
    timing = facts["timing"]
    return (one_decimal(average_of(timing, good))
            > one_decimal(average_of(timing, timing.best)))


def good_dates(facts: dict) -> list[str]:
    """Gives the dates of the good stretches in the order the book names
    them: the first good stretch when it stands apart, then the strongest
    and the next strongest stretch. A next strongest stretch that shares
    months with the first good stretch is left out, so that no time is
    named twice.
    """
    good = separate_good(facts)
    dates = []
    if good is not None:
        dates.append(full_span(good.start, good.end))
    dates.append(facts["timing"].best.dates)
    another = named_window(facts, "another")
    if another is not None and not touches(another["stretch"], good):
        dates.append(another["stretch"].dates)
    return dates


def near_line(facts: dict) -> str:
    """Gives the first sentence of the answer: what the next twelve months
    hold for income, in the order of timing_words.next_year_line. The
    nearest run of stronger months comes before the strongest stretch, and
    when it is about as high, the sentence says that there is no need to
    wait for the strongest one. "" when the strongest stretch is open or
    near (see soon_text).
    """
    book = facts["book"]
    timing = facts["timing"]
    today = book["today"]
    if strongest_is_soon(timing, today):
        return ""
    near = nearest_stretch(timing, today)
    if near is not None:
        text = (
            "Your nearest good stretch for income runs from "
            f"{full_span(near.start, near.end)}, with an average of "
            f"{average_text(facts, near)} out of 10. These months are among "
            "the stronger ones of your own range"
        )
        high = average_of(timing, timing.best)
        if shorter_is_higher(facts):
            if lies_within(near, timing.best):
                return f"{text}, and the best part of your strongest stretch."
            text += (
                ". Their average is higher than that of your strongest "
                "stretch, because that one is counted over six months in a "
                "row."
            )
            if touches(near, timing.best):
                return text
            return f"{text} So there is no need to wait for it."
        if (not touches(near, timing.best)
                and average_of(timing, near) >= high - CLOSE_MARGIN - TINY):
            return (
                f"{text}, and about as high as your strongest stretch, so "
                "there is no need to wait for that one."
            )
        return f"{text}."
    run = best_months_of_year(coming_year(timing, today))
    kind = quiet_year(facts)
    if kind:
        if kind == "even":
            year = coming_year(timing, today)
            span = full_span(year[0].month, year[-1].month)
            text = (
                f"Your next twelve months, {span}, are even and quieter for "
                "you, good for preparing and finishing."
            )
        else:
            lead = "Your next twelve months are quieter for you."
            if kind == "most":
                lead = "Most of your next twelve months are quieter for you."
            text = (
                f"{lead} Compared with each other, {full_spans(run)} "
                f"{'is' if len(run) == 1 else 'are'} the least quiet, good "
                "for preparing."
            )
        later = next_good_run(timing, today)
        if later is not None:
            text += (
                " Your next good stretch for income runs from "
                f"{full_span(later.start, later.end)}, with an average of "
                f"{average_text(facts, later)} out of 10."
            )
            if shorter_is_higher(facts):
                text += (
                    " Your strongest stretch averages less, because it is "
                    "counted over six months in a row."
                )
        return text
    if run:
        return (
            "Compared with each other, the months of the coming year give "
            "income the most support from "
            f"{full_span(run[0].month, run[-1].month)}."
        )
    return next_year_line(timing, today, book, names_of(facts))


def full_span(first, last) -> str:
    """Takes two months. Gives "June 2027 to August 2027", or one month.

    A section that an AI may rewrite never names a month without its year,
    so these sections use this instead of timing_words.from_to.
    """
    if first == last:
        return str(first)
    return f"{first} to {last}"


def full_spans(months: list) -> str:
    """Takes scored months in date order. Gives them with every year, as in
    full_span: "January 2027 and October 2027 to November 2027".
    """
    parts = []
    for group in runs_in([month.month for month in months]):
        parts.append(full_span(group[0], group[-1]))
    if len(parts) == 1:
        return parts[0]
    return f"{', '.join(parts[:-1])} and {parts[-1]}"


def margin_text(facts: dict) -> str:
    """Says how far the strongest stretch is ahead of the others, in the
    words of the answer: alone at the top, inside a span of almost equal
    months, or with a separate stretch that comes close. A close stretch
    that shares months with the first good stretch or the next strongest
    stretch is left out, because the answer names those in sentences of
    their own.
    """
    timing = facts["timing"]
    texts = []
    if span_is_wider(timing):
        low, high = span_places(timing)
        texts.append(
            "Support stays close to this level from "
            f"{timing.months[low].month} to {timing.months[high].month}, so "
            "a month or two either side makes little difference."
        )
    low, high = span_places(timing)
    named = [separate_good(facts)]
    another = named_window(facts, "another")
    if another is not None:
        named.append(another["stretch"])
    shown = []
    for rival in rivals(timing):
        if overlaps(rival.first, rival.length, low, high):
            continue
        if not any(touches(rival, other) for other in named):
            shown.append(rival)
    if shown:
        texts.append(as_high_line(timing, shown))
        note = sooner_note(timing, shown)
        if note and any(one.first < timing.best.first for one in shown):
            texts.append(note)
    if lead_is_clear(timing) and not texts:
        texts.append("No other six months in these five years come close.")
    return " ".join(texts)


def band_counts_text(facts: dict) -> str:
    """Says how many of the months are stronger, ordinary and quieter for
    this person, or that the months are even.
    """
    timing = facts["timing"]
    words = names_of(facts).bands
    if is_even(timing):
        return (
            f"All your {len(timing.months)} months lie within one point of "
            "each other, so they count as even."
        )
    counts = {"stronger": 0, "ordinary": 0, "quieter": 0}
    for month in timing.months:
        counts[band_of(timing, month.score)] += 1
    return (
        f"Of your {len(timing.months)} months, {counts['stronger']} are "
        f"{words['stronger']} for you, {counts['ordinary']} "
        f"{words['ordinary']} and {counts['quieter']} {words['quieter']}."
    )


def most_support(facts: dict) -> str:
    """Gives what the strongest stretch is, for a line with its dates. Where
    a shorter stretch is higher, it is the best of six months in a row.
    """
    if shorter_is_higher(facts):
        return "Six months in a row with the most support"
    return "Most support"


def strongest_name(facts: dict) -> str:
    """Gives the name of the strongest stretch for the top of the book. It
    says "of six months" where a shorter stretch is higher.
    """
    name = names_of(facts).strongest
    if shorter_is_higher(facts):
        return f"{name} of six months"
    return f"{name} for income"


def talk_lines(facts: dict) -> list[str]:
    """Gives the dates for a talk about the rate or the pay, in the order
    of the answer: the first good stretch when it stands apart from the
    strongest stretch ("Nearest good time"), then the strongest stretch and
    the next strongest one, unless that shares months with the first.
    """
    best = facts["timing"].best
    another = named_window(facts, "another")
    # A next strongest stretch among the quieter months is no second choice:
    # its own chapter says to keep the main asks for the strongest stretch.
    if another is not None and is_quiet_second(another["role"]):
        another = None
    good = separate_good(facts)
    if good is None:
        lines = [
            "For a talk about your rate or your pay, or a new offer: "
            f"{best.dates}.",
        ]
        if another is not None:
            lines.append(
                f"Second choice for such a talk: {another['stretch'].dates}."
            )
        return lines
    lines = [
        "Nearest good time for a talk about your rate or your pay, or a new "
        f"offer: {from_to(good.start, good.end)}.",
        f"{most_support(facts)} for such a talk: {best.dates}.",
    ]
    if another is not None and not touches(another["stretch"], good):
        lines.append(f"Also good for it: {another['stretch'].dates}.")
    return lines


def answer_section(facts: dict) -> dict:
    """Says when income tends to rise: the nearest good stretch first, then
    the strongest and the next strongest stretch, then the years.
    """
    timing = facts["timing"]
    names = names_of(facts)
    best = timing.best
    another = named_window(facts, "another")
    years = best_years(facts)
    if len(years) == YEARS:
        year_text = (
            "All five years have the same average for income, so no year "
            "stands out."
        )
    elif len(years) == 1:
        year_text = (
            "Income tends to rise most easily for you in "
            f"{years_text(years)}, from {years[0]['dates']}."
        )
    else:
        year_text = (
            f"{years_text(years)} share the highest average for income."
        )
    strongest = (
        f"Your strongest six months for income are {best.dates}, with an "
        f"average of {average_text(facts, best)} out of 10, "
        f"{range_text(facts)}. {BEST_BANDS[stretch_band(timing, best)]}"
    )
    soon = soon_text(facts)
    if soon:
        strongest = f"{strongest} {soon}"
    # How far it leads, and an earlier stretch that comes almost as high,
    # begin a paragraph of their own when one would be too long.
    paragraphs = in_paragraphs(strongest, margin_text(facts))
    if near_line(facts):
        paragraphs.insert(0, near_line(facts))
    if another is not None:
        stretch = another["stretch"]
        part = ""
        if is_quiet_second(another["role"]):
            part = f", {names.quiet_part.format(band=names.bands['quieter'])}"
        paragraphs.append(
            f"{another['role']['name']}, {apart_words(timing, stretch)}: "
            f"{stretch.dates}, with {average_text(facts, stretch)}{part}."
        )
    levels = band_counts_text(facts)
    low = low_support_line(timing, names)
    if low:
        levels = f"{levels} {low}"
    styles = top_styles(facts)
    style = facts["style"]
    paragraphs += [
        levels, year_text,
        f"Your natural money style is {style['name']}. The way to earn that "
        f"fits your chart best is {style_names(styles)}."
        if len(styles) == 1 else
        f"Your natural money style is {style['name']}. Several ways to earn "
        f"fit your chart equally well: {style_names(styles)}.",
        "Read this as a map of tendencies. Your skill, your prices, your "
        "clients or employer, and the market decide far more than any chart.",
    ]
    found = [
        f"{strongest_name(facts)}: {best.dates}, with "
        f"{average_text(facts, best)} out of 10.",
        f"Best average of a whole year: {years_text(years)}.",
    ]
    good = separate_good(facts)
    if good is not None:
        found.insert(
            0,
            f"Your next good stretch for income: "
            f"{from_to(good.start, good.end)}, with "
            f"{average_text(facts, good)} out of 10.",
        )
    when = talk_lines(facts)
    when.extend(maha_change_lines(facts["book"]))
    return section(
        "answer", "The months when income tends to rise", paragraphs,
        keep=[best.dates], found=found, when=when,
        helps=[
            "Write down today what you would ask for in a good month. The "
            "missing part is often the sentence, not the month.",
        ],
    )


def limits_section() -> dict:
    """Says what the report is and is not, with the required sentence."""
    return section(
        "limits", "What this map is, and what it is not",
        [
            NOT_ADVICE,
            "The windows in this book are about earning: asking, offering, "
            "delivering and sending the bill. They are not dates for "
            "purchases, and not for moving savings from one place to another.",
            "You find no amounts here either. A chart can describe how you "
            "deal with money. It cannot count it.",
        ],
        rewrite=False,
    )


def map_section(facts: dict) -> dict:
    """Writes about the four money houses and the links between them."""
    rows = []
    for house in MONEY_HOUSES:
        room = facts["rooms"][house]
        rows.append([
            f"{ROOM_NAMES[house]} ({ordinal(house)})", room["lord"],
            ordinal(room["lord_house"]),
            LORD_WORDS[house][room["lord_house"]], str(room["points"]),
        ])
    doors = open_doors(facts)
    proof = []
    for door in doors:
        proof.append(door["how"])
    if not doors:
        reading = (
            "In your chart the four lords work apart. Income, savings, "
            "judgement and good fortune may each need a plan of their own, "
            "and a success in one room does not disturb the others."
        )
    elif len(doors) <= 2:
        reading = (
            "A few doors are open in your map. Where two rooms are joined, a "
            "gain in one tends to show in the other, while the closed ones "
            "ask for a step of your own."
        )
    elif len(doors) <= 4:
        reading = (
            "A good part of your map is connected. Skill, contacts and "
            "savings may help one another, so one clear improvement can have "
            "more than one effect."
        )
    else:
        reading = (
            "Almost every door of your map is open. What happens in one room "
            "is soon felt in the others, in full months and in thin ones."
        )
    verb = "is" if len(doors) == 1 else "are"
    return section(
        "map", "The four rooms of your money",
        [
            "Think of your money as a small house with four rooms. Income "
            "comes in through the 11th house and is kept in the 2nd. The 5th "
            "makes the plan, and the 9th brings good fortune and good advice. "
            "The old books name the 5th and the 9th specially for wealth.",
            f"A door between two rooms is open when their lords are linked. "
            f"{reading}",
            "The table shows where the lord of each room went, and what the "
            "old text connects with that place, in calm words. The support "
            "count is the old count of helpful points of a house (the "
            "sarvashtakavarga), where 28 is the average.",
        ],
        facts=proof or ["No two lords of the 2nd, 5th, 9th and 11th house "
                        "are linked"],
        table={
            "head": ["Room", "Lord", "Sits in", "What it points to",
                     "Support count"],
            "rows": rows,
        },
        rewrite=False,
        found=[f"{len(doors)} of 6 pairs {verb} linked."
               if doors else "No pair of the four rooms is linked."],
        helps=[
            "Choose the room with the lowest support count and give it one "
            "fixed half hour a month.",
        ],
    )


# --- Chapter: your natural money style -------------------------------------

def side_text(style: dict) -> str:
    """Says in which half of D2 most planets stand, and how it is read."""
    sun = len(style["in_sun"])
    moon = len(style["in_moon"])
    if style["side"] == SUN:
        return (
            f"In your D2 chart {sun} of the seven planets stand in the Sun's "
            "half. We read that as money through your own effort and "
            "initiative."
        )
    if style["side"] == MOON:
        return (
            f"In your D2 chart {moon} of the seven planets stand in the "
            "Moon's half. We read that as money through care, saving and "
            "people."
        )
    return (
        f"In your D2 chart {sun} of the seven planets stand in the Sun's half "
        f"and {moon} in the Moon's. That is close to even, so your own effort "
        "and the goodwill of others both count."
    )


def style_section(facts: dict) -> dict:
    """Writes about the money style: the 2nd sign, the 11th lord and D2."""
    style = facts["style"]
    second = facts["rooms"][2]
    eleventh = facts["rooms"][11]
    sign = sign_name(style["second_sign"])
    return section(
        "style", capital(style["name"]),
        [
            style["text"],
            "Your house of savings adds its own habit. "
            f"{SAVING_BY_SIGN[style['second_sign']]}",
            INCOME_BY_LORD[eleventh["lord"]],
            side_text(style),
            "The name of this style is our own, a modern way to sum up two "
            "old facts: the sign on your house of savings and the halves of "
            "D2.",
        ],
        facts=[
            f"2nd house: {sign}, a sign of {ELEMENT_WORDS[style['element']]}",
            f"2nd lord {second['lord']} in the "
            f"{ordinal(second['lord_house'])} house",
            f"11th lord {eleventh['lord']} in the "
            f"{ordinal(eleventh['lord_house'])} house",
        ],
        tag="modern method",
        found=[
            f"{sign} on your 2nd house, {with_the(eleventh['lord'])} as "
            f"lord of your 11th, and {len(style['in_sun'])} of seven planets "
            "in the Sun's hora.",
        ],
        when=facts["book"]["all_planets"][second["lord"]]["times"][:2],
        helps=[style["habit"]],
    )


def hora_section(facts: dict) -> dict:
    """Writes about the D2 chart, with a card for each of seven planets."""
    hora = facts["style"]["hora"]
    well = hora.doing_well()
    level = "usual"
    if len(well) >= MANY_HORAS:
        level = "more"
    elif len(well) <= FEW_HORA:
        level = "fewer"
    cards = []
    for planet in hora.planets:
        if planet.name in NODES:
            continue
        tag = "in the half it likes"
        look = "good"
        if not planet.does_well:
            tag = "a guest here"
            look = "steady"
        cards.append(card(
            f"{planet.name} in the {planet.hora}'s hora",
            [HORA_WORDS[planet.name][planet.hora]], tag=tag, look=look,
            planet=planet.name,
        ))
    verb = "stands" if len(well) == 1 else "stand"
    nodes = hora.planets[-1].hora
    return section(
        "hora", "Your D2 chart, the Hora",
        [
            "For wealth, the old books open a second chart, the Hora or D2. "
            "Every sign is cut into two halves of 15 degrees. One half "
            "belongs to the Sun and one to the Moon.",
            f"{capital(names_text(well))} {verb} in a half that suits them, "
            f"{len(well)} out of seven. {HORA_LEVELS[level]}"
            if len(well) > 1 else
            f"{capital(names_text(well))} stands in a half that suits it, 1 "
            f"out of seven. {HORA_LEVELS[level]}",
            f"Your lagna falls into the {hora.lagna}'s half. Rahu and Ketu "
            f"are both in the {nodes}'s half. The verse does not judge them, "
            "so we do not either.",
        ],
        facts=[
            "Rule: in an odd sign the first 15 degrees are the Sun's, in an "
            "even sign the Moon's",
            "Source: Brihat Parashara Hora Shastra 6.5-6, also Phaladeepika "
            "3.4",
            "Which half suits a planet: Brihat Parashara Hora Shastra 7.13-16",
            "The wording for each planet is ours",
        ],
        rewrite=False, cards=cards,
        found=[
            f"The Sun's half holds {names_or_nobody(style_list(facts, SUN))}. "
            f"The Moon's half holds "
            f"{names_or_nobody(style_list(facts, MOON))}.",
        ],
    )


def style_list(facts: dict, half: str) -> list[str]:
    """Takes "Sun" or "Moon". Gives the planets of the seven in that half."""
    if half == SUN:
        return facts["style"]["in_sun"]
    return facts["style"]["in_moon"]


def names_or_nobody(names: list[str]) -> str:
    """Takes planets. Gives them in words, or "none of the seven planets"."""
    if not names:
        return "none of the seven planets"
    return names_text(names)


def plenty_section(facts: dict) -> dict:
    """Writes about the condition of Jupiter and Venus."""
    paragraphs = []
    proof = []
    when = []
    for name, planet in facts["plenty"].items():
        text = PLENTY_WORDS[name][planet["condition"]]
        if planet["touch"]:
            text += (
                f" It also {planet['touch']}, so it has a direct word in "
                "your money matters."
            )
        else:
            text += (
                " It neither rules, joins nor aspects your 2nd or 11th house, "
                "so it helps more from a distance."
            )
        paragraphs.append(text)
        proof.append(facts["book"]["all_planets"][name]["condition_text"])
        when.extend(facts["book"]["all_planets"][name]["times"][:1])
    jupiter = facts["plenty"]["Jupiter"]["total"]
    venus = facts["plenty"]["Venus"]["total"]
    if jupiter == venus:
        compare = (
            "The two are equally strong in your chart, so growth and "
            "enjoyment may ask for the same amount of room."
        )
        helps = "When a plan and a pleasure compete, let them take turns."
    elif jupiter > venus:
        compare = (
            "Of the two, Jupiter is the stronger one. Judgement may serve you "
            "better than charm when a price is discussed."
        )
        helps = "In a talk about money, give your reasons first."
    else:
        compare = (
            "Of the two, Venus is the stronger one. A pleasant way of dealing "
            "may serve you better than a long argument when a price is "
            "discussed."
        )
        helps = "In a talk about money, take time for the friendly part first."
    paragraphs.append(compare)
    return section(
        "plenty", "Jupiter and Venus, your planets of plenty", paragraphs,
        facts=proof,
        found=[
            f"In the strength table, Jupiter has a strength of {jupiter:g} "
            f"and Venus of {venus:g}.",
        ],
        when=when, helps=[helps],
    )


# --- Chapter: strengths and leaks ------------------------------------------

def share_text(share: int) -> str:
    """Takes a percentage. Gives how common a rule is, in words."""
    if share == 0:
        return "in less than 1% of charts"
    return f"in about {share}% of charts"


def strength_cards(facts: dict) -> list[dict]:
    """Gives the cards of the strengths: two facts, then the old rules.

    The rarest rule comes first among the rules.
    """
    points = facts["points"]
    highest = max(points[house] for house in MONEY_HOUSES)
    first = []
    for house in MONEY_HOUSES:
        if points[house] == highest:
            first.append(house)
    title, text = BEST_HOUSE[first[0]]
    if len(first) > 1:
        text += (
            f" The {houses_text(first[1:])} "
            f"{'has' if len(first) == 2 else 'have'} just as many."
        )
    planet = facts["strongest"]
    level = facts["book"]["all_planets"][planet]["condition"]
    opening = (
        f"Among the planets behind your money, {with_the(planet)} has the "
        "most strength."
    )
    if level != "strong":
        opening += " It is the firmest of a modest group."
    cards = [
        card(title, [text], tag=f"support count {highest}", look="good"),
        card(f"Your firmest money planet: {planet}",
             [opening, BEST_PLANET[planet]], tag=level,
             look=CONDITION_LOOKS[level], planet=planet),
    ]
    numbers = rule_numbers()
    rules = sorted(
        facts["rules"], key=lambda rule: WEALTH_RULES[rule["id"]]["share"]
    )
    for rule in rules:
        about = WEALTH_RULES[rule["id"]]
        picture = rule["planets"][0] if rule["planets"] else ""
        cards.append(card(
            about["name"], [f"{rule['how']}.", about["means"]],
            tag=f"rule {numbers[rule['id']]}, {share_text(about['share'])}",
            look="good", planet=picture,
        ))
    return cards


def roles_line(facts: dict) -> str:
    """Names the three roles of the money planets in one sentence, so that
    the key points, this chapter and the planets chapter agree: the door of
    income (the 11th lord, first in the planets chapter), the planet with
    the most ties to income (the method table) and the firmest of the money
    planets (the card below).
    """
    door = facts["rooms"][11]["lord"]
    tied = facts["most_ties"]
    firm = facts["strongest"]
    phrases = {door: ["is your door of income (lord of your 11th house)"]}
    clauses = []
    if len(tied) == 1:
        phrases.setdefault(tied[0], []).append(
            "carries the most ties to income"
        )
    phrases.setdefault(firm, []).append(
        "is the firmest of your money planets"
    )
    # One clause for each planet, in the order door, ties, firmest. Shared
    # ties get a clause of their own, right after the door.
    for planet, words in phrases.items():
        clauses.append(f"{with_the(planet)} {join_words(words)}")
    if len(tied) > 1:
        clauses.insert(1, f"{names_text(tied)} share the most ties to income")
    if len(clauses) == 1:
        return f"{capital(clauses[0])}."
    # A clause may hold an "and" of its own, so a comma stands before the
    # last one.
    return f"{capital(', '.join(clauses[:-1]))}, and {clauses[-1]}."


def strengths_section(facts: dict) -> dict:
    """Writes about what supports money in the chart."""
    number = len(facts["met"])
    verb = "fits" if number == 1 else "fit"
    if number == 0:
        reading = (
            "Your chart fulfils none of them, as about one chart in 25 does. "
            "That is no verdict on your income. The rules describe a few "
            "patterns, and the two supports below do not depend on them."
        )
        found = "Your chart has no match among the 19 old rules on wealth."
    else:
        if number <= 1:
            compare = "which is fewer than usual"
        elif number <= 4:
            compare = "and most charts have two, three or four"
        else:
            compare = "and only about one chart in nine has five or more"
        reading = (
            f"Your chart fulfils {number}, {compare}. Each one counts as a "
            "support, and none of them is a promise."
        )
        found = f"{number} of 19 old rules on wealth {verb} your chart."
    order = (
        "Below are your strengths, first two that come from points, then the "
        "old rules, with the rarest at the top."
    )
    if not facts["rules"]:
        order = "Below are the two strengths that come from points."
    elif len(facts["rules"]) == 1:
        order = (
            "Below are your strengths, first two that come from points, then "
            "the old rule."
        )
    dates = good_dates(facts)
    if separate_good(facts) is not None:
        when = (
            "A strength shows more easily while the months support it: next "
            f"from {dates[0]}, and above all from "
            f"{join_words(dates[1:])}."
        )
    else:
        when = (
            "A strength shows more easily while the months support it, above "
            f"all from {join_words(dates)}."
        )
    return section(
        "strengths", "Money strengths",
        [
            roles_line(facts),
            "The old books list patterns that support savings, income and "
            "good fortune. We check 19 of them: 17 single rules and two "
            f"families of Dhana yogas. {reading}",
            order,
        ],
        facts=[facts["strongest_text"]],
        rewrite=False, cards=strength_cards(facts), found=[found],
        when=[when],
        helps=[
            "Pick the one strength that surprises you, and ask a friend where "
            "they have seen it.",
        ],
    )


def yogas_section(facts: dict) -> dict:
    """Writes about the Dhana yogas, or says that there are none."""
    yogas = facts["yogas"]
    about = YOGA_TYPES["dhana"]
    if not yogas:
        return section(
            "yogas", "Dhana yogas",
            [
                f"{about['about']} Your chart has none, which is true for "
                "about 64% of charts.",
                "A missing yoga takes nothing away. It means that income and "
                "good fortune are not tied together by one pattern, so "
                "regular work, clear prices and good contacts carry more of "
                "the load.",
            ],
            facts=[f"Rule: {about['source']}"], rewrite=False,
            found=["No Dhana yoga is formed by the lords of your 2nd, 5th, "
                   "9th and 11th houses."],
            helps=["Treat your calendar as your yoga: the best window in this "
                   "book is the same for you with or without one."],
        )
    cards = []
    when = []
    for yoga in yogas:
        names = names_text(yoga["planets"])
        title = f"Dhana yoga of {names}"
        if yoga["id"] == "dhana_special":
            title = f"Special Dhana yoga of {names}"
        cards.append(card(
            title, [f"{yoga['how']}."],
            tag=f"{yoga['level']}, power {yoga['power']} of 100",
            look={"strong": "good", "medium": "steady",
                  "mild": "plain"}[yoga["level"]],
            planet=yoga["planets"][0],
        ))
        if yoga["when"]:
            when.append(yoga["when"])
    paragraphs = []
    for yoga_id in DHANA:
        if yoga_id not in facts["met"]:
            continue
        kind = YOGA_TYPES[yoga_id]
        paragraphs.append(f"{kind['about']} {kind['shows']}")
    found = "One Dhana yoga is formed in your chart."
    if len(yogas) > 1:
        found = f"{len(yogas)} Dhana yogas are formed in your chart."
    return section(
        "yogas", "Dhana yogas",
        [
            *paragraphs,
            "The power is our own measure, from 0 to 100. It comes from the "
            "strength of the planets that form the yoga.",
        ],
        facts=["Rules: Brihat Parashara Hora Shastra 41.2-16 and 22.9"],
        rewrite=False, cards=cards, when=when,
        found=[found],
        helps=[
            "When the turn of a yoga comes, offer more of what its planets "
            "stand for, and watch what is asked for twice.",
        ],
    )


def leaks_section(facts: dict) -> dict:
    """Writes about the habits through which money may slip away."""
    leaks = facts["leaks"]
    cards = []
    for item in leaks:
        tag, look = LEAK_TAGS[item["weight"]]
        paragraphs = [item["text"]]
        if item["more"]:
            paragraphs.append(item["more"])
        cards.append(card(
            item["title"], paragraphs, tag=tag, look=look,
            lists=[("Why", [f"{item['why']}."]), ("Try", [item["habit"]])],
        ))
    points = facts["points"]
    clear = 0
    for item in leaks:
        if item["weight"] == CLEAR_SIGN:
            clear += 1
    if clear == 0:
        reading = (
            "Your chart has no clear sign of a leak, only smaller ones. The "
            "cards show habits that may still be worth a look."
        )
    elif clear == 1:
        reading = (
            "One sign is clear in your chart, and the others are smaller. "
            "Begin with the first card."
        )
    else:
        reading = (
            f"Your chart has {clear} clear signs. They come first, and they "
            "often share one simple answer: a rule that works without much "
            "willpower."
        )
    if points[11] > points[12]:
        balance = (
            f"Your house of income has a support count of {points[11]} and "
            f"your house of expenses {points[12]}. So the way in is wider "
            "than the way out."
        )
    elif points[11] == points[12]:
        balance = (
            "Your houses of income and expenses both have a support count of "
            f"{points[11]}, so the two keep each other company."
        )
    else:
        balance = (
            f"Your house of expenses has a support count of {points[12]} and "
            f"your house of income {points[11]}. A fixed habit can balance "
            "that."
        )
    quiet = named_window(facts, "quiet")
    when = (
        "Your months are even, so a habit can be changed in any of them."
    )
    if quiet is not None:
        when = (
            "Such habits are easiest to change in calmer months, such as "
            f"{quiet['stretch'].dates}."
        )
    lord, house = facts["twelfth_lord"]
    return section(
        "leaks", "Money leaks to watch",
        [
            "A leak is a habit, and habits can be changed. We look at the "
            "12th house of expenses, at the lords of income and savings, at "
            "Jupiter and Venus, and at the lightest of your money houses.",
            f"{reading} {balance}",
        ],
        facts=[f"12th lord {lord} in the {ordinal(house)} house"],
        rewrite=False, cards=cards, tag="modern method",
        found=[
            f"The first thing to watch: {leaks[0]['title'].lower()}.",
        ],
        when=[when],
        helps=["One leak at a time is enough. Give the first one three "
               "months."],
    )


# --- Chapter: income windows -----------------------------------------------

def count_text(number: int) -> str:
    """Takes a number of months out of six. Gives "all six months"."""
    if number == 6:
        return "all six months"
    if number == 1:
        return "one of the six months"
    return f"{number} of the six months"


def places_text(places: list[int]) -> str:
    """Takes places from the Moon. Gives "4th sign" or "4th and 5th signs"."""
    words = []
    for place in places:
        words.append(ordinal(place))
    if len(words) == 1:
        return f"{words[0]} sign"
    return f"{join_words(words)} signs"


def sky_sentences(window: dict) -> list[str]:
    """Takes a window. Says what Jupiter and Saturn add or take away.

    What lasts less than half of the window is left out.
    """
    sentences = []
    for planet in ("Jupiter", "Saturn"):
        counts = window[planet]
        parts = []
        helps = counts["helps"] >= MOST_MONTHS
        slows = counts["slows"] >= MOST_MONTHS
        if helps and slows:
            parts.append(
                f"helps in {count_text(counts['helps'])} and slows things in "
                f"{count_text(counts['slows'])}, seen from your Moon"
            )
        elif helps:
            parts.append(
                f"adds support in {count_text(counts['helps'])}, from the "
                f"{places_text(counts['help_places'])} from your Moon"
            )
        elif slows:
            parts.append(
                f"takes some support away in {count_text(counts['slows'])}, "
                f"from the {places_text(counts['slow_places'])} from your Moon"
            )
        if counts["touches"] >= MOST_MONTHS:
            parts.append(
                "adds half a point for reaching your 11th house or the sign "
                f"of its lord in {count_text(counts['touches'])}"
            )
        if parts:
            sentences.append(f"{planet} {', and '.join(parts)}.")
    if not sentences:
        sentences.append(
            "Jupiter and Saturn add or take away very little in these months, "
            "so the dasha planets decide."
        )
    return sentences


def sky_lifts(window: dict) -> bool:
    """True if Jupiter or Saturn adds support in most months of a window."""
    for planet in ("Jupiter", "Saturn"):
        counts = window[planet]
        if counts["helps"] >= MOST_MONTHS or counts["touches"] >= MOST_MONTHS:
            return True
    return False


def lord_sentences(
    facts: dict, window: dict, good: bool = False, known: tuple = ()
) -> list[str]:
    """Takes a window. Says how its dasha planets are tied to income.

    good is True for the strongest and the next strongest stretch. When the
    antardasha lord of such a window has no tie to income, the last sentence
    says where the lift of the window comes from instead. known are the
    lords whose ties an earlier window of the chapter has named already:
    they get one short sentence, so that no line is printed three times.
    """
    book = facts["book"]
    if not window["lords"]:
        return ["No dasha runs in these months any more, because the cycle of "
                "120 years is complete."]
    most = max(link_total(links) for links in book["links"].values())
    sentences = []
    tied = []
    without = []
    again = []
    for lord in window["lords"][:3]:
        links = book["links"][lord]
        if lord in known:
            again.append(lord)
        if not links:
            if lord not in known:
                without.append(lord)
            continue
        tied.append(lord)
        if lord in known:
            continue
        share = link_total(links) / most
        tie = "a light tie"
        if share >= CLOSE_TIE:
            tie = "a close tie"
        elif share >= FAIR_TIE:
            tie = "a fair tie"
        words = join_reasons(best_links(book, lord)[:2])
        sentences.append(f"{start_with_the(lord)} {words}: {tie} to income.")
    if again:
        verb = "runs" if len(again) == 1 else "run"
        sentences.insert(0, (
            f"{capital(names_text(again))} {verb} here as well, as described "
            "above."
        ))
    # A planet can sit in a money house and have no points, because only the
    # 11th house gives points for that. The line then names the house.
    placed = [lord for lord in without if unscored_place(book, lord)]
    for lord in placed:
        sentences.append(
            f"{start_with_the(lord)} {unscored_place(book, lord)}, which "
            "our count gives no points."
        )
    without = [lord for lord in without if lord not in placed]
    if without:
        verb = "has" if len(without) == 1 else "have"
        sentences.append(
            f"{capital(names_text(without))} {verb} no direct tie to your "
            "money houses."
        )
    if good and window["antar"] and not book["links"][window["antar"]]:
        if sky_lifts(window):
            sentences.append(
                "Here the lift comes from Jupiter and Saturn in the sky."
            )
        elif tied:
            sentences.append(f"Here the lift comes from {names_text(tied)}.")
        else:
            sentences.append(
                "Here the lift comes from the strength of the running planets."
            )
    return sentences


def window_proof(facts: dict, window: dict) -> list[str]:
    """Takes a window. Gives its average and the state of its planets."""
    proof = [f"Average {average_text(facts, window['stretch'])} out of 10"]
    for lord in window["lords"][:3]:
        text = facts["book"]["all_planets"][lord]["condition_text"]
        # The text beside it may say that Rahu or Ketu acts for a planet in
        # its sign, so name the lord of the sign as what gives the strength.
        proof.append(text.replace(
            " is read through ", "'s strength is read through its sign lord "
        ))
    return proof


def apart_words(timing, stretch: Stretch) -> str:
    """Takes the next strongest stretch. Gives "well apart from it" when
    six months or more lie between it and the strongest one, and "close to
    it" otherwise: six months that score almost as high as the strongest
    ones are the next strongest stretch however near they lie.
    """
    best = timing.best
    between = stretch.first - (best.first + best.length)
    if stretch.first < best.first:
        between = best.first - (stretch.first + stretch.length)
    if between >= GAP:
        return "well apart from it"
    return "close to it"


def another_text(facts: dict, another: dict) -> str:
    """Takes the next strongest stretch. Says how good it is next to the
    strongest one, in the bands of this person.
    """
    timing = facts["timing"]
    stretch = another["stretch"]
    distance = average_of(timing, timing.best) - average_of(timing, stretch)
    if stretch_band(timing, stretch) == "quieter":
        return (
            "It belongs to your quieter months, so treat it as the better "
            "part of a quiet time and keep the main asks for the strongest "
            "stretch."
        )
    if distance >= 1.5:
        return (
            "It is clearly milder than the strongest stretch, so it suits a "
            "modest step, such as a trial, a new contact or a better price "
            "for one job."
        )
    if distance <= CLOSE_MARGIN + TINY:
        return (
            "It is practically as good as the strongest stretch, so you have "
            "a real choice between two times."
        )
    return (
        "It is a little milder and lies well apart from the strongest "
        "stretch, so it gives you a second good time."
    )


def lead_text(facts: dict) -> str:
    """Says in the words of this chapter how far the strongest stretch is
    ahead. The answer says the same in other words, so that no sentence is
    printed twice.
    """
    timing = facts["timing"]
    if span_is_wider(timing):
        return "The months around it are almost as good."
    if lead_is_clear(timing):
        return "Every other six months of these years are clearly lower."
    return "A separate stretch comes almost as high, named in the answer."


def best_section(facts: dict) -> dict:
    """Writes about the strongest and the next strongest stretch."""
    names = names_of(facts)
    window = facts["windows"]["strongest"]
    another = named_window(facts, "another")
    best = window["stretch"]
    paragraphs = [
        f"{names.strongest}, {best.dates}: your months average "
        f"{average_text(facts, best)} out of 10 here. {lead_text(facts)}",
        "What stands behind it? "
        f"{' '.join(lord_sentences(facts, window, good=True))}",
        " ".join(sky_sentences(window)),
    ]
    found = f"{names.strongest}: {best.dates}"
    when = [f"Ask, offer and send the bill: {best.dates}."]
    keep = [best.dates]
    if another is None:
        paragraphs.append(
            "Every other six months of these years overlap this stretch, so "
            "the book names no second one."
        )
    else:
        stretch = another["stretch"]
        name = another["role"]["name"]
        known = tuple(window["lords"][:3])
        paragraphs += [
            f"{name}, {stretch.dates}: your months average "
            f"{average_text(facts, stretch)}. {another_text(facts, another)}",
            "What stands behind it? "
            f"{' '.join(lord_sentences(facts, another, True, known))}",
        ]
        found = f"{found}; {name.lower()}: {stretch.dates}"
        when.append(f"{name}: {stretch.dates}.")
        keep.append(stretch.dates)
    prepare = (
        "Get open bills, prices and samples ready a month before the window "
        "begins."
    )
    if best.first == 0:
        prepare = (
            "The window is open already, so get your bills, prices and "
            "samples ready this week."
        )
    helps = [prepare]
    if window["antar"]:
        helps.insert(0, (
            "How to use it, in the style of its antardasha lord "
            f"{with_the(window['antar'])}: {GOOD_STEPS[window['antar']]}."
        ))
    return section(
        "best", "Your strongest income stretches", paragraphs,
        facts=window_proof(facts, window), keep=keep, found=[f"{found}."],
        when=when, helps=helps,
    )


# How the quietest or least supported stretch is described.
QUIET_TEXTS = {
    "quiet": "These are among your quieter months. Answers and payments may "
             "take longer, and simple plans tend to work best.",
    "least": "Even these months are ordinary for you, so income may simply "
             "need more asking and more patience than in your stronger "
             "months.",
}


def is_lowest_outside(facts: dict, window: dict) -> bool:
    """True if no six months away from the strongest span and the next
    strongest stretch have less support than this window.
    """
    timing = facts["timing"]
    low, high = span_places(timing)
    avoid = []
    another = named_window(facts, "another")
    if another is not None:
        avoid.append(another["stretch"])
    lowest = best_outside(timing, low, high, avoid, lowest=True)
    if lowest is None:
        return True
    stretch = window["stretch"]
    mine = total_of(timing, stretch.first, stretch.length)
    return mine <= total_of(timing, lowest.first, lowest.length) + TINY


def even_proof(facts: dict) -> str:
    """Gives the proof line of even months: their lowest and highest score."""
    low, high = score_range(facts["timing"])
    return (
        f"Your months run from {number_text(low)} to {number_text(high)} out "
        "of 10"
    )


def careful_section(facts: dict) -> dict:
    """Writes about the quietest or least supported stretch, or says that
    the months are even.
    """
    window = named_window(facts, "quiet")
    if window is None:
        line = next_year_line(
            facts["timing"], facts["book"]["today"], facts["book"],
            names_of(facts),
        )
        return section(
            "careful", "Your quieter months",
            [
                "All your months lie within one point of each other, so no "
                "stretch stands out as quiet. Steady effort counts for more "
                "than any date.",
                "A quiet month is no reason to refuse good work or to worry. "
                "It is a reason to keep a little more in reserve and to agree "
                "on dates of payment in writing.",
            ],
            facts=[even_proof(facts)],
            rewrite=False, found=["Your months are even."], when=[line],
            helps=["Do the quiet jobs in any month: sort the papers, learn "
                   "the new tool, thank the loyal customer."],
        )
    role = window["role"]
    careful = window["stretch"]
    first = (
        f"From {careful.dates}, your months average "
        f"{average_text(facts, careful)} out of 10."
    )
    if is_lowest_outside(facts, window):
        first += " Away from the stretches above, no six months have less."
    known = []
    for key in ("strongest", "another"):
        named = named_window(facts, key)
        if named is not None:
            known.extend(named["lords"][:3])
    paragraphs = [
        f"{first} {QUIET_TEXTS[role['role']]}",
        "Here is what lies behind it. "
        f"{' '.join(lord_sentences(facts, window, known=tuple(known)))}",
        " ".join(sky_sentences(window)),
        "A quieter stretch is no reason to refuse good work or to worry. It "
        "is a reason to keep a little more in reserve and to agree on dates "
        "of payment in writing.",
    ]
    helps = [
        "Do the quiet jobs then: sort the papers, learn the new tool, thank "
        "the loyal customer.",
    ]
    if window["antar"]:
        helps.insert(0, (
            f"While {with_the(window['antar'])} runs the antardasha: "
            f"{CAREFUL_STEPS[window['antar']]}."
        ))
    return section(
        "careful", f"Your {role['name'].lower()}", paragraphs,
        facts=window_proof(facts, window), keep=[careful.dates],
        found=[
            f"{full_name(role)}: {careful.dates}, with "
            f"{average_text(facts, careful)} out of 10.",
        ],
        when=[f"{role['name']}, for preparing and finishing: "
              f"{careful.dates}."],
        helps=helps,
    )


def band_counts(counts: dict, words: dict) -> str:
    """Takes the months of each band. Gives "five stronger and seven
    ordinary months", or "eleven stronger and one ordinary month".
    """
    parts = []
    noun = "months"
    for band in ("stronger", "ordinary", "quieter"):
        if counts[band]:
            parts.append(f"{COUNT_WORDS[counts[band]]} {words[band]}")
            noun = "month" if counts[band] == 1 else "months"
    return f"{join_words(parts)} {noun}"


def good_months(facts: dict) -> set:
    """Gives the months of the stretches that the book names as good ones."""
    stretches = [separate_good(facts)]
    for key in ("strongest", "another"):
        window = named_window(facts, key)
        if window is not None:
            stretches.append(window["stretch"])
    found = set()
    for stretch in stretches:
        if stretch is not None:
            inside = facts["timing"].months[stretch.first:][:stretch.length]
            found.update(month.month for month in inside)
    return found


def extreme_months(year: dict, good: set) -> str:
    """Takes a year and the months of the good stretches (good_months). Names
    the months with the most and the least support.

    Months of equal support are named together. In a year of high scores the
    lowest months can lie in a good stretch. To call them the least would
    speak against the advice to use them, so the least is then read from the
    months outside it.
    """
    scores = [month.score for month in year["months"]]
    most = max(scores)
    least = min(scores)
    if most == least:
        return "All its months have the same support."
    tops = [month.month for month in year["months"] if month.score == most]
    lows = [month.month for month in year["months"] if month.score == least]
    if good.intersection(lows):
        outside = [
            month for month in year["months"] if month.month not in good
        ]
        least = min((month.score for month in outside), default=most)
        if least == most:
            return f"Its most support comes in {runs_text(tops)}."
        lows = [month.month for month in outside if month.score == least]
        return (
            f"Its most support comes in {runs_text(tops)}. Outside the good "
            "stretches named in this book, its least comes in "
            f"{runs_text(lows)}."
        )
    return (
        f"Its most support comes in {runs_text(tops)}, its least in "
        f"{runs_text(lows)}."
    )


def runs_text(months: list) -> str:
    """Takes months in date order. Gives them as words, with every run of
    months in a row as one span.

    "December 2030 to February 2031 and June to October 2031" reads more
    easily than eight month names in a list.
    """
    runs = []
    for month in months:
        if runs and month - runs[-1][-1] == 1:
            runs[-1].append(month)
        else:
            runs.append([month])
    if len(runs) == 1 or all(len(run) < 3 for run in runs):
        return months_text(months)
    # Two months in a row stay two names, so that "and" is used only once.
    parts = []
    for run in runs:
        if len(run) >= 3:
            parts.append(months_text(run))
        else:
            parts.extend(str(month) for month in run)
    return f"{', '.join(parts[:-1])} and {parts[-1]}"


def jupiter_text(year: dict) -> str:
    """Takes a year. Says in how many months Jupiter touches a money house."""
    visited = sum(year["visited"])
    if visited == 0:
        return (
            "Jupiter reaches neither your 2nd nor your 11th house in "
            f"Year {year['number']}."
        )
    if visited == 12:
        return (
            "Jupiter passes through or aspects your 2nd or 11th house in "
            f"every month of Year {year['number']}."
        )
    word = "month" if visited == 1 else "months"
    return (
        "Jupiter passes through or aspects your 2nd or 11th house in "
        f"{visited} {word} of Year {year['number']}."
    )


def year_ideas(years: list[dict]) -> list[str]:
    """Gives one idea for each year, by its tone, never twice the same.

    The idea of "the year of the roof" (ROOF_IDEA) is only given to a year
    in which Jupiter touches neither the 2nd nor the 11th house.
    """
    used = {tone: 0 for tone in YEAR_IDEAS}
    ideas = []
    for year in years:
        tone = year["tone"]
        choices = list(YEAR_IDEAS[tone])
        if sum(year["visited"]) and ROOF_IDEA in choices:
            choices.remove(ROOF_IDEA)
        ideas.append(choices[used[tone] % len(choices)])
        used[tone] += 1
    return ideas


def dasha_proof(facts: dict) -> str:
    """Gives the proof line that says where the scores of the months come
    from, with the dashas that run today.
    """
    running = facts["book"]["running"]
    if len(running) < 2:
        return (
            "Scores from Jupiter and Saturn in the sky; your dasha cycle of "
            "120 years is complete"
        )
    maha = running[0]["lord"]
    antar = running[1]["lord"]
    return (
        f"Scores from your running dashas, now {maha} and {antar}, with "
        "Jupiter and Saturn in the sky"
    )


def years_section(facts: dict) -> dict:
    """Writes one card for each of the five years."""
    cards = []
    words = names_of(facts).bands
    bridged = False
    good = good_months(facts)
    for year, idea in zip(facts["years"], year_ideas(facts["years"])):
        band = year["band"]
        tone = f"{jupiter_text(year)} {idea}"
        # The first such year explains the tone, the others only use it.
        if year["tone"] == "contacts" and not bridged:
            tone = f"{jupiter_text(year)} {JUPITER_QUIET_YEAR} {idea}"
            bridged = True
        cards.append(card(
            f"Year {year['number']}: {year['dates']}",
            [
                f"Year {year['number']} has "
                f"{band_counts(year['bands'], words)} for you. "
                f"{extreme_months(year, good)}",
                tone,
            ],
            tag=f"{words[band]} for you", look=BAND_LOOKS[band],
        ))
    averages = []
    for year in facts["years"]:
        averages.append(number_text(year["average"]))
    years = best_years(facts)
    spread = years[0]["average"] - min(
        year["average"] for year in facts["years"]
    )
    if spread < 1:
        reading = (
            "They are close together, so the difference between two years is "
            "small. Look at single months instead."
        )
    elif spread < 2.5:
        reading = (
            "The difference is visible and not dramatic. Good habits can "
            "bridge it."
        )
    else:
        reading = (
            "The difference is large, so what you put aside in the better "
            "years may carry the quieter ones."
        )
    return section(
        "years", "Five years at a glance",
        [
            f"The averages of your five years are {join_words(averages)} out "
            f"of 10, in this order, {range_text(facts)}. {reading}",
            "The tone of each year comes from its support and from Jupiter "
            "together. A quieter year in which Jupiter touches your 2nd or "
            "11th house in half of its months or more is read as a year of "
            "openings through contacts and small wins.",
        ],
        facts=[
            dasha_proof(facts),
            "Tone of a year: its band and Jupiter at your 2nd or 11th house, "
            "our own modern method",
        ],
        rewrite=False, cards=cards,
        found=[f"{capital(years_text(years))} "
               f"{'has' if len(years) == 1 else 'have'} the highest average."],
        when=[f"Year 1 runs from {facts['years'][0]['dates']}."],
    )


# How the words of PD 20.2-13 are introduced, by the condition of the lord.
PERIOD_WORDS = {
    "strong": "It is strong, and for such a lord Phaladeepika speaks of",
    "medium": "It is of middle strength, so the good words of Phaladeepika "
              "apply in a modest way:",
    "weak": "It has little strength, so these matters may need more effort "
            "first:",
}


def period_card(facts: dict, period: dict) -> dict:
    """Takes one antardasha. Gives its card, tagged with the band of its
    months for this person.
    """
    lord = period["lord"]
    name = start_with_the(lord)
    if period["ruled"]:
        words = []
        for house in period["ruled"]:
            words.append(DASHA_WORDS[house])
        text = (
            f"{name} rules your {houses_text(period['ruled'])}. "
            f"{PERIOD_WORDS[period['condition']]} "
            f"{', as well as '.join(words)}."
        )
    else:
        text = (
            f"{name} rules no house. In money matters it acts for "
            f"{with_the(period['acts_for'])} and brings up your "
            f"{ordinal(period['house'])} house of "
            f"{TOPIC.areas.get(period['house'], area(period['house']))}."
        )
    paragraphs = [text]
    if period["maha"] == lord:
        paragraphs.append(
            f"{name} rules the mahadasha as well, so its tone is clear and "
            "undiluted."
        )
    elif period["from_maha"] == 1:
        paragraphs.append(
            f"{name} shares the sign of {with_the(period['maha'])}, the lord "
            "of the mahadasha, so the two act as one."
        )
    elif period["from_maha"] in HARD_HOUSES:
        paragraphs.append(
            f"Counted from {with_the(period['maha'])}, the lord of the "
            f"mahadasha, {with_the(lord)} stands in the "
            f"{ordinal(period['from_maha'])} place. That asks for more "
            "adjustment."
        )
    else:
        paragraphs.append(
            f"{name} stands in the {ordinal(period['from_maha'])} place from "
            f"{with_the(period['maha'])}, the lord of the mahadasha, so the "
            "two tend to work together."
        )
    band = band_of(facts["timing"], period["mean"])
    return card(
        f"{lord} within {period['maha']}", paragraphs,
        tag=f"{names_of(facts).bands[band]} for you", look=BAND_LOOKS[band],
        planet=lord,
        lists=[("Dates", [f"{period['start']} to {period['end']}"])],
    )


def periods_section(facts: dict) -> dict:
    """Writes about the antardashas and what their lords rule."""
    periods = facts["periods"]
    if not periods:
        return section(
            "periods", "Which planet brings what",
            ["Your cycle of 120 years is complete, so no planet rules the "
             "coming years by dasha. Only Jupiter and Saturn are read."],
            rewrite=False,
        )
    cards = []
    for period in periods:
        cards.append(period_card(facts, period))
    most = max(period["average"] for period in periods)
    bests = [period for period in periods if period["average"] == most]
    if len(periods) == 1:
        found = (
            f"One antardasha covers these years, that of "
            f"{with_the(bests[0]['lord'])} within "
            f"{with_the(bests[0]['maha'])}."
        )
    elif len(bests) == 1:
        found = (
            f"Of these periods, that of {with_the(bests[0]['lord'])} within "
            f"{with_the(bests[0]['maha'])} has the most support for income."
        )
    else:
        found = (
            "Of these periods, those of "
            f"{names_text([period['lord'] for period in bests])} share the "
            "most support for income."
        )
    when = []
    for period in bests[:2]:
        when.append(
            f"{period['lord']} within {period['maha']}: {period['start']} to "
            f"{period['end']}."
        )
    return section(
        "periods", "Which planet brings what",
        [
            "Each stretch of the coming years belongs to one planet, the lord "
            "of the antardasha. It tends to bring up the houses it rules. The "
            "cards show which ones, how strong the planet is, and how it gets "
            "on with the lord of the mahadasha.",
            "For the last point an old rule counts from the one planet to the "
            "other. The 6th, 8th and 12th places ask for more adjustment, and "
            "all others are easy.",
        ],
        facts=["Houses by lord: Phaladeepika 20.2-14, in calm words",
               "Place from the mahadasha lord: Phaladeepika 20.29"],
        rewrite=False, cards=cards, found=[found], when=when,
    )


def stay_dates(stay: dict) -> str:
    """Takes a stay of Jupiter. Gives its dates for the table."""
    if stay["starts_before"]:
        return f"until {stay['end']}"
    if stay["ends_after"]:
        return f"from {stay['start']}"
    return f"{stay['start']} to {stay['end']}"


def priced_stay(facts: dict) -> str:
    """Gives the dates of the stay of Jupiter for the question about prices:
    the first stay at a money door in stronger months, else the first in
    ordinary months. A stay that touches the quietest or least supported
    stretch is never chosen. "" when no stay fits.
    """
    quiet = named_window(facts, "quiet")
    avoid = None
    if quiet is not None:
        avoid = quiet["stretch"]
    for band in ("stronger", "ordinary"):
        for stay in facts["visits"]:
            if not stay["words"] or stay["band"] != band:
                continue
            first, last = stay_places(facts["timing"], stay)
            if avoid is not None and overlaps(
                avoid.first, avoid.length, first, last
            ):
                continue
            return stay_dates(stay)
    return ""


def visits_section(facts: dict) -> dict:
    """Lists when Jupiter reaches the 11th and the 2nd house, with the band
    of the months of each stay.

    A stay at a money door in quieter months gets the bridge sentence
    JUPITER_QUIET_STAY, and the question about prices is tied to a stay in
    stronger months, or in ordinary ones when there is none (priced_stay).
    """
    words = names_of(facts).bands
    rows = []
    when = []
    quiet_door = False
    for stay in facts["visits"]:
        dates = stay_dates(stay)
        what = "reaches neither"
        if stay["words"]:
            what = " and ".join(stay["words"])
            if len(when) < 3:
                when.append(f"Jupiter in {sign_name(stay['name'])} {what}: "
                            f"{dates}.")
            if stay["band"] == "quieter":
                quiet_door = True
        rows.append([dates, stay["name"], what, words[stay["band"]]])
    priced = priced_stay(facts)
    paragraphs = [
        "Jupiter is the planet of wealth, so its way through the sky deserves "
        "a list of its own. It matters most where it passes through or "
        "aspects your 11th house of income or your 2nd house of savings.",
        "An old rule says that a house does well while Jupiter stands in "
        "trine to its lord. Counting its passage and its aspects to the house "
        "itself is modern practice. In the scores only the 11th house and its "
        "lord count, with half a point. \"Your months\" compares the months "
        "of each stay with all the months of this report.",
    ]
    if quiet_door:
        paragraphs.append(
            f"{JUPITER_QUIET_STAY} The table marks those stays as "
            f"{words['quieter']}."
        )
    if not when:
        paragraphs.append(
            "In these five years Jupiter reaches neither house. The dasha "
            "planets then have more to say."
        )
    helps = (
        "Use Jupiter's stays for meeting people and collecting small wins, "
        "and keep the question of your price for a stronger month."
    )
    if priced:
        helps = (
            f"Use the stay {priced} for the question you usually postpone: "
            "is my work priced fairly?"
        )
    return section(
        "visits", "When Jupiter knocks at your money doors", paragraphs,
        facts=["Jupiter aspects the 5th, 7th and 9th sign from its place",
               "Trine rule: Phaladeepika 16.31-32"],
        table={"head": ["Dates", "Jupiter in", "Your 2nd and 11th house",
                        "Your months"],
               "rows": rows},
        rewrite=False, when=when, helps=[helps],
    )


# --- Fits best with --------------------------------------------------------

def style_why(row: dict) -> str:
    """Takes a way to earn. Gives its two best reasons for a table cell."""
    words = []
    for _, reason in row["reasons"][:2]:
        words.append(reason)
    if not words:
        return "no link with this way in your chart"
    return capital("; ".join(words)).replace("; The ", "; the ")


def style_card(row: dict) -> dict:
    """Takes a way to earn. Gives its card with every reason."""
    style = INCOME_STYLES[row["planet"]]
    reasons = []
    for worth, reason in row["reasons"]:
        reasons.append(f"{capital(reason)} ({worth:+g} to the fit score).")
    return card(
        row["name"], [style["fits"]], tag=f"fit score {row['points']}",
        look="good", planet=row["planet"],
        lists=[("Why", reasons), ("Try", [style["try"]])],
    )


def fits_section(facts: dict) -> dict:
    """Says which ways to earn suit the chart best, with all seven compared."""
    rows = facts["styles"]
    top = top_styles(facts)
    best = facts["timing"].best
    another = named_window(facts, "another")
    table = []
    for row in rows:
        table.append([
            row["name"], INCOME_STYLES[row["planet"]]["what"],
            style_why(row), str(row["points"]),
        ])
    if len(top) == 1:
        opening = (
            f"Of seven ways to earn, {style_names(top)} fits you best: "
            f"{INCOME_STYLES[top[0]['planet']]['what']}."
        )
        lead = rows[0]["points"] - rows[1]["points"]
        if lead == 1:
            opening += (
                " The lead is only one in the fit score, so read the next one "
                "too."
            )
        found = (
            f"{top[0]['name']} has a fit score of {top[0]['points']}, the "
            "highest of the seven ways to earn."
        )
    else:
        opening = (
            f"{capital(NUMBER_WORDS[len(top)])} ways to earn share the first "
            "place in your chart: "
            f"{style_names(top)}. They count as equal."
        )
        found = (
            f"{capital(style_names(top))} share the first place, with a fit "
            f"score of {top[0]['points']} each."
        )
    this_way = "this way" if len(top) == 1 else "one of these ways"
    weak = []
    for row in top:
        if facts["book"]["all_planets"][row["planet"]]["condition"] == "weak":
            weak.append(row["planet"])
    if weak:
        # Places and links can put a way first although its planet is weak.
        verb = "is one" if len(weak) == 1 else "are two"
        if len(weak) > 2:
            verb = "are some"
        opening += (
            f" {capital(names_text(weak))} {verb} of your weaker planets, so "
            "the fit comes from houses and links, and skill may take some "
            "practice."
        )
    if any(row["planet"] == "Sun" for row in top):
        opening += f" {ANCHOR_CLIENTS}"
    good = separate_good(facts)
    if good is None:
        when = [
            f"A first step towards {this_way} has the most support from "
            f"{best.dates}.",
        ]
        if another is not None:
            when.append(
                f"The next good time for it is {another['stretch'].dates}."
            )
    else:
        when = [
            f"The nearest good time for a first step towards {this_way}: "
            f"{from_to(good.start, good.end)}.",
            f"{most_support(facts)} for it: {best.dates}.",
        ]
        if another is not None and not touches(another["stretch"], good):
            when.append(f"Also good for it: {another['stretch'].dates}.")
    return section(
        "fits", "The ways to earn that suit you",
        [
            opening,
            "Each way belongs to one planet and two houses. Its fit score "
            "grows when that planet is strong, when it touches your 2nd or "
            "11th house, when it stands behind your work in D9, and when the "
            "lords of savings or income sit in its houses.",
            "The list compares kinds of income, not professions. The same "
            "trade can be done for a salary, by the job or in a team.",
        ],
        facts=["Fit score by our own method, with house meanings from Brihat "
               "Parashara Hora Shastra 11",
               "Livelihood by the D9 sign of the 10th lord: Phaladeepika 5"],
        table={"head": ["Way to earn", "What it is", "Why", "Fit score"],
               "rows": table},
        rewrite=False, tag="modern method", found=[found], when=when,
        helps=[
            "Before you change anything, find out how the work you already "
            "have could move one step in this direction.",
        ],
    )


def mix_section(facts: dict) -> dict:
    """Describes the best ways to earn one by one, and names the last one."""
    rows = facts["styles"]
    # Ways with equal points are shown together or not at all.
    cards = []
    for points in sorted({row["points"] for row in rows}, reverse=True):
        group = [row for row in rows if row["points"] == points]
        if cards and len(cards) + len(group) > MOST_STYLE_CARDS:
            break
        for row in group:
            cards.append(style_card(row))
    main = (
        "The first card can be read as your main stream, and the next ones as "
        "side streams that get along with it."
    )
    if len(top_styles(facts)) > 1:
        main = (
            "The first cards have equal fit scores, so any of them can be "
            "your main stream and another one the side stream."
        )
    last = rows[-1]
    lowest = []
    for row in rows:
        if row["points"] == last["points"]:
            lowest.append(row)
    if len(lowest) == 1:
        ending = (
            f"At the other end stands {style_names(lowest)}. It may still "
            "work for you. It simply has fewer supports, so it tends to take "
            "more practice and a little more structure."
        )
    else:
        ending = (
            f"At the other end stand {style_names(lowest)}, with equal fit "
            "scores. They may still work for you, with more practice and a "
            "little more structure."
        )
    return section(
        "fits-mix", "A main stream and a side stream",
        [
            f"Most people do not live from one source all their life. {main}",
            ending,
        ],
        rewrite=False, cards=cards,
        helps=[
            "Try a side stream for three months in a small form, and write "
            "down what an hour of it brought you.",
        ],
    )


def fits_chapter(facts: dict) -> tuple[list[dict], list[dict]]:
    """Puts the two sections and the drawing of the ways to earn together."""
    rows = facts["styles"]
    bars = []
    for place, row in enumerate(rows):
        look = "field"
        if row["points"] == rows[0]["points"]:
            look = "marigold"
        elif place < 3:
            look = "ink"
        bars.append({
            "name": row["name"], "value": row["points"], "look": look,
            "text": f"fit score {row['points']}", "planet": row["planet"],
        })
    drawing = bars_scene(
        "fits", "Seven ways to earn, compared",
        "The longest bar fits your chart best. The planet in front of it is "
        "the one that stands for this way.", bars,
        max(rows[0]["points"], 1),
    )
    drawing["legend"] = [
        {"look": "marigold", "label": "Fits best"},
        {"look": "ink", "label": "Among the first three"},
        {"look": "field", "label": "The others"},
    ]
    return chapter(FITS, [fits_section(facts), mix_section(facts)]), [drawing]


# --- How we worked this out ------------------------------------------------

# The same in every report, so that the public method page can show it too.
METHOD_TEXT = [
    "Money is read from the 11th house of income, the 2nd of savings, the 9th "
    "of fortune and the 5th of judgement, with Jupiter and Venus as natural "
    "planets. Two of these houses are linked when their lords share a sign, "
    "exchange signs or aspect each other, when one planet rules both, or when "
    "one lord sits in the other house.",
    "Each planet gets points for its ties to income: 4 if it rules the 11th "
    "house, 3 for the 2nd, 2 for the 9th and 2 for the 5th, 3 if it sits in "
    "the 11th, 2 if it sits with the 11th lord and 1 if it aspects the 11th. "
    "Jupiter gets 2 more and Venus 1. A planet that only sits in the 2nd, "
    "5th or 9th house gets no points; the report still names that place.",
    "Rahu and Ketu rule and aspect no house here. Besides the points for "
    "where they sit, they get half the points of the best linked planet in "
    "their sign, or of the lord of that sign if they sit alone.",
    "A month has 0 to 10 points. Up to 5 come from the ties of the two "
    "running dasha lords, 40% for the mahadasha and 60% for the antardasha, "
    "and up to 2 from their strength. From the Moon, Jupiter gives 1 point "
    "in the 2nd, 5th, 7th, 9th or 11th sign, and Saturn gives 1 in the 3rd, "
    "6th or 11th and takes 1 away in the 12th, 1st, 2nd, 4th or 8th. Each "
    "adds half a point while it reaches the 11th house or the sign of its "
    "lord.",
    "Each month is called stronger, ordinary or quieter by the third of your "
    "own range of scores that it falls in. The strongest stretch is the "
    "half-year with the highest total. The next strongest stretch begins at "
    "least 12 months before or after it, and outside the stronger months "
    "next to it. A half-year outside those months that averages within half "
    "a point of it comes first, however near it lies. The quietest stretch "
    "is the "
    "lowest half-year that overlaps neither; when its average is not among "
    "your quieter months, it is called the least supported stretch.",
    "Your nearest good stretch is the first run of two or more stronger "
    "months that begins within 18 months. It comes first in the answer when "
    "the strongest stretch does not open within two months. When no such run "
    "is near and even the best months of the coming twelve are quieter on "
    "average, they are named as the least quiet, for preparing, together "
    "with the next run of stronger months.",
    "D2 follows Parashara: two halves of 15 degrees, the Sun's and the "
    "Moon's. Other ways to draw a D2 exist. We use this one because four old "
    "books agree on it. With 5 or more of the seven planets in one half, that "
    "half names your style, otherwise it is a blend. The other part of the "
    "name is the element of the sign on your 2nd house.",
    "For each way to earn, its planet gives 3 points if it is strong and 1 if "
    "it is of middle strength, 3 if it rules the D9 sign of your 10th lord, "
    "and 2 if it rules, joins or aspects your 2nd or 11th house. Each of the "
    "2nd and 11th lords adds 2 in one of the two houses of that way, and each "
    "of these houses adds 1 if it has 30 points or more.",
    "The houses, the lords, the yogas, D2 and the 19 rules are classical. The "
    "name of your style, the leaks, the seven ways to earn and the number of "
    "points for each rule are our own modern method. The old verses about "
    "hardship are left out on purpose.",
    "Sources: Brihat Parashara Hora Shastra chapters 6, 7, 11, 13, 20, 22, "
    "24, 34, 41 and 72, and Phaladeepika chapters 2, 5, 15, 16, 20, 24 and "
    "26, read in English translations.",
]


def short_source(source: str) -> str:
    """Takes a source. Gives it with the short names of the two books."""
    source = source.replace("Brihat Parashara Hora Shastra", "BPHS")
    return source.replace("Phaladeepika", "PD")


def rules_section(facts: dict) -> dict:
    """Lists all 19 rules with their verse, and which of them are met."""
    numbers = rule_numbers()
    rows = []
    for rule_id, number in numbers.items():
        if rule_id in DHANA:
            rule = DHANA_RULES[rule_id]
            about = YOGA_TYPES[rule_id]
        else:
            rule = WEALTH_RULES[rule_id]["rule"]
            about = WEALTH_RULES[rule_id]
        answer = "not here"
        if rule_id in facts["met"]:
            answer = "yes"
        share = "under 1%"
        if about["share"]:
            share = f"{about['share']}%"
        rows.append([
            str(number), rule, short_source(about["source"]), share, answer,
        ])
    return section(
        "rules", "The 19 old rules, one by one",
        [
            "BPHS is Brihat Parashara Hora Shastra and PD is Phaladeepika. An "
            "angle is the 1st, 4th, 7th or 10th house, and a trine the 5th or "
            "9th. Kind planets are Jupiter, Venus, the growing Moon, and "
            "Mercury when no harsh planet shares its sign.",
            "The shares are our own count in 1,500 random births in India. "
            "Where a verse can be read in two ways, we use the narrower one.",
        ],
        table={
            "head": ["No.", "Rule", "Verse", "Found in", "Yours"],
            "rows": rows,
        },
        rewrite=False,
    )


def method_section(facts: dict) -> dict:
    """Gives the section that explains the calculation. No AI touches it."""
    rows = []
    links = facts["book"]["links"]
    for name in PLANET_NAMES:
        texts = []
        for link in links[name]:
            texts.append(f"{link.text} ({link.points:g})")
        words = "No tie"
        if texts:
            words = f"{name} {'; '.join(texts)}"
        rows.append([name, words, f"{link_total(links[name]):g}"])
    rows.sort(key=lambda row: -float(row[2]))
    return section(
        "method", "The method, step by step", list(METHOD_TEXT),
        table={"head": ["Planet", "Ties to income", "Points"], "rows": rows},
        rewrite=False,
    )


def last_section() -> dict:
    """Closes the report with the required sentence."""
    return section(
        "last", "Before you close this book",
        [
            "Keep what rings true, test it in daily life and forget the rest. "
            "For decisions about money, a person who knows your real figures "
            "can tell you more than any chart.",
            NOT_ADVICE,
        ],
        rewrite=False,
    )


# --- The top of the report -------------------------------------------------

def first_line(facts: dict) -> str:
    """Gives the first key point: the next good stretch for income, or the
    best months of the coming year, or the next change when they are even.
    "" when the strongest stretch is open or near, because the line about
    it says so. When the best months of the coming year are all quieter for
    this person, they are "the least quiet", never "the most support".
    """
    timing = facts["timing"]
    today = facts["book"]["today"]
    if strongest_is_soon(timing, today):
        return ""
    near = nearest_stretch(timing, today)
    if near is not None:
        return (
            "Your next good stretch for income: "
            f"{from_to(near.start, near.end)} "
            f"({average_text(facts, near)} of 10)."
        )
    run = best_months_of_year(coming_year(timing, today))
    dates = months_text([m.month for m in run])
    is_part = False
    if len(dates) > LONGEST_MONTHS:
        # Several groups of months: a key point has room for the best only.
        run = highest_months(run)
        dates = months_text([m.month for m in run])
    if len(dates) > LONGEST_MONTHS:
        run = main_run(run)
        dates = months_text([m.month for m in run])
        is_part = True
    if run and run_is_quieter(timing, run):
        ending = "the least quiet, good for preparing."
        if is_part:
            ending = "among the least quiet, for preparing."
        return (
            f"Your next 12 months are quieter for you; {dates} "
            f"{'is' if len(run) == 1 else 'are'} {ending}"
        )
    if run:
        verb = "has" if len(run) == 1 else "have"
        ending = "the most support for income."
        if is_part:
            verb = "is" if len(run) == 1 else "are"
            ending = "among the months with the most support for income."
        return f"In the next 12 months, {dates} {verb} {ending}"
    return next_year_line(
        timing, today, facts["book"], names_of(facts), short=True
    )


def later_line(facts: dict) -> str:
    """Gives the key point of the next good stretch for income when the
    coming year is all quieter and no good stretch lies within 18 months:
    the first run of stronger months, at any distance. "" in every other
    case, and when that run touches the span of the strongest stretch, whose
    own key point follows.
    """
    timing = facts["timing"]
    today = facts["book"]["today"]
    if strongest_is_soon(timing, today):
        return ""
    if nearest_stretch(timing, today) is not None:
        return ""
    run = best_months_of_year(coming_year(timing, today))
    if not (run and run_is_quieter(timing, run)):
        return ""
    later = next_good_run(timing, today)
    if later is None:
        return ""
    low, high = span_places(timing)
    if overlaps(later.first, later.length, low, high):
        return ""
    return (
        f"Your next good stretch for income: {from_to(later.start, later.end)}"
        f" ({average_text(facts, later)} of 10)."
    )


def strongest_line(facts: dict) -> str:
    """Gives the key point of the strongest stretch, with its margin."""
    timing = facts["timing"]
    best = timing.best
    today = facts["book"]["today"]
    dates = f"{best.dates} ({average_text(facts, best)} of 10"
    near = nearest_stretch(timing, today)
    if near is not None and not strongest_is_soon(timing, today):
        # The line above names the next good stretch. When the two share
        # months, the reader is told how they belong together.
        if lies_within(best, near):
            return f"Your strongest six months lie within it: {dates})."
        if lies_within(near, best):
            return (
                f"It lies in your strongest six months: {dates} on average)."
            )
    line = f"{strongest_name(facts)}: {dates})"
    if best.start - today <= 0:
        return f"{line}, open now."
    close = close_words(facts)
    if close and len(f"{line}; {close}.") <= SHORT_KEY_POINT:
        return f"{line}; {close}."
    return f"{line}."


def close_words(facts: dict) -> str:
    """Names what comes close to the strongest stretch, for its key point:
    a separate close stretch that no other key point names ("March 2028 to
    August 2028 comes close"), or the span of almost equal months around it
    ("support stays near it from August 2030 to November 2031"). "" when
    nothing comes close, or when the close stretch overlaps the next
    strongest or the nearest good stretch, which have key points of their
    own.
    """
    timing = facts["timing"]
    low, high = span_places(timing)
    # Stretches that other key points name already.
    named = []
    another = named_window(facts, "another")
    if another is not None:
        named.append(another["stretch"])
    near = nearest_stretch(timing, facts["book"]["today"])
    if near is not None:
        named.append(near)
    for rival in rivals(timing):
        if overlaps(rival.first, rival.length, low, high):
            continue
        if not any(overlaps(rival.first, rival.length, other.first,
                            other.first + other.length - 1)
                   for other in named):
            return f"{rival.dates} comes close"
    if span_is_wider(timing):
        first = timing.months[low].month
        last = timing.months[high].month
        return f"support stays near it from {from_to(first, last)}"
    return ""


def earn_line(facts: dict) -> str:
    """Gives the key point of the ways to earn, naming every tied one."""
    styles = top_styles(facts)
    if len(styles) == 1:
        return f"The way to earn that suits you best is {style_names(styles)}."
    if len(styles) == 2:
        return f"Two ways to earn tie for you: {style_names(styles)}."
    number = capital(NUMBER_WORDS[len(styles)])
    line = f"{number} ways to earn tie for first: {style_names(styles)}."
    if len(line) <= SHORT_KEY_POINT:
        return line
    return (
        f"{number} ways to earn tie for first, among them "
        f"{style_names(styles[:2])}."
    )


def key_points(facts: dict) -> list[str]:
    """Takes the facts. Gives the report in at most six short lines, and one
    on how firm the dates are.

    The dates come first: the next good stretch, the strongest and the next
    strongest stretch, and a new mahadasha. Then the money style, the
    quietest stretch, the ways to earn, the first leak and the old rules,
    as long as there is room.
    """
    door = facts["rooms"][11]["lord"]
    lines = [first_line(facts), later_line(facts), strongest_line(facts)]
    another = named_window(facts, "another")
    if another is not None:
        stretch = another["stretch"]
        lines.append(
            f"{another['role']['name']}: {stretch.dates} "
            f"({average_text(facts, stretch)} of 10)."
        )
    lines.extend(maha_change_points(facts["book"])[:1])
    lines.append(
        f"Your money style is {facts['style']['name']}, and "
        f"{with_the(door)} is your door of income."
    )
    quiet = named_window(facts, "quiet")
    if quiet is not None:
        lines.append(
            f"{quiet['role']['name']}: {quiet['stretch'].dates}, for "
            "preparing and finishing."
        )
    lines.append(earn_line(facts))
    lines.append(
        f"The first money leak to watch: {facts['leaks'][0]['title'].lower()}."
    )
    number = len(facts["met"])
    old_rules = f"{number} of 19 old rules on wealth fit your chart"
    if number == 0:
        old_rules = "No rule of the 19 old ones on wealth fits your chart"
    elif number == 1:
        old_rules = "1 of 19 old rules on wealth fits your chart"
    doors = len(open_doors(facts))
    verb = "is" if doors == 1 else "are"
    lines.append(
        f"{old_rules}, and {doors} of 6 pairs of money houses {verb} linked."
    )
    lines = [line for line in lines if line]
    return [*lines[:6], support_point(facts["book"])]


def focus_planets(facts: dict) -> list[dict]:
    """Takes the facts. Gives the planets to mark in the birth chart."""
    candidates = [
        (facts["rooms"][11]["lord"], "rules your 11th house"),
        (facts["rooms"][2]["lord"], "rules your 2nd house"),
        ("Jupiter", "is the natural planet of wealth"),
    ]
    antar = facts["windows"]["strongest"]["antar"]
    if antar:
        candidates.append(
            (antar, "runs an antardasha in your strongest months")
        )
    for name in facts["rooms"][11]["planets"]:
        candidates.append((name, "sits in your 11th house"))
    candidates.append(("Venus", "is a natural planet of comfort"))
    return pick_focus(candidates)


HOW = (
    *HOW_SCORED,
    "Read the windows as times for earning, such as a talk about your rate "
    "or your pay, a new offer or an open bill.",
)


def highlight(facts: dict) -> dict:
    """Gives the box at the top: the next good stretch for income when one
    lies ahead within NEAR_MONTHS, with the strongest stretch below it;
    otherwise the strongest stretch with its average and the person's range.
    """
    timing = facts["timing"]
    best = timing.best
    today = facts["book"]["today"]
    near = None
    if not strongest_is_soon(timing, today):
        near = nearest_stretch(timing, today)
    if near is not None:
        name = names_of(facts).strongest
        if shorter_is_higher(facts):
            name = strongest_name(facts)
        return {
            "small": "Your next good stretch for income",
            "big": from_to(near.start, near.end),
            "note": f"Average {average_text(facts, near)} out of 10. "
                    f"{name}: {best.dates}, "
                    f"{average_text(facts, best)} out of 10",
        }
    return {
        "small": "Strongest stretch for income",
        "big": best.dates,
        "note": f"Average {average_text(facts, best)} out of 10, "
                f"{range_text(facts)}",
    }


def build_text(facts: dict) -> dict:
    """Takes the facts. Gives the top box, key points, drawing and sections."""
    shared, drawings = shared_chapters(facts["book"], HOW)
    fits, more = fits_chapter(facts)
    drawings = [
        hora_scene(facts), ledger_scene(facts), coins_scene(facts),
        stacks_scene(facts), calendar_scene(facts), *drawings, *more,
    ]
    sections = [
        *chapter("Your answer", [
            answer_section(facts), limits_section(), map_section(facts),
        ]),
        *shared["foundations"],
        *chapter("Your natural money style", [
            style_section(facts), hora_section(facts), plenty_section(facts),
        ]),
        *chapter("Money strengths and money leaks", [
            strengths_section(facts), yogas_section(facts),
            leaks_section(facts),
        ]),
        *chapter("Income windows and quieter stretches", [
            years_section(facts), best_section(facts), careful_section(facts),
            periods_section(facts), visits_section(facts),
        ]),
        *shared["when"], *fits, *shared["planets"], *shared["houses"],
        *shared["year"], *shared["questions"],
        *remedies_chapter("wealth", facts["book"]),
        *chapter("How we worked this out", [
            rules_section(facts), method_section(facts), last_section(),
        ]),
    ]
    return {
        "highlight": highlight(facts),
        "key_points": key_points(facts),
        "focus": focus_planets(facts),
        "graphic": map_scene(facts),
        "more_graphics": drawings,
        "sections": sections,
    }


REPORT = ReportType(
    id="wealth",
    icon="coins",
    title="Money and Wealth Report",
    subtitle="How you earn and when, with no financial advice",
    group="Career & Money",
    promise="Your money style, and five years of income windows.",
    details="How you earn, keep and lose money by habit: your money houses, "
            "wealth yogas and D2 chart, the ways to earn that suit you, and "
            "your strongest and quietest months for five years.",
    calculated="the score of each month, the windows, the D2 chart, the old "
               "rules on wealth, the points for seven ways to earn, and the "
               "planets, houses and dasha periods behind them",
    calculate=calculate,
    build_text=build_text,
    full_price=WORK_PRICE,
    method_label="Not financial advice",
    method_note=NOT_ADVICE,
    charts=("d1", "d9"),
    pages=56,  # the median of 9 random charts; the sample has 56
    graphics=18,
    inside=(
        "Your strongest and quietest income stretches, with dates",
        "Your natural money style and the leaks to watch",
        "Dhana yogas and 17 more old rules, each with its verse",
        "Seven ways to earn, ranked for your chart",
        "Your D2 Hora chart, explained planet by planet",
    ),
)
