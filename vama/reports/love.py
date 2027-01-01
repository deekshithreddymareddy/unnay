"""Paid report: love marriage or arranged?

No classical verse compares the two, so this is a modern method, and the card,
the order page and the report all say so. Some single rules lean on older
verses: BPHS (Brihat Parashara Hora Shastra) and PD (Phaladeepika).

1. Eleven rules give points to your own choice or to family involvement. The
   result is a place on a meter. It is a tendency, never a verdict.
2. Two lines of months compare a search of your own with introductions. The
   marriage windows themselves come from marriage_months.py, so that all
   reports about marriage name the same dates.
3. Eight "bridges" show how the two ways could mix.
4. The lords of the 5th, 7th and 11th house and Venus point to ways of meeting
   and to kinds of person.

5. A plan for bringing your family in: whom to tell first (the 9th lord and
   the friendship of the 2nd lord towards the lagna lord), what the family
   listens to (the sign on the 2nd house) and the nearest good months for a
   talk at home (the family line of step 2). All modern.

Only the meter of step 1 has a percentage. Steps 2 to 5 never change it.

The month cards of the shared year chapter mark the nearest months for a talk
at home (talk_cards), so that the cards and the family plan name the same
months, and a summary page repeats the main points at the end.

An optional order question, "Are you seeing someone now?", chooses fixed
wording in boxes and in sections that no AI rewrites. The text that may be
sent to an AI is the same for every answer.
"""

import re
from datetime import datetime, timedelta

from .. import sky
from ..chart import Chart
from ..chart_rules import (
    aspects_house, condition, condition_text, link_text,
    lord_of_house, planets_in_house, points_word, reaches_sign, relation_text,
    relation_words, same_sign, sign_of_house, sign_of_planet,
)
from ..constants import RASHIS, SIGN_LORDS, SIGNS
from ..drawing import Scene, point_at
from ..navamsa import calculate_navamsa
from ..planet_rules import count_houses, friendship, join_words
from ..question_strength import PLANET_MEANINGS, SCORED_PLANETS
from ..spouse_timing import NODES, ordinal
from ..topic_timing import (
    WINDOW, ScoredMonth, Stretch, TopicRules, link_total,
    make_stretch, one_decimal, score_months, topic_links,
)
from . import timing_words
from .base import (
    SHORT_PRICE, ReportType, age_on, card, chapter, marriage_age_lines,
    pick_focus, section, start_with_the, with_the,
)
from .book import D9_WORDS, FITS, WHEN, shared_chapters, sign_name
from .book_facts import book_facts, coming_pratyantars, day_text
from .marriage_months import (
    HOW_MARRIAGE, book_timing, marriage_link_texts,
)
from .remedies import remedies_chapter
from .scenes import LEFT, ROOM, SHORT_PLANETS, bars_scene, step_for
from .support import Again
from .topics.love import (
    ATTENTION_BY_STAR_LORD, AVOID_AT_HOME, BOND_BY_HOUSE, BRIDGES_TO_FAMILY,
    BRIDGES_TO_LOVE, COMPOUND_WORDS, D9_IN_LOVE, FAMILY_TALK_HELPS,
    FAMILY_TO_LOVE, FAMILY_WELCOME, HEART_BY_SIGN, HOW_THEY_HEAR_YOU,
    HOW_YOU_HEAR_THEM, INTEREST_BY_SIGN, INTEREST_HELPS, LISTENS_TO,
    LOVE_PLANET_HELPS, LOVE_PLANET_LEVELS, LOVE_TO_FAMILY, MARRIAGE_BY_HOUSE,
    NODE_IN_SEVENTH, OPEN_TALK, OWN_GENERATION_AGE, PERSONS, SETTINGS,
    STATUSES, TALK_TRY, TIES, TRUST_BY_SIGN, WHO_FIRST, WHO_FIRST_LATER,
    topic_for,
)

# --- Points for your own choice ---
FIFTH_AND_SEVENTH = 4  # modern
VENUS_PLACED = 3  # PD 15.16
RAHU_TIE = 3  # modern
VENUS_AND_MARS = 2  # based on PD 18.3
ELEVENTH_LINK = 2  # PD 1.15 and modern
MARS_TOUCH = 1  # modern

# --- Points for family involvement ---
SECOND_LINK = 3  # BPHS 11.3
NINTH_LINK = 3  # PD 1.14
JUPITER_TOUCH = 2  # modern
SATURN_TOUCH = 2  # modern
NOT_LINKED = 1  # modern

EVEN_START = 3  # added to both sides, as in the business report
BOTH_FROM = 45
BOTH_TO = 55
# Only a word for the text: this share or more for one side is called clear.
# 27% of 3,000 random charts have it, so the text says "one in four".
CLEAR_FROM = 65
FEW_POINTS = 6  # below this, the chart says little about the question

# --- The two lines of months (modern) ---
# The same houses and planets as in the meter, scored as in topic_timing.py.
OWN_PATH = TopicRules(
    houses={5: (4, "romance"), 11: (2, "friends and wishes")},
    planets={
        "Venus": (3, "is the planet of affection"),
        "Mars": (1, "is the planet of the first step"),
    },
)
FAMILY_PATH = TopicRules(
    houses={2: (4, "family"), 9: (2, "elders")},
    planets={
        "Jupiter": (3, "is the planet of good advice"),
        "Saturn": (1, "is the planet of duty and patience"),
    },
)
PATH_GAP = 1  # from this difference on, one line leads
# The best half-year of a line is looked for in at least so many months.
PATH_SEARCH = 24
# An antardasha counts as near if it begins within so many months.
NEAR_MONTHS = 24

# --- Points for the ways to meet, by the house of each planet (modern) ---
MEETING_POINTS = {
    "7th lord": 4, "5th lord": 3, "Venus": 2, "11th lord": 2,
}

# --- Points for the kinds of person (modern, from old building blocks) ---
PERSON_RULES_SEVENTH = 4  # rules the 7th house
PERSON_IN_SEVENTH = 3  # sits in it
PERSON_HOST = 2  # rules the sign in which the 7th lord sits
PERSON_RULES_FIFTH = 2  # rules the 5th house
PERSON_D9 = 2  # rules the 7th house of D9
PERSON_VENUS_HOST = 1  # rules the sign in which Venus sits
PERSON_ASPECT = 1  # aspects the 7th house

# Counted from a planet, these places make another one its friend for this
# chart. All others make it a rival (BPHS 3.56).
FRIENDLY_PLACES = (2, 3, 4, 10, 11, 12)

# The four planets of relationship, and the side of you each one stands for.
LOVE_PLANETS = {
    "Venus": "affection", "Moon": "heart", "Mars": "first step",
    "Jupiter": "good sense",
}

METHOD_LABEL = "Modern method"
METHOD_NOTE = (
    "No classical verse compares love and arranged marriage. This report uses "
    "a modern method: rules that present-day astrology has built from the old "
    "meanings of the houses and planets."
)


# --- Calculation -----------------------------------------------------------

def touch_seventh(chart: Chart, planet: str) -> str:
    """Takes Jupiter, Saturn or Venus. Gives its tie with the 7th, or "".

    It counts if the planet rules, sits in or aspects the 7th, or is related
    to the 7th lord in the shared meaning of "related".
    """
    lord = lord_of_house(chart, 7)
    if lord == planet:
        return f"{planet} rules your 7th house"
    if chart.planets[planet].house == 7:
        return f"{planet} sits in your 7th house"
    if aspects_house(chart, planet, 7):
        return f"{planet} aspects your 7th house"
    return relation_text(chart, planet, lord)


def rahu_tie(chart: Chart) -> str:
    """Gives Rahu's tie with love or marriage, or ""."""
    house = chart.planets["Rahu"].house
    lord = lord_of_house(chart, 7)
    if house in (5, 7):
        return f"Rahu sits in your {ordinal(house)} house"
    if same_sign(chart, "Rahu", "Venus"):
        return "Rahu shares a sign with Venus"
    if same_sign(chart, "Rahu", lord):
        return f"Rahu shares a sign with your 7th lord, {lord}"
    return ""


def mars_touch(chart: Chart) -> str:
    """Gives how Mars touches the 5th or 7th house, or ""."""
    for house in (5, 7):
        if chart.planets["Mars"].house == house:
            return f"Mars sits in your {ordinal(house)} house"
    for house in (5, 7):
        if aspects_house(chart, "Mars", house):
            return f"Mars aspects your {ordinal(house)} house"
    return ""


def venus_place(chart: Chart) -> str:
    """Gives Venus's house if it is the 5th, 7th or 11th, or ""."""
    house = chart.planets["Venus"].house
    if house in (5, 7, 11):
        return f"Venus sits in your {ordinal(house)} house"
    return ""


def row(
    rule: str, worth: int, reason: str, meaning: str, tip: str
) -> dict:
    """Builds one rule. It gets its points only if a reason was found.

    meaning and tip are full sentences, only shown for a rule that is met.
    """
    return {
        "rule": rule,
        "worth": worth,
        "points": worth if reason else 0,
        "reason": reason or "No",
        "meaning": meaning,
        "tip": tip,
    }


def own_choice_rows(chart: Chart) -> list[dict]:
    """Gives the six rules for choosing a partner yourself."""
    return [
        row("5th lord linked with the 7th lord", FIFTH_AND_SEVENTH,
            link_text(chart, 5, 7),
            "Romance and marriage are connected here, so a relationship may "
            "grow into a marriage.",
            "Notice early if you both want the same kind of future."),
        row("Venus in the 5th, 7th or 11th house", VENUS_PLACED,
            venus_place(chart),
            "Affection tends to play a visible part in how you choose.",
            "Warmth is a good start. Look for kindness in daily things too."),
        row("Rahu tied to the 5th, the 7th, Venus or the 7th lord", RAHU_TIE,
            rahu_tie(chart),
            "You may be drawn to someone from a different background or "
            "circle.",
            "Give both families time to get to know what is new to them."),
        row("Venus and Mars related", VENUS_AND_MARS,
            relation_text(chart, "Venus", "Mars"),
            "Attraction may be quick and openly felt.",
            "Let some ordinary weeks pass before you make a big decision."),
        row("11th lord linked with the 5th or 7th lord", ELEVENTH_LINK,
            link_text(chart, 11, 5) or link_text(chart, 11, 7),
            "Friends and shared circles may play a part, and your own wishes "
            "tend to matter in the choice.",
            "Accept an invitation now and then, even in a busy week."),
        row("Mars touches the 5th or 7th house", MARS_TOUCH,
            mars_touch(chart),
            "You may take the first step yourself.",
            "Be direct and polite, and accept a no as calmly as a yes."),
    ]


def family_rows(chart: Chart) -> list[dict]:
    """Gives the five rules for the family's part in the marriage."""
    linked = link_text(chart, 5, 7)
    not_linked = ""
    if not linked:
        not_linked = (
            f"{lord_of_house(chart, 5)}, lord of the 5th, and "
            f"{lord_of_house(chart, 7)}, lord of the 7th, are not linked"
        )
    return [
        row("7th lord linked with the 2nd lord", SECOND_LINK,
            link_text(chart, 7, 2),
            "Family and marriage are connected here, so relatives may "
            "introduce you or have a strong voice.",
            "Tell them early what you hope for, so that they can help."),
        row("7th lord linked with the 9th lord", NINTH_LINK,
            link_text(chart, 7, 9),
            "Elders, tradition and a blessing may matter in the choice.",
            "Ask an elder how they chose, and what they would do today."),
        row("Jupiter tied to the 7th house or its lord", JUPITER_TOUCH,
            touch_seventh(chart, "Jupiter"),
            "Advice from people you respect may guide the decision.",
            "Listen to it, then take a quiet day to decide for yourself."),
        row("Saturn tied to the 7th house or its lord", SATURN_TOUCH,
            touch_seventh(chart, "Saturn"),
            "Duty, patience and a practical view may play a part.",
            "Waiting a little is fine. Waiting only to please others is not."),
        row("5th and 7th lords not linked", NOT_LINKED, not_linked,
            "Romance and marriage are read separately in your chart, which "
            "leaves room for an introduction too. It says nothing against a "
            "relationship you already have.",
            "An introduction is only a first meeting. The rest is up to you."),
    ]


def love_percent(love: int, family: int) -> int:
    """Takes both totals. Gives the share of your own choice, 0 to 100."""
    share = (love + EVEN_START) / (love + family + 2 * EVEN_START)
    # Adding 0.5 rounds halves up: 62.5 becomes 63. round() would give 62.
    return int(100 * share + 0.5)


# --- The two lines of months ------------------------------------------------

def lean_share(chart: Chart) -> str:
    """Takes a chart. Gives the larger share: "60% family"."""
    percent = love_percent(
        sum(item["points"] for item in own_choice_rows(chart)),
        sum(item["points"] for item in family_rows(chart)),
    )
    if percent == 50:
        return "50% each"
    if percent > 50:
        return f"{percent}% own choice"
    return f"{100 - percent}% family"


def path_average(months: list[ScoredMonth], first: int, last: int) -> float:
    """Takes the months of a line and two places. Gives their average."""
    inside = months[first:last + 1]
    total = 0
    for month in inside:
        total += month.score
    return one_decimal(total / len(inside))


def leading_path(own: float, family: float) -> str:
    """Takes both averages. Gives "own", "family" or "both"."""
    difference = round(own - family, 1)
    if difference >= PATH_GAP:
        return "own"
    if difference <= -PATH_GAP:
        return "family"
    return "both"


def best_half_year(months: list[ScoredMonth]) -> Stretch:
    """Takes the months of a line. Gives the best six in a row.

    Of equal ones the earliest is taken, as in topic_timing.py.
    """
    best = make_stretch(months, 0, WINDOW)
    most = -1
    for first in range(len(months) - WINDOW + 1):
        total = 0
        for month in months[first:first + WINDOW]:
            total += month.score
        total = round(total, 1)
        if total > most:
            most = total
            best = make_stretch(months, first, WINDOW)
    return best


def marriage_windows(book: dict) -> list[dict]:
    """Takes the shared facts. Gives the strongest stretch for marriage and
    the next one, if the WHEN chapter names one, in date order.

    They are the roles of timing_words.window_roles, so that every chapter
    uses the same windows and the same names.
    """
    windows = []
    for role in timing_words.window_roles(
        book["timing"], book["topic"].names
    ):
        if role["role"] in ("strongest", "another"):
            windows.append(role)
    return windows


def path_facts(chart: Chart, now: datetime, book: dict) -> dict:
    """Takes a chart and the shared facts. Gives the two lines of months.

    The months are those of the marriage timing, so all places in the lists
    are the same: they begin with the month after this one.
    """
    timing = book["timing"]
    count = len(timing.months)
    # The same local month as the marriage timing.
    local_now = now.astimezone(chart.local_time.tzinfo)
    own = score_months(chart, local_now, OWN_PATH, count + 1)[1:]
    family = score_months(chart, local_now, FAMILY_PATH, count + 1)[1:]

    leads = {"own": 0, "family": 0, "both": 0}
    for one, other in zip(own, family):
        leads[leading_path(one.score, other.score)] += 1

    rows = []
    for period in book["antardashas"]:
        row = dict(period)
        row["own"] = path_average(own, period["first"], period["last"])
        row["family"] = path_average(family, period["first"], period["last"])
        row["leads"] = leading_path(row["own"], row["family"])
        rows.append(row)

    # People meet before they marry. So the best half-year for a meeting is
    # never later than the two marriage windows.
    search = PATH_SEARCH
    windows = []
    for role in marriage_windows(book):
        stretch = role["stretch"]
        last = stretch.first + stretch.length - 1
        search = max(search, last + 1)
        own_average = path_average(own, stretch.first, last)
        family_average = path_average(family, stretch.first, last)
        windows.append({
            "role": role, "dates": stretch.dates, "own": own_average,
            "family": family_average,
            "leads": leading_path(own_average, family_average),
        })
    return {
        "own": own, "family": family, "leads": leads, "rows": rows,
        "windows": windows,
        "search_end": own[search - 1].month,
        "own_best": best_half_year(own[:search]),
        "family_best": best_half_year(family[:search]),
        "own_links": topic_links(chart, OWN_PATH),
        "family_links": topic_links(chart, FAMILY_PATH),
    }


# --- How firm the result is --------------------------------------------------

def lean_of(percent: int) -> str:
    """Takes the share of your own choice. Gives the lean as one word.

    It is "love", "arranged" or "both".
    """
    if percent > BOTH_TO:
        return "love"
    if percent < BOTH_FROM:
        return "arranged"
    return "both"


def percent_without_each(
    love_rows: list[dict], arranged_rows: list[dict]
) -> list[dict]:
    """Takes the rows of both sides. Leaves out one met rule after the other.

    Gives the percentage that the meter would then show, for each met rule.
    """
    love = sum(item["points"] for item in love_rows)
    family = sum(item["points"] for item in arranged_rows)
    results = []
    for item in love_rows:
        if item["points"]:
            percent = love_percent(love - item["points"], family)
            results.append({"rule": item["rule"], "percent": percent})
    for item in arranged_rows:
        if item["points"]:
            percent = love_percent(love, family - item["points"])
            results.append({"rule": item["rule"], "percent": percent})
    return results


# --- You and your family -----------------------------------------------------

def compound_friendship(chart: Chart, planet: str, other: str) -> int:
    """Takes two of the seven planets. Gives how the first sees the second.

    The natural friendship and the one by place are added, as in BPHS 3.55-58:
    2 is a great friend, 0 is neutral and -2 is a great rival.
    """
    natural = {"friend": 1, "neutral": 0, "enemy": -1}[
        friendship(planet, other)
    ]
    place = count_houses(
        sign_of_planet(chart, planet), sign_of_planet(chart, other)
    )
    if place in FRIENDLY_PLACES:
        return natural + 1
    return natural - 1


def talk_facts(chart: Chart) -> dict:
    """Takes a chart. Gives how the lagna lord and the 2nd lord see each other.

    With Capricorn rising one planet rules both houses, so there is nothing to
    compare and both numbers are None.
    """
    you = lord_of_house(chart, 1)
    family = lord_of_house(chart, 2)
    if you == family:
        return {"you": you, "family": family, "to": None, "from": None}
    return {
        "you": you, "family": family,
        "to": compound_friendship(chart, you, family),
        "from": compound_friendship(chart, family, you),
    }


# --- D9 ----------------------------------------------------------------------

def d9_facts(chart: Chart) -> dict:
    """Takes a chart. Gives the lagna lord and the 7th house of D9."""
    navamsa = calculate_navamsa(chart)
    lagna = navamsa.lagna_sign_index
    lord = SIGN_LORDS[lagna]
    seventh = (lagna + 6) % 12
    lord_house = 0
    inside = []
    for planet in navamsa.planets:
        if planet.name == lord:
            lord_house = planet.house
        if planet.house == 7:
            inside.append(planet.name)
    return {
        "lagna": SIGNS[lagna], "lord": lord, "lord_house": lord_house,
        "seventh": SIGNS[seventh], "seventh_lord": SIGN_LORDS[seventh],
        "inside": inside,
    }


# --- Bridges between the two ways --------------------------------------------

def bridge_row(bridge, reason: str, planets: tuple[str, str]) -> dict:
    """Takes a bridge, the reason if the chart has it, and its two planets."""
    return {
        "bridge": bridge, "reason": reason,
        "planets": list(dict.fromkeys(planets)),
    }


def bridge_facts(chart: Chart) -> dict[str, list[dict]]:
    """Takes a chart. Gives the four bridges of each of the two mixed ways."""
    first = lord_of_house(chart, 1)
    second = lord_of_house(chart, 2)
    fifth = lord_of_house(chart, 5)
    seventh = lord_of_house(chart, 7)
    ninth = lord_of_house(chart, 9)

    introduced = link_text(chart, 7, 2)
    introducer = second
    if not introduced:
        introduced = link_text(chart, 7, 9)
        if introduced:
            introducer = ninth
    return {
        "to_family": [
            bridge_row(LOVE_TO_FAMILY[0], link_text(chart, 5, 2),
                       (fifth, second)),
            bridge_row(LOVE_TO_FAMILY[1], link_text(chart, 5, 9),
                       (fifth, ninth)),
            bridge_row(LOVE_TO_FAMILY[2],
                       relation_text(chart, "Venus", "Jupiter"),
                       ("Venus", "Jupiter")),
            bridge_row(LOVE_TO_FAMILY[3], link_text(chart, 1, 2),
                       (first, second)),
        ],
        "to_love": [
            bridge_row(FAMILY_TO_LOVE[0], introduced, (seventh, introducer)),
            bridge_row(FAMILY_TO_LOVE[1], link_text(chart, 7, 5),
                       (seventh, fifth)),
            bridge_row(FAMILY_TO_LOVE[2], touch_seventh(chart, "Venus"),
                       ("Venus", seventh)),
            bridge_row(FAMILY_TO_LOVE[3],
                       relation_text(chart, "Venus", "Moon"),
                       ("Venus", "Moon")),
        ],
    }


# --- Ways to meet and kinds of person ----------------------------------------

def jupiter_visit(chart: Chart, house: int, now: datetime) -> dict:
    """Takes a house. Gives the next days when Jupiter is in it or aspects it.

    A visit that has less than a month left is no help for a plan, so the next
    one is taken then.
    """
    sign = sign_of_house(chart, house)
    # Jupiter needs about twelve years for all signs.
    end = now + timedelta(days=13 * 365.25)
    for stay in sky.stays("Jupiter", now, end):
        inside = stay.sign_index == sign
        if not inside and not reaches_sign("Jupiter", stay.sign_index, sign):
            continue
        if stay.end - max(stay.start, now) < timedelta(days=30):
            continue
        return {
            "start": day_text(chart, stay.start),
            "end": day_text(chart, stay.end),
            "runs_now": stay.start <= now,
            "inside": inside,
        }
    raise AssertionError("Jupiter passes every sign within 13 years")


def meeting_facts(chart: Chart, now: datetime) -> dict:
    """Takes a chart. Gives the ways to meet, the one with most points first.

    Each of four planets points to the house it sits in. "sources" are these
    planets, "settings" the houses with the sum of their points.
    """
    planets = {
        "7th lord": lord_of_house(chart, 7),
        "5th lord": lord_of_house(chart, 5),
        "Venus": "Venus",
        "11th lord": lord_of_house(chart, 11),
    }
    sources = []
    houses = []
    for role, points in MEETING_POINTS.items():
        planet = planets[role]
        house = chart.planets[planet].house
        sources.append({
            "role": role, "planet": planet, "house": house, "points": points,
        })
        if house not in houses:
            houses.append(house)

    settings = []
    for house in houses:
        pointing = []
        total = 0
        for source in sources:
            if source["house"] == house:
                pointing.append(source)
                total += source["points"]
        settings.append({
            "house": house, "points": total, "sources": pointing,
            "jupiter": jupiter_visit(chart, house, now),
        })
    # sort keeps the order of equal ones, so the 7th lord comes first.
    settings.sort(key=lambda setting: -setting["points"])
    return {"sources": sources, "settings": settings}


def person_facts(chart: Chart, d9: dict) -> list[dict]:
    """Takes a chart and its D9 facts. Gives the seven kinds of person.

    The one with the most points comes first. Rahu and Ketu rule no sign, so
    they are no kind of their own.
    """
    seventh = lord_of_house(chart, 7)
    host = SIGN_LORDS[sign_of_planet(chart, seventh)]
    venus_host = SIGN_LORDS[sign_of_planet(chart, "Venus")]
    rows = []
    for name in SCORED_PLANETS:
        reasons = []
        if name == seventh:
            reasons.append((PERSON_RULES_SEVENTH, "rules your 7th house"))
        if chart.planets[name].house == 7:
            reasons.append((PERSON_IN_SEVENTH, "sits in your 7th house"))
        if name == host:
            words = "rules the sign in which your 7th lord sits"
            if name == seventh:
                words = "is your 7th lord in a sign of its own"
            reasons.append((PERSON_HOST, words))
        if name == lord_of_house(chart, 5):
            reasons.append((PERSON_RULES_FIFTH, "rules your 5th house"))
        if name == d9["seventh_lord"]:
            reasons.append((PERSON_D9, "rules the 7th house of your D9 chart"))
        if name == venus_host:
            words = "rules the sign in which your Venus sits"
            if name == "Venus":
                words = "is the planet of love and at home in its sign"
            reasons.append((PERSON_VENUS_HOST, words))
        if aspects_house(chart, name, 7):
            reasons.append((PERSON_ASPECT, "aspects your 7th house"))
        total = 0
        for points, _ in reasons:
            total += points
        rows.append({"planet": name, "points": total, "reasons": reasons})
    rows.sort(key=lambda row: -row["points"])
    return rows


def planet_period(
    chart: Chart, now: datetime, planet: str, antardashas: list[dict]
) -> dict | None:
    """Takes a planet. Gives its next time of influence, with exact days.

    That is its antardasha, if one runs now or begins within two years.
    Otherwise it is the next pratyantardasha, which comes sooner. Gives None
    after the 120 years of dashas.
    """
    for row in antardashas:
        if row["lord"] == planet and row["first"] < NEAR_MONTHS:
            return {
                "kind": "antardasha", "start": row["start"],
                "end": row["end"], "runs_now": row["runs_now"],
            }
    for part in coming_pratyantars(chart, now, 20):
        if part["lord"] == planet:
            return {
                "kind": "pratyantardasha", "start": part["start_text"],
                "end": part["end_text"], "runs_now": part["start"] <= now,
            }
    return None


def tie_facts(chart: Chart) -> dict:
    """Takes a chart. Gives the planets of love and how they are related.

    The lords of the 5th and 7th house join the four planets of relationship.
    One planet can have two roles.
    """
    roles = {}
    for name, side in LOVE_PLANETS.items():
        roles[name] = [side]
    for house in (5, 7):
        roles.setdefault(lord_of_house(chart, house), []).append(
            f"{ordinal(house)} lord"
        )
    names = list(roles)
    pairs = []
    for number, first in enumerate(names):
        for second in names[number + 1:]:
            words = relation_words(chart, first, second)
            if words:
                pairs.append({"first": first, "second": second, "how": words})
    return {"roles": roles, "pairs": pairs}


def status_of(details: dict | None) -> str:
    """Takes the details of an order. Gives the answer to "Are you seeing
    someone now?": "single", "seeing", "known", or "" when nothing was said.
    """
    answers = (details or {}).get("answers") or {}
    status = answers.get("status", "")
    if status in STATUSES:
        return status
    return ""


def who_first(chart: Chart, talk: dict) -> dict:
    """Takes a chart and its talk facts. Gives whom to tell first.

    A modern rule. The 9th house stands for elders (PD 1.14): if its lord is
    strong, or of medium strength and linked with the 7th lord, an elder
    comes first. Otherwise the friendship of the 2nd lord (the family)
    towards the lagna lord (you), BPHS 3.55-58, decides: a friend, a great
    friend or one planet for both means a parent; neutral or a rival means
    an ally of your own age. A weak 9th lord never names an elder, because
    the family section then says that one ally in the family helps.
    Gives {"kind": "elder", "parent" or "ally", "reason": the fact}.
    """
    ninth = lord_of_house(chart, 9)
    level = condition(chart, ninth)
    if level == "strong":
        return {
            "kind": "elder",
            "reason": f"{with_the(ninth)}, lord of your 9th house of elders, "
                      "is strong",
        }
    linked = link_text(chart, 7, 9)
    if linked and level == "medium":
        return {
            "kind": "elder",
            "reason": f"{add_the(linked)}, which ties your 7th house of "
                      "marriage to your 9th house of elders",
        }
    if talk["from"] is None:
        return {
            "kind": "parent",
            "reason": f"{with_the(talk['you'])} rules both your lagna and "
                      "your 2nd house of family",
        }
    seen_as = COMPOUND_WORDS[talk["from"]]
    reason = (
        f"{with_the(talk['family'])}, lord of your 2nd house, sees "
        f"{with_the(talk['you'])}, your lagna lord, as {seen_as}"
    )
    if talk["from"] >= 1:
        return {"kind": "parent", "reason": reason}
    return {"kind": "ally", "reason": reason}


def calculate(
    chart: Chart, now: datetime, details: dict | None = None
) -> dict:
    """Takes a chart, the time and the details of the order. Gives all facts
    of the report.

    The only detail read is the optional answer to "Are you seeing someone
    now?". It chooses fixed wording in boxes and in sections that no AI
    rewrites, never a calculation.
    """
    status = status_of(details)
    love_rows = own_choice_rows(chart)
    arranged_rows = family_rows(chart)
    love = sum(item["points"] for item in love_rows)
    family = sum(item["points"] for item in arranged_rows)
    percent = love_percent(love, family)

    houses = {}
    for house in (2, 5, 7, 9, 11):
        lord = lord_of_house(chart, house)
        houses[house] = {
            "sign": sign_of_house(chart, house),
            "lord": lord,
            "lord_house": chart.planets[lord].house,
            "lord_sign": SIGNS[sign_of_planet(chart, lord)],
            "inside": planets_in_house(chart, house),
            "level": condition(chart, lord),
            "text": condition_text(chart, lord),
        }
    book = book_facts(
        chart, now, topic_for(status), book_timing(chart, now),
        marriage_link_texts(chart),
        again=Again(
            lambda other: book_timing(other, now), "Your lean", lean_share
        ),
    )
    talk = talk_facts(chart)
    d9 = d9_facts(chart)
    periods = {}
    for name in SCORED_PLANETS:
        periods[name] = planet_period(chart, now, name, book["antardashas"])
    return {
        "love_rows": love_rows, "family_rows": arranged_rows,
        "love": love, "family": family, "percent": percent,
        "lean": lean_of(percent),
        "says_little": love + family < FEW_POINTS,
        "houses": houses,
        "venus": {
            "house": chart.planets["Venus"].house,
            "sign_index": sign_of_planet(chart, "Venus"),
            "level": condition(chart, "Venus"),
            "text": condition_text(chart, "Venus"),
        },
        "book": book, "d9": d9, "periods": periods,
        "paths": path_facts(chart, now, book),
        "without": percent_without_each(love_rows, arranged_rows),
        "lagna_degree": chart.lagna.point.degree_in_sign,
        "talk": talk,
        "who_first": who_first(chart, talk),
        "status": status,
        "rahu": rahu_tie(chart),
        "bridges": bridge_facts(chart),
        "meeting": meeting_facts(chart, now),
        "persons": person_facts(chart, d9),
        "ties": tie_facts(chart),
        "visits": {
            5: jupiter_visit(chart, 5, now), 7: jupiter_visit(chart, 7, now),
            9: jupiter_visit(chart, 9, now), 11: jupiter_visit(chart, 11, now),
        },
    }


# --- Small helpers for the text --------------------------------------------

def add_the(reason: str) -> str:
    """Takes a reason such as "Sun and Mars aspect each other".

    Gives it for the middle of a sentence: "the Sun and Mars aspect ...".
    """
    # A shared line may start with "The Sun" already: it becomes "the Sun".
    reason = re.sub(r"^The (Sun|Moon)\b", r"the \1", reason)
    # Every other Sun and Moon gets its "the", unless it has one.
    return re.sub(r"(?<![Tt]he )\b(Sun|Moon)\b", r"the \1", reason)


def capital_first(text: str) -> str:
    """Takes a text. Gives it with a capital letter at the start."""
    return text[0].upper() + text[1:]


def rashi_name(sign: int) -> str:
    """Takes a sign, 0 to 11. Gives "Karka (Cancer)"."""
    return f"{RASHIS[sign]} ({SIGNS[sign]})"


def without_doubles(lines: list[str]) -> list[str]:
    """Takes fact lines. Gives each of them once, in the same order."""
    kept = []
    for line in lines:
        if line not in kept:
            kept.append(line)
    return kept


def met_rules(rows: list[dict]) -> list[dict]:
    """Takes the rows of one side. Gives those that your chart meets."""
    met = []
    for item in rows:
        if item["points"]:
            met.append(item)
    return met


def leading_rules(rows: list[dict]) -> list[dict]:
    """Takes the rows of one side. Gives the met ones with the most points.

    There are two of them if they share first place, and none if no rule of
    this side is met.
    """
    most = 0
    for item in rows:
        most = max(most, item["points"])
    leading = []
    for item in met_rules(rows):
        if item["points"] == most:
            leading.append(item)
    return leading


def most_possible(rows: list[dict]) -> int:
    """Takes the rows of one side. Gives the points if all were met."""
    return sum(item["worth"] for item in rows)


# --- Text ------------------------------------------------------------------

# The eleven rules in a few words. In a sentence "the" goes before them.
SHORT_RULES = {
    "5th lord linked with the 7th lord": "link between romance and marriage",
    "Venus in the 5th, 7th or 11th house": "place of Venus",
    "Rahu tied to the 5th, the 7th, Venus or the 7th lord": "tie with Rahu",
    "Venus and Mars related": "tie of Venus with Mars",
    "11th lord linked with the 5th or 7th lord": "link with friends",
    "Mars touches the 5th or 7th house": "touch of Mars",
    "7th lord linked with the 2nd lord": "link with family",
    "7th lord linked with the 9th lord": "link with elders",
    "Jupiter tied to the 7th house or its lord": "tie with Jupiter",
    "Saturn tied to the 7th house or its lord": "tie with Saturn",
    "5th and 7th lords not linked": "room for an introduction",
}

# What a leading rule may look like in real life. The words go after "you may"
# for your own side, and stand alone for the family side.
OWN_PICTURES = {
    "5th lord linked with the 7th lord":
        "let a relationship grow until marriage feels like the next step",
    "Venus in the 5th, 7th or 11th house":
        "go by warmth first and by a list of qualities second",
    "Rahu tied to the 5th, the 7th, Venus or the 7th lord":
        "look outside the circle that others expect",
    "Venus and Mars related":
        "know soon whether you like someone",
    "11th lord linked with the 5th or 7th lord":
        "get to know someone in a group before you meet alone",
    "Mars touches the 5th or 7th house":
        "write the first message yourself",
}
FAMILY_PICTURES = {
    "7th lord linked with the 2nd lord":
        "relatives may suggest names or speak up early",
    "7th lord linked with the 9th lord":
        "a yes from the elders may mean a lot to you",
    "Jupiter tied to the 7th house or its lord":
        "a person you look up to may be asked for an opinion",
    "Saturn tied to the 7th house or its lord":
        "practical questions may be settled before any date is set",
    "5th and 7th lords not linked":
        "a suggestion from someone else may fit in easily",
}

# The sign of Venus describes how a person shows and likes affection.
VENUS_STYLE = (
    "directly and with enthusiasm, and you like a partner who keeps up",
    "through patience, comfort and small everyday pleasures",
    "through talking, jokes and shared interests",
    "through care, food and making someone feel at home",
    "warmly and proudly, and you enjoy being noticed in return",
    "through practical help and attention to detail",
    "through fairness, good manners and time spent as a pair",
    "deeply and privately, and trust matters more to you than show",
    "openly and cheerfully, with room for freedom and travel",
    "slowly and seriously, and you respect a partner who keeps a promise",
    "through friendship first, with space for each person's own ideas",
    "gently and with imagination, often before saying it in words",
)

# What the house of the 5th lord says about where romance grows.
ROMANCE_BY_HOUSE = {
    1: "your own confidence, because people respond to who you are",
    2: "family circles, meals and long talks",
    3: "messages, short trips and people of your own age",
    4: "familiar places and people from your home town",
    5: "study, hobbies and creative events",
    6: "the workplace and daily routines",
    7: "serious meetings where both already think of a future",
    8: "private conversations and trust that builds slowly",
    9: "travel, higher studies and shared beliefs",
    10: "work and public life",
    11: "friends, groups and online circles",
    12: "distant places, or quiet settings away from the crowd",
}

# How the family tends to talk and decide, by the sign on the 2nd house.
FAMILY_STYLE = (
    "speak openly and decide quickly, and a first reaction may be louder than "
    "the final answer",
    "value stability, and to ask about work and savings early on",
    "talk things over many times, and to change its mind when given good "
    "reasons",
    "be close and caring, and to want to know the other family well",
    "be proud of its name, and to enjoy a celebration",
    "look at details and ask practical questions",
    "look for balance, and to dislike open quarrels",
    "keep private matters inside the house, and to trust slowly",
    "care about values, education and good conduct",
    "respect age, order and a clear plan",
    "have its own ideas, and to accept what is unusual sooner than others",
    "be soft-hearted, and to decide by feeling",
)

# Where helpful contacts come from, by the house of the 11th lord.
CONTACTS_BY_HOUSE = {
    1: "people who like you for who you are",
    2: "cousins and close family friends",
    3: "neighbours, classmates and online chats",
    4: "old friends from your home town",
    5: "study groups, hobbies and creative circles",
    6: "colleagues and people you see every day",
    7: "couples you know, and partners in work",
    8: "a small, private circle",
    9: "teachers, travel and cultural groups",
    10: "people you know through your profession",
    11: "large groups of friends and online communities",
    12: "friends who live far away",
}

# What a strong or weak planet adds. The words go after "Venus is strong, so".
# Medium is the usual case and is explained once, in "How you love".
VENUS_LEVEL = {
    "strong": "affection has firm support in your chart",
    "weak": "you may need time to feel sure that it is returned",
}
ROMANCE_LEVEL = {
    "strong": "romance has firm support",
    "weak": "romance may take its time",
}
FAMILY_LEVEL = {
    "strong": "your family may be a firm support behind you",
    "weak": "talks at home may ask for more patience",
}
FRIENDS_LEVEL = {
    "strong": "you may find firm support there",
    "weak": "the right contact may turn up later than you hope",
}
MARRIAGE_LEVEL = {
    "strong": "your marriage house has firm support",
    "weak": "getting used to each other may take a while",
}

# By the level of the 9th lord.
ELDER_TEXT = {
    "strong": "Elders may be a real help to you. You could ask for their view "
              "early, long before you need their consent.",
    "medium": "Elders may support you once they understand your reasons. You "
              "could explain them calmly, one at a time.",
    "weak": "You may have to explain yourself more than once to elders, or "
            "find your own guide. One ally in the family helps.",
}

# The planets stand for the same as in the free "strongest planet" answer.
# Rahu and Ketu are not part of it, so they have their own words.
NODE_MEANINGS = {
    "Rahu": "new ideas and other ways of living",
    "Ketu": "quiet and time for oneself",
}

PRACTICE_TEXTS = {
    "love": [
        "With a lean towards your own choice, your partner may come from your "
        "studies, your work or your friends. Others may still suggest someone, "
        "or tell you early what they think, but the last word tends to be "
        "yours.",
        "That can surprise relatives who expected a bigger say, so a calm "
        "start matters more than a quick yes.",
    ],
    "arranged": [
        "With a lean towards family involvement, the first contact may come "
        "through a relative, a family friend or a matrimonial site that your "
        "family uses. It can also mean that you meet someone yourself and the "
        "families then take over the planning.",
        "The support of others may feel good to you. It works best when it "
        "follows your own wish, and when you know the person well before you "
        "agree.",
    ],
    "both": [
        "With an even result, you may find a partner yourself whom your family "
        "likes at once, or an introduction may turn into love before the "
        "wedding. It can also mean that you try one way, take a break, and "
        "succeed with the other.",
        "The way you meet then says little. What the two of you build after "
        "the first meeting says more.",
    ],
}


def level_sentence(planet: str, level: str, texts: dict) -> str:
    """Takes a planet, its level and what the level adds.

    Gives " Venus is strong, so ..." with a space before it. Gives "" for a
    medium planet, because that is the usual case.
    """
    if level not in texts:
        return ""
    return f" {start_with_the(planet)} is {level}, so {texts[level]}."


def lord_place(house: int, lord_house: int) -> str:
    """Takes a house and where its lord sits. Gives the place in words."""
    if house == lord_house:
        return "in this house itself"
    return f"in your {ordinal(lord_house)} house"


def scale_text(facts: dict) -> str:
    """Gives what the percentage means: the borders and a comparison."""
    higher = max(facts["percent"], 100 - facts["percent"])
    if facts["lean"] == "both":
        yours = "Yours is in the middle, so neither way has a real lead."
    elif higher < CLEAR_FROM:
        yours = f"Your {higher}% lies between the two, so it is a lean."
    else:
        yours = f"Your {higher}% reaches that border."
    return (
        f"How much is that? {BOTH_FROM}% to {BOTH_TO}% is the middle of the "
        f"meter and counts as both. A clear result is {CLEAR_FROM}% or more "
        f"for one side, and about one chart in four has one. {yours}"
    )


# One idea for each result, in the first section.
ANSWER_HELPS = {
    "love": "Think of one place where you are relaxed and among new people. "
            "Go there twice this month.",
    "arranged": "Tell one person in your family, in two sentences, what kind "
                "of partner would make you happy.",
    "both": "Open both doors a little this month: accept one invitation, and "
            "have one open talk at home.",
}
# The same idea for a reader who said that they are seeing someone.
TOGETHER_HELPS = {
    "seeing": "Plan one ordinary outing that a family member could join "
              "later.",
    "known": "Plan one ordinary afternoon on which the two families could "
             "meet, such as tea or a festival visit.",
}


def answer_helps(facts: dict) -> str:
    """Gives the idea in the first section, by the lean and by the answer to
    "Are you seeing someone now?". Without an answer it speaks to both.
    """
    status = facts["status"]
    if status in TOGETHER_HELPS:
        return TOGETHER_HELPS[status]
    single = ANSWER_HELPS[facts["lean"]]
    if status == "single":
        return single
    return (
        f"If you are single: {single[0].lower()}{single[1:]} If you are "
        "already with someone, plan one ordinary outing that a family member "
        "could join later."
    )


def strongest_line(facts: dict) -> str:
    """Gives the strongest stretch for marriage, with the age at its start,
    for a "When it matters" box. Ages never go into text for an AI.
    """
    book = facts["book"]
    best = book["timing"].best
    age = timing_words.age_text(book, best.start)
    if age:
        age = f", from {age}"
    return f"Strongest stretch for marriage: {best.dates}{age}."


def sooner_lines(facts: dict) -> list[str]:
    """Gives a line for a "When it matters" box when six months before the
    strongest stretch score almost as high (timing_words.sooner_rival), or
    nothing.

    A reader of 27 took "from age 32" as the first good time although the
    same support comes at 30. The dates chapter said so, the first page and
    the summary did not.
    """
    book = facts["book"]
    words = timing_words.sooner_first(book["timing"])
    if not words:
        return []
    rival = timing_words.sooner_rival(book["timing"])
    age = timing_words.age_text(book, rival.start)
    if age:
        age = f", from {age}"
    return [f"{words}{age}."]


def summary_timing(facts: dict) -> str:
    """Gives the timing line of the summary: the key point about marriage
    timing and, in the same sentence, the earlier stretch that scores
    almost as high, if there is one. The cover and the first page have it
    as a sentence of its own, and a report repeats no sentence a third
    time.
    """
    point = timing_point(facts)
    words = timing_words.sooner_first(facts["book"]["timing"])
    if not words:
        return point
    return f"{point[:-1]}; {words}."


def answer_section(facts: dict) -> dict:
    """Gives the first section: where the meter stands, and what that means."""
    percent = facts["percent"]
    other = 100 - percent
    opening = {
        "both": f"Your chart shows both ways side by side: {percent}% for "
                f"your own choice and {other}% for family involvement. A match "
                "that you and your family agree on together may fit this well.",
        "love": f"Your chart leans towards your own choice, with {percent}% "
                f"against {other}% for family involvement. Finding a partner "
                "yourself may come more naturally to you than waiting for an "
                "introduction.",
        "arranged": f"Your chart leans towards family involvement, with "
                    f"{other}% against {percent}% for your own choice. An "
                    "introduction through relatives or elders may come "
                    "naturally to you. If you have already chosen someone, "
                    "this does not speak against them. It suggests that "
                    "bringing your family in early and respectfully will "
                    "matter to you.",
    }[facts["lean"]]
    paragraphs = [opening, scale_text(facts)]
    if facts["says_little"]:
        paragraphs.append(
            "Both sides together have only "
            f"{points_word(facts['love'] + facts['family'])}, so your chart "
            "says little about this question. Please give the meter less "
            "weight than you would otherwise."
        )
    paragraphs.append(
        "The percentages come from points. Your own choice has "
        f"{facts['love']} of {most_possible(facts['love_rows'])} possible "
        f"points, and family involvement has {facts['family']} of "
        f"{most_possible(facts['family_rows'])}. We add {EVEN_START} to each "
        "side, so that a single rule cannot push the meter to the end. That "
        f"makes {facts['love'] + EVEN_START} against "
        f"{facts['family'] + EVEN_START}."
    )
    paragraphs.append(
        "This is a tendency, not a verdict. People with the same result marry "
        "in both ways, and many marriages in India today are a mix of the "
        "two. The decision belongs to you and your partner."
    )
    own_met = len(met_rules(facts["love_rows"]))
    family_met = len(met_rules(facts["family_rows"]))
    return section(
        "answer", "Where your chart leans", paragraphs,
        facts=[
            f"Rules met for your own choice: {own_met} of "
            f"{len(facts['love_rows'])}",
            f"Rules met for family involvement: {family_met} of "
            f"{len(facts['family_rows'])}",
        ],
        keep=[f"{percent}%", f"{other}%"],
        found=[
            f"The red dot on your meter stands at {percent}% for your own "
            f"choice, which leaves {other}% for family involvement.",
        ],
        when=[
            strongest_line(facts), *sooner_lines(facts),
            *meeting_lines(facts),
        ],
        helps=[answer_helps(facts)],
    )


def meeting_lines(facts: dict) -> list[str]:
    """Gives the dates under the answer after the marriage stretch.

    A reader who is seeing someone gets the nearest months for a talk at
    home, not the best time for a first meeting. Otherwise the best
    half-year of each way of meeting, said once if they are the same, and
    before a half-year that is more than a year away the nearest months.
    """
    if facts["status"] in TOGETHER_HELPS:
        return [talk_line(facts)]
    own_dates = facts["paths"]["own_best"].dates
    family_dates = facts["paths"]["family_best"].dates
    if own_dates == family_dates:
        nearest = [*nearest_line(facts, "own"), *nearest_line(facts, "family")]
        if line_months(facts, "own") == line_months(facts, "family"):
            nearest = nearest_line(facts, "own", "both ways of meeting")
        return [
            *nearest, f"Both ways of meeting peak together: {own_dates}.",
        ]
    return [
        *nearest_line(facts, "own"),
        f"Best half-year for a meeting of your own: {own_dates}.",
        *nearest_line(facts, "family"),
        f"Best half-year for an introduction: {family_dates}.",
    ]


# --- The better months of the coming year ------------------------------------

WAYS = {"own": "a meeting of your own", "family": "an introduction"}


def is_next_year(facts: dict, line: str) -> bool:
    """Takes "own" or "family". True if the best half-year of that line begins
    after the coming twelve months."""
    return facts["paths"][f"{line}_best"].first >= timing_words.NEXT_MONTHS


def nearest_line(facts: dict, line: str, words: str = "") -> list[str]:
    """Takes "own" or "family", and other words for it. Gives the line with
    the nearest months of a way of meeting whose best half-year is still far
    away, or nothing."""
    months = line_months(facts, line)
    if not months or not is_next_year(facts, line):
        return []
    return [
        f"Nearest months with more support for {words or WAYS[line]}: "
        f"{timing_words.months_text(months)}."
    ]


def year_lines(facts: dict) -> list[str]:
    """Names the better months of the coming year for both ways of meeting.
    The free page "When will I find love?" counts them and says that they are
    named here (vama_web/find_love.py)."""
    own, family = line_months(facts, "own"), line_months(facts, "family")
    if own and own == family:
        return [
            "Months with more support than the rest of the coming year, for "
            f"both ways: {timing_words.months_text(own)}."
        ]
    lines = []
    for months, words in ((own, "your own search"),
                          (family, "introductions")):
        if months:
            lines.append(
                "Months with more support than the rest of the coming year, "
                f"for {words}: {timing_words.months_text(months)}."
            )
        else:
            lines.append(
                f"For {words} the twelve months from {talk_year(facts)} are "
                "even, so any of them is as good as the others."
            )
    return lines


# --- Talks at home: the nearest good months ----------------------------------

# Said when the strongest stretch of the family line is far away.
NO_WAIT = (
    "This is not a reason to wait. If you are already with someone, a calm "
    "talk soon usually matters more than the date."
)


def line_months(facts: dict, line: str) -> list:
    """Takes "own" or "family". Gives the best months of that line within its
    first twelve months, compared with those twelve months only
    (timing_words.best_months_of_year). Empty if they are even.
    """
    year = facts["paths"][line][:timing_words.NEXT_MONTHS]
    return [item.month for item in timing_words.best_months_of_year(year)]


def talk_months(facts: dict) -> list:
    """Gives the nearest good months for a talk at home."""
    return line_months(facts, "family")


def talk_year(facts: dict) -> str:
    """Gives the first and last of those twelve months: "January 2027 to
    December 2027".
    """
    year = facts["paths"]["family"][:timing_words.NEXT_MONTHS]
    return f"{year[0].month} to {year[-1].month}"


def family_best_is_far(facts: dict) -> bool:
    """True if the strongest half-year of the family line begins more than
    timing_words.NEAR_MONTHS (18) months from today.
    """
    start = facts["paths"]["family_best"].start
    return start - facts["book"]["today"] > timing_words.NEAR_MONTHS


def talk_when(facts: dict, nearest: str, even: str, best: str) -> list[str]:
    """Gives the "When it matters" lines about a talk at home: the nearest
    good months first, the strongest half-year of the family line second,
    and NO_WAIT when that half-year is far away.

    nearest and best are templates with {months} and {dates}; even is said
    when the next twelve months of the family line are even.
    """
    months = talk_months(facts)
    if months:
        lines = [nearest.format(months=timing_words.months_text(months))]
    else:
        lines = [even.format(months=talk_year(facts))]
    family_best = facts["paths"]["family_best"]
    # A strongest half-year that begins within the coming year adds nothing
    # to the nearest months.
    beyond = family_best.start - facts["book"]["today"]
    if beyond > timing_words.NEXT_MONTHS:
        lines.append(best.format(dates=family_best.dates))
    if family_best_is_far(facts):
        lines.append(NO_WAIT)
    return lines


def talk_line(facts: dict) -> str:
    """Gives the one line with the nearest months for a talk at home, for a
    box outside the family plan.
    """
    return talk_when(
        facts,
        "Nearest months with more support for a talk at home: {months}.",
        "From {months} the family line is even, so a calm week that suits "
        "everyone is as good as any.",
        "",
    )[0]


# Below this, every month of the family line is low (0 to 10 scale).
LOW_FAMILY_LINE = 3.5
LOW_YEAR = (
    "The family line is low through the whole year, so how you speak matters "
    "more than the month."
)
NOT_STRONG = (
    "These months are the best of your coming year, not strong months, so "
    "how you speak matters more than the exact month."
)


def talk_level_line(facts: dict) -> str:
    """Says honestly how high the family line stands in the coming year:
    LOW_YEAR when every month is below LOW_FAMILY_LINE, NOT_STRONG when the
    nearest months stay below the supportive mark of timing_words (5.5),
    and "" when they reach it.
    """
    year = facts["paths"]["family"][:timing_words.NEXT_MONTHS]
    highest = max(item.score for item in year)
    if highest < LOW_FAMILY_LINE:
        return LOW_YEAR
    months = talk_months(facts)
    if not months:
        return ""
    best = max(item.score for item in year if item.month in months)
    if best < timing_words.SUPPORTIVE:
        return NOT_STRONG
    return ""


def family_line_fact(facts: dict) -> str:
    """Gives the range of the family line in the coming year, for the facts
    box: "Family line, January 2027 to December 2027: 1.0 to 2.8 of 10".
    """
    year = facts["paths"]["family"][:timing_words.NEXT_MONTHS]
    scores = [item.score for item in year]
    # A proof box may show the plain numbers of the scale.
    low = round(min(scores), 1)
    high = round(max(scores), 1)
    return f"Family line, {talk_year(facts)}: {low:g} to {high:g} of 10"


# Where the dates for a talk at home stand in full.
TALK_POINTER = "Months for a talk at home: see \"{plan}\"."


# --- If you are already seeing someone ---------------------------------------

TOGETHER_OPENINGS = {
    "": "Many people who order this report are already seeing someone. If "
        "you are, this part is for you. If you are single, you can go on to "
        "the next one.",
    "seeing": "You told us that you are seeing someone and that your family "
              "has not met them yet. This part reads your chart for that.",
    "known": "You told us that you are seeing someone and that your family "
             "knows them. This part reads your chart for that.",
}
# The titles of two chapters of this report, for pointers in the text.
FAMILY_CHAPTER = "Family, friends and marriage"
MIX_CHAPTER = "How the two ways could mix"
PLAN_HEADING = "Bringing your family in: a plan"
TOGETHER_NEXT = {
    "": f"If your family does not know yet, \"{PLAN_HEADING}\" in the "
        f"chapter \"{FAMILY_CHAPTER}\" says whom to tell first and how. If "
        "they know already, the next steps are about the two families "
        "getting to know each other.",
    "seeing": f"\"{PLAN_HEADING}\", in the chapter \"{FAMILY_CHAPTER}\", "
              "says whom to tell first and how the first visit can go.",
    "known": "Since your family knows them, the next steps are about the two "
             "families getting to know each other. The chapter "
             f"\"{FAMILY_CHAPTER}\" has a plan for the talks at home.",
}


def friendship_line(talk: dict) -> str:
    """Takes the talk facts. Gives the proof line "Mercury sees the Sun as a
    friend": how the 2nd lord sees the lagna lord.
    """
    return (
        f"{start_with_the(talk['family'])} sees {with_the(talk['you'])} as "
        f"{COMPOUND_WORDS[talk['from']]}"
    )


def welcome_text(facts: dict) -> str:
    """Says how the family tends to meet a partner whom you bring home, from
    how the 2nd lord sees the lagna lord.
    """
    talk = facts["talk"]
    if talk["from"] is None:
        return (
            f"One planet, {with_the(talk['you'])}, rules both your lagna and "
            "your 2nd house of family, so your family may come to see your "
            "choice as close to their own wishes once they know the person."
        )
    return FAMILY_WELCOME[talk["from"]]


def opening_text(talk: dict) -> str:
    """Says how to open the first talk at home, naming the two planets: how
    the 2nd lord (your family) sees the lagna lord (you). Modern reading of
    the friendship of BPHS 3.55-58.
    """
    if talk["from"] is None:
        return (
            f"How to open: one planet, {with_the(talk['you'])}, rules both "
            "your lagna and your 2nd house of family, so open the way you "
            "would like to be told yourself: plainly and early."
        )
    return (
        f"How to open: {with_the(talk['family'])}, your family's planet, "
        f"sees {with_the(talk['you'])}, yours, as "
        f"{COMPOUND_WORDS[talk['from']]}, so {OPEN_TALK[talk['from']]}"
    )


def together_section(facts: dict) -> dict | None:
    """Gives the section for a reader who is already with someone, or None
    for a reader who said that they are single.

    It never goes to an AI, because its words depend on the answer.
    """
    status = facts["status"]
    if status == "single":
        return None
    to_family = count_bridges(facts["bridges"]["to_family"])
    bridges = f"{to_family} of the four links"
    if to_family == 1:
        bridges = "one of the four links"
    if to_family == 0:
        bridges = "none of the four links"
    talk = facts["talk"]
    proof = [f"Links for a welcomed love match: {to_family} of 4"]
    if talk["from"] is not None:
        proof.append(friendship_line(talk))
    helps = TOGETHER_HELPS.get(status, TOGETHER_HELPS["seeing"])
    # A reader who is seeing someone finds these months under the answer
    # already (meeting_lines), so they are not repeated here.
    when = []
    if status not in TOGETHER_HELPS:
        when = [talk_line(facts)]
    return section(
        "together", "If you are already seeing someone",
        [
            TOGETHER_OPENINGS[status],
            "The meter above says how a search tends to begin. It says "
            "nothing against a relationship you already have, and your chart "
            "cannot judge a person it has never seen.",
            f"For a love match that your family welcomes, your chart has "
            f"{bridges} that we call bridges. The chapter \"{MIX_CHAPTER}\" "
            "explains them. "
            f"{welcome_text(facts)}",
            TOGETHER_NEXT[status],
        ],
        proof, rewrite=False,
        found=[
            f"Bridges in your chart that help a partner be welcomed at home: "
            f"{to_family} of 4.",
        ],
        when=when, helps=[helps],
    )


def same_fact(first: str, second: str) -> bool:
    """Takes two reasons. True if they tell the same fact about the chart.

    "Mars, lord of the 5th, sits in the 7th house" is the same as "Mars sits
    in your 7th house". So the lords, "the" and "your" are left out, and the
    order of the words does not count.
    """
    words = []
    for reason in (first, second):
        short = re.sub(r", lord of the \d+(?:st|nd|rd|th),?", "", reason)
        # Small letters, so "The Sun" at the start is the same as "the Sun".
        kept = set(short.replace(",", "").lower().split())
        words.append(kept - {"the", "your"})
    return words[0] == words[1]


def found_paragraphs(rows: list[dict]) -> list[str]:
    """Takes the rows of one side. Gives one paragraph for each met rule.

    One fact can meet two rules. Then it is told once, and the second rule
    comes right after it.
    """
    paragraphs = []
    waiting = met_rules(rows)
    while waiting:
        first = waiting.pop(0)
        paragraphs.append(
            f"{capital_first(add_the(first['reason']))} "
            f"({points_word(first['points'])}). {first['meaning']} "
            f"{first['tip']}"
        )
        later = []
        for item in waiting:
            if same_fact(first["reason"], item["reason"]):
                paragraphs.append(
                    f"The same fact also meets the rule \"{item['rule']}\" "
                    f"({points_word(item['points'])}). {item['meaning']} "
                    f"{item['tip']}"
                )
            else:
                later.append(item)
        waiting = later
    return paragraphs


# "Not in your chart: 5th and 7th lords not linked" said no twice.
NOT_MET = {
    "5th and 7th lords not linked":
        "Gives no point: your 5th and 7th lords are linked, which counts for "
        "your own choice",
}


def side_section(
    section_id: str, heading: str, opening: str, rows: list[dict],
) -> dict:
    """Takes the rows of one side. Gives a section that explains each rule."""
    met = len(met_rules(rows))
    not_met = []
    for item in rows:
        if not item["points"]:
            not_met.append(NOT_MET.get(
                item["rule"], f"Not in your chart: {item['rule']}"
            ))
    if met == 0:
        return section(section_id, heading, [
            opening,
            f"Your chart meets none of these {len(rows)} rules. That does not "
            "close this path. It only means that the chart does not point to "
            "it, and many people take a path that their chart is silent about.",
        ], not_met)
    count = f"Your chart meets {met} of these {len(rows)} rules."
    return section(
        section_id, heading, [f"{opening} {count}", *found_paragraphs(rows)],
        not_met,
    )


# --- How firm the result is --------------------------------------------------

LEAN_WORDS = {
    "love": "your own choice", "arranged": "family involvement",
    "both": "the middle",
}
NUMBER_WORDS = {
    2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven",
    8: "eight", 9: "nine", 10: "ten",
}


def firm_paragraphs(facts: dict) -> list[str]:
    """Says what happens to the meter if one rule is left out."""
    lean = facts["lean"]
    shares = []
    moving = []
    for item in facts["without"]:
        shares.append(item["percent"])
        if lean_of(item["percent"]) != lean:
            moving.append(item)
    spread = f"between {min(shares)}% and {max(shares)}%"
    if min(shares) == max(shares):
        spread = f"at {min(shares)}%"
    opening = (
        "We left out one rule after the other and read the meter again. Your "
        f"own choice then stands {spread}, instead of {facts['percent']}%."
    )
    if not moving:
        return [
            opening,
            f"It stays with {LEAN_WORDS[lean]} every time. No single rule "
            "carries the whole result, so it is fairly firm for a method of "
            "this kind.",
        ]
    number = "One rule can tip"
    example = ""
    if len(moving) > 1:
        number = f"{capital_first(NUMBER_WORDS[len(moving)])} rules can tip"
        example = " for example,"
    first = moving[0]
    # A result in the middle is no lean, so it is not called a light one.
    ending = (
        "So treat it as a light lean, and give your own experience more "
        "weight."
    )
    if lean == "both":
        ending = (
            "So the middle is the honest reading; give your own experience "
            "more weight."
        )
    return [
        opening,
        f"{number} the balance here. Without the "
        f"{SHORT_RULES[first['rule']]},{example} the result would move "
        f"from {LEAN_WORDS[lean]} to {LEAN_WORDS[lean_of(first['percent'])]}. "
        f"{ending}",
    ]


def lagna_paragraph(degree: float) -> str:
    """Takes the degree of the lagna. Says what a wrong birth time would do."""
    # The lagna needs about two hours for the 30 degrees of a sign.
    minutes = int(min(degree, 30 - degree) * 4)
    text = (
        "All houses are counted from the lagna, which moves by one degree in "
        f"about four minutes. Yours was at {degree:.1f} of 30 degrees. "
    )
    if minutes < 10:
        return (
            f"{text}That is close to the edge of its sign. If your birth time "
            "is off by a few minutes, all houses could change, and the meter "
            "with them."
        )
    # Signs rise faster or slower than the average, so the number is rounded
    # down to be on the safe side.
    minutes = int(minutes * 0.75) // 5 * 5
    return (
        f"{text}So the houses stay the same as long as your birth time is "
        f"right to within about {minutes} minutes."
    )


def firm_section(facts: dict) -> dict:
    """Gives the section that tests how firm the result is."""
    rows = []
    for item in facts["without"]:
        rows.append([
            capital_first(SHORT_RULES[item["rule"]]), f"{item['percent']}%",
            f"{100 - item['percent']}%",
        ])
    return section(
        "firm", "How firm is this result?",
        [*firm_paragraphs(facts), lagna_paragraph(facts["lagna_degree"])],
        table={
            "head": ["Without this rule", "Own choice", "Family"],
            "rows": rows,
        },
        rewrite=False,
        helps=[
            "Show the reasons, without the percentages, to someone who knows "
            "you well. Ask which of them sound like you.",
        ],
    )


# --- The planets of relationship ---------------------------------------------

def period_name(period: dict, planet: str) -> str:
    """Takes a period of a planet. Gives "antardasha of Venus" or, for a
    pratyantardasha, "short period of Venus", in plain words.
    """
    if period["kind"] == "pratyantardasha":
        return f"short period of {with_the(planet)}"
    return f"{period['kind']} of {with_the(planet)}"


def period_line(facts: dict, planet: str, words: str) -> str:
    """Takes a planet and what its time does. Gives one line with dates.

    words go on after the dates: "puts affection in the foreground".
    """
    period = facts["periods"][planet]
    if period is None:
        return (
            f"Your dashas are complete, so {with_the(planet)} has no period "
            "of its own any more."
        )
    name = period_name(period, planet)
    if period["runs_now"]:
        return f"The {name}, which runs until {period['end']}, {words}."
    return f"The {name}, from {period['start']} to {period['end']}, {words}."


def visit_line(visit: dict, house: str, words: str) -> str:
    """Takes a visit of Jupiter. Gives one line with its dates."""
    verb = "looks at"
    if visit["inside"]:
        verb = "is in"
    if visit["runs_now"]:
        return (
            f"Now, until {visit['end']}, Jupiter {verb} your {house}, {words}."
        )
    return (
        f"From {visit['start']} to {visit['end']}, Jupiter {verb} your "
        f"{house}, {words}."
    )


def d9_in_love(planet: dict, opening: str) -> str:
    """Takes a planet and the first words. Says what its D9 sign adds."""
    sign = sign_name(planet["d9_sign"])
    if planet["same_sign_in_d9"]:
        return (
            f"{opening} keeps the sign {sign}, so this side of you may feel "
            "the same on the first day and after ten years."
        )
    if planet["d9_dignity"] == "neutral":
        # The same words as the planet chapter, so one fact has one reading.
        return f"{opening} stands in {sign}, {D9_WORDS['neutral']}."
    return f"{opening} stands in {sign}, {D9_IN_LOVE[planet['d9_dignity']]}."


def lord_pair_text(facts: dict, pair: dict) -> str:
    """Takes a pair with the lord of the 5th or 7th house in it.

    Says what it may mean that this lord is related to the other planet.
    """
    fifth = facts["houses"][5]["lord"]
    seventh = facts["houses"][7]["lord"]
    planets = [pair["first"], pair["second"]]
    if fifth in planets and seventh in planets:
        return (
            "So the planets of your romance and of your marriage know each "
            "other, and one may lead to the other."
        )
    lord = seventh
    house = "7th house of marriage"
    if fifth in planets:
        lord = fifth
        house = "5th house of romance"
    planets.remove(lord)
    side = facts["ties"]["roles"][planets[0]][0]
    return f"So your {side} may have a direct line to the {house}."


def tie_paragraphs(facts: dict) -> list[str]:
    """Gives one paragraph for each tie, at most four."""
    roles = facts["ties"]["roles"]
    paragraphs = []
    for pair in facts["ties"]["pairs"][:4]:
        text = TIES.get((pair["first"], pair["second"]))
        if text is None:
            text = lord_pair_text(facts, pair)
        sides = (
            f"{capital_first(roles[pair['first']][0])} and "
            f"{roles[pair['second']][0]}"
        )
        paragraphs.append(
            f"{sides}: {with_the(pair['first'])} and "
            f"{with_the(pair['second'])} {pair['how']}. {text}"
        )
    if not paragraphs:
        paragraphs.append(
            "In your chart none of them is related to another one. Each side "
            "of you speaks for itself, so you may like someone for weeks "
            "before you act, or act before you know how you feel. That is "
            "common, and it gives you time to notice each step."
        )
    return paragraphs


def ties_section(facts: dict) -> dict:
    """Gives the section that compares the planets of relationship."""
    rows = []
    for name, sides in facts["ties"]["roles"].items():
        planet = facts["book"]["all_planets"][name]
        rows.append([
            name, " and ".join(sides), planet["sign"],
            ordinal(planet["house"]), planet["star"], planet["d9_sign"],
        ])
    number = len(facts["ties"]["pairs"])
    count = f"{number} ties"
    if number == 1:
        count = "one tie"
    if number == 0:
        count = "no tie"
    return section(
        "ties", "Your planets of love, side by side",
        [
            "Four planets speak about closeness: Venus for affection, the Moon "
            "for the heart, Mars for the first step and Jupiter for good "
            "sense. The lords of the 5th and 7th houses join them. Where two "
            "of them are related, two sides of you tend to act together.",
            *tie_paragraphs(facts),
        ],
        table={
            "head": ["Planet", "Stands for", "Sign", "House", "Star", "D9"],
            "rows": rows,
        },
        rewrite=False,
        found=[f"We found {count} among your planets of love."],
    )


def love_planet_section(
    facts: dict, name: str, heading: str, text: str, helps: str, words: str
) -> dict:
    """Takes Mars, the Moon or Jupiter with its texts. Gives its section."""
    planet = facts["book"]["all_planets"][name]
    found = (
        f"Your {name} is in {sign_name(planet['sign'])} in the birth chart and "
        f"in {sign_name(planet['d9_sign'])} in D9."
    )
    if planet["same_sign_in_d9"]:
        found = (
            f"Your {name} is in {sign_name(planet['sign'])}, in the birth "
            "chart and again in D9."
        )
    return section(
        f"love-{name.lower()}", heading,
        [
            text, LOVE_PLANET_LEVELS[name][planet["condition"]],
            d9_in_love(planet, f"In D9, {with_the(name)}"),
        ],
        [
            f"{name} in {planet['sign']}, {ordinal(planet['house'])} house, "
            f"star {planet['star']}",
            planet["condition_text"],
        ],
        rewrite=False,
        found=[found],
        when=[period_line(facts, name, words)],
        helps=[helps],
    )


def love_planet_sections(facts: dict) -> list[dict]:
    """Gives the sections on Mars, the Moon and Jupiter, read for love."""
    planets = facts["book"]["all_planets"]
    mars = SIGNS.index(planets["Mars"]["sign"])
    moon = SIGNS.index(planets["Moon"]["sign"])
    jupiter = SIGNS.index(planets["Jupiter"]["sign"])
    return [
        love_planet_section(
            facts, "Mars", "How you show interest", INTEREST_BY_SIGN[mars],
            INTEREST_HELPS[mars],
            "suits a first step, a clear question or an honest message",
        ),
        love_planet_section(
            facts, "Moon", "What opens your heart", HEART_BY_SIGN[moon],
            LOVE_PLANET_HELPS["Moon"][planets["Moon"]["condition"]],
            "may bring feelings closer to the surface",
        ),
        love_planet_section(
            facts, "Jupiter", "Whom you trust, and whose advice you hear",
            f"Your trust tends to go to {TRUST_BY_SIGN[jupiter]}.",
            LOVE_PLANET_HELPS["Jupiter"][planets["Jupiter"]["condition"]],
            "favours serious talks and good counsel",
        ),
    ]


def love_life_section(facts: dict) -> dict:
    """Gives the section about the 5th house and Venus."""
    fifth = facts["houses"][5]
    venus = facts["venus"]
    lord = fifth["lord"]
    romance = ROMANCE_BY_HOUSE[fifth["lord_house"]]
    if lord == "Venus":
        # Its house and its level are already in the first paragraph.
        lord_text = (
            f"Venus rules it too, so romance may grow through {romance}."
        )
    else:
        lord_text = (
            f"Its lord, {with_the(lord)}, sits "
            f"{lord_place(5, fifth['lord_house'])}, so romance may grow "
            f"through {romance}."
            f"{level_sentence(lord, fifth['level'], ROMANCE_LEVEL)}"
        )
    inside = "no planet"
    if fifth["inside"]:
        inside = join_words(fifth["inside"])
    planet = facts["book"]["all_planets"]["Venus"]
    return section(
        "romance", "How you love",
        [
            "Venus is the planet of affection. Yours is in "
            f"{rashi_name(venus['sign_index'])}, in your "
            f"{ordinal(venus['house'])} house. You tend to show affection "
            f"{VENUS_STYLE[venus['sign_index']]}."
            f"{level_sentence('Venus', venus['level'], VENUS_LEVEL)}",
            f"Venus stands in {planet['star']}, a star that belongs to "
            f"{with_the(planet['star_lord'])}. What first catches your "
            "attention may be "
            f"{ATTENTION_BY_STAR_LORD[planet['star_lord']]}.",
            d9_in_love(planet, "In D9, the chart that tradition reads for "
                               "marriage, Venus"),
            "The 5th house stands for romance. Yours is in "
            f"{rashi_name(fifth['sign'])}. {lord_text}",
            "The list below also says how strong each planet is, with its "
            "points from the free \"strongest planet\" table. 6 points or more "
            "is strong and means firm support. 1 to 5 is medium and means fair "
            "support. Less is weak, and that part of life may need more time.",
        ],
        without_doubles([
            venus["text"],
            f"5th house: {SIGNS[fifth['sign']]}, ruled by {lord}",
            f"In your 5th house: {inside}",
            fifth["text"],
        ]),
        when=[
            period_line(facts, "Venus", "puts affection in the foreground"),
            visit_line(facts["visits"][5], "5th house of romance",
                       "which favours play, courage and new company"),
        ],
        helps=[
            "Plan one meeting around something you enjoy anyway. Nobody is "
            "charming while trying to make an impression.",
        ],
    )


def family_section(facts: dict) -> dict:
    """Gives the section about the 2nd and 9th houses: family and elders."""
    second = facts["houses"][2]
    ninth = facts["houses"][9]
    return section(
        "relatives", "Your family's part",
        [
            "The 2nd house stands for the family you grew up in. Yours is in "
            f"{rashi_name(second['sign'])}, ruled by "
            f"{with_the(second['lord'])}. Your family tends to "
            f"{FAMILY_STYLE[second['sign']]}."
            f"{level_sentence(second['lord'], second['level'], FAMILY_LEVEL)}",
            "The 9th house stands for elders, teachers and tradition. Yours is "
            f"in {rashi_name(ninth['sign'])}, ruled by "
            f"{with_the(ninth['lord'])}. {ELDER_TEXT[ninth['level']]}",
            "The meter only asks if the lords of these two houses are linked "
            "with your 7th lord. This part is about the people themselves. "
            "Knowing their style makes the talk easier, whichever way you meet "
            "your partner.",
        ],
        without_doubles([
            f"2nd house: {SIGNS[second['sign']]}, ruled by {second['lord']}",
            second["text"],
            f"9th house: {SIGNS[ninth['sign']]}, ruled by {ninth['lord']}",
            ninth["text"],
        ]),
        when=[
            visit_line(facts["visits"][9], "9th house",
                       "which is helpful for advice from elders"),
        ],
        helps=[FAMILY_TALK_HELPS[second["sign"]]],
    )


def talk_section(facts: dict) -> dict:
    """Gives the section on decisions between you and your family."""
    talk = facts["talk"]
    you = talk["you"]
    family = talk["family"]
    if talk["to"] is None:
        found = (
            f"One planet, {with_the(you)}, rules both your lagna and your 2nd "
            "house of family."
        )
        paragraphs = [
            "You and your family have the same planet, so you may be more "
            "alike than either side admits. It can be hard to tell where "
            "their wishes end and yours begin. A day on your own before a "
            "decision helps you hear the difference.",
        ]
        proof = [f"Lord of the lagna and of the 2nd house: {you}"]
    else:
        found = (
            f"{start_with_the(you)} rules your lagna and stands for you. "
            f"{start_with_the(family)} rules your 2nd house and stands for "
            "your family."
        )
        paragraphs = [
            HOW_YOU_HEAR_THEM[talk["to"]], HOW_THEY_HEAR_YOU[talk["from"]],
        ]
        proof = [
            f"{start_with_the(you)} sees {with_the(family)} as "
            f"{COMPOUND_WORDS[talk['to']]}",
            friendship_line(talk),
            "Friendship by nature and by place, as in Brihat Parashara Hora "
            "Shastra 3.55-58",
        ]
    paragraphs.append(CONSENT)
    return section(
        "talk", "When your family has a say", paragraphs, proof,
        rewrite=False, found=[found],
        # The dates stand in full only in the family plan, right after this.
        when=[TALK_POINTER.format(plan=PLAN_HEADING)],
        helps=[
            "Agree with yourself beforehand on two things: what is open for "
            "discussion, and what is not.",
        ],
    )


PLAN_OPENINGS = {
    "": "This part puts the family pieces of your chart into one plan. It "
        "works for a person you have already chosen and for one you have yet "
        "to meet.",
    "single": "This part puts the family pieces of your chart into one plan, "
              "ready for the day you have someone to introduce.",
    "seeing": "This part puts the family pieces of your chart into one plan "
              "for bringing the person you are seeing home.",
    "known": "This part puts the family pieces of your chart into one plan "
             "for the talks at home that lie ahead of the two of you.",
}
CONSENT = (
    "Whatever the planets say, marriage needs the free consent of both "
    "adults. A family can suggest, ask and worry. The yes belongs to the two "
    "people who marry, and so does a no."
)


def who_first_words(facts: dict) -> str:
    """Gives whom to tell first at home, in words that fit the age."""
    book = facts["book"]
    words = WHO_FIRST
    if age_on(book["born"], book["day"]) >= OWN_GENERATION_AGE:
        words = WHO_FIRST_LATER
    return words[facts["who_first"]["kind"]]


def family_plan_section(facts: dict) -> dict:
    """Gives "Bringing your family in: a plan": who first, what they listen
    to, the first visit, what to do when they hesitate, consent, and the
    nearest good months for a talk at home. No AI rewrites it.
    """
    first = facts["who_first"]
    second = facts["houses"][2]
    ninth = facts["houses"][9]
    talk = facts["talk"]
    proof = [
        f"9th house of elders: {SIGNS[ninth['sign']]}, ruled by "
        f"{ninth['lord']}, {ninth['level']}",
        f"2nd house of family: {SIGNS[second['sign']]}",
        "Whom to tell first and what a family listens to: our modern reading "
        "of the 9th house (Phaladeepika 1.14), the 2nd house (Brihat "
        "Parashara Hora Shastra 11.3) and planetary friendship (3.55-58)",
    ]
    if talk["from"] is not None:
        proof.append(friendship_line(talk))
    proof.append(family_line_fact(facts))
    when = talk_when(
        facts,
        "For the first talk, the nearest months with more support are "
        "{months}.",
        "From {months} the family line is even, so pick a calm week that "
        "suits everyone.",
        "The family line has the most support overall from {dates}.",
    )
    level = talk_level_line(facts)
    if level:
        when.insert(1, level)
    return section(
        "family-plan", PLAN_HEADING,
        [
            PLAN_OPENINGS[facts["status"]],
            f"Whom to tell first: {who_first_words(facts)}. In your chart, "
            f"{first['reason']}.",
            "What they listen to: your 2nd house of family is in "
            f"{rashi_name(second['sign'])}, so what tends to reach them is "
            f"{LISTENS_TO[second['sign']]}.",
            opening_text(talk),
            f"What to avoid in that talk: {AVOID_AT_HOME[second['sign']]}.",
            "The first visit: keep it short and ordinary, with tea, no "
            "speeches and no questions about a wedding yet.",
            "If they hesitate, that is common and rarely the last word. Ask "
            "what exactly worries them, answer one worry at a time, and name "
            "a day to speak again.",
            CONSENT,
            *marriage_age_lines(facts["book"]["born"], facts["book"]["day"]),
            "The months for a talk at home below come from the family line of "
            "\"Romance months and introduction months\". It follows your 2nd "
            "and 9th lords, Jupiter and Saturn, so it can differ from the "
            "marriage windows, which ask about the wedding itself.",
        ],
        proof, rewrite=False,
        found=[
            f"Whom to tell first, by your chart: {who_first_words(facts)}.",
        ],
        when=when,
        helps=[
            "Write down the two or three worries you expect, and one honest "
            "answer to each.",
        ],
    )


def bond_section(facts: dict) -> dict:
    """Gives the section on the lagna, its lord and the 7th house of D9."""
    d9 = facts["d9"]
    house = d9["lord_house"]
    inside = (
        "No planet stands in the 7th house of D9, so its lord, "
        f"{with_the(d9['seventh_lord'])}, speaks for it."
    )
    if d9["inside"]:
        inside = (
            "In the 7th house of D9 you find "
            f"{planets_text(d9['inside'])}. This may be a tone that your "
            "partner brings into the marriage."
        )
    return section(
        "bond", "What carries a long bond",
        [
            "The birth chart shows how two people may find each other. D9, the "
            "navamsa, is read for the marriage that follows. It is the same "
            "for a love match and for a family match.",
            f"The lord of your D9 lagna, {with_the(d9['lord'])}, stands in the "
            f"{ordinal(house)} house of D9, so a long bond may live from "
            f"{BOND_BY_HOUSE[house]}.",
            f"The 7th house of D9 is in {sign_name(d9['seventh'])}. {inside}",
            "The lagna of D9 changes about every 13 minutes, so this part "
            "needs an exact birth time.",
        ],
        [
            f"D9 lagna: {d9['lagna']}, ruled by {d9['lord']}",
            f"7th house of D9: {d9['seventh']}, ruled by {d9['seventh_lord']}",
            "D9 is named for the spouse in Brihat Parashara Hora Shastra 7.1-8",
        ],
        rewrite=False,
        found=[
            f"{sign_name(d9['lagna'])} rises in your D9 chart, and "
            f"{with_the(d9['lord'])} is the lord of that sign.",
        ],
    )


# How the circle of friends can help, by the answer to "Are you seeing
# someone now?".
SEARCH_USE = (
    "You could tell two or three people from this circle what you hope for, "
    "in one plain sentence. They already know you, so they can think about "
    "whether two people fit before anyone meets."
)
COUPLE_USE = (
    "If you are already with someone, this circle can help in another way: "
    "introduce the person to one or two friends from it. Friends who know "
    "you both can speak up for you later at home."
)
FRIENDS_OPENINGS = {
    "": "Friends are a third way to meet someone, between your own search "
        "and your family. This part names the circle where it may be worth "
        "saying that you are open to meeting someone.",
    "seeing": "Friends are a third voice in a marriage, between the two of "
              "you and your family. This part names the circle whose support "
              "may count.",
    "known": "Friends are a third voice in a marriage, between the two of "
             "you and your family. This part names the circle whose support "
             "may count.",
}
FRIENDS_USE = {
    "": f"{SEARCH_USE} {COUPLE_USE}", "single": SEARCH_USE,
    "seeing": COUPLE_USE, "known": COUPLE_USE,
}
FRIENDS_HELPS = {
    "": "Say yes to one group invitation this month, or, if you are with "
        "someone, introduce them to one friend you trust.",
    "single": "Say yes to one group invitation this month, even if you know "
              "only the host.",
    "seeing": "Introduce the person you are seeing to one friend whose "
              "judgement you trust.",
    "known": "Introduce the person you are seeing to one friend whose "
             "judgement you trust.",
}


def friends_section(facts: dict) -> dict:
    """Gives the section about the 11th house: who may introduce you."""
    eleventh = facts["houses"][11]
    house = eleventh["lord_house"]
    lord = eleventh["lord"]
    return section(
        "friends", "Friends and wishes",
        [
            FRIENDS_OPENINGS.get(facts["status"], FRIENDS_OPENINGS[""]),
            "The 11th house stands for friends and for wishes. Its lord in "
            f"your chart, {with_the(lord)}, sits {lord_place(11, house)}, so "
            "helpful contacts may come from "
            f"{CONTACTS_BY_HOUSE[house]}."
            f"{level_sentence(lord, eleventh['level'], FRIENDS_LEVEL)}",
            "If this house adds points to your meter, they are listed under "
            "\"What speaks for your own choice\".",
            FRIENDS_USE[facts["status"]],
            "For the wishes, a short list is enough. You could write down "
            "three things that matter to you in a marriage, and one that you "
            "can live without. Then friends and family look for the same "
            "person as you do.",
        ],
        [
            f"11th house: {SIGNS[eleventh['sign']]}, ruled by {lord}",
            eleventh["text"],
        ],
        rewrite=False,
        when=[
            visit_line(facts["visits"][11], "11th house of friends",
                       "a lively time for invitations"),
        ],
        helps=[FRIENDS_HELPS[facts["status"]]],
    )


def planets_text(names: list[str]) -> str:
    """Takes planets. Gives them with what they stand for, in brackets."""
    texts = []
    for name in names:
        if name in NODE_MEANINGS:
            meaning = NODE_MEANINGS[name]
        else:
            meaning = PLANET_MEANINGS[name][0]
        texts.append(f"{with_the(name)} ({meaning})")
    return join_words(texts)


def marriage_section(facts: dict) -> dict:
    """Gives the section about the 7th house."""
    seventh = facts["houses"][7]
    lord = seventh["lord"]
    house = seventh["lord_house"]
    inside = (
        "No planet sits in it, which is common and says nothing against a "
        "marriage."
    )
    if seventh["inside"]:
        inside = (
            f"In it you find {planets_text(seventh['inside'])}. This may "
            "colour how you share daily life."
        )
    # One sentence, so that it never repeats the house chapter word for word.
    meaning = MARRIAGE_BY_HOUSE[house]
    lord_text = (
        f"With its lord, {with_the(lord)}, {lord_place(7, house)}, "
        f"{meaning[0].lower()}{meaning[1:]}"
    )
    level = level_sentence(lord, seventh["level"], MARRIAGE_LEVEL)
    return section(
        "marriage", "What your marriage house adds",
        [
            "The 7th house stands for marriage itself. Yours is in "
            f"{rashi_name(seventh['sign'])}. {inside}",
            f"{lord_text}{level}",
            "The meter used this house to compare the two ways. Here it is "
            "read for the life after the wedding, however you meet.",
        ],
        [
            f"7th house: {SIGNS[seventh['sign']]}, ruled by {lord}",
            f"{lord} is in {seventh['lord_sign']}, in your {ordinal(house)} "
            "house",
            seventh["text"],
            "The house of the 7th lord read for marriage: a modern reading",
        ],
        when=[
            visit_line(facts["visits"][7], "7th house of marriage",
                       "when serious meetings are favoured"),
        ],
        helps=[
            "Ask early how the other person pictures an ordinary Tuesday "
            "after the wedding.",
        ],
    )


# --- How the two ways could mix ----------------------------------------------

def count_bridges(rows: list[dict]) -> int:
    """Takes the bridges of one way. Gives how many the chart has."""
    number = 0
    for item in rows:
        if item["reason"]:
            number += 1
    return number


def compare_bridges(to_family: int, to_love: int) -> str:
    """Takes the bridges of both mixed ways. Says which way has more."""
    if to_family > to_love:
        return (
            "Your chart has more bridges for the first one. If you find "
            "somebody yourself, the step towards your family may be shorter "
            "than you fear."
        )
    if to_love > to_family:
        return (
            "Your chart has more bridges for the second one. A suggestion "
            "from others may be worth a fair look, since feelings can follow."
        )
    if to_love == 0:
        return (
            "Your chart has no bridge for either of them, so the two ways may "
            "stay more separate. It can help to let each side of your life "
            "know about the other early, in small doses."
        )
    return (
        "Your chart has the same number of bridges for both, so you can "
        "choose the one that suits the people involved."
    )


def mix_section(facts: dict) -> dict:
    """Gives the section that compares the two mixed ways."""
    to_family = count_bridges(facts["bridges"]["to_family"])
    to_love = count_bridges(facts["bridges"]["to_love"])
    rows = []
    for side, way in (
        ("to_family", "Love match, welcomed"),
        ("to_love", "Introduction, then love"),
    ):
        for number, item in enumerate(facts["bridges"][side], start=1):
            answer = "No"
            if item["reason"]:
                answer = "Yes"
            rows.append([f"{number}. {item['bridge'].name}", way, answer])
    lords = [f"1st {facts['talk']['you']}"]
    for house in (2, 5, 7, 9):
        lords.append(f"{ordinal(house)} {facts['houses'][house]['lord']}")
    return section(
        "mix", "Two ways in between",
        [
            "Many couples today would not know which box to tick. Two mixed "
            "ways are common: a love match that the family welcomes, and an "
            "introduction that becomes love.",
            "For each of them we look for four links in the chart, which we "
            "call bridges. They do not change your meter. The meter says how "
            "the search may begin, and the bridges say how the other side can "
            "join in.",
            compare_bridges(to_family, to_love),
        ],
        [f"House lords compared: {', '.join(lords)}"],
        table={"head": ["Bridge", "Way", "In your chart"], "rows": rows},
        rewrite=False,
        found=[
            f"Bridges for a love match that is welcomed: {to_family} of 4.",
            f"Bridges for an introduction that becomes love: {to_love} of 4.",
        ],
    )


# Venus as the 7th lord meets the bridge "Venus tied to the 7th house or its
# lord" by itself, in every chart with an Aries or Scorpio lagna. The text
# says so instead of counting it as news.
VENUS_LORD_REASON = "Venus rules your 7th house"
VENUS_RULES_SEVENTH = (
    "Venus rules your 7th house itself. Every chart with your lagna has this "
    "link, so it tells more about your lagna than about you."
)


def bridge_section(
    facts: dict, side: str, heading: str, counts: dict, when: list[str],
    without: tuple[str, str],
) -> dict:
    """Takes one mixed way. Gives its section, with each bridge explained.

    when has its "When it matters" lines. without has what to say about the
    way, and what helps, for a chart with none of its bridges.
    """
    rows = facts["bridges"][side]
    paragraphs = [counts[count_bridges(rows)]]
    helps = []
    proof = []
    told = []
    for item in rows:
        if not item["reason"]:
            continue
        reason = f"{capital_first(add_the(item['reason']))}."
        # With Venus as a house lord, one tie can make two bridges.
        if item["reason"] in told:
            reason = "The same tie makes a second bridge."
        elif item["reason"] == VENUS_LORD_REASON:
            reason = VENUS_RULES_SEVENTH
        told.append(item["reason"])
        paragraphs.append(f"{reason} {item['bridge'].means}")
        helps.append(item["bridge"].helps)
        proof.append(f"Bridge found: {item['bridge'].name}")
    if not helps:
        paragraphs.append(without[0])
        helps.append(without[1])
    return section(
        f"mix-{side.replace('_', '-')}", heading, paragraphs, proof,
        rewrite=False, when=when, helps=helps[:2],
    )


def closer_line(facts: dict) -> list[str]:
    """Gives the nearest months of the romance line, if its best half-year is
    more than a year away."""
    months = line_months(facts, "own")
    if not months or not is_next_year(facts, "own"):
        return []
    return ["In the coming year the romance line has more support in "
            f"{timing_words.months_text(months)} than in the other months."]


def bridge_sections(facts: dict) -> list[dict]:
    """Gives the sections on the two mixed ways."""
    paths = facts["paths"]
    return [
        bridge_section(
            facts, "to_family", "A love match that the family welcomes",
            BRIDGES_TO_FAMILY,
            # The dates stand in full only in the family plan.
            [TALK_POINTER.format(plan=PLAN_HEADING)],
            ("If you choose somebody yourself, plan the first visit at home "
             "like the first day in a new job: short, friendly, and without "
             "big questions.",
             "Let your family see the person do something ordinary. It tells "
             "them more than an answer to a question."),
        ),
        bridge_section(
            facts, "to_love", "An introduction that becomes love",
            BRIDGES_TO_LOVE,
            [*closer_line(facts),
             "For getting closer to somebody who was introduced to you, the "
             "romance line has the most support from "
             f"{paths['own_best'].dates}."],
            ("If others introduce you to someone, ask for time with the two "
             "of you alone. What grows between two people tends to grow there.",
             "After each meeting, ask yourself only one question: would I "
             "enjoy another hour?"),
        ),
    ]


# --- The two lines of months -------------------------------------------------

PATH_NAMES = {
    "own": "own search", "family": "introductions", "both": "both alike",
}


def months_text(number: int) -> str:
    """Takes a count of months. Gives "1 month" or "5 months"."""
    if number == 1:
        return "1 month"
    return f"{number} months"


def path_window_text(window: dict) -> str:
    """Takes a marriage window. Says which way has more support in it."""
    name = window["role"]["name"].lower()
    own = timing_words.number_text(window["own"])
    family = timing_words.number_text(window["family"])
    numbers = (
        f"In your {name} for marriage, {window['dates']}, a search of your "
        f"own averages {own} and an introduction {family}"
    )
    if window["leads"] == "own":
        return (
            f"{numbers}. Someone you find yourself has more tailwind in those "
            "months."
        )
    if window["leads"] == "family":
        return (
            f"{numbers}. A suggestion from others has more tailwind in those "
            "months."
        )
    return f"{numbers}, so neither way has a clear lead in that time."


def path_and_meter(facts: dict) -> list[str]:
    """Explains the case that the months point the other way than the meter.

    Gives one paragraph, or none if the two fit together.
    """
    leads = facts["paths"]["leads"]
    last = facts["paths"]["own"][-1].month
    reason = (
        "Both can be true. The meter reads the whole birth chart, and these "
        f"lines only read the periods that run until {last}."
    )
    if facts["lean"] == "love" and leads["family"] - leads["own"] >= 12:
        return [
            "Your meter leans towards your own choice, while these years have "
            f"more months for introductions. {reason} Somebody may be "
            "introduced to you, and the choice can still be very much yours.",
        ]
    if facts["lean"] == "arranged" and leads["own"] - leads["family"] >= 12:
        return [
            "Your meter leans towards family involvement, while these years "
            f"have more months for a search of your own. {reason} You may meet "
            "someone by yourself, and your family can still play a large part.",
        ]
    return []


def path_links_line(links: dict, words: str) -> str:
    """Takes the links of one line. Gives its planets with their points."""
    totals = []
    for planet, planet_links in links.items():
        total = link_total(planet_links)
        if total:
            totals.append((total, planet))
    totals.sort(key=lambda entry: -entry[0])
    texts = []
    for total, planet in totals[:4]:
        texts.append(f"{planet} {total:g}")
    return f"Link points for {words}: {', '.join(texts)}"


def soon_and_best(facts: dict, line: str) -> str:
    """Takes "own" or "family". Gives the best half-year of that line, and
    before it the better months of the coming year if it begins later."""
    best = facts["paths"][f"{line}_best"].dates
    months = line_months(facts, line)
    if not months or not is_next_year(facts, line):
        return best
    return f"{timing_words.months_text(months)}, and most of all {best}"


def paths_section(facts: dict) -> dict:
    """Gives the section with the two lines of months."""
    paths = facts["paths"]
    window_texts = []
    for window in paths["windows"]:
        window_texts.append(path_window_text(window))
    leads = paths["leads"]
    own_best = paths["own_best"]
    family_best = paths["family_best"]
    rows = []
    for row in paths["rows"]:
        rows.append([
            f"{row['start']} to {row['end']}",
            f"{row['lord']} in {row['maha']}",
            str(row["own"]), str(row["family"]), PATH_NAMES[row["leads"]],
        ])
    when = [
        f"Accept more invitations: {soon_and_best(facts, 'own')}.",
        f"Be open to introductions: {soon_and_best(facts, 'family')}.",
    ]
    found = [
        f"Best half-year for your own search: {own_best.dates}, with "
        f"{timing_words.number_text(own_best.average)} of 10 on average.",
        f"Best half-year for introductions: {family_best.dates}, with "
        f"{timing_words.number_text(family_best.average)} of 10 on average.",
    ]
    # The same dates for both are said once, in the found box.
    if own_best.dates == family_best.dates:
        if not is_next_year(facts, "own"):
            when = []
        found = [
            f"Both ways peak together: {own_best.dates}, with "
            f"{timing_words.number_text(own_best.average)} of 10 for your own "
            f"search and {timing_words.number_text(family_best.average)} for "
            "introductions on average.",
        ]
    found += year_lines(facts)
    table = None
    if rows:
        table = {
            "head": ["Dates", "Antardasha", "Own search", "Introductions",
                     "More support"],
            "rows": rows,
        }
    return section(
        "paths", "Romance months and introduction months",
        [
            "The windows above ask when a marriage as a whole has support. "
            "This part asks something else: which kind of beginning a month "
            "favours. So its dates can differ from those windows.",
            "Each month gets two numbers from 0 to 10. One follows the lords "
            "of your 5th and 11th houses, Venus and Mars, for a search of your "
            "own. The other follows the lords of your 2nd and 9th houses, "
            "Jupiter and Saturn, for introductions. Both sides have the same "
            "points. Comparing them in this way is our own modern method.",
            f"Of these {len(paths['own'])} months, your own search leads by a "
            f"point or more in {leads['own'] or 'none'}, introductions lead in "
            f"{leads['family'] or 'none'}, and the two are close in "
            f"{leads['both'] or 'none'}.",
            *path_and_meter(facts),
            "People meet before they marry. So we looked for the best "
            f"half-year of each line only up to {paths['search_end']}, which "
            f"covers the marriage windows of the chapter \"{WHEN}\" and at "
            "least two years.",
            "The months with more support than the rest are compared with the "
            f"coming year only, {talk_year(facts)}. They are your nearest "
            "chance and not always strong months, so nobody has to wait for "
            "a half-year that is still far away.",
            *window_texts,
        ],
        [
            path_links_line(paths["own_links"], "your own search"),
            path_links_line(paths["family_links"], "introductions"),
        ],
        table=table,
        rewrite=False, found=found, when=when,
        helps=[
            "A kind person met in a low month is still a kind person. Use the "
            "lines to plan your effort, not to judge a meeting.",
        ],
    )


# --- Fits best with ----------------------------------------------------------

def role_words(role: str) -> str:
    """Takes a role such as "7th lord" or "Venus". Gives it for a sentence."""
    if role == "Venus":
        return "the planet of affection"
    return f"your {role}"


def source_texts(sources: list[dict]) -> list[str]:
    """Takes the planets that point to one house. Gives the reasons.

    One planet can have two roles, such as Venus as your 7th lord. Then it
    gets one line with both roles and the sum of their points, so that the
    card does not name the same fact twice.
    """
    planets = []
    for source in sources:
        if source["planet"] not in planets:
            planets.append(source["planet"])
    texts = []
    for planet in planets:
        roles = []
        points = 0
        house = 0
        for source in sources:
            if source["planet"] == planet:
                roles.append(role_words(source["role"]))
                points += source["points"]
                house = source["house"]
        name = start_with_the(planet)
        if roles != ["the planet of affection"]:
            name = f"{name}, {join_words(roles)},"
        texts.append(
            f"{name} sits in your {ordinal(house)} house "
            f"({points_word(points)})"
        )
    return texts


def visit_dates(house: int, visit: dict) -> str:
    """Takes a house and Jupiter's visit to it. Gives a line for a card."""
    words = f"while Jupiter looks at your {ordinal(house)} house"
    if visit["inside"]:
        words = f"while Jupiter is in your {ordinal(house)} house"
    if visit["runs_now"]:
        return f"Now, until {visit['end']}, {words}"
    return f"{visit['start']} to {visit['end']}, {words}"


def setting_card(setting: dict, best_points: int) -> dict:
    """Takes a way to meet. Gives its card."""
    words = SETTINGS[setting["house"]]
    reasons = source_texts(setting["sources"])
    look = "steady"
    if setting["points"] == best_points:
        look = "good"
    dates = visit_dates(setting["house"], setting["jupiter"])
    return card(
        words.title, [words.means], tag=points_word(setting["points"]),
        look=look, planet=setting["sources"][0]["planet"],
        lists=[
            ("Why", reasons), ("Good dates", [dates]),
            ("What helps", [words.helps]),
        ],
    )


def top_settings(facts: dict) -> list[str]:
    """Gives the titles of the ways to meet that share the first place."""
    settings = facts["meeting"]["settings"]
    titles = []
    for setting in settings:
        if setting["points"] == settings[0]["points"]:
            title = SETTINGS[setting["house"]].title
            titles.append(title[0].lower() + title[1:])
    return titles


# The opening and the tip of the two sections of the chapter FITS, by the
# answer to "Are you seeing someone now?". Both sections are never rewritten.
MIRROR = (
    "You have already met someone, so read this chapter as a mirror: which "
    "of these places and kinds fit how you met, and the person you chose?"
)
SETTINGS_OPENINGS = {
    "": "Where may you meet somebody who fits you? If you have met someone "
        "already, read this as a mirror of how you met.",
    "single": "Where may you meet somebody who fits you?",
    "seeing": MIRROR,
    "known": MIRROR,
}
SETTINGS_HELPS = {
    "": "Begin with a place that you would enjoy even if you met nobody "
        "there.",
    "single": "Begin with a place that you would enjoy even if you met "
              "nobody there.",
    "seeing": "Choose one of these places for an ordinary outing of the two "
              "of you.",
    "known": "Choose one of these places for an ordinary outing of the two "
             "of you.",
}
PERSONS_HELPS = {
    "": "When you meet somebody new, or think of the person you are with, "
        "look for the small habit named on the card. Habits are harder to "
        "polish than words.",
    "single": "When you meet somebody new, look for the small habit named on "
              "the card. Habits are harder to polish than words.",
    "seeing": "Notice which of these habits you already see in the person "
              "you are with.",
    "known": "Notice which of these habits you already see in the person you "
             "are with.",
}


def settings_section(facts: dict) -> dict:
    """Gives the section on the ways and places of meeting."""
    settings = facts["meeting"]["settings"]
    titles = top_settings(facts)
    window_lines = []
    for window in facts["paths"]["windows"]:
        role = window["role"]
        window_lines.append(
            f"For meetings with marriage in mind, your {role['name'].lower()} "
            f"is {window['dates']}."
        )
    cards = []
    for setting in settings:
        cards.append(setting_card(setting, settings[0]["points"]))
    points = points_word(settings[0]["points"])
    most = sum(MEETING_POINTS.values())
    found = f"With {points} of {most}, this comes first: {titles[0]}."
    if len(titles) > 1:
        found = (
            f"Two ways of meeting share the first place with {points} each: "
            f"{join_words(titles)}."
        )
    paragraphs = [
        SETTINGS_OPENINGS.get(facts["status"], SETTINGS_OPENINGS[""]),
        "Four planets answer. The lord of the 7th house speaks for marriage, "
        "the lord of the 5th for romance, Venus for affection and the lord of "
        "the 11th for friends. Each points to the house in which it sits, and "
        "each house stands for certain places and occasions.",
    ]
    if len(settings) == 1:
        paragraphs.append(
            "In your chart all four sit in one house, so there is only one "
            "card. It carries more weight than usual."
        )
    paragraphs.append(
        "This says where you may meet, and your meter says who tends to take "
        "the lead. A good meeting can happen anywhere else too."
    )
    return section(
        "fits", "Ways and places of meeting", paragraphs,
        rewrite=False, cards=cards, found=[found],
        when=window_lines,
        helps=[SETTINGS_HELPS.get(facts["status"], SETTINGS_HELPS[""])],
        facts=[
            "Houses read as places and occasions: a modern reading of the "
            "house lords in Brihat Parashara Hora Shastra, chapter 24",
        ],
    )


def top_persons(facts: dict) -> list[dict]:
    """Gives the kinds of person with the most points, at most four.

    These are the first three, and a fourth one if it shares the third place.
    One point is too little to speak of a kind that suits you.
    """
    shown = []
    for row in facts["persons"]:
        if row["points"] < 2:
            continue
        if len(shown) < 3 or row["points"] == shown[2]["points"]:
            shown.append(row)
    return shown[:4]


def person_dates(facts: dict, planet: str) -> str:
    """Takes a planet. Gives the dates of its next period for a card."""
    period = facts["periods"][planet]
    if period is None:
        return "No dasha dates left"
    name = period_name(period, planet)
    if period["runs_now"]:
        return f"Now, until {period['end']}, in the {name}"
    return f"{period['start']} to {period['end']}, in the {name}"


def person_card(facts: dict, row: dict, look: str) -> dict:
    """Takes a kind of person with its points. Gives its card."""
    planet = row["planet"]
    words = PERSONS[planet]
    reasons = []
    for points, reason in row["reasons"]:
        reasons.append(
            f"{start_with_the(planet)} {reason} ({points_word(points)})"
        )
    return card(
        words.title, [words.means, words.notice],
        tag=points_word(row["points"]), look=look, planet=planet,
        lists=[
            ("Why", reasons),
            ("Good dates", [person_dates(facts, planet)]),
            ("Between you", [words.helps]),
        ],
    )


def persons_section(facts: dict) -> dict:
    """Gives the section on the kinds of person that suit the chart."""
    most = facts["persons"][0]["points"]
    first = []
    for row in facts["persons"]:
        if row["points"] == most:
            first.append(PERSONS[row["planet"]].title.lower())
    cards = []
    for row in top_persons(facts):
        look = "steady"
        if row["points"] == most:
            look = "good"
        cards.append(person_card(facts, row, look))
    found = (
        f"{capital_first(first[0])} comes first, with {points_word(most)}. "
        "The planet behind this kind is "
        f"{with_the(facts['persons'][0]['planet'])}."
    )
    if len(first) > 1:
        found = (
            f"{capital_first(join_words(first))} share the first place, with "
            f"{points_word(most)} each."
        )
    paragraphs = [
        "Each of the seven planets stands for a kind of person. They collect "
        "points when they rule, occupy or look at your 7th house, when they "
        "rule your 5th, and when your 7th lord or Venus sits in a sign that "
        "they rule. The 7th house of D9 counts too.",
        "Read this as character, not as a search filter. It says nothing about "
        "looks, age, origin or profession, and most people are a mix of two or "
        "three of these kinds.",
    ]
    if facts["status"] in ("seeing", "known"):
        paragraphs.append(
            "You have already chosen someone, so read these kinds as a "
            "mirror, never as a test of that person."
        )
    for node in NODES:
        if node in facts["houses"][7]["inside"]:
            paragraphs.append(NODE_IN_SEVENTH[node])
    return section(
        "fits-person", "Kinds of person who may suit you", paragraphs,
        rewrite=False, cards=cards, found=[found],
        helps=[PERSONS_HELPS.get(facts["status"], PERSONS_HELPS[""])],
    )


def picture_text(facts: dict) -> str:
    """Gives what the leading rules of both sides may look like together."""
    own = []
    for item in leading_rules(facts["love_rows"]):
        own.append(OWN_PICTURES[item["rule"]])
    family = []
    for item in leading_rules(facts["family_rows"]):
        family.append(FAMILY_PICTURES[item["rule"]])
    if not own:
        own = ["feel at ease when others make the first introduction"]
    if not family:
        family = ["the search may be left to you"]
    return (
        "The rules with the most points give this picture. You may "
        f"{', and '.join(own)}. On the family side, {', and '.join(family)}."
    )


def practice_section(facts: dict) -> dict:
    """Gives the section that puts the leading rules of both sides together."""
    paragraphs = [
        picture_text(facts),
        *PRACTICE_TEXTS[facts["lean"]],
        "If the meter surprises you, trust what you know about yourself. The "
        "chart shows a few old symbols. You know your own history, the people "
        "around you and what you can live with.",
        "You could use the result as a question: which of these points sound "
        "like you, and which do not? Your answer is worth more than the "
        "number. It is also a good thing to talk about with the person you "
        "want to marry.",
    ]
    return section("practice", "How this may look in real life", paragraphs)


USE_TEXTS = {
    "love": [
        "If you already have someone in mind, give the relationship time to "
        "show its everyday side. Talk early about money, work, family and "
        "where you want to live.",
        "Bring your family in before everything is decided. A calm talk, one "
        "elder who knows you well, and patience on both sides often do more "
        "than a long argument.",
        "If you have not met anyone yet, you could spend more time where you "
        "feel at ease and can be yourself. Choose things that you would also "
        "enjoy without meeting anyone.",
    ],
    "arranged": [
        "Tell your family clearly what matters to you, and what does not. The "
        "short list from \"Friends and wishes\" can be a good start for that "
        "talk.",
        "Whether someone is introduced to you or you bring someone home, ask "
        "for enough time. Meet more than once, talk without others in the "
        "room, and ask how the person handles stress, money and free time.",
        "You can always say no. A lean towards family involvement describes "
        "how you may meet. It gives nobody else the right to decide for you.",
    ],
    "both": [
        "Keep both doors open. Meet people in your own way, and let your "
        "family introduce someone too. Compare people, not methods.",
        "If you find someone yourself, bring your family in early. If your "
        "family finds someone, take the time to become friends first. Both "
        "ways then lead to the same place.",
        "If you and your family want different things, start with what you "
        "agree on, such as values, work or where to live. The method matters "
        "less than those.",
    ],
}


# One idea under "How to use this", by the answer to "Are you seeing someone
# now?". The paragraphs above it are the same for everybody, because an AI
# may rewrite them.
USE_HELPS = {
    "": "If you are single, write down three things that matter to you in a "
        "marriage. If you are with someone, talk through one practical "
        "question this month, such as where you would live.",
    "single": "Write down three things that matter to you in a marriage, and "
              "share them with one person who is looking with you.",
    "seeing": "Talk through one practical question with the person you are "
              "seeing this month, such as where you would live.",
    "known": "Talk through one practical question with the person you are "
             "seeing this month, such as where you would live.",
}


def use_section(facts: dict) -> dict:
    """Gives "How to use this": the same paragraphs for everybody, and one
    idea that fits the answer to "Are you seeing someone now?".
    """
    return section(
        "use", "How to use this", USE_TEXTS[facts["lean"]],
        helps=[USE_HELPS[facts["status"]]],
    )


def table_section(facts: dict) -> dict:
    """Gives all eleven rules with their points, and the total of each side.

    The reasons are in the sections of the two sides, so they are not repeated.
    """
    rows = []
    for side, total, items in (
        ("Own choice", facts["love"], facts["love_rows"]),
        ("Family", facts["family"], facts["family_rows"]),
    ):
        for item in items:
            rows.append([
                item["rule"], side, f"{item['points']} of {item['worth']}",
            ])
        rows.append(["Total", side, f"{total} of {most_possible(items)}"])
    return section(
        "scores", "Every rule we checked",
        ["All eleven rules, also those that your chart does not meet. A rule "
         "gives all of its points or none, and a rule that is not met takes "
         "nothing away."],
        table={"head": ["Rule", "Side", "Points"], "rows": rows},
        rewrite=False,
    )


def method_section() -> dict:
    """Gives the section about the method and its limits. No AI touches it."""
    meeting = []
    for role, points in MEETING_POINTS.items():
        meeting.append(f"{role} {points}")
    return section(
        "method", "A modern method, and its limits",
        [
            "The old books were written when most marriages were settled by "
            "families, so no classical verse compares a love marriage with an "
            "arranged one. The books do say what each house and planet stands "
            "for. Present-day astrology has built rules from that, and this "
            "report uses them.",
            "The 2nd house as family is in Brihat Parashara Hora Shastra 11.3. "
            "The 9th house as teacher and father, and the 11th as gain and "
            "fulfilment, are in Phaladeepika 1.14 and 1.15. Reading them as "
            "elders and wishes is modern.",
            "Venus as the planet of marriage is in Phaladeepika 15.16. Verse "
            "18.3 is about Venus and Mars sitting together. Reading that as "
            "attraction, and counting aspects and exchanged signs too, is "
            "modern. So is the idea that Rahu points to an unusual match.",
            "Two planets are \"related\" when they share a sign, sit in each "
            "other's signs or aspect each other. Two lords are \"linked\" when "
            "they are related, when both are the same planet, or when one sits "
            "in the house of the other.",
            "Jupiter or Saturn is \"tied\" to the 7th house when it rules, "
            "aspects or sits in that house, or is related to its lord. Rahu "
            "counts when it sits in the 5th or 7th house, or shares a sign "
            "with Venus or the 7th lord. Mars \"touches\" the 5th or 7th house "
            "when it sits in it or aspects it.",
            f"The meter is (own choice points + {EVEN_START}) divided by (all "
            f"points + {2 * EVEN_START}). {BOTH_FROM}% to {BOTH_TO}% counts as "
            f"both, and {CLEAR_FROM}% or more for one side as clear. We tested "
            "the rules on 1,500 random charts, so that neither side wins by "
            "design.",
            "The weight of each rule is our own choice, and nobody has shown "
            "that such scores predict how people marry. Please read the result "
            "as a way to think about the question.",
            "The marriage windows follow the same rules as our report on "
            "marriage timing. The two lines of months, for your own search and "
            "for introductions, are modern.",
            "In each line, the two house lords have "
            "4 and 2 points, and the two planets named for it have 3 and 1. "
            "Planets that touch the first of the two houses, or its lord, get "
            "points too. Jupiter and Saturn in the sky add to a month or take "
            f"from it. From a difference of {PATH_GAP} point on, one line "
            "leads.",
            "The bridges are modern too, and use the same meaning of "
            "\"linked\" as the meter. How you and your family hear each other "
            "comes from the lords of the 1st and 2nd houses. Their friendship "
            "by nature and by place is in Brihat Parashara Hora Shastra "
            "3.55-58. Reading it as a talk at home is modern.",
            f"Points for the ways of meeting: {', '.join(meeting)}.",
            "Points for the kinds of person: "
            f"{PERSON_RULES_SEVENTH} for ruling the 7th "
            f"house, {PERSON_IN_SEVENTH} for sitting in it, {PERSON_HOST} for "
            "ruling the sign in which the 7th lord sits, "
            f"{PERSON_RULES_FIFTH} for ruling the 5th house, {PERSON_D9} for "
            "ruling the 7th house of D9, "
            f"{PERSON_VENUS_HOST} for ruling the sign in which Venus sits and "
            f"{PERSON_ASPECT} for an aspect to the 7th house.",
            "These weights are ours. The houses as places of meeting and the "
            "planets as kinds of person are modern readings of old meanings.",
            "Whom to tell first at home is our own modern reading: an elder "
            "when the lord of the 9th house is strong, or of medium strength "
            "and linked with the 7th lord; otherwise a parent when the lord "
            "of the 2nd house sees the lord of the lagna as a friend, and an "
            "ally of your own age when it does not.",
            "What a family listens to follows the sign on the 2nd house, and "
            "the sentence about your marriage follows the house of the 7th "
            "lord. Both are modern readings too.",
            "Phaladeepika 15.15 and 15.16 name the Moon for the mind, Mars for "
            "courage, Jupiter for knowledge and Venus for love and marriage. "
            "The old books give learning, not romance, to the 5th house, so "
            "romance there is a modern reading.",
        ],
        rewrite=False,
    )


# The leading rule of a side in plain words, for the key points. Each one
# goes on after "Main reason for your own choice: ".
PLAIN_REASONS = {
    "5th lord linked with the 7th lord":
        "your planets of romance and marriage are linked, so love may lead "
        "to marriage",
    "Venus in the 5th, 7th or 11th house":
        "{reason}, so affection plays a visible part",
    "Rahu tied to the 5th, the 7th, Venus or the 7th lord":
        "{reason}, often pointing to someone from another circle",
    "Venus and Mars related":
        "Venus and Mars are related, so attraction may be quick and open",
    "11th lord linked with the 5th or 7th lord":
        "your house of friends is linked with romance or marriage",
    "Mars touches the 5th or 7th house":
        "Mars touches your house of romance or marriage, so you may move "
        "first",
    "7th lord linked with the 2nd lord":
        "your marriage lord is linked with your house of family",
    "7th lord linked with the 9th lord":
        "your marriage lord is linked with your house of elders",
    "Jupiter tied to the 7th house or its lord":
        "Jupiter, the planet of good advice, is tied to your marriage house",
    "Saturn tied to the 7th house or its lord":
        "Saturn, the planet of patience, is tied to your marriage house",
    "5th and 7th lords not linked":
        "romance and marriage are read separately, which leaves room for an "
        "introduction",
}
# Whom to tell first, in a few words for the key points.
WHO_SHORT = {
    "elder": "an elder you respect", "parent": "a relative who listens well",
    "ally": "an ally of your own age",
}


def plain_reason(item: dict) -> str:
    """Takes a met rule. Gives it in plain words for a key point: "Rahu sits
    with Venus, often pointing to someone from another circle".
    """
    reason = item["reason"]
    # "Rahu shares a sign with your 7th lord, Mars" reads "Rahu sits with
    # your 7th lord"; the name of the lord is in the chapter.
    reason = re.sub(r"^Rahu shares a sign with your 7th lord, \w+$",
                    "Rahu sits with your 7th lord", reason)
    reason = reason.replace("Rahu shares a sign with Venus",
                            "Rahu sits with Venus")
    return PLAIN_REASONS[item["rule"]].format(reason=reason)


def leading_point(rows: list[dict], side: str) -> str:
    """Takes the rows of one side and its name. Gives a key point, or ""."""
    leading = leading_rules(rows)
    if not leading:
        return ""
    if len(leading) > 1:
        first = f"the {SHORT_RULES[leading[0]['rule']]}"
        second = f"the {SHORT_RULES[leading[1]['rule']]}"
        return (
            f"Two reasons for {side} share first place: {first} and {second}."
        )
    word = "Main"
    if len(met_rules(rows)) == 1:
        word = "Only"
    return f"{word} reason for {side}: {plain_reason(leading[0])}."


def timing_dates(facts: dict) -> str:
    """Gives the dates of the timing key point: the span in which support
    stays close to its highest, or else the strongest stretch, as in
    "July to December 2030".
    """
    timing = facts["book"]["timing"]
    if timing_words.span_is_wider(timing):
        low, high = timing_words.span_places(timing)
        return timing_words.from_to(
            timing.months[low].month, timing.months[high].month
        )
    return timing_words.from_to(timing.best.start, timing.best.end)


def timing_point(facts: dict) -> str:
    """Gives the key point about marriage timing, in the words of
    timing_words.py: the span near the top, or the strongest stretch with
    the age at its start.
    """
    book = facts["book"]
    timing = book["timing"]
    dates = timing_dates(facts)
    if timing_words.span_is_wider(timing):
        return f"Support for marriage stays close to its highest from {dates}."
    age = timing_words.age_text(book, timing.best.start)
    if age:
        age = f", from {age}"
    return f"Your strongest stretch for marriage runs from {dates}{age}."


def key_points(facts: dict) -> list[str]:
    """Takes the facts. Gives the report in four to six short lines.

    The lean, its reasons, the timing, a new mahadasha and the family plan
    come first. Lines about romance fill up to six.
    """
    percent = facts["percent"]
    other = 100 - percent
    first = {
        "love": f"Your own choice is ahead with {percent}%, and family "
                f"involvement has {other}%",
        "arranged": f"Family involvement is ahead with {other}%, and your own "
                    f"choice has {percent}%",
        "both": f"Neither way has a real lead: {percent}% own choice, "
                f"{other}% family involvement",
    }[facts["lean"]]
    if facts["says_little"]:
        total = points_word(facts["love"] + facts["family"])
        first += f", but this rests on only {total} in all"
    points = [f"{first}."]

    for side, rows in (
        ("your own choice", facts["love_rows"]),
        ("family involvement", facts["family_rows"]),
    ):
        line = leading_point(rows, side)
        if line:
            points.append(line)

    book = facts["book"]
    points.append(timing_point(facts))
    points.extend(sooner_lines(facts))
    points.extend(timing_words.maha_change_points(book))
    points.append(
        "Whom to tell first at home: "
        f"{WHO_SHORT[facts['who_first']['kind']]}; the section "
        f"\"{PLAN_HEADING}\" has the steps."
    )

    more = []
    # When the nearest good stretch is the time near the top, the timing
    # point has said it already.
    if not (timing_words.strongest_is_soon(book["timing"], book["today"])
            or timing_words.nearest_is_the_top(book["timing"],
                                               book["today"])):
        more.append(timing_words.next_year_line(
            book["timing"], book["today"], book, book["topic"].names,
            short=True,
        ))
    romance_house = facts["houses"][5]["lord_house"]
    friends_house = facts["houses"][11]["lord_house"]
    more.append(
        f"For romance, your chart points to {ROMANCE_BY_HOUSE[romance_house]}."
    )
    venus = facts["venus"]["sign_index"]
    # Some texts go on after ", and you". The first part is enough here.
    style = VENUS_STYLE[venus].split(", and you")[0]
    more.append(
        f"With Venus in {SIGNS[venus]}, affection tends to show {style}."
    )
    # With both lords in one house, the second line would repeat the first.
    if friends_house != romance_house:
        more.append(
            "A useful introduction may come from "
            f"{CONTACTS_BY_HOUSE[friends_house]}."
        )
    for line in more:
        if len(points) < 6:
            points.append(line)
    return points[:6]


def focus_planets(facts: dict) -> list[dict]:
    """Takes the facts. Gives the planets to mark in the birth chart."""
    candidates = [
        (facts["houses"][5]["lord"], "rules your 5th house of romance"),
        (facts["houses"][7]["lord"], "rules your 7th house of marriage"),
        ("Venus", "is the planet of affection"),
    ]
    for name in facts["houses"][7]["inside"]:
        candidates.append((name, "sits in your 7th house"))
    candidates.append(
        (facts["houses"][2]["lord"], "rules your 2nd house of family")
    )
    return pick_focus(candidates)


# --- Drawings ----------------------------------------------------------------

# Your own choice is dark and the family side is marigold in all drawings.
SIDE_LOOKS = {"own": "ink", "family": "marigold", "both": "field"}


def rules_scene(facts: dict) -> dict:
    """Draws the points of each rule that is met.

    The sides are as on the meter: own choice to the right, family to the left.
    """
    sides = []
    for direction, look, items in (
        (1, "ink", facts["love_rows"]), (-1, "marigold", facts["family_rows"]),
    ):
        for item in met_rules(items):
            sides.append((direction, look, item))
    middle = 160
    wide = 35  # one point
    tall = 42
    top = 30
    scene = Scene(top + len(sides) * tall + 4)
    scene.words(LEFT, 15, f"Family: {points_word(facts['family'])}", 14,
                bold=True, side="start")
    scene.words(LEFT + ROOM, 15, f"Own choice: {points_word(facts['love'])}",
                14, bold=True, side="end")
    texts = []
    for number, (direction, look, item) in enumerate(sides):
        y = top + number * tall
        name = capital_first(SHORT_RULES[item["rule"]])
        points = item["points"]
        length = points * wide
        scene.words(middle, y + 14, name)
        scene.line(LEFT, y + 28, LEFT + ROOM, y + 28, "line-soft", 1)
        x = middle
        if direction < 0:
            x = middle - length
        scene.box(x, y + 21, length, 14, look, 3, "stretch", number)
        for part in range(1, points):
            x = middle + direction * part * wide
            scene.line(x, y + 21, x, y + 35, "line-light", 1.5)
        scene.line(middle, y + 19, middle, y + 37, "line-ink", 2)
        side = "own choice"
        if direction < 0:
            side = "family involvement"
        texts.append(f"{name}: {points_word(points)} for {side}")
    return scene.finish(
        "answer", "What moves your meter",
        "The rules that your chart meets. A bar to the right speaks for your "
        "own choice, a bar to the left for family involvement. Each piece of a "
        "bar is one point.",
        f"{'. '.join(texts)}.",
        legend=[
            (SIDE_LOOKS["own"], "Own choice"),
            (SIDE_LOOKS["family"], "Family involvement"),
        ],
    )


def ties_scene(facts: dict) -> dict:
    """Draws the planets of love in a circle, with a line for each tie."""
    roles = facts["ties"]["roles"]
    names = list(roles)
    x, y = 160, 180
    radius = 100
    turn = 0
    if len(names) == 4:
        # Two planets stand on top instead of one, and they stand lower.
        turn = 45
        y = 152
    places = {}
    lowest = 0
    for number, name in enumerate(names):
        places[name] = point_at(x, y, radius, turn + number * 360 / len(names))
        lowest = max(lowest, places[name][1])
    scene = Scene(round(lowest) + 76)
    scene.circle(x, y, radius, "line-soft", 1)
    texts = []
    for number, pair in enumerate(facts["ties"]["pairs"]):
        first = places[pair["first"]]
        second = places[pair["second"]]
        scene.line(*first, *second, "line-marigold", 4, "trace", number + 2)
        texts.append(
            f"{start_with_the(pair['first'])} and {with_the(pair['second'])} "
            f"{pair['how']}"
        )
    for number, name in enumerate(names):
        place_x, place_y = places[name]
        scene.circle(place_x, place_y, 26, "white")
        scene.planet(name, place_x, place_y, 42, "pop", number)
        lines = roles[name]
        # The label stands outside the circle, so no line runs through it.
        base = place_y + 40
        if place_y < y:
            base = place_y - 32 - 15 * len(lines)
        scene.words(place_x, base, name, 14, bold=True)
        for place, words in enumerate(lines, start=1):
            scene.words(place_x, base + 15 * place, words, look="muted")
    if not texts:
        texts.append("None of these planets is related to another one")
    return scene.finish(
        "ties", "Which sides of you act together",
        "A line joins two planets that share a sign, sit in each other's signs "
        "or look at each other.",
        f"{'. '.join(texts)}.",
    )


def paths_scene(facts: dict) -> dict:
    """Draws both lines of months: own search up, introductions down."""
    paths = facts["paths"]
    count = len(paths["own"])
    wide = ROOM / count
    most = 76  # the height of ten points
    floor = 118
    scene = Scene(264)
    scene.words(LEFT, 14, "Your own search", 14, bold=True, side="start")
    # The first name stands above and the second below, so they never meet.
    heights = (floor - most - 8, floor + most + 17)
    for window, label in zip(paths["windows"], heights):
        stretch = window["role"]["stretch"]
        words = window["role"]["label"]
        x = LEFT + stretch.first * wide
        scene.box(x, floor - most - 4, stretch.length * wide, 2 * most + 8,
                  "pale", 3, "fade", 3)
        middle = min(max(x + stretch.length * wide / 2, 36), 284)
        scene.words(middle, label, words, bold=True, move="fade", step=3)
    for place in range(count):
        own = paths["own"][place].score
        family = paths["family"][place].score
        leads = leading_path(own, family)
        own_look = "field"
        family_look = "field"
        if leads == "own":
            own_look = SIDE_LOOKS["own"]
        if leads == "family":
            family_look = SIDE_LOOKS["family"]
        x = LEFT + place * wide + 0.4
        step = step_for(place, count)
        own_tall = own * most / 10
        scene.box(x, floor - own_tall, wide - 0.8, own_tall, own_look, 0,
                  "rise", step)
        scene.box(x, floor, wide - 0.8, family * most / 10, family_look, 0,
                  "fade", step)
    scene.line(LEFT, floor, LEFT + ROOM, floor, "line-ink", 1.5)
    years = floor + most + 34
    for place, item in enumerate(paths["own"]):
        if item.month.month != 1:
            continue
        x = LEFT + place * wide
        scene.line(x, years - 13, x, years, "line-soft", 1)
        if count - place >= 10:
            scene.words(x + 3, years, str(item.month.year), look="muted",
                        side="start")
    scene.line(LEFT, 24, LEFT, years, "line-red", 2, "trace")
    scene.words(LEFT, years + 26, "Introductions", 14, bold=True, side="start")
    leads = paths["leads"]
    verb = "are"
    if leads["both"] == 1:
        verb = "is"
    window_words = "Your strongest stretch for marriage"
    if len(paths["windows"]) > 1:
        window_words = "Your marriage windows"
    return scene.finish(
        "paths", "Two ways, month by month",
        "Bars upwards: your own search. Bars downwards: introductions. A side "
        "is filled in its colour when it leads by a point or more, and grey "
        "otherwise.",
        f"Your own search leads in {months_text(leads['own'])}, introductions "
        f"in {leads['family']}, and {months_text(leads['both'])} {verb} "
        "close. Best "
        f"half-year for your own search: {paths['own_best'].dates}. Best "
        f"half-year for introductions: {paths['family_best'].dates}.",
        legend=[
            (SIDE_LOOKS["own"], "Your own search leads"),
            (SIDE_LOOKS["family"], "Introductions lead"),
            (SIDE_LOOKS["both"], "Neither leads by a point"),
            ("pale", window_words),
            ("line-red", "Today"),
        ],
    )


def rope_height(top: float, x: float) -> float:
    """Takes the top of a bridge and a place on it. Gives y of its rope."""
    share = (x - LEFT) / ROOM
    return top + 30 + 64 * share * (1 - share)


def draw_bridge(
    scene: Scene, top: float, title: str, ends: tuple[str, str],
    rows: list[dict],
) -> None:
    """Draws one mixed way: four planks, filled where the chart has the
    link and dotted, with the words "not in your chart", where it has not.
    """
    scene.words(LEFT, top + 15, title, 15, bold=True, side="start")
    deck = top + 74
    # The rope hangs between two posts and carries each plank.
    rope = []
    for number in range(21):
        x = LEFT + number * ROOM / 20
        rope.append((x, rope_height(top, x)))
    scene.path(rope, "line-soft", 2)
    for number in range(len(rows)):
        x = LEFT + 42 + number * 72
        scene.line(x, rope_height(top, x), x, deck, "line-soft", 1.5)
    for x in (LEFT, LEFT + ROOM):
        scene.line(x, top + 28, x, deck + 46, "line-ink", 4)
    for number, item in enumerate(rows):
        x = LEFT + 8 + number * 72
        if not item["reason"]:
            # A missing link is a dotted outline that says so, so that the
            # bridge does not look broken.
            corners = [(x, deck), (x + 68, deck), (x + 68, deck + 34),
                       (x, deck + 34)]
            scene.path(corners, "line-dots", 1.5, True, "fade", number)
            scene.words(x + 34, deck + 15, "not in", look="muted")
            scene.words(x + 34, deck + 29, "your chart", look="muted")
        else:
            scene.box(x, deck, 68, 34, "marigold", 4, "fade", number)
        if item["reason"]:
            for place, name in enumerate(item["planets"]):
                shift = 0
                if len(item["planets"]) == 2:
                    shift = -16 + 32 * place
                scene.planet(name, x + 34 + shift, deck + 17, 28, "pop",
                             number + 2)
        # Under a found plank, the short names of its planets: "1: Ju Ve".
        label = str(number + 1)
        if item["reason"]:
            short = [SHORT_PLANETS[name] for name in item["planets"]]
            label = f"{label}: {' '.join(short)}"
        scene.words(x + 34, deck + 50, label, look="muted")
    scene.words(LEFT, deck + 68, ends[0], side="start")
    scene.words(LEFT + ROOM, deck + 68, ends[1], side="end")


def bridges_scene(facts: dict) -> dict:
    """Draws both mixed ways as bridges."""
    scene = Scene(306)
    to_family = facts["bridges"]["to_family"]
    to_love = facts["bridges"]["to_love"]
    draw_bridge(scene, 0, "A love match, welcomed",
                ("Your choice", "Your family"), to_family)
    draw_bridge(scene, 158, "An introduction that becomes love",
                ("Introduction", "Love"), to_love)
    names = []
    for item in to_family + to_love:
        if item["reason"]:
            names.append(item["bridge"].name)
    found = "None of the eight links is in your chart."
    if names:
        found = f"In your chart: {', '.join(names)}."
    return scene.finish(
        "mix", "Your bridges between the two ways",
        "Each plank is one of the four links of a way, numbered as in the "
        "table. A filled plank shows the planets that make the link, with "
        "their short names under it (Ju is Jupiter, Ve is Venus).",
        found,
        legend=[
            ("marigold", "A link in your chart"),
            ("line-dots", "Not in your chart"),
        ],
    )


def meeting_scene(facts: dict) -> dict:
    """Draws how four planets point to houses, the places of meeting."""
    sources = facts["meeting"]["sources"]
    settings = facts["meeting"]["settings"]
    tall = 62
    height = len(sources) * tall + 4
    scene = Scene(height)
    heights = {}
    for number, setting in enumerate(settings):
        heights[setting["house"]] = height * (number + 0.5) / len(settings)
    texts = []
    for number, source in enumerate(sources):
        y = number * tall + tall / 2
        scene.line(112, y, 196, heights[source["house"]], "line-marigold",
                   source["points"] * 1.6, "trace", number)
        scene.planet(source["planet"], 28, y, 36, "pop", number)
        role = source["role"]
        if role == "Venus":
            role = "affection"
        scene.words(50, y - 2, source["planet"], 14, bold=True, side="start")
        scene.words(50, y + 14, role, look="muted", side="start")
    for number, setting in enumerate(settings):
        y = heights[setting["house"]]
        words = SETTINGS[setting["house"]]
        scene.circle(196, y, 13 + setting["points"] * 0.8, "ink", 1, "pop",
                     number + 4)
        scene.words(196, y + 5, str(setting["house"]), 14, "light", True)
        scene.words(224, y - 3, words.short[0], side="start")
        scene.words(224, y + 13, words.short[1], side="start")
        texts.append(
            f"{ordinal(setting['house'])} house, {words.title}: "
            f"{points_word(setting['points'])}"
        )
    return scene.finish(
        "fits", "Who points where",
        "Each planet points to the house it sits in. A thicker line has more "
        "points, and a larger circle collects more of them.",
        f"{'. '.join(texts)}.",
    )


def persons_scene(facts: dict) -> dict:
    """Draws the points of all seven kinds of person."""
    most = facts["persons"][0]["points"]
    shown = len(top_persons(facts))
    rows = []
    for number, row in enumerate(facts["persons"]):
        look = "field"
        if row["points"] == most:
            look = "marigold"
        elif number < shown:
            look = "ink"
        text = "no points"
        if row["points"]:
            text = points_word(row["points"])
        rows.append({
            "name": PERSONS[row["planet"]].title, "value": row["points"],
            "text": text, "look": look, "planet": row["planet"],
        })
    return bars_scene(
        "fits-person", "All seven kinds, compared",
        "The longest bar has the most ties with your houses of marriage and "
        "romance.", rows, most,
    )


# --- The month cards and the talk at home ------------------------------------

# Added to the tag of a month card that lies in the nearest months for a talk
# at home (talk_months).
TALK_TAG = "more support for a talk at home"
# Said in the overview of the year when some cards carry TALK_TAG.
TALK_CARDS_NOTE = (
    f"Cards marked \"{TALK_TAG}\" follow the family line of \"{PLAN_HEADING}\""
    ", not the marriage score, so a quieter card can still be one of them."
)
# Ends the first sentence of such a card in a quieter month, for a reader
# who is seeing someone.
TALK_LEAD = "but one of your months with more support for a talk at home."


def talk_card(card_item: dict, facts: dict, place: int) -> None:
    """Takes a month card in the nearest months for a talk at home, the facts
    and its place among such cards (0 for the first). Changes the card in
    place.

    The tag says that the month is quieter or stronger for marriage, with
    more support for a talk at home. For a reader who is seeing someone, a
    quieter month no longer says "prepare this theme rather than launch it",
    and in the first two such months the first "Try this" line is about the
    talk at home (TALK_TRY). Later months keep their own lines, so that ten
    cards do not repeat one tip.
    """
    names = facts["book"]["topic"].names
    tag = card_item["tag"]
    for word in names.bands.values():
        if tag.startswith(word):
            tag = f"{word} for marriage{tag[len(word):]}"
            break
    card_item["tag"] = f"{tag}, {TALK_TAG}"
    status = facts["status"]
    if status not in TALK_TRY:
        return
    quiet_tail = names.month_leads["quieter"].split("{dasha}")[1]
    lead = card_item["paragraphs"][0]
    if tag.startswith(names.bands["quieter"]):
        # One sentence with the month in it, so that ten cards do not repeat
        # one sentence word for word. A month that goes on like the one
        # before has no quiet_tail (timing_words.month_lead).
        head = lead.removesuffix(quiet_tail).removesuffix(".")
        head = head.replace(" months", " months for marriage", 1)
        card_item["paragraphs"][0] = f"{head}, {TALK_LEAD}"
    if place >= len(TALK_TRY[status]):
        return
    line = TALK_TRY[status][place]
    for named_list in card_item["lists"]:
        if named_list["name"] == "Try this":
            named_list["items"] = [line, *named_list["items"][1:]]


def talk_cards(facts: dict, sections: list[dict]) -> None:
    """Takes the facts and all sections. Marks the month cards that lie in
    the nearest months for a talk at home, so that the cards and the family
    plan name the same months, and adds TALK_CARDS_NOTE to the overview.

    A card outside those months never tells the reader to speak at home.
    The short dasha periods under "Dates that matter" are named without the
    Sanskrit word, as in the rest of this report. The cards are never sent
    to an AI service.
    """
    months = []
    for month in talk_months(facts):
        months.append(str(month))
    for item in sections:
        if item["id"] == "year" and months:
            item["when"].append(TALK_CARDS_NOTE)
        if item["id"] != "year-months":
            continue
        place = 0
        for card_item in item["cards"]:
            for named_list in card_item["lists"]:
                if named_list["name"] == "Dates that matter":
                    named_list["items"] = [
                        line.replace(" (pratyantardasha)", "")
                        for line in named_list["items"]
                    ]
            if card_item["title"] in months:
                talk_card(card_item, facts, place)
                place += 1


# --- Your summary -------------------------------------------------------------

def summary_section(facts: dict) -> dict:
    """Gives "Your summary": one page to come back to, with the lean, its
    reasons, whom to tell first, the nearest months for a talk at home, the
    marriage timing and three steps. No AI rewrites it.
    """
    percent = facts["percent"]
    other = 100 - percent
    lean = {
        "love": f"Your chart leans towards your own choice: {percent}% "
                f"against {other}% for family involvement.",
        "arranged": f"Your chart leans towards family involvement: {other}% "
                    f"against {percent}% for your own choice.",
        "both": f"Your chart stands in the middle: {percent}% for your own "
                f"choice and {other}% for family involvement.",
    }[facts["lean"]]
    # Worded apart from the key points, which never repeat a paragraph.
    reasons = []
    for side, rows in (
        ("your own choice", facts["love_rows"]),
        ("family involvement", facts["family_rows"]),
    ):
        leading = leading_rules(rows)
        if len(leading) == 1:
            reasons.append(
                f"Behind {side}: {plain_reason(leading[0])}."
            )
        if len(leading) > 1:
            reasons.append(
                f"Behind {side}, two rules share first place: the "
                f"{SHORT_RULES[leading[0]['rule']]} and the "
                f"{SHORT_RULES[leading[1]['rule']]}."
            )
    if not reasons:
        reasons.append("No rule stands out on either side.")
    months = talk_months(facts)
    talk = (
        "Talk at home: the family line is even in the coming year, so choose "
        "a calm week that suits everyone."
    )
    if months:
        talk = (
            "Talk at home: in the coming year, "
            f"{timing_words.months_text(months)} "
            f"{'has' if len(months) == 1 else 'have'} the most support."
        )
    level = talk_level_line(facts)
    if level:
        talk = f"{talk} {level}"
    steps = [
        answer_helps(facts),
        "Write down the two or three worries your family may have, and one "
        "honest answer to each.",
        USE_HELPS[facts["status"]],
    ]
    numbered = []
    for number, step in enumerate(steps, start=1):
        numbered.append(f"Step {number}: {step}")
    return section(
        "summary", "Your summary",
        [
            "This page holds the main points of your report in one place, to "
            "come back to. The boxes give the dates and three steps.",
            lean,
            " ".join(reasons),
            f"Whom to tell first: {who_first_words(facts)}.",
            "All of this is a tendency, not a verdict. The decision belongs "
            "to you and your partner.",
        ],
        [
            f"Points: {facts['love']} for your own choice, {facts['family']} "
            f"for family involvement, {EVEN_START} added to each side",
            family_line_fact(facts),
        ],
        rewrite=False,
        found=[f"Your meter: {percent}% own choice, {other}% family "
               "involvement."],
        when=[
            talk, summary_timing(facts),
            *timing_words.maha_change_points(facts["book"]),
        ],
        helps=numbered,
    )


def side_sections(facts: dict) -> list[dict]:
    """Gives the two sections with the rules of each side."""
    return [
        side_section(
            "own_choice",
            f"What speaks for your own choice: {points_word(facts['love'])}",
            "These rules look at romance (5th house), friends and wishes "
            "(11th house), and at Venus, Mars and Rahu. The lord of a house is "
            "the planet that rules its sign. To aspect a house means to look "
            "at it from a fixed distance.",
            facts["love_rows"],
        ),
        side_section(
            "family",
            "What speaks for family involvement: "
            f"{points_word(facts['family'])}",
            "These rules look at the family (2nd house), elders and tradition "
            "(9th house), and at Jupiter and Saturn.",
            facts["family_rows"],
        ),
    ]


def optional(item: dict | None) -> list[dict]:
    """Takes a section or None. Gives a list with the section, or empty."""
    if item is None:
        return []
    return [item]


def build_text(facts: dict) -> dict:
    """Takes the facts. Gives the texts and drawings of the report."""
    percent = facts["percent"]
    small = "Your chart leans towards"
    if facts["lean"] == "both":
        small = "Your chart is open to"
    big = {
        "love": "Your own choice",
        "arranged": "Family involvement",
        "both": "Both ways",
    }[facts["lean"]]
    note = "A tendency, not a verdict"
    if facts["says_little"]:
        note = "A tendency, not a verdict. Your chart says little about this"

    shared, drawings = shared_chapters(facts["book"], HOW_MARRIAGE)
    drawings += [
        rules_scene(facts), ties_scene(facts), bridges_scene(facts),
        paths_scene(facts), meeting_scene(facts), persons_scene(facts),
    ]
    sections = [
        *chapter("Your answer", [
            answer_section(facts), *optional(together_section(facts)),
            *side_sections(facts), firm_section(facts),
        ]),
        *shared["foundations"],
        *chapter("How you love and choose", [
            ties_section(facts), love_life_section(facts),
            *love_planet_sections(facts),
        ]),
        *chapter(FAMILY_CHAPTER, [
            family_section(facts), talk_section(facts),
            family_plan_section(facts), friends_section(facts),
            marriage_section(facts), bond_section(facts),
        ]),
        *chapter(MIX_CHAPTER, [
            mix_section(facts), *bridge_sections(facts),
            practice_section(facts),
            use_section(facts),
        ]),
        # The two lines of months stand right after the marriage windows.
        shared["when"][0], *chapter(WHEN, [paths_section(facts)]),
        *shared["when"][1:],
        *chapter(FITS, [settings_section(facts), persons_section(facts)]),
        *shared["planets"], *shared["houses"], *shared["year"],
        *shared["questions"],
        *remedies_chapter("love", facts["book"]),
        *chapter("Your summary", [summary_section(facts)]),
        *chapter("How we worked this out", [
            table_section(facts), method_section(),
        ]),
    ]
    talk_cards(facts, sections)
    return {
        "highlight": {"small": small, "big": big, "note": note},
        "key_points": key_points(facts),
        "focus": focus_planets(facts),
        "more_graphics": drawings,
        "graphic": {
            "kind": "scale",
            "left": {"name": "Family involvement", "percent": 100 - percent,
                     "points": points_word(facts["family"])},
            "right": {"name": "Own choice", "percent": percent,
                      "points": points_word(facts["love"])},
            "middle_from": BOTH_FROM, "middle_to": BOTH_TO,
            "middle_name": "both",
        },
        "sections": sections,
    }


REPORT = ReportType(
    id="love",
    icon="heart",
    title="Love or Arranged Marriage Report",
    subtitle="Which way your chart leans, love or arranged, and the months "
             "that favour each way",
    group="Love & Marriage",
    promise="Which way your chart leans, why, and how both ways could mix.",
    details="A meter with every rule behind it, the planets of love in your "
            "chart, months for your own search and for introductions, and the "
            "ways of meeting that suit you. A tendency, never a verdict.",
    calculated="the points of both sides, the place on the meter, the months "
               "for both ways, the bridges, the ways of meeting, the kinds of "
               "person, and the planets, houses and dasha periods behind them",
    calculate=calculate,
    build_text=build_text,
    # The optional order question "Are you seeing someone now?". It only
    # chooses fixed wording that no AI rewrites (see status_of).
    asks=("status",),
    full_price=SHORT_PRICE,
    method_label=METHOD_LABEL,
    method_note=METHOD_NOTE,
    charts=("d1", "d9"),
    # The median of 30 random charts (70 for the sample), measured on
    # 10 December 2026 after the summary page was added.
    pages=54,  # the median of 9 random charts; the sample has 55
    graphics=17,
    inside=(
        "Your place between love and arranged",
        "All eleven rules, with your points",
        "Whom to tell first, and a family plan",
        "Romance and introduction months, with dates",
        "How both ways could mix, and where to meet",
    ),
)
