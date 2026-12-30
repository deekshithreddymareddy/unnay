"""What the yogas report calculates besides the yogas themselves.

The yogas, their conditions and their power are in vama/yogas.py and are not
changed here. This file adds:

1. When a yoga wakes up: the next mahadasha, antardasha and pratyantardasha of
   the planets that form it, and the next time Jupiter and Saturn pass over
   them. It uses the same rule as vama/yogas.py: a yoga wakes in the dasha of a
   forming planet, and Rahu and Ketu act for the lord of their sign.
2. Combinations that are nearly complete, with the one condition that is open.
   The conditions are those of the verses in vama/yogas.py. To list what is
   nearly there is a modern method of our own.
3. The score of the next 60 months, for the shared chapters.
"""

from dataclasses import replace
from datetime import datetime, timedelta

from ..chart import Chart
from ..chart_rules import (
    aspect_each_other, aspects_planet, condition, exchange_signs, good_planets,
    lord_of_house, planet_for_condition, planets_in_house, reaches_sign,
    same_sign, sign_of_planet, sign_on_date, strength_total,
    with_or_aspected_by,
)
from ..constants import PLANET_NAMES, SIGNS
from ..dasha import Period
from ..planet_rules import (
    count_houses, degrees_apart, dignity, houses_ruled, is_combust, is_exalted,
    join_words,
)
from ..question_strength import SCORED_PLANETS
from ..spouse_timing import NODES, Link, Month, ordinal
from ..topic_timing import (
    ANTARDASHA_SHARE, CONDITION_POINTS, DASHA_MOST, JUPITER_HELPS,
    MAHADASHA_SHARE, MONTHS, MOON_TRANSIT_POINTS, SATURN_HELPS, SATURN_SLOWS,
    TOUCH_POINTS, ScoredMonth, Timing, find_timing, level_of, link_total,
    local_month,
)
from ..yogas import (
    DHANA_FROM_FIFTH, DHANA_FROM_LAGNA, HARD_HOUSES, KENDRAS, MAHAPURUSHA,
    RAJA_HOUSES, TRIKONAS, YOGA_TYPES, angle_points, find_amala, five_at,
    in_order, is_at_home, names_with_verb, raja_house_pairs, wakes_yoga,
)
from .base import with_the
from .book_facts import (
    Topic, coming_pratyantars, day_text, month_text, visits_in,
)
from .topics.yogas import TOPIC

RAJA_IDS = ("raja", "raja_weaker")

# --- Waking up ---
LONG_TURN_YEARS = 30  # a mahadasha that begins later is not named
YEARS_BEFORE = 2  # the wake-up timeline begins this long before today
YEARS_AFTER = 10
PARTS_AHEAD = 60  # pratyantardashas that are searched, about three to ten years

# Found and described, but not counted as yogas of the chart: a Yogakaraka is
# a planet that every chart of the same lagna has, and Kemadruma is a Moon
# that stands by itself, not a gift. The free kundli page leaves out the same
# two (vama_web/kundli_view.py NOT_ON_FREE_PAGE), so both give one count.
NOT_COUNTED = ("yogakaraka", "kemadruma")
# A short turn (pratyantardasha) is named only if it lasts this long.
SHORTEST_TURN_DAYS = 30

# --- How common things are, in percent of charts ---
# Counted in the same 1,500 random births as the shares in vama/yogas.py
# (scripts/count_yogas.py, seed 12). The number of yogas leaves out the two
# patterns of NOT_COUNTED, as the report does.
SHARE_BY_NUMBER = {
    0: 0.4, 1: 3.9, 2: 9.5, 3: 16.9, 4: 20.4, 5: 19.5, 6: 14.4, 7: 7.8,
    8: 3.7, 9: 2.1, 10: 1.4,
}
MOST_COUNTED = 10  # the last entry stands for ten and more
SHARE_WITH_RAJA = 62  # with at least one, full or weaker

# --- Points for the months ---
LEAST_YOGA_POINTS = 2  # so that a mild yoga counts more than a house alone
TALENT_HOUSES = {
    9: "good fortune", 10: "action that is seen", 5: "ideas and learning",
    1: "self",
}

# --- Nearly complete ---
NEAR_DEGREES = 10  # between the Sun and Mercury, across a sign border
MOST_NEAR_RAJA = 2


# --- Names -----------------------------------------------------------------

def short_name(name: str) -> str:
    """Takes a yoga's name. Gives it without a comma.

    "Raja yoga, weaker form" becomes "Raja yoga (weaker form)".
    """
    return name.replace(", weaker form", " (weaker form)")


def planets_text(names: list[str]) -> str:
    """Takes planets. Gives "the Sun and Mars"."""
    words = []
    for name in names:
        words.append(with_the(name))
    return join_words(words)


def count_raja(yogas: list[dict]) -> dict[str, int]:
    """Takes the yogas. Gives how many Raja yogas are full and weaker."""
    counts = {"raja": 0, "raja_weaker": 0}
    for yoga in yogas:
        if yoga["id"] in counts:
            counts[yoga["id"]] += 1
    return counts


# --- When a yoga wakes up --------------------------------------------------

def period_facts(chart: Chart, period: Period, maha: str = "") -> dict:
    """Takes a dasha period. Gives its planet and its exact days.

    "acts" is the planet it stands for, which differs for Rahu and Ketu only.
    "month" is the month in which it begins, for the age at its start,
    "end_month" the month in which it ends, and "days" is its length in
    whole days. "begins" is the moment it begins, to compare with other
    periods.
    """
    return {
        "lord": period.lord, "maha": maha, "begins": period.start,
        "acts": planet_for_condition(chart, period.lord),
        "start": day_text(chart, period.start),
        "end": day_text(chart, period.end),
        "month": local_month(chart, period.start),
        "end_month": local_month(chart, period.end),
        "days": (period.end - period.start).days,
    }


def running_for(chart: Chart, yoga: dict, now: datetime) -> list[dict]:
    """Takes a yoga. Gives the running periods that wake it, the long one first.

    Each has "level": "mahadasha", "antardasha" or "pratyantardasha".
    """
    running = chart.dasha.at(now)
    if running is None:
        return []
    maha, antar = running
    periods = [("mahadasha", maha, ""), ("antardasha", antar, maha.lord)]
    for part in coming_pratyantars(chart, now, 1):
        short = Period(part["lord"], part["start"], part["end"])
        periods.append(("pratyantardasha", short, maha.lord))
    rows = []
    for level, period, maha_lord in periods:
        if wakes_yoga(chart, period.lord, yoga):
            facts = period_facts(chart, period, maha_lord)
            facts["level"] = level
            rows.append(facts)
    return rows


def next_mahadasha(chart: Chart, yoga: dict, now: datetime) -> dict | None:
    """Takes a yoga. Gives the next mahadasha that wakes it, or None.

    One that begins more than 30 years ahead is of no use to the reader.
    """
    latest = now + timedelta(days=LONG_TURN_YEARS * 365.25)
    for maha in chart.dasha.mahadashas:
        if now < maha.start <= latest and wakes_yoga(chart, maha.lord, yoga):
            return period_facts(chart, maha)
    return None


def next_antardasha(chart: Chart, yoga: dict, now: datetime) -> dict | None:
    """Takes a yoga. Gives the next antardasha that wakes it, or None."""
    for maha in chart.dasha.mahadashas:
        for antar in maha.antardashas:
            if antar.start > now and wakes_yoga(chart, antar.lord, yoga):
                return period_facts(chart, antar, maha.lord)
    return None


def next_pratyantardasha(
    chart: Chart, yoga: dict, now: datetime, parts: list[dict]
) -> dict | None:
    """Takes a yoga and the coming short periods. Gives the next for it.

    Only a period of SHORTEST_TURN_DAYS or more counts: a turn of eleven
    days is too short to plan with.
    """
    for part in parts:
        if part["start"] <= now or not wakes_yoga(chart, part["lord"], yoga):
            continue
        period = Period(part["lord"], part["start"], part["end"])
        if (period.end - period.start).days >= SHORTEST_TURN_DAYS:
            return period_facts(chart, period)
    return None


def next_pass(
    chart: Chart, slow: str, planets: list[str], now: datetime
) -> dict | None:
    """Takes Jupiter or Saturn and the planets of a yoga.

    Gives when it next passes through the birth sign of one of them. A pass
    is a whole visit to the sign, with its returns after a turn, found with
    visits_in() of book_facts.py, the same data as the house sections, so
    that the two chapters always give the same dates.

    "start" and "end" are the days of its first stay, "until" is the day on
    which the whole visit ends, and "breaks" are the times in between, such
    as ("January 2027", "June 2027"). "runs_now" is True if it is there
    today, and "years_ahead" is how far ahead the pass begins (0 if it runs
    now).
    """
    years = 13 if slow == "Jupiter" else 31  # a little more than one round
    end = now + timedelta(days=years * 365.25)
    first = None
    for planet in planets:
        sign = sign_of_planet(chart, planet)
        visits = visits_in(slow, sign, now, end)
        if visits and (first is None or visits[0][0][0] < first[1][0][0]):
            first = (sign, visits[0])
    if first is None:
        return None
    sign, visit = first
    over = []
    for planet in planets:
        if sign_of_planet(chart, planet) == sign:
            over.append(planet)
    breaks = []
    for (_, gone), (back, _) in zip(visit, visit[1:]):
        breaks.append((month_text(chart, gone), month_text(chart, back)))
    begins, first_end = visit[0]
    return {
        "slow": slow, "over": over, "sign": SIGNS[sign],
        "start": day_text(chart, begins),
        "end": day_text(chart, first_end),
        "until": day_text(chart, visit[-1][1]),
        "breaks": breaks,
        "runs_now": begins <= now,
        "years_ahead": max((begins - now).days, 0) / 365.25,
    }


def awake_spans(chart: Chart, yoga: dict, now: datetime) -> list[dict]:
    """Takes a yoga. Gives when it is awake on the wake-up timeline.

    "from" and "to" are shares of the whole timeline, 0 to 1. "both" is True
    while the mahadasha and the antardasha wake it together.
    """
    begin = now - timedelta(days=YEARS_BEFORE * 365.25)
    length = timedelta(days=(YEARS_BEFORE + YEARS_AFTER) * 365.25)
    end = begin + length
    spans = []
    for maha in chart.dasha.mahadashas:
        for antar in maha.antardashas:
            if antar.end <= begin or antar.start >= end:
                continue
            by_maha = wakes_yoga(chart, maha.lord, yoga)
            by_antar = wakes_yoga(chart, antar.lord, yoga)
            if not by_maha and not by_antar:
                continue
            spans.append({
                "from": max((antar.start - begin) / length, 0),
                "to": min((antar.end - begin) / length, 1),
                "both": by_maha and by_antar,
            })
    return spans


def wake_facts(
    chart: Chart, yoga: dict, now: datetime, parts: list[dict]
) -> dict:
    """Takes a yoga and the coming short periods. Gives all its dates."""
    return {
        "running": running_for(chart, yoga, now),
        "maha": next_mahadasha(chart, yoga, now),
        "antar": next_antardasha(chart, yoga, now),
        "pratyantar": next_pratyantardasha(chart, yoga, now, parts),
        "Jupiter": next_pass(chart, "Jupiter", yoga["planets"], now),
        "Saturn": next_pass(chart, "Saturn", yoga["planets"], now),
        "spans": awake_spans(chart, yoga, now),
    }


def mahadasha_rows(
    chart: Chart, yogas: list[dict], now: datetime
) -> list[dict]:
    """Takes the yogas. Gives every mahadasha and the yogas that it wakes.

    It begins at birth and stops with the last one that starts within the next
    40 years. "time" is "past", "now" or "coming".
    """
    latest = now + timedelta(days=40 * 365.25)
    rows = []
    for maha in chart.dasha.mahadashas:
        if maha.start > latest:
            continue
        time = "coming"
        if maha.end <= now:
            time = "past"
        elif maha.start <= now:
            time = "now"
        woken = []
        for yoga in yogas:
            if wakes_yoga(chart, maha.lord, yoga):
                woken.append(yoga)
        facts = period_facts(chart, maha)
        facts.update(
            time=time, woken=woken, first_year=maha.start.year,
            last_year=maha.end.year,
        )
        rows.append(facts)
    return rows


# --- Nearly complete -------------------------------------------------------

def near(
    yoga_id: str, words: str, planets: list[str], have: list[str], missing: str
) -> dict:
    """Builds one entry of the list of nearly complete combinations.

    words is the key in NEAR_WORDS. have lists the conditions that are met, and
    missing is the open one. Both are written as facts without a full stop.
    """
    return {
        "id": yoga_id, "words": words, "planets": in_order(planets),
        "name": short_name(YOGA_TYPES[yoga_id]["name"]),
        "share": YOGA_TYPES[yoga_id]["share"],
        "source": YOGA_TYPES[yoga_id]["source"],
        "have": have, "missing": missing,
    }


def near_mahapurusha(chart: Chart) -> list[dict]:
    """Gives the five great yogas where only the house is missing."""
    result = []
    for planet, yoga_id in MAHAPURUSHA.items():
        sign = sign_of_planet(chart, planet)
        house = chart.planets[planet].house
        if house in KENDRAS:
            continue
        if is_at_home(chart, planet):
            kind = "its own sign"
        elif is_exalted(planet, sign):
            kind = "its sign of exaltation"
        else:
            continue
        result.append(near(
            yoga_id, yoga_id, [planet],
            [f"{planet} is in {kind}, {SIGNS[sign]}"],
            f"{planet} sits in your {ordinal(house)} house, and the verse asks "
            "for house 1, 4, 7 or 10",
        ))
    return result


def great_rows(chart: Chart) -> list[dict]:
    """Gives the two conditions of each of the five great-person yogas.

    Each row is {"planet", "id", "sign": True if the planet is in its own or
    exaltation sign, "angle": True if it sits in house 1, 4, 7 or 10}. Both
    together form the yoga, as in find_mahapurusha of vama/yogas.py.
    """
    rows = []
    for planet, yoga_id in MAHAPURUSHA.items():
        sign = sign_of_planet(chart, planet)
        good_sign = is_at_home(chart, planet) or is_exalted(planet, sign)
        rows.append({
            "planet": planet, "id": yoga_id, "sign": good_sign,
            "angle": chart.planets[planet].house in KENDRAS,
        })
    return rows


def near_gajakesari(chart: Chart) -> list[dict]:
    """Gives Gajakesari if Jupiter is in an angle and one condition is open."""
    angles = angle_points(chart, "Jupiter")
    if not angles:
        return []
    jupiter = chart.planets["Jupiter"]
    level = dignity(
        "Jupiter", jupiter.point.sign_index, jupiter.point.degree_in_sign
    )
    helpers = []
    for name in good_planets(chart):
        if with_or_aspected_by(chart, "Jupiter", name):
            helpers.append(name)

    have = [f"Jupiter is in an angle from {join_words(angles)}"]
    missing = []
    if helpers:
        have.append(f"A kind planet supports it: {join_words(helpers)}")
    else:
        missing.append("No kind planet is with Jupiter or aspects it")
    if level == "debilitated":
        missing.append("Jupiter is in its hardest sign, Capricorn")
    elif level == "enemy":
        missing.append(
            f"Jupiter is in {SIGNS[jupiter.point.sign_index]}, the sign of a "
            "planet it does not get on with"
        )
    else:
        have.append("Jupiter's sign is good enough")
    if is_combust(jupiter, chart.planets["Sun"]):
        missing.append("Jupiter is combust, too close to the Sun")
    else:
        have.append("Jupiter is far enough from the Sun")
    if len(missing) != 1:
        return []
    return [near("gajakesari", "gajakesari", ["Jupiter"], have, missing[0])]


def near_adhi(chart: Chart) -> list[dict]:
    """Gives Adhi if two of its three planets are in their places."""
    moon = sign_of_planet(chart, "Moon")
    inside = []
    outside = []
    for name in ("Mercury", "Jupiter", "Venus"):
        distance = count_houses(moon, sign_of_planet(chart, name))
        if distance in (6, 7, 8):
            inside.append(name)
        else:
            outside.append((name, distance))
    if len(inside) != 2:
        return []
    name, distance = outside[0]
    have = []
    for planet in inside:
        distance_inside = count_houses(moon, sign_of_planet(chart, planet))
        have.append(
            f"{planet} is in the {ordinal(distance_inside)} sign from the Moon"
        )
    place = f"in the {ordinal(distance)} sign from the Moon"
    if distance == 1:
        place = "with the Moon"
    return [near(
        "adhi", "adhi", ["Mercury", "Jupiter", "Venus"], have,
        f"{name} is {place}, and the verse asks for the 6th, 7th or 8th",
    )]


def near_amala(chart: Chart) -> list[dict]:
    """Gives Amala if one harsh planet sits with the kind ones in the 10th."""
    if find_amala(chart):
        return []
    good = good_planets(chart)
    tenth_from_moon = (chart.planets["Moon"].house + 8) % 12 + 1
    for house, point in ((10, "the lagna"), (tenth_from_moon, "the Moon")):
        kind = []
        harsh = []
        for name in planets_in_house(chart, house):
            if name in good:
                kind.append(name)
            else:
                harsh.append(name)
        if kind and len(harsh) == 1:
            return [near(
                "amala", "amala", kind,
                [f"Kind {names_with_verb(kind)} in the 10th house from "
                 f"{point}"],
                f"{harsh[0]} sits there too, and the verse asks for kind "
                "planets only",
            )]
    return []


def near_durudhara(chart: Chart) -> list[dict]:
    """Gives Durudhara if only one side of the Moon has a planet."""
    after = five_at(chart, 2)
    before = five_at(chart, 12)
    if bool(after) == bool(before):
        return []
    there, full, empty = after, "2nd", "12th"
    if before:
        there, full, empty = before, "12th", "2nd"
    return [near(
        "durudhara", "durudhara", there,
        [f"{names_with_verb(there)} in the {full} sign from the Moon"],
        f"The {empty} sign from it has no planet that counts",
    )]


def near_raja(chart: Chart) -> list[dict]:
    """Gives Raja yogas with one open condition, at most one of each sort.

    Either both lords share a sign in a house that does not count, or one of
    them aspects the other without being aspected in return.
    """
    found = {}
    for first_house, second_house in raja_house_pairs():
        first = lord_of_house(chart, first_house)
        second = lord_of_house(chart, second_house)
        if first == second:
            continue
        yoga_id = "raja"
        for house in houses_ruled(chart, first) + houses_ruled(chart, second):
            if house in HARD_HOUSES:
                yoga_id = "raja_weaker"
        lords = (
            f"{first} rules your {ordinal(first_house)} house and {second} "
            f"your {ordinal(second_house)}"
        )
        if same_sign(chart, first, second):
            house = chart.planets[first].house
            if house not in RAJA_HOUSES and "raja_house" not in found:
                found["raja_house"] = near(
                    yoga_id, "raja_house", [first, second],
                    [lords, f"The two share the sign "
                            f"{SIGNS[sign_of_planet(chart, first)]}"],
                    f"They meet in your {ordinal(house)} house, and the verse "
                    "asks for house 1, 4, 5, 7, 9 or 10",
                )
            continue
        if exchange_signs(chart, first, second):
            continue  # that forms the yoga without any aspect
        one_way = aspects_planet(chart, first, second)
        other_way = aspects_planet(chart, second, first)
        if one_way == other_way or "raja_look" in found:
            continue
        looks, seen = first, second
        if other_way:
            looks, seen = second, first
        found["raja_look"] = near(
            yoga_id, "raja_look", [first, second],
            [lords, f"{looks} aspects {seen}"],
            f"{seen} does not aspect {looks} in return, and the rule asks for "
            "both",
        )
    return list(found.values())[:MOST_NEAR_RAJA]


def near_dhana(chart: Chart) -> list[dict]:
    """Gives a Dhana yoga whose lords face each other but share no sign."""
    for fortune_house in TRIKONAS:
        for money_house in (2, 11):
            first = lord_of_house(chart, fortune_house)
            second = lord_of_house(chart, money_house)
            if not aspect_each_other(chart, first, second):
                continue
            return [near(
                "dhana", "dhana", [first, second],
                [f"{first} rules your {ordinal(fortune_house)} house and "
                 f"{second} your {ordinal(money_house)}",
                 "The two aspect each other"],
                "They do not share a sign, as the verse asks",
            )]
    return []


def near_special_dhana(chart: Chart) -> list[dict]:
    """Gives a special Dhana yoga if one of the helping planets is missing."""
    result = []
    for house, table in ((5, DHANA_FROM_FIFTH), (1, DHANA_FROM_LAGNA)):
        for planet, others in table.items():
            if chart.planets[planet].house != house:
                continue
            if not is_at_home(chart, planet) or len(others) < 2:
                continue
            there = []
            away = []
            for other in others:
                if house == 5:
                    helps = chart.planets[other].house == 11
                else:
                    helps = with_or_aspected_by(chart, planet, other)
                if helps:
                    there.append(other)
                else:
                    away.append(other)
            if len(away) != 1:
                continue
            have = [f"{planet} is in its own sign in your {ordinal(house)} "
                    "house"]
            if house == 5:
                have.append(f"{names_with_verb(there)} in the 11th")
                missing = f"{away[0]} is not in your 11th house"
            else:
                verb = "supports it" if len(there) == 1 else "support it"
                have.append(f"{join_words(there)} {verb}")
                missing = f"{away[0]} is neither with it nor aspects it"
            result.append(near(
                "dhana_special", "dhana_special", [planet, *others], have,
                missing,
            ))
    return result


def near_pairs(chart: Chart) -> list[dict]:
    """Gives Budhaditya and Chandra-Mangal if only the sign is not shared."""
    result = []
    sun = chart.planets["Sun"].point
    mercury = chart.planets["Mercury"].point
    distance = degrees_apart(sun.longitude, mercury.longitude)
    if sun.sign_index != mercury.sign_index and distance <= NEAR_DEGREES:
        degrees = max(round(distance), 1)
        word = "degree" if degrees == 1 else "degrees"
        result.append(near(
            "budhaditya", "budhaditya", ["Sun", "Mercury"],
            [f"Sun and Mercury are only about {degrees} {word} apart"],
            f"Sun is in {SIGNS[sun.sign_index]} and Mercury in "
            f"{SIGNS[mercury.sign_index]}, so a sign border lies between them",
        ))
    if aspect_each_other(chart, "Moon", "Mars"):
        result.append(near(
            "chandra_mangal", "chandra_mangal", ["Moon", "Mars"],
            ["Moon and Mars aspect each other from opposite signs"],
            "They do not share a sign, as the common rule asks",
        ))
    return result


def near_yogas(chart: Chart) -> list[dict]:
    """Takes a chart. Gives what is nearly complete, the rarest yoga first."""
    result = []
    result.extend(near_mahapurusha(chart))
    result.extend(near_gajakesari(chart))
    result.extend(near_adhi(chart))
    result.extend(near_amala(chart))
    result.extend(near_durudhara(chart))
    result.extend(near_raja(chart))
    result.extend(near_dhana(chart))
    result.extend(near_special_dhana(chart))
    result.extend(near_pairs(chart))
    result.sort(key=lambda entry: entry["share"])
    return result


# --- The months ------------------------------------------------------------

def yoga_link(yoga: dict, planet: str, is_only: bool) -> str:
    """Takes a yoga and one of its planets. Gives words to put after its name.

    Such as "forms your Bhadra yoga". If the chart has the kind more than once,
    the partner is named: "helps to form your Raja yoga with Venus".
    """
    name = short_name(yoga["name"])
    if len(yoga["planets"]) == 1:
        if yoga["id"] == "yogakaraka":
            return "is the Yogakaraka of your lagna"
        return f"forms your {name}"
    if is_only:
        return f"helps to form your {name}"
    partners = []
    for other in yoga["planets"]:
        if other != planet:
            partners.append(other)
    return f"helps to form your {name} with {planets_text(partners)}"


def talent_links(chart: Chart, yogas: list[dict]) -> dict[str, list[Link]]:
    """Takes the yogas. Gives each planet's links to them, with points.

    A planet gets a tenth of the power of each yoga that it forms, and at least
    2 points. The lords of the 9th, 10th, 5th and 1st house get 1 point each.
    Rahu and Ketu get the points of the lord of their sign, as in vama/yogas.py.
    """
    links = {}
    for name in PLANET_NAMES:
        links[name] = []
    names = []
    for yoga in yogas:
        names.append(yoga["name"])
    for yoga in yogas:
        points = max(yoga["power"] / 10, LEAST_YOGA_POINTS)
        is_only = names.count(yoga["name"]) == 1
        for planet in yoga["planets"]:
            links[planet].append(Link(
                points, yoga_link(yoga, planet, is_only)
            ))
    for house, meaning in TALENT_HOUSES.items():
        links[lord_of_house(chart, house)].append(Link(
            1, f"rules your {ordinal(house)} house of {meaning}"
        ))
    for node in NODES:
        acts_for = planet_for_condition(chart, node)
        points = link_total(links[acts_for])
        if points:
            links[node].append(Link(
                points, f"acts for {with_the(acts_for)}, the lord of its sign"
            ))
    return links


def key_planets(chart: Chart, yogas: list[dict]) -> list[str]:
    """Gives the planets that Jupiter and Saturn wake best when they pass.

    These are the planets of the strongest yoga from birth, or the planet with
    the most strength points if there is no yoga.
    """
    if yogas:
        strongest = max(yogas, key=lambda yoga: yoga["power"])
        return strongest["planets"]
    best = max(SCORED_PLANETS, key=lambda name: strength_total(chart, name))
    return [best]


def sky_points(
    chart: Chart, slow: str, targets: list[str], moment: datetime
) -> float:
    """Takes Jupiter or Saturn and a date. Gives its points for the month."""
    sign = sign_on_date(slow, moment)
    from_moon = count_houses(sign_of_planet(chart, "Moon"), sign)
    points = 0
    if slow == "Jupiter":
        if from_moon in JUPITER_HELPS:
            points += MOON_TRANSIT_POINTS
    elif from_moon in SATURN_HELPS:
        points += MOON_TRANSIT_POINTS
    elif from_moon in SATURN_SLOWS:
        points -= MOON_TRANSIT_POINTS
    for planet in targets:
        target = sign_of_planet(chart, planet)
        if sign == target or reaches_sign(slow, sign, target):
            return points + TOUCH_POINTS
    return points


def yoga_timing(
    chart: Chart, now: datetime, yogas: list[dict],
    links: dict[str, list[Link]],
) -> Timing:
    """Takes the yogas and the links. Gives 60 scored months and the windows.

    It works like topic_timing, with two differences: the links come from the
    yogas, and Jupiter and Saturn count when they touch a key planet.
    """
    totals = {}
    for name in PLANET_NAMES:
        totals[name] = link_total(links[name])
    best = max(totals.values())
    targets = key_planets(chart, yogas)
    local = now.astimezone(chart.local_time.tzinfo)

    months = []
    for offset in range(MONTHS):
        month = Month(local.year, local.month) + offset
        score = 0
        running = chart.dasha.at(month.middle)
        if running:
            shares = (MAHADASHA_SHARE, ANTARDASHA_SHARE)
            for period, share in zip(running, shares):
                lord = period.lord
                score += DASHA_MOST * share * totals[lord] / best
                score += share * CONDITION_POINTS[condition(chart, lord)]
        for slow in ("Jupiter", "Saturn"):
            score += sky_points(chart, slow, targets, month.middle)
        # One decimal, so that the level always fits the number on the page.
        score = round(max(0, min(10, score)), 1)
        months.append(ScoredMonth(month, score, level_of(score)))
    return find_timing(months)


def topic_for(chart: Chart, links: dict[str, list[Link]]) -> Topic:
    """Takes the links of a chart. Gives the topic with its own main planets.

    The shared chapter on planets then describes the planets that do the most
    for the yogas of this chart.
    """
    def weight(name: str) -> tuple:
        """Gives what the planets are sorted by: links, then strength."""
        return (link_total(links[name]), strength_total(chart, name))

    planets = {}
    for name in sorted(SCORED_PLANETS, key=weight, reverse=True):
        planets[name] = (link_total(links[name]), "carries your yogas")
    return replace(TOPIC, rules=replace(TOPIC.rules, planets=planets))


def coming_parts(chart: Chart, now: datetime) -> list[dict]:
    """Takes a chart. Gives the coming pratyantardashas, for wake_facts."""
    return coming_pratyantars(chart, now, PARTS_AHEAD)
