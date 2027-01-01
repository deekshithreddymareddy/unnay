"""Paid report: the Career Report (5 Years).

Rules, with their sources (BPHS is Brihat Parashara Hora Shastra, PD is
Phaladeepika). The points are our own weighting.

1. Each planet earns points for its links to career (career_links).
2. Each of 60 months, starting with the month the report is made in, gets 0 to
   10 points: up to 5 for the links of the two running dasha lords, up to 2 for
   their condition, and small amounts for where Jupiter and Saturn pass.
3. The best and the quietest six months are read from those scores. The text
   names them in the words of timing_words.py: each month is stronger,
   ordinary or quieter for this person (thirds of their own range).
4. "Your plans, dated" (modern method, from the house meanings of BPHS 11):
   a new job or role looks at the 10th and 6th lords, further study at the
   4th, 5th and 9th lords and Jupiter in the 5th or 9th from the Moon, and a
   raise at the 2nd and 11th lords and Jupiter in the 10th or 11th from the
   lagna. Rahu and Ketu rule no sign, so they are never one of these lords.

The D10 chart has its own section (BPHS 6.13-14 and 7.1-8). It gives no points.
"""

import re
from datetime import datetime

from ..chart import Chart
from ..chart_rules import (
    LIFE_AREAS, aspects_house, condition, condition_text, lord_of_house,
    planets_in_house, points_word, reaches_sign, same_sign, sign_of_house,
    sign_of_planet, sign_on_date, strength_total,
)
from ..constants import PLANET_NAMES, RASHIS, SIGN_LORDS, SIGNS
from ..dasha import pratyantardashas
from ..dashamsa import calculate_dashamsa
from ..meanings.lord_in_house import LORD_IN_HOUSE
from ..meanings.nakshatras import NAKSHATRA_MEANINGS
from ..meanings.planet_in_house import PLANET_IN_HOUSE
from ..meanings.planet_in_sign import PLANET_IN_SIGN
from ..meanings.sentence_tags import (
    BACK_REFERENCES, pick, split_sentences, tags_of,
)
from ..meanings.transits import FROM_LAGNA, FROM_MOON
from ..navamsa import navamsa_sign_index
from ..planet_rules import count_houses, join_words
from ..question_strength import SCORED_PLANETS
from ..spouse_timing import NODES, Link, Month, ordinal
from ..topic_timing import ScoredMonth, Timing, make_stretch, one_decimal
from .base import (
    WORK_PRICE, ReportType, age_on, chapter, dates_text, join_reasons,
    local_month, pick_focus, section, start_with_the, with_the,
)
from .book import (
    FITS, date_line, longer_period, no_link_words, shared_chapters,
    sign_name, unscored_place,
)
from .book_facts import book_facts, day_text, month_limits
from .career_service import PAST_EXAMS_AGE, service_facts, service_section
from .checks import count_words
from .remedies import remedies_chapter
from .scenes import bars_scene
from .support import Again, support_point
from .timing_words import (
    NEAR_MONTHS, TINY, age_text, as_high_line, band_in, from_to, full_name, is_even,
    lead_is_clear, low_support_line, maha_change_points, nearest_is_the_top,
    nearest_stretch, next_year_line, number_text, overlaps, rivals,
    sooner_note, span_is_wider, span_places, strongest_is_soon,
    ties_in_span, window_roles,
)
from .topics.career import TOPIC

YEARS = 5
MONTHS = YEARS * 12
WINDOW = 6  # months
GAP = 6  # months between the best and the second window

# --- Points for a planet's links to career ---
HOUSE_LORD_LINKS = {
    10: (4, "career"),  # BPHS 11.11
    11: (2, "gains"),  # BPHS 11.12
    1: (2, "self"),  # BPHS 21.22
    2: (1, "income"),  # BPHS 11.3
    9: (1, "good fortune"),  # BPHS 11.10
}
MOON_TENTH_LORD = 2  # PD 5.1
SITS_IN_TENTH = 3  # PD 5.1
SITS_WITH_TENTH_LORD = 2  # BPHS 21.4
ASPECTS_TENTH = 1  # BPHS 11.14
NATURAL_CAREER_PLANETS = ("Sun", "Mercury", "Jupiter", "Saturn")  # PD 15.17
NATURAL_POINTS = 1

# --- Points for a month ---
DASHA_MOST = 5
MAHADASHA_SHARE = 0.4
ANTARDASHA_SHARE = 0.6
CONDITION_POINTS = {"strong": 2, "medium": 1, "weak": 0}
# Houses counted from the Moon (PD 26.2 and 26.22-23).
JUPITER_HELPS = (2, 5, 7, 9, 11)
SATURN_HELPS = (3, 6, 11)
SATURN_SLOWS = (12, 1, 2, 4, 8)
MOON_TRANSIT_POINTS = 1
TOUCH_POINTS = 0.5  # over the 10th house or its lord; modern practice

SUPPORTIVE_FROM = 5.5
STEADY_FROM = 2.5
# A year this much above or below the average month is a year to push or a
# building year (our own wording, like the bands of timing_words.py).
YEAR_MARGIN = 0.5

# --- Your plans, dated (modern method; houses from BPHS 11.3-12) ---
# Points for one month: the antardasha lord rules one of the plan's houses,
# the pratyantardasha lord does, or the plan's own sign in the sky is there.
PLAN_ANTAR_POINTS = 2
PLAN_PART_POINTS = 1
PLAN_SKY_POINTS = 1
PLANS = (
    {
        "id": "job", "name": "A new job or role", "short": "a new job",
        # BPHS 11.11 (10th: career) and 11.7 (6th: service, daily work).
        "houses": {10: "career", 6: "daily work"},
        # A step that needs the general support for work too: windows and
        # best months in quieter months come after the others.
        "quiet_suits": False,
    },
    {
        "id": "study", "name": "Further study, such as a degree or course",
        "short": "further study",
        # BPHS 11.5 (4th: education), 11.6 (5th: learning), 11.10 (9th:
        # higher learning).
        "houses": {4: "education", 5: "learning", 9: "higher learning"},
        # Jupiter in these signs from the Moon (PD 26.2: good places).
        "jupiter_from_moon": (5, 9),
        # The book says quieter months suit learning and preparation.
        "quiet_suits": True,
    },
    {
        "id": "raise", "name": "Asking for a raise or promotion",
        "short": "a raise",
        # BPHS 11.3 (2nd: income) and 11.12 (11th: gains).
        "houses": {2: "income", 11: "gains"},
        # Jupiter over these houses from the lagna (modern practice).
        "jupiter_from_lagna": (10, 11),
        "quiet_suits": False,
    },
)
# The note in the "Why" column when the best months of a window are all
# quieter months for work as a whole, by whether quiet suits the plan.
QUIET_NOTES = {
    False: "These months are quieter for work as a whole, so they suit "
           "preparing this step more than taking it",
    True: "These months are quieter for work as a whole, which leaves room "
          "for study",
}
# Why a month of the strongest stretch counts for a new job.
STRETCH_REASON = "your strongest stretch for work"
NEXT_MONTHS = 12  # a plan's best months further away get a nearer date too
# A plan whose best window is open already, or ends within this many
# months, gets a later one too, which begins this many months after the
# current month or later.
LATER_FROM = 2
# A window of the next twelve months that covers this many of them names
# only its peak, because the whole year says nothing.
WHOLE_YEAR = 11
MOST_PARTS = 4  # pratyantardashas named in one year
# A change of sign belongs to the month in whose middle the planet stands in
# the new sign, so its real day lies at most about this many months away.
ENTRY_NEAR = 1.1

# --- Points for the fields of work (PD 5.1-8) ---
FIELD_FROM_LAGNA = 4
FIELD_FROM_MOON = 2
FIELD_FROM_SUN = 1
FIELD_IN_TENTH = 3
FIELD_TENTH_LORD = 2
FIELD_ASPECTS_TENTH = 1

# Broad families of work in the words of today. The report on business or
# job uses them, and names no old book for them.
FIELDS = {
    "Sun": "government, administration and medicine",
    "Moon": "food, farming, textiles and care work",
    "Mars": "engineering, defence, land and metals",
    "Mercury": "writing, accounts, software and communication",
    "Jupiter": "teaching, law, finance and advice",
    "Venus": "arts, fashion, design and vehicles",
    "Saturn": "construction, manufacturing and operations",
}

# What Phaladeepika 5.2-8 itself names for each planet, checked against the
# translations of V. Subrahmanya Sastri and G. S. Kapoor. Every text marked
# "the old book" uses these words and nothing newer. Each verse names more
# than fits in a line: these are its trades that still read fairly today
# (the verses also list gambling, theft and the like, which are left out).
OLD_FIELDS = {
    "Sun": "medicine, metals, wool and service under a ruler",
    "Moon": "farming, cattle, goods from the water and trade in cloth",
    "Mars": "metals, land, gold, weapons, cooking and bold ventures",
    "Mercury": "poetry, writing, clerical work, astrology and sacred study",
    "Jupiter": "sacred study, teaching, a ruler's favour and lending money",
    "Venus": "music, dance, silver, scents, ornaments and fine cloth",
    "Saturn": "hard physical work, loads, wood, sculpture, roots and fruits",
}

# How each planet tends to colour working life, and one sensible step.
WORK_THEMES = {
    "Sun": ("responsibility, visibility and contact with people in charge",
            "take the lead on one task that others can see"),
    "Moon": ("people, care and changing routines",
             "stay close to the people you serve and listen for what they "
             "need"),
    "Mars": ("energy, competition and quick decisions",
             "start the project you have been putting off, and keep arguments "
             "short"),
    "Mercury": ("learning, writing, numbers and contacts",
                "finish a course, improve your profile and write to people"),
    "Jupiter": ("growth, guidance and trust",
                "ask a senior person for advice, or teach what you know"),
    "Venus": ("cooperation, design and good relations",
              "work in a pair, and polish how your work looks"),
    "Saturn": ("duty, structure and slow, lasting results",
               "build a steady routine and finish what is pending"),
    "Rahu": ("new fields, technology and unusual openings",
             "try something new in a small way, and check the details before "
             "you sign"),
    "Ketu": ("focus, research and letting go of what no longer fits",
             "go deeper into one skill instead of adding many"),
}

# Where the 10th lord sits shows where work draws its support from.
TENTH_LORD_IN_HOUSE = {
    1: "your work and your personality are closely tied, and people tend to "
       "come to you because of who you are",
    2: "work is tied to income, speech and family, so fair pay and clear words "
       "matter a lot to you",
    3: "work grows through your own effort, messages, short trips and new "
       "skills",
    4: "work may be linked with home, property, vehicles or your home town, "
       "and you do best with a settled base",
    5: "work grows through ideas, study and creativity, and you like to leave "
       "your own mark on it",
    6: "work grows through service, daily discipline and solving problems "
       "that others avoid",
    7: "work grows through partners, clients and dealing with the public",
    8: "work may go through changes and may involve research, or handling "
       "other people's money",
    9: "work is helped by teachers, higher learning, travel and good advice",
    10: "work has a firm place at the centre of your life",
    11: "work is tied to networks, friends and large groups, and effort tends "
        "to turn into gains",
    12: "work may take you to distant places, large institutions or tasks "
        "behind the scenes",
}

# The sign on the 10th house describes the style of work.
STYLE_BY_SIGN = (
    "quick, direct and happiest when starting things",
    "steady, practical and careful with money",
    "curious, talkative and good at doing two things at once",
    "caring, protective and tuned in to people's moods",
    "proud, creative and ready to take the front seat",
    "precise, helpful and good at improving a process",
    "fair, polite and good at bringing two sides together",
    "private, determined and able to go deep",
    "open, honest and guided by a larger purpose",
    "ambitious, patient and respectful of structure",
    "original, independent and interested in the common good",
    "imaginative, flexible and kind",
)

# Modern roles for the old families of work above: our own reading of them
# for today's work, not a part of Phaladeepika.
MODERN_FIELDS = {
    "Sun": "management, government and leadership roles",
    "Moon": "HR, customer-facing work, food and care",
    "Mars": "engineering, technical teams, sales targets and real estate",
    "Mercury": "data, analytics, software, writing and trade",
    "Jupiter": "finance, banking, advisory work, law and teaching",
    "Venus": "brand, marketing, design, media and client relations",
    "Saturn": "operations, logistics, process and large organisations",
}

# The absolute levels, as the shared chapters call them. The text speaks in
# bands instead (stronger, ordinary, quieter for this person).
SHARED_LEVELS = {
    "supportive": "good", "steady": "steady", "patient": "careful",
}
# The look of a month in the drawing of five years, by its band. The names
# are those of the drawing's styles; the legend gives the words.
BAND_LOOKS = {
    "stronger": "supportive", "ordinary": "steady", "quieter": "patient",
}
MONTH_LEGEND = (
    {"look": "month-supportive", "label": "Your stronger months"},
    {"look": "month-steady", "label": "Your ordinary months"},
    {"look": "month-patient", "label": "Your quieter months"},
)
# A year compared with the average month: (short label, in a sentence).
YEAR_KINDS = {
    "above": ("push", "a year to push"),
    "usual": ("steady work", "a year of steady work"),
    "below": ("build and learn", "a building year"),
}


# --- Calculation -----------------------------------------------------------

def career_links(chart: Chart) -> dict[str, list[Link]]:
    """Takes a chart. Gives each planet's links to career, with points.

    The text of a link goes on after the name of the planet, such as "rules
    your 10th house of career".
    """
    links = {}
    for name in PLANET_NAMES:
        links[name] = []

    for house, (points, meaning) in HOUSE_LORD_LINKS.items():
        lord = lord_of_house(chart, house)
        links[lord].append(Link(
            points, f"rules your {ordinal(house)} house of {meaning}"
        ))

    tenth_from_moon = (sign_of_planet(chart, "Moon") + 9) % 12
    moon_lord = SIGN_LORDS[tenth_from_moon]
    links[moon_lord].append(Link(
        MOON_TENTH_LORD, "rules the 10th house counted from your Moon"
    ))

    tenth_lord = lord_of_house(chart, 10)
    for name in PLANET_NAMES:
        if chart.planets[name].house == 10:
            links[name].append(Link(SITS_IN_TENTH, "sits in your 10th house"))
        elif aspects_house(chart, name, 10):
            links[name].append(Link(ASPECTS_TENTH, "aspects your 10th house"))
        if same_sign(chart, name, tenth_lord):
            links[name].append(Link(
                SITS_WITH_TENTH_LORD, "sits with your 10th lord"
            ))

    for name in NATURAL_CAREER_PLANETS:
        links[name].append(Link(
            NATURAL_POINTS, "is one of the natural planets of work"
        ))

    add_node_links(chart, links)
    return links


def link_total(links: list[Link]) -> float:
    """Takes a planet's links. Gives the sum of their points."""
    total = 0
    for link in links:
        total += link.points
    return total


def node_acts_for(
    chart: Chart, links: dict[str, list[Link]], node: str
) -> tuple[str, str]:
    """Takes Rahu or Ketu. Gives the planet it acts for, and why.

    That is the best linked planet in the same sign, or the lord of the sign
    if they sit alone (BPHS 34.16, adapted).
    """
    companions = []
    for name in SCORED_PLANETS:
        if same_sign(chart, name, node):
            companions.append(name)
    if companions:
        best = max(companions, key=lambda name: link_total(links[name]))
        return best, "which shares its sign"
    return SIGN_LORDS[sign_of_planet(chart, node)], "the lord of its sign"


def add_node_links(chart: Chart, links: dict[str, list[Link]]) -> None:
    """Adds half the points of the planet that Rahu and Ketu act for."""
    for node in NODES:
        acts_for, reason = node_acts_for(chart, links, node)
        points = link_total(links[acts_for]) / 2
        if points:
            links[node].append(Link(
                points, f"acts for {with_the(acts_for)}, {reason}"
            ))


def transit_facts(chart: Chart, planet: str, moment: datetime) -> dict:
    """Takes Jupiter or Saturn and a date. Gives its points and what it does."""
    sky_sign = sign_on_date(planet, moment)
    from_moon = count_houses(sign_of_planet(chart, "Moon"), sky_sign)
    helps = JUPITER_HELPS
    slows = ()
    if planet == "Saturn":
        helps = SATURN_HELPS
        slows = SATURN_SLOWS

    points = 0
    effect = "neutral"
    if from_moon in helps:
        points += MOON_TRANSIT_POINTS
        effect = "helps"
    elif from_moon in slows:
        points -= MOON_TRANSIT_POINTS
        effect = "slows"

    touches = ""
    tenth_lord = lord_of_house(chart, 10)
    lord_words = tenth_lord
    if planet == tenth_lord:
        lord_words = "its own place at birth"
    targets = (
        (sign_of_house(chart, 10), "your 10th house"),
        (sign_of_planet(chart, tenth_lord),
         f"the sign of your 10th lord, {lord_words}"),
    )
    for target_sign, target_name in targets:
        if touches:
            continue
        if sky_sign == target_sign:
            touches = f"{planet} passes through {target_name}"
        elif reaches_sign(planet, sky_sign, target_sign):
            touches = f"{planet} aspects {target_name}"
    if touches:
        points += TOUCH_POINTS
    return {
        "points": points, "effect": effect, "from_moon": from_moon,
        "touches": touches, "sign": SIGNS[sky_sign],
    }


def level_of(score: float) -> str:
    """Takes a score, 0 to 10. Gives "supportive", "steady" or "patient"."""
    if score >= SUPPORTIVE_FROM:
        return "supportive"
    if score >= STEADY_FROM:
        return "steady"
    return "patient"


def score_months(chart: Chart, now: datetime) -> list[dict]:
    """Takes a chart. Gives 60 months from this month on, with their scores."""
    links = career_links(chart)
    totals = {}
    for name in PLANET_NAMES:
        totals[name] = link_total(links[name])
    best = max(totals.values())

    first = local_month(chart, now)
    months = []
    for offset in range(MONTHS):
        month = first + offset
        score = 0
        # The same points again, by where they come from. The text uses them
        # to say why a time is better or quieter.
        parts = {"links": 0, "condition": 0}
        lords = None
        is_new = False  # True for the first month of an antardasha
        begins = None
        ends = None
        running = chart.dasha.at(month.middle)
        if running:
            lords = (running[0].lord, running[1].lord)
            is_new = bool(months) and months[-1]["lords"] != lords
            begins = local_month(chart, running[1].start)
            ends = local_month(chart, running[1].end)
            for lord, share in zip(lords, (MAHADASHA_SHARE, ANTARDASHA_SHARE)):
                link_points = DASHA_MOST * share * totals[lord] / best
                condition_points = (
                    share * CONDITION_POINTS[condition(chart, lord)]
                )
                score += link_points
                score += condition_points
                parts["links"] += link_points
                parts["condition"] += condition_points
        jupiter = transit_facts(chart, "Jupiter", month.middle)
        saturn = transit_facts(chart, "Saturn", month.middle)
        score += jupiter["points"] + saturn["points"]
        parts["jupiter"] = jupiter["points"]
        parts["saturn"] = saturn["points"]
        # One decimal, so that the label always fits the number on the page.
        score = round(max(0, min(10, score)), 1)
        months.append({
            "month": month, "score": score, "level": level_of(score),
            "lords": lords, "is_new": is_new, "begins": begins, "ends": ends,
            "jupiter": jupiter, "saturn": saturn, "parts": parts,
        })
    return months


def average(months: list[dict]) -> float:
    """Takes some months. Gives their average score with one decimal."""
    total = 0
    for month in months:
        total += month["score"]
    return one_decimal(total / len(months))


def equal_stretches(
    months: list[dict], sums: list[float], start: int, allowed: list[int]
) -> dict:
    """Takes a stretch by its start. Gives the others with the same total.

    sums has the total of every stretch, and allowed the starts to look at.
    "shared" is True if there is any. "longer" holds dates if the stretch can
    move on without a loss: any six months between them are just as good.
    "others" lists the dates of equal stretches further away, none of which
    overlap.
    """
    shared = False
    for other in allowed:
        if other != start and sums[other] == sums[start]:
            shared = True
    last = start
    while last + 1 in allowed and sums[last + 1] == sums[start]:
        last += 1
    longer = ""
    if last > start:
        longer = (
            f"{months[start]['month']} and "
            f"{months[last + WINDOW - 1]['month']}"
        )
    others = []
    for other in allowed:
        if sums[other] == sums[start] and other - last >= WINDOW:
            others.append(
                f"{months[other]['month']} to "
                f"{months[other + WINDOW - 1]['month']}"
            )
            last = other
    return {"shared": shared, "longer": longer, "others": others}


def find_stretches(months: list[dict]) -> dict:
    """Takes the 60 months. Gives the best, second and quietest six months.

    Of equal stretches the earliest one is taken, and the others are named.
    """
    sums = []
    for start in range(len(months) - WINDOW + 1):
        total = 0
        for month in months[start:start + WINDOW]:
            total += month["score"]
        sums.append(round(total, 1))

    best = sums.index(max(sums))
    quietest = sums.index(min(sums))
    second = None
    far_from_best = []
    for start, total in enumerate(sums):
        if abs(start - best) < WINDOW + GAP:
            continue
        far_from_best.append(start)
        if second is None or total > sums[second]:
            second = start

    all_starts = list(range(len(sums)))
    result = {}
    for name, start, allowed in (
        ("best", best, all_starts), ("second", second, far_from_best),
        ("quietest", quietest, all_starts),
    ):
        inside = months[start:start + WINDOW]
        result[name] = {
            "start": start,
            "months": inside,
            "dates": f"{inside[0]['month']} to {inside[-1]['month']}",
            "average": average(inside),
            "equal": equal_stretches(months, sums, start, allowed),
        }
    return result


def dasha_spans(months: list[dict]) -> list[dict]:
    """Takes some months. Gives the antardashas in them, with dates.

    The scores use the middle of each month. The dates here are the months in
    which the antardasha really begins and ends. They are cut off at the first
    and the last of the given months if it runs on before or after them.
    """
    spans = []
    for month in months:
        if month["lords"] is None:
            continue
        if spans and spans[-1]["lords"] == month["lords"]:
            continue
        first = month["begins"]
        if first - months[0]["month"] < 0 and not month["is_new"]:
            first = months[0]["month"]
        last = month["ends"]
        if last - months[-1]["month"] > 0:
            last = months[-1]["month"]
        spans.append({
            "lords": month["lords"], "first": first, "last": last,
            "dates": dates_text(first, last),
        })
    return spans


def score_fields(chart: Chart) -> list[dict]:
    """Takes a chart. Gives the seven planets with their points for work."""
    points = {}
    reasons = {}
    for name in SCORED_PLANETS:
        points[name] = 0
        reasons[name] = []

    starts = (
        ("the lagna", chart.lagna.point.sign_index, FIELD_FROM_LAGNA),
        ("the Moon", sign_of_planet(chart, "Moon"), FIELD_FROM_MOON),
        ("the Sun", sign_of_planet(chart, "Sun"), FIELD_FROM_SUN),
    )
    for start_name, start_sign, worth in starts:
        tenth_lord = SIGN_LORDS[(start_sign + 9) % 12]
        longitude = chart.planets[tenth_lord].point.longitude
        d9_sign = navamsa_sign_index(longitude)
        planet = SIGN_LORDS[d9_sign]
        points[planet] += worth
        reasons[planet].append(
            f"{tenth_lord}, lord of the 10th from {start_name}, is in "
            f"{SIGNS[d9_sign]} in D9, which {planet} rules "
            f"({points_word(worth)})"
        )

    for name in SCORED_PLANETS:
        if chart.planets[name].house == 10:
            points[name] += FIELD_IN_TENTH
            reasons[name].append(
                f"{name} sits in your 10th house "
                f"({points_word(FIELD_IN_TENTH)})"
            )
        if lord_of_house(chart, 10) == name:
            points[name] += FIELD_TENTH_LORD
            reasons[name].append(
                f"{name} rules your 10th house "
                f"({points_word(FIELD_TENTH_LORD)})"
            )
        if aspects_house(chart, name, 10):
            points[name] += FIELD_ASPECTS_TENTH
            reasons[name].append(
                f"{name} aspects your 10th house "
                f"({points_word(FIELD_ASPECTS_TENTH)})"
            )

    rows = []
    for name in SCORED_PLANETS:
        rows.append({
            "planet": name, "points": points[name], "reasons": reasons[name],
            "strength": strength_total(chart, name),
        })
    # With equal points, the stronger planet comes first.
    rows.sort(key=lambda row: (row["points"], row["strength"]), reverse=True)
    return rows


def dashamsa_facts(chart: Chart) -> dict:
    """Takes a chart. Gives the lagna, its lord and two houses of D10."""
    dashamsa = calculate_dashamsa(chart)
    lagna = dashamsa.lagna_sign_index
    tenth_sign = (lagna + 9) % 12
    houses = {}
    for planet in dashamsa.planets:
        houses[planet.name] = planet.house
    in_first = []
    in_tenth = []
    for name in PLANET_NAMES:
        if houses[name] == 1:
            in_first.append(name)
        if houses[name] == 10:
            in_tenth.append(name)
    lord = SIGN_LORDS[lagna]
    return {
        "lagna": lagna, "lord": lord, "lord_house": houses[lord],
        "in_first": in_first, "in_tenth": in_tenth,
        "tenth_sign": tenth_sign, "tenth_lord": SIGN_LORDS[tenth_sign],
    }


def add_bands(months: list[dict]) -> None:
    """Gives each month its band for this person: "stronger", "ordinary" or
    "quieter", the third of the range between their lowest and highest month
    (timing_words.band_in). The score itself does not change.
    """
    scores = [month["score"] for month in months]
    low, high = min(scores), max(scores)
    for month in months:
        month["band"] = band_in(low, high, month["score"])


def year_kind(months: list[dict], year_average: float) -> str:
    """Takes the 60 months and the average of one year. Gives "above",
    "usual" or "below" for this person.

    A year is "above" when its average is at least YEAR_MARGIN above the
    average month, or above it and in the top third of the range of the
    months (their band). It is "below" when it is at least YEAR_MARGIN under
    the average month, or under it and in the bottom third. Our own wording,
    like timing_words.py.
    """
    scores = [month["score"] for month in months]
    band = band_in(min(scores), max(scores), year_average)
    change = year_average - average(months)
    if change >= YEAR_MARGIN - TINY or (band == "stronger" and change > TINY):
        return "above"
    if change <= -YEAR_MARGIN + TINY or (band == "quieter" and change < -TINY):
        return "below"
    return "usual"


def all_parts(chart: Chart, months: list[dict]) -> list[dict]:
    """Takes the 60 months. Gives every pratyantardasha that touches them.

    Each has the lords of its three levels, its start and end as moments and
    as days at the birth place, and the months in which it begins and ends.
    """
    begin, _ = month_limits(chart, months[0]["month"])
    _, end = month_limits(chart, months[-1]["month"])
    rows = []
    for maha in chart.dasha.mahadashas:
        if maha.end <= begin or maha.start >= end:
            continue
        for antar in maha.antardashas:
            if antar.end <= begin or antar.start >= end:
                continue
            for part in pratyantardashas(maha, antar, chart.dasha.year_days):
                if part.end <= begin or part.start >= end:
                    continue
                rows.append({
                    "maha": maha.lord, "antar": antar.lord, "lord": part.lord,
                    "start": part.start, "end": part.end,
                    "first": local_month(chart, part.start),
                    "last": local_month(chart, part.end),
                    "start_text": day_text(chart, part.start),
                    "end_text": day_text(chart, part.end),
                })
    return rows


def part_at(parts: list[dict], moment: datetime) -> str | None:
    """Takes the pratyantardashas and a moment. Gives the lord of the one
    that runs then, or None.
    """
    for part in parts:
        if part["start"] <= moment < part["end"]:
            return part["lord"]
    return None


def add_month_details(months: list[dict], parts: list[dict]) -> None:
    """Gives each month the lord of its pratyantardasha (in the middle of
    the month, like the score) and the signs that Jupiter and Saturn move
    into since the month before.
    """
    before = None
    for month in months:
        month["part"] = part_at(parts, month["month"].middle)
        month["changes"] = []
        for key, planet in (("jupiter", "Jupiter"), ("saturn", "Saturn")):
            if before and before[key]["sign"] != month[key]["sign"]:
                month["changes"].append((planet, month[key]["sign"]))
        before = month


def house_list(houses: list[int], meanings: dict[int, str]) -> str:
    """Takes houses that one planet rules for a plan. Gives "lord of your
    10th house (career)" or "lord of your 5th (learning) and 9th (higher
    learning) houses".
    """
    if len(houses) == 1:
        house = houses[0]
        return f"lord of your {ordinal(house)} house ({meanings[house]})"
    names = []
    for house in houses:
        names.append(f"{ordinal(house)} ({meanings[house]})")
    return f"lord of your {join_words(names)} houses"


def plan_month(
    chart: Chart, plan: dict, lords: dict[str, list[int]], month: dict,
    in_best: bool,
) -> dict:
    """Takes one plan and one month. Gives its points and their reasons.

    The antardasha lord gives PLAN_ANTAR_POINTS when it rules a house of the
    plan, the pratyantardasha lord PLAN_PART_POINTS. A new job gets
    PLAN_SKY_POINTS inside the strongest stretch, study when Jupiter is in
    the 5th or 9th sign from the Moon, a raise when Jupiter is in the 10th or
    11th sign from the lagna. "antar" is the antardasha lord when it rules
    a house of the plan, else None, and "part" the same for the
    pratyantardasha lord.
    """
    points = 0
    reasons = []
    antar = None
    part = None
    if month["lords"] and month["lords"][1] in lords:
        antar = month["lords"][1]
        points += PLAN_ANTAR_POINTS
        reasons.append(
            f"the antardasha of {with_the(antar)}, "
            f"{house_list(lords[antar], plan['houses'])}"
        )
    if month["part"] in lords:
        part = month["part"]
        points += PLAN_PART_POINTS
        reasons.append(
            f"a short period of {with_the(part)}, "
            f"{house_list(lords[part], plan['houses'])}"
        )
    jupiter = SIGNS.index(month["jupiter"]["sign"])
    from_moon = count_houses(sign_of_planet(chart, "Moon"), jupiter)
    from_lagna = count_houses(chart.lagna.point.sign_index, jupiter)
    if from_moon in plan.get("jupiter_from_moon", ()):
        points += PLAN_SKY_POINTS
        reasons.append(f"Jupiter in the {ordinal(from_moon)} sign from your "
                       "Moon")
    if from_lagna in plan.get("jupiter_from_lagna", ()):
        points += PLAN_SKY_POINTS
        reasons.append(f"Jupiter over your {ordinal(from_lagna)} house")
    if plan["id"] == "job" and in_best:
        points += PLAN_SKY_POINTS
        reasons.append(STRETCH_REASON)
    return {
        "points": points, "reasons": reasons, "antar": antar, "part": part,
    }


def runs_where(rows: list[dict], key) -> list[tuple[int, int]]:
    """Takes the points of a plan and a key for each month (None for a month
    that does not count). Gives (first, last) of every run of months in a
    row with the same key.
    """
    runs = []
    start = None
    for place in range(len(rows) + 1):
        value = key(rows[place]) if place < len(rows) else None
        if start is not None and value != key(rows[start]):
            runs.append((start, place - 1))
            start = None
        if start is None and value is not None:
            start = place
    return runs


def peak_of(rows: list[dict], first: int, last: int) -> tuple[int, int] | None:
    """Takes a window of a plan. Gives the run of months inside it with the
    most points, or None when all its months have the same points.

    The current month alone is never the peak of a window that goes on after
    it: it may be nearly over (place 0 is the month the report is made in).
    Of several runs with the most points, the longest is taken, then the
    earliest.
    """
    top = max(row["points"] for row in rows[first:last + 1])
    if all(row["points"] == top for row in rows[first:last + 1]):
        return None
    chosen = None
    for start, end in runs_where(
        rows[first:last + 1], lambda row: True if row["points"] == top else None
    ):
        start, end = start + first, end + first
        if (start, end) == (0, 0):
            continue
        if chosen is None or end - start > chosen[1] - chosen[0]:
            chosen = (start, end)
    return chosen


def plan_windows(rows: list[dict], months: list[dict]) -> list[dict]:
    """Takes the points of a plan for each month. Gives its windows, best
    first.

    A window is a run of months in which a lord of the plan holds the
    antardasha (it has PLAN_ANTAR_POINTS in each month), or else a run of
    months with points from a pratyantardasha or from the sky alone. A
    window that ends in the current month is left out, because it can no
    longer be used. Windows of an antardasha come first; then those with the
    most points in their peak, a higher average month score, and the
    earliest.
    """
    found = []
    for first, last in runs_where(rows, lambda row: row["antar"]):
        found.append({"first": first, "last": last,
                      "antar": rows[first]["antar"]})
    for first, last in runs_where(
        rows,
        lambda row: True if row["points"] and row["antar"] is None else None,
    ):
        found.append({"first": first, "last": last, "antar": None})
    windows = []
    for window in found:
        first, last = window["first"], window["last"]
        if last == 0:
            continue
        window["top"] = max(row["points"] for row in rows[first:last + 1])
        window["peak"] = peak_of(rows, first, last)
        window["average"] = average(months[first:last + 1])
        # The planet of the short period behind a window of one month.
        window["part"] = rows[first]["part"] if first == last else None
        windows.append(window)
    windows.sort(key=lambda window: (
        window["antar"] is None, -window["top"], -window["average"],
        window["first"],
    ))
    return windows


def first_window(
    windows: list[dict], low: int = 0, high: int = MONTHS
) -> dict | None:
    """Takes the windows of a plan, best first. Gives the best one that
    begins at place low or later and before high, or None.
    """
    for window in windows:
        if low <= window["first"] < high:
            return window
    return None


def clipped(rows: list[dict], window: dict, high: int) -> dict:
    """Takes a window of a plan. Gives it cut off before place high, with
    its peak found again inside the part that is left. "runs_to" keeps its
    real last place, so that the table can show where it really ends.
    """
    last = min(window["last"], high - 1)
    return {
        **window, "last": last, "runs_to": window["last"],
        "peak": peak_of(rows, window["first"], last),
    }


def whole_run(window: dict) -> dict:
    """Takes a window of a plan. Gives it with its real last place when it
    was cut off at the end of the next twelve months (clipped), else the
    window itself.
    """
    if window.get("runs_to", window["last"]) > window["last"]:
        return {**window, "last": window["runs_to"]}
    return window


def plan_facts(chart: Chart, months: list[dict], best_start: int) -> list:
    """Takes the 60 months. Gives the windows of each plan of PLANS (see
    plan_month and plan_windows): "best", the window with the most support;
    "next", a later window; "near", the best window of the next
    NEXT_MONTHS when the best one begins later. "next" is the best window
    that begins after the best one and at least LATER_FROM months after
    this month, named when the best one is open already or ends within
    LATER_FROM months. "only" is True in that case when no other month of
    the five years gets points for the plan.
    """
    result = []
    for plan in PLANS:
        lords = {}
        for house in plan["houses"]:
            lords.setdefault(lord_of_house(chart, house), []).append(house)
        rows = []
        for place, month in enumerate(months):
            in_best = best_start <= place < best_start + WINDOW
            rows.append(plan_month(chart, plan, lords, month, in_best))
        windows = plan_windows(rows, months)
        best = first_window(windows)
        later = None
        near = None
        only = False
        if best is not None and (
            best["first"] == 0 or best["last"] <= LATER_FROM
        ):
            # Open already, or over within LATER_FROM months: the reader
            # also gets the next window, which begins after it.
            later = first_window(
                windows, max(LATER_FROM, best["last"] + 1)
            )
            only = len(windows) == 1
        if best is not None and best["first"] >= NEXT_MONTHS:
            near = first_window(windows, 0, NEXT_MONTHS)
            if near is not None:
                near = clipped(rows, near, NEXT_MONTHS)
        result.append({
            "id": plan["id"], "name": plan["name"], "short": plan["short"],
            "rows": rows,
            "lords": lords, "best": best, "next": later, "near": near,
            "only": only,
        })
    return result


def score_effects(book: dict) -> None:
    """Gives the stays of Jupiter and Saturn in the shared chapters the
    effect that this report's score gives them (transit_facts), so that the
    cards and the drawing of the slow planets agree with the score.

    The shared rule calls Saturn slower in every sign that is not helpful;
    this score only in the 12th, 1st, 2nd, 4th and 8th from the Moon. Rahu
    and Ketu keep their shared effects: the score does not count them.
    """
    for planet, helps, slows in (
        ("Jupiter", JUPITER_HELPS, ()),
        ("Saturn", SATURN_HELPS, SATURN_SLOWS),
    ):
        for stay in book["slow"][planet]:
            effect = "neutral"
            if stay["from_moon"] in helps:
                effect = "helps"
            elif stay["from_moon"] in slows:
                effect = "slows"
            stay["effect"] = effect


def calculate(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the time. Gives all facts of the report."""
    months = score_months(chart, now)
    add_bands(months)
    parts = all_parts(chart, months)
    add_month_details(months, parts)
    years = []
    for number in range(YEARS):
        inside = months[number * 12:number * 12 + 12]
        years.append({
            "number": number + 1,
            "dates": f"{inside[0]['month']} to {inside[-1]['month']}",
            "average": average(inside),
            "kind": year_kind(months, average(inside)),
            "months": inside,
            "spans": dasha_spans(inside),
        })
    stretches = find_stretches(months)

    tenth_sign = sign_of_house(chart, 10)
    tenth_lord = lord_of_house(chart, 10)
    aspecting = []
    for name in PLANET_NAMES:
        if aspects_house(chart, name, 10):
            aspecting.append(name)
    conditions = {}
    for name in PLANET_NAMES:
        conditions[name] = {
            "level": condition(chart, name),
            "text": condition_text(chart, name),
        }
    links = career_links(chart)
    acts_for = {}
    for node in NODES:
        acts_for[node] = node_acts_for(chart, links, node)[0]
    facts = {
        "months": months,
        "years": years,
        "stretches": stretches,
        "parts": parts,
        "plans": plan_facts(chart, months, stretches["best"]["start"]),
        "lagna": chart.lagna.point.sign_index,
        "links": links,
        "acts_for": acts_for,
        "conditions": conditions,
        "fields": score_fields(chart),
        "service": service_facts(chart),
        "tenth_sign": tenth_sign,
        "tenth_lord": tenth_lord,
        "tenth_lord_house": chart.planets[tenth_lord].house,
        "tenth_lord_sign": SIGNS[sign_of_planet(chart, tenth_lord)],
        "in_tenth": planets_in_house(chart, 10),
        "aspecting_tenth": aspecting,
        "dashamsa": dashamsa_facts(chart),
        "book": book_facts(
            chart, now, TOPIC, shared_timing(months), links,
            again=Again(
                lambda other: shared_timing(score_months(other, now))
            ),
        ),
    }
    score_effects(facts["book"])
    add_card_lines(facts)
    return facts


def houses_ruled(lagna: int, planet: str) -> list[int]:
    """Takes the sign of the lagna and a planet. Gives the houses whose
    signs it rules: none for Rahu and Ketu, which rule no sign.
    """
    houses = []
    for house in range(1, 13):
        if SIGN_LORDS[(lagna + house - 1) % 12] == planet:
            houses.append(house)
    return houses


def lord_words(lagna: int, planet: str) -> str:
    """Takes a planet. Gives ", lord of your 11th house (gains, colleagues
    and networks)" with the career names of the houses, or "" for Rahu and
    Ketu.
    """
    names = []
    for house in houses_ruled(lagna, planet):
        names.append(f"{ordinal(house)} house ({work_area(house)})")
    if not names:
        return ""
    return f", lord of your {join_words(names)}"


def plans_in_month(facts: dict, place: int) -> str:
    """Takes a place in the 60 months. Gives the line on the plan windows
    it lies in, or "": "Your plans: month 2 of 5 in your window for a new
    job, one of its best."
    """
    texts = []
    for plan in facts["plans"]:
        for window in (plan["best"], plan["next"], plan["near"]):
            if window is None:
                continue
            if not window["first"] <= place <= window["last"]:
                continue
            # A window of the next twelve months counts its real length.
            length = whole_run(window)["last"] - window["first"] + 1
            text = (
                f"month {place - window['first'] + 1} of {length} in your "
                f"window for {plan['short']}"
            )
            if length == 1:
                text = f"the one month of your window for {plan['short']}"
            peak = window["peak"]
            if peak and peak[0] <= place <= peak[1]:
                text += ", one of its best"
            texts.append(text)
            break
    if not texts:
        return ""
    return f"Your plans: {'; '.join(texts)}."


def part_line(facts: dict, item: dict) -> str:
    """Takes a day on which a short period (pratyantardasha) begins, as the
    shared chapters list it. Gives the line with who leads it in this chart:
    "18 August, Mercury, lord of your 11th house (gains, colleagues and
    networks), takes over the short period: learning, numbers, contacts and
    clear messages." Rahu and Ketu rule no sign, so the planet they act for
    is named.
    """
    lord = item["planet"]
    who = f"{with_the(lord)}{lord_words(facts['lagna'], lord)},"
    if lord in NODES:
        who = (
            f"{lord}, which rules no sign and acts here for "
            f"{with_the(facts['acts_for'][lord])},"
        )
    longer = longer_period(item)
    if longer:
        return (
            f"{item['date']}, {who} takes over the {longer}, and the first "
            f"short period in it: {TOPIC.roles[lord].short}."
        )
    return (
        f"{item['date']}, {who} takes over the short period: "
        f"{TOPIC.roles[lord].short}."
    )


def add_card_lines(facts: dict) -> None:
    """Gives each of the twelve month cards of the shared chapters the plan
    windows of "Your plans, dated" that its month lies in
    (book["extra_dates"]). The lines on short periods get their lords in
    build_text (fuller_part_lines).
    """
    book = facts["book"]
    first = facts["months"][0]["month"]
    for row in book["year"]:
        place = row["month"] - first
        if 0 <= place < len(facts["months"]):
            plans = plans_in_month(facts, place)
            if plans:
                book["extra_dates"][row["month"]] = [plans]


def fuller_part_lines(facts: dict, item: dict) -> None:
    """Takes the shared section of the twelve month cards. Puts the line of
    part_line in the place of each shared line on a short period that
    begins, so that the card says which houses its planet rules.
    """
    book = facts["book"]
    for row, one_card in zip(book["year"], item["cards"]):
        fuller = {}
        for day in row["dates"]:
            if day["kind"] == "dasha":
                fuller[date_line(book, day)] = part_line(facts, day)
        for named in one_card["lists"]:
            if named["name"] == "Dates that matter":
                named["items"] = [fuller.get(line, line)
                                  for line in named["items"]]


def shared_timing(months: list[dict]) -> Timing:
    """Takes the 60 months. Gives them in the form of the shared chapters.

    The windows are those of this report, so all its chapters agree.
    """
    scored = []
    for month in months:
        scored.append(ScoredMonth(
            month["month"], month["score"], SHARED_LEVELS[month["level"]]
        ))
    stretches = find_stretches(months)
    windows = []
    for name in ("best", "second", "quietest"):
        windows.append(make_stretch(scored, stretches[name]["start"], WINDOW))
    return Timing(tuple(scored), *windows)


# --- Text ------------------------------------------------------------------

MOST_PARAGRAPH_WORDS = 60  # where sentences are joined
KEY_POINT_LENGTH = 120  # characters at most in one key point

# What a kind of year means, said once for each kind.
KIND_MEANING = {
    "above": "more parts of the chart point the same way than in your "
             "average year, so effort tends to be noticed sooner",
    "usual": "support stays close to your usual level, so results follow "
             "the work you put in",
    "below": "support is below your usual level, so the year suits building "
             "skills and preparing more than big moves",
}

# The last sentence of a year, tied to its highest month. {when} is "in
# March 2028" or "from June to August 2028".
YEAR_CLOSES = {
    "above": "If you plan one request this year, it has the most support "
             "{when}.",
    "usual": "The step that matters most to you this year has the most "
             "support {when}.",
    "below": "Even in a building year, support is highest {when}, so keep "
             "one small request for then.",
}


# Better words for a work chart than those in LIFE_AREAS.
D10_AREAS = {
    5: "study and creativity",
    12: "distant places and tasks behind the scenes",
}


def count_band(months: list[dict], band: str) -> int:
    """Takes some months and a band. Gives how many months have it."""
    number = 0
    for month in months:
        if month["band"] == band:
            number += 1
    return number


def capital(text: str) -> str:
    """Takes a text. Gives it with a capital first letter."""
    return text[0].upper() + text[1:]


def names_text(planets: list[str]) -> str:
    """Takes planets. Gives "the Sun, Mars and Venus"."""
    names = []
    for planet in planets:
        names.append(with_the(planet))
    return join_words(names)


def matching_spans(months: list[dict], matches: list[bool]) -> list[tuple]:
    """Takes some months, and True or False for each of them.

    Gives the first and last month of every unbroken run of True.
    """
    spans = []
    inside = False
    for month, match in zip(months, matches):
        if not match:
            inside = False
            continue
        if inside:
            spans[-1] = (spans[-1][0], month["month"])
        else:
            spans.append((month["month"], month["month"]))
        inside = True
    return spans


def when_text(spans: list[tuple]) -> str:
    """Takes spans. Gives "from June 2028 to May 2029 and in July 2029"."""
    texts = []
    for first, last in spans:
        if first == last:
            texts.append(f"in {first}")
        else:
            texts.append(f"from {first} to {last}")
    return join_words(texts)


def effect_dates(months: list[dict], planet: str, effect: str) -> str:
    """Takes "jupiter" or "saturn" and an effect. Gives when it acts, or ""."""
    matches = []
    for month in months:
        matches.append(month[planet]["effect"] == effect)
    return when_text(matching_spans(months, matches))


def score_dates(months: list[dict], score: float) -> str:
    """Takes some months and a score. Gives when they have this score."""
    matches = []
    for month in months:
        matches.append(month["score"] == score)
    return when_text(matching_spans(months, matches))


def months_text(months: list[dict]) -> str:
    """Takes some months. Gives "8 stronger and 4 ordinary months", in the
    bands of this person's own range.
    """
    parts = []
    word = "months"
    for band in ("stronger", "ordinary", "quieter"):
        number = count_band(months, band)
        if number:
            parts.append(f"{number} {band}")
            word = "month" if number == 1 else "months"
    return f"{join_words(parts)} {word}"


def range_words(facts: dict) -> str:
    """Gives "where your 60 months run from 1.5 to 6.3" (a score below 1
    is "under 1").
    """
    scores = [month["score"] for month in facts["months"]]
    return (
        f"where your 60 months run from {number_text(min(scores))} to "
        f"{number_text(max(scores))}"
    )


def band_words(facts: dict, score: float) -> str:
    """Takes a score. Gives "in the top third of your own range", "in the
    middle third ..." or "in the bottom third ...".
    """
    scores = [month["score"] for month in facts["months"]]
    band = band_in(min(scores), max(scores), score)
    third = {"stronger": "top", "ordinary": "middle", "quieter": "bottom"}
    return f"in the {third[band]} third of your own range"


def timing_of(facts: dict) -> Timing:
    """Gives the months in the form of the shared chapters."""
    return facts["book"]["timing"]


def roles_of(facts: dict) -> dict[str, dict]:
    """Gives the named windows of the book by role (timing_words), the same
    ones that the shared chapters use: "strongest", "another", and "quiet"
    or "least" when they exist.
    """
    roles = {}
    for role in window_roles(timing_of(facts), TOPIC.names):
        roles[role["role"]] = role
    return roles


def quiet_role(facts: dict) -> dict | None:
    """Gives the quietest or the least supported stretch, or None when the
    months are even and none is named.
    """
    roles = roles_of(facts)
    return roles.get("quiet") or roles.get("least")


def role_stretch(facts: dict, role: dict) -> dict:
    """Takes a window role. Gives its stretch in the form of this report:
    "start", "months", "dates" and "average".
    """
    first = role["stretch"].first
    inside = facts["months"][first:first + WINDOW]
    return {
        "start": first, "months": inside,
        "dates": f"{inside[0]['month']} to {inside[-1]['month']}",
        "average": average(inside),
    }


def age_part(facts: dict, month: Month) -> str:
    """Takes the first month of a period. Gives ", from age 31" or "". Only
    for boxes, key points and sections that no AI rewrites.
    """
    age = age_text(facts["book"], month)
    if not age:
        return ""
    return f", from {age}"


def short_paragraphs(sentences: list[str]) -> list[str]:
    """Takes sentences. Joins them, with a new paragraph where it gets long."""
    paragraphs = []
    for sentence in sentences:
        if paragraphs:
            joined = f"{paragraphs[-1]} {sentence}"
            if count_words(joined) <= MOST_PARAGRAPH_WORDS:
                paragraphs[-1] = joined
                continue
        paragraphs.append(sentence)
    return paragraphs


# --- Why a planet or a time counts ------------------------------------------

def link_words(facts: dict, planet: str) -> str:
    """Takes a planet. Gives its two best career links, or "" without any.

    The words go on after the name: "rules your 10th house of career and is one
    of the natural planets of work".
    """
    links = facts["links"][planet]
    best = sorted(links, key=lambda link: -link.points)[:2]
    texts = []
    for link in links:
        if link in best:
            texts.append(link.text)
    if not texts:
        return ""
    return join_reasons(texts)


def link_fact(facts: dict, planet: str) -> str:
    """Takes a planet. Gives its career links as a line for a facts list."""
    words = link_words(facts, planet)
    if not words:
        return f"{planet} {no_link_words(facts['book'], planet)}"
    return f"{planet} {words}"


def without_link(facts: dict, planet: str) -> str:
    """Takes an antardasha lord without points. Says so, and names its place
    when it sits in or rules one of the houses of this report: the months
    score low, and the chapter on that house still has something to say.
    """
    place = unscored_place(facts["book"], planet)
    if place:
        return (
            f"{start_with_the(planet)} {place}. Our count gives this place "
            "no points, so these months score low; its chapter says more."
        )
    return (
        f"{start_with_the(planet)} has no direct link with your career "
        "houses, so it adds little to work by itself."
    )


def acts_for_sentence(facts: dict, planet: str, described: list[str]) -> str:
    """Takes a dasha lord. Says what the planet behind Rahu or Ketu does.

    described lists the planets whose links this year has told already. Gives
    "" for them, for the other planets, and where Rahu or Ketu act for nobody
    with a link to career.
    """
    if planet not in NODES:
        return ""
    acts_for = facts["acts_for"][planet]
    if acts_for in described:
        return ""
    if f"acts for {with_the(acts_for)}" not in link_words(facts, planet):
        return ""
    described.append(acts_for)
    best_link = max(facts["links"][acts_for], key=lambda link: link.points)
    return f"{start_with_the(acts_for)} {best_link.text}."


def running_lords(months: list[dict]) -> list[str]:
    """Takes some months. Gives the planets whose dashas run, each one once."""
    lords = []
    for month in months:
        for lord in month["lords"] or ():
            if lord not in lords:
                lords.append(lord)
    return lords


def part_average(months: list[dict], part: str) -> float:
    """Takes some months and one part of the score. Gives its average."""
    total = 0
    for month in months:
        total += month["parts"][part]
    return total / len(months)


def part_changes(facts: dict, months: list[dict], sign: int) -> list[str]:
    """Takes some months. Gives the parts of the score that make them differ.

    sign is 1 for what is better than in the average month, and -1 for what is
    worse. Parts with less than half the effect of the largest are left out.
    """
    changes = {}
    for part in ("links", "condition", "jupiter", "saturn"):
        usual = part_average(facts["months"], part)
        changes[part] = (part_average(months, part) - usual) * sign
    largest = max(changes.values())
    chosen = []
    for part, change in changes.items():
        if change > 0.05 and change * 2 >= largest:
            chosen.append(part)
    return chosen


def periods_text(months: list[dict]) -> str:
    """Takes some months. Gives their dasha periods in plain words: "the
    Mars antardasha in your Rahu mahadasha, and then the Jupiter antardasha".
    """
    texts = []
    told_maha = []
    for span in dasha_spans(months):
        maha, antar = span["lords"]
        text = f"the {antar} antardasha"
        if maha not in told_maha:
            text += f" in your {maha} mahadasha"
            told_maha.append(maha)
        texts.append(text)
    return ", and then ".join(texts)


def lift_paragraph(facts: dict, months: list[dict]) -> str:
    """Takes the strongest six months. Says first which dasha periods run
    in them, then whether the lift comes mainly from them or from the sky.

    The parts of the score are compared with the average month, so the
    words are true for this report's own score.
    """
    if not running_lords(months):
        return ""
    dasha = 0.0
    sky = 0.0
    for part in ("links", "condition"):
        dasha += part_average(months, part) - part_average(
            facts["months"], part
        )
    for part in ("jupiter", "saturn"):
        sky += part_average(months, part) - part_average(facts["months"], part)
    text = f"These months belong to {periods_text(months)}."
    if dasha > TINY and sky < -TINY:
        text += (
            " Jupiter and Saturn are less helpful here than in your average "
            "month, so the stretch is strong because of the dasha periods."
        )
    elif dasha > TINY and dasha >= sky:
        text += " Most of their lift comes from these dasha periods."
    elif sky > TINY:
        text += (
            " Most of their lift comes from Jupiter and Saturn, more than "
            "from the dasha periods."
        )
    return text


def links_reason(facts: dict, months: list[dict], word: str) -> str:
    """Says how closely the running planets are linked with career.

    word is "closer" or "lighter", compared with the average month.
    """
    most = 0
    for links in facts["links"].values():
        most = max(most, link_total(links))
    counts = []
    for lord in running_lords(months):
        total = link_total(facts["links"][lord])
        counts.append(f"{with_the(lord)} has {total:g}")
    return (
        f"The planets whose dashas run then have {word} links with career "
        "than in your average month. In the last table of this report, which "
        f"gives points for such links, {join_words(counts)}. The highest "
        f"number there is {most:g}."
    )


def condition_reason(facts: dict, months: list[dict], word: str) -> str:
    """Says in which condition the running planets are.

    word is "better" or "weaker", compared with the average month.
    """
    by_level = {"strong": [], "medium": [], "weak": []}
    for lord in running_lords(months):
        by_level[facts["conditions"][lord]["level"]].append(lord)
    texts = []
    for level, lords in by_level.items():
        if lords:
            verb = "is" if len(lords) == 1 else "are"
            texts.append(f"{names_text(lords)} {verb} {level}")
    return (
        f"On average, the running planets are in {word} condition than usual: "
        f"{join_words(texts)}."
    )


def sky_reason(planets: list[str], word: str) -> str:
    """Takes "Jupiter", "Saturn" or both. Says that they give more or less.

    It comes after the dates of their place from the Moon.
    """
    verb = "gives" if len(planets) == 1 else "give"
    return (
        "If contact with your 10th house and its lord is counted too, "
        f"{join_words(planets)} in the sky {verb} {word} support than usual "
        "over the six months as a whole."
    )


def why_paragraphs(
    facts: dict, months: list[dict], better: bool, told: dict
) -> list[str]:
    """Takes six months. Gives the true reasons for their high or low score.

    The running planets come first, then Jupiter and Saturn with their dates.
    """
    sign = 1 if better else -1
    parts = part_changes(facts, months, sign)
    has_dasha = bool(running_lords(months))  # none is left after 120 years
    dashas = []
    if "links" in parts and has_dasha:
        word = "closer" if better else "lighter"
        dashas.append(links_reason(facts, months, word))
    if "condition" in parts and has_dasha:
        word = "better" if better else "weaker"
        dashas.append(condition_reason(facts, months, word))

    sky = transit_sentences(months, told)
    in_the_sky = []
    for planet in ("jupiter", "saturn"):
        if planet in parts:
            in_the_sky.append(planet.capitalize())
    if in_the_sky:
        sky.append(sky_reason(in_the_sky, "more" if better else "less"))
    return short_paragraphs(dashas) + short_paragraphs(sky)


def transit_sentences(months: list[dict], told: dict) -> list[str]:
    """Takes some months. Gives when Jupiter and Saturn help or slow work.

    told remembers what was explained further up. The first time has the full
    explanation. Later sentences are shorter, but each can be read alone.
    """
    sentences = []
    dates = effect_dates(months, "jupiter", "helps")
    if dates and "jupiter helps" in told:
        sentences.append(f"Jupiter favours growth {dates}.")
    elif dates:
        told["jupiter helps"] = True
        sentences.append(
            "Jupiter, the planet of growth, is well placed from your Moon "
            f"{dates}. This tends to bring helpful people and fair chances."
        )

    dates = effect_dates(months, "saturn", "helps")
    if dates and "saturn helps" in told:
        sentences.append(f"Saturn supports steady, lasting work {dates}.")
    elif dates:
        told["saturn helps"] = True
        sentences.append(
            f"Saturn is well placed from your Moon {dates}, which favours "
            "steady work that lasts."
        )

    dates = effect_dates(months, "saturn", "slows")
    if dates and "saturn slows" in told:
        sentences.append(f"Saturn asks for patience {dates}.")
    elif dates:
        told["saturn slows"] = True
        sentences.append(
            f"Saturn asks for patience {dates}, because of its place from "
            "your Moon. Answers and approvals may take longer then."
        )

    if not sentences:
        dates = when_text([(months[0]["month"], months[-1]["month"])])
        sentences.append(
            "Seen from your Moon, Jupiter and Saturn neither help nor slow "
            f"your work {dates}."
        )
    return sentences


def touch_facts(months: list[dict]) -> list[str]:
    """Takes some months. Gives each touch of the 10th house or lord, dated."""
    texts = []
    for planet in ("jupiter", "saturn"):
        for month in months:
            text = month[planet]["touches"]
            if text and text not in texts:
                texts.append(text)

    lines = []
    for text in texts:
        matches = []
        for month in months:
            touches = (month["jupiter"]["touches"], month["saturn"]["touches"])
            matches.append(text in touches)
        lines.append(f"{text}: {when_text(matching_spans(months, matches))}")
    return lines


# --- Best times and ties ----------------------------------------------------

def best_years_text(facts: dict) -> str:
    """Names the year with the highest average, or all that share it."""
    highest = 0
    for year in facts["years"]:
        highest = max(highest, year["average"])
    found = []
    numbers = []
    for year in facts["years"]:
        if year["average"] == highest:
            found.append(year)
            numbers.append(str(year["number"]))
    if len(found) == 1:
        return f"Year {numbers[0]}, {found[0]['dates']}, stands highest"
    return f"Years {join_words(numbers)} share the top place"


def equal_sentences(stretch: dict) -> list[str]:
    """Takes a stretch. Names the other half-years with the same average."""
    others = stretch["equal"]["others"]
    if stretch["equal"]["longer"]:
        sentence = (
            f"Any six months between {stretch['equal']['longer']} have the "
            "same average"
        )
        if others:
            verb = "does" if len(others) == 1 else "do"
            sentence += f", and so {verb} {join_words(others)}"
        return [f"{sentence}."]
    if others:
        return [f"The months from {join_words(others)} have the same average."]
    return []


# --- The sections -----------------------------------------------------------

def lead_sentence(facts: dict) -> str:
    """Says how far the strongest stretch leads: the span in which support
    stays close to its highest, separate stretches that come close, or that
    nothing comes close (timing_words, with a margin of half a point).

    Only whole dates ("May 2027"), because an AI may rewrite this text.
    """
    timing = timing_of(facts)
    low, high = span_places(timing)
    texts = []
    if span_is_wider(timing):
        lead = "these six months score highest, by a small margin."
        if ties_in_span(timing, low, high):
            lead = (
                "these are the first of the six-month stretches that share "
                "the highest score."
            )
        texts.append(
            f"Support stays close to this level from "
            f"{timing.months[low].month} to {timing.months[high].month}; "
            f"within that span {lead}"
        )
    close = []
    for rival in rivals(timing):
        if not overlaps(rival.first, rival.length, low, high):
            close.append(rival)
    if close:
        texts.append(as_high_line(
            timing, close, lambda one: f"{one.start} to {one.end}"
        ))
    if lead_is_clear(timing):
        texts.append("No other six months in these five years come close.")
    return " ".join(texts)


def score_paragraph(facts: dict) -> str:
    """Says what the score of the best months means, next to all the others."""
    best = facts["stretches"]["best"]["average"]
    months = facts["months"]
    usual = average(months)
    scores = []
    for month in months:
        scores.append(month["score"])
    compare = "clearly above your usual level"
    if best - usual < 1:
        compare = "only a little above your usual level"
    return (
        f"What does {number_text(best)} mean? Your 60 months from "
        f"{months[0]['month']} to {months[-1]['month']} range from "
        f"{number_text(min(scores))} to {number_text(max(scores))} on our 0 to "
        f"10 scale, with an average of {number_text(usual)}. So "
        f"{number_text(best)} lies {band_words(facts, best)}, {compare}."
    )


def scale_paragraph(facts: dict) -> list[str]:
    """Explains the bands, and says so once when support is low or even."""
    timing = timing_of(facts)
    paragraphs = [
        "This book compares your months with each other. Those in the top "
        "third of your own range are called stronger, the middle third "
        "ordinary and the bottom third quieter. Six months with an average "
        f"of {SUPPORTIVE_FROM} or more are what our scale calls supportive."
    ]
    low = low_support_line(timing, TOPIC.names)
    if low:
        paragraphs.append(low)
    elif is_even(timing):
        paragraphs.append(
            "Your months lie within one point of each other, so they count "
            "as even: effort and offers matter more than timing for you."
        )
    return paragraphs


def years_paragraph(facts: dict) -> str:
    """Compares the five years, and counts the months of each band."""
    averages = []
    for year in facts["years"]:
        averages.append(number_text(year["average"]))
    return (
        f"The five years average {join_words(averages)}, in this order. "
        f"{best_years_text(facts)}. In all, you have "
        f"{months_text(facts['months'])}."
    )


def next_paragraph(facts: dict) -> str:
    """Names the next strongest stretch, and the nearest run of stronger
    months when it comes before the strongest stretch and is not one of the
    times named already. Gives "" if neither.
    """
    timing = timing_of(facts)
    today = facts["book"]["today"]
    sentences = []
    # The opening names the close stretches; this is what follows from an
    # earlier one. It has its dates, because it stands in a new paragraph.
    note = sooner_note(timing, [])
    if note:
        sentences.append(note)
    another = roles_of(facts).get("another")
    if another:
        stretch = role_stretch(facts, another)
        sentences.append(
            f"Your {TOPIC.names.another.lower()} runs from "
            f"{stretch['dates']}, with an average of "
            f"{number_text(stretch['average'])}."
        )
    near = nearest_stretch(timing, today)
    if open_span_end(facts) is not None or nearest_is_the_top(timing, today):
        # The opening paragraph says already that support is high now, or
        # names these months as the time near the top.
        near = None
    if near is not None and near.first < timing.best.first:
        named = rivals(timing)
        if another:
            named.append(another["stretch"])
        # A run that opens inside one of these has its dates already.
        is_news = not any(
            overlaps(near.first, 1, stretch.first,
                     stretch.first + stretch.length - 1)
            for stretch in named
        )
        opening = "A run of your stronger months comes earlier, from"
        if another and near.first > another["stretch"].first:
            opening = "Between the two lies a run of your stronger months, from"
        if is_news:
            sentences.append(f"{opening} {dates_text(near.start, near.end)}.")
    return " ".join(sentences)


def maha_paragraphs(facts: dict) -> list[str]:
    """Says when a new mahadasha begins inside the five years. No age, so
    that an AI may rewrite it.
    """
    paragraphs = []
    for change in facts["book"]["maha_changes"]:
        lord = change["lord"]
        paragraphs.append(
            f"A new long period begins on {change['start']}: your {lord} "
            f"mahadasha, which runs until {change['end_year']}. For work it "
            f"tends to bring {TOPIC.roles[lord].short}."
        )
    return paragraphs


def quiet_paragraph(facts: dict) -> str:
    """Names the quietest or least supported six months, in band words."""
    role = quiet_role(facts)
    names = TOPIC.names
    if role is None:
        quietest = facts["stretches"]["quietest"]
        return (
            "The lowest average of any six months in a row is "
            f"{number_text(quietest['average'])}, from {quietest['dates']}. "
            "Your months are even, so this is only a little below the rest."
        )
    stretch = role_stretch(facts, role)
    opening = (
        f"Your {role['name'].lower()} runs from {stretch['dates']}, with an "
        f"average of {number_text(stretch['average'])}."
    )
    if role["role"] == "quiet":
        return (
            f"{opening} Quiet does not mean bad: such a time suits learning, "
            "repairs and preparation more than bold moves."
        )
    return (
        f"{opening} Even that is {names.bands['ordinary']} support for you, "
        "so there is no long quiet period to plan around."
    )


def role_lines(facts: dict) -> list[str]:
    """Gives the named windows in date order for a "When it matters" box,
    with the age at their start.
    """
    lines = []
    for role in window_roles(timing_of(facts), TOPIC.names):
        stretch = role["stretch"]
        lines.append(
            f"{full_name(role)}: {stretch.dates}"
            f"{age_part(facts, stretch.start)}."
        )
    return lines


def answer_section(facts: dict) -> dict:
    """Gives the first section: the short answer, and what it is not."""
    best = facts["stretches"]["best"]
    opening = (
        f"Your chart gives work its strongest support from {best['dates']}. "
        f"These six months average {number_text(best['average'])} out of 10. "
        f"{lead_sentence(facts)}"
    ).strip()
    paragraphs = [
        opening, score_paragraph(facts), *scale_paragraph(facts),
        years_paragraph(facts),
    ]
    for text in (next_paragraph(facts), *maha_paragraphs(facts),
                 quiet_paragraph(facts)):
        if text:
            paragraphs.append(text)
    paragraphs.append(
        "Read this as a calendar of tendencies. It is not career or money "
        "advice, and it does not know the offers, people and duties in your "
        "life."
    )
    keep = [best["dates"]]
    another = roles_of(facts).get("another")
    if another:
        keep.append(role_stretch(facts, another)["dates"])
    return section(
        "answer", "The short answer", paragraphs,
        keep=keep,
        found=[
            f"The six months with the highest average score begin in "
            f"{best['months'][0]['month']}"
            f"{age_part(facts, best['months'][0]['month'])}.",
        ],
        when=role_lines(facts),
        helps=[
            "Put your strongest stretch in your calendar now, and write one "
            "aim beside it.",
        ],
    )


# --- Your plans, dated --------------------------------------------------------

def places_text(facts: dict, first: int, last: int) -> str:
    """Takes two places in the 60 months. Gives "December 2026 to April
    2027", or one month.
    """
    months = facts["months"]
    return dates_text(months[first]["month"], months[last]["month"])


def is_whole_year(window: dict) -> bool:
    """True if a window of the next twelve months covers WHOLE_YEAR or more
    of them, so that its dates alone say nothing.
    """
    return window["last"] - window["first"] + 1 >= WHOLE_YEAR


def part_days(facts: dict, place: int) -> str:
    """Takes a place in the 60 months. Gives the exact days of the short
    period (pratyantardasha) in the middle of that month: "18 August 2027
    to 20 September 2027", or "" if none runs.
    """
    middle = facts["months"][place]["month"].middle
    for part in facts["parts"]:
        if part["start"] <= middle < part["end"]:
            return f"{part['start_text']} to {part['end_text']}"
    return ""


def goes_on(facts: dict, window: dict) -> bool:
    """True if a window lasts until the last of the 60 months and rests on an
    antardasha that runs on after it."""
    last = facts["months"][window["last"]]
    return bool(
        window["antar"]
        and window["last"] == len(facts["months"]) - 1
        and last["ends"] is not None and last["ends"] - last["month"] > 0
    )


def window_dates(facts: dict, window: dict) -> str:
    """Takes a window of a plan. Gives "December 2026 to April 2027 (Sun
    antardasha)". A window of one month that rests on a short period gives
    the exact days of that period instead, and an antardasha that runs on
    after the last month says so.
    """
    text = places_text(facts, window["first"], window["last"])
    if (window["first"] == window["last"] and not window["antar"]
            and window.get("part")):
        days = part_days(facts, window["first"])
        if days:
            text = f"{days} (short period of {with_the(window['part'])})"
    if goes_on(facts, window):
        text = (
            f"{facts['months'][window['first']]['month']} onwards "
            f"({window['antar']} antardasha, which goes on after these five "
            "years)"
        )
    elif window["antar"]:
        text += f" ({window['antar']} antardasha)"
    return text


def peak_text(facts: dict, window: dict) -> str:
    """Takes a window of a plan. Gives its best months, or "The whole
    window" when all its months are equal.
    """
    if window["peak"]:
        return places_text(facts, *window["peak"])
    return "The whole window"


def window_cells(facts: dict, window: dict, near: bool = False) -> list:
    """Takes a window of a plan. Gives its cells for the table: its dates
    and its best months. A window of the next twelve months that covers
    nearly all of them is not dated, because the whole year says nothing.
    One that goes on after them shows its real end, and as best months
    (when its months there are equal) the part inside the twelve months.
    """
    if near and is_whole_year(window):
        best = "No month stands out"
        if window["peak"]:
            best = places_text(facts, *window["peak"])
        return ["Most of the next 12 months", best]
    shown = whole_run(window)
    if shown is not window and not window["peak"]:
        inside = places_text(facts, window["first"], window["last"])
        return [
            window_dates(facts, shown),
            f"{inside} (inside the next 12 months)",
        ]
    return [window_dates(facts, shown), peak_text(facts, window)]


def run_reasons(rows: list[dict], first: int, last: int) -> list[str]:
    """Takes the points of a plan and a run of months. Gives the reasons of
    its months, each once, in their order.
    """
    reasons = []
    for row in rows[first:last + 1]:
        for reason in row["reasons"]:
            if reason not in reasons:
                reasons.append(reason)
    return reasons


def window_why(facts: dict, rows: list[dict], window: dict) -> str:
    """Takes a window of a plan. Gives its reasons: those of all its months
    first, then what its peak adds ("Most in May 2027: ..."). The first
    letter is small, because the text may follow "Next: ".
    """
    first, last = window["first"], window["last"]
    common = []
    for reason in rows[first]["reasons"]:
        if all(reason in row["reasons"] for row in rows[first:last + 1]):
            common.append(reason)
    if not common:
        return "; ".join(run_reasons(rows, first, last))
    text = "; ".join(common)
    if window["peak"]:
        extra = []
        for reason in run_reasons(rows, *window["peak"]):
            if reason not in common:
                extra.append(reason)
        if extra:
            text += (
                f". Most in {places_text(facts, *window['peak'])}: "
                f"{'; '.join(extra)}"
            )
    return text


def near_why(facts: dict, rows: list[dict], near: dict) -> str:
    """Takes the window of the next twelve months. Gives its reasons, or
    those of its best months when it covers nearly the whole year.
    """
    if is_whole_year(near) and near["peak"]:
        near = {**near, "first": near["peak"][0], "last": near["peak"][1],
                "peak": None}
    return window_why(facts, rows, near)


PLAN_HEAD = ["Plan", "Window with most support", "Best months", "Why"]


def plan_rows(facts: dict, plan: dict) -> list[list[str]]:
    """Takes a plan. Gives its rows for the table: the window with the most
    support; a later one when that is open already or ends within LATER_FROM
    months, or a row that says there is none; the best of the next twelve
    months when it begins later, shown to its real end. Each
    row has its dates, its best months and its own reasons. With four
    columns, the phone PDF shows each row as a small card.
    """
    if plan["best"] is None:
        return [[
            plan["name"], "No month stands out", "No best months",
            "No lord of its houses has a period here, and Jupiter does not "
            "reach its signs",
        ]]
    rows = plan["rows"]
    result = [[
        plan["name"], *window_cells(facts, plan["best"]),
        capital(window_why(facts, rows, plan["best"])),
    ]]
    if plan["next"] is not None:
        result.append([
            f"{capital(plan['short'])}: the next window",
            *window_cells(facts, plan["next"]),
            capital(window_why(facts, rows, plan["next"])),
        ])
    if plan.get("only"):
        # The open window is the only one: the reader should not look for a
        # later date in this table.
        result.append([
            f"{capital(plan['short'])}: the next window",
            "No other window in these five years", "No best months",
            "No other month of the five years gets points for this plan",
        ])
    if plan["near"] is not None:
        result.append([
            f"{capital(plan['short'])}: in the next 12 months",
            *window_cells(facts, plan["near"], near=True),
            capital(near_why(facts, rows, plan["near"])),
        ])
    return result


def overlap_places(first: int, last: int, other: tuple[int, int]) -> bool:
    """True if two runs of places share a month."""
    return first <= other[1] and other[0] <= last


def plans_link(facts: dict) -> str:
    """Says how the strongest stretch for work fits the job window of the
    table, so that the two never read as two different answers.
    """
    best = facts["stretches"]["best"]
    stretch = (best["start"], best["start"] + WINDOW - 1)
    job = facts["plans"][0]
    windows = [window for window in (job["best"], job["next"]) if window]
    for window in windows:
        if overlap_places(window["first"], window["last"], stretch):
            return (
                f"Your strongest stretch for work, {best['dates']}, overlaps "
                "the job window, so the two point the same way."
            )
    return (
        f"Your strongest stretch for work, {best['dates']}, also suits a job "
        "move. For a new job the table puts a period of the lord of your "
        "10th or 6th house first, because it weighs such a period more for "
        "this one plan."
    )


def plans_section(facts: dict) -> dict:
    """Gives "Your plans, dated": the months with the most support in the
    chart for a new job, further study and a raise. It is not advice, and
    no AI rewrites it.
    """
    rows = []
    lords = []
    for plan in facts["plans"]:
        rows.extend(plan_rows(facts, plan))
        names = []
        for planet, houses in plan["lords"].items():
            numbers = []
            for house in houses:
                numbers.append(ordinal(house))
            word = "house" if len(houses) == 1 else "houses"
            names.append(
                f"{with_the(planet)} rules your {join_words(numbers)} {word}"
            )
        lords.append(f"{plan['name']}: {join_words(names)}")
    return section(
        "plans", "Your plans, dated",
        [
            "People often buy a career report for one real decision. For three "
            "common plans, the table names the window with the most support "
            "in your chart: the antardasha of a planet that rules the plan's "
            "houses, the 10th and 6th for a new job or role, the 4th, 5th and "
            "9th for study, and the 2nd and 11th for income and gains.",
            "\"Most in\" marks the best months of a window: a short period "
            "(pratyantardasha) of such a planet, and for a new job your "
            "strongest stretch, for study Jupiter in the 5th or 9th sign from "
            "your Moon, for a raise Jupiter over your 10th or 11th house. A "
            "window that is open already or ends within two months comes "
            "with the next one, and one that begins more than a year ahead "
            "with the best of the next 12 months, shown to its real end.",
            plans_link(facts),
            "These are tendencies of the chart, not promises. This is not "
            "career advice: the offer, the people and your own situation count "
            "for more than any date.",
        ],
        facts=lords,
        table={"head": PLAN_HEAD, "rows": rows},
        rewrite=False,
        helps=[
            "Choose the plan that is really yours first; the dates only help "
            "with its timing.",
        ],
    )


def in_tenth_paragraphs(facts: dict) -> list[str]:
    """Says what the planets in the 10th house add, or that there are none."""
    if not facts["in_tenth"]:
        return [
            "No planet sits in your 10th house. That is common and not a lack. "
            "The house is then read mainly through its lord, "
            f"{with_the(facts['tenth_lord'])}."
        ]
    paragraphs = []
    for name in facts["in_tenth"]:
        paragraphs.append(
            f"From its place in your 10th house, {with_the(name)} brings to "
            f"your work {WORK_THEMES[name][0]}."
        )
    return paragraphs


def house_section(facts: dict) -> dict:
    """Gives the section about the 10th house and its lord."""
    sign = facts["tenth_sign"]
    lord = facts["tenth_lord"]
    house = facts["tenth_lord_house"]
    level = facts["conditions"][lord]["level"]
    meaning = {
        "strong": "so your working life has a firm base to build on",
        "medium": "so it gives fair support and responds well to effort",
        "weak": "so career matters may take more patience and planning at "
                "first. Skill and routine make up for a lot here",
    }[level]

    paragraphs = [
        "In Vedic astrology the 10th house stands for career and public role. "
        f"Yours is in {RASHIS[sign]} ({SIGNS[sign]}), so your style at work "
        f"tends to be {STYLE_BY_SIGN[sign]}.",
        f"The lord of this house is {with_the(lord)}, and it sits in your "
        f"{ordinal(house)} house. This suggests that "
        f"{TENTH_LORD_IN_HOUSE[house]}.",
        "How much a planet can give depends on its condition. The strength "
        "table in the free kundli adds up points for each planet: 6 or more is "
        "strong, 1 to 5 is medium, and 0 or less is weak. "
        f"{start_with_the(lord)} is {level}, {meaning}.",
        *in_tenth_paragraphs(facts),
    ]

    facts_list = [
        f"10th house: {SIGNS[sign]}, ruled by {lord}",
        f"{lord} is in {facts['tenth_lord_sign']}, in the {ordinal(house)} "
        f"house ({work_area(house)})",
        facts["conditions"][lord]["text"],
    ]
    if facts["aspecting_tenth"]:
        facts_list.append(
            f"Aspecting the 10th house: {join_words(facts['aspecting_tenth'])}"
        )
    return section(
        "house", "Your career house", paragraphs, facts_list,
        found=[
            f"Your career house is {SIGNS[sign]}, and its lord "
            f"{with_the(lord)} stands in house {house}.",
        ],
    )


def d10_house_paragraphs(d10: dict) -> list[str]:
    """Says which planets sit in the 1st and the 10th house of D10."""
    paragraphs = []
    for names, house in ((d10["in_first"], 1), (d10["in_tenth"], 10)):
        for name in names:
            paragraphs.append(
                f"{start_with_the(name)} sits in the {ordinal(house)} house of "
                f"D10 and stands for {WORK_THEMES[name][0]}."
            )
    if not d10["in_tenth"]:
        paragraphs.append(
            "No planet sits in the 10th house of D10, so its lord, "
            f"{with_the(d10['tenth_lord'])}, speaks for your public role there."
        )
    return paragraphs


def dashamsa_section(facts: dict) -> dict:
    """Gives the section on the D10 chart. It has no part in the scores."""
    d10 = facts["dashamsa"]
    lagna = d10["lagna"]
    tenth = d10["tenth_sign"]
    house = d10["lord_house"]
    lord_text = (
        f"The lord of this lagna is {with_the(d10['lord'])}. It sits in the "
        f"{ordinal(house)} house of D10, so "
        f"{D10_AREAS.get(house, LIFE_AREAS[house])} may play a part in your "
        "work."
    )
    if house in (1, 10):
        # The planets in these two houses are described one by one below.
        lord_text = (
            f"The lord of this lagna is {with_the(d10['lord'])}, and it has a "
            "leading place in D10."
        )
    return section(
        "dashamsa", "Your career chart, D10",
        [
            "For work, the Parashari tradition also looks at the D10 or "
            "Dashamsa chart. It divides each sign into ten parts, and the old "
            "texts read it for power and position.",
            f"The lagna of your D10 chart is {RASHIS[lagna]} "
            f"({SIGNS[lagna]}). At work you may come across as "
            f"{STYLE_BY_SIGN[lagna]}.",
            lord_text,
            *d10_house_paragraphs(d10),
            "D10 is read together with D1, the birth chart. D1 shows the main "
            "direction of your working life, and D10 adds detail to it. Where "
            "the two tell different stories, the birth chart comes first.",
            "D10 does not change the scores in this report. They come from the "
            "birth chart, the dasha, Jupiter and Saturn. The lagna of D10 "
            "changes about every 12 minutes, so this part needs an exact birth "
            "time.",
        ],
        [
            f"Lagna in D10: {SIGNS[lagna]}, ruled by {d10['lord']}",
            f"10th house in D10: {SIGNS[tenth]}, ruled by {d10['tenth_lord']}",
            "Source: Brihat Parashara Hora Shastra 6.13-14 for the ten parts, "
            "7.1-8 for their use",
        ],
        keep=["D10 does not change the scores"],
    )


def score_at(score: float) -> str:
    """Takes a month score. Gives "at 6.3", or "under 1" for a very quiet
    month, for running text.
    """
    if score < 1:
        return "under 1"
    return f"at {score:g}"


def year_opening(facts: dict, year: dict, told: dict) -> list[str]:
    """Takes one of the five years. Gives its kind, its score and how it
    compares with the average month and the year before.
    """
    number = year["number"]
    months = year["months"]
    kind = year["kind"]
    usual = average(facts["months"])
    sentences = [
        f"Year {number} is {YEAR_KINDS[kind][1]} for you: its months average "
        f"{number_text(year['average'])} out of 10, next to "
        f"{number_text(usual)} for all 60 months.",
    ]
    if kind not in told:
        told[kind] = True
        sentences.append(f"This means that {KIND_MEANING[kind]}.")

    if number > 1:
        before = facts["years"][number - 2]["average"]
        change = round(year["average"] - before, 1)
        if change >= 0.5:
            sentences.append(f"That is more support than in year {number - 1}.")
        elif change <= -0.5:
            sentences.append(f"That is less support than in year {number - 1}.")
        else:
            sentences.append(f"That is close to year {number - 1}.")

    scores = []
    for month in months:
        scores.append(month["score"])
    highest = max(scores)
    lowest = min(scores)
    range_text = (
        f"The score is highest {score_dates(months, highest)}, "
        f"{score_at(highest)}, and lowest {score_dates(months, lowest)}, "
        f"{score_at(lowest)}."
    )
    if highest == lowest:
        range_text = "The score stays the same all through."
    return [
        " ".join(sentences),
        f"Year {number} has {months_text(months)} for you. {range_text}",
    ]


def mahadasha_paragraph(facts: dict, described: list[str]) -> str:
    """Explains the two dashas, and says how long the first long one lasts."""
    spans = dasha_spans(facts["months"])
    maha, antar = spans[0]["lords"]
    until = "all through these five years"
    for span in spans:
        if span["lords"][0] != maha:
            until = f"until {span['first']}"
            break
    text = (
        "In Vedic astrology, planets take turns to set the tone of a time. The "
        "long turn is called mahadasha, and the shorter turn inside it "
        f"antardasha. Your {maha} mahadasha runs {until}."
    )
    if maha == antar:
        return text  # the next paragraph describes this planet
    words = link_words(facts, maha)
    if not words:
        place = unscored_place(facts["book"], maha)
        if place:
            return (
                f"{text} {start_with_the(maha)} {place}, which our count "
                "gives no points, so the shorter turns matter more for work."
            )
        return (
            f"{text} {start_with_the(maha)} has no direct link with your "
            "career houses, so the shorter turns matter more for work."
        )
    described.append(maha)
    behind = acts_for_sentence(facts, maha, described)
    return f"{text} {start_with_the(maha)} {words}. {behind}".strip()


def leading_part_text(facts: dict, span: dict) -> str:
    """Takes an antardasha in one year. Gives a sentence on its short period
    (pratyantardasha) in that year with the most career link points, with
    the houses its planet rules and its months, or "" when none of them has
    a link. Of equal ones the earliest is taken.
    """
    best = None
    for part in facts["parts"]:
        if (part["maha"], part["antar"]) != span["lords"]:
            continue
        if part["first"] - span["last"] > 0 or span["first"] - part["last"] > 0:
            continue
        if best is None or (link_total(facts["links"][part["lord"]])
                            > link_total(facts["links"][best["lord"]])):
            best = part
    if best is None or not link_total(facts["links"][best["lord"]]):
        return ""
    lord = best["lord"]
    first = best["first"]
    if first - span["first"] < 0:
        first = span["first"]
    last = best["last"]
    if last - span["last"] > 0:
        last = span["last"]
    who = f"{with_the(lord)}{lord_words(facts['lagna'], lord)}"
    if lord in NODES:
        who = f"{lord}, which acts here for {with_the(facts['acts_for'][lord])}"
    return (
        "This year its short period with the closest links to work is that "
        f"of {who}, {when_text([(first, last)])}: "
        f"{TOPIC.roles[lord].short}."
    )


def antardasha_paragraph(
    span: dict, facts: dict, told: dict, described: list[str]
) -> str:
    """Takes one antardasha of a year. Gives its paragraph.

    An antardasha that began in an earlier year is named with its short
    period that matters most for work this year (leading_part_text), or
    else with its theme.
    """
    maha, antar = span["lords"]
    theme, step = WORK_THEMES[antar]
    when = capital(when_text([(span["first"], span["last"])]))
    if span["lords"] in told:
        leading = leading_part_text(facts, span)
        if leading:
            return f"{when}, the {antar} antardasha goes on. {leading}"
        return (
            f"{when}, the {antar} antardasha goes on, with its theme of "
            f"{theme}."
        )

    sentences = [f"{when}, the {antar} antardasha runs."]
    if told["mahadasha"] != maha:
        sentences.append(
            f"Your {maha} mahadasha, a new long period, begins with it."
        )
    told[span["lords"]] = True
    told["mahadasha"] = maha

    words = link_words(facts, antar)
    if words:
        sentences.append(
            f"It matters for work because {with_the(antar)} {words}."
        )
        described.append(antar)
        behind = acts_for_sentence(facts, antar, described)
        if behind:
            sentences.append(behind)
        sentences.append(
            f"This time tends to bring {theme}, so you could {step}."
        )
    else:
        sentences.append(
            f"{without_link(facts, antar)} The general theme is {theme}, so "
            f"you could {step}."
        )
    return " ".join(sentences)


def year_parts(facts: dict, year: dict) -> list[dict]:
    """Takes a year. Gives the pratyantardashas to name in it.

    They come from each antardasha that covers at least half the year. A
    pratyantardasha belongs to the year in which it begins, so that no two
    years name the same one; the first year also names the one that runs
    already. When an antardasha has more than MOST_PARTS in the year, those
    of the planets with the most career points are kept. They stay in date
    order.
    """
    first = year["months"][0]["month"]
    last = year["months"][-1]["month"]
    if year["number"] == 1:
        first = Month(1, 1)  # the running one began before the report
    chosen = []
    for span in year["spans"]:
        if span["last"] - span["first"] + 1 < WINDOW:
            continue
        inside = []
        for part in facts["parts"]:
            if (part["maha"], part["antar"]) != span["lords"]:
                continue
            if part["first"] - first < 0 or last - part["first"] < 0:
                continue
            inside.append(part)
        if len(inside) > MOST_PARTS:
            ranked = sorted(inside, key=lambda part: (
                -link_total(facts["links"][part["lord"]]), part["start"]
            ))
            kept = ranked[:MOST_PARTS]
            inside = [part for part in inside if part in kept]
        chosen.extend(inside)
    return chosen


def parts_paragraphs(
    facts: dict, year: dict, told: dict
) -> tuple[list[str], list[str]]:
    """Takes a year. Gives a paragraph that explains the pratyantardashas
    (only in the first year that has them; told remembers it), and a dated
    line for each one with its work theme, for the "When it matters" box.

    The dated lines are not sent to an AI, so the request stays small and
    the days stay exact.
    """
    parts = year_parts(facts, year)
    if not parts:
        return [], []
    first_month = facts["months"][0]["month"]
    paragraphs = []
    if "parts" not in told:
        told["parts"] = True
        paragraphs.append(
            "Shorter periods inside the antardasha, the pratyantardashas, "
            "give each year its own steps. The dates under each year name "
            "them, with the theme that each one brings to work."
        )
    lines = []
    for part in parts:
        when = f"From {part['start_text']} to {part['end_text']}"
        if part["first"] - first_month < 0:
            # It began before the months of this report.
            when = f"Until {part['end_text']}"
        lines.append(
            f"{when}, the {part['lord']} pratyantardasha: "
            f"{TOPIC.roles[part['lord']].short}."
        )
    return paragraphs, lines


def work_area(house: int) -> str:
    """Takes a house. Gives its name in this book: the career names of the
    topic, or the work words of D10_AREAS, or the usual ones.
    """
    if house in TOPIC.areas:
        return TOPIC.areas[house]
    return D10_AREAS.get(house, LIFE_AREAS[house])


def is_turn_back(facts: dict, month: dict, planet: str) -> bool:
    """True if Jupiter or Saturn moves into the sign before the one it was
    in last month: it has turned back (retrograde).
    """
    place = month["month"] - facts["months"][0]["month"]
    key = planet.lower()
    before = SIGNS.index(facts["months"][place - 1][key]["sign"])
    now = SIGNS.index(month[key]["sign"])
    return now == (before - 1) % 12


def entry_stay(
    facts: dict, month: dict, planet: str, sign: str
) -> dict | None:
    """Takes a month in whose middle a slow planet stands in a new sign.
    Gives the stay that began then, with its first day ("start"), or None
    if the stays of the planet do not show one.

    The months go by their middle, so a planet that changes sign on the 25th
    belongs to the next month here. The chapter on dates and the month cards
    give the day itself, and the years must not name another month.
    """
    place = month["month"] - facts["months"][0]["month"]
    nearest = None
    for stay in facts["book"]["slow"][planet]:
        if stay["name"] != sign or stay["starts_before"]:
            continue
        distance = abs(stay["from"] - place)
        if nearest is None or distance < nearest[0]:
            nearest = (distance, stay)
    if nearest is None or nearest[0] > ENTRY_NEAR:
        return None
    return nearest[1]


def sky_changes(facts: dict, year: dict) -> list[str]:
    """Takes a year. Says in short sentences when Jupiter and Saturn move
    into a new sign in it, with the day and in the order of the days. The
    house of a sign is named the first time only, so that a planet that
    turns back does not repeat it.
    """
    first = facts["months"][0]["month"]
    changes = []
    for month in year["months"]:
        for planet, sign in month["changes"]:
            verb = "moves into"
            if is_turn_back(facts, month, planet):
                verb = "moves back into"
            stay = entry_stay(facts, month, planet, sign)
            when = f"Around {month['month']}"
            order = float(month["month"] - first)
            if stay:
                when = f"On {stay['start']}"
                order = stay["from"]
            changes.append((order, when, planet, verb, sign))
    sentences = []
    named = []
    for _, when, planet, verb, sign in sorted(changes):
        text = f"{when}, {planet} {verb} {sign_name(sign)}"
        if sign in named:
            text += " again" if verb == "moves into" else ""
        else:
            named.append(sign)
            house = count_houses(facts["lagna"], SIGNS.index(sign))
            text += f", your {ordinal(house)} house of {work_area(house)}"
        sentences.append(f"{text}.")
    if not sentences:
        return ["Jupiter and Saturn keep their signs all through this year."]
    return sentences


def year_close(year: dict) -> str:
    """Takes a year. Gives its last sentence, tied to its first run of
    months with the highest score (YEAR_CLOSES).
    """
    months = year["months"]
    highest = max(month["score"] for month in months)
    if all(month["score"] == highest for month in months):
        return (
            "No month stands out in this year, so steady work counts more "
            "than timing."
        )
    matches = [month["score"] == highest for month in months]
    when = when_text(matching_spans(months, matches)[:1])
    return YEAR_CLOSES[year["kind"]].format(when=when)


def year_section(facts: dict, year: dict, told: dict) -> dict:
    """Takes one of the five years. Gives its section.

    told remembers what the years before have explained. It is added to here,
    so that no year repeats the one before. The kind of the year (a year to
    push, of steady work, or a building year) stands next to the heading.
    """
    months = year["months"]
    kind = year["kind"]
    paragraphs = year_opening(facts, year, told)

    facts_list = []
    described = []
    for span in year["spans"]:
        maha, antar = span["lords"]
        facts_list.append(
            f"{maha} mahadasha, {antar} antardasha: {span['dates']}"
        )
        if "mahadasha" not in told:
            told["mahadasha"] = maha
            paragraphs.append(mahadasha_paragraph(facts, described))
        paragraphs.append(
            antardasha_paragraph(span, facts, told, described)
        )
    parts, part_lines = parts_paragraphs(facts, year, told)
    paragraphs.extend(parts)

    paragraphs.extend(short_paragraphs(transit_sentences(months, told)))
    paragraphs.extend(short_paragraphs(sky_changes(facts, year)))
    paragraphs.append(year_close(year))
    facts_list.extend(touch_facts(months))
    return section(
        f"year_{year['number']}", f"Year {year['number']}: {year['dates']}",
        paragraphs, facts_list, tag=YEAR_KINDS[kind][0], when=part_lines,
    )


def stretch_facts(facts: dict, stretch: dict) -> list[str]:
    """Takes a six-month stretch. Gives the facts behind its score."""
    result = [f"Average score: {stretch['average']} out of 10"]
    for span in dasha_spans(stretch["months"]):
        maha, antar = span["lords"]
        result.append(f"{maha} mahadasha and {antar} antardasha")
        for lord in dict.fromkeys((maha, antar)):
            for text in (
                link_fact(facts, lord), facts["conditions"][lord]["text"]
            ):
                if text not in result:
                    result.append(text)
    result.extend(touch_facts(stretch["months"]))
    return result


def another_text(facts: dict) -> str:
    """Gives the paragraph on the next strongest stretch, or a sentence
    that there is none apart from the strongest one.

    It can come before or after the strongest stretch, and it can be below
    the average month, so the words fit all of these.
    """
    another = roles_of(facts).get("another")
    if another is None:
        return (
            "No other six months stand apart from your strongest stretch in "
            "these five years."
        )
    stretch = role_stretch(facts, another)
    return (
        f"Your {TOPIC.names.another.lower()} lies apart from it: "
        f"{stretch['dates']}. It averages {number_text(stretch['average'])}, "
        f"next to {number_text(average(facts['months']))} for all 60 months. "
        "It suits a step of its own, such as learning a skill, testing an "
        "idea or meeting new people."
    )


STRENGTH_WORDS = {
    "stronger": "That is clear support for you, so a step that you have "
                "prepared well may find it easier here.",
    "ordinary": "That is ordinary support for you, so see it as the better "
                "time to act, not as a sure thing.",
    "quieter": "Even this stretch has mild support, so treat the timing as a "
               "loose guide and rely on preparation.",
}


def windows_section(facts: dict, told: dict) -> dict:
    """Gives the section about the strongest and the next strongest six
    months. The strongest one is explained by its dasha periods first.
    """
    best = facts["stretches"]["best"]
    scores = [month["score"] for month in facts["months"]]
    band = band_in(min(scores), max(scores), best["average"])
    paragraphs = [
        f"From {best['dates']}, your months average "
        f"{number_text(best['average'])} out of 10, {range_words(facts)}. "
        f"{STRENGTH_WORDS[band]}",
        *equal_sentences(best),
    ]
    lift = lift_paragraph(facts, best["months"])
    if lift:
        paragraphs.append(lift)
    paragraphs.extend([
        *why_paragraphs(facts, best["months"], True, told),
        "To get ready, you could update your work samples, speak to people who "
        "know your work, and think about what you would say yes to. A good "
        "period helps most when the request is already prepared.",
        another_text(facts),
    ])
    keep = [best["dates"]]
    when = [f"Ask, apply or launch from {best['dates']}."]
    found_open = open_span_end(facts)
    found_early = early_span(facts)
    if found_open is not None:
        when = [
            f"Ask, apply or launch now or later, until {found_open[1]}; "
            f"{best['dates']} scores highest."
        ]
    elif found_early is not None:
        when = [
            f"Ask, apply or launch from {found_early[0]} to "
            f"{found_early[1]}; {best['dates']} scores highest."
        ]
    another = roles_of(facts).get("another")
    if another:
        dates = role_stretch(facts, another)["dates"]
        keep.append(dates)
        when.append(f"Use {dates} for a step of its own.")
    return section(
        "windows", "Your strongest six months, and the next strongest",
        paragraphs, stretch_facts(facts, best),
        keep=keep,
        found=[
            f"Out of 60 months, {best['dates']} scores highest as a block of "
            "six.",
        ],
        when=when,
        helps=[prepare_tip(facts)],
    )


def month_total(months: list[dict]) -> float:
    """Takes some months. Gives the total of their scores."""
    total = 0.0
    for month in months:
        total += month["score"]
    return total


def quiet_section(facts: dict, told: dict) -> dict:
    """Gives the section about the quietest or least supported six months,
    the same ones that the shared chapters name. When the months are even,
    it is about the six months with the lowest average.
    """
    quietest = facts["stretches"]["quietest"]
    role = quiet_role(facts)
    stretch = quietest
    heading = "Your quieter months"
    meaning = "Your months are even, so this is only a little below the rest."
    if role is not None:
        stretch = role_stretch(facts, role)
        heading = f"Your {role['name'].lower()}"
        meaning = (
            "That lies in the quieter third of your own range: a time for "
            "preparing and finishing."
        )
        if role["role"] == "least":
            meaning = (
                f"Even that is {TOPIC.names.bands['ordinary']} support for "
                "you, so there is no long quiet period to plan around."
            )
    lowest = ""
    if abs(month_total(stretch["months"])
           - month_total(quietest["months"])) < TINY:
        lowest = ", and no six months in a row average less"
    paragraphs = [
        f"From {stretch['dates']}, your months average "
        f"{number_text(stretch['average'])} out of 10{lowest}. {meaning}",
    ]
    if stretch["start"] == quietest["start"]:
        paragraphs.extend(equal_sentences(quietest))
    paragraphs.extend([
        *why_paragraphs(facts, stretch["months"], False, told),
        "A low score is no reason to turn down an offer that is right for you, "
        "and a high one is no reason to leave a job. The terms, the people and "
        "your own situation count for more than a chart.",
    ])
    return section(
        "quiet", heading, paragraphs, stretch_facts(facts, stretch),
        keep=[stretch["dates"]],
    )


def leading_fields(facts: dict) -> dict:
    """Gives the planets that lead for the field of work, with ties.

    "first" holds the planet with the most points, or all that share them.
    "second" holds the next one, or all that share that place. It is empty if
    several planets share the first place, or if the rest have no points.
    """
    rows = facts["fields"]
    first = []
    for row in rows:
        if row["points"] == rows[0]["points"]:
            first.append(row)
    second = []
    if len(first) == 1 and rows[1]["points"] > 0:
        for row in rows[1:]:
            if row["points"] == rows[1]["points"]:
                second.append(row)
    return {"first": first, "second": second}


def row_planets(rows: list[dict]) -> list[str]:
    """Takes rows of the fields table. Gives their planets."""
    planets = []
    for row in rows:
        planets.append(row["planet"])
    return planets


def fields_opening(leading: dict) -> str:
    """Says which planets lead for the field of work, and with how much."""
    first = leading["first"]
    second = leading["second"]
    names = capital(names_text(row_planets(first)))
    points = points_word(first[0]["points"])
    if len(first) > 1:
        return (
            f"{names} share the first place for your kind of work, with "
            f"{points} each."
        )
    text = f"{names} speaks loudest about your kind of work, with {points}."
    if not second:
        return text
    names = capital(names_text(row_planets(second)))
    points = points_word(second[0]["points"])
    if len(second) == 1:
        return f"{text} {names} comes second, with {points}."
    return f"{text} {names} share the second place, with {points} each."


def fields_section(facts: dict) -> dict:
    """Gives the section about the fields of work that suit the chart, with
    the old families of Phaladeepika and our modern reading of them.
    """
    leading = leading_fields(facts)
    shown = leading["first"] + leading["second"]
    paragraphs = [
        f"{fields_opening(leading)} The points come from the 10th house, "
        "counted from the lagna, the Moon and the Sun. The table compares all "
        "seven planets.",
    ]
    reasons = []
    for row in shown:
        name = row["planet"]
        paragraphs.append(
            f"For {with_the(name)} the old book names {OLD_FIELDS[name]}. In "
            f"today's work we read it as {MODERN_FIELDS[name]}. It suits "
            f"roles with {WORK_THEMES[name][0]}."
        )
        reasons.extend(row["reasons"])
    if len(shown) > 1:
        paragraphs.append(
            "Such fields often mix, so you could look for roles that join more "
            "than one of them."
        )
    paragraphs.append(
        "The old book is Phaladeepika, chapter 5, written centuries ago for "
        "the trades of its day; each verse names a few more than the table "
        "has room for. The modern roles next to them are our own reading for "
        "today's work. If your present field is not among them, nothing is "
        "wrong. Look for the same qualities inside it."
    )
    rows = []
    for row in facts["fields"]:
        planet = row["planet"]
        rows.append([
            planet, OLD_FIELDS[planet], MODERN_FIELDS[planet],
            str(row["points"]),
        ])
    return section(
        "fields", "Fields that suit your chart", paragraphs, reasons,
        table={"head": ["Planet", "In the old book", "Today, in our reading",
                        "Points"], "rows": rows},
    )


def sky_rows(months: list[dict]) -> list[list[str]]:
    """Takes the 60 months. Gives each stay of Jupiter and Saturn in a sign.

    Signs in which they neither help nor slow work are left out.
    """
    effects = {"helps": "Helps", "slows": "Asks for patience"}
    rows = []
    for key, name in (("jupiter", "Jupiter"), ("saturn", "Saturn")):
        stays = []
        for month in months:
            sky = month[key]
            if stays and stays[-1]["sky"]["sign"] == sky["sign"]:
                stays[-1]["last"] = month["month"]
            else:
                stays.append({
                    "sky": sky, "first": month["month"], "last": month["month"],
                })
        for stay in stays:
            if stay["sky"]["effect"] == "neutral":
                continue
            rows.append([
                f"{name} in {stay['sky']['sign']}",
                dates_text(stay["first"], stay["last"]),
                ordinal(stay["sky"]["from_moon"]),
                effects[stay["sky"]["effect"]],
            ])
    return rows


def sky_section(facts: dict) -> dict:
    """Gives the table of the signs in which Jupiter and Saturn count."""
    rows = sky_rows(facts["months"])
    table = None
    if rows:
        table = {
            "head": ["Planet in the sky", "Dates", "From your Moon",
                     "For work"],
            "rows": rows,
        }
    return section(
        "sky", "Jupiter and Saturn, sign by sign",
        [
            "Jupiter and Saturn move slowly, so they colour whole years. "
            "Jupiter stays in a sign for about a year, Saturn for about two "
            "and a half. Both turn back for some months each year, so a sign "
            "can come more than once.",
            "The place is counted from the sign your Moon is in, with that "
            "sign as the 1st. In all other months the two planets neither help "
            "nor slow your work from there.",
            "They also give a little support, half a point, while they pass "
            "through or aspect your 10th house or the sign of its lord. Those "
            "dates are in the list at the end of each year.",
        ],
        table=table,
        rewrite=False,
    )


def sky_cell(facts: dict, month: dict) -> str:
    """Takes a month. Gives the new signs of Jupiter and Saturn in it, with
    their houses from the lagna: "Jupiter into Leo (11th)", or "".
    """
    texts = []
    for planet, sign in month["changes"]:
        house = count_houses(facts["lagna"], SIGNS.index(sign))
        word = "back into" if is_turn_back(facts, month, planet) else "into"
        texts.append(
            f"{planet} {word} {sign_name(sign)} ({ordinal(house)})"
        )
    return "; ".join(texts)


def months_section(facts: dict) -> dict:
    """Gives the table of all 60 months: band, score, the three running
    dasha periods and the new signs of Jupiter and Saturn. No AI touches it.
    """
    rows = []
    for month in facts["months"]:
        periods = "none"
        if month["lords"]:
            names = list(month["lords"])
            if month["part"]:
                names.append(month["part"])
            periods = ", ".join(names)
        rows.append([
            str(month["month"]), month["band"], f"{month['score']:.1f}",
            periods, sky_cell(facts, month),
        ])
    return section(
        "months", "All 60 months",
        [
            "This table gives every month of the five years. Support is the "
            "band of the month for you: stronger, ordinary or quieter, "
            "measured against your own 60 months. The score is on our 0 to 10 "
            "scale.",
            "The dasha periods are the mahadasha, the antardasha and the short "
            "period (pratyantardasha) in the middle of the month, in this "
            "order. \"Jupiter and Saturn\" names the first month in whose "
            "middle one of the two stands in a new sign, with its house "
            "counted from your lagna. The day of each move is in the five years "
            "above.",
        ],
        table={"head": ["Month", "Support", "Score", "Dasha periods",
                        "Jupiter and Saturn"], "rows": rows},
        rewrite=False,
    )


# The same in every report, because the public method page shows it too. That
# page has no tables, so every rule has to be in the text.
METHOD_TEXT = [
    "Each planet gets points for its links to career: 4 if it rules the 10th "
    "house, 3 if it sits there, 2 if it rules the 11th or 1st, 1 if it rules "
    "the 2nd or 9th, 2 if it rules the 10th from the Moon, 2 if it sits with "
    "the 10th lord, and 1 if it aspects the 10th. The Sun, Mercury, Jupiter "
    "and Saturn get 1 more. A planet that only sits in the 2nd, 6th or 11th "
    "house, or only rules the 6th, gets no points; the report still names "
    "that place.",
    "Rahu and Ketu rule and aspect no house here. Besides the points for where "
    "they sit, they get half the points of the best linked planet in their "
    "sign, or of the lord of the sign if they sit alone.",
    "Each month gets 0 to 10 points. Up to 5 come from the links of the two "
    "running dasha lords, with 40% for the mahadasha and 60% for the "
    "antardasha. The planet with the most link points in the chart gives its "
    "full share, and the others give less in proportion.",
    "The condition of the two lords adds up to 2 points in the same shares: 2 "
    "for strong, 1 for medium and 0 for weak. In the strength table, strong "
    "begins at 6 points and medium at 1. For Rahu and Ketu the lord of their "
    "sign is used.",
    "Jupiter adds 1 in the 2nd, 5th, 7th, 9th or 11th sign from the Moon. "
    "Saturn adds 1 in the 3rd, 6th or 11th, and takes 1 away in the 12th, 1st, "
    "2nd, 4th or 8th. Phaladeepika calls Saturn difficult in four more signs, "
    "which we skip. Following modern practice, each adds half a point while it "
    "passes through or aspects the 10th house or the sign of its lord.",
    "The book then compares your months with each other: the top third of "
    "your own range is called stronger, the middle third ordinary and the "
    "bottom third quieter. When all months lie within 1 point of each other, "
    "they count as even. On the scale itself, six months that average 5.5 or "
    "more count as supportive. A year whose average is at least 0.5 above "
    "your average month, or above it and in the top third of your range, is "
    "a year to push. One at least 0.5 below it, or below it and in the "
    "bottom third, is a building year. The others are years of steady work.",
    "The first month is the month in which a report is made. The middle of "
    "each month counts, so a change of dasha or sign can differ by some days.",
    "The strongest and the quietest stretch are the six months in a row with "
    "the highest and the lowest total. Of equal ones, the earliest is shown "
    "first. The next strongest stretch is the best one that begins at least "
    "12 months before or after the strongest one and lies outside the "
    "stronger months next to it. When six months outside those average "
    "within 0.5 of the highest, the best of them is the next strongest "
    "stretch, however near it lies. The quietest stretch is named outside "
    "both.",
    # The rules of "Your plans, dated" in four paragraphs (houses, points,
    # what a window is, which window is named): as one they were 272 words.
    "Your plans, dated: the 10th and 6th houses stand for career and daily "
    "work, the 4th, 5th and 9th for education, learning and higher learning, "
    "and the 2nd and 11th for income and gains. The houses are from Brihat "
    "Parashara Hora Shastra chapter 11; the combination is our own modern "
    "method.",
    "A month gets 2 when the lord of its antardasha rules one of a plan's "
    "houses, and 1 when the lord of its pratyantardasha does. Rahu and Ketu "
    "rule no sign, so they are never one of these lords. A new job also "
    "gets 1 inside the strongest stretch, study 1 when Jupiter is in the 5th "
    "or 9th sign from the Moon, and a raise 1 when Jupiter is in the 10th or "
    "11th sign from the lagna.",
    "A window is the whole antardasha of such a lord, or, where none runs, a "
    "run of months with points from a pratyantardasha or Jupiter. Windows of "
    "an antardasha come first, then the one with the most points in its "
    "best months, the higher month score and the earliest; \"most in\" names "
    "those best months. A window that ends in the month of the report is "
    "left out.",
    "When the chosen window is open already or ends within 2 months, the "
    "next one that begins after it and at least 2 months later is named "
    "too, or the table says that there is none. When it begins 12 or more "
    "months ahead, the best window that begins in the next 12 months is "
    "named, with its real end, and by its best months only if it covers 11 "
    "or more of them.",
    "For the fields of work we take the lord of the 10th sign from the lagna, "
    "the Moon and the Sun. The planet that rules its sign in D9 gets 4 points "
    "for the lagna, 2 for the Moon and 1 for the Sun. A planet also gets 3 if "
    "it sits in the 10th house, 2 if it rules it and 1 if it aspects it. The "
    "modern roles next to each old field are our own reading of them.",
    "Sources: Brihat Parashara Hora Shastra chapters 11, 21, 34, 47 and 48 for "
    "houses, lords and dashas, and 6 and 7 for D10, which gives no points. "
    "Phaladeepika chapters 5, 15 and 26 for fields, natural planets of work "
    "and transits. The number of points for each rule is our own choice.",
]


def method_section(facts: dict) -> dict:
    """Gives the section that explains the calculation. No AI touches it."""
    rows = []
    for name in PLANET_NAMES:
        links = facts["links"][name]
        texts = []
        for link in links:
            texts.append(f"{link.text} ({link.points:g})")
        links_text = "No link"
        place = unscored_place(facts["book"], name)
        if texts:
            links_text = f"{name} {'; '.join(texts)}"
        elif place:
            links_text = f"{name} {place} (0)"
        rows.append([name, links_text, f"{link_total(links):g}"])
    rows.sort(key=lambda row: -float(row[2]))
    return section(
        "method", "How we worked this out", list(METHOD_TEXT),
        table={"head": ["Planet", "Links to career", "Points"], "rows": rows},
        rewrite=False,
    )


def build_graphic(facts: dict) -> dict:
    """Gives the drawing: one bar for each month, in five rows.

    The height of a bar is its score; its look is its band for this person.
    Each year shows its kind (push, steady work, build and learn).
    """
    years = []
    for year in facts["years"]:
        bars = []
        for month in year["months"]:
            bars.append({
                "score": month["score"], "look": BAND_LOOKS[month["band"]],
                "title": f"{month['month']}: {month['score']} out of 10, "
                         f"{month['band']} for you",
            })
        years.append({
            "name": f"Year {year['number']}", "dates": year["dates"],
            "average": year["average"],
            "level": YEAR_KINDS[year["kind"]][0], "bars": bars,
        })
    return {"kind": "months", "years": years, "legend": list(MONTH_LEGEND)}


# --- The top of the report --------------------------------------------------

def best_point(facts: dict) -> str:
    """Gives the first key point: the strongest stretch, with the age at its
    start, and whether its lead is small.
    """
    best = facts["stretches"]["best"]
    line = (
        f"{best['dates']} is your strongest stretch for work"
        f"{age_part(facts, best['months'][0]['month'])}"
    )
    if not lead_is_clear(timing_of(facts)):
        line += ", with others close behind"
    return f"{line}."


def second_point(facts: dict) -> str:
    """Gives the key point on the next twelve months, or on the next
    strongest stretch when the strongest one is open or near. When the
    nearest run of stronger months lies inside the strongest stretch, it
    says that the strongest stretch is the nearest good one too.
    """
    timing = timing_of(facts)
    today = facts["book"]["today"]
    found_open = open_span_end(facts)
    if found_open is not None:
        return (
            "Your support is already high now and stays so until "
            f"{found_open[1]}."
        )
    if not strongest_is_soon(timing, today):
        if near_is_best(facts):
            return near_best_line(facts)
        return next_year_line(
            timing, today, facts["book"], TOPIC.names, short=True
        )
    another = roles_of(facts).get("another")
    if another is None:
        return ""
    stretch = another["stretch"]
    return (
        f"Your {TOPIC.names.another.lower()} is {stretch.dates}"
        f"{age_part(facts, stretch.start)}."
    )


def job_dates(facts: dict, window: dict) -> str:
    """Takes a window for a new job. Gives its best months, as in the table
    of the plans: the peak, the days of a short period, or all of it."""
    if window["peak"]:
        return places_text(facts, *window["peak"])
    if goes_on(facts, window):
        return f"the time from {facts['months'][window['first']]['month']}"
    if window["first"] == window["last"] and not window["antar"]:
        days = part_days(facts, window["first"])
        if window["part"] and days:
            return days
    return places_text(facts, window["first"], window["last"])


def job_point(facts: dict) -> str:
    """Gives the key point on a new job, because "When will I get a job?" is
    what most readers want to know: the best months of the window with the
    most support, and those of the next twelve months when it is later.
    """
    job = next(plan for plan in facts["plans"] if plan["id"] == "job")
    if job["best"] is None:
        return ""
    best = job_dates(facts, job["best"])
    line = f"For a new job, {best} has the most support."
    if job["near"] is None:
        return line
    if is_whole_year(job["near"]) and not job["near"]["peak"]:
        sooner = "most of the next 12 months has some"
    elif job["near"]["first"] == 0 and not job["near"]["peak"]:
        sooner = f"{job_dates(facts, job['near'])} is open now"
    else:
        sooner = f"{job_dates(facts, job['near'])} comes sooner"
    longer = f"For a new job, {best} has the most support, and {sooner}."
    return longer if len(longer) <= KEY_POINT_LENGTH else line


def years_point(facts: dict) -> str:
    """Gives the five year labels as one key point. Years in a row with the
    same label are named together: "build and learn in years 1 to 3, push in
    year 4, steady work in year 5".
    """
    labels = []
    for year in facts["years"]:
        labels.append(YEAR_KINDS[year["kind"]][0])
    if len(set(labels)) == 1:
        return (
            "Your five years are close to each other, so steady work counts "
            "in each of them."
        )
    groups = []
    for number, label in enumerate(labels, start=1):
        if groups and groups[-1][0] == label:
            groups[-1][2] = number
        else:
            groups.append([label, number, number])
    texts = []
    for label, first, last in groups:
        if first == last:
            texts.append(f"{label} in year {first}")
        elif last == first + 1:
            texts.append(f"{label} in years {first} and {last}")
        else:
            texts.append(f"{label} in years {first} to {last}")
    line = f"Year by year: {', '.join(texts)}."
    if len(line) > KEY_POINT_LENGTH:
        line = f"Year by year: {', '.join(labels)}."
    return line


def field_point(facts: dict) -> str:
    """Gives the key point on the field of work, in modern words."""
    first = leading_fields(facts)["first"]
    if len(first) == 1:
        field = first[0]["planet"]
        return (
            f"For your field of work, {with_the(field)} speaks loudest: "
            f"{MODERN_FIELDS[field]}."
        )
    if len(first) == 2:
        line = (
            f"Two fields tie for first: {MODERN_FIELDS[first[0]['planet']]}; "
            f"{MODERN_FIELDS[first[1]['planet']]}."
        )
        if len(line) <= KEY_POINT_LENGTH:
            return line
        # Too long for a key point: the first role of each, and a pointer.
        names = []
        for row in first:
            names.append(MODERN_FIELDS[row["planet"]].split(", ")[0])
        return (
            f"Two fields tie for first: {names[0]} and {names[1]}, with more "
            "roles in the fields chapter."
        )
    return (
        f"For your field of work, {names_text(row_planets(first))} share the "
        "first place."
    )


def turn_point(facts: dict) -> str:
    """Gives the key point on a new mahadasha, which comes only a few times
    in a life. Without one it is the quietest stretch, and when the months
    are even the antardasha that sets the tone now.
    """
    changes = maha_change_points(facts["book"])
    if changes:
        return changes[0]
    return quiet_point(facts) or tone_point(facts)


def tone_point(facts: dict) -> str:
    """Gives the key point on the antardasha that sets the tone now."""
    spans = dasha_spans(facts["months"])
    if not spans:
        return ""
    running = spans[0]["lords"][1]
    return (
        f"Until {spans[0]['last']}, {with_the(running)} sets the tone: "
        f"{WORK_THEMES[running][0]}."
    )


def quiet_point(facts: dict) -> str:
    """Gives the key point on the quietest or least supported stretch, or ""
    when the months are even.
    """
    role = quiet_role(facts)
    if role is None:
        return ""
    stretch = role["stretch"]
    if role["role"] == "quiet":
        return (
            f"Your quietest stretch, good for preparing and finishing, is "
            f"{stretch.dates}."
        )
    return (
        f"Your least supported stretch, {stretch.dates}, is still ordinary "
        "for you."
    )


def key_points(facts: dict) -> list[str]:
    """Takes the facts. Gives the report in four to six short lines: the
    strongest stretch, the coming months, the months for a new job, the five
    years, the field of work and one turn (turn_point). One more line says
    how firm the dates are.
    """
    points = []
    for line in (best_point(facts), second_point(facts), job_point(facts),
                 years_point(facts), field_point(facts), turn_point(facts)):
        if line and line not in points:
            points.append(line)
    return [*points, support_point(facts["book"])]


def focus_planets(facts: dict) -> list[dict]:
    """Takes the facts. Gives the planets to mark in the birth chart."""
    candidates = [
        (facts["tenth_lord"], "rules your 10th house"),
    ]
    spans = dasha_spans(facts["stretches"]["best"]["months"])
    if spans:
        longest = max(spans, key=lambda span: span["last"] - span["first"])
        candidates.append((
            longest["lords"][1], "runs an antardasha in your strongest months",
        ))

    leading = leading_fields(facts)
    words = "speaks loudest for your field of work"
    if len(leading["first"]) > 1:
        words = "shares first place for your field of work"
    for planet in row_planets(leading["first"]):
        candidates.append((planet, words))
    for name in facts["in_tenth"]:
        candidates.append((name, "sits in your 10th house"))
    words = "comes second for your field of work"
    if len(leading["second"]) > 1:
        words = "shares second place for your field of work"
    for planet in row_planets(leading["second"]):
        candidates.append((planet, words))
    return pick_focus(candidates)


# How a planet likes to work, for the part "fits best with".
WORK_STYLES = {
    "Sun": "a role with a clear title, where one person decides and answers "
           "for it",
    "Moon": "work with people you can look after, in a place that feels safe",
    "Mars": "short projects with a goal, a deadline and room to act",
    "Mercury": "varied desk work with writing, numbers and many contacts",
    "Jupiter": "a trusted place as adviser, teacher or guide of a team",
    "Venus": "a friendly team, good design and contact with clients",
    "Saturn": "a steady position with rules, long tasks and fair credit for "
              "patience",
}

# The legend of the drawing of field points, by the look of a bar.
FIELD_LEGEND = (
    {"look": "marigold", "label": "Most points"},
    {"look": "ink", "label": "Among the top three"},
    {"look": "field", "label": "Fewer points"},
)


def most_field_points(fields: list[dict]) -> str:
    """Takes the planets of the field of work, most points first. Says which
    has the most, or which ones share the most.
    """
    most = fields[0]["points"]
    shared = [row["planet"] for row in fields if row["points"] == most]
    if len(shared) == 1:
        return (
            f"{start_with_the(shared[0])} has {points_word(most)} for your "
            "field of work, more than any other planet."
        )
    return (
        f"{capital(names_text(shared))} have the most points for your field "
        f"of work, {most} each."
    )


def fits_chapter(facts: dict) -> tuple[list[dict], list[dict]]:
    """Says which fields and which ways of working suit the chart."""
    rows = []
    bars = []
    best_points = facts["fields"][0]["points"]
    for place, row in enumerate(facts["fields"]):
        planet = row["planet"]
        reason = "no link with your 10th house"
        if row["reasons"]:
            reason = row["reasons"][0].rsplit(" (", 1)[0]
        rows.append([planet, WORK_STYLES[planet], reason])
        look = "field"
        if row["points"] == best_points:
            look = "marigold"
        elif place < 3:
            look = "ink"
        bars.append({
            "name": planet, "value": row["points"], "look": look,
            "text": points_word(row["points"]), "planet": planet,
        })
    first = facts["fields"][0]["planet"]
    leads = "The planet that leads your fields"
    if facts["fields"][1]["points"] == best_points:
        leads = "One of the planets that lead your fields"
    best = facts["stretches"]["best"]
    when = [
        f"A change towards this style has the most support from "
        f"{best['dates']}.",
    ]
    another = roles_of(facts).get("another")
    if another:
        when.append(
            f"The next good time for it is "
            f"{role_stretch(facts, another)['dates']}."
        )
    style = section(
        "fits", "The way of working that suits you",
        [
            "Two people can do the same job in quite different ways. "
            f"{leads}, {with_the(first)}, also shows your natural style: "
            f"{WORK_STYLES[first]}.",
            "Field points and timing points measure different things, so a "
            "planet can rank differently in the two. The points here count "
            "what colours your field; the table of career links at the end "
            "of this book counts what drives your timing. A planet low in "
            "this table closes no field of work.",
        ],
        table={"head": ["Planet", "Way of working", "Why"], "rows": rows[:4]},
        rewrite=False,
        found=[
            most_field_points(facts["fields"]),
        ],
        when=when,
        helps=[
            "Compare the next offer with this table before you compare the "
            "salary.",
        ],
    )
    drawing = bars_scene(
        "fits", "Which planets speak for your work",
        "Points from the 10th house, its lord and D9. The longest bar fits "
        "best.", bars, max(best_points, 1),
    )
    drawing["legend"] = list(FIELD_LEGEND)
    parts = [style, fields_section(facts), government_section(facts)]
    return chapter(FITS, parts), [drawing]


def government_section(facts: dict) -> dict:
    """Gives the section on government service (career_service.py), with the
    fields that lead and the best window for a new job."""
    leading = leading_fields(facts)
    planets = row_planets(leading["first"] + leading["second"])
    job = next(plan for plan in facts["plans"] if plan["id"] == "job")
    dates = window_dates(facts, job["best"]) if job["best"] else ""
    book = facts["book"]
    past_exams = age_on(book["born"], book["day"]) >= PAST_EXAMS_AGE
    return service_section(facts["service"], planets[:2], dates, past_exams)


def open_span_end(facts: dict) -> tuple[str, Month] | None:
    """Gives ("span" or "run", last month) when high support is open now and
    reaches the strongest stretch, which itself begins later: the span in
    which support stays close to its highest ("span"), or else a run of
    stronger months that covers the strongest stretch ("run"). None in all
    other cases.
    """
    timing = timing_of(facts)
    today = facts["book"]["today"]
    best = timing.best
    if best.start - today <= 0:
        return None
    low, high = span_places(timing)
    if span_is_wider(timing) and timing.months[low].month - today <= 0:
        return "span", timing.months[high].month
    near = nearest_stretch(timing, today)
    if (near is not None and near.start - today <= 0
            and near.end - best.end >= 0):
        return "run", near.end
    return None


def open_line(facts: dict) -> str:
    """Gives the line for a strongest stretch that lies inside high support
    which is open already, or "" (see open_span_end).
    """
    found = open_span_end(facts)
    if found is None:
        return ""
    kind, end = found
    best = timing_of(facts).best
    if kind == "span":
        return (
            f"Your support is already high now and stays so until {end}; "
            f"{from_to(best.start, best.end)} scores highest by a small "
            "margin."
        )
    return (
        f"Your stronger months have begun already and run until {end}; "
        f"{from_to(best.start, best.end)} scores highest within them."
    )


def early_span(facts: dict) -> tuple[Month, Month] | None:
    """Gives (first month, last month) of the span in which support stays
    close to its highest (timing_words.span_places) when that span begins
    after this month but before the strongest stretch, so that the months
    before the strongest stretch serve nearly as well. None in all other
    cases; a span that is open now is open_span_end's case.
    """
    timing = timing_of(facts)
    if not span_is_wider(timing):
        return None
    low, high = span_places(timing)
    start = timing.months[low].month
    if start - facts["book"]["today"] <= 0 or low >= timing.best.first:
        return None
    return start, timing.months[high].month


def early_line(facts: dict) -> str:
    """Gives the first tip of the chapter on dates when support comes close
    to its highest before the strongest stretch (early_span), or "": the
    reader gets ready for the first of those months, not for the strongest
    stretch, which leads by a small margin only.
    """
    found = early_span(facts)
    if found is None:
        return ""
    start, end = found
    best = timing_of(facts).best
    return (
        f"Your support comes close to its highest in {start} and stays so "
        f"until {end}; {from_to(best.start, best.end)} scores highest by a "
        f"small margin, so get ready before {start}."
    )


def support_begins(facts: dict) -> Month:
    """Gives the month from which support is close to its highest: the
    start of an early span (early_span), else the start of the strongest
    stretch. The tips on getting ready count from it.
    """
    found = early_span(facts)
    if found is not None:
        return found[0]
    return timing_of(facts).best.start


def prepare_tip(facts: dict) -> str:
    """Gives the "What helps" line of the chapter on the strongest six
    months. It never asks the reader to prepare "two months earlier" for
    months that have begun already or begin within LATER_FROM months.
    """
    today = facts["book"]["today"]
    begins = support_begins(facts)
    away = begins - today
    if away <= 0 or open_span_end(facts) is not None:
        return (
            "Your support is high now, so have your samples, references and "
            "the exact sentence with which you will ask ready this month."
        )
    if away <= LATER_FROM:
        return (
            f"Your support rises in {begins}, so get your samples, references "
            "and the exact sentence with which you will ask ready now."
        )
    return (
        f"Prepare two months before {begins}: samples, references and the "
        "exact sentence with which you will ask."
    )


def near_is_best(facts: dict) -> bool:
    """True if the nearest run of stronger months (timing_words.
    nearest_stretch) begins inside the strongest stretch, so that it is the
    strongest stretch seen once more with shorter dates.
    """
    timing = timing_of(facts)
    near = nearest_stretch(timing, facts["book"]["today"])
    return near is not None and near.first >= timing.best.first


def near_best_line(facts: dict) -> str:
    """Gives the line that names the strongest stretch as the nearest good
    one (near_is_best).
    """
    return (
        "Your strongest stretch is also your nearest good one: it opens in "
        f"{timing_of(facts).best.start}."
    )


def adjust_when(facts: dict, item: dict) -> None:
    """Takes the shared section on the windows. When the strongest stretch
    lies inside high support that is open now, or that begins before it,
    its first tip says so instead of asking the reader to get ready for the
    strongest stretch alone. A nearest good stretch that lies inside the
    strongest stretch is not named again with other dates, and a line of
    "When it matters" that repeats the dates of a line before it is left
    out.
    """
    line = open_line(facts)
    away = timing_of(facts).best.start - facts["book"]["today"]
    if not line and 0 < away <= NEAR_MONTHS:
        # The tip of a strongest stretch some months away, which would ask
        # the reader to get ready for it. A strongest stretch further away
        # keeps the shared tip on the nearest good stretch.
        line = early_line(facts)
    if line and item["helps"]:
        item["helps"][0] = line
    inside = ""
    if near_is_best(facts):
        timing = timing_of(facts)
        near = nearest_stretch(timing, facts["book"]["today"])
        inside = TOPIC.names.nearest_line.format(
            dates=from_to(near.start, near.end)
        )
    kept = []
    seen = []
    for text in item["when"]:
        if text == inside:
            continue
        dates = full_dates(text)
        if len(dates) == 2 and dates in seen:
            continue
        seen.append(dates)
        kept.append(text)
    item["when"] = kept


MONTH_NAMES = (
    "January|February|March|April|May|June|July|August|September|October|"
    "November|December"
)


def full_dates(text: str) -> list[str]:
    """Takes a text. Gives its months with their years, in order: "May to
    October 2027" gives ["May 2027", "October 2027"].
    """
    text = re.sub(
        rf"\b({MONTH_NAMES}) to ({MONTH_NAMES}) (\d{{4}})",
        r"\1 \3 to \2 \3", text,
    )
    return re.findall(rf"\b(?:{MONTH_NAMES}) \d{{4}}", text)


def line_tags(line: str) -> frozenset:
    """Takes a line. Gives the topic tags of all its sentences together."""
    tags = set()
    for sentence in split_sentences(line):
        tags |= tags_of(sentence)
    return frozenset(tags)


WORK_HELP = (
    "Pick one strength named here and use it in one task at work this week."
)


def table_helps() -> frozenset:
    """Gives every "What helps" line of the meaning tables (planet in house
    and in sign, lord in house, the slow planets from the Moon and the Moon
    stars).
    """
    lines = set()
    for table in (PLANET_IN_HOUSE, PLANET_IN_SIGN, LORD_IN_HOUSE, FROM_MOON):
        for row in table.values():
            for entry in row.values():
                lines.add(entry.helps)
    for star in NAKSHATRA_MEANINGS.values():
        lines.add(star.helps)
    return frozenset(lines)


# Money sentences about spending and saving, not earning (our own choice of
# text, no astrology): a career book keeps income, pay and gains, but not
# "Spending tends to drift towards escape" or "A simple list of what may be
# spent". Only sentences tagged money and not work (sentence_tags) are read.
SPENDING_WORDS = re.compile(
    r"\b(?:spend\w*|spent|expenses?|costs?|bills?|purses?|budgets?|buy\w*|"
    r"bought|shopping|luxur\w*|debts?|loans?|set aside|use up|cheaper)\b",
    re.IGNORECASE,
)
BACK_REFERENCE = re.compile(rf"^(?:{'|'.join(BACK_REFERENCES)})\b")


def is_spending(sentence: str) -> bool:
    """True if a sentence speaks of spending or saving money and not of
    work (SPENDING_WORDS).
    """
    tags = tags_of(sentence)
    return (
        "money" in tags and "work" not in tags
        and SPENDING_WORDS.search(sentence) is not None
    )


def without_spending(text: str) -> str:
    """Takes a text. Gives it without its sentences on spending
    (is_spending). A sentence right after a dropped one that leans on it
    ("It", "This", "So" and the like, sentence_tags.BACK_REFERENCES) goes
    too, as in sentence_tags.pick.
    """
    kept = []
    dropped = False
    for sentence in split_sentences(text):
        leans_back = dropped and BACK_REFERENCE.match(sentence) is not None
        if is_spending(sentence) or leans_back:
            dropped = True
            continue
        kept.append(sentence)
        dropped = False
    return " ".join(kept)


def drop_spending(sections: list[dict]) -> None:
    """Takes the shared sections. Takes the sentences on spending out of
    their paragraphs and of the paragraphs of their cards; a paragraph with
    nothing left goes. A paragraph without such a sentence stays exactly as
    it was.
    """
    def cleaned(paragraphs: list[str]) -> list[str]:
        """Gives the paragraphs without their sentences on spending."""
        result = []
        for paragraph in paragraphs:
            if any(is_spending(part) for part in split_sentences(paragraph)):
                paragraph = without_spending(paragraph)
            if paragraph:
                result.append(paragraph)
        return result

    for item in sections:
        item["paragraphs"] = cleaned(item["paragraphs"])
        for one_card in item["cards"]:
            one_card["paragraphs"] = cleaned(one_card["paragraphs"])


def is_work_help(line: str, from_tables: frozenset) -> bool:
    """True if a "What helps" line fits a career book: a line of the
    meaning tables only when it speaks of work or money (sentence_tags) and
    not of spending or saving (is_spending), and every line of the book's
    own.
    """
    if line not in from_tables:
        return True
    if any(is_spending(part) for part in split_sentences(line)):
        return False
    return bool(line_tags(line) & TOPIC.keeps)


def keep_work_lines(sections: list[dict]) -> None:
    """Keeps the "What helps" lines of the shared chapters on the topic of
    this book. The meaning tables also hold general lines, such as "A fixed
    weekly call with one friend keeps time alone from turning into
    distance"; a career book keeps only those that speak of work or money.
    The shared chapters' own tips stay.
    """
    from_tables = table_helps()
    had_helps = {}
    for item in sections:
        if item["helps"]:
            had_helps.setdefault(item["chapter"], item)
        item["helps"] = [
            line for line in item["helps"]
            if is_work_help(line, from_tables)
        ]
        for one_card in item["cards"]:
            lists = []
            for named in one_card["lists"]:
                items = named["items"]
                if named["name"] == "What helps":
                    items = [line for line in items
                             if is_work_help(line, from_tables)]
                if items:
                    lists.append({**named, "items": items})
            one_card["lists"] = lists
    for title, first in had_helps.items():
        # Every chapter keeps a "What helps" box: one line of the book's
        # own where all lines of the tables were about other topics.
        if not any(item["helps"] for item in sections
                   if item["chapter"] == title):
            first["helps"] = [WORK_HELP]


SKY_TAGS_NOTE = (
    "The tags on these cards follow the score of this book. Saturn counts as "
    "slower only in the 12th, 1st, 2nd, 4th or 8th sign from your Moon. "
    "Phaladeepika calls four more signs difficult; the score skips them, so "
    "there the tag says neutral, while the card still gives the classical "
    "reading of the place. Rahu and Ketu in the sky do not count in the "
    "score."
)


def stay_of_card(facts: dict, one_card: dict) -> dict | None:
    """Takes a card of the shared section on the slow planets, such as
    "Jupiter in Karka (Cancer)". Gives the first stay of that planet in that
    sign, or None.
    """
    planet, _, sign = one_card["title"].partition(" in ")
    for stay in facts["book"]["slow"].get(planet, []):
        if sign_name(stay["name"]) == sign:
            return stay
    return None


def work_sky_cards(facts: dict, item: dict) -> None:
    """Takes the shared section on Jupiter, Saturn, Rahu and Ketu in the
    sky. On each card, the general reading of the planet's house from the
    lagna (transits.FROM_LAGNA, such as "Questions of belief often feel less
    like duty and more like curiosity") gives way to the work name of that
    house in this book: "Jupiter passes through your 12th house, counted
    from your lagna: distant places and tasks behind the scenes." The
    reading from the Moon (Phaladeepika 26) stays.
    """
    for one_card in item["cards"]:
        stay = stay_of_card(facts, one_card)
        if stay is None:
            continue
        planet = one_card["title"].partition(" in ")[0]
        house = stay["from_lagna"]
        general = pick(FROM_LAGNA[planet][house], TOPIC.keeps)
        paragraphs = []
        for text in one_card["paragraphs"]:
            if text != general:
                paragraphs.append(text)
        paragraphs.append(
            f"{planet} passes through your {ordinal(house)} house, counted "
            f"from your lagna: {work_area(house)}."
        )
        one_card["paragraphs"] = paragraphs


def adjust_shared(facts: dict, shared: dict) -> None:
    """Fits the shared chapters to this book: the tip on the strongest
    stretch, the work and money lines only (without spending), the work
    names of the houses on the cards of the slow planets, and a note that
    the tags of the slow planets follow this book's score.
    """
    everything = []
    for sections in shared.values():
        everything.extend(sections)
    keep_work_lines(everything)
    for item in everything:
        if item["id"] == "when":
            adjust_when(facts, item)
        if item["id"] == "when-sky":
            item["paragraphs"].insert(1, SKY_TAGS_NOTE)
            # Before drop_spending, which may shorten the texts it compares.
            work_sky_cards(facts, item)
        if item["id"] == "year-months":
            fuller_part_lines(facts, item)
    drop_spending(everything)


def build_text(facts: dict) -> dict:
    """Takes the facts. Gives the top box, key points, drawing and sections."""
    best = facts["stretches"]["best"]
    told = {}
    answer = [answer_section(facts), plans_section(facts),
              house_section(facts), dashamsa_section(facts)]
    years = []
    for year in facts["years"]:
        years.append(year_section(facts, year, told))
    years.append(windows_section(facts, told))
    years.append(quiet_section(facts, told))

    shared, drawings = shared_chapters(facts["book"])
    adjust_shared(facts, shared)
    fits, more = fits_chapter(facts)
    drawings += more
    sections = [
        *chapter("Your answer", answer), *shared["foundations"],
        *chapter("Five years, one by one", years), *shared["when"], *fits,
        *shared["planets"], *shared["houses"], *shared["year"],
        *shared["questions"],
        *remedies_chapter("career", facts["book"]),
        *chapter("How we worked this out", [
            sky_section(facts), months_section(facts), method_section(facts),
        ]),
    ]
    note = (
        f"Average {number_text(best['average'])} out of 10, "
        f"{range_words(facts)}"
    )
    age = age_text(facts["book"], best["months"][0]["month"])
    if age:
        note = f"Begins at {age}. {note}"
    return {
        "highlight": {
            "small": "Strongest stretch for work",
            "big": best["dates"],
            "note": note,
        },
        "key_points": key_points(facts),
        "focus": focus_planets(facts),
        "graphic": build_graphic(facts),
        "more_graphics": drawings,
        "sections": sections,
    }


REPORT = ReportType(
    id="career",
    icon="ladder",
    title="Career Report (5 Years)",
    subtitle="Five years in months, the next twelve in detail: when to "
             "push, when to build",
    group="Career & Money",
    promise="Five years of work life, month by month.",
    details="Five years of work: your strongest six months and the next "
            "strongest, your quieter months, your plans dated, all 60 months "
            "in a table, the fields that suit your chart, and the signs of "
            "government service.",
    calculated="the score of each month, the strongest and quietest periods, "
               "the months for a new job, study and a raise, the points for "
               "fields of work, and the planets, houses and dasha periods "
               "behind them",
    calculate=calculate,
    build_text=build_text,
    full_price=WORK_PRICE,
    charts=("d1", "d10"),
    pages=53,  # the median of 9 random charts; the sample has 53
    graphics=13,
    inside=(
        "Your strongest six months and the next strongest, with dates",
        "Your plans dated: a new job, further study, a raise",
        "All 60 months in one table, with a score each",
        "Fields that suit you, government service and your D10 chart",
        "The next 12 months: what to try, what to watch",
    ),
)
