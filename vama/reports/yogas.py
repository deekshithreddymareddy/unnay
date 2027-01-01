"""Paid report: the yogas of a chart, ranked by their power, and their dates.

The yogas, their conditions and the power points are in vama/yogas.py. The dates
on which they wake up, what is nearly complete and the score of the months are
in yoga_facts.py. The word tables are in yoga_words.py and topics/yogas.py. This
file turns all of it into text.

A chart can have no yoga at all or more than fifteen. Two rules keep both
readable. "told" remembers what was explained further up, so that nothing is
explained twice. And the fewer yogas there are, the more the report says about
what is nearly complete, the planets and the houses.
"""

import re
from datetime import datetime, timedelta

from ..ashtakavarga import AVERAGE_FROM, calculate_ashtakavarga
from ..ashtakavarga import STRONG_FROM as HOUSE_STRONG_FROM
from ..chart import Chart
from ..chart_rules import (
    LIFE_AREAS, MEDIUM_FROM, STRONG_FROM, condition, lord_of_house,
    ordinals_text, planet_for_condition, planets_in_house, sign_of_planet,
)
from ..constants import SIGNS
from ..panchang import calculate_panchang
from ..planet_rules import houses_ruled, houses_touched, join_words
from ..question_strength import (
    PLANET_MEANINGS, SCORED_PLANETS, score_planet, signed,
)
from ..spouse_timing import NODES, ordinal
from ..topic_timing import Timing, link_total, local_month
from ..yogas import (
    ANTARDASHA_EXTRA, FIVE_PLANETS, MAHADASHA_EXTRA, MEDIUM_POWER,
    STRONG_POWER, TRANSIT_EXTRA, YOGA_TYPES, five_at,
    has_popular_gajakesari_only, power_level, find_yogas, raja_house_pairs,
    rank_yogas, wakes_yoga,
)
from .base import (
    MIDDLE_PRICE, ReportType, card, chapter, pick_focus, section,
    start_with_the, with_the,
)
from .book import COUNT_WORDS, FITS, capital, houses_text, shared_chapters
from .book_facts import book_facts, day_text
from .remedies import reason, remedies_chapter
from .scenes import bars_scene
from .support import Again
from .timing_words import (
    HOW_NAMED, SUPPORTIVE, age_at, age_text, as_high_line, beats_best,
    breaks_text,
    edge_line, is_quiet_second, lead_is_clear, low_support_line,
    maha_change_lines,
    maha_change_points, nearest_stretch, next_year_line, overlaps, rivals,
    span_is_wider, span_places, ties_in_span, window_roles,
)
from .yoga_facts import (
    NOT_COUNTED, RAJA_IDS, SHARE_WITH_RAJA, SHORTEST_TURN_DAYS, YEARS_BEFORE,
    awake_spans, coming_parts, count_raja, great_rows, mahadasha_rows,
    near_yogas, next_antardasha, planets_text, short_name, talent_links,
    topic_for, wake_facts, yoga_timing,
)
from .yoga_scenes import (
    chapters_scene, great_scene, near_scene, number_scene, raja_scene,
    rare_scene, wake_scene, web_scene,
)
from .yoga_words import (
    CARRIER_WORDS, DASHA_STAGES, DHANA_SIDES, GIFTS, GROUND_LEVELS,
    GROUND_WORDS, LIFTED_OPENINGS, NEAR_WORDS, PAIR_WORDS, PARTNER_WORDS, PLANET_FITS, PLANET_STUDY_LINES,
    RAJA_SIDES, STAGE_WORDS, STUDY_LINES, THEMES, YOGA_WORDS, YOUNG_SWAPS,
)

# The AI service rewrites this many yogas. The others keep the standard
# wording, so that a chart with many yogas does not cost much more. Their
# paragraphs hold no date and no age (a test checks it).
REWRITE_FIRST = 3
# The kinds of yoga that the report counts: all of vama/yogas.py except the
# Yogakaraka planet and Kemadruma (NOT_COUNTED in yoga_facts.py).
COUNTED_KINDS = len(YOGA_TYPES) - len(NOT_COUNTED)
# Below this age the "Fits best with" chapter speaks of work or studies.
YOUNG_AGE = 26
# Passes of Jupiter and Saturn further ahead than this are not listed.
PASS_YEARS = 12

PERIODS_AHEAD = 5
# The most that can be added to a power while a yoga is active.
MOST_EXTRA = MAHADASHA_EXTRA + ANTARDASHA_EXTRA + TRANSIT_EXTRA
# Of the strongest yoga, this many planets are marked in the birth chart.
MOST_YOGA_PLANETS = 3
# With fewer yogas than this, the report says more about everything else.
FEW_YOGAS = 5
FIRST_PLACES = 3
NEAR_WITH_MANY = 4  # nearly complete combinations, in a chart with many yogas
NEAR_WITH_FEW = 7
HOUSES_WITH_MANY = 3  # houses with the most points
HOUSES_WITH_FEW = 5
ENDS_SOON = timedelta(days=60)  # too short to try a new role
MOST_FITS = 5  # kinds of yoga that get a card with their roles
# Houses whose sarvashtakavarga points the old books read in another way
# (vama/ashtakavarga.py LEVELS_NOTE), so a yoga section does not grade them.
POINTS_READ_OTHERWISE = (6, 8, 12)

ANSWER = "Your answer"
METHOD = "How we worked this out"

# When a planet tends to work best. It goes on after "when you".
PLANET_USE = {
    "Sun": "take responsibility for something that others can see",
    "Moon": "care for people and keep a calm daily rhythm",
    "Mars": "put your energy into one clear goal at a time",
    "Mercury": "write, calculate, explain or trade",
    "Jupiter": "learn, teach and give honest advice",
    "Venus": "bring beauty and good manners into your work and home",
    "Saturn": "go slowly and finish what you start",
}


# --- Calculation -----------------------------------------------------------

def coming_periods(
    chart: Chart, now: datetime, yogas: list[dict]
) -> list[dict]:
    """Gives the next five antardashas and the yogas each one wakes up."""
    periods = []
    for maha in chart.dasha.mahadashas:
        for antar in maha.antardashas:
            if antar.start <= now or len(periods) == PERIODS_AHEAD:
                continue
            start = day_text(chart, antar.start)
            end = day_text(chart, antar.end)
            periods.append({
                "maha": maha.lord, "antar": antar.lord,
                # Rahu and Ketu rule no house, so their sign lord is used.
                "acts": planet_for_condition(chart, antar.lord),
                "house": chart.planets[antar.lord].house,
                "dates": f"{start} to {end}",
                "month": local_month(chart, antar.start),
                "yogas": woken_yogas(chart, antar.lord, yogas),
            })
    return periods


def woken_yogas(chart: Chart, lord: str, yogas: list[dict]) -> list[str]:
    """Takes a dasha lord and all yogas. Gives the names of those it wakes up.

    If the chart has several yogas of one name, the planet is added, such as
    "Raja yoga with the Sun" or "Dhana yogas with Mars".
    """
    all_names = []
    woken = []
    for yoga in yogas:
        name = short_name(yoga["name"])
        all_names.append(name)
        if wakes_yoga(chart, lord, yoga):
            woken.append(name)

    planet = with_the(planet_for_condition(chart, lord))
    labels = []
    for name in woken:
        label = name
        if woken.count(name) > 1:
            label = name.replace("yoga", "yogas")
        if all_names.count(name) > 1:
            label += f" with {planet}"
        if label not in labels:
            labels.append(label)
    return labels


def sides_of(chart: Chart, yoga: dict) -> list[tuple[str, int]]:
    """Takes a Raja or Dhana yoga. Gives its two lords with their houses.

    Such as [("Mercury", 10), ("Venus", 9)]. Other yogas give an empty list.
    """
    if yoga["id"] in RAJA_IDS:
        pairs = raja_house_pairs()
    elif yoga["id"] == "dhana":
        pairs = [(5, 2), (5, 11), (9, 2), (9, 11), (2, 11)]
    else:
        return []
    for first_house, second_house in pairs:
        first = lord_of_house(chart, first_house)
        second = lord_of_house(chart, second_house)
        if first != second and {first, second} == set(yoga["planets"]):
            return [(first, first_house), (second, second_house)]
    return []


def all_houses(chart: Chart) -> list[dict]:
    """Takes a chart. Gives the twelve houses, the one with most points first.

    The points are those of the sarvashtakavarga. Of equal houses, the one with
    the lower number comes first.
    """
    houses = []
    for item in calculate_ashtakavarga(chart).signs:
        lord = lord_of_house(chart, item.house)
        houses.append({
            "house": item.house, "points": item.points, "level": item.level,
            "sign": SIGNS[item.sign_index], "lord": lord,
            "lord_house": chart.planets[lord].house,
            "planets": planets_in_house(chart, item.house),
        })
    houses.sort(key=lambda house: -house["points"])
    return houses


def yoga_entries(chart: Chart, now: datetime, ranked: list[dict]) -> list[dict]:
    """Takes the ranked yogas. Gives those with a power, with their facts."""
    parts = coming_parts(chart, now)
    yogas = []
    for yoga in ranked:
        if yoga["power"] is None:
            continue  # Kemadruma has its own section
        kind = YOGA_TYPES[yoga["id"]]
        entry = dict(yoga)
        entry["name"] = kind["name"]
        entry["share"] = kind["share"]
        entry["source"] = kind["source"]
        entry["active_until"] = ""
        entry["until_month"] = ""
        entry["ends_soon"] = False
        if entry["turn_end"]:
            entry["active_until"] = day_text(chart, entry["turn_end"])
            entry["until_month"] = str(local_month(chart, entry["turn_end"]))
            entry["ends_soon"] = entry["turn_end"] - now < ENDS_SOON
        entry["sides"] = sides_of(chart, yoga)
        entry["wake"] = wake_facts(chart, yoga, now, parts)
        yogas.append(entry)
    return yogas


def planet_entries(chart: Chart, now: datetime) -> list[dict]:
    """Takes a chart. Gives the seven planets, the strongest one first."""
    planets = []
    for name in SCORED_PLANETS:
        score = score_planet(chart, name)
        planets.append({
            "name": name,
            "total": score["total"],
            "parts": score["parts"],
            "level": condition(chart, name),
            "sign": SIGNS[sign_of_planet(chart, name)],
            "rules": houses_ruled(chart, name),
            "house": chart.planets[name].house,
            "houses": houses_touched(chart, name),
            "next": next_antardasha(chart, {"planets": [name]}, now),
            # For the timeline of a chart without yogas: when the planet
            # has its own turn, in the same way as a yoga of this planet.
            "spans": awake_spans(chart, {"planets": [name]}, now),
        })
    planets.sort(key=lambda planet: planet["total"], reverse=True)
    return planets


def choice_links(chart: Chart, now: datetime, links: dict) -> dict:
    """Takes the talent links. Gives those that choose the planet sections of
    the shared planet chapter.

    Rahu and Ketu form no yoga here; they only act for the lord of their sign.
    So a node keeps its links, and with them a section, only while its
    mahadasha or antardasha runs. The planets that form the yogas come first
    by their yoga power (talent_links), and the month scores do not change.
    """
    running = chart.dasha.at(now)
    lords = []
    if running:
        for period in running:
            lords.append(period.lord)
    chosen = {}
    for name, items in links.items():
        if name in NODES and name not in lords:
            chosen[name] = []
        else:
            chosen[name] = items
    return chosen


def talent_timing(chart: Chart, now: datetime) -> Timing:
    """Takes a chart and the time. Gives the months of its talents."""
    entries = yoga_entries(chart, now, rank_yogas(chart, now))
    return yoga_timing(chart, now, entries, talent_links(chart, entries))


def yogas_found(chart: Chart) -> str:
    """Takes a chart. Gives how many of the counted yogas it has."""
    counted = [
        yoga for yoga in find_yogas(chart) if yoga["id"] != "yogakaraka"
    ]
    return str(len(counted))


def calculate(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the time. Gives all facts of the report.

    The Yogakaraka planet is described, but it is not one of the yogas of the
    count, because every chart of the same lagna has it. Its points still go
    into the scores of the months, as before, so that the timing does not
    change.
    """
    ranked = rank_yogas(chart, now)
    found_ids = []
    for yoga in ranked:
        found_ids.append(yoga["id"])
    entries = yoga_entries(chart, now, ranked)
    yogas = []
    karaka = None
    for entry in entries:
        if entry["id"] == "yogakaraka":
            karaka = entry
        else:
            yogas.append(entry)

    nearly = []
    most = NEAR_WITH_MANY if len(yogas) >= FEW_YOGAS else NEAR_WITH_FEW
    for entry in near_yogas(chart)[:most]:
        entry["next"] = next_antardasha(chart, entry, now)
        nearly.append(entry)

    not_found = []
    for yoga_id, kind in YOGA_TYPES.items():
        if yoga_id not in found_ids and yoga_id not in NOT_COUNTED:
            not_found.append({"name": kind["name"], "share": kind["share"]})

    dasha = None
    running = chart.dasha.at(now)
    if running:
        maha, antar = running
        dasha = {
            "maha": maha.lord,
            "maha_acts": planet_for_condition(chart, maha.lord),
            "maha_end": day_text(chart, maha.end),
            "antar": antar.lord,
            "antar_acts": planet_for_condition(chart, antar.lord),
            "antar_end": day_text(chart, antar.end),
        }
    # With the Yogakaraka, so that the scores stay those of before.
    links = talent_links(chart, entries)
    timing = yoga_timing(chart, now, entries, links)
    weights = {}
    for name in SCORED_PLANETS:
        weights[name] = link_total(links[name])
    local = now.astimezone(chart.local_time.tzinfo)
    panchang = calculate_panchang(chart)
    book = book_facts(chart, now, topic_for(chart, links), timing,
                      choice_links(chart, now, links),
                      again=Again(lambda other: talent_timing(other, now),
                                  "Yogas found", yogas_found))
    # The windows may still say that Rahu or Ketu acts for a yoga planet.
    book["links"] = links
    return {
        "yogas": yogas,
        "karaka": karaka,
        # The yoga of the birth day, which the free kundli shows in its
        # panchang. It is a different thing from the yogas of the chart.
        "day_yoga": panchang.yoga,
        "day_yoga_number": panchang.yoga_number,
        "young": age_at(book, book["today"]) < YOUNG_AGE,
        "periods": coming_periods(chart, now, yogas),
        "has_kemadruma": "kemadruma" in found_ids,
        "moon_angles": moon_angles(chart),
        "popular_gajakesari": has_popular_gajakesari_only(chart),
        "not_found": not_found,
        "near": nearly,
        "great": great_rows(chart),
        "planets": planet_entries(chart, now),
        "houses": all_houses(chart),
        "mahadashas": mahadasha_rows(chart, yogas, now),
        "dasha": dasha,
        "moon_house": chart.planets["Moon"].house,
        # Where the wake-up timeline begins, as a year with a part of a year.
        "first_year": local.year + local.timetuple().tm_yday / 365.25
        - YEARS_BEFORE,
        "timing": timing,
        "weights": weights,
        "book": book,
    }


def count_active(yogas: list[dict]) -> int:
    """Takes the yogas. Gives how many have their turn in the dasha now."""
    active = 0
    for yoga in yogas:
        if yoga["in_dasha"]:
            active += 1
    return active


def count_text(yogas: list[dict]) -> str:
    """Takes the yogas. Gives how many there are."""
    if len(yogas) == 1:
        return "Your chart has 1 yoga."
    return f"Your chart has {len(yogas)} yogas."


def active_text(yogas: list[dict]) -> str:
    """Takes the yogas. Gives how many have their turn in the dasha now."""
    active = count_active(yogas)
    if len(yogas) == 1:
        return f"It is {'active' if active else 'not active'} now."
    if active == 0:
        return "At the moment, none of the yogas is active."
    if active == len(yogas):
        return f"At the moment, all {active} yogas are active."
    verb = "is" if active == 1 else "are"
    return f"At the moment, {active} of the {len(yogas)} {verb} active."


# --- Small pieces of text --------------------------------------------------

LEVEL_TEXT = {
    "strong": "The subjects of a strong yoga tend to show clearly in your "
              "life.",
    "medium": "A medium yoga tends to show best when you work on its subjects "
              "yourself.",
    "mild": "A mild yoga tends to be a talent in the background, not a main "
            "theme.",
}


def share_text(share: int) -> str:
    """Takes 8. Gives "found in about 8% of charts"."""
    return f"found in about {share}% of charts"


def full_name(yoga: dict) -> str:
    """Gives the name for a heading, such as "Raja yoga (Sun and Mars)"."""
    return f"{yoga['name']} ({join_words(yoga['planets'])})"


def name_in_sentence(yoga: dict) -> str:
    """Gives the name for a sentence: "Raja yoga of the Sun and Mars"."""
    name = short_name(yoga["name"])
    if yoga["id"] == "yogakaraka":
        return f"{name} {planets_text(yoga['planets'])}"
    return f"{name} of {planets_text(yoga['planets'])}"


def add_the(text: str) -> str:
    """Takes "Sun aspects Moon. Moon rules the 9th". Puts "the" before both."""
    text = re.sub(
        r"(?<![Tt]he )(?<!your )\b(Sun|Moon)\b", r"the \1", text
    )
    return re.sub(r"(?<=\. )the ", "The ", text)


def fact_sentence(text: str) -> str:
    """Takes a fact such as "Sun and Mars share the sign Leo".

    Gives it as a full sentence: "The Sun and Mars share the sign Leo."
    """
    return f"{capital(add_the(text))}."


def join_clauses(clauses: list[str]) -> str:
    """Takes clauses that may hold "and". Gives "a, and b" or "a, b, and c"."""
    if len(clauses) == 1:
        return clauses[0]
    return f"{', '.join(clauses[:-1])}, and {clauses[-1]}"


def signed_points(total: int) -> str:
    """Takes points. Gives "+1 point" or "-3 points"."""
    if total in (1, -1):
        return f"{signed(total)} point"
    return f"{signed(total)} points"


def find_planet(facts: dict, name: str) -> dict:
    """Takes the facts and a planet, Sun to Saturn. Gives its entry."""
    for planet in facts["planets"]:
        if planet["name"] == name:
            return planet
    raise ValueError(f"No planet {name}")


def running_turn(facts: dict, name: str) -> dict | None:
    """Gives the longest running period that belongs to a planet, or None.

    Such as {"level": "mahadasha", "end": "14 November 2027"}.
    """
    dasha = facts["dasha"]
    if dasha is None:
        return None
    if dasha["maha_acts"] == name:
        return {"level": "mahadasha", "end": dasha["maha_end"]}
    if dasha["antar_acts"] == name:
        return {"level": "antardasha", "end": dasha["antar_end"]}
    return None


def planets_with(planets: list[dict], total: int) -> list[str]:
    """Takes the planets and a number of points. Gives all that have it."""
    names = []
    for planet in planets:
        if planet["total"] == total:
            names.append(planet["name"])
    return names


def houses_sentence(planet: dict) -> str:
    """Takes a planet. Gives the houses it rules and sits in, with their areas.

    Such as "Mars rules your 1st house (self and personality), and sits in your
    10th (career and public role)."
    """
    texts = []
    for house in planet["rules"]:
        word = " house" if not texts else ""
        texts.append(f"your {ordinal(house)}{word} ({LIFE_AREAS[house]})")
    house = planet["house"]
    if planet["rules"] == [house]:
        place = "and also sits in it"
    elif house in planet["rules"]:
        place = f"and sits in the {ordinal(house)}"
    else:
        place = f"and sits in your {ordinal(house)} ({LIFE_AREAS[house]})"
    return (
        f"{start_with_the(planet['name'])} rules {join_words(texts)}, {place}."
    )


def first_yogas(yogas: list[dict]) -> list[dict]:
    """Takes the ranked yogas. Gives all that share the highest power now."""
    first = []
    for yoga in yogas:
        if yoga["power_now"] == yogas[0]["power_now"]:
            first.append(yoga)
    return first


def by_birth_power(yogas: list[dict]) -> list[dict]:
    """Takes the yogas. Gives them by their power from birth, best first."""
    return sorted(yogas, key=lambda yoga: -yoga["power"])


def period_words(period: dict, level: str) -> str:
    """Takes a period. Gives "the antardasha of Rahu, which acts for Venus"."""
    text = f"the {level} of {with_the(period['lord'])}"
    if period["acts"] != period["lord"]:
        text += f", which acts for {with_the(period['acts'])}"
    return text


def dates_of(period: dict) -> str:
    """Takes a period. Gives "from 3 May 2031 to 2 May 2048"."""
    return f"from {period['start']} to {period['end']}"


def dasha_sentence(facts: dict) -> str:
    """Gives a sentence on the running dasha, or why there is none."""
    dasha = facts["dasha"]
    if dasha is None:
        return (
            "The dasha table covers about 120 years from birth, so no dasha "
            "is running for this chart today."
        )
    return (
        f"The {dasha['maha']} mahadasha runs until {dasha['maha_end']}, and "
        f"inside it the {dasha['antar']} antardasha runs until "
        f"{dasha['antar_end']}."
    )


def age_clause(facts: dict, month) -> str:
    """Takes the month in which a period begins. Gives ", at age 33", or ""
    above the oldest age that is printed. Only the start of a period gets an
    age, and only in boxes and sections that no AI rewrites.
    """
    words = age_text(facts["book"], month)
    if not words:
        return ""
    return f", at {words}"


def start_age_cell(facts: dict, month) -> str:
    """Takes the month in which a mahadasha begins. Gives the age then for a
    table cell: "33", "At birth" for the one that runs at birth, or "Later"
    above the oldest age that is printed.
    """
    age = age_at(facts["book"], month)
    if age <= 0:
        return "At birth"
    if not age_text(facts["book"], month):
        return "Later"
    return str(age)


def carrier_house(facts: dict, yoga: dict) -> int:
    """Takes a yoga. Gives the house of its planet with the most power, the
    first of them if two are equal. That is where it tends to show first.
    """
    most = max(part["power"] for part in yoga["parts"])
    for part in yoga["parts"]:
        if part["power"] == most:
            return find_planet(facts, part["planet"])["house"]
    raise ValueError(yoga["id"])


def gift_sentence(facts: dict, yoga: dict) -> str:
    """Takes a yoga. Joins its gift to the houses of the chart in one sentence:
    "Its gift, skill in planning and explaining, shows first in your 10th
    house (career and public role) and carries into your 2nd house (family
    and savings) and 11th (gains and friendships), which its planets rule."

    The houses are those that its planets rule, without the one where it
    shows first. This is our own reading of facts that the section gives.
    The gift stands between commas, so that a gift of two parts ("fair
    judgement and a teacher's patience") still fits the verb.
    """
    house = carrier_house(facts, yoga)
    text = (
        f"Its gift, {THEMES[yoga['id']]}, shows first in your "
        f"{ordinal(house)} house ({LIFE_AREAS[house]})"
    )
    ruled = []
    for name in yoga["planets"]:
        for number in find_planet(facts, name)["rules"]:
            if number != house and number not in ruled:
                ruled.append(number)
    if not ruled:
        return f"{text}."
    places = []
    for number in sorted(ruled):
        word = " house" if not places else ""
        places.append(f"{ordinal(number)}{word} ({LIFE_AREAS[number]})")
    whose = "its planets rule" if len(yoga["planets"]) > 1 else (
        "its planet rules"
    )
    return f"{text} and carries into your {join_words(places)}, which {whose}."


def glance_name(yoga: dict) -> str:
    """Gives the name for the tables of this chapter: "Raja yoga with the Sun
    and Mars". It differs from the headings, so that no long line is printed
    more than twice.
    """
    return f"{short_name(yoga['name'])} with {planets_text(yoga['planets'])}"


def short_month(month) -> str:
    """Takes a month, such as November 2027. Gives "Nov 2027" for the narrow
    columns of the glance table, where "November 2027" broke inside its
    year on an A4 page."""
    name, year = str(month).split(" ")
    return f"{name[:3]} {year}"


def next_is_inside(yoga: dict) -> bool:
    """True if the next strong period of a yoga begins while it is still
    awake: then that period is the strongest part of the present waking."""
    period = yoga["wake"]["antar"]
    return bool(
        period and yoga["in_dasha"] and yoga["turn_end"]
        and period["begins"] < yoga["turn_end"]
    )


def now_cell(yoga: dict) -> str:
    """Gives the state of a yoga for a table: "Awake now, until Apr 2036",
    "Lightly touched" or "Quiet". The PDF gives a column a width in
    proportion to its longest text, so these words also keep the column
    wide enough for "Apr 2036" on one line.
    """
    if yoga["in_dasha"] and yoga["until_month"]:
        return f"Awake now, until {short_month(yoga['until_month'])}"
    return capital(state_of(yoga))


def next_cell(facts: dict, yoga: dict) -> str:
    """Gives when a yoga is next strong, for a table: "From Sep 2036 (age
    33)". That is the next antardasha of one of its planets. If it begins
    while the yoga is still awake: "Strongest part: Apr 2027 to Nov 2027
    (age 32)", so that the row does not seem to wake the yoga twice.
    """
    period = yoga["wake"]["antar"]
    if not period:
        return "No date left"
    age = age_text(facts["book"], period["month"])
    age_part = f" ({age})" if age else ""
    if next_is_inside(yoga):
        return (
            f"Strongest part: {short_month(period['month'])} to "
            f"{short_month(period['end_month'])}{age_part}"
        )
    return f"From {short_month(period['month'])}{age_part}"


def glance_section(facts: dict) -> dict:
    """Gives "Your yogas at a glance": one row for each yoga with its gift,
    the house where it shows first, its state now and its next strong time.
    """
    rows = []
    told = []
    for yoga in facts["yogas"]:
        house = carrier_house(facts, yoga)
        gives = (
            f"{capital(THEMES[yoga['id']])}, seen first in your "
            f"{ordinal(house)} house ({LIFE_AREAS[house]})"
        )
        if gives in told:
            gives = f"As above, in your {ordinal(house)} house"
        else:
            told.append(gives)
        upcoming = next_cell(facts, yoga)
        # Yogas with the same planets share their strongest part; the long
        # cell is written out once.
        if upcoming in told and upcoming.startswith("Strongest part"):
            upcoming = "Strongest part: as above"
        else:
            told.append(upcoming)
        rows.append([glance_name(yoga), gives, now_cell(yoga), upcoming])
    return section(
        "glance", "Your yogas at a glance",
        [
            "One line for each yoga, in the order of its power now: the gift "
            "it tends to bring, the house where it shows first, and when it is "
            "strong. The chapter \"Your yogas, one by one\" explains each of "
            "them, with the working.",
            "Awake means that the mahadasha or the antardasha of one of its "
            "planets runs. The next strong period is the next antardasha of "
            "one of its planets. When that comes while the yoga is still "
            "awake, the table calls it the strongest part of this waking.",
        ],
        table={"head": ["Yoga", "What it gives, and where", "Now",
                        "Next strong period"], "rows": rows},
        rewrite=False,
    )


def numbers_section() -> dict:
    """Gives the short key to the four scales of this book, near the front,
    so that a reader who meets "+9", "43" or "5.9 of 10" later knows at once
    whether it is good. Each scale is still explained where it is used.
    """
    rows = [
        ["Yoga power, 0 to 100",
         f"{STRONG_POWER} or more is strong, {MEDIUM_POWER} to "
         f"{STRONG_POWER - 1} medium, below {MEDIUM_POWER} mild"],
        ["Planet points (strength table)",
         f"{STRONG_FROM} or more is strong, {MEDIUM_FROM} to "
         f"{STRONG_FROM - 1} medium, below {MEDIUM_FROM} weaker"],
        ["House points (sarvashtakavarga)",
         f"{HOUSE_STRONG_FROM} or more is strong, {AVERAGE_FROM} to "
         f"{HOUSE_STRONG_FROM - 1} average, below {AVERAGE_FROM} needs more "
         "effort; 28 is the mean"],
        ["Month score, 0 to 10",
         f"six months that average {SUPPORTIVE} or more count as "
         "supportive; the book also compares your months with each other"],
    ]
    return section(
        "numbers", "How to read the numbers",
        [
            "This book uses four scales. Each one is explained where it is "
            "used; here they stand side by side.",
        ],
        table={"head": ["Number", "How to read it"], "rows": rows},
        rewrite=False,
    )


def karaka_note(facts: dict) -> str:
    """Says which planet is the Yogakaraka, and why it is not counted."""
    karaka = facts["karaka"]
    name = karaka["planets"][0]
    return (
        f"{start_with_the(name)} is the Yogakaraka planet of every "
        f"{facts['book']['lagna_sign']} lagna: it rules both an angle and a "
        "trine. We do not count it among your yogas, because everyone with "
        "this rising sign has it. What is yours alone is its strength, "
        f"{karaka['power']} out of 100 from birth, which is "
        f"{power_level(karaka['power'])}."
    )


def day_yoga_text(facts: dict) -> str:
    """Names the yoga of the birth day, which the free kundli shows, and says
    in neutral words what it is: one of 27, from the Sun and the Moon added
    together. The muhurta tradition uses it to choose dates (Muhurta
    Chintamani 1.34-1.35, as in the muhurta report); it says nothing about a
    talent, so no meaning of the single yoga is given here.
    """
    return (
        f"Your free kundli also shows {facts['day_yoga']}, the yoga of your "
        f"birth day. It is the {ordinal(facts['day_yoga_number'])} of 27 such "
        "yogas, worked out from the places of the Sun and the Moon added "
        "together, and it changes about once a day. Tradition uses these 27 "
        "to choose dates for a start. This report is about something else: "
        "combinations of planets in your chart."
    )


# --- Your answer -----------------------------------------------------------

WHAT_A_YOGA_IS = (
    "A yoga is a special combination of planets. It is read as a talent or a "
    "theme that runs through a life. It is a possibility that still needs the "
    "right time and your own effort."
)


def raja_count_text(yogas: list[dict]) -> str:
    """Takes the yogas. Says how many of them are Raja yogas, and which form."""
    counts = count_raja(yogas)
    full = counts["raja"]
    weaker = counts["raja_weaker"]
    total = full + weaker
    meaning = "the combination that old books tie to rise and standing"
    if len(yogas) == 1:
        if total == 0:
            return f"It is not a Raja yoga, {meaning}."
        form = "full" if full else "weaker"
        return f"It is a Raja yoga, {meaning}, in its {form} form."
    if total == 0:
        return f"Not one of them is a Raja yoga, {meaning}."
    if total == 1:
        form = "full" if full else "weaker"
        return f"One of them is a Raja yoga, {meaning}, in its {form} form."
    start = f"{total} of them are Raja yogas, {meaning}"
    if not weaker:
        return f"{start}, all in the full form."
    if not full:
        return f"{start}, all in the weaker form."
    return f"{start}: {full} in the full form and {weaker} in the weaker one."


def first_place_text(yogas: list[dict]) -> str:
    """Takes the yogas. Gives which one has the most power now, or a tie."""
    first = first_yogas(yogas)
    score = f"{first[0]['power_now']} out of 100"
    if len(first) == 1:
        start = "The most powerful one now is"
        if len(yogas) == 1:
            start = "Its name is"
        return f"{start} the {name_in_sentence(first[0])}, with {score}."
    names = []
    for yoga in first:
        names.append(f"the {name_in_sentence(yoga)}")
    return (
        f"The first place is shared by {len(first)} of them, with {score} "
        f"each: {join_clauses(names)}."
    )


def instead_text(facts: dict) -> str:
    """Says what the chart has besides or instead of Raja yogas."""
    yogas = facts["yogas"]
    names = []
    for yoga in yogas:
        name = short_name(yoga["name"])
        if yoga["id"] not in RAJA_IDS and name not in names:
            names.append(name)
    has_raja = len(names) == 0 or sum(count_raja(yogas).values()) > 0
    if not names:
        return "It has no other kind of yoga beside that."
    if len(names) == 1 and not has_raja:
        return f"What your chart has instead is the {names[0]}."
    word = "Besides that" if has_raja else "Instead"
    return f"{word}, your chart has {join_words(names)}."


def margin_text(facts: dict) -> str:
    """Says how clear the lead of the strongest stretch is, with the same
    rules as the chapter WHEN (timing_words.py): the span in which support
    stays close to its highest, close rivals, or that nothing comes close.

    Every month here has its year, because the answer may be rewritten and
    the check of a rewritten text refuses a month without a year.
    """
    timing: Timing = facts["timing"]
    best = timing.best
    low, high = span_places(timing)
    texts = []
    if span_is_wider(timing):
        lead = "leads within it by a small margin."
        if ties_in_span(timing, low, high):
            lead = (
                "is the first of the six-month stretches in it that share "
                "the highest score."
            )
        texts.append(
            f"From {timing.months[low].month} to {timing.months[high].month} "
            f"support stays close to its highest, and {best.dates} {lead}"
        )
    almost = []
    higher = []
    for rival in rivals(timing):
        if overlaps(rival.first, rival.length, low, high):
            continue
        if beats_best(timing, rival):
            higher.append(rival.dates)
        else:
            almost.append(rival)
    if len(higher) == 1:
        texts.append(
            f"On average, {higher[0]} scores a little higher on our "
            "scale; the chapter on your dates says why it comes second."
        )
    elif higher:
        # One sentence for all of them, not the same sentence three times.
        texts.append(
            f"On average, {join_words(higher)} score a little higher on "
            "our scale; the chapter on your dates says why they come later "
            "in the order."
        )
    if almost:
        texts.append(as_high_line(timing, almost))
    if lead_is_clear(timing):
        texts.append("Nothing else in these five years comes close to it.")
    return " ".join(texts)


def window_paragraphs(facts: dict, has_yogas: bool) -> list[str]:
    """Names the strongest stretch, the same one as in the chapter WHEN, and
    how clear its lead is. For months that stay low, the plain line about
    them follows, and a stretch at the end of the months says so.
    """
    timing: Timing = facts["timing"]
    counted = "all yogas and the sky" if has_yogas else (
        "the dashas and the sky"
    )
    paragraphs = [
        f"If {counted} are counted together, your strongest stretch in the "
        f"next five years is {timing.best.dates}.",
    ]
    margin = margin_text(facts)
    if margin:
        paragraphs.append(margin)
    names = facts["book"]["topic"].names
    for line in (low_support_line(timing, names), edge_line(timing)):
        if line:
            paragraphs.append(line)
    return paragraphs


def stretch_when(facts: dict) -> str:
    """Gives the strongest stretch for a "When it matters" box, with the age
    at its start."""
    best = facts["timing"].best
    return (
        f"Strongest stretch for all of them together: {best.dates}"
        f"{age_clause(facts, best.start)}."
    )


def answer_when(facts: dict) -> list[str]:
    """Gives the dates of the answer: the strongest stretch, one line for the
    next twelve months and any new mahadasha inside the months."""
    book = facts["book"]
    return [stretch_when(facts), year_line(facts), *maha_change_lines(book)]


def year_line(facts: dict) -> str:
    """Gives the line on the next twelve months (timing_words). When the
    nearest run of stronger months lies inside the strongest stretch, it
    names the strongest stretch instead, so that the box does not give one
    stretch twice with two sets of dates.
    """
    book = facts["book"]
    timing: Timing = facts["timing"]
    best = timing.best
    near = nearest_stretch(timing, book["today"])
    if near is not None and overlaps(
        near.first, near.length, best.first, best.first + best.length - 1
    ):
        return (
            "Your strongest stretch is also your nearest good one: it opens "
            f"in {best.start}."
        )
    return next_year_line(timing, book["today"], book, book["topic"].names)


def answer_without_yogas(facts: dict) -> dict:
    """Gives the first section for a chart that has none of the yogas."""
    first = facts["planets"][0]
    strongest = planets_text(planets_with(facts["planets"], first["total"]))
    house = facts["houses"][0]
    paragraphs = [
        f"Your chart has none of the {COUNTED_KINDS} yogas we check, and so it "
        "has no Raja yoga either. That is rare: fewer than 1 in 100 charts has "
        "none. It is not a bad sign. Most of what is read from a chart comes "
        "from its planets and houses, with or without a yoga.",
        "What your chart has instead is this. Most strength points: "
        f"{strongest}, with {signed(first['total'])}. House with the most "
        f"points: the {ordinal(house['house'])}, which stands for "
        f"{LIFE_AREAS[house['house']]}.",
    ]
    if facts["near"]:
        names = []
        for entry in facts["near"]:
            if entry["name"] not in names:
                names.append(entry["name"])
        paragraphs.append(
            "Some combinations are only one condition away from being "
            f"complete: {join_words(names)}. The section \"One step short\" "
            "shows them."
        )
    if facts["karaka"]:
        paragraphs.append(karaka_note(facts))
    paragraphs.extend([
        WHAT_A_YOGA_IS,
        day_yoga_text(facts),
        f"{dasha_sentence(facts)} The dasha is the order in which the planets "
        "have their turn. It decides when your planets come forward, and it "
        "does so in every chart.",
        *window_paragraphs(facts, False),
    ])
    return section(
        "answer", "The short answer", paragraphs,
        [f"Checked: {COUNTED_KINDS} kinds of yoga, found: 0"],
        found=["Yogas: 0. Raja yogas: 0. First to lean on: "
               f"{strongest}."],
        when=answer_when(facts),
        helps=["Read the chapters on your planets and houses first. They carry "
               "this chart."],
    )


def answer_section(facts: dict) -> dict:
    """Gives the first section: how many yogas, and the strongest one now."""
    yogas = facts["yogas"]
    if not yogas:
        return answer_without_yogas(facts)
    counts = count_raja(yogas)
    first = yogas[0]
    when = answer_when(facts)
    name = name_in_sentence(first)
    if first["in_dasha"]:
        when.insert(0, f"Your {name} is awake until {first['active_until']}.")
    elif first["wake"]["antar"]:
        period = first["wake"]["antar"]
        when.insert(0, f"Your {name} next wakes up on {period['start']}"
                       f"{age_clause(facts, period['month'])}.")
    paragraphs = [
        f"{count_text(yogas)} {raja_count_text(yogas)} "
        f"{active_text(yogas)}",
        f"{instead_text(facts)} {first_place_text(yogas)}",
    ]
    if facts["karaka"]:
        paragraphs.append(karaka_note(facts))
    paragraphs.extend([
        WHAT_A_YOGA_IS,
        day_yoga_text(facts),
        f"{dasha_sentence(facts)} A yoga is active while a planet that "
        "forms it runs the mahadasha or the antardasha. It is lightly "
        "touched if only a short period or Jupiter or Saturn in the sky "
        "reaches one of its planets, and quiet if nothing does.",
        *window_paragraphs(facts, True),
        "Read all of this as a tendency. A yoga describes a talent, and it "
        "does not know what you do with it.",
    ])
    return section(
        "answer", "The short answer", paragraphs,
        [f"Kinds of yoga we looked for: {COUNTED_KINDS}",
         f"Full Raja yogas: {counts['raja']}, weaker ones: "
         f"{counts['raja_weaker']}"],
        keep=[f"{yogas[0]['power_now']} out of 100"],
        found=[
            f"Yogas: {len(yogas)}. Raja yogas: {sum(counts.values())}. Active "
            f"today: {count_active(yogas)}.",
        ],
        when=when,
        helps=[
            "Start with the first yoga of the list. One talent that is used "
            "tends to be worth more than five that are known.",
        ],
    )


def cousins_text(yogas: list[dict]) -> str:
    """Names yogas that some books also call Raja yogas, or gives ""."""
    names = []
    for yoga in yogas:
        name = short_name(yoga["name"])
        if yoga["id"] in ("harsha", "sarala", "vimala", "neecha_bhanga"):
            if name not in names:
                names.append(name)
    if not names:
        return ""
    return (
        f"Some books also count {join_words(names)} among the Raja yogas. We "
        "keep the two groups apart, because their conditions are different."
    )


def raja_paragraphs(facts: dict, royal: list[dict]) -> list[str]:
    """Takes the Raja yogas, best first. Says what they come to, if any."""
    if royal:
        first = royal[0]
        name = name_in_sentence(first)
        if len(royal) == 1:
            start = f"Yours is the {name}. From birth it has"
        else:
            start = f"The firmest of yours is the {name}. From birth it has"
        text = (
            f"{start} {first['power']} out of 100, which is "
            f"{power_level(first['power'])}."
        )
        if power_level(first["power"]) == "mild":
            text += (
                " So the word is larger than the effect. It may be a helpful "
                "undertone and not the main tune."
            )
        return [text]
    paragraphs = [
        f"Your chart belongs to the other {100 - SHARE_WITH_RAJA}. That says "
        "nothing about success. It means that a rise in standing, if you want "
        "one, is more likely to come through something else in your chart.",
    ]
    yogas = facts["yogas"]
    if yogas:
        first = by_birth_power(yogas)[0]
        paragraphs.append(
            f"The best candidate is your {name_in_sentence(first)}, with "
            f"{first['power']} out of 100 from birth. Wherever other reports "
            "would praise a Raja yoga, look there first."
        )
    return paragraphs


def raja_section(facts: dict) -> dict:
    """Gives the honest section on Raja yogas, the best-known kind."""
    royal = []
    for yoga in by_birth_power(facts["yogas"]):
        if yoga["id"] in RAJA_IDS:
            royal.append(yoga)
    paragraphs = [
        "Raja means king. The old books promise thrones, armies and elephants. "
        "In a world without thrones, the yoga is read as a chance to rise: "
        "more responsibility, a better name, a say in things.",
        f"It is also less rare than its name. In our count, {SHARE_WITH_RAJA} "
        "of 100 charts have at least one, in the full or in the weaker form. "
        "What sets people apart is its strength, its dates and what they do "
        "with it.",
        *raja_paragraphs(facts, royal),
    ]
    cousins = cousins_text(facts["yogas"])
    if cousins:
        paragraphs.append(cousins)
    when = []
    proof = []
    found = ["No lord of an angle is joined with the lord of a trine in the "
             "way the verse asks."]
    if royal:
        word = "was" if len(royal) == 1 else "were"
        count = "One Raja yoga" if len(royal) == 1 else (
            f"{len(royal)} Raja yogas"
        )
        found = [f"{count} {word} formed at your birth."]
        for yoga in royal[:FIRST_PLACES]:
            proof.append(
                f"{full_name(yoga)}: {yoga['power']} from birth, "
                f"{yoga['power_now']} now"
            )
            period = yoga["wake"]["antar"]
            if yoga["in_dasha"]:
                when.append(
                    f"The {name_in_sentence(yoga)} is awake now, until "
                    f"{yoga['active_until']}."
                )
            elif period:
                when.append(
                    f"Next for the {name_in_sentence(yoga)}: "
                    f"{period_words(period, 'antardasha')}, from "
                    f"{period['start']}{age_clause(facts, period['month'])}."
                )
    for entry in facts["near"]:
        if entry["id"] in RAJA_IDS:
            start = "One more" if royal else "One"
            paragraphs.append(
                f"{start} is nearly complete, between "
                f"{planets_text(entry['planets'])}. The section \"One step "
                "short\" says what is missing."
            )
            break
    return section(
        "raja", "Raja yoga, and what the word is worth", paragraphs,
        # No name, place or birth detail is in it, so an AI may rewrite it.
        proof, rewrite=True, found=found, when=when,
        helps=["Measure a Raja yoga by what it lets you decide, not by the "
               "title on the door."],
    )


def ranking_section(facts: dict) -> dict:
    """Gives the table of all yogas and explains the power score."""
    rows = []
    for yoga in facts["yogas"]:
        rows.append([
            full_name(yoga), str(yoga["power"]), str(yoga["power_now"]),
            state_of(yoga), f"{yoga['share']}%",
        ])
    strong = []
    for yoga in facts["yogas"]:
        if power_level(yoga["power"]) == "strong":
            strong.append(yoga)
    summary = "No yoga of yours is strong from birth. "
    if strong:
        word = "is" if len(strong) == 1 else "are"
        summary = f"From birth, {len(strong)} of yours {word} strong. "
        if len(strong) == len(facts["yogas"]):
            summary = "All you have is strong from birth. "
    return section(
        "ranking", "All of them, by power",
        [
            "The power score goes from 0 to 100. It follows the strength "
            "points of the planets in the yoga. Kind planets that join or "
            "aspect them, such as Jupiter and Venus, add a little. Harsh ones, "
            "such as Mars and Saturn, take a little away.",
            f"From birth, {STRONG_POWER} or more is strong, {MEDIUM_POWER} to "
            f"{STRONG_POWER - 1} is medium, and less is mild. Up to "
            f"{MOST_EXTRA} points are added while the dasha, Jupiter or Saturn "
            "brings the yoga forward.",
            f"{summary}\"Of all charts\" shows how common each yoga "
            "is. Rare does not mean strong, and common does not mean weak. "
            "Only the power score tells you that.",
        ],
        table={"head": ["Yoga", "From birth", "Now", "State today",
                        "Of all charts"], "rows": rows},
        rewrite=False,
        found=[rarest_text(facts["yogas"])],
    )


def rarest_names(yogas: list[dict]) -> tuple[list[str], int]:
    """Takes the yogas. Gives the names of the rarest kinds and their share."""
    lowest = min(yoga["share"] for yoga in yogas)
    names = []
    for yoga in yogas:
        name = short_name(yoga["name"])
        if yoga["share"] == lowest and name not in names:
            names.append(name)
    return names, lowest


def rarest_text(yogas: list[dict]) -> str:
    """Takes the yogas. Says which kind is the rarest, or that some tie."""
    names, share = rarest_names(yogas)
    if len(names) == 1:
        return f"The least common thing you have is the {names[0]}: {share}%."
    return (
        f"The least common things you have are {join_words(names)}: {share}% "
        "each."
    )


# --- One section for each yoga ---------------------------------------------

def state_of(yoga: dict) -> str:
    """Takes a yoga. Gives "active", "lightly touched" or "quiet".

    A short turn touches it too, as the first answer says. The state read only
    the sky until 30 December 2026, so a yoga was called quiet beside its own
    short turn."""
    if yoga["in_dasha"]:
        return "active"
    if yoga["active_reasons"] or short_turn_today(yoga):
        return "lightly touched"
    return "quiet"


def reasons_text(reasons: list[str]) -> str:
    """Takes the reasons why a yoga is active. Gives them in one line.

    If two periods are running, they share one verb: "the Mars mahadasha and
    the Venus antardasha are running".
    """
    verb = " is running"
    if len(reasons) > 1 and verb in reasons[0] and verb in reasons[1]:
        first = reasons[0].replace(verb, "")
        second = reasons[1].replace(verb, "")
        reasons = [f"{first} and {second} are running", *reasons[2:]]
    return join_clauses(reasons)


def power_text(yoga: dict, name: str) -> str:
    """Takes a yoga and the name to use. Gives its state, power and why.

    The sentences are long on purpose. The name keeps them different for
    each yoga, also when the same planets form many of them.
    A pass of Jupiter or Saturn "brings the yoga forward": it adds to the
    power now, and it says nothing about whether the months feel easy, which
    the chapter on the sky reads from the Moon.
    """
    text = (
        f"Your {name} is {state_of(yoga)} now and has {yoga['power']} out of "
        f"100 from birth, which is {power_level(yoga['power'])}"
    )
    reasons = yoga["active_reasons"]
    if not reasons:
        return f"{text}."
    dasha = []
    passes = []
    for reason in reasons:
        if " in the sky " in reason:
            passes.append(reason)
        else:
            dasha.append(reason)
    text = f"{text}, and {yoga['power_now']} at this time"
    if dasha:
        text = f"{text} because {reasons_text(dasha)}."
    else:
        text = f"{text}."
    if passes:
        text = (
            f"{text} {capital(join_clauses(passes))}, which brings your "
            f"{name} forward."
        )
    return text


def yoga_facts(yoga: dict, told: dict) -> list[str]:
    """Takes a yoga. Gives the lines of its "From your chart" list.

    The working of a planet that was shown further up is not shown again.
    """
    lines = []
    is_shown_above = False
    values = []
    total = 0
    for part in yoga["parts"]:
        values.append(f"{part['planet']} {part['power']}")
        total += part["power"]
        working = ", ".join(part["working"]).replace(
            "because its debilitation is cancelled",
            "because it is lifted out of its hardest sign",
        )
        line = (
            f"{part['planet']}: {working}. This gives {part['power']} out of "
            "100"
        )
        if line in told:
            is_shown_above = True
        else:
            told[line] = True
            lines.append(line)

    text = f"Power of the {short_name(yoga['name'])} from birth: "
    if len(values) == 1:
        text += values[0]
    else:
        text += f"the average of {join_words(values)}"
        if yoga["adjustment"]:
            text += f", {yoga['adjustment']},"
        text += f" gives {yoga['power']}"
        if total % len(values):
            text += " (rounded)"
    if is_shown_above:
        # A part of the same sentence, so that it does not stand alone many
        # times in a chart with many yogas.
        text += "; the rest of the working is further up"
    # For one planet, the line with its working already says it all.
    if len(values) > 1 or is_shown_above:
        lines.append(text)
    return lines


SHORT_TURN_NOW = "Short turn now"


def short_turn_today(yoga: dict) -> dict | None:
    """Takes a yoga. Gives the short turn (pratyantardasha) of one of its
    planets that runs today, if it is long enough to be named."""
    for period in yoga["wake"]["running"]:
        if (period["level"] == "pratyantardasha"
                and period["days"] >= SHORTEST_TURN_DAYS):
            return period
    return None


def waiting_turns(yogas: list[dict]) -> list[dict]:
    """Takes the yogas. Gives the short turns that run today for a yoga
    which the dasha does not wake."""
    turns = [
        short_turn_today(yoga) for yoga in yogas if not yoga["in_dasha"]
    ]
    return [turn for turn in turns if turn]


def wake_lines(facts: dict, yoga: dict, name: str) -> list[str]:
    """Takes a yoga and the name to use. Gives "Now:" and "Next strong
    period:", then the next long and short turn, each with the age at its
    start.

    A short turn is named only if it lasts SHORTEST_TURN_DAYS or more. The
    passes of Jupiter and Saturn stand in one table (sky_passes_section). The
    name stands in every line, so that yogas with the same planets do not
    repeat each other's lines.
    """
    wake = yoga["wake"]
    if yoga["in_dasha"]:
        lines = [
            f"Now: your {name} is awake, without a break until "
            f"{yoga['active_until']}."
        ]
    elif yoga["active_reasons"]:
        lines = [
            f"Now: your {name} is lightly touched, by Jupiter or Saturn in "
            "the sky."
        ]
    elif short_turn_today(yoga):
        lines = [f"Now: your {name} is lightly touched, by a short period."]
    else:
        lines = [f"Now: your {name} is quiet."]
    period = short_turn_today(yoga)
    if period:
        lines.append(
            f"A short turn of the {name} runs today: "
            f"{period_words(period, period['level'])}, until "
            f"{period['end']}."
        )
    if wake["antar"]:
        period = wake["antar"]
        label = f"Next strong period of the {name}"
        if next_is_inside(yoga):
            label = f"Strongest part of this waking of the {name}"
        lines.append(
            f"{label}: {period_words(period, 'antardasha')}, "
            f"{dates_of(period)}{age_clause(facts, period['month'])}."
        )
    if wake["maha"]:
        period = wake["maha"]
        lines.append(
            f"Next long turn of the {name}: "
            f"{period_words(period, 'mahadasha')}, {dates_of(period)}"
            f"{age_clause(facts, period['month'])}."
        )
    if wake["pratyantar"]:
        period = wake["pratyantar"]
        lines.append(
            f"Next short turn of the {name}: "
            f"{period_words(period, 'pratyantardasha')}, {dates_of(period)}."
        )
    return lines


def carrier_text(facts: dict, yoga: dict, told: dict) -> str:
    """Says which planet carries a yoga and where it stands, or gives "".

    Each house is explained once in a report.
    """
    most = max(part["power"] for part in yoga["parts"])
    best = []
    for part in yoga["parts"]:
        if part["power"] == most:
            best.append(part["planet"])
    house = find_planet(facts, best[0])["house"]
    key = ("stage", house)
    if key in told:
        return ""
    told[key] = True
    planet = start_with_the(best[0])
    place = f"your {ordinal(house)} house"
    if len(yoga["planets"]) == 1:
        start = f"{planet} carries this yoga alone, from {place}."
    elif len(best) == 1:
        start = (
            f"{planet} carries the larger part, with {most} out of 100, from "
            f"{place}."
        )
    else:
        start = (
            f"{capital(planets_text(best))} carry it equally, with {most} out "
            f"of 100 each. {planet} does so from {place}."
        )
    return f"{start} {STAGE_WORDS[house]}"


def sides_text(yoga: dict) -> str:
    """Takes a Raja or Dhana yoga. Says what each lord brings, or gives ""."""
    if not yoga["sides"]:
        return ""
    table = DHANA_SIDES if yoga["id"] == "dhana" else RAJA_SIDES
    (first, first_house), (second, second_house) = yoga["sides"]
    return (
        f"Here {with_the(first)}, lord of your {ordinal(first_house)} house, "
        f"brings {table[first_house]}, while {with_the(second)}, lord of your "
        f"{ordinal(second_house)}, brings {table[second_house]}."
    )


def pair_text(yoga: dict, told: dict) -> str:
    """Says what two planets do together, the first time they come, or ""."""
    if len(yoga["planets"]) != 2:
        return ""
    ordered = []
    for name in SCORED_PLANETS:
        if name in yoga["planets"]:
            ordered.append(name)
    pair = tuple(ordered)
    name = short_name(yoga["name"])
    if pair not in told:
        told[pair] = [name]
        return PAIR_WORDS[pair].means
    earlier = told[pair]
    told[pair] = earlier + [name]
    both = f"{with_the(pair[0])} and {with_the(pair[1])}"
    both = both[0].upper() + both[1:]
    if len(earlier) == 1:
        return (
            f"{both} also form your {earlier[0]}, so the two "
            "yogas tend to wake and rest together."
        )
    listed = ", your ".join(earlier[:-1]) + f" and your {earlier[-1]}"
    return (
        f"{both} also form your {listed}, so these "
        f"{len(earlier) + 1} yogas tend to wake and rest together."
    )


def yoga_helps(facts: dict, yoga: dict, is_new_kind: bool, new_pair: bool,
               told: dict) -> list[str]:
    """Takes a yoga. Gives what helps it, without repeating earlier ideas."""
    if is_new_kind:
        return list(YOGA_WORDS[yoga["id"]].helps)
    if new_pair:
        pair = []
        for name in SCORED_PLANETS:
            if name in yoga["planets"]:
                pair.append(name)
        return [PAIR_WORDS[tuple(pair)].helps]
    weakest = min(yoga["parts"], key=lambda part: part["power"])["planet"]
    key = ("weak side", weakest)
    if key in told:
        return []
    told[key] = True
    return [
        f"The side with less power here is {with_the(weakest)}. It tends to "
        f"gain when you {PLANET_USE[weakest]}.",
    ]


def first_sentence(text: str) -> str:
    """Takes a text. Gives its first sentence."""
    return SENTENCE_END.split(text)[0]


def ground_sentence(facts: dict, yoga: dict, told: dict) -> str:
    """Gives the points of the house where a yoga shows first, or "" if that
    house was told further up or is the 6th, 8th or 12th, whose points the
    old books read in another way (vama/ashtakavarga.py).
    """
    house = carrier_house(facts, yoga)
    key = ("ground", house)
    if house in POINTS_READ_OTHERWISE or key in told:
        return ""
    told[key] = True
    for item in facts["houses"]:
        if item["house"] == house:
            return (
                f"Your {ordinal(house)} house has {item['points']} points on "
                "the old count of helpful points, "
                f"{GROUND_LEVELS[item['level']]}."
            )
    return ""


def dasha_stage(facts: dict, yoga: dict, told: dict) -> str:
    """Says what the running dasha gives a yoga: "Your Jupiter antardasha
    runs now and gives this gift a teacher's stage." For a yoga that no
    running period wakes: it works in the background until the antardasha
    of its next planet. No date, because the section may be rewritten.
    """
    if facts["dasha"] is None:
        return ""
    # The name keeps the sentence different for each yoga of the chart.
    name = name_in_sentence(yoga)
    if not yoga["in_dasha"]:
        text = (
            "No mahadasha or antardasha of its planets runs now, so your "
            f"{name} tends to work in the background"
        )
        upcoming = yoga["wake"]["antar"]
        if upcoming:
            return f"{text} until {period_words(upcoming, 'antardasha')}."
        return f"{text}."
    period = None
    for item in yoga["wake"]["running"]:
        if item["level"] in ("mahadasha", "antardasha"):
            period = item  # the antardasha comes after the mahadasha
    if period is None:
        return ""
    lord = period["lord"]
    key = ("dasha stage", lord, period["level"])
    if key in told:
        return f"The same {lord} {period['level']} also wakes your {name}."
    told[key] = True
    acting = ""
    if period["acts"] != lord:
        acting = f", acting for {with_the(period['acts'])},"
    return (
        f"Your {lord} {period['level']} runs now{acting} and gives this gift "
        f"{DASHA_STAGES[lord]}."
    )


def chart_sentences(facts: dict, yoga: dict, told: dict) -> str:
    """Gives the sentences of a yoga section that only this chart has: the
    points of the house where it shows first and what the dasha gives it
    now. They follow the gift sentence, so that the scene shared by every
    chart with this yoga is not the core of the section.
    """
    ground = ground_sentence(facts, yoga, told)
    stage = dasha_stage(facts, yoga, told)
    return f"{ground} {stage}".strip()


def yoga_section(
    facts: dict, yoga: dict, number: int, told: dict
) -> dict:
    """Takes one yoga and its place in the list. Gives its section.

    told remembers the yogas, planets and sentences that were given further
    up. It is added to here, so that no text comes again and again.
    """
    kind = YOGA_TYPES[yoga["id"]]
    words = YOGA_WORDS[yoga["id"]]
    is_new_kind = yoga["id"] not in told
    gift = gift_sentence(facts, yoga)
    if ("gift", gift) in told:
        gift = ""
    told[("gift", gift)] = True
    # What only this chart has: its house points and the dasha now. It has
    # its own paragraph, so that no paragraph grows too long.
    own = chart_sentences(facts, yoga, told)
    if is_new_kind:
        name = short_name(yoga["name"])
        told[yoga["id"]] = name_in_sentence(yoga)
        about = kind["about"]
        if yoga["id"] == "neecha_bhanga":
            # The lift comes first (lift_lead), so the old word goes.
            about = about.replace(NEECHA_OPENING, "")
        # The scene that every chart with this yoga shares is kept short:
        # the first sentence of the scene and the first of its cost.
        scene = f"{first_sentence(words.daily)} {first_sentence(words.cost)}"
        paragraphs = [about, kind["shows"], gift, own, scene]
    else:
        name = name_in_sentence(yoga)
        verb = "form" if len(yoga["planets"]) > 1 else "forms"
        paragraphs = [
            f"This is the same kind of yoga as the {told[yoga['id']]} further "
            f"up, but here {planets_text(yoga['planets'])} {verb} it.",
            gift, own,
        ]
    # A gift told further up, or no dasha today, leaves an empty text.
    paragraphs = [text for text in paragraphs if text]
    if yoga["id"] == "neecha_bhanga":
        paragraphs.insert(0, lift_lead(yoga))

    sides = sides_text(yoga)
    if sides:
        paragraphs.append(sides)
    before = len(told)
    pair = pair_text(yoga, told)
    new_pair = len(told) > before
    if pair:
        paragraphs.append(pair)

    for planet_name in yoga["planets"]:
        if planet_name not in told:
            told[planet_name] = True
            planet = find_planet(facts, planet_name)
            paragraphs.append(
                f"{houses_sentence(planet)} {start_with_the(planet_name)} "
                f"tends to work best when you {PLANET_USE[planet_name]}."
            )
    carrier = carrier_text(facts, yoga, told)
    if carrier:
        paragraphs.append(carrier)

    power = power_text(yoga, name)
    level = LEVEL_TEXT[power_level(yoga["power"])]
    paragraphs.append(power)
    if level not in told:
        told[level] = True
        paragraphs.append(level)

    facts_list = yoga_facts(yoga, told)
    if is_new_kind:
        facts_list.append(
            f"Source for the {short_name(yoga['name'])}: {yoga['source']}"
        )
    found = fact_sentence(yoga["how"])
    if yoga["id"] == "neecha_bhanga":
        found = lift_found(yoga)
    return section(
        f"yoga_{number}", full_name(yoga), paragraphs, facts_list,
        rewrite=number <= REWRITE_FIRST, tag=share_text(yoga["share"]),
        found=[found],
        when=wake_lines(facts, yoga, name),
        helps=yoga_helps(facts, yoga, is_new_kind, new_pair, told),
    )


# The first sentence of the Neecha Bhanga text in vama/yogas.py. The report
# leads with the lift instead and avoids the word "debilitated" in its text.
NEECHA_OPENING = "Neecha Bhanga means that a debilitation is cancelled. "
# Where one sentence ends and the next begins.
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
NEECHA_HOW = re.compile(
    r"(\w+) is debilitated in (\w+), and (?:this is cancelled because |"
    r"\d+ conditions cancel this: )(.*)"
)


def lift_lead(yoga: dict) -> str:
    """Gives the first sentence of a Neecha Bhanga yoga: the lift first.

    Such as "Your Moon starts in its hardest sign and is lifted by three
    conditions, which is what Neecha Bhanga means."
    """
    count = yoga["conditions"]
    word = "condition" if count == 1 else "conditions"
    return (
        f"Your {yoga['planets'][0]} starts in its hardest sign and is lifted "
        f"by {COUNT_WORDS[count]} {word}, which is what Neecha Bhanga means."
    )


def lift_found(yoga: dict) -> str:
    """Gives the "What we found" line of a Neecha Bhanga yoga in plain words:
    "The Moon is lifted out of its hardest sign, Scorpio: ...".
    """
    match = NEECHA_HOW.match(yoga["how"])
    if match is None:
        return fact_sentence(yoga["how"])
    planet, sign, reasons = match.groups()
    return fact_sentence(
        f"{planet} is lifted out of its hardest sign, {sign}: {reasons}"
    )


def karaka_section(facts: dict, told: dict) -> dict:
    """Gives the section on the Yogakaraka planet, which is not counted as a
    yoga because every chart of the same lagna has one.
    """
    karaka = facts["karaka"]
    kind = YOGA_TYPES["yogakaraka"]
    words = YOGA_WORDS["yogakaraka"]
    name = karaka["planets"][0]
    paragraphs = [
        f"{kind['about']} {kind['shows']}",
        "Because of that, it stands outside the count of your yogas. It is "
        "still worth knowing, because its periods tend to open both of its "
        "houses at once.",
        f"{words.daily} {words.cost}",
    ]
    if name not in told:
        told[name] = True
        planet = find_planet(facts, name)
        paragraphs.append(
            f"{houses_sentence(planet)} {start_with_the(name)} tends to work "
            f"best when you {PLANET_USE[name]}."
        )
    label = name_in_sentence(karaka)
    paragraphs.append(power_text(karaka, label))
    facts_list = yoga_facts(karaka, told)
    facts_list.append(f"Source for the Yogakaraka: {kind['source']}")
    return section(
        "yogakaraka", f"Your Yogakaraka planet: {name}", paragraphs,
        facts_list, rewrite=False,
        tag=f"every {facts['book']['lagna_sign']} lagna has it",
        found=[fact_sentence(karaka["how"])],
        when=wake_lines(facts, karaka, label),
        helps=list(words.helps),
    )


# The angles from the Moon, apart from its own sign.
MOON_ANGLES = (4, 7, 10)
WIDER_SOURCE = "Wider reading: Brihat Jataka 13.3"


def moon_angles(chart: Chart) -> list[str]:
    """Gives which of Mars, Mercury, Jupiter, Venus and Saturn stand in the
    4th, 7th or 10th sign from the Moon.

    Parashara ends Kemadruma with a planet in an angle from the lagna
    (vama/yogas.py). Brihat Jataka 13.3 says "in an angle" and not from
    where, and today it is often counted from the Moon as well. The report
    says so when it applies: it called a Moon alone that has Jupiter, Venus
    and Mercury in the 4th sign from it (30 December 2026).
    """
    names = []
    for distance in MOON_ANGLES:
        names.extend(five_at(chart, distance))
    return [name for name in FIVE_PLANETS if name in names]


def wider_reading(names: list[str]) -> str:
    """Takes the planets in an angle from the Moon. Gives the paragraph on
    the wider reading of Kemadruma."""
    verb = "stands" if len(names) == 1 else "stand"
    return (
        "Other old books are milder. The Brihat Jataka of Varahamihira "
        "(13.3) says that a planet in an angle ends this pattern, and it "
        "does not say from where the angle is counted. Today it is often "
        "counted from the Moon as well. Counted from your Moon, "
        f"{join_words(names)} {verb} in an angle, so by that reading the "
        "name does not apply to your chart."
    )


def kemadruma_section(facts: dict) -> dict:
    """Gives the gentle section on a Moon that stands alone."""
    kind = YOGA_TYPES["kemadruma"]
    # Other words for the same condition: this report never begins a sentence
    # with "None", which would look like an empty value to our own checks.
    about = kind["about"].replace("None of", "Not one of")
    house = facts["moon_house"]
    # An order from before this fact has none.
    angles = facts.get("moon_angles", [])
    found = [
        "No planet that counts stands beside your Moon or in an angle from "
        "your lagna."
    ]
    sources = [f"Source: {kind['source']}"]
    wider = []
    if angles:
        verb = "stands" if len(angles) == 1 else "stand"
        found.append(
            f"Counted from the Moon itself, {join_words(angles)} {verb} in "
            "an angle."
        )
        sources.append(WIDER_SOURCE)
        wider = [wider_reading(angles)]
    return section(
        "kemadruma", "Your Moon stands by itself (Kemadruma)",
        [
            f"{about} {kind['shows']}",
            *wider,
            "Old verses read this pattern gloomily. We leave that reading out, "
            "because it does not fit the many settled people who have it. We "
            "also give it no power score and do not count it among your "
            "yogas, since it is not a gift that can be strong or weak.",
            f"Your Moon is in the {ordinal(house)} house, which stands for "
            f"{LIFE_AREAS[house]}, so your feelings may turn to this part of "
            "life first.",
        ],
        sources,
        tag=share_text(kind["share"]), rewrite=False,
        found=found,
        helps=["Choose two or three people with care, and tell them that you "
               "have chosen them."],
    )


def popular_section() -> dict:
    """Gives the note for people who know the popular Gajakesari."""
    return section(
        "popular_gajakesari", "A note on Gajakesari",
        [
            "Other websites may tell you that you have Gajakesari yoga. In "
            "the popular version it is enough that Jupiter is in house 1, 4, 7 "
            "or 10 from the Moon, and that is true in your chart. Parashara "
            "asks for more.",
            "A kind planet must support Jupiter, and Jupiter must not be in "
            "its hardest sign, too close to the Sun or in an enemy's sign. "
            "Your chart does not meet all of this, so we do not count it.",
        ],
        [f"Source: {YOGA_TYPES['gajakesari']['source']}"],
        rewrite=False,
    )


def yogas_with(facts: dict, name: str) -> int:
    """Takes a planet. Gives how many yogas of the chart it takes part in."""
    total = 0
    for yoga in facts["yogas"]:
        if name in yoga["planets"]:
            total += 1
    return total


def web_section(facts: dict) -> dict:
    """Gives the section with the map of the planets that form the yogas."""
    rows = []
    most = 0
    for name in SCORED_PLANETS:
        most = max(most, yogas_with(facts, name))
    busiest = []
    idle = []
    for name in SCORED_PLANETS:
        number = yogas_with(facts, name)
        if number == most:
            busiest.append(name)
        if number == 0:
            idle.append(name)
        planet = find_planet(facts, name)
        rows.append([
            name, planet["sign"], ordinals_text(planet["houses"]), str(number),
        ])
    table = {
        "head": ["Planet", "Sign", "Houses it rules or sits in", "Yogas"],
        "rows": rows,
    }
    if not facts["yogas"]:
        lines = "No line joins two planets on this map."
        if facts["near"]:
            lines = (
                "No line of this map is complete. Dotted lines join planets "
                "that are one condition away from forming a yoga together."
            )
        # A column with seven zeros would say nothing.
        table["head"].pop()
        for row in rows:
            row.pop()
        return section(
            "web", "Seven planets, seen from above",
            [lines], table=table, rewrite=False,
            found=["Each of your seven planets works on its own account."],
            helps=["Let two of your interests meet on one project. It does by "
                   "hand what a yoga does by itself."],
        )
    verb = "has" if len(busiest) == 1 else "have"
    word = "yoga" if most == 1 else "yogas"
    start = f"If you build on one planet, start with {with_the(busiest[0])}."
    if len(busiest) > 1:
        # They are equal here, so the one with more strength points is named.
        for planet in facts["planets"]:
            if planet["name"] in busiest:
                busiest_one = planet["name"]
                break
        start = (
            "Of these equal planets, you could start with "
            f"{with_the(busiest_one)}."
        )
    else:
        busiest_one = busiest[0]
    lead = capital(planets_text(busiest))
    paragraphs = [
        f"{lead} {verb} a hand in {most} {word} of your chart, more than any "
        "other planet. A planet with several yogas is like a person with "
        "several offices: when its time comes, all of them open on the same "
        "day.",
    ]
    if len(busiest) > 1:
        paragraphs[0] = (
            f"{lead} share the first place on this map, with {most} {word} "
            "each. When one of them has its time, every yoga it belongs to "
            "may stir at once."
        )
    if idle:
        verb = "stays" if len(idle) == 1 else "stay"
        paragraphs.append(
            f"{capital(planets_text(idle))} {verb} outside all of them. That "
            "is no fault. Such a planet works for its own houses, and its "
            "periods are often the times when you use skills without a grand "
            "name."
        )
    else:
        paragraphs.append(
            "All seven planets take part, which means that every mahadasha and "
            "antardasha touches at least one yoga."
        )
    return section(
        "web", "The planets that form them", paragraphs, table=table,
        rewrite=False,
        found=[f"Planets that take part in at least one yoga: "
               f"{7 - len(idle)} of 7."],
        helps=[f"{start} It tends to do well when you "
               f"{PLANET_USE[busiest_one]}."],
    )


# --- When each one wakes up ------------------------------------------------

def wake_section(facts: dict) -> dict:
    """Explains how a yoga wakes up, and lists the next dates of each."""
    if not facts["yogas"]:
        rows = []
        for planet in facts["planets"]:
            dates = "No date left"
            if planet["next"]:
                dates = f"{planet['next']['start']} to {planet['next']['end']}"
            rows.append([planet["name"], signed(planet["total"]), dates])
        return section(
            "wake", "When your planets have their turn",
            [
                "Without a yoga, each planet wakes for itself. The old texts "
                "say that a planet gives its results in its own dasha. The "
                "table has the next antardasha of each one, with the strongest "
                "planet first.",
            ],
            table={"head": ["Planet", "Points", "Next antardasha"],
                   "rows": rows},
            rewrite=False,
        )

    rows = []
    for yoga in facts["yogas"]:
        now_text = capital(state_of(yoga))
        turn = short_turn_today(yoga)
        if yoga["in_dasha"]:
            now_text = f"Active until {yoga['active_until']}"
        elif turn:
            # The section of the yoga names this turn. The table called
            # the yoga quiet beside it (30 December 2026). Its last day
            # stands once, in the text above the table: one pratyantardasha
            # runs at a time, so every such row would repeat the date.
            now_text = SHORT_TURN_NOW
        # Written out, because the heading and the first table use the short
        # form of the name.
        cells = [capital(name_in_sentence(yoga)), now_text]
        antar = yoga["wake"]["antar"]
        cells.append(
            f"{antar['start']} to {antar['end']}" if antar else "No date left"
        )
        short = yoga["wake"]["pratyantar"]
        cells.append(
            f"{short['start']} to {short['end']}" if short
            else "No turn of a month or more soon"
        )
        rows.append(cells)
    quiet = len(facts["yogas"]) - count_active(facts["yogas"])
    asleep = (
        f"Today {quiet} of your {len(facts['yogas'])} "
        f"{'is' if quiet == 1 else 'are'} not active."
    )
    if quiet == 0 and len(facts["yogas"]) == 1:
        asleep = "Today yours is awake: the dasha wakes it."
    elif quiet == 0:
        asleep = "Today every one of yours is awake: the dasha wakes them all."
    elif len(facts["yogas"]) == 1:
        asleep = "Today yours is still waiting for its turn."
    elif quiet == len(facts["yogas"]):
        asleep = (
            f"Today not one of your {quiet} is active: each waits for its "
            "turn."
        )
    turns = waiting_turns(facts["yogas"])
    if turns and len(facts["yogas"]) == 1:
        asleep += f" A short turn of it runs today, until {turns[0]['end']}."
    elif turns:
        asleep += (
            f" A short turn runs today for {len(turns)} of them, until "
            f"{turns[0]['end']}."
        )
    return section(
        "wake", "How a yoga sleeps and wakes",
        [
            "A yoga is there from birth, yet for long stretches it may hardly "
            "be felt. That is why this report gives each one its waking dates. "
            "The old texts say that it tends to show in the dasha of the "
            f"planets that form it. {asleep}",
            "There are three alarm clocks. The mahadasha rings for years, the "
            "antardasha for months or a few years, and the pratyantardasha for "
            "days or some months. The more of them ring together, the more "
            "clearly a yoga may be noticed.",
            "Short turns of less than a month are left out. A birth time that "
            "is a few minutes off moves them by days, and they are too short "
            "to plan with.",
            "The lighter touch, when Jupiter or Saturn passes over or aspects "
            "one of its planets, is modern practice, so it counts less. Those "
            "dates stand in the table of the next section.",
            "The table gives the next antardasha and the next pratyantardasha "
            "that belong to a planet of the yoga. They can also come while it "
            "is still active. A new step in the subject of that yoga may fit "
            "well there.",
        ],
        table={"head": ["Yoga", "Now", "Next antardasha for it",
                        "Next short turn"], "rows": rows},
        rewrite=False,
    )


def pass_cell(found: dict | None) -> str:
    """Takes the next pass of Jupiter or Saturn over a yoga. Gives the whole
    pass for a table, with its breaks, in the words of the house sections:
    "Now, until 24 July 2028, with breaks from January 2027 to June 2027
    and from November 2027 to February 2028". Or that there is none in the
    next PASS_YEARS years.
    """
    if not found or found["years_ahead"] > PASS_YEARS:
        return f"Not in the next {PASS_YEARS} years"
    spans = []
    for gone, back in found["breaks"]:
        spans.append(f"from {gone} to {back}")
    pause = breaks_text(spans)
    if found["runs_now"]:
        return f"Now, until {found['until']}{pause}"
    return f"{found['start']} to {found['until']}{pause}"


def sky_passes_section(facts: dict) -> dict | None:
    """Gives one table with the passes of Jupiter and Saturn over the planets
    of each yoga, or None for a chart without yogas.
    """
    if not facts["yogas"]:
        return None
    rows = []
    soon = []
    first = None
    told = []
    for yoga in facts["yogas"]:
        cells = [glance_name(yoga)]
        for slow in ("Jupiter", "Saturn"):
            found = yoga["wake"][slow]
            # Yogas whose planets share a sign share a pass. A long pass is
            # written out once, so that it does not fill the table.
            cell = pass_cell(found)
            if (slow, cell) in told and not cell.startswith("Not in"):
                cell = "Same pass as above"
            else:
                told.append((slow, cell))
            cells.append(cell)
            if not found or found["years_ahead"] > PASS_YEARS:
                continue
            if found["runs_now"] or found["years_ahead"] <= 1:
                if yoga not in soon:
                    soon.append(yoga)
            if not found["runs_now"] and (
                first is None or found["years_ahead"] < first[1]["years_ahead"]
            ):
                first = (yoga, found)
        rows.append(cells)
    count = len(soon)
    found_line = (
        "In the next twelve months, Jupiter or Saturn passes over a planet of "
        f"{COUNT_WORDS.get(count, count)} of your yogas."
    )
    if count == len(facts["yogas"]):
        whose = "your yoga" if count == 1 else "each of your yogas"
        found_line = (
            "In the next twelve months, Jupiter or Saturn passes over a planet "
            f"of {whose}."
        )
    if count == 0:
        found_line = (
            "In the next twelve months, neither Jupiter nor Saturn passes over "
            "a planet of your yogas."
        )
    when = []
    if first:
        yoga, found = first
        when.append(
            f"The next pass begins on {found['start']}: {found['slow']} over "
            f"your {join_words(found['over'])}, for the "
            f"{name_in_sentence(yoga)}."
        )
    return section(
        "wake-sky", "Jupiter and Saturn over your yogas",
        [
            "When Jupiter or Saturn passes through the sign of a planet that "
            "forms a yoga, it brings that yoga forward: its subjects tend to "
            "come up more often. This counts less than the dasha.",
            "A pass says nothing about whether those months feel easy. That is "
            "read from your Moon, in the section on Jupiter, Saturn, Rahu and "
            f"Ketu in your sky. Passes more than {PASS_YEARS} years ahead are "
            "left out.",
        ],
        ["Passes counted by sign, with the positions of Swiss Ephemeris"],
        table={"head": ["Yoga", "Jupiter passes", "Saturn passes"],
               "rows": rows},
        rewrite=False, found=[found_line], when=when,
        helps=["When a pass begins, give the subject of that yoga one small "
               "step that others can see."],
    )


def several(name: str) -> str:
    """Takes a kind, "Raja yoga (weaker form)". Gives it for more than one:
    "Raja yogas (weaker form)"."""
    return name.replace("yoga", "yogas", 1)


def mahadasha_sentence(facts: dict, row: dict) -> str:
    """Takes a mahadasha. Says how many yogas it wakes, with their names."""
    names = []
    for yoga in row["woken"]:
        names.append(short_name(yoga["name"]))
    number = len(names)
    # The planet is named, because three chapters can wake the same yogas.
    lord = start_with_the(row["lord"])
    if not number:
        return f"{lord} wakes none of your yogas"
    if number == len(facts["yogas"]) and number > 1:
        return f"{lord} wakes all {number} of your yogas"
    kinds = []
    for name in dict.fromkeys(names):
        same = names.count(name)
        if same == number and same > 1:
            # "wakes 2 yogas: Raja yoga (weaker form)" named one of the two.
            return f"{lord} wakes {same} {several(name)}"
        kinds.append(f"{same} {several(name)}" if same > 1 else name)
    word = "yoga" if number == 1 else "yogas"
    return f"{lord} wakes {number} {word}: {join_words(kinds)}"


def chapter_support(facts: dict, row: dict) -> str:
    """Takes a mahadasha. Says how much support its planet brings.

    This is for a chart without yogas, where the strength points decide.
    """
    planet = find_planet(facts, row["acts"])
    acts = with_the(row["acts"])
    text = (
        f"With {signed_points(planet['total'])}, {acts} brings "
        f"{SUPPORT_TEXT[planet['level']]}."
    )
    if row["acts"] != row["lord"]:
        text = f"{start_with_the(row['lord'])} acts for {acts}. {text}"
    return text


def chapters_section(facts: dict) -> dict:
    """Gives the section on the mahadashas, past and coming."""
    rows = []
    current = None
    past = None
    coming = None
    richest = []  # the coming chapters that wake the most yogas
    for row in facts["mahadashas"]:
        woken = str(len(row["woken"]))
        if not facts["yogas"]:
            planet = find_planet(facts, row["acts"])
            woken = signed(planet["total"])
        rows.append([
            f"{row['start']} to {row['end']}",
            start_age_cell(facts, row["month"]), row["lord"], row["acts"],
            woken,
        ])
        if row["time"] == "now":
            current = row
            continue
        if row["time"] == "past":
            past = row
            continue
        if coming is None:
            coming = row
        if not richest or len(row["woken"]) > len(richest[0]["woken"]):
            richest = [row]
        elif len(row["woken"]) == len(richest[0]["woken"]):
            richest.append(row)

    paragraphs = [
        "A mahadasha is a chapter of life. It lasts between 6 and 20 years, "
        "and its planet decides which talents belong to the plot. The list "
        "begins at your birth, so you can compare the past with what you "
        "remember.",
    ]
    found = []
    when = []
    if current:
        found.append(f"You are in the {current['lord']} chapter.")
        when.append(
            f"This chapter ends on {current['end']}."
        )
        if facts["yogas"]:
            paragraphs.append(
                f"The present chapter is that of {with_the(current['lord'])}. "
                f"{mahadasha_sentence(facts, current)}. Until "
                f"{current['end']}, this is the wide background for all "
                "shorter periods."
            )
        else:
            paragraphs.append(
                f"The present chapter is that of {with_the(current['lord'])}, "
                f"and it lasts until {current['end']}. "
                f"{chapter_support(facts, current)}"
            )
            if coming:
                paragraphs.append(
                    f"The next chapter, that of {with_the(coming['lord'])}, "
                    f"begins on {coming['start']}. "
                    f"{chapter_support(facts, coming)}"
                )
    if current is None and coming is None:
        # The whole 120-year table lies in the past, so no chapter runs now.
        found.append(
            "Every chapter of your 120-year dasha table lies in the past."
        )
        when.append(
            "With no chapter running, your strongest stretch of the next five "
            f"years is {facts['timing'].best.dates}."
        )
        paragraphs.append(
            "The table covers about 120 years from birth, and for your chart "
            "it is complete. It is still shown, so you can compare its "
            "chapters with what you remember."
        )
    elif past and facts["yogas"]:
        paragraphs.append(
            f"The chapter before it belonged to {with_the(past['lord'])}, "
            f"{dates_of(past)}. {mahadasha_sentence(facts, past)}. If your "
            "memory of those years fits, you have a small check of this "
            "method. If it does not, trust your memory."
        )
    if coming and facts["yogas"]:
        when.append(f"The {coming['lord']} chapter begins on "
                    f"{coming['start']}.")
        paragraphs.append(
            f"Next comes {with_the(coming['lord'])}. "
            f"{mahadasha_sentence(facts, coming)}."
        )
    if richest and richest[0] is not coming and richest[0]["woken"]:
        number = len(richest[0]["woken"])
        if len(richest) == 1:
            text = (
                f"that of {with_the(richest[0]['lord'])} wakes the most, "
                f"{number}. It begins on {richest[0]['start']}."
            )
        else:
            lords = []
            for row in richest:
                lords.append(row["lord"])
            text = (
                f"those of {planets_text(lords)} wake the most, {number} each. "
                f"The first of them begins on {richest[0]['start']}."
            )
        paragraphs.append(f"Of the chapters ahead in this list, {text}")
    last = "Yogas it wakes" if facts["yogas"] else "Strength points"
    helps = [
        "Write one sentence about each past chapter. Patterns tend to show "
        "themselves on paper.",
    ]
    if past is None:
        helps = [
            "This is your first chapter. Note what you enjoy now, so that you "
            "can compare it with the next one.",
        ]
    return section(
        "mahadashas", "The long chapters of your life", paragraphs,
        ["Dates counted from the star of your Moon, as in Brihat Parashara "
         "Hora Shastra, chapter 46"],
        table={"head": ["Dates", "Age at start", "Mahadasha", "Acts through",
                        last], "rows": rows},
        rewrite=False, found=found, when=when, helps=helps,
    )


# How much a period is helped by its planet. The keys are the conditions of a
# planet.
SUPPORT_TEXT = {
    "strong": "strong support",
    "medium": "medium support",
    "weak": "little support and may ask for more patience",
}


def period_text(facts: dict, period: dict, told: dict) -> str:
    """Takes one coming antardasha. Gives its dates, houses and yogas."""
    lord = period["antar"]
    acts = period["acts"]
    planet = find_planet(facts, acts)
    if lord == period["maha"]:
        place = f"and opens the {period['maha']} mahadasha"
    else:
        place = f"inside the {period['maha']} mahadasha"
    age = age_text(facts["book"], period["month"])
    age_part = f" (from {age})" if age else ""
    text = (
        f"The {lord} antardasha runs from {period['dates']}{age_part} {place}."
    )
    if acts != lord:
        text += (
            f" {lord} sits in your {ordinal(period['house'])} house and acts "
            f"for {with_the(acts)}."
        )
    is_new = acts not in told
    if is_new:
        told[acts] = True
        text += f" {houses_sentence(planet)}"

    if period["yogas"]:
        # "Your Amala yoga, and Dhana yoga" needs its comma only where a name
        # holds an "and" itself.
        joined = join_words(period["yogas"])
        if any(" and " in name for name in period["yogas"]):
            joined = join_clauses(period["yogas"])
        return f"{text} This {lord} period is a time for your {joined}."
    if not is_new:
        # Its houses were named further up, so the subjects are named here.
        text += (
            f" The subjects of {with_the(acts)} are "
            f"{PLANET_MEANINGS[acts][0]}."
        )
    if not facts["yogas"]:
        text += (
            f" With {signed_points(planet['total'])}, "
            f"{with_the(acts)} gives this time {SUPPORT_TEXT[planet['level']]}."
        )
    return text


def periods_section(facts: dict, told: dict) -> dict | None:
    """Gives the section on the next five antardashas, or None."""
    if not facts["periods"]:
        return None
    opening = "These are your next five antardashas."
    if len(facts["periods"]) < PERIODS_AHEAD:
        opening = "This is what is left in your dasha table."
    opening += (
        " Each antardasha brings its own planet to the front, with its houses "
        "and subjects"
    )
    if facts["yogas"]:
        opening += " and any yoga it forms."
    else:
        opening += (
            ". The points of that planet show how much support it brings."
        )
    paragraphs = [opening]
    for period in facts["periods"]:
        paragraphs.append(period_text(facts, period, told))
    first = facts["periods"][0]
    start = first["dates"].split(" to ")[0]
    heading = "Your next five periods"
    if len(facts["periods"]) < PERIODS_AHEAD:
        heading = "Your next periods"
    return section(
        "periods", heading, paragraphs, rewrite=False,
        found=[f"After the present antardasha, {with_the(first['antar'])} "
               "takes over."],
        when=[f"The change falls on {start}."],
        helps=["In the last weeks of a period, finish. In the first weeks of "
               "the next one, begin."],
    )


# --- Nearly complete, planets and houses -----------------------------------

def near_section(facts: dict) -> dict:
    """Gives the section on combinations with one open condition."""
    nearly = facts["near"]
    source = (
        "Reading what is nearly complete is our own modern method. The "
        "conditions are those of the old verses"
    )
    if not nearly:
        return section(
            "near", "One step short",
            ["We also looked for combinations that miss their yoga by a single "
             "condition. Your chart has none of those on our list. Its yogas "
             "are either there or far away, which makes the picture unusually "
             "clear.",
             "The drawing below takes the five great-person yogas as an "
             "example. Each needs two things, the right sign and an angle, "
             "and it shows which of them your planets have."],
            [source], rewrite=False,
            found=["Nothing in your chart is only one condition short."],
        )
    cards = []
    for entry in nearly:
        words = NEAR_WORDS[entry["words"]]
        there = []
        for line in entry["have"]:
            there.append(add_the_start(line))
        lists = [
            ("In place", there),
            ("Still open", [add_the_start(entry["missing"])]),
            ("What helps", [words.helps]),
        ]
        if entry["next"]:
            period = entry["next"]
            turn = f"Next turn: {period['lord']}"
            if period["acts"] != period["lord"]:
                turn += f", for {period['acts']}"
            lists.append((turn, [f"{period['start']} to {period['end']}"]))
        cards.append(card(
            f"{entry['name']}, nearly", [words.means],
            tag=share_text(entry["share"]).replace("found", "complete"),
            lists=lists, planet=entry["planets"][0],
        ))
    number = "one combination is" if len(nearly) == 1 else (
        f"{len(nearly)} combinations are"
    )
    when = []
    if nearly[0]["next"]:
        when.append(
            f"For {with_the(nearly[0]['next']['acts'])}, who leads the rarest "
            f"of them, the next date is {nearly[0]['next']['start']}."
        )
    return section(
        "near", "One step short",
        [
            f"In your chart, {number} only one condition short of a yoga. "
            "Strict books do not count them, and neither do we: they have no "
            "power score. Still, planets that nearly meet tend to show a "
            "nearly finished talent, and some of those are worth finishing.",
            "The open condition is a fact of the birth moment and does not "
            "change. What can change is how much you do with the part that is "
            "in place.",
        ],
        # With few yogas, this is one of the core sections of the book.
        [source], rewrite=len(facts["yogas"]) < FEW_YOGAS, cards=cards,
        when=when,
        found=[f"Nearly complete: {join_words(near_names(nearly))}."],
        helps=["Pick the one that made you nod while reading, and leave the "
               "others."],
    )


def near_names(nearly: list[dict]) -> list[str]:
    """Takes the nearly complete combinations. Gives each name once."""
    names = []
    for entry in nearly:
        if entry["name"] not in names:
            names.append(entry["name"])
    return names


def add_the_start(text: str) -> str:
    """Takes a fact. Gives it with "the" and a capital first letter."""
    return capital(add_the(text))


def first_planets(planets: list[dict]) -> list[dict]:
    """Takes the planets, best first. Gives those on the first three places.

    Planets with the same points as the third one are taken too.
    """
    limit = planets[FIRST_PLACES - 1]["total"]
    chosen = []
    for planet in planets:
        if planet["total"] >= limit:
            chosen.append(planet)
    return chosen


def last_place_text(planets: list[dict]) -> str:
    """Takes the planets, best first. Gives those with the fewest points."""
    total = planets[-1]["total"]
    names = []
    for name in planets_with(planets, total):
        names.append(f"{with_the(name)} ({PLANET_MEANINGS[name][0]})")
    return (
        f"The fewest points, {signed(total)}, go to {join_words(names)}. "
        "These subjects may need more conscious effort. That is useful to know "
        "and nothing to worry about."
    )


def points_line(planet: dict) -> str:
    """Takes a planet. Gives where its strength points come from."""
    texts = []
    for part in planet["parts"]:
        texts.append(f"{part['reason']} {signed(part['points'])}")
    return f"{planet['name']} {signed(planet['total'])}: {'; '.join(texts)}"


LEVEL_LOOKS = {"strong": "good", "medium": "steady", "weak": "careful"}


def carriers_section(facts: dict, told: dict) -> dict:
    """Gives the section on the planets that carry the chart."""
    points = (
        "Each planet gets points for its sign, its house and a few other "
        "things, as in the free \"strongest planet\" table: "
        f"{STRONG_FROM} or more is strong, {MEDIUM_FROM} to {STRONG_FROM - 1} "
        "is medium, and less is weak."
    )
    if len(facts["yogas"]) >= FEW_YOGAS:
        described = first_planets(facts["planets"])
        paragraphs = [
            f"A yoga is only as good as its planets. {points} These "
            f"{len(described)} planets have the most points in your chart.",
            last_place_text(facts["planets"]),
        ]
    else:
        described = facts["planets"]
        paragraphs = [
            f"In a chart with fewer than {FEW_YOGAS} yogas, the single planets "
            f"matter more. {points}",
            "Here are all seven, from the most points to the fewest. The "
            "higher a planet stands, the more easily its subjects tend to come "
            "to you.",
        ]
    cards = []
    facts_list = []
    for planet in described:
        name = planet["name"]
        texts = [
            f"{start_with_the(name)} stands for {PLANET_MEANINGS[name][0]}. "
            f"{CARRIER_WORDS[name][planet['level']]}",
        ]
        if name not in told:
            told[name] = True
            texts.append(houses_sentence(planet))
        number = yogas_with(facts, name)
        if number:
            word = "yoga" if number == 1 else "yogas"
            texts.append(f"It takes part in {number} {word}.")
        cards.append(card(
            name, texts, tag=f"{signed_points(planet['total'])}, "
            f"{planet['level']}", look=LEVEL_LOOKS[planet["level"]],
            planet=name,
        ))
        facts_list.append(points_line(planet))
    first = facts["planets"][0]
    when = []
    running = running_turn(facts, first["name"])
    if running:
        when.append(f"{start_with_the(first['name'])} speaks now, in the "
                    f"{running['level']} that runs until {running['end']}.")
    elif first["next"]:
        when.append(
            f"The next antardasha that lets {with_the(first['name'])} speak "
            f"begins on {first['next']['start']}."
        )
    else:
        name = with_the(first["name"])
        when.append(
            f"With no antardasha of {name} left in your 120-year dasha table, "
            f"look to your strongest stretch, {facts['timing'].best.dates}."
        )
    return section(
        "carriers", "The planets that carry your chart", paragraphs,
        facts_list, rewrite=False, cards=cards, when=when,
        found=[most_points_text(facts["planets"])],
        helps=["Put the difficult part of a plan where your best planet can "
               "reach it."],
    )


def most_points_text(planets: list[dict]) -> str:
    """Takes the planets, best first. Names the first, or all that tie."""
    total = planets[0]["total"]
    names = planets_with(planets, total)
    verb = "leads" if len(names) == 1 else "lead together"
    return (
        f"{capital(planets_text(names))} {verb}, with {signed_points(total)}."
    )


def ground_section(facts: dict) -> dict:
    """Gives the section on the houses with the most points."""
    most = HOUSES_WITH_MANY
    if len(facts["yogas"]) < FEW_YOGAS:
        most = HOUSES_WITH_FEW
    limit = facts["houses"][most - 1]["points"]
    shown = []
    for house in facts["houses"]:
        # Houses with as many points as the last one are shown too.
        if house["points"] >= limit and len(shown) < most + 2:
            shown.append(house)
    cards = []
    for house in shown:
        number = house["house"]
        words = GROUND_WORDS[number]
        texts = [words.means]
        living = []
        for yoga in facts["yogas"]:
            for planet in yoga["planets"]:
                if planet in house["planets"]:
                    name = short_name(yoga["name"])
                    if name not in living:
                        living.append(name)
        if living:
            texts.append(
                f"A planet of your {join_words(living)} sits here, so talent "
                f"and good ground meet in the {ordinal(number)} house."
            )
        else:
            texts.append(
                f"Its lord is {with_the(house['lord'])}, in house "
                f"{house['lord_house']}."
            )
        cards.append(card(
            f"{ordinal(number)} house: {LIFE_AREAS[number]}", texts,
            tag=f"{house['points']} points", look="good"
            if house["level"] == "strong" else "steady",
            lists=[("What helps", [words.helps])],
        ))
    best = []
    for house in facts["houses"]:
        if house["points"] == facts["houses"][0]["points"]:
            best.append(house["house"])
    last = facts["houses"][-1]
    return section(
        "ground", "The ground your talents stand on",
        [
            "A talent needs a place to grow. The sarvashtakavarga counts how "
            "many helpful points each house gets from the planets and the "
            "lagna. The average is 28, and from 30 a house counts as strong.",
            f"The range in your chart goes from {last['points']} to "
            f"{facts['houses'][0]['points']} points. These are the houses at "
            "the top. If you can choose where to use a gift, choose one of "
            "them.",
        ],
        [f"Points of all houses, best first: {points_list(facts['houses'])}",
         "Counted as in Brihat Parashara Hora Shastra 66 and 72"],
        rewrite=False, cards=cards,
        found=[f"Most points: your {houses_text(sorted(best))}, with "
               f"{facts['houses'][0]['points']}."],
    )


def points_list(houses: list[dict]) -> str:
    """Takes the houses. Gives "9th 35, 1st 33" and so on."""
    texts = []
    for house in houses:
        texts.append(f"{ordinal(house['house'])} {house['points']}")
    return ", ".join(texts)


def not_found_section(facts: dict) -> dict:
    """Gives the list of the yogas that the chart does not have."""
    names = []
    for yoga in sorted(facts["not_found"], key=lambda yoga: yoga["share"]):
        names.append(f"{short_name(yoga['name'])} {yoga['share']}%")
    return section(
        "not_found", "Checked, but not in your chart",
        [
            "We also looked for the yogas below and did not find them in a "
            "complete form. The number shows how many charts have each one, "
            "and the rarest come first. Nobody has them all, and a missing "
            "yoga takes nothing away from you.",
            f"{join_words(names)}.",
        ],
        rewrite=False,
    )


# --- Fits best with --------------------------------------------------------

def fitting_kinds(facts: dict) -> list[dict]:
    """Gives the strongest yoga of each kind, by power from birth."""
    chosen = []
    ids = []
    for yoga in by_birth_power(facts["yogas"]):
        if yoga["id"] in ids or len(chosen) == MOST_FITS:
            continue
        ids.append(yoga["id"])
        chosen.append(yoga)
    return chosen


def fit_dates(yoga: dict) -> str:
    """Takes a yoga. Gives the dates on which its role may be tried.

    A turn that is nearly over is left out if another one is coming.
    """
    period = yoga["wake"]["antar"]
    if yoga["in_dasha"] and not (yoga["ends_soon"] and period):
        return f"Now, until {yoga['active_until']}"
    if period:
        return f"{period['start']} to {period['end']}"
    # Short, because in a chart whose dasha table is complete every card
    # says it.
    return "No date left"


def yoga_fit_cards(facts: dict) -> list[dict]:
    """Gives one card with roles for each of the strongest kinds of yoga."""
    cards = []
    for yoga in fitting_kinds(facts):
        words = YOGA_WORDS[yoga["id"]]
        lists = [
            ("Setting", [capital(words.setting)]),
            ("Less at home in", [capital(words.drains)]),
        ]
        if facts["young"]:
            lists.append(("In your studies", [STUDY_LINES[yoga["id"]]]))
        lists.append(("Its turn in the dasha", [fit_dates(yoga)]))
        cards.append(card(
            capital(words.role),
            [f"Because of your {name_in_sentence(yoga)}, with {yoga['power']} "
             "out of 100 from birth."],
            tag=power_level(yoga["power"]),
            look={"strong": "good", "medium": "steady", "mild": "plain"}[
                power_level(yoga["power"])],
            lists=lists,
            planet=yoga["planets"][0],
        ))
    return cards


def planet_fit_cards(facts: dict, skip: list[str]) -> list[dict]:
    """Gives cards with roles for the strongest planets that are not in skip."""
    cards = []
    for planet in first_planets(facts["planets"]):
        name = planet["name"]
        if name in skip or len(cards) == FIRST_PLACES:
            continue
        words = PLANET_FITS[name]
        lists = [
            ("Setting", [capital(words.setting)]),
            ("Less at home in", [capital(words.drains)]),
        ]
        if facts["young"]:
            lists.append(("In your studies", [PLANET_STUDY_LINES[name]]))
        running = running_turn(facts, name)
        if running and running["level"] == "mahadasha":
            lists.append(("Its turn in the dasha", [
                f"Now, until {running['end']}",
            ]))
        elif planet["next"]:
            lists.append(("Its turn in the dasha", [
                f"{planet['next']['start']} to {planet['next']['end']}",
            ]))
        cards.append(card(
            capital(words.role),
            [f"Because {with_the(name)} has {signed_points(planet['total'])} "
             f"and sits in your {ordinal(planet['house'])} house."],
            tag=planet["level"], look=LEVEL_LOOKS[planet["level"]],
            lists=lists, planet=name,
        ))
    return cards


def try_role_lines(facts: dict) -> list[str]:
    """Gives the stretches for trying a new role, in date order, with their
    names from the chapter WHEN and the age at their start."""
    lines = []
    roles = window_roles(facts["timing"], facts["book"]["topic"].names)
    for role in roles:
        # A next strongest stretch among the quieter months is left out.
        if role["role"] not in ("strongest", "another") or is_quiet_second(
            role
        ):
            continue
        stretch = role["stretch"]
        lines.append(
            f"{role['name']} for trying a new role: {stretch.dates}"
            f"{age_clause(facts, stretch.start)}."
        )
    return lines


def other_kinds_lines(facts: dict, kinds: list[dict]) -> list[str]:
    """Gives one sentence for each kind of yoga that has no card, so that
    every kind in the chart gets its role."""
    shown = [yoga["id"] for yoga in kinds]
    lines = []
    for yoga in by_birth_power(facts["yogas"]):
        if yoga["id"] in shown:
            continue
        shown.append(yoga["id"])
        words = YOGA_WORDS[yoga["id"]]
        lines.append(
            f"Your {short_name(yoga['name'])} adds a role too: {words.role}, "
            f"in {words.setting}."
        )
    return lines


def fits_section(facts: dict) -> dict:
    """Gives the roles and settings that suit the strongest yogas.

    For a reader under YOUNG_AGE the chapter speaks of work or studies, and
    each card has a line for studies.
    """
    when = try_role_lines(facts)
    where = "at work"
    helps = ("Change the role before you change the job. Often the same "
             "place has a better chair.")
    if facts["young"]:
        where = "at work or in your studies"
        helps = ("Change the role before you change the course or the job. "
                 "Often the same place has a better chair.")
    if not facts["yogas"]:
        return section(
            "fits", "Roles and settings that suit your planets",
            ["There is no yoga to read here, so the planets with the most "
             "strength points speak for you. Each card gives a role, a setting "
             "and the reason."],
            [points_line(facts["planets"][0])],
            rewrite=False, cards=planet_fit_cards(facts, []),
            found=["The roles follow your planets, in the order of their "
                   "points."],
            when=when,
            helps=["Compare the cards with the two weeks of your life in which "
                   "time flew."],
        )
    kinds = fitting_kinds(facts)
    first = kinds[0]
    paragraphs = [
        "A yoga is easier to use when the role matches it. A role is meant "
        f"here in the widest sense: {where}, in a club, in the family or "
        "among friends.",
        "The cards follow the power from birth, because a fitting role is "
        "meant to outlast the present period. Each one shows the reason, so "
        "you can judge for yourself.",
    ]
    others = other_kinds_lines(facts, kinds)
    if others:
        paragraphs.append(
            f"The {COUNT_WORDS[len(kinds)]} strongest kinds have a card. The "
            "other kinds in your chart add a role each, in the lines below."
        )
        paragraphs.extend(others)
    return section(
        "fits", "Roles and settings that suit your yogas", paragraphs,
        [f"First from birth: {full_name(first)}, {first['power']} out of 100"],
        rewrite=False, cards=yoga_fit_cards(facts),
        found=[gift_text(facts)],
        when=when,
        helps=[helps],
    )


def gift_text(facts: dict) -> str:
    """Names the gift with the most yoga power behind it, or all that tie."""
    most = max(facts["weights"].values())
    names = []
    gifts = []
    for name in SCORED_PLANETS:
        if facts["weights"][name] == most:
            names.append(name)
            gifts.append(GIFTS[name])
    text = capital(join_words(gifts))
    if len(names) == 1:
        return (
            f"{text} is the gift with the most yoga power behind it, through "
            f"{with_the(names[0])}."
        )
    return (
        f"{text} are the gifts with the most yoga power behind them, through "
        f"{planets_text(names)}. They are equal."
    )


def lightest_planets(facts: dict) -> list[str]:
    """Gives the planets with the least to do with the yogas, all that tie.

    The one with the fewest strength points comes first, because only this one
    is described. Without a yoga, the strength points alone decide.
    """
    if not facts["yogas"]:
        return planets_with(facts["planets"], facts["planets"][-1]["total"])
    least = min(facts["weights"].values())
    names = []
    for planet in reversed(facts["planets"]):
        if facts["weights"][planet["name"]] == least:
            names.append(planet["name"])
    return names


def partner_section(facts: dict) -> dict:
    """Says which person brings what the chart has least of."""
    names = lightest_planets(facts)
    name = names[0]
    planet = find_planet(facts, name)
    words = PARTNER_WORDS[name]
    number = yogas_with(facts, name)
    verb = "has" if len(names) == 1 else "have"
    lead = capital(planets_text(names))
    points = f"has {signed_points(planet['total'])} in the strength table"
    if facts["yogas"]:
        measure = "The planet that does the least for your yogas"
        found = f"{lead} {verb} the smallest part in your yogas"
        proof = f"{start_with_the(name)} forms none of your yogas and {points}"
        if number:
            word = "yoga" if number == 1 else "yogas"
            proof = (
                f"{start_with_the(name)} takes part in {number} {word} and "
                f"{points}"
            )
    else:
        measure = "The planet with the fewest strength points"
        found = f"{lead} {verb} the fewest strength points"
        proof = f"{start_with_the(name)} {points}"
    facts_list = [proof]
    if len(names) > 1:
        found += ". They are equal"
        facts_list.append(
            "Of equal planets, one with the fewest strength points is described"
        )
    facts_list.append(
        "Choosing a partner for a task by the quietest planet is a modern "
        "method of our own"
    )
    when = []
    if planet["next"]:
        when.append(
            f"Such people may cross your way more easily from "
            f"{planet['next']['start']} to {planet['next']['end']}, when "
            f"{with_the(name)} has its turn."
        )
    return section(
        "fits-person", "The person who completes the picture",
        [
            f"Talents rarely work alone. {measure} shows which gift you may "
            "like to borrow from somebody else. In this section it is "
            f"{with_the(name)}, the planet of {GIFTS[name]}.",
            words.means,
        ],
        facts_list, rewrite=False, found=[f"{found}."], when=when,
        helps=[words.helps],
    )


def fits_chapter(facts: dict) -> tuple[list[dict], list[dict]]:
    """Gives the chapter on fitting roles, settings and people."""
    sections = [fits_section(facts)]
    rows = []
    if facts["yogas"]:
        extra = planet_fit_cards(facts, [])
        if extra:
            sections.append(section(
                "fits-planets", "What your strongest planets add",
                ["These roles do not come from a yoga. They come from the "
                 "planets with the most strength points, and they work in any "
                 "period."],
                rewrite=False, cards=extra,
            ))
        order = sorted(SCORED_PLANETS, key=lambda name: -facts["weights"][name])
        most = facts["weights"][order[0]]
        for place, name in enumerate(order):
            number = yogas_with(facts, name)
            word = "yoga" if number == 1 else "yogas"
            rows.append({
                "name": f"{name}: {GIFTS[name]}", "planet": name,
                "value": facts["weights"][name],
                "look": "marigold" if place == 0 else "field",
                "text": f"{number} {word}" if number else "no yoga",
            })
        drawing = bars_scene(
            "fits", "Which gifts your yogas lean on",
            "The longer the bar, the more yoga power passes through this "
            "planet. Rulers of houses 1, 5, 9 and 10 get a little extra.",
            rows, most,
        )
    else:
        lowest = facts["planets"][-1]["total"]
        most = facts["planets"][0]["total"] - lowest + 1
        for place, planet in enumerate(facts["planets"]):
            rows.append({
                "name": f"{planet['name']}: {GIFTS[planet['name']]}",
                "planet": planet["name"],
                "value": planet["total"] - lowest + 1,
                "look": "marigold" if place == 0 else "field",
                "text": signed_points(planet["total"]),
            })
        drawing = bars_scene(
            "fits", "Which gifts your chart leans on",
            "The longer the bar, the more strength points the planet has.",
            rows, most,
        )
    sections.append(partner_section(facts))
    return chapter(FITS, sections), [drawing]


# --- How we worked this out ------------------------------------------------

# The score of a month, and then how the book compares the months, in the
# words of timing_words.py: two paragraphs.
HOW_SCORED_WITHOUT = (
    "Each month gets a score from 0 to 10. Up to five points come from the "
    "two planets whose dashas run, if they rule the 1st, 5th, 9th or 10th "
    "house. Up to two come from their strength. Jupiter and Saturn in the sky "
    "add or take away the rest.",
    HOW_NAMED,
)
HOW_SCORED = (
    "Each month gets a score from 0 to 10. Up to five points come from the "
    "yogas of the two planets whose dashas run: the more yoga power a planet "
    "carries, the more it gives. Up to two come from the strength of these "
    "planets. Jupiter and Saturn in the sky add or take away the rest.",
    HOW_NAMED,
)


def method_section() -> dict:
    """Gives the section that explains the calculation. No AI touches it."""
    return section(
        "method", "The yogas and their power",
        [
            f"We check {COUNTED_KINDS} kinds of yoga with fixed conditions "
            "from Brihat Parashara Hora Shastra and Phaladeepika. Mars rules "
            "Scorpio and Saturn rules Aquarius. For a Raja yoga, the two lords "
            "must share a sign in house 1, 4, 5, 7, 9 or 10, sit in each "
            "other's signs, or both aspect each other.",
            "Two more patterns are described but not counted: the Yogakaraka "
            "planet, which every chart of the same lagna has, and Kemadruma, "
            "a Moon that stands by itself. The free kundli page leaves out the "
            "same two, so both give the same number of yogas.",
            "Kind planets are Jupiter, Venus, a waxing Moon, and Mercury when "
            "it does not share a sign with the Sun, Mars, Saturn, Rahu or "
            "Ketu. All others count as harsh. Other books call the two groups "
            "benefic and malefic. Planets that form a yoga together are not "
            "counted for each other.",
            "Power: each planet of the yoga starts with its points in the free "
            "\"strongest planet\" table. It gets 1 more for each kind planet "
            "with it or aspecting it, and 1 less for each harsh one, at most 2 "
            "each way. A planet whose debilitation is cancelled gets 5 more, "
            "and the planet of a Viparita yoga gets 2 more.",
            "We add 5, multiply by 5, and keep the result between 0 and 100. "
            "The power of the yoga is the average of its planets. The weaker "
            "form of Raja yoga then loses 15, and Neecha Bhanga gains 5 for "
            "each cancelling condition after the first. This result also stays "
            "between 0 and 100. 50 or more is strong, 30 to 49 is medium, and "
            "less is mild.",
            "Active now: 15 more if one of its planets rules the running "
            "mahadasha, 10 more for the antardasha, and 5 more if Jupiter or "
            "Saturn in the sky touches one of them now. Rahu and Ketu form no "
            "yoga here. Their periods count for the planet they act for, which "
            "is the lord of the sign they sit in.",
            "\"Found in about X% of charts\" comes from our own count: 1,500 "
            "random births in India from 1965 to 2009, checked with the same "
            "conditions. The conditions come from the old books. The power "
            "points are our own choice, so another program may rank your "
            "yogas differently or use other conditions.",
        ],
        rewrite=False,
    )


def dates_method_section() -> dict:
    """Explains the dates, the months and the modern parts of the report."""
    return section(
        "method-dates", "The dates, and what is modern here",
        [
            "Wake-up dates are the next mahadasha, antardasha and "
            "pratyantardasha of a planet that forms the yoga. That a yoga "
            "gives its results in the dasha of its planets is old teaching. A "
            "mahadasha that begins more than 30 years ahead is not listed. The "
            "passages of Jupiter and Saturn over a planet are calculated with "
            "Swiss Ephemeris.",
            f"A short turn is named only if it lasts {SHORTEST_TURN_DAYS} days "
            f"or more, and passes more than {PASS_YEARS} years ahead are left "
            "out. Ages are counted from your birth date and given only for "
            "the start of a period.",
            "For the score of a month, a planet gets a tenth of the power of "
            "each yoga that it forms, and at least 2 points for each. The "
            "lords of houses 1, 5, 9 and 10 get 1 point more. The planet with "
            "the highest sum gives the full five points, and the others give "
            "less in proportion. The mahadasha counts 40% and the antardasha "
            "60%.",
            "Jupiter adds 1 in the 2nd, 5th, 7th, 9th or 11th sign from the "
            "Moon. Saturn adds 1 in the 3rd, 6th or 11th and takes 1 away in "
            "the 12th, 1st, 2nd, 4th or 8th. Each adds half a point while it "
            "touches a planet of your strongest yoga from birth. Without a "
            "yoga, your strongest planet takes that place.",
            "Nearly complete means that one condition of the verse is open and "
            "the others are met. The Sun and Mercury count as near up to 10 "
            "degrees apart. For a one-sided aspect between two lords, and for "
            "two lords who meet in another house, at most one case each is "
            "shown.",
            "Five parts are modern methods of our own: all points and scores, "
            "the list of what is nearly complete, the sentence that joins each "
            "yoga to the houses of its planets, the roles and settings that "
            "fit, and the person who completes the picture. The old books give "
            "conditions and results, not numbers.",
            "Limits: the houses change about every two hours, so a birth time "
            "that is wrong by much can add or remove a yoga. A program can "
            "find combinations. It cannot know your schooling, your chances or "
            "your will, and those weigh more.",
        ],
        rewrite=False,
    )


# --- The drawings and the top of the report --------------------------------

def build_graphic(facts: dict) -> dict:
    """Gives the main drawing: one bar for each yoga.

    A chart without yogas has no bars. Its main drawing shows how rare that is.
    """
    if not facts["yogas"]:
        return number_scene("answer", 0)
    rows = []
    for yoga in facts["yogas"]:
        rows.append({
            "name": yoga["name"],
            "planets": join_words(yoga["planets"]),
            "share": share_text(yoga["share"]),
            "power": yoga["power"],
            "extra": yoga["power_now"] - yoga["power"],
            "now": yoga["power_now"],
        })
    return {"kind": "bars", "rows": rows}


def ground_scene(facts: dict) -> dict:
    """Draws the houses with the most sarvashtakavarga points as bars."""
    rows = []
    for place, house in enumerate(facts["houses"][:HOUSES_WITH_FEW]):
        look = "field"
        if place == 0:
            look = "marigold"
        rows.append({
            "name": f"{ordinal(house['house'])} house",
            "value": house["points"],
            "text": f"{house['points']} points", "look": look,
            "planet": house["lord"],
        })
    return bars_scene(
        "ground", "Where your chart has the most ground",
        "The houses with the most sarvashtakavarga points, with their lords. "
        "28 is the average.",
        rows, facts["houses"][0]["points"],
    )


def own_drawings(facts: dict) -> list[dict]:
    """Gives the drawings of the chapters that only this report has.

    Every chart gets six of them, so that the number of drawings promised on
    the order page is true for every buyer. A chart without yogas gets other
    drawings in the places of those that would show yogas.
    """
    yogas = facts["yogas"]
    drawings = []
    if yogas:
        names, share = rarest_names(yogas)
        drawings.append(number_scene("answer", len(yogas)))
        drawings.append(rare_scene("ranking", names[0], share))
    else:
        drawings.append(raja_scene("raja", SHARE_WITH_RAJA, False))
    drawings.append(web_scene("web", yogas, facts["near"]))
    rows = []
    if yogas:
        for yoga in yogas:
            rows.append({
                "name": short_name(yoga["name"]), "planets": yoga["planets"],
                "spans": yoga["wake"]["spans"],
            })
    else:
        # Without a yoga, each planet wakes in its own periods.
        for planet in facts["planets"]:
            rows.append({
                "name": planet["name"], "planets": [planet["name"]],
                "spans": planet["spans"],
            })
    drawings.append(wake_scene("wake", rows, facts["first_year"]))
    drawings.append(
        chapters_scene("mahadashas", facts["mahadashas"], bool(yogas))
    )
    if facts["near"]:
        drawings.append(near_scene("near", facts["near"]))
    else:
        # Nothing is one step short, so the drawing shows how far the five
        # great-person yogas are, condition by condition.
        drawings.append(great_scene("near", facts["great"]))
    if not yogas:
        # The houses are part of what such a chart has instead.
        drawings.append(ground_scene(facts))
    return drawings


def strongest_point(yogas: list[dict]) -> str:
    """Takes the yogas. Gives the key point on the highest power now."""
    first = first_yogas(yogas)
    power = first[0]["power_now"]
    if len(first) == 1 and state_of(first[0]) == "quiet":
        # Nothing wakes it today, so its power is that of birth.
        return (
            f"Strongest from birth: {name_in_sentence(first[0])}, with a "
            f"power of {power} out of 100."
        )
    if len(first) == 1:
        return (
            f"Strongest right now: {name_in_sentence(first[0])}, with a power "
            f"of {power} out of 100."
        )
    return (
        f"Strongest right now: {len(first)} of your yogas share the first "
        f"place, each with {power} out of 100."
    )


def rarest_point(yogas: list[dict]) -> str:
    """Takes the yogas. Gives the key point on the rarest kind, or on a tie."""
    names, share = rarest_names(yogas)
    each = "each " if len(names) > 1 else ""
    return (
        f"Rarest in your chart: {join_words(names)}, {each}"
        f"{share_text(share)}."
    )


def planet_point(planets: list[dict], planet: dict, start: str) -> str:
    """Takes the planets, the first or last of them, and how the line starts.

    Gives the key point, with all planets that have the same points.
    """
    names = planets_text(planets_with(planets, planet["total"]))
    return (
        f"{start} points in the strength table: {names}, with "
        f"{signed(planet['total'])} ({planet['level']})."
    )


def number_words(yogas: list[dict]) -> str:
    """Takes the yogas. Gives "8 yogas, 2 of them Raja yogas"."""
    royal = sum(count_raja(yogas).values())
    if len(yogas) == 1:
        return "1 yoga, a Raja yoga" if royal else "1 yoga, not a Raja yoga"
    if royal == 0:
        return f"{len(yogas)} yogas, none a Raja yoga"
    if royal == 1:
        return f"{len(yogas)} yogas, 1 of them a Raja yoga"
    return f"{len(yogas)} yogas, {royal} of them Raja yogas"


def key_points(facts: dict) -> list[str]:
    """Takes the facts. Gives the report in four to six short lines."""
    yogas = facts["yogas"]
    planets = facts["planets"]
    best = facts["timing"].best
    window = (
        f"Strongest stretch for your talents as a whole: {best.dates}"
        f"{age_clause(facts, best.start)}."
    )
    changes = maha_change_points(facts["book"])
    if not yogas:
        points = [
            f"Not one of the {COUNTED_KINDS} yogas is in your chart, so no "
            "Raja yoga either, which is rare and no fault.",
            planet_point(planets, planets[0], "Most"),
            planet_point(planets, planets[-1], "Fewest"),
            window,
        ]
        if facts["dasha"]:
            points.append(
                "The running antardasha belongs to "
                f"{with_the(facts['dasha']['antar'])}, until "
                f"{facts['dasha']['antar_end']}."
            )
        return points + changes[:1]

    points = [
        f"What we found in your chart: {number_words(yogas)}.",
        strongest_point(yogas),
    ]
    first = yogas[0]
    if len(first_yogas(yogas)) == 1 and first["in_dasha"]:
        points.append(
            f"This yoga is active now, without a break until "
            f"{first['active_until']}."
        )
    elif len(first_yogas(yogas)) == 1 and first["wake"]["antar"]:
        period = first["wake"]["antar"]
        points.append(
            f"It is {state_of(first)} now; its next strong period, an "
            f"antardasha, begins on {period['start']}"
            f"{age_clause(facts, period['month'])}."
        )
    elif len(yogas) == 1:
        points.append(
            "This yoga has no further turn in the 120-year dasha table."
        )
    else:
        points.append(
            f"Active through the dasha today: {count_active(yogas)} of your "
            f"{len(yogas)} yogas."
        )
    points.append(rarest_point(yogas))
    points.append(window)
    # A new mahadasha inside the months is a headline fact (PLAN 1.1.8). It
    # takes the place of the strength line, which the planets chapter has.
    if changes:
        points.append(changes[0])
    else:
        points.append(planet_point(planets, planets[0], "Most"))
    return points


def focus_planets(facts: dict) -> list[dict]:
    """Takes the facts. Gives the planets to mark in the birth chart."""
    candidates = []
    if facts["yogas"]:
        first = facts["yogas"][0]
        verb = "forms" if len(first["planets"]) == 1 else "helps to form"
        why = f"{verb} your {short_name(first['name'])}"
        if first["id"] == "yogakaraka":
            why = "is the Yogakaraka of your lagna"
        for name in first["planets"][:MOST_YOGA_PLANETS]:
            candidates.append((name, why))
    points = []
    for planet in facts["planets"][:2]:
        why = f"has {signed_points(planet['total'])} in the strength table"
        points.append((planet["name"], why))
    candidates.append(points[0])
    if facts["dasha"]:
        dasha = facts["dasha"]
        candidates.append(
            (dasha["maha"], f"runs the mahadasha until {dasha['maha_end']}")
        )
    candidates.append(points[1])
    return pick_focus(candidates)


def build_highlight(facts: dict) -> dict:
    """Gives the box at the top: how many yogas, and the strongest one."""
    yogas = facts["yogas"]
    if not yogas:
        total = facts["planets"][0]["total"]
        return {
            "small": "No yoga and no Raja yoga. Strongest in your chart",
            "big": join_words(planets_with(facts["planets"], total)),
            "note": f"{signed_points(total)} in the strength table",
        }
    first = first_yogas(yogas)
    score = f"{first[0]['power_now']} out of 100"
    note = f"Most powerful now: {name_in_sentence(first[0])}, {score}"
    if len(first) > 1:
        note = f"{len(first)} yogas share the first place now, {score} each"
    return {
        "small": "In your chart", "big": number_words(yogas), "note": note,
    }


def lifted_planets(facts: dict) -> dict[str, str]:
    """Gives the planets that a Neecha Bhanga yoga of the chart lifts, each
    with the sign it stands in: {"Moon": "Scorpio"}."""
    lifted = {}
    for yoga in facts["yogas"]:
        if yoga["id"] == "neecha_bhanga":
            name = yoga["planets"][0]
            lifted[name] = find_planet(facts, name)["sign"]
    return lifted


def lift_planet_section(item: dict, name: str, sign: str) -> None:
    """Takes the section of a planet in the shared planet chapter, and that
    the planet is lifted by Neecha Bhanga. Changes the section in place.

    It opens with the lift, its "debilitated" sentence gives way to one of
    LIFTED_OPENINGS, and "From your chart" says "its hardest sign, lifted by
    Neecha Bhanga". The strength points stay, with a note that they count
    the sign before the lift.
    """
    paragraphs = [
        f"{start_with_the(name)} starts in its hardest sign, {sign}, and your "
        "chart lifts it: the section on your Neecha Bhanga yoga shows how."
    ]
    for paragraph in item["paragraphs"]:
        sentences = []
        for sentence in SENTENCE_END.split(paragraph):
            if "debilitated" in sentence:
                sentence = LIFTED_OPENINGS[name]
            sentences.append(sentence)
        paragraphs.append(" ".join(sentences))
    item["paragraphs"] = paragraphs
    lines = []
    for line in item["facts"]:
        if line == f"{name} in {sign}: debilitated":
            line = f"{name} in {sign}: its hardest sign, lifted by Neecha Bhanga"
        elif line.startswith(start_with_the(name)) and "strength table" in line:
            line = f"{line}, which counts its sign before the lift"
        lines.append(line)
    item["facts"] = lines


def young_words(text: str) -> str:
    """Takes a text of a shared chapter. Gives it in words that also fit a
    student (YOUNG_SWAPS)."""
    for old, new in YOUNG_SWAPS:
        text = text.replace(old, new)
    return text


def fit_shared_sections(facts: dict, sections: list[dict]) -> None:
    """Takes the sections of the shared chapters. Changes them in place for
    this report: a planet that Neecha Bhanga lifts is told as lifted, and a
    reader under YOUNG_AGE reads "studies or work" where the meaning tables
    speak of a career only.
    """
    lifted = lifted_planets(facts)
    for item in sections:
        for name, sign in lifted.items():
            if item["id"] == f"planet-{name.lower()}":
                lift_planet_section(item, name, sign)
        if not facts["young"]:
            continue
        for part in ("paragraphs", "found", "when", "helps"):
            item[part] = [young_words(text) for text in item[part]]
        for one_card in item["cards"]:
            one_card["paragraphs"] = [
                young_words(text) for text in one_card["paragraphs"]
            ]


def yoga_reasons(facts: dict) -> list[dict]:
    """Says which planet of the strongest yoga opens the chapter on remedies:
    the one with the least strength of its own. Empty without a yoga."""
    if not facts["yogas"]:
        return []
    yoga = first_yogas(facts["yogas"])[0]
    names = [name for name in yoga["planets"] if name not in NODES]
    if not names:
        return []
    weakest = min(names, key=lambda name: find_planet(facts, name)["total"])
    if len(yoga["planets"]) == 1:
        text = (
            f"{start_with_the(weakest)} forms your "
            f"{short_name(yoga['name'])}, the most powerful yoga now"
        )
    else:
        text = (
            f"{start_with_the(weakest)} is part of your "
            f"{name_in_sentence(yoga)}, the most powerful one now"
        )
    if len(names) > 1:
        others = "its partner" if len(names) == 2 else "the others"
        text += f", and has no more strength of its own than {others}"
    return [reason(weakest, "Your yoga", f"{text}.")]


def build_text(facts: dict) -> dict:
    """Takes the facts. Gives the texts and drawings of the report."""
    yogas = facts["yogas"]
    told = {}
    answer = [answer_section(facts), raja_section(facts)]
    if yogas:
        # Right after the key points: each yoga in one line, with its dates,
        # and then the short key to the numbers of the book.
        answer.insert(0, glance_section(facts))
        answer.insert(1, numbers_section())
        answer.append(ranking_section(facts))

    each = [web_section(facts)]
    for number, yoga in enumerate(yogas, start=1):
        each.append(yoga_section(facts, yoga, number, told))
    if facts["karaka"]:
        each.append(karaka_section(facts, told))
    if facts["has_kemadruma"]:
        each.append(kemadruma_section(facts))
    if facts["popular_gajakesari"]:
        each.append(popular_section())

    # "told" has to be filled in the order in which the reader meets the
    # planets. Without yogas, the planets come before the periods.
    carriers = None
    if not yogas:
        carriers = carriers_section(facts, told)
    waking = [wake_section(facts)]
    passes = sky_passes_section(facts)
    if passes:
        waking.append(passes)
    waking.append(chapters_section(facts))
    periods = periods_section(facts, told)
    if periods:
        waking.append(periods)
    if carriers is None:
        carriers = carriers_section(facts, told)

    ground = [near_section(facts), carriers, ground_section(facts)]
    if facts["not_found"]:
        ground.append(not_found_section(facts))

    if yogas:
        own = [
            *chapter("Your yogas, one by one", each),
            *chapter("When each one wakes up", waking),
            *chapter("Nearly there, and your best ground", ground),
        ]
    else:
        # Without yogas, the planets and houses are the heart of the book.
        own = [
            *chapter("What your chart has instead", each + ground),
            *chapter("When your planets wake up", waking),
        ]

    how = HOW_SCORED if yogas else HOW_SCORED_WITHOUT
    shared, drawings = shared_chapters(facts["book"], how)
    for part in shared.values():
        fit_shared_sections(facts, part)
    fits, more = fits_chapter(facts)
    sections = [
        *chapter(ANSWER, answer), *shared["foundations"], *own,
        *shared["when"], *fits, *shared["planets"], *shared["houses"],
        *shared["year"], *shared["questions"],
        *remedies_chapter("yogas", facts["book"], yoga_reasons(facts)),
        *chapter(METHOD, [method_section(), dates_method_section()]),
    ]
    return {
        "highlight": build_highlight(facts),
        "key_points": key_points(facts),
        "focus": focus_planets(facts),
        "graphic": build_graphic(facts),
        "more_graphics": own_drawings(facts) + drawings + more,
        "sections": sections,
    }


REPORT = ReportType(
    id="yogas",
    icon="spark",
    title="Kundli Yogas Report",
    subtitle="The special combinations already in your chart, ranked by power, "
             "and when each one wakes up",
    group="Self & Destiny",
    promise="The special combinations you have, ranked by power, with dates.",
    details="Every yoga we find, Raja yoga or not: the planets that form it, "
            "how common it is, a power score, and the dates on which it wakes "
            "up. About 4 in 10 charts have no Raja yoga. The report then says "
            "so, and shows what yours has instead.",
    calculated="the yogas, their power scores, how common they are, what is "
               "nearly complete, and the dasha periods and transits that wake "
               "them up",
    # The median of 15 random charts is 60 (50 to 66, by the number of
    # yogas); the sample has 65.
    pages=61,
    graphics=18,
    inside=(
        "Every yoga we find, ranked by power",
        "How many are Raja yogas, possibly none",
        "Wake-up dates for each yoga",
        "What is nearly complete in your chart",
        "Roles and settings that fit you",
    ),
    calculate=calculate,
    build_text=build_text,
    full_price=MIDDLE_PRICE,
)
