"""Paid report: the Business or Job Report. A job or a business of your own?

1. The lean. Seven rules give points to both sides, for today and for every
   antardasha of the next ten years.
2. The months. Each of the next 60 months gets one score for own business and
   one for a job (topic_timing.py, rules in topics/business.py).
3. The four ways to build: founder, partner, freelancer, side project.
4. What fits: types of partners, kinds of customers and launch months.

The sources are BPHS (Brihat Parashara Hora Shastra) and PD (Phaladeepika):

- the 7th house as trade, BPHS 11.8
- Mercury as the merchant, BPHS 3.21
- Saturn as the servant, BPHS 3.14-15, and the Sun as service under a ruler,
  PD 2.1
- the 11th house as gains, BPHS 22.2
- the 6th house as employment is modern practice, not a verse
- the natural planet of each house for the four ways, PD 15.17
- natural friends for the partner types, BPHS 3.55
- the Sun and Mercury from the Moon for the launch months, PD 26.2

The points are our own weighting. Reading houses as "founder", "partner",
"freelancer" or "side project" is a modern method.
"""

import calendar
import re
from datetime import datetime, timedelta

from .. import sky
from ..chart import Chart
from ..chart_rules import (
    aspects_house, condition, condition_text, link_text, lord_of_house,
    planets_in_house, points_word, same_sign, sign_of_house, sign_of_planet,
    strength_total,
)
from ..constants import PLANET_NAMES, RASHIS, SIGNS
from ..drawing import Scene, point_at
from ..planet_rules import FRIENDS, count_houses, join_words
from ..question_strength import SCORED_PLANETS
from ..spouse_timing import Link, Month, ordinal
from ..topic_timing import (
    MONTHS, WINDOW, ScoredMonth, Timing, find_timing, link_total, one_decimal,
    score_months, topic_links, topic_timing,
)
from .base import (
    MIDDLE_PRICE, ReportType, card, chapter, dates_text, join_reasons,
    local_month, pick_focus, section, start_with_the, with_the,
)
from .book import BAND_LOOKS, FITS, WHEN, capital, shared_chapters, sign_name
from .book_facts import book_facts, month_limits, months_of_period
from .career import FIELDS, score_fields
from .remedies import remedies_chapter
from .scenes import LEFT, ROOM, SHORT_MONTHS, bars_scene
from .support import Again
from .timing_words import (
    HOW_NAMED, NAMES, NEAR_MONTHS, SUPPORTIVE, average_of, band_of,
    highest_average, is_quiet_second, maha_change_lines, maha_change_points,
    number_text, score_words, total_of, window_roles,
)
from .topics.business import (
    BOSS_BY_SIGN, BUSINESS_RULES, CUSTOMERS, JOB_RULES, JOB_WEEK, KEEPS,
    NEWS_TRAVELS, OWN_WEEK, PARTNERS, PATH_LORDS, TASKS, TOPIC, WAYS,
)

BUSINESS_HOUSE = 7
JOB_HOUSE = 6
# The title of the report whose months for work are not the line for a job
# here. A test holds it equal to that report's own title.
CAREER_REPORT = "Career Report (5 Years)"

LORD_POINTS = {"strong": 3, "medium": 1, "weak": 0}
LINK_WITH_TENTH = 3
LINK_WITH_ELEVENTH = 2
MOST_PLANETS_IN_HOUSE = 2
MERCURY_POINTS = {"strong": 4, "medium": 2, "weak": 0}
SUN_SATURN_POINTS = {"strong": 2, "medium": 1, "weak": 0}
MERCURY_AND_TENTH = 2
SUN_SATURN_AND_TENTH = 1
MAHADASHA_POINTS = 2
ANTARDASHA_POINTS = 1

# Added to both sides, so that a few points do not give an extreme percentage.
EVEN_START = 3
# With this many points or fewer on both sides together, the percentage is
# said to rest on little.
FEW_POINTS = 8

BALANCED_FROM = 47
BALANCED_TO = 53
CLEAR_FROM = 63

LOOK_AHEAD = timedelta(days=10 * 365.25)
NEXT_PERIODS = 4  # how many antardashas get a card
# The houses whose days the month cards keep: savings, effort, daily work,
# trade, career and income (keep_business_dates).
DATE_HOUSES = (2, 3, 6, 7, 10, 11)
# A dasha turn that starts later than this is told once in the book only,
# so that one date years ahead does not come back in section after section.
FAR_TURN = timedelta(days=3 * 365.25)
MOST_KEY_POINTS = 6
MOST_FLIPS = 3  # how many changes of the answer are told in words
SOON_MONTHS = 3  # a change this close leads the first key point
# A result owes much to the running dasha (from_dasha) when the birth chart
# alone gives another side and a share at least this many points away.
DASHA_SHARE = 4
MOST_SUBJECTS = 3  # how many planets get a text about their subjects

# The seven rules in words that fit both sides, in the order of side_rows, and
# the most points each can give. They are the same for both sides.
RULES = (
    ("Condition of the 7th or 6th lord", LORD_POINTS["strong"]),
    ("House lord linked with the 10th lord", LINK_WITH_TENTH),
    ("Planets in the house", MOST_PLANETS_IN_HOUSE),
    ("Condition of the key planets", MERCURY_POINTS["strong"]),
    ("Key planets and the 10th house", MERCURY_AND_TENTH),
    ("House lord linked with the 11th lord", LINK_WITH_ELEVENTH),
    ("Running dasha", MAHADASHA_POINTS + ANTARDASHA_POINTS),
)
MOST_POINTS = sum(most for _, most in RULES)  # 19

# --- The four ways to build ---
# The house of each way, the house whose lord its lord is compared with, and
# the natural planet of its house (PD 15.17).
WAY_RULES = {
    "founder": (1, 10, "Sun"),
    "partner": (7, 10, "Venus"),
    "freelancer": (3, 10, "Mars"),
    "side": (6, 7, "Saturn"),
}
WAY_LINK = 3
WAY_PLANET_POINTS = {"strong": 2, "medium": 1, "weak": 0}
WAY_MOST = 10  # 3 for the lord, 3 for the link, 2 for planets, 2 for the planet
WAY_CLEAR_FROM = 7
WAY_FAIR_FROM = 4

# --- Types of partners ---
PARTNER_RULES_SEVENTH = 4
PARTNER_IN_SEVENTH = 3
PARTNER_WITH_LORD = 2
PARTNER_ASPECTS = 1
PARTNER_FRIEND = 1  # a natural friend of the lagna lord, BPHS 3.55
SHOWN_PARTNERS = 3
# The link of a type of partner in words (link_words): from 5 points close,
# from 3 some, below that light.
CLOSE_LINK = 5
SOME_LINK = 3

# --- Launch months ---
# Good places from the birth Moon, PD 26.2.
SUN_HELPS = (3, 6, 10, 11)
MERCURY_HELPS = (2, 4, 6, 8, 10, 11)
LAUNCH_MOST = 12  # 10 for the support of the month, 1 for each of the two
LAUNCH_YEARS = 5
LEAST_DAYS = 3  # shorter stays are not named

# Where the 7th lord sits shows where customers and partners come from.
TRADE_BY_HOUSE = {
    1: "a business in your own name, where customers come for you personally",
    2: "trade linked with family, food, finance or the spoken word",
    3: "sales, media, online work or anything that moves over short distances",
    4: "work from home, or trade in property, vehicles and things for the "
       "house",
    5: "education, entertainment, design or products built on your own ideas",
    6: "a service business that solves everyday problems in a crowded market",
    7: "direct dealing with customers, and partners who share the work",
    8: "research, insurance, second-hand goods or handling other people's "
       "money",
    9: "teaching, travel, publishing or trade with other regions",
    10: "a visible brand, where your public name brings the customers",
    11: "large networks, groups, subscriptions or online communities",
    12: "export, hospitality or customers who live far away",
}

# Where the 6th lord sits shows the kind of employment that works well.
JOB_BY_HOUSE = {
    1: "a role with your own area of responsibility, because you take daily "
       "work personally",
    2: "a role with stable pay and clear growth in income, for example in "
       "finance or food",
    3: "a role with communication, field visits or a small, quick team",
    4: "a role close to home, or in property, vehicles or education",
    5: "a role with training, planning or creative work",
    6: "a well-organised workplace with clear duties, where service is valued",
    7: "a role that deals with clients or represents the company",
    8: "a role in research, audit, insurance or problem solving behind the "
       "scenes",
    9: "a role in teaching, law, travel or an organisation with a purpose",
    10: "a role with public responsibility and a path to management",
    11: "a role in a large company, where networks and targets matter",
    12: "a role in a large institution, in another city or with a team abroad",
}


# --- Calculation -----------------------------------------------------------

def touches_tenth(chart: Chart, planet: str) -> str:
    """Takes a planet. Gives how it touches the 10th house, or ""."""
    if lord_of_house(chart, 10) == planet:
        return f"{planet} rules the 10th house"
    if chart.planets[planet].house == 10:
        return f"{planet} sits in the 10th house"
    if aspects_house(chart, planet, 10):
        return f"{planet} aspects the 10th house"
    return ""


def dasha_points(
    chart: Chart, lords: tuple[str, str] | None, house: int,
    key_planets: tuple[str, ...],
) -> tuple[int, list[str]]:
    """Takes the running lords. Gives the points of one side, with reasons.

    A lord counts if it rules the side's house, sits in it or is one of its
    key planets.
    """
    if lords is None:
        return 0, []
    points = 0
    reasons = []
    key_words = "is a planet of trade"
    if house == JOB_HOUSE:
        key_words = "is a planet of service"
    levels = (
        ("mahadasha", lords[0], MAHADASHA_POINTS),
        ("antardasha", lords[1], ANTARDASHA_POINTS),
    )
    for level, lord, worth in levels:
        if lord == lord_of_house(chart, house):
            why = f"rules the {ordinal(house)} house"
        elif chart.planets[lord].house == house:
            why = f"sits in the {ordinal(house)} house"
        elif lord in key_planets:
            why = key_words
        else:
            continue
        points += worth
        reasons.append(f"{lord} runs the {level} and {why}")
    if len(reasons) == 2 and lords[0] == lords[1]:
        # One planet runs both, so it is named once.
        reasons = [
            f"{lords[0]} runs the mahadasha and the antardasha, and {why}"
        ]
    return points, reasons


def side_rows(
    chart: Chart, lords: tuple[str, str] | None, house: int
) -> list[dict]:
    """Takes 7 for business or 6 for a job. Gives the seven rules as rows."""
    lord = lord_of_house(chart, house)
    place = ordinal(house)
    rows = []

    def add(rule: str, points: int, reasons: list[str], missing: str) -> None:
        """Adds one row. missing is shown when no reason was found."""
        rows.append({
            "rule": rule, "points": points,
            "reason": "; ".join(reasons) or missing,
        })

    level = condition(chart, lord)
    add(f"Condition of the {place} lord", LORD_POINTS[level],
        [f"{lord} is {level}"], "")

    link = link_text(chart, house, 10)
    add(f"{place} lord linked with the 10th lord",
        LINK_WITH_TENTH if link else 0, [link] if link else [], "not linked")

    inside = planets_in_house(chart, house)
    reasons = []
    if inside:
        reasons = [f"{join_words(inside)} in the {place} house"]
    add(f"Planets in the {place} house",
        min(len(inside), MOST_PLANETS_IN_HOUSE), reasons, "no planet")

    if house == BUSINESS_HOUSE:
        key_planets = ("Mercury",)
        level_points = MERCURY_POINTS
        tenth_points = MERCURY_AND_TENTH
    else:
        key_planets = ("Sun", "Saturn")
        level_points = SUN_SATURN_POINTS
        tenth_points = SUN_SATURN_AND_TENTH

    points = 0
    reasons = []
    for planet in key_planets:
        level = condition(chart, planet)
        points += level_points[level]
        reasons.append(f"{planet} is {level}")
    add(f"Condition of {join_words(list(key_planets))}", points, reasons, "")

    points = 0
    reasons = []
    for planet in key_planets:
        touch = touches_tenth(chart, planet)
        if touch:
            points += tenth_points
            reasons.append(touch)
    add(f"{' or '.join(key_planets)} touches the 10th house", points, reasons,
        "no contact")

    link = link_text(chart, house, 11)
    add(f"{place} lord linked with the 11th lord",
        LINK_WITH_ELEVENTH if link else 0, [link] if link else [], "not linked")

    points, reasons = dasha_points(chart, lords, house, key_planets)
    add("Running dasha", points, reasons, "not for this side")
    return rows


def total_points(rows: list[dict]) -> int:
    """Takes the rows of one side. Gives the sum of their points."""
    total = 0
    for row in rows:
        total += row["points"]
    return total


def business_percent(business: int, job: int) -> int:
    """Takes both totals. Gives the share of business, 0 to 100."""
    share = 100 * (business + EVEN_START) / (business + job + 2 * EVEN_START)
    # A half is rounded up, so 62.5 becomes 63. round() would give 62.
    return int(share + 0.5)


def verdict(percent: int) -> dict:
    """Takes the business percentage. Gives the side and how clear it is."""
    if BALANCED_FROM <= percent <= BALANCED_TO:
        return {"side": "balanced", "clear": False}
    if percent > BALANCED_TO:
        return {"side": "business", "clear": percent >= CLEAR_FROM}
    return {"side": "job", "clear": 100 - percent >= CLEAR_FROM}


def result_for(chart: Chart, lords: tuple[str, str] | None) -> dict:
    """Takes the running dasha lords. Gives both sides and the verdict."""
    business_rows = side_rows(chart, lords, BUSINESS_HOUSE)
    job_rows = side_rows(chart, lords, JOB_HOUSE)
    business = total_points(business_rows)
    job = total_points(job_rows)
    percent = business_percent(business, job)
    result = {
        "business_rows": business_rows, "job_rows": job_rows,
        "business": business, "job": job, "percent": percent,
    }
    result.update(verdict(percent))
    return result


def coming_periods(chart: Chart, now: datetime) -> list[dict]:
    """Gives the antardashas of the next ten years, each with its result."""
    periods = []
    for maha in chart.dasha.mahadashas:
        for antar in maha.antardashas:
            if antar.end <= now or antar.start > now + LOOK_AHEAD:
                continue
            result = result_for(chart, (maha.lord, antar.lord))
            first = local_month(chart, max(antar.start, now))
            last = local_month(chart, antar.end)
            periods.append({
                "maha": maha.lord, "antar": antar.lord,
                "start": first, "last": last, "from": str(first),
                "to": str(last),
                "dates": dates_text(first, last), "dasha": antar,
                "percent": result["percent"], "side": result["side"],
                "business": result["business"], "job": result["job"],
                # The seventh rule: what the dasha gives to each side.
                "business_dasha": result["business_rows"][-1]["points"],
                "job_dasha": result["job_rows"][-1]["points"],
            })
    return periods


def next_mahadasha(chart: Chart, now: datetime) -> dict | None:
    """Gives the mahadasha that comes next, with its first month, or None."""
    for maha in chart.dasha.mahadashas:
        if maha.start > now:
            start = local_month(chart, maha.start)
            return {"lord": maha.lord, "start": start, "from": str(start)}
    return None


def next_turn(chart: Chart, planet: str, now: datetime) -> str:
    """Takes a planet. Says when its mahadasha or antardasha runs next.

    Gives words such as "its antardasha runs from May 2027 to March 2029". They
    are "" if the 120 years of the dasha are over before its next turn.
    """
    for maha in chart.dasha.mahadashas:
        if maha.end <= now:
            continue
        if maha.lord == planet and maha.start <= now:
            last = local_month(chart, maha.end)
            return f"its mahadasha runs now, until {last}"
        for antar in maha.antardashas:
            if antar.lord != planet or antar.end <= now:
                continue
            first = local_month(chart, antar.start)
            last = local_month(chart, antar.end)
            if antar.start <= now:
                return f"its antardasha runs now, until {last}"
            return f"its antardasha runs from {dates_text(first, last)}"
    return ""


def next_turn_start(
    chart: Chart, planet: str, now: datetime
) -> datetime | None:
    """Takes a planet. Gives the start of the period that next_turn names
    (now, if it runs already), or None if there is none.
    """
    for maha in chart.dasha.mahadashas:
        if maha.end <= now:
            continue
        if maha.lord == planet and maha.start <= now:
            return now
        for antar in maha.antardashas:
            if antar.lord == planet and antar.end > now:
                return max(antar.start, now)
    return None


# --- Both paths, month by month ---

def joint_window(business: Timing, job: Timing) -> dict:
    """Takes the months of both paths. Gives the six that are best for both.

    These are the six months in a row with the highest sum of both scores, the
    earliest of equal ones.
    """
    best_start = 0
    best_total = -1
    for start in range(len(business.months) - WINDOW + 1):
        total = 0
        for place in range(start, start + WINDOW):
            total += business.months[place].score + job.months[place].score
        total = round(total, 1)
        if total > best_total:
            best_start = start
            best_total = total
    inside = business.months[best_start:best_start + WINDOW]
    return {
        "dates": f"{inside[0].month} to {inside[-1].month}",
        "average": one_decimal(best_total / WINDOW / 2),
    }


def average_score(months: tuple[ScoredMonth, ...]) -> float:
    """Takes some months. Gives their average score with one decimal."""
    total = 0
    for month in months:
        total += month.score
    return one_decimal(total / len(months))


def count_supported(business: Timing, job: Timing) -> dict[str, int]:
    """Takes both paths. Counts the supportive months of one, both or none."""
    counts = {"both": 0, "business": 0, "job": 0, "none": 0}
    for own, employed in zip(business.months, job.months):
        if own.level == "good" and employed.level == "good":
            counts["both"] += 1
        elif own.level == "good":
            counts["business"] += 1
        elif employed.level == "good":
            counts["job"] += 1
        else:
            counts["none"] += 1
    return counts


# --- The four ways to build ---

def way_level(points: int) -> str:
    """Takes the points of a way, 0 to 10. Gives "clear", "fair" or "light"."""
    if points >= WAY_CLEAR_FROM:
        return "clear"
    if points >= WAY_FAIR_FROM:
        return "fair"
    return "light"


def score_way(chart: Chart, way: str) -> dict:
    """Takes "founder", "partner", "freelancer" or "side". Gives its points.

    Every way has the same four rules, so that they can be compared: the
    condition of the lord of its house, a link between that lord and another
    one, the planets in the house, and the condition of its natural planet.
    """
    house, other_house, natural = WAY_RULES[way]
    lord = lord_of_house(chart, house)
    place = ordinal(house)
    rows = []

    level = condition(chart, lord)
    rows.append({
        "points": LORD_POINTS[level], "most": LORD_POINTS["strong"],
        "reason": f"{lord}, lord of the {place} house, is {level}",
    })
    link = link_text(chart, house, other_house)
    rows.append({
        "points": WAY_LINK if link else 0, "most": WAY_LINK,
        "reason": link or f"The lords of the {place} and the "
                          f"{ordinal(other_house)} house are not linked",
    })
    inside = planets_in_house(chart, house)
    reason = f"No planet sits in the {place} house"
    if inside:
        reason = f"In the {place} house: {join_words(inside)}"
    rows.append({
        "points": min(len(inside), MOST_PLANETS_IN_HOUSE),
        "most": MOST_PLANETS_IN_HOUSE, "reason": reason,
    })
    level = condition(chart, natural)
    rows.append({
        "points": WAY_PLANET_POINTS[level], "most": WAY_PLANET_POINTS["strong"],
        "reason": f"{natural}, the natural planet of the {place} house, is "
                  f"{level}",
    })
    points = total_points(rows)
    return {
        "way": way, "house": house, "lord": lord, "natural": natural,
        "lord_house": chart.planets[lord].house, "rows": rows,
        "points": points, "level": way_level(points),
    }


def best_ways(ways: list[dict]) -> list[dict]:
    """Takes the four ways. Gives the one with the most points, or all equal."""
    most = 0
    for way in ways:
        most = max(most, way["points"])
    best = []
    for way in ways:
        if way["points"] == most:
            best.append(way)
    return best


# --- Types of partners ---

def score_partners(chart: Chart) -> list[dict]:
    """Takes a chart. Gives the seven planets as types of partners, best first.

    The points say how closely a planet is linked with the 7th house. With
    equal points, the planet with more points in the strength table is first.
    """
    seventh_lord = lord_of_house(chart, BUSINESS_HOUSE)
    lagna_lord = lord_of_house(chart, 1)
    rows = []
    for name in SCORED_PLANETS:
        points = 0
        reasons = []
        if name == seventh_lord:
            points += PARTNER_RULES_SEVENTH
            reasons.append("rules your 7th house")
        if chart.planets[name].house == BUSINESS_HOUSE:
            points += PARTNER_IN_SEVENTH
            reasons.append("sits in your 7th house")
        elif aspects_house(chart, name, BUSINESS_HOUSE):
            points += PARTNER_ASPECTS
            reasons.append("aspects your 7th house")
        if same_sign(chart, name, seventh_lord):
            points += PARTNER_WITH_LORD
            reasons.append(f"sits with {with_the(seventh_lord)}, your 7th lord")
        if name in FRIENDS[lagna_lord]:
            points += PARTNER_FRIEND
            reasons.append(
                f"is a natural friend of {with_the(lagna_lord)}, your lagna "
                "lord"
            )
        rows.append({
            "planet": name, "points": points, "reasons": reasons,
            "strength": strength_total(chart, name),
        })
    rows.sort(key=lambda row: (row["points"], row["strength"]), reverse=True)
    return rows


def customer_planet(chart: Chart) -> tuple[str, str]:
    """Takes a chart. Gives the planet that colours the 7th house, and why.

    A planet that sits there comes first, then one that aspects the house, then
    the lord. Of several, the one with the most strength points is taken. Rahu
    and Ketu have no such points and only count if they sit there alone.
    """
    inside = []
    aspecting = []
    for name in SCORED_PLANETS:
        if chart.planets[name].house == BUSINESS_HOUSE:
            inside.append(name)
        elif aspects_house(chart, name, BUSINESS_HOUSE):
            aspecting.append(name)
    if inside:
        planet = max(inside, key=lambda name: strength_total(chart, name))
        return planet, "sits in your 7th house"
    for node in ("Rahu", "Ketu"):
        if chart.planets[node].house == BUSINESS_HOUSE:
            return node, "sits in your 7th house"
    if aspecting:
        planet = max(aspecting, key=lambda name: strength_total(chart, name))
        return planet, "aspects your 7th house"
    return lord_of_house(chart, BUSINESS_HOUSE), "rules your 7th house"


# --- Launch months ---

Span = tuple[datetime, datetime]


def helpful_spans(
    chart: Chart, month: Month, planet: str, places: tuple[int, ...]
) -> list[Span]:
    """Takes a month. Gives when a planet is in a good place from the Moon.

    Two good signs in a row are one span.
    """
    start, end = month_limits(chart, month)
    moon = sign_of_planet(chart, "Moon")
    spans = []
    for stay in sky.stays(planet, start, end):
        if count_houses(moon, stay.sign_index) not in places:
            continue
        if spans and spans[-1][1] == stay.start:
            spans[-1] = (spans[-1][0], stay.end)
        else:
            spans.append((stay.start, stay.end))
    return spans


def spans_share(chart: Chart, month: Month, spans: list[Span]) -> float:
    """Takes spans inside a month. Gives their share of it, 0 to 1."""
    start, end = month_limits(chart, month)
    total = timedelta()
    for first, last in spans:
        total += last - first
    return total / (end - start)


def common_spans(first: list[Span], second: list[Span]) -> list[Span]:
    """Takes the spans of two planets. Gives the time they have in common."""
    common = []
    for first_start, first_end in first:
        for second_start, second_end in second:
            start = max(first_start, second_start)
            end = min(first_end, second_end)
            if start < end:
                common.append((start, end))
    return common


def full_days(chart: Chart, span: Span) -> tuple[int, int] | None:
    """Takes a span inside a month. Gives its first and last full day.

    Days are counted at the birth place. Gives None for less than LEAST_DAYS.
    """
    zone = chart.local_time.tzinfo
    start = span[0].astimezone(zone)
    midnight = start.replace(hour=0, minute=0, second=0, microsecond=0)
    if start > midnight:
        midnight += timedelta(days=1)
    end = span[1].astimezone(zone)
    last_midnight = end.replace(hour=0, minute=0, second=0, microsecond=0)
    last_day = last_midnight - timedelta(days=1)
    if (last_midnight - midnight) < timedelta(days=LEAST_DAYS):
        return None
    return midnight.day, last_day.day


def best_days(chart: Chart, sun: list[Span], mercury: list[Span]) -> dict:
    """Takes the good times of both planets. Gives the best days of a month.

    Days that the Sun and Mercury share come first, then those of the Sun, then
    those of Mercury. "days" is None if none of them is long enough.
    """
    choices = (
        ("the Sun and Mercury", common_spans(sun, mercury)),
        ("the Sun", sun), ("Mercury", mercury),
    )
    for who, spans in choices:
        longest = None
        for span in spans:
            if longest is None or span[1] - span[0] > longest[1] - longest[0]:
                longest = span
        if longest is None:
            continue
        days = full_days(chart, longest)
        if days:
            return {"who": who, "days": days}
    return {"who": "", "days": None}


def length_of(month: Month) -> int:
    """Takes a month. Gives the number of its days."""
    return calendar.monthrange(month.year, month.month)[1]


def launch_month(chart: Chart, month: ScoredMonth) -> dict:
    """Takes a month with its support. Gives its points for a launch.

    These are the support for own business, plus the share of the month in
    which the Sun and Mercury are well placed from the Moon, up to 1 for each.
    """
    sun = helpful_spans(chart, month.month, "Sun", SUN_HELPS)
    mercury = helpful_spans(chart, month.month, "Mercury", MERCURY_HELPS)
    sun_share = spans_share(chart, month.month, sun)
    mercury_share = spans_share(chart, month.month, mercury)
    running = chart.dasha.at(month.month.middle)
    antar = ""
    side = ""
    if running:
        antar = running[1].lord
        side = result_for(chart, (running[0].lord, antar))["side"]
    return {
        "month": month.month, "length": length_of(month.month),
        "support": month.score, "level": month.level,
        "sun": round(sun_share * 100), "mercury": round(mercury_share * 100),
        "points": round(month.score + sun_share + mercury_share, 1),
        "antar": antar, "side": side, **best_days(chart, sun, mercury),
    }


def launch_years(chart: Chart, months: list[ScoredMonth]) -> list[dict]:
    """Takes 61 months, this one first. Gives the launch months of five years.

    The first year starts with the next month. "best" is the month with the
    most points, the earliest of equal ones. "equal" are the others.
    """
    years = []
    for number in range(LAUNCH_YEARS):
        inside = []
        for month in months[1 + number * 12:13 + number * 12]:
            inside.append(launch_month(chart, month))
        best = inside[0]
        for month in inside:
            if month["points"] > best["points"]:
                best = month
        equal = []
        for month in inside:
            if month is not best and month["points"] == best["points"]:
                equal.append(month["month"])
        years.append({
            "dates": f"{inside[0]['month']} to {inside[-1]['month']}",
            "months": inside, "best": best, "equal": equal,
        })
    return years


def lean_share(chart: Chart, now: datetime) -> str:
    """Takes a chart and the time. Gives the larger share: "55% business"."""
    running = chart.dasha.at(now)
    lords = (running[0].lord, running[1].lord) if running else None
    percent = result_for(chart, lords)["percent"]
    if percent == 50:
        return "50% each"
    if percent > 50:
        return f"{percent}% business"
    return f"{100 - percent}% job"


def keep_business_dates(book: dict) -> None:
    """Keeps in the twelve month cards only the days that touch a house of
    work and money (DATE_HOUSES), and the short dasha periods.

    The other days are the same in every book, and a bundle buyer reads them
    in the career report already. A month whose days all touch other houses
    keeps its first day, so that no card is left without one.
    """
    for row in book["year"]:
        kept = []
        for item in row["dates"]:
            if item["kind"] == "dasha" or item["house"] in DATE_HOUSES:
                kept.append(item)
        if kept or not row["dates"]:
            row["dates"] = kept
        else:
            row["dates"] = row["dates"][:1]


def plan_note(facts: dict) -> str:
    """Gives the sentence under "Your plan in four steps" for a reader whose
    chart leans to a job, and "" for the others.

    The twelve months count the support for a business of one's own. A
    reader who has just been told "more job than business" would otherwise
    find a plan that seems written for somebody else.
    """
    if facts["side"] != "job":
        return ""
    return (
        "Your result leans towards a job. So read each step for an idea or a "
        "small side project beside it: these months count the support for "
        "something of your own."
    )


def calculate(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the time. Gives all facts of the report."""
    running = chart.dasha.at(now)
    lords = None
    if running:
        lords = (running[0].lord, running[1].lord)
    facts = result_for(chart, lords)
    facts["lords"] = lords
    # The share of business from the six rules that never change.
    facts["birth_percent"] = result_for(chart, None)["percent"]
    facts["periods"] = coming_periods(chart, now)
    facts["fields"] = score_fields(chart)

    # One month more than the windows need, for five full launch years that
    # begin next month.
    # Months are counted at the birth place, as in harmony.py.
    local_now = now.astimezone(chart.local_time.tzinfo)
    own_months = score_months(chart, local_now, BUSINESS_RULES, MONTHS + 1)
    facts["business_timing"] = find_timing(own_months[:MONTHS])
    facts["job_timing"] = find_timing(
        score_months(chart, local_now, JOB_RULES)
    )
    facts["joint"] = joint_window(
        facts["business_timing"], facts["job_timing"]
    )
    facts["launches"] = launch_years(chart, own_months)
    facts["business_links"] = topic_links(chart, BUSINESS_RULES)
    facts["job_links"] = topic_links(chart, JOB_RULES)

    facts["ways"] = []
    for way in WAY_RULES:
        facts["ways"].append(score_way(chart, way))
    facts["partners"] = score_partners(chart)
    facts["customer_planet"] = customer_planet(chart)
    facts["tasks"] = {}
    for planet in SCORED_PLANETS:
        facts["tasks"][planet] = condition(chart, planet)
    facts["next_maha"] = next_mahadasha(chart, now)
    facts["turns"] = {}
    facts["far_turns"] = set()
    for planet in PLANET_NAMES:
        facts["turns"][planet] = next_turn(chart, planet, now)
        start = next_turn_start(chart, planet, now)
        if start is None or start - now > FAR_TURN:
            facts["far_turns"].add(planet)
    facts["book"] = book_facts(
        chart, now, TOPIC, facts["business_timing"], facts["business_links"],
        again=Again(
            lambda other: topic_timing(other, now, BUSINESS_RULES),
            "Your lean", lambda other: lean_share(other, now),
        ),
    )
    keep_business_dates(facts["book"])
    facts["book"]["plan_note"] = plan_note(facts)

    facts["houses"] = {}
    for house in (JOB_HOUSE, BUSINESS_HOUSE, 10, 11, 3, 1):
        lord = lord_of_house(chart, house)
        facts["houses"][house] = {
            "sign": sign_of_house(chart, house),
            "lord": lord,
            "lord_house": chart.planets[lord].house,
            "lord_sign": SIGNS[sign_of_planet(chart, lord)],
            "level": condition(chart, lord),
            "text": condition_text(chart, lord),
            "inside": planets_in_house(chart, house),
        }
    facts["key_planets"] = {}
    for planet in ("Mercury", "Sun", "Saturn"):
        facts["key_planets"][planet] = {
            "house": chart.planets[planet].house,
            "sign": SIGNS[sign_of_planet(chart, planet)],
            "level": condition(chart, planet),
            "text": condition_text(chart, planet),
        }
    return facts


# --- Text ------------------------------------------------------------------

SIDE_NAMES = {"business": "business", "job": "a job", "balanced": "balanced"}
TURN_WORDS = {
    "business": "turns to business", "job": "turns to a job",
    "balanced": "becomes balanced",
}

# What the condition of a key planet may mean. The three conditions are
# explained once, in the section about business.
MERCURY_MEANING = {
    "strong": "Bargaining, explaining and adjusting to customers may come "
              "easily to you.",
    "medium": "Selling and negotiating may go best when you prepare, and "
              "practice can help a lot.",
    "weak": "Accounts, contracts and follow-up may feel easier with a good "
            "system, or with a partner who enjoys them.",
}
SUN_MEANING = {
    "strong": "It is strong here, so you may be trusted with authority.",
    "medium": "It is medium here, so respect may grow as you take on "
              "responsibility.",
    "weak": "It is weak here, so the right manager may matter more to you than "
            "a big title.",
}
SATURN_MEANING = {
    "strong": "Yours is strong, which favours long effort, clear rules and "
              "seniority.",
    "medium": "Yours is medium, so routine may suit you well when the goal is "
              "clear.",
    "weak": "Yours is weak, so variety may suit you better than a strict "
            "routine.",
}
# What the question of the report, business or job, means for each result.
TITLE_MEANING = {
    "business": "So the question of this report has an answer for you: more "
                "business than job. In a business you make something of your "
                "own. In a job you grow inside an organisation, with people "
                "above and below.",
    "job": "So the question of this report has an answer for you: more job "
           "than business. In a job you grow inside an organisation that "
           "already stands, with people above and below. In a business you "
           "make something of your own.",
    "balanced": "So the answer to the question of this report is a form more "
                "than a side: a job with something of your own beside it. In a "
                "job you grow inside an organisation, in a business you make "
                "something of your own, and your chart has room for both.",
}
# The same for a balanced result whose side project is a light fit.
SERIAL_MEANING = (
    "So the answer to the question of this report is an order more than a "
    "side: a job and something of your own, one after the other. In a job you "
    "grow inside an organisation, in a business you make something of your "
    "own. Your chart has room for both, though less easily at the same time."
)
# The form that answers a balanced result. When the side project itself has
# fewer than WAY_FAIR_FROM points, the answer is one path at a time instead,
# so that the answer and the page of the side project agree.
BALANCED_FORM = "a side project next to a job"
SERIAL_FORM = "one path at a time"
ANSWER_HELPS = {
    "business": "List the last five things that people paid you for or thanked "
                "you for. They show what you could offer.",
    "job": "Note for one week which tasks at work make you forget the clock. "
           "They show where you could grow.",
    "balanced": "Describe one good week in a job and one good week on your "
                "own, hour by hour, and compare the two pages.",
}
BUSINESS_HELPS = {
    "strong": "Write your offer yourself, in your own words, and read it aloud "
              "once.",
    "medium": "Practise one sales talk with a friend before the real one.",
    "weak": "Let a second person read offers and sums before they go out.",
}
JOB_HELPS = {
    "strong": "Bring one example of a long task you finished to your next "
              "review or interview.",
    "medium": "Agree with your manager on one clear goal for each quarter.",
    "weak": "In a job advertisement, look for the line that speaks of changing "
            "tasks.",
}
# What the lord of the 10th house says about leading others.
BOSS_MEANING = {
    "strong": "It is strong, so authority may come to you early, and people "
              "may accept it.",
    "medium": "It is medium, so authority may grow with each team you lead.",
    "weak": "It is weak, so you may lead better through skill than through "
            "rank.",
}
# The same for the lord of the 11th house, the house of gains.
INCOME_MEANING = {
    "strong": "It is strong, so your income may respond well to the work you "
              "put in.",
    "medium": "It is medium, so your income may grow at an even pace with your "
              "work.",
    "weak": "It is weak, so your income may build up slowly, in small steps.",
}

# Examples of the subjects in FIELDS: first as a business, then as a job.
SUBJECT_EXAMPLES = {
    "Sun": ("an agency that helps people with permits and public offices",
            "a government post or the administration of a large institution"),
    "Moon": ("a food brand, a cafe, a farm product or a textile shop",
             "a food or textile company, or a team that cares for people"),
    "Mars": ("an engineering workshop, a property firm or a trade in metals",
             "an engineering team, the defence services or a land department"),
    "Mercury": ("a software product, an accounting office or a writing service",
                "a software team, an accounts department or a newsroom"),
    "Jupiter": ("a coaching centre, a law practice or an advisory firm",
                "a school, a legal team or a finance company"),
    "Venus": ("a design studio, a fashion label or a vehicle showroom",
              "a design team, a fashion house or a car maker"),
    "Saturn": ("a construction firm, a small factory or a service that runs "
               "operations for others",
               "a building company, a plant or an operations team"),
}

# Ideas that fit each result. They are not instructions: the terms say that a
# reading is no career or money advice.
IDEAS = {
    "business": [
        "Many businesses begin with one paying customer, not with an office. A "
        "small version of an idea soon shows what people ask for, and what "
        "they do not need.",
        "This side tends to grow through clear agreements. Writing them down, "
        "also with friends and family, keeps both the work and the friendship "
        "simple.",
        "This result is no reason to leave a job. A business can begin beside "
        "one, and its first real customers can tell you more than any chart.",
    ],
    "job": [
        "A workplace with a clear path upwards and people you can learn from "
        "fits this result well. In an interview, it can help to ask how others "
        "have grown there.",
        "A yearly list of what you have finished, and what it was worth to the "
        "company, can help when you ask for a raise or a new role.",
        "This result is no reason to close a business that works, or to drop "
        "an idea you care about. A small side project can teach a lot next to "
        "a job.",
    ],
    "balanced": [
        "There is no need to choose one for life. A steady job with a small "
        "business beside it fits this result, and so does one after the other.",
        "Freelance work, a partnership with fixed duties, or a role where you "
        "run your own unit can give you both freedom and structure.",
        "Practical things can decide here, such as your experience, your "
        "family duties, and whether someone would already pay for your work. "
        "Where the chart is even, these count for more.",
    ],
    # A balanced result whose side project is a light fit (SERIAL_FORM).
    "serial": [
        "There is no need to choose one for life. One path after the other "
        "fits this result better than both at once, because a side project "
        "has few signs in your chart.",
        "Freelance work, a partnership with fixed duties, or a role where you "
        "run your own unit can give you both freedom and structure.",
        "Practical things can decide here, such as your experience, your "
        "family duties, and whether someone would already pay for your work. "
        "Where the chart is even, these count for more.",
    ],
}

NOT_ADVICE = (
    "A chart does not know your skills, your savings or the market. So this is "
    "not career or money advice, and the choice stays with you."
)


def add_the(text: str) -> str:
    """Takes a reason from the table. Gives it with "the Sun" and "the Moon"."""
    # A "The" or "the" that is there already stays as it is.
    return re.sub(r"(?<![Tt]he )\b(Sun|Moon)\b", r"the \1", text)


def without_repeats(lines: list[str]) -> list[str]:
    """Takes fact lines. Gives each of them once, in the same order."""
    return list(dict.fromkeys(lines))


def leading_side(facts: dict) -> tuple[str, int, str]:
    """Gives the side that is ahead, its share, and the other side."""
    if facts["side"] == "job":
        return "a job", 100 - facts["percent"], "business"
    return "business", facts["percent"], "a job"


def times_text(count: int) -> str:
    """Takes a number. Gives "once" or "3 times"."""
    if count == 1:
        return "once"
    return f"{count} times"


# --- The direction of a balanced result ------------------------------------
# A balanced result still has a direction: the side above 50%. At exactly 50%
# the birth chart alone decides, then the next period. These tie-breakers use
# figures that the report already shows, and no new rule.

def side_project(facts: dict) -> dict:
    """Gives the scored form "side project" from the four ways to build."""
    for way in facts["ways"]:
        if way["way"] == "side":
            return way
    raise ValueError("The four ways always hold the side project.")


def answer_kind(facts: dict) -> str:
    """Gives "business", "job", "balanced" or "serial".

    "balanced" is a balanced result answered with a side project. "serial" is
    a balanced result whose side project has fewer than WAY_FAIR_FROM points:
    its answer is one path at a time, so that it agrees with the page of the
    side project. The points and the percentage stay the same.
    """
    if facts["side"] != "balanced":
        return facts["side"]
    # Facts without the four forms (as in some tests) keep the side project.
    if "ways" in facts and side_project(facts)["points"] < WAY_FAIR_FROM:
        return "serial"
    return "balanced"


def answer_form(facts: dict) -> str:
    """Gives the form that answers a balanced result: a side project, or one
    path at a time.
    """
    if answer_kind(facts) == "serial":
        return SERIAL_FORM
    return BALANCED_FORM


def light_side_text(facts: dict) -> str:
    """Gives "a side project is a light fit for you (2 of 10)"."""
    return (
        f"a side project is a light fit for you "
        f"({side_project(facts)['points']} of {WAY_MOST})"
    )


def serial_dates(facts: dict) -> str:
    """For one path at a time: says when each path is strongest, as a
    sentence.
    """
    business = facts["business_timing"].best.dates
    job = facts["job_timing"].best.dates
    if business == job:
        return (
            f"Both of your lines are strongest from {business}, so that is "
            "the time in which a move from one path to the other is easiest."
        )
    return (
        f"Your line for own business is strongest from {business}, and your "
        f"line for a job from {job}. A move to a path is easiest in its own "
        "strongest stretch."
    )


def direction_of(percent: int) -> str:
    """Takes a share of business. Gives "business", "job" or "even"."""
    if percent > 50:
        return "business"
    if percent < 50:
        return "job"
    return "even"


def next_period(facts: dict) -> dict | None:
    """Gives the antardasha after the running one, or None."""
    if len(facts["periods"]) < 2:
        return None
    return facts["periods"][1]


def tilt(facts: dict) -> dict:
    """Gives the direction of the answer and what decided it.

    "side" is "business", "job" or "even". "by" is "today" when today's
    share decides, "birth chart" or "next period" when that figure breaks a
    tie of exactly 50%, and "" when all three are even.
    """
    side = direction_of(facts["percent"])
    if side != "even":
        return {"side": side, "by": "today"}
    side = direction_of(facts["birth_percent"])
    if side != "even":
        return {"side": side, "by": "birth chart"}
    following = next_period(facts)
    if following and direction_of(following["percent"]) != "even":
        return {"side": direction_of(following["percent"]),
                "by": "next period"}
    return {"side": "even", "by": ""}


def shares_text(facts: dict, side: str) -> str:
    """Takes a side. Gives today's shares with that side first: "52% to
    48%".
    """
    business = facts["percent"]
    if side == "job":
        return f"{100 - business}% to {business}%"
    return f"{business}% to {100 - business}%"


def hair_text(facts: dict) -> str:
    """Gives the first words of a balanced answer: "Business by a hair:
    52% to 48%", or at exactly 50% "Exactly even at 50% to 50%, tipped to
    business by your birth chart".
    """
    side = tilt(facts)
    if facts["percent"] == 50:
        text = f"Exactly even at {shares_text(facts, 'business')}"
        if side["side"] == "even":
            return text
        return (
            f"{text}, tipped to {SIDE_NAMES[side['side']]} by your "
            f"{side['by']}"
        )
    name = capital(SIDE_NAMES[side["side"]])
    return f"{name} by a hair: {shares_text(facts, side['side'])}"


def lean_words(percent: int) -> str:
    """Takes a share of business. Gives which way it points, in words."""
    side = direction_of(percent)
    if side == "even":
        return "exactly even"
    return f"which points towards {SIDE_NAMES[side]}"


def tie_breakers_text(facts: dict) -> str:
    """Gives the two figures that break a balanced result: the birth chart
    alone and the next period.
    """
    birth = facts["birth_percent"]
    text = (
        f"Two more figures show the direction. Your birth chart alone gives "
        f"business {birth}%, {lean_words(birth)}."
    )
    if birth == 50:
        text = (
            "Two more figures show the direction. Your birth chart alone "
            "gives business exactly 50%."
        )
    following = next_period(facts)
    if following:
        text += (
            f" The next period, the {following['antar']} antardasha from "
            f"{following['from']}, gives business {following['percent']}%, "
            f"{lean_words(following['percent'])}."
        )
    return text


def nature_line(facts: dict) -> str:
    """Gives the line under the gauge: the birth chart alone, and today
    until the running antardasha ends. The shares are those of the side
    that leads today, or of business when the result is even.
    """
    side = tilt(facts)["side"]
    if side == "even":
        side = "business"
    name = side
    birth = facts["birth_percent"]
    today = facts["percent"]
    if side == "job":
        birth = 100 - birth
        today = 100 - today
    right_now = "Right now"
    if facts["periods"]:
        right_now = f"Right now (until {facts['periods'][0]['to']})"
    if birth == today:
        return (
            f"Your nature (birth chart): {birth}% {name}. {right_now}: the "
            "same, because the running dasha does not move it."
        )
    return (
        f"Your nature (birth chart): {birth}% {name}. {right_now}: {today}% "
        f"{name}."
    )


def months_until(facts: dict, period: dict) -> int:
    """Takes a coming period. Gives the months from today to its start."""
    return period["start"] - facts["book"]["today"]


def near_flip(facts: dict, within: int = NEAR_MONTHS) -> dict | None:
    """Gives the first change of the answer if it starts within so many
    months, or None.
    """
    flips = find_flips(facts)
    if flips and months_until(facts, flips[0]) <= within:
        return flips[0]
    return None


def from_dasha(facts: dict) -> bool:
    """True if the birth chart alone gives another result (business, job or
    balanced) than today, and the running dasha moves the share by at least
    DASHA_SHARE points: then the dasha makes the difference.
    """
    birth = facts["birth_percent"]
    if verdict(birth)["side"] == facts["side"]:
        return False
    return abs(facts["percent"] - birth) >= DASHA_SHARE


def ground_line(facts: dict) -> str:
    """Says whether the percentage rests on many points or on few, and
    whether it rests on the running dasha: when the birth chart alone gives
    another result, or the answer changes within NEAR_MONTHS.
    """
    total = facts["business"] + facts["job"]
    birth = facts["birth_percent"]
    flip = near_flip(facts)
    turn = ""
    if flip:
        turn = f"from {flip['from']} the answer {TURN_WORDS[flip['side']]}"
    if total <= FEW_POINTS:
        text = (
            f"Both sides together have only {points_word(total)}, so the "
            "percentage rests on little."
        )
        if from_dasha(facts):
            text += f" Your birth chart alone gives business {birth}%."
        if turn:
            text += f" And {turn}."
        return text
    if from_dasha(facts):
        text = (
            f"Both sides together have {total} points, but today's result "
            "owes much to the period you are in now: your birth chart alone "
            f"gives business {birth}%"
        )
        if turn:
            text += f", and {turn}"
        return f"{text}."
    if turn:
        return (
            f"With {total} points on the two sides together, this result has "
            f"a broad base, but it belongs to the period you are in now: "
            f"{turn}."
        )
    return (
        f"With {total} points on the two sides together, this result rests "
        "on solid ground."
    )


# --- The answer and the two sides ------------------------------------------

def answer_dates(facts: dict) -> list[str]:
    """Says how long today's answer lasts, and when it first changes."""
    periods = facts["periods"]
    if not periods:
        best = facts["business_timing"].best.dates
        return [f"Your strongest stretch for own business: {best}."]
    running = periods[0]
    lines = [
        f"Today's answer belongs to the {running['antar']} antardasha, which "
        f"runs until {running['to']}.",
    ]
    flips = find_flips(facts)
    if flips:
        lines.append(
            f"The side changes for the first time in {flips[0]['from']}."
        )
    else:
        lines.append(f"No change of side up to {periods[-1]['to']}.")
    return lines


def answer_section(facts: dict) -> dict:
    """Gives the first section: which side the chart leans to, and why."""
    percent = facts["percent"]
    kind = answer_kind(facts)
    if kind == "serial":
        opening = (
            f"{hair_text(facts)}. Too close to call a lean, and "
            f"{light_side_text(facts)}, so your answer is {SERIAL_FORM}: a "
            "job and a business of your own one after the other, starting "
            "with the path you are on now."
        )
        meaning = "both paths may come about equally easily to you."
    elif kind == "balanced":
        opening = (
            f"{hair_text(facts)}. Too close to call a lean, so your answer is "
            f"the form: {BALANCED_FORM}. The months that suit such a mix best "
            f"are {facts['joint']['dates']}, when your two monthly lines "
            "together stand highest."
        )
        meaning = "both paths may come about equally easily to you."
    else:
        side, share, other = leading_side(facts)
        word = "leans towards"
        strength = (
            "This is a lean, not a wide gap, so the other path stays open to "
            "you."
        )
        if facts["clear"]:
            word = "clearly favours"
            strength = "The gap between the two sides is wide."
        opening = (
            f"Your chart {word} {side}, with {share}% against {100 - share}% "
            f"for {other}. {strength}"
        )
        meaning = (
            f"with {side}, effort may flow more easily for you than with "
            f"{other}."
        )
    proof = []
    for name, house in (("business", BUSINESS_HOUSE), ("a job", JOB_HOUSE)):
        sign = main_sign(facts, house)
        if sign:
            proof.append(f"A sign for {name}: {sign}")
    opening = [opening]
    title_meaning = TITLE_MEANING[facts["side"]]
    if kind == "serial":
        title_meaning = SERIAL_MEANING
        opening.append(serial_dates(facts))
    if facts["side"] == "balanced":
        opening.append(tie_breakers_text(facts))
    return section(
        "answer", "What your chart leans towards",
        [
            *opening,
            title_meaning,
            "Here is how to read the percentage. 50% is exactly even, "
            f"and {BALANCED_FROM}% to {BALANCED_TO}% counts as balanced. If "
            f"one side has {BALANCED_TO + 1}% to {CLEAR_FROM - 1}%, that is a "
            f"lean. {CLEAR_FROM}% or more is a clear result. The number only "
            "compares the two sides of your chart. It does not say how "
            "successful you may be in either.",
            "The percentage comes from points. Seven rules are checked for "
            f"each side, and they can give each side up to {MOST_POINTS} "
            f"points. In your chart, business has {facts['business']} and a "
            f"job has {facts['job']}. The next section gives the biggest "
            "reasons in plain words, and the table after it shows all seven "
            "rules.",
            ground_line(facts),
            f"This describes a tendency: {meaning} {NOT_ADVICE}",
        ],
        proof,
        keep=[f"{percent}%", f"{100 - percent}%"],
        found=[
            f"Business has {facts['business']} of {MOST_POINTS} points in your "
            f"chart, and a job has {facts['job']} of {MOST_POINTS}.",
        ],
        when=answer_dates(facts) + maha_change_lines(facts["book"]),
        helps=[ANSWER_HELPS[facts["side"]]],
    )


def gains_text(rows: list[dict], house: int) -> str:
    """Takes the rows of one side. Gives the rules that bring the most points.

    Rules with the same points are named together.
    """
    side_name = "Business"
    key_planets = "Mercury"
    contact = "Mercury"
    if house == JOB_HOUSE:
        side_name = "A job"
        key_planets = "the Sun and Saturn"
        contact = "the Sun or Saturn"
    place = ordinal(house)
    # The seven rules in the order of side_rows.
    names = (
        f"the condition of your {place} lord",
        f"the link between your {place} and 10th lords",
        f"what sits in your {place} house",
        f"the condition of {key_planets}",
        f"the contact of {contact} with your 10th house",
        f"the link between your {place} and 11th lords",
        "the dasha that runs now",
    )
    most = 0
    count = 0
    for row in rows:
        most = max(most, row["points"])
        if row["points"]:
            count += 1
    if count == 0:
        return (
            f"{side_name} gets no point from the seven rules, so this side has "
            "little support in your chart."
        )
    best = []
    for name, row in zip(names, rows):
        if row["points"] == most:
            best.append(name)
    return (
        f"{side_name} gets points from {count} of the 7 rules. The most it "
        f"gets from any one rule is {points_word(most)}: {'; '.join(best)}."
    )


def lord_sentence(house: dict) -> str:
    """Takes a house from the facts. Gives the start of what its lord says."""
    return (
        f"{start_with_the(house['lord'])} sits in your "
        f"{ordinal(house['lord_house'])} house, which points to"
    )


def place_fact(planet: str, sign: str, house: int) -> str:
    """Takes a planet, its sign and its house. Gives a line for the facts."""
    return f"{planet} is in {sign}, your {ordinal(house)} house"


def turn_told(facts: dict, planet: str) -> bool:
    """True if the far turn of a planet was told already in this book.

    A turn that starts more than FAR_TURN ahead (facts["far_turns"]) is
    told once only; the first call marks it in facts["told_turns"], which
    build_text empties before the sections are made.
    """
    if planet not in facts.get("far_turns", set()):
        return False
    told = facts.setdefault("told_turns", set())
    if planet in told:
        return True
    told.add(planet)
    return False


def turn_line(facts: dict, planet: str, name: str) -> list[str]:
    """Takes a planet and what it stands for. Says when its next dasha runs,
    as a list of one line. A far turn told before gives an empty list, so
    that one date far ahead is not repeated through the book.
    """
    if turn_told(facts, planet):
        return []
    turn = facts["turns"][planet]
    if not turn:
        return [
            f"{name} is read from {with_the(planet)}, whose next period lies "
            "beyond the dates of this report."
        ]
    return [f"{name} is read from {with_the(planet)}: {turn}."]


def business_section(facts: dict) -> dict:
    """Gives the section about the business side."""
    house = facts["houses"][BUSINESS_HOUSE]
    mercury = facts["key_planets"]["Mercury"]
    return section(
        "business",
        f"The business side: {facts['business']} of {MOST_POINTS} points",
        [
            "The 7th house stands for trade, partners and everyone you make a "
            f"deal with. Yours is in {RASHIS[house['sign']]} "
            f"({SIGNS[house['sign']]}). Its lord, the planet that rules this "
            f"sign, is {with_the(house['lord'])}. {lord_sentence(house)} "
            f"{TRADE_BY_HOUSE[house['lord_house']]}.",
            "The condition of a planet can be strong, medium or weak. It comes "
            "from the free table \"Which is my strongest planet?\": 6 points "
            "or more is strong, 1 to 5 is medium, and less is weak. Those "
            "points are separate from the points of the two sides. Weak does "
            "not mean bad. It only means less support for this question.",
            f"Mercury is the planet of trade. It is {mercury['level']} in your "
            f"chart. {MERCURY_MEANING[mercury['level']]}",
            gains_text(facts["business_rows"], BUSINESS_HOUSE),
        ],
        without_repeats([
            place_fact(house["lord"], house["lord_sign"], house["lord_house"]),
            house["text"],
            place_fact("Mercury", mercury["sign"], mercury["house"]),
            mercury["text"],
        ]),
        found=[
            f"Your house of trade is {sign_name(SIGNS[house['sign']])}, and "
            f"{with_the(house['lord'])} is the planet in charge of it.",
        ],
        when=turn_line(facts, house["lord"], "Trade"),
        helps=[BUSINESS_HELPS[mercury["level"]]],
    )


def job_section(facts: dict) -> dict:
    """Gives the section about the job side."""
    house = facts["houses"][JOB_HOUSE]
    sun = facts["key_planets"]["Sun"]
    saturn = facts["key_planets"]["Saturn"]
    return section(
        "job", f"The job side: {facts['job']} of {MOST_POINTS} points",
        [
            "The 6th house stands for daily duty and service. Reading it as "
            "employment is modern practice. Yours is in "
            f"{RASHIS[house['sign']]} ({SIGNS[house['sign']]}), and its lord "
            f"is {with_the(house['lord'])}. {lord_sentence(house)} "
            f"{JOB_BY_HOUSE[house['lord_house']]}.",
            "The Sun stands for service under a leader or a government. "
            f"{SUN_MEANING[sun['level']]}",
            "Saturn is the planet of steady service. "
            f"{SATURN_MEANING[saturn['level']]}",
            gains_text(facts["job_rows"], JOB_HOUSE),
        ],
        without_repeats([
            place_fact(house["lord"], house["lord_sign"], house["lord_house"]),
            house["text"],
            place_fact("Sun", sun["sign"], sun["house"]), sun["text"],
            place_fact("Saturn", saturn["sign"], saturn["house"]),
            saturn["text"],
        ]),
        found=[
            f"Your house of daily work is {sign_name(SIGNS[house['sign']])}, "
            f"and {with_the(house['lord'])} looks after it.",
        ],
        when=turn_line(facts, house["lord"], "Daily work"),
        helps=[JOB_HELPS[saturn["level"]]],
    )


def widest_rule(facts: dict) -> str:
    """Names the rule in which the two sides differ most."""
    widest = 0
    names = []
    for number, name in enumerate(SHORT_RULES):
        gap = abs(
            facts["business_rows"][number]["points"]
            - facts["job_rows"][number]["points"]
        )
        if gap > widest:
            widest = gap
            names = []
        if gap == widest:
            names.append(name)
    if widest == 0:
        return "Both sides have the same points in every single rule."
    if len(names) == 1:
        return (
            f"The two sides differ most in one rule, \"{names[0]}\", by "
            f"{points_word(widest)}."
        )
    return (
        f"The widest gap between the two sides is {points_word(widest)}. It "
        f"appears in {len(names)} of the 7 rules."
    )


def scores_section(facts: dict) -> dict:
    """Gives the table with both scores, rule by rule."""
    rows = []
    for number, (name, most) in enumerate(RULES):
        business = facts["business_rows"][number]
        job = facts["job_rows"][number]
        # Job first and business second, as in the drawing and the gauge.
        rows.append([
            f"{name} (up to {most})",
            f"{points_word(job['points'])}: {job['reason']}",
            f"{points_word(business['points'])}: {business['reason']}",
        ])
    rows.append([
        f"Total (up to {MOST_POINTS})", points_word(facts["job"]),
        points_word(facts["business"]),
    ])
    both = facts["business"] + facts["job"]
    return section(
        "scores", "Both scores, rule by rule",
        [
            "Each rule checks the same idea for both sides. Business uses the "
            "7th house and Mercury. A job uses the 6th house, the Sun and "
            "Saturn.",
            "Two house lords are linked when they share a sign, sit in each "
            "other's signs or aspect each other. They are also linked when the "
            "lord of one of the two houses sits in the other house, or when "
            "one planet rules both. To aspect a house means to look at it from "
            "a fixed distance.",
            "A dasha is a planet's turn to set the tone of a time. A mahadasha "
            "lasts 6 to 20 years. Inside it, shorter periods follow each "
            "other, the antardashas.",
            f"The share of business is {facts['business']} + {EVEN_START} "
            f"points, divided by {both} + {2 * EVEN_START}, which gives "
            f"{facts['percent']}%. The last part of this report says why "
            f"{EVEN_START} and {2 * EVEN_START} are added.",
        ],
        table={"head": ["Rule", "Job", "Business"], "rows": rows},
        rewrite=False, found=[widest_rule(facts)],
    )


# --- The biggest reasons, in plain words ------------------------------------

MOST_REASONS = 3
ORDER_WORDS = ("First", "Second", "Third")
# The name of each side's main house, for the plain words.
HOUSE_WORDS = {"business": "house of trade", "job": "house of daily work"}


def rule_gap(facts: dict, number: int) -> int:
    """Takes the number of a rule. Gives business points minus job points."""
    return (
        facts["business_rows"][number]["points"]
        - facts["job_rows"][number]["points"]
    )


def biggest_reasons(facts: dict) -> list[tuple[int, str]]:
    """Gives up to three rules that tip the result most, as (number, side).

    For a result with a direction, these are the rules in which that side
    gets more points than the other, the widest gap first and, at equal
    gaps, in the order of the table. When the result is even in every way,
    the rules with the widest gaps on either side are taken.
    """
    side = tilt(facts)["side"]
    found = []
    for number in range(len(RULES)):
        gap = rule_gap(facts, number)
        if side == "job":
            gap = -gap
        elif side == "even":
            gap = abs(gap)
        if gap > 0:
            found.append((-gap, number))
    found.sort()
    reasons = []
    for _, number in found[:MOST_REASONS]:
        winner = "business" if rule_gap(facts, number) > 0 else "job"
        reasons.append((number, winner))
    return reasons


def plain_reason(facts: dict, number: int, side: str) -> str:
    """Takes a rule and the side it favours. Says in plain words what it
    means for that side.
    """
    row = facts[f"{side}_rows"][number]
    reason = add_the(row["reason"])
    # The same reason inside brackets, in the middle of a sentence.
    inner = reason
    if inner.startswith("The "):
        inner = "the " + inner[4:]
    house = HOUSE_WORDS[side]
    if number == 0:
        trade = facts["houses"][BUSINESS_HOUSE]
        work = facts["houses"][JOB_HOUSE]
        return (
            f"{start_with_the(trade['lord'])}, which rules your house of "
            f"trade, is {trade['level']}, and {with_the(work['lord'])}, which "
            f"rules your house of daily work, is {work['level']}. The planet "
            "in better condition tends to make its own path feel easier."
        )
    if number == 1:
        what = "your own dealings"
        if side == "job":
            what = "employment"
        return (
            f"Your {house} is tied to your 10th house of career ({inner}), so "
            f"{what} and your working life tend to pull the same way."
        )
    if number == 2:
        main = BUSINESS_HOUSE if side == "business" else JOB_HOUSE
        inside = []
        for planet in facts["houses"][main]["inside"]:
            inside.append(with_the(planet))
        verb = "sits" if len(inside) == 1 else "sit"
        return (
            f"{capital(join_words(inside))} {verb} in your {house}. Planets "
            "there make this side a busy, present part of your life."
        )
    if number == 3:
        if side == "business":
            return (
                f"Mercury, the planet of trade, is "
                f"{facts['key_planets']['Mercury']['level']}. It stands for "
                "bargaining, accounts and quick replies."
            )
        return (
            f"The Sun is {facts['key_planets']['Sun']['level']} and Saturn "
            f"{facts['key_planets']['Saturn']['level']}. They stand for work "
            "under a leader and for steady duty."
        )
    if number == 4:
        what = "trading skills"
        if side == "job":
            what = "service and seniority"
        return f"{capital(reason)}, so {what} tend to show in your career."
    if number == 5:
        what = "deals tend to turn into income"
        if side == "job":
            what = "a salary tends to be the way income comes"
        return (
            f"Your {house} is tied to your 11th house of gains ({inner}), so "
            f"{what}."
        )
    return (
        f"{capital(reason)}. This part belongs to the present years: it "
        "changes with the dasha, while the other six rules stay for life."
    )


def other_side_text(facts: dict) -> str:
    """Names the rule that speaks most for the other side, or gives ""."""
    side = tilt(facts)["side"]
    if side == "even":
        return ""
    other = "job" if side == "business" else "business"
    best = None
    best_gap = 0
    for number in range(len(RULES)):
        gap = rule_gap(facts, number)
        if other == "job":
            gap = -gap
        if gap > best_gap:
            best, best_gap = number, gap
    if best is None:
        return (
            f"No rule gives {SIDE_NAMES[other]} more points than "
            f"{SIDE_NAMES[side]}."
        )
    return (
        f"What speaks most for {SIDE_NAMES[other]}: \"{SHORT_RULES[best]}\", "
        f"by {points_word(best_gap)}."
    )


def reasons_section(facts: dict) -> dict:
    """Gives the biggest reasons for the result, each with plain words."""
    reasons = biggest_reasons(facts)
    side = tilt(facts)["side"]
    if not reasons:
        return section(
            "reasons", "The reasons, in plain words",
            [
                "Both sides have the same points in every rule, so no single "
                "reason tips your result. Your answer rests on the form that "
                "keeps both: a side project next to a job.",
            ],
            rewrite=False,
        )
    count = len(reasons)
    heading = "The biggest reason"
    if count > 1:
        heading = f"The {COUNT_NAMES[count]} biggest reasons"
    toward = "to one side or the other"
    if side != "even":
        toward = f"towards {SIDE_NAMES[side]}"
    paragraphs = [
        f"These are the rules that tip your result {toward} most, in plain "
        "words. The table after this section shows all seven.",
    ]
    proof = []
    for place, (number, winner) in enumerate(reasons):
        business = facts["business_rows"][number]["points"]
        job = facts["job_rows"][number]["points"]
        paragraphs.append(
            f"{ORDER_WORDS[place]}, \"{SHORT_RULES[number]}\": "
            f"{points_word(job)} for a job, {points_word(business)} for "
            f"business. {plain_reason(facts, number, winner)}"
        )
        proof.append(
            f"{SHORT_RULES[number]}: {facts[f'{winner}_rows'][number]['reason']}"
        )
    other = other_side_text(facts)
    if other:
        paragraphs.append(other)
    first, winner = reasons[0]
    return section(
        "reasons", heading, paragraphs, without_repeats(proof),
        rewrite=False,
        found=[
            f"The rule that tips your result most is \"{SHORT_RULES[first]}\", "
            f"in favour of {SIDE_NAMES[winner]}.",
        ],
    )


COUNT_NAMES = {2: "two", 3: "three"}


# --- Style and subjects ----------------------------------------------------

def month_of_house(facts: dict, house: int) -> Month:
    """Takes a house. Gives the month ahead in which the Sun enters it."""
    for row in facts["book"]["year"]:
        if row["house"] == house:
            return row["month"]
    raise ValueError(f"The Sun does not enter house {house}")


def week_section(facts: dict) -> dict:
    """Gives the section that shows both paths as an ordinary week."""
    sixth = facts["houses"][JOB_HOUSE]
    third = facts["houses"][3]
    job_sign = SIGNS[sixth["sign"]]
    own_sign = SIGNS[third["sign"]]
    return section(
        "week", "An ordinary week on each path",
        [
            "A percentage is hard to picture, so here are both paths as a "
            "week. The week in a job is read from the sign on your 6th house "
            "of daily work. The week on your own is read from the sign on your "
            "3rd house of courage.",
            "A sign describes the surroundings, and a planet describes your "
            "own part in them. If the two sound different, both may be true on "
            "different days.",
        ],
        [
            f"6th house: {job_sign}, ruled by {sixth['lord']}",
            f"3rd house: {own_sign}, ruled by {third['lord']}",
        ],
        rewrite=False,
        cards=[
            card("A week in a job", [JOB_WEEK[job_sign]],
                 tag=f"{sign_name(job_sign)} on the 6th house"),
            card("A week on your own", [OWN_WEEK[own_sign]],
                 tag=f"{sign_name(own_sign)} on the 3rd house"),
        ],
        found=[
            f"{sign_name(job_sign)} colours your days as an employee, and "
            f"{sign_name(own_sign)} your days as your own boss.",
        ],
        when=[
            "The job side of your week comes to the front in "
            f"{month_of_house(facts, JOB_HOUSE)}, when the Sun enters your 6th "
            "house.",
            f"Your own push is easier to feel in {month_of_house(facts, 3)}, "
            "when the Sun enters your 3rd house.",
        ],
        helps=[
            "Ask yourself which of the two weeks you would choose in a month "
            "when you are tired. That answer is usually an honest one.",
        ],
    )


def style_section(facts: dict) -> dict:
    """Gives the section on you as a boss, and on your own boss."""
    tenth = facts["houses"][10]
    eleventh = facts["houses"][11]
    sign = SIGNS[tenth["sign"]]
    as_boss, own_boss = BOSS_BY_SIGN[sign]
    return section(
        "style", "You as a boss, and the boss you work well with",
        [
            "The 10th house stands for career, and it counts for both sides. "
            f"Yours is in {RASHIS[tenth['sign']]} ({sign}). As a boss, you may "
            f"be the kind who {as_boss}.",
            "The same sign hints at the person you could work for. You may do "
            f"well under someone who {own_boss}.",
            f"The lord of your 10th house is {with_the(tenth['lord'])}. "
            f"{BOSS_MEANING[tenth['level']]}",
            "The 11th house stands for gains, and its lord in your chart is "
            f"{with_the(eleventh['lord'])}. "
            f"{INCOME_MEANING[eleventh['level']]}",
        ],
        without_repeats([
            f"10th lord {tenth['lord']} is in {tenth['lord_sign']}",
            tenth["text"],
            f"11th house: {SIGNS[eleventh['sign']]}, ruled by "
            f"{eleventh['lord']}",
            eleventh["text"],
        ]),
        found=[
            f"{sign_name(sign)} is the sign on your 10th house, the signboard "
            "of your working life.",
        ],
        when=turn_line(facts, tenth["lord"], "Your public role"),
        helps=[
            "Ask two people who have worked with you what they would like more "
            "of, and what less.",
        ],
    )


def top_fields(facts: dict) -> list[dict]:
    """Gives the planets with the most points for work, best first.

    These are the first two, and a third one with as many points as the second.
    A planet without points is left out.
    """
    least = max(facts["fields"][1]["points"], 1)
    fields = []
    for field in facts["fields"][:MOST_SUBJECTS]:
        if field["points"] >= least:
            fields.append(field)
    return fields


def fields_section(facts: dict) -> dict:
    """Gives the section on the subjects that suit the chart."""
    most = facts["fields"][0]["points"]
    fewest = facts["fields"][-1]["points"]
    paragraphs = [
        "The seven planets from the Sun to Saturn also get points for their "
        "subjects of work. These do not count for business or job.",
        "A planet gets points if it sits in, rules or aspects your 10th house, "
        "or if it rules the sign of a 10th lord in the D9, a second chart made "
        "from your birth chart. For the D9 rule, the 10th is counted from your "
        "lagna (the rising sign), from the Moon and from the Sun.",
        f"In your chart the planets have between {fewest} and "
        f"{points_word(most)}. Here are those at the top, "
        f"{MOST_SUBJECTS} at most. Of two with equal points, the stronger "
        "planet comes first.",
    ]
    reasons = []
    for field in top_fields(facts):
        name = field["planet"]
        business, job = SUBJECT_EXAMPLES[name]
        paragraphs.append(
            f"{start_with_the(name)}, with {points_word(field['points'])}, "
            f"stands for {FIELDS[name]}. As a business, this could be "
            f"{business}. As a job, it could mean {job}."
        )
        reasons.extend(field["reasons"])
    first = facts["fields"][0]["planet"]
    when = []
    if "turns" in facts:
        when.extend(turn_line(facts, first, "Your first subject"))
    return section(
        "fields", "Subjects that suit you, on both paths", paragraphs, reasons,
        when=when,
        helps=[
            "Compare the first subject with the things that friends already "
            "ask you to do for them.",
        ],
    )


# --- The coming periods ----------------------------------------------------

def find_flips(facts: dict) -> list[dict]:
    """Gives the coming periods in which the answer moves to another side."""
    flips = []
    side_before = facts["side"]
    for period in facts["periods"]:
        if period["side"] != side_before:
            flips.append(period)
            side_before = period["side"]
    return flips


def flip_text(period: dict) -> str:
    """Takes a period in which the answer changes. Gives the new answer."""
    return (
        f"From {period['from']}, in the {period['antar']} antardasha of the "
        f"{period['maha']} mahadasha, the answer becomes "
        f"{SIDE_NAMES[period['side']]}, with {period['percent']}% for business "
        f"and {100 - period['percent']}% for a job."
    )


def dasha_facts(facts: dict) -> list[str]:
    """Gives the dasha points of today as lines for the facts list."""
    lines = []
    for name, side in (("business", "business"), ("a job", "job")):
        row = facts[f"{side}_rows"][-1]
        if row["points"]:
            lines.append(
                f"{row['reason']}: {points_word(row['points'])} for {name}"
            )
    if not lines:
        lines.append("The running dasha gives no point to either side")
    return lines


def changes_section(facts: dict) -> dict:
    """Gives the section on when and why the answer would be different.

    The drawing from periods_graphic stands below it, with all periods.
    """
    flips = find_flips(facts)
    birth = facts["birth_percent"]
    repeated = (
        "We repeated the calculation for every antardasha of the next ten "
        "years."
    )
    paragraphs = [
        "Six of the seven rules come from your birth chart and never change. "
        f"Without the dasha, they give {birth}% for business and "
        f"{100 - birth}% for a job. The seventh rule, the running dasha, does "
        "change. It can give each side up to "
        f"{MAHADASHA_POINTS + ANTARDASHA_POINTS} points.",
    ]
    dated = []
    if flips:
        paragraphs.append(
            f"{repeated} In this time the answer changes "
            f"{times_text(len(flips))}."
        )
        for period in flips[:MOST_FLIPS]:
            paragraphs.append(flip_text(period))
            dated.append((
                period["start"],
                f"{period['from']}: the answer becomes "
                f"{SIDE_NAMES[period['side']]}.",
            ))
        if len(flips) > MOST_FLIPS:
            paragraphs.append("The drawing shows how it goes on after that.")
        paragraphs.append(
            "The dasha causes such a change. The date is no reason to turn "
            "your plans upside down."
        )
    elif facts["periods"]:
        shares = [period["percent"] for period in facts["periods"]]
        paragraphs.append(
            f"{repeated} The answer stays the same in all of them: "
            f"{SIDE_NAMES[facts['side']]}. The lowest share of business is "
            f"{min(shares)}%, and the highest is {max(shares)}%."
        )
    else:
        paragraphs.append(
            "The dasha table covers about 120 years from birth, so there are "
            "no coming periods to compare here."
        )
    if facts["next_maha"] and facts["lords"]:
        # It can give 2 of the 3 points, for as long as it runs.
        following = facts["next_maha"]
        paragraphs.append(
            "The mahadasha weighs more than the antardasha, and it lasts for "
            f"years. Yours is the {facts['lords'][0]} mahadasha now. The "
            f"{following['lord']} mahadasha follows in {following['from']}."
        )
        dated.append((
            following["start"],
            f"{following['from']}: a new mahadasha begins, that of "
            f"{with_the(following['lord'])}.",
        ))
    dated.sort(key=lambda item: (item[0].year, item[0].month))
    when = []
    for _, line in dated:
        when.append(line)
    paragraphs.append(
        "Real life can change the answer too. A loyal first customer, a skill "
        "that is hard to find, or a partner you trust speaks for business. "
        "Duties that need a regular income, or a rare chance to learn from a "
        "good team, speak for a job. The chart cannot see these, but you can."
    )
    today = f"With the dasha of today it is {facts['percent']}%."
    if facts["percent"] == birth:
        today = "The dasha of today does not move it."
    return section(
        "changes", "What would change the answer", paragraphs,
        dasha_facts(facts),
        found=[
            f"Your birth chart alone stands at {birth}% for business. {today}",
        ],
        when=when,
        helps=[
            "Read this part again when an antardasha changes, and compare it "
            "with what has really happened at work.",
        ],
    )


def period_band(timing: Timing, period: dict) -> str:
    """Takes one line and a period. Gives the band of the period's months
    on that line ("stronger", "ordinary" or "quieter"), or "" if none of its
    months lies in the line.

    The months are counted as in the table of the changes ahead: a month
    belongs to the period of its 15th. With every month that the period only
    touches, the two tables gave one period two bands in 23 of 60 charts.
    """
    places = months_of_period(timing, period["dasha"])
    if places is None:
        return ""
    first, last = places
    count = last - first + 1
    return band_of(timing, total_of(timing, first, count) / count)


# The names of the two monthly lines.
LINE_NAMES = {"business": "own business", "job": "a job"}
# Which dasha planets the lean counts on each side, for the period cards.
LEAN_COUNTS = {
    "business": "a dasha planet that rules or sits in the 7th house, or is "
                "Mercury",
    "job": "a dasha planet that rules or sits in the 6th house, or is the Sun "
           "or Saturn",
}


def line_reason(
    facts: dict, period: dict, side: str, explained: set[str]
) -> str:
    """Takes a period whose dasha gives a side no point in the lean, while
    that side's line is stronger in it. Explains the two in one paragraph.

    The rule of the lean is told in full the first time only; explained
    holds the sides for which it was told already.
    """
    links = facts[f"{side}_links"]
    name = SIDE_NAMES[side]
    line = LINE_NAMES[side]
    first = (
        f"In the lean, this period gives {name} no point, because the lean "
        f"counts only {LEAN_COUNTS[side]}."
    )
    if side in explained:
        first = f"Here too the lean gives {name} no dasha point."
    explained.add(side)
    for planet in (period["antar"], period["maha"]):
        if links[planet]:
            link = max(links[planet], key=lambda one: one.points)
            return (
                f"{first} The monthly line counts wider links: "
                f"{with_the(planet)} {add_the(link.text)}, so the line for "
                f"{line} "
                "rises in this time."
            )
    return (
        f"{first} The monthly line also counts Jupiter and Saturn in the sky, "
        f"so the line for {line} can rise in this time."
    )


def period_card(
    facts: dict, period: dict, is_first: bool, explained: set[str]
) -> dict:
    """Takes one coming antardasha. Gives its card with both paths: its
    lean, its band on each monthly line, and why the two may differ.
    explained is passed on to line_reason.
    """
    antar = period["antar"]
    maha = period["maha"]
    if is_first:
        opening = f"It is running now, until {period['to']}"
    elif period["from"] == period["to"]:
        opening = f"It begins and ends in {period['from']}"
    else:
        opening = f"It runs from {period['dates']}"
    givers = f"{with_the(maha)} and {with_the(antar)} give"
    if maha == antar:
        givers = f"{with_the(maha)} gives"
    job_text, business_text = PATH_LORDS[antar]
    paragraphs = [
        f"{opening}, with {period['percent']}% for business and "
        f"{100 - period['percent']}% for a job. Of 3 dasha points, "
        f"{givers} business {period['business_dasha']} and a job "
        f"{period['job_dasha']}.",
    ]
    business_band = period_band(facts["business_timing"], period)
    job_band = period_band(facts["job_timing"], period)
    if business_band and job_band:
        paragraphs.append(
            f"On the monthly lines, the months of {with_the(antar)} are "
            f"{job_band} for a job and {business_band} for own business, each "
            "measured against the other months of its line."
        )
    for side, band in (("business", business_band), ("job", job_band)):
        if band == "stronger" and period[f"{side}_dasha"] == 0:
            paragraphs.append(line_reason(facts, period, side, explained))
    paragraphs.extend([job_text, business_text])
    return card(
        f"{antar} antardasha", paragraphs,
        tag=f"in the {maha} mahadasha", planet=antar,
    )


def next_periods_section(facts: dict) -> dict | None:
    """Gives the section on the running and the next antardashas, or None."""
    if not facts["periods"]:
        return None
    shown = facts["periods"][:NEXT_PERIODS]
    cards = []
    when = []
    explained = set()
    for number, period in enumerate(shown):
        cards.append(period_card(facts, period, number == 0, explained))
        if number > 0:
            when.append(
                f"{period['from']}: the {period['antar']} antardasha begins."
            )
    return section(
        "periods", "Your next periods, on both paths",
        [
            "The planet that runs the antardasha tends to set the tone of "
            "working life for a while. Here are the running one and those that "
            "follow, with the lean in each of them and a word for both paths.",
        ],
        rewrite=False, cards=cards, when=when,
    )


# --- Both paths, month by month --------------------------------------------

def path_roles(timing: Timing) -> dict[str, dict]:
    """Takes the months of one path. Gives its named windows by role:
    "strongest", and "another" when there is one (timing_words.py).
    """
    roles = {}
    for role in window_roles(timing, NAMES):
        roles[role["role"]] = role
    return roles


def is_low(timing: Timing) -> bool:
    """True if no six months of a line reach 5.5, our supportive mark."""
    return highest_average(timing) < SUPPORTIVE


def windows_text(timing: Timing, name: str) -> str:
    """Takes the months of one path. Gives its strongest stretch, the next
    strongest one and, if no six months reach 5.5, says so.
    """
    roles = path_roles(timing)
    best = timing.best
    text = (
        f"For {name}, your strongest stretch is {best.dates}, with an average "
        f"of {score_words(average_of(timing, best), timing)}."
    )
    if "another" in roles:
        another = roles["another"]
        part = ""
        if is_quiet_second(another):
            part = f", {NAMES.quiet_part.format(band=NAMES.bands['quieter'])}"
        text += f" {another['name']}: {another['stretch'].dates}{part}."
    if is_low(timing):
        text += (
            " No six months of this line reach 5.5, the mark our scale calls "
            "supportive, so compare its months with each other."
        )
    return text


def windows_when(timing: Timing, name: str) -> str:
    """Takes the months of one path. Gives its windows for the "when" box."""
    roles = path_roles(timing)
    text = f"{name}: strongest {timing.best.dates}"
    # A next strongest stretch among the quieter months is no date to plan
    # by, so the box leaves it out; the text above names it with that word.
    if "another" in roles and not is_quiet_second(roles["another"]):
        text += f", then {roles['another']['stretch'].dates}"
    return f"{text}."


def linked_fact(links: dict[str, list[Link]], name: str) -> str:
    """Takes the links of one path. Gives its closest planet as a fact line."""
    closest = ""
    for planet in PLANET_NAMES:
        if not closest or link_total(links[planet]) > link_total(
            links[closest]
        ):
            closest = planet
    return (
        f"Closest link with {name}: {closest}, "
        f"{points_word(link_total(links[closest]))}"
    )


def count_text(count: int) -> str:
    """Takes a number of months. Gives it as a word or number: "none", "12"."""
    if count == 0:
        return "none"
    return str(count)


def supported_text(counts: dict[str, int]) -> str:
    """Takes the result of count_supported. Gives it as two sentences."""
    if counts["none"] == MONTHS:
        return (
            f"In all {MONTHS} months both lines stay below 5.5, so a date "
            "weighs less for you than good preparation."
        )
    own = counts["both"] + counts["business"]
    employed = counts["both"] + counts["job"]
    parts = []
    for name, count in (("own business", own), ("a job", employed)):
        if count == 0:
            parts.append(f"the line for {name} never reaches it")
        elif count == MONTHS:
            parts.append(
                f"the line for {name} reaches it in all {MONTHS} months"
            )
        else:
            parts.append(
                f"the line for {name} reaches it in {count} of the {MONTHS} "
                "months"
            )
    text = f"On the scale itself, with 5.5 as the supportive mark, {parts[0]}"
    text += f"; {parts[1]}."
    if own and employed:
        text += (
            f" Both reach it together in {count_text(counts['both'])} of "
            "these months."
        )
    return text


def higher_side(facts: dict) -> str:
    """Gives the side whose line reaches higher than the line of the side
    the chart leans to ("business" or "job"), or "".
    """
    business = average_of(facts["business_timing"],
                          facts["business_timing"].best)
    job = average_of(facts["job_timing"], facts["job_timing"].best)
    if facts["side"] == "business" and job > business:
        return "job"
    if facts["side"] == "job" and business > job:
        return "business"
    return ""


def higher_line(facts: dict) -> str:
    """Explains a line that is higher than that of the leading side, or "".

    The percentage and the two lines answer different questions, and a reader
    could take that for a contradiction.
    """
    high = higher_side(facts)
    if not high:
        return ""
    lean = SIDE_NAMES[facts["side"]]
    if high == "business":
        dates = facts["business_timing"].best.dates
        step = "a business step"
    else:
        dates = facts["job_timing"].best.dates
        step = "a step in a job"
    return (
        f"Your nature leans to {lean}, and the timing line says when {step} is "
        f"easiest: {dates}. The lean stays the answer to the question of this "
        "report; the line only tells you when. A small side project in those "
        "months fits both."
    )


def lines_section(facts: dict) -> dict:
    """Gives the section with the 60 months of both paths."""
    business = facts["business_timing"]
    job = facts["job_timing"]
    joint = facts["joint"]
    rows = []
    for start in range(0, MONTHS, 12):
        own = business.months[start:start + 12]
        employed = job.months[start:start + 12]
        rows.append([
            f"{own[0].month} to {own[-1].month}", str(average_score(own)),
            str(average_score(employed)),
        ])
    joint_use = (
        "Such a time may suit a step that touches both, for example a project "
        "of your own next to a job."
    )
    if answer_kind(facts) == "serial":
        joint_use = (
            "Such a time may suit a move from one path to the other, more "
            "than both at once."
        )
    paragraphs = [
        "The percentage compares the two sides with each other. This part "
        "is about time. Each of the next 60 months has two separate "
        "scores from 0 to 10, one for own business and one for a job. Each "
        "line is read against its own range: the top third of its months "
        "counts as stronger for you, the middle third as ordinary and the "
        "bottom third as quieter.",
        "Read each line by itself. The lean compares both sides with the same "
        "seven rules. A line only compares the months of one side with each "
        "other. So a business can have good months in a time that leans to a "
        "job, and a job can have quiet months in a chart that favours it.",
        windows_text(business, "own business"),
        windows_text(job, "a job"),
        supported_text(count_supported(business, job)),
        f"Added together, the two lines are highest from {joint['dates']}, "
        f"with {number_text(joint['average'])} on average. {joint_use}",
        f"The line for a job is not the months of the {CAREER_REPORT}. That "
        "report reads your work as a whole. This line reads only employed "
        "work, to set it against a business, so its months can differ. The "
        "chapter on the rules says how.",
    ]
    highest = (
        f"The line for own business is strongest from {business.best.dates}, "
        f"the line for a job from {job.best.dates}."
    )
    if business.best.dates == job.best.dates:
        highest = (
            "Both lines are strongest in the same six months: "
            f"{job.best.dates}."
        )
    higher = higher_line(facts)
    if higher:
        paragraphs.insert(4, higher)
    return section(
        "lines", "Support for own business, support for a job", paragraphs,
        [
            linked_fact(facts["business_links"], "own business"),
            linked_fact(facts["job_links"], "a job"),
        ],
        table={"head": ["Twelve months", "Own business", "Job"], "rows": rows},
        rewrite=False,
        found=[highest],
        when=[
            windows_when(business, "Own business"),
            windows_when(job, "Job"),
        ],
        # Only the move between the two paths: a talk about a role or a
        # raise is dated by the Career Report, whose months count the 10th
        # house first and differ from this line in 141 of 200 charts.
        helps=[
            "Plan a move from one path to the other by the line of the path "
            "you move to: into a job by the line for a job, into work of "
            "your own by the line for own business.",
        ],
    )


def lean_cell(percent: int) -> str:
    """Takes a share of business. Gives the side ahead with its share:
    "75% job", "53% business" or "50% each".
    """
    if percent > 50:
        return f"{percent}% business"
    if percent < 50:
        return f"{100 - percent}% job"
    return "50% each"


def periods_lines_section(facts: dict) -> dict | None:
    """Gives a table with the lean and both monthly lines in each period of
    the next five years, or None without coming periods.

    It takes the place of a month-by-month table, which the year chapter
    already has.
    """
    rows = []
    for period in facts["periods"]:
        job_band = period_band(facts["job_timing"], period)
        business_band = period_band(facts["business_timing"], period)
        if not job_band:
            continue
        rows.append([
            period["dates"], f"{period['antar']} in {period['maha']}",
            job_band, business_band, lean_cell(period["percent"]),
        ])
    if not rows:
        return None
    return section(
        "both-periods", "The lean and both lines, period by period",
        [
            "The lean and the two monthly lines answer different questions. "
            "This table puts them side by side for each period of the next "
            "five years. The lines are in your own bands, stronger, ordinary "
            "or quieter, each measured against its own months.",
            "A period can lean to one side while the line of the other side "
            "is stronger in it. The lean then says which path suits you more, "
            "and the line says that a step on the other path is easier than "
            "usual in that time.",
        ],
        table={"head": ["Dates", "Period", "Job line", "Business line",
                        "Lean"], "rows": rows},
        rewrite=False,
    )


# --- The four ways to build ------------------------------------------------

WAY_LEVELS = {"clear": "clear fit", "fair": "fair fit", "light": "light fit"}
WAYS_AND_LEAN = {
    "business": "Your chart leans to business today, so the compass may help "
                "you to see which form comes most easily. A side project is a "
                "form of business too, only with a net under it.",
    "job": "Your chart leans to a job today. So read the four forms as ideas "
           "beside your work or for later years. A high number here does not "
           "overturn the lean. It tells you which form comes more easily, not "
           "whether to leave the path of a job. The form that fits your job "
           "lean is a side project.",
    "balanced": "Your two sides are about even today. Of the four forms, only "
                "the side project keeps both at once, which is why it is the "
                "answer to a balanced result. Its points say how easily the "
                "two may run together. With few points, one after the other "
                "may be calmer.",
    "serial": "Your two sides are about even today. Of the four forms, only "
              "the side project keeps both at once, but it is a light fit in "
              "your chart, so your answer is one path at a time. Read the "
              "other forms as the shape a business of your own could take "
              "when its turn comes.",
}
# How a project next to a job would be run, in the words of each form.
WAY_STYLES = {
    "founder": "founder-style",
    "partner": "with a partner",
    "freelancer": "freelance-style",
}
# Said on the page of a form when the chart does not lean to business.
NOT_A_REASON = {
    "founder": "This describes how you would lead your own project, not a "
               "reason to leave a job.",
    "partner": "This describes how you would share a project of your own with "
               "someone, not a reason to leave a job.",
    "freelancer": "This describes how you would sell a skill of your own on "
                  "the side, not a reason to leave a job.",
}


def way_names(ways: list[dict]) -> str:
    """Takes some ways. Gives their names: "founder and partner"."""
    names = []
    for way in ways:
        names.append(WAYS[way["way"]].name.lower())
    return join_words(names)


def style_of(ways: list[dict]) -> str:
    """Takes the forms with the most points. Gives how a project next to a
    job would be run, such as "founder-style", or "" if the side project
    is among them.
    """
    styles = []
    for way in ways:
        if way["way"] == "side":
            return ""
        styles.append(WAY_STYLES[way["way"]])
    return " or ".join(styles)


def style_text(facts: dict) -> str:
    """For a chart that does not lean to business, says how a project next
    to a job would be run, or gives "" if the side project leads anyway.
    """
    best = best_ways(facts["ways"])
    style = style_of(best)
    if not style:
        return ""
    if answer_kind(facts) == "serial":
        if len(best) > 1:
            return (
                f"When the turn of your own business comes, "
                f"{way_names(best)} would fit it equally well "
                f"({best[0]['points']} of {WAY_MOST})."
            )
        return (
            f"When the turn of your own business comes, you would run it "
            f"{style} ({best[0]['points']} of {WAY_MOST})."
        )
    return (
        f"If you build something next to your job, you would run it {style} "
        f"({best[0]['points']} of {WAY_MOST})."
    )


def best_way_text(ways: list[dict]) -> str:
    """Says which way has the most points, or which ones share the place."""
    best = best_ways(ways)
    points = best[0]["points"]
    if len(best) == len(ways):
        return f"All four have the same result: {points_word(points)}."
    names = capital(way_names(best))
    if len(best) > 1:
        return (
            f"{names} share the first place in your chart, with "
            f"{points_word(points)} each."
        )
    others = []
    for way in ways:
        if way is not best[0]:
            others.append(way)
    second = best_ways(others)
    verb = "follows"
    if len(second) > 1:
        verb = "follow"
    return (
        f"{names} stands first in your chart, with {points_word(points)}. "
        f"{capital(way_names(second))} {verb} with {second[0]['points']}."
    )


def ways_section(facts: dict) -> dict:
    """Gives the overview of the four ways to build."""
    ways = facts["ways"]
    best = best_ways(ways)
    rows = []
    for way in ways:
        words = WAYS[way["way"]]
        rows.append([
            words.name, capital(words.short), f"{way['points']} of {WAY_MOST}",
            WAY_LEVELS[way["level"]],
        ])
    paragraphs = [
        "The percentage asks whether business or a job comes more easily to "
        "you. The compass asks another question: if you build something of "
        "your own, in which form?",
        f"{best_way_text(ways)} The same four rules are checked for each form, "
        f"and each can get up to {WAY_MOST} points.",
        WAYS_AND_LEAN[answer_kind(facts)],
    ]
    if facts["side"] != "business" and style_text(facts):
        paragraphs.append(style_text(facts))
    paragraphs += [
        f"From {WAY_CLEAR_FROM} points a form is a clear fit, from "
        f"{WAY_FAIR_FROM} a fair one, and below that a light one. Light only "
        "means that the chart has fewer signs for it.",
    ]
    if best[0]["level"] == "light":
        paragraphs.append(
            "All four are light fits in your chart. So the compass only gives "
            "a faint direction, and your own experience can tell you more."
        )
    found = f"The compass points to this form: {way_names(best)}."
    if len(best) > 1:
        found = (
            f"The compass points to {len(best)} forms at once: "
            f"{way_names(best)}."
        )
    first_name = WAYS[best[0]["way"]].name
    return section(
        "ways", "Your compass: in which form could you build?", paragraphs,
        table={"head": ["Form", "What it is", "Points", "Result"],
               "rows": rows},
        rewrite=False, found=[found],
        when=turn_line(facts, best[0]["lord"], first_name),
        helps=[
            "Read the form with the most points first, and after it the one "
            "you had in mind before you opened this report.",
        ],
    )


def way_section(facts: dict, way: dict) -> dict:
    """Takes one of the four ways. Gives its own section."""
    words = WAYS[way["way"]]
    sign = sign_name(SIGNS[facts["houses"][way["house"]]["sign"]])
    proof = []
    for row in way["rows"]:
        proof.append(f"{row['reason']}: {row['points']} of {row['most']}")
    lord = with_the(way["lord"])
    place = (
        f"{lord} carries its matters into your {ordinal(way['lord_house'])} "
        "house"
    )
    if way["lord_house"] == way["house"]:
        place = f"its lord, {lord}, sits there itself"
    when = []
    turn = facts["turns"][way["lord"]]
    if turn and not turn_told(facts, way["lord"]):
        when.append(
            f"{words.name}: {with_the(way['lord'])} leads this form, and "
            f"{turn}."
        )
    if way["way"] == "side":
        when.append(
            "A job and a project of your own together have the most support "
            f"from {facts['joint']['dates']}, where both lines added up stand "
            "highest."
        )
    paragraphs = [
        words.about, words.levels[way["level"]],
        words.places[way["lord_house"]],
    ]
    if facts["side"] != "business" and way["way"] != "side":
        paragraphs.append(NOT_A_REASON[way["way"]])
    return section(
        f"way-{way['way']}",
        f"{words.name}: {way['points']} of {WAY_MOST} points",
        paragraphs,
        proof, rewrite=False, tag=WAY_LEVELS[way["level"]],
        found=[
            f"{sign} is on your {ordinal(way['house'])} house, and {place}.",
        ],
        when=when, helps=[words.helps],
    )


def planets_with(facts: dict, level: str) -> list[str]:
    """Takes "strong", "medium" or "weak". Gives the planets in that state."""
    names = []
    for planet in SCORED_PLANETS:
        if facts["tasks"][planet] == level:
            names.append(planet)
    return names


def task_name(planet: str) -> str:
    """Takes a planet. Gives its task for the middle of a sentence."""
    task = TASKS[planet].name
    return task[0].lower() + task[1:]


def tasks_text(planets: list[str]) -> str:
    """Takes planets. Gives their tasks, with a semicolon between them."""
    names = []
    for planet in planets:
        names.append(task_name(planet))
    return "; ".join(names)


def tasks_section(facts: dict) -> dict:
    """Gives the section on the tasks to keep and the tasks to share."""
    strong = planets_with(facts, "strong")
    medium = planets_with(facts, "medium")
    weak = planets_with(facts, "weak")
    keep = (
        "No planet is in the strong group, so no task falls to you by itself. "
        "Skill may then come from practice, which also lasts."
    )
    if strong:
        keep = (
            f"On your side of the desk: {tasks_text(strong)}. This may be what "
            "others thank you for."
        )
    share = (
        "The weak group is empty, so there is no task that you could not keep "
        "in your own hands."
    )
    if weak:
        share = (
            f"Good to share: {tasks_text(weak)}. A partner, a colleague or a "
            "simple tool may carry part of it."
        )
    paragraphs = [
        "Every firm and every team has the same seven tasks, whoever is the "
        "boss. Each belongs to one planet here. The strength of that planet in "
        "your chart hints at whether the task may feel light or heavy to you. "
        "This way of dividing the work is a modern one.",
        keep,
    ]
    if medium:
        paragraphs.append(
            f"In the middle: {tasks_text(medium)}. Here practice tends to "
            "count for more than talent."
        )
    paragraphs.append(share)

    rows = []
    for planet in SCORED_PLANETS:
        level = facts["tasks"][planet]
        rows.append([
            TASKS[planet].name, f"{planet}, {level}",
            TASKS[planet].lines[level],
        ])
    most = max(facts["partners"], key=lambda row: row["strength"])["planet"]
    return section(
        "tasks", "Tasks to keep, tasks to share", paragraphs,
        table={"head": ["Task", "Planet", "For you"], "rows": rows},
        rewrite=False,
        found=[
            "The seven planets behind these tasks, by their condition: "
            f"{len(strong)} strong, {len(medium)} medium, {len(weak)} weak.",
        ],
        when=turn_line(facts, most, TASKS[most].name),
        helps=[
            "Trade one task you avoid for one that somebody else avoids. Both "
            "may finish earlier.",
        ],
    )


# --- Fits best with --------------------------------------------------------

def partner_reasons(row: dict) -> list[str]:
    """Takes a type of partner. Gives its reasons as sentences."""
    planet = start_with_the(row["planet"])
    if not row["reasons"]:
        return [f"{planet} has no link with your 7th house."]
    sentences = []
    for reason in row["reasons"]:
        sentences.append(f"{planet} {reason}.")
    return sentences


def first_partners(rows: list[dict]) -> list[dict]:
    """Takes the types of partners, best first. Gives all with most points."""
    first = []
    for row in rows:
        if row["points"] == rows[0]["points"]:
            first.append(row)
    return first


def closest_text(rows: list[dict]) -> str:
    """Takes the types of partners, best first. Names the closest planets."""
    first = first_partners(rows)
    names = []
    for row in first:
        names.append(with_the(row["planet"]))
    if len(first) > 1:
        return (
            f"{capital(join_words(names))} have the closest links with your "
            "house of partners."
        )
    return (
        f"{capital(names[0])} has the closest link with your house of "
        f"partners. It {join_reasons(first[0]['reasons'][:2])}."
    )


def link_words(points: int) -> str:
    """Takes the points of a type of partner. Gives how closely its planet
    is linked with the 7th house, in words: "a close link" (5 or more),
    "some link" (3 or 4), "a light link" (1 or 2) or "no link".
    """
    if points >= CLOSE_LINK:
        return "a close link"
    if points >= SOME_LINK:
        return "some link"
    if points > 0:
        return "a light link"
    return "no link"


def partner_order(rows: list[dict]) -> str:
    """Takes the types of partners, best first. Compares the first two, in
    words; the points stand in the "From your chart" box.
    """
    first = rows[0]
    second = rows[1]
    equal_rule = (
        "With an equal link, the planet with more strength is shown first."
    )
    if first["points"] == second["points"]:
        names = []
        for row in first_partners(rows):
            names.append(PARTNERS[row["planet"]].name.lower())
        return (
            f"{capital(join_words(names))} are linked equally closely with "
            f"your 7th house, each with {link_words(first['points'])}. "
            f"{equal_rule}"
        )
    # All shown types with the points of the second one share second place.
    seconds = []
    for row in rows[1:SHOWN_PARTNERS]:
        if row["points"] == second["points"]:
            seconds.append(PARTNERS[row["planet"]].name.lower())
    text = (
        f"{PARTNERS[first['planet']].name} comes first, with "
        f"{link_words(first['points'])}."
    )
    following = link_words(second["points"])
    if following == link_words(first["points"]):
        following = "a link just a little less close"
    if len(seconds) == 1:
        text += f" {capital(seconds[0])} comes next, with {following}."
    else:
        text += (
            f" {capital(join_words(seconds))} come next, each with "
            f"{following}."
        )
    if second["points"] == rows[2]["points"]:
        text += f" {equal_rule}"
    elif rows[2]["points"] == rows[SHOWN_PARTNERS]["points"]:
        text += f" {equal_rule}"
    return text


def gap_text(rows: list[dict]) -> str:
    """Takes the types of partners. Names the tasks of the weakest planets."""
    least = min(row["strength"] for row in rows)
    names = []
    tasks = []
    for planet in SCORED_PLANETS:
        for row in rows:
            if row["planet"] == planet and row["strength"] == least:
                names.append(with_the(planet))
                tasks.append(planet)
    opening = "There is a second way to look at it: by the gap."
    ending = (
        "Someone who enjoys exactly that may balance the desk, whatever their "
        "type."
    )
    if len(names) == 1:
        return (
            f"{opening} The planet with the fewest strength points in your "
            f"chart is {names[0]}, which stands for {tasks_text(tasks)}. "
            f"{ending}"
        )
    return (
        f"{opening} {capital(join_words(names))} are tied for the fewest "
        f"strength points in your chart. They stand for "
        f"{tasks_text(tasks)}. {ending}"
    )


def partner_points_fact(rows: list[dict]) -> str:
    """Takes the types of partners, best first. Gives the points of those
    shown, for the "From your chart" box: "Link points: Sun 5, Jupiter 3".
    """
    parts = []
    for row in rows[:SHOWN_PARTNERS]:
        parts.append(f"{row['planet']} {row['points']}")
    return (
        f"Link points with your 7th house (from {CLOSE_LINK} close, from "
        f"{SOME_LINK} some): {', '.join(parts)}"
    )


def partners_section(facts: dict) -> dict:
    """Gives the section on the types of partners that may suit the chart."""
    rows = facts["partners"]
    paragraphs = [
        "Business partners are read from the 7th house here. Each planet "
        "stands for a type of person, and the book checks how closely it is "
        "linked with that house: a close link, some link, a light link or "
        "none. A type has no gender, no age and no background.",
        partner_order(rows), gap_text(rows),
    ]
    if facts["side"] == "job":
        paragraphs.append(
            "If a job stays your path, read the same types as colleagues with "
            "whom you may team up well."
        )
    cards = []
    for row in rows[:SHOWN_PARTNERS]:
        words = PARTNERS[row["planet"]]
        cards.append(card(
            words.name, [words.about],
            tag=f"{row['planet']}, {link_words(row['points'])}",
            planet=row["planet"],
            lists=[("Why", partner_reasons(row)),
                   ("What helps", [words.helps])],
        ))
    seventh = facts["houses"][BUSINESS_HOUSE]
    return section(
        "fits", "Partners who may suit you", paragraphs,
        [
            f"7th house: {SIGNS[seventh['sign']]}, ruled by {seventh['lord']}",
            "Natural friends of a planet: Brihat Parashara Hora Shastra 3.55",
            partner_points_fact(rows),
        ],
        rewrite=False, cards=cards,
        found=[closest_text(rows)],
        when=[
            "Talks about working together: your strongest stretch for own "
            f"business is {facts['business_timing'].best.dates}.",
            *turn_line(facts, seventh["lord"], "Partnership"),
        ],
        helps=[
            "Try one small paid job together before you share a name, a room "
            "or an account.",
        ],
    )


def customers_section(facts: dict) -> dict:
    """Gives the section on the customers that may suit the chart."""
    eleventh = facts["houses"][11]
    sign = SIGNS[facts["houses"][BUSINESS_HOUSE]["sign"]]
    keeper, why = facts["customer_planet"]
    paragraphs = [
        "The house of trade also describes the person in front of the counter. "
        "Three questions are answered here: who they are, how they hear about "
        "you, and why they may return.",
    ]
    if facts["side"] == "job":
        paragraphs.append(
            "In a job this is useful as well. Clients, visitors and other "
            "departments are customers too."
        )
    visits = []
    for house in facts["book"]["houses"]:
        if house["house"] in (BUSINESS_HOUSE, 11) and house["visits"]:
            visits.append(
                f"Your {ordinal(house['house'])} house: {house['visits'][0]}"
            )
    return section(
        "customers", "Customers who may suit you", paragraphs,
        [
            place_fact(
                f"11th lord {eleventh['lord']}", eleventh["lord_sign"],
                eleventh["lord_house"],
            ),
        ],
        rewrite=False,
        cards=[
            card(
                "Who they may be", [CUSTOMERS[sign]],
                lists=[("Why", [
                    f"{sign_name(sign)} is the sign on your 7th house.",
                ])],
            ),
            card(
                "How they may hear of you",
                [NEWS_TRAVELS[eleventh["lord_house"]]],
                lists=[("Why", [
                    f"{start_with_the(eleventh['lord'])} rules your 11th house "
                    "of gains and sits in your "
                    f"{ordinal(eleventh['lord_house'])} house.",
                ])],
            ),
            card(
                "Why they may return", [KEEPS[keeper]], planet=keeper,
                lists=[("Why", [
                    f"{start_with_the(keeper)} {why} and gives it its tone.",
                ])],
            ),
        ],
        found=[
            f"{sign_name(sign)} describes your customers, and "
            f"{with_the(keeper)} tells what may keep them.",
        ],
        when=visits,
        helps=[
            "Describe one real person who would be glad about your offer, with "
            "their day, their trouble and their budget.",
        ],
    )


def days_text(month: dict) -> str:
    """Takes a launch month. Names the days that stand out, or says none do."""
    if not month["days"]:
        return f"No days stand out within {month['month']}."
    first, last = month["days"]
    days = f"The days from {first} to {last} {month['month']} stand out"
    if (first, last) == (1, month["length"]):
        days = f"The whole of {month['month']} stands out"
    verb = "is"
    if month["who"] == "the Sun and Mercury":
        verb = "are"
    return (
        f"{days}, because {month['who']} {verb} well placed from your Moon "
        "then."
    )


def good_places_text(name: str, sun: int, mercury: int) -> str:
    """Takes a month and the shares of the Sun and Mercury in good places.

    Gives one line for the card. A share of 0% is said in words, because
    "for 0% of the time" reads like a mistake.
    """
    if sun == 0 and mercury == 0:
        return (
            f"In {name}, neither the Sun nor Mercury is in a good place from "
            "your Moon."
        )
    if sun == 0:
        return (
            f"In {name}, Mercury is in a good place from your Moon for "
            f"{mercury}% of the time, the Sun not at all."
        )
    if mercury == 0:
        return (
            f"In {name}, the Sun is in a good place from your Moon for "
            f"{sun}% of the time, Mercury not at all."
        )
    return (
        f"In {name}, the Sun is in a good place from your Moon for {sun}% of "
        f"the time, and Mercury for {mercury}%."
    )


def launch_card(facts: dict, year: dict) -> dict:
    """Takes one of the five years. Gives the card of its launch month."""
    month = year["best"]
    name = str(month["month"])
    timing = facts["business_timing"]
    band = band_of(timing, month["support"])
    why = [
        f"Support for own business in {name}: "
        f"{number_text(month['support'])} of 10, {band} for you.",
    ]
    if month["antar"]:
        links = facts["business_links"][month["antar"]]
        reason = "has no direct link with trade"
        if links:
            reason = max(links, key=lambda link: link.points).text
        why.append(
            f"The {month['antar']} antardasha runs in {name}, and "
            f"{with_the(month['antar'])} {reason}."
        )
    why.append(good_places_text(name, month["sun"], month["mercury"]))
    paragraphs = [days_text(month)]
    for role in path_roles(timing).values():
        stretch = role["stretch"]
        inside = 0 <= month["month"] - stretch.start < stretch.length
        if inside and role["role"] == "quiet":
            paragraphs.append(
                f"{name} leads its own year only, and it lies inside your "
                f"{role['name'].lower()} for own business. A small trial "
                "suits it better than a large opening."
            )
        elif inside:
            paragraphs.append(
                f"{name} also lies inside your {role['name'].lower()} for own "
                "business."
            )
    if year["equal"]:
        others = []
        for other in year["equal"]:
            others.append(str(other))
        verb = "has"
        if len(others) > 1:
            verb = "have"
        paragraphs.append(
            f"{join_words(others)} {verb} just as many points as {name}."
        )
    return card(
        name, paragraphs, look=BAND_LOOKS[band],
        tag=f"{month['points']} of {LAUNCH_MOST} points",
        lists=[("Why", why)],
    )


def job_months_text(years: list[dict]) -> str:
    """Names the launch months in which the lean is towards a job, or "".

    Without this, a good launch month could seem to contradict the lean.
    """
    months = []
    for year in years:
        if year["best"]["side"] == "job":
            months.append(str(year["best"]["month"]))
    if not months:
        return ""
    which = join_words(months)
    if len(months) == len(years):
        which = "all five months"
    return (
        f"The lean of your chart is towards a job in {which}. A small start "
        "next to a job may then fit better than a large one."
    )


def top_launch_text(years: list[dict]) -> str:
    """Takes the five years. Names the launch month with the most points."""
    most = max(year["best"]["points"] for year in years)
    months = []
    for year in years:
        if year["best"]["points"] == most:
            months.append(str(year["best"]["month"]))
    verb = "has"
    if len(months) > 1:
        verb = "share"
    return (
        f"Of the five launch months, {join_words(months)} {verb} the most "
        f"points: {most} of {LAUNCH_MOST}."
    )


def launch_section(facts: dict) -> dict:
    """Gives the section on the launch months of the next five years."""
    years = facts["launches"]
    cards = []
    when = []
    for year in years:
        cards.append(launch_card(facts, year))
        when.append(f"{year['dates']}: {year['best']['month']}.")
    paragraphs = [
        "A launch can be small: the first day of a shop, the first offer "
        "sent to a stranger, or the first post about your work. For each "
        "of the next five years, this is the month that may suit such a "
        "day best.",
        "A month gets its support for own business, up to 10 points. The "
        "Sun and Mercury add up to 1 point each, for the share of the "
        "month in which they stand in a good place from your Moon.",
        "Each of the five is the best month of its own year only. Over the "
        f"whole time, your windows in the chapter \"{WHEN}\" weigh more. "
        "The list says when a start may be easier. It does not say that one "
        "is needed.",
        "The exact day and hour are a separate subject, called muhurta. "
        "Weekday, lunar day and star are not part of this list.",
    ]
    beside_a_job = job_months_text(years)
    if beside_a_job:
        paragraphs.insert(3, beside_a_job)
    return section(
        "launch", "Launch months, one for each year", paragraphs,
        [
            "Good places from the Moon, Phaladeepika 26.2: 3, 6, 10 and 11 for "
            "the Sun; 2, 4, 6, 8, 10 and 11 for Mercury",
        ],
        rewrite=False, cards=cards,
        found=[
            top_launch_text(years),
        ],
        when=when,
        helps=[
            "Count back eight weeks from the month you like, and write down "
            "what has to be ready by then.",
        ],
    )


# --- How it was worked out ---

# Goes into the chapter WHEN. It says whose windows these are.
HOW_SCORED = (
    "The windows in this chapter are those of your own business. The ones for "
    "a job are in the chapter \"How the lean may change\". Each month gets a "
    "score from 0 to 10. Up to seven points come from the two running dasha "
    "planets, from their links with trade and their strength. Jupiter and "
    "Saturn in the sky add or take away the rest.",
    HOW_NAMED,
)


def links_text(planet: str, links: list[Link]) -> str:
    """Takes a planet and its links with one path. Gives them for the table.

    The total only stands behind two or more links. It names the planet, so
    that no line of the table is there twice.
    """
    if not links:
        return "no link"
    texts = []
    for link in links:
        texts.append(f"{link.text} ({link.points:g})")
    if len(texts) == 1:
        return texts[0]
    return (
        f"{'; '.join(texts)}. Total for {with_the(planet)}: "
        f"{link_total(links):g}"
    )


def method_section(facts: dict) -> dict:
    """Gives the section that explains the calculation. No AI touches it.

    The public method page shows its paragraphs, without the table.
    """
    rows = []
    for planet in PLANET_NAMES:
        rows.append([
            planet, links_text(planet, facts["business_links"][planet]),
            links_text(planet, facts["job_links"][planet]),
        ])
    return section(
        "method", "The rules, their sources and their limits",
        [
            f"The share of business is (business points + {EVEN_START}) "
            f"divided by (all points + {2 * EVEN_START}), rounded to a whole "
            f"percentage. A job has the rest. The {EVEN_START} on each side "
            "keeps a small number of points from giving an extreme result.",
            "Sources: Brihat Parashara Hora Shastra 11.8 for the 7th house as "
            "trade, 3.21 for Mercury as the merchant, 3.14-15 for Saturn as "
            "the servant and 22.2 for the 11th house as gains. Phaladeepika "
            "2.1 for the Sun as service under a ruler, and chapter 5 for the "
            "subjects of work.",
            "The old texts do not compare business and job with points. That "
            "comparison, and the weight of each rule, is our own method. "
            "Reading the 6th house as employment is modern practice too.",
            "The monthly scores give each planet points for its links. For own "
            "business: 4 if it rules the 7th house, 2 for the 10th or 11th, 1 "
            "for the 2nd or 3rd, and 2 for Mercury. For a job: 4 if it rules "
            "the 6th house, 2 for the 10th or 11th, 1 for the 2nd, and 1 each "
            "for the Sun and Saturn.",
            f"The {CAREER_REPORT} counts the 10th house first, the house "
            "of work as a whole, in a job or on your own. The line for a job "
            "here counts the 6th house of employed work first. So the two "
            "can name different months: this line is for the choice between "
            "the paths, that report for a step in the work you have.",
            "In both cases a planet gets 3 more if it sits in the main house, "
            "which is the 7th or the 6th, 2 if it sits with its lord, and 1 if "
            "it aspects the house. Rahu and Ketu rule and aspect nothing. They "
            "get half the points of the planet they act for.",
            "The links of the two dasha lords give a month up to 5 points, and "
            "their condition up to 2, with 40% for the mahadasha and 60% for "
            "the antardasha. Jupiter adds 1 in the 2nd, 5th, 7th, 9th or 11th "
            "sign from the Moon. Saturn adds 1 in the 3rd, 6th or 11th, and "
            "takes 1 away in the 12th, 1st, 2nd, 4th or 8th.",
            "Both also add half a point each while they touch the main house "
            "or the sign of its lord. A window is the six months in a row with "
            "the highest total, and the earliest of equal ones. The second one "
            "begins at least 12 months before or after the first. Nearer "
            "months take its place when six of them average within half a "
            "point of the first.",
            "The four forms of building are a modern method. Founder is read "
            "from the 1st house and the Sun, partner from the 7th and Venus, "
            "freelancer from the 3rd and Mars, side project from the 6th and "
            "Saturn. These planets belong to these houses in Phaladeepika "
            "15.17.",
            "Each form gets up to 3 points for the condition of its house "
            "lord, 3 if that lord is linked with the 10th lord, up to 2 for "
            "planets in the house, and up to 2 for its planet. For the side "
            "project, the 6th lord has to be linked with the 7th lord instead.",
            "The types of partners get 4 points for ruling the 7th house, 3 "
            "for sitting in it, 2 for sitting with its lord, 1 for an aspect "
            "to it, and 1 for being a natural friend of the lagna lord (Brihat "
            "Parashara Hora Shastra 3.55). The types themselves, the tasks and "
            "the kinds of customers are our own wording for today.",
            "The launch months use the good places of the Sun and Mercury from "
            "the Moon in Phaladeepika 26.2, measured by the share of the month "
            "they cover. The middle of each month counts for the dasha, "
            "Jupiter and Saturn.",
            "The limits: an old text cannot know today's professions, and a "
            "chart cannot see a market. An error of some minutes in the birth "
            "time can move the houses, and with them every result here. No "
            "study has shown that such a score predicts success.",
        ],
        table={"head": ["Planet", "Links with own business",
                        "Links with a job"], "rows": rows},
        rewrite=False,
    )


# --- Key points ------------------------------------------------------------

def main_sign(facts: dict, house: int) -> str:
    """Takes 7 for business or 6 for a job. Gives a rule with the most points.

    Gives "" if no rule of this side has a point.
    """
    rows = facts["business_rows"]
    key_planets = ("Mercury",)
    house_name = "the house of trade"
    if house == JOB_HOUSE:
        rows = facts["job_rows"]
        key_planets = ("Sun", "Saturn")
        house_name = "the house of daily work"

    # A planet's condition says less than a link, so a link is shown first if
    # both have the same points.
    links = [rows[1], rows[2], rows[4], rows[5], rows[6]]
    conditions = [rows[0], rows[3]]
    best = max(links + conditions, key=lambda row: row["points"])
    if best["points"] == 0:
        return ""
    if best is rows[0]:
        lord = facts["houses"][house]
        return (
            f"{with_the(lord['lord'])}, your {ordinal(house)} lord, is in "
            f"{lord['level']} condition"
        )
    if best is rows[3]:
        levels = {}
        for name in key_planets:
            levels[name] = facts["key_planets"][name]["level"]
        planet = max(key_planets, key=lambda name: LORD_POINTS[levels[name]])
        return (
            f"{with_the(planet)}, a key planet for it, is in {levels[planet]} "
            "condition"
        )
    if best is rows[2]:
        return f"{add_the(best['reason'])}, {house_name}"
    return add_the(best["reason"].split("; ")[0])


def change_point(facts: dict) -> list[str]:
    """Gives the key point on a change of the answer, or none without dashas.

    A change within NEAR_MONTHS is flagged as near, so that the reader knows
    that today's share is about these months more than about their nature.
    """
    periods = facts["periods"]
    if not periods:
        return []
    flips = find_flips(facts)
    if not flips:
        return [
            "The answer stays the same in every period up to "
            f"{periods[-1]['to']}.",
        ]
    first = flips[0]
    if months_until(facts, first) <= SOON_MONTHS:
        # The first key point tells this change already.
        if len(flips) > 1:
            return [
                f"The answer changes again in {flips[1]['from']}, when it "
                f"{TURN_WORDS[flips[1]['side']]}.",
            ]
        return [
            "After that change, the answer stays the same in every period up "
            f"to {periods[-1]['to']}.",
        ]
    if months_until(facts, first) <= NEAR_MONTHS:
        return [
            f"Within 18 months, from {first['from']} in the "
            f"{first['antar']} antardasha, the answer "
            f"{TURN_WORDS[first['side']]} ({first['percent']}% business).",
        ]
    when = f"in {first['from']}"
    if len(flips) > 1:
        when = f"first {when}"
    return [
        f"The answer changes {times_text(len(flips))} in ten years, {when}, "
        f"when it {TURN_WORDS[first['side']]}.",
    ]


def way_point(facts: dict) -> str:
    """Gives the key point on the four ways to build.

    When the chart does not lean to business, a form other than the side
    project is told as a style of running a project next to a job, so that
    the key points do not say "job" and "founder" as two answers.
    """
    best = best_ways(facts["ways"])
    points = best[0]["points"]
    style = style_of(best)
    kind = answer_kind(facts)
    lean = "your lean"
    if kind == "balanced":
        lean = "a balanced result"
    if kind == "serial" and best[0]["level"] != "light":
        light = (
            f"A side project is a light fit ({side_project(facts)['points']} "
            f"of {WAY_MOST})"
        )
        if " or " in style:
            return (
                f"{light}; {way_names(best)} lead the four forms with "
                f"{points}."
            )
        return (
            f"{light}, and a business of your own would run {style} "
            f"({points} of {WAY_MOST})."
        )
    if facts["side"] != "business" and best[0]["level"] != "light":
        if " or " in style:
            return (
                f"Of four ways to build, {way_names(best)} tie at {points} of "
                f"{WAY_MOST}; the form for {lean} is a side project."
            )
        if style:
            return (
                f"Beside a job you would run a project {style} ({points} of "
                f"{WAY_MOST}); the form that fits {lean} is a side project."
            )
        return (
            f"Of four ways to build, the side project fits best ({points} of "
            f"{WAY_MOST}), and it also fits {lean}."
        )
    if best[0]["level"] == "light":
        if len(best) == len(facts["ways"]):
            return (
                "All four ways to build are light fits in your chart, each "
                f"with {points} of {WAY_MOST}."
            )
        return (
            "All four ways to build are light fits in your chart; first "
            f"with {points} of {WAY_MOST}: {way_names(best)}."
        )
    if len(best) == 1:
        return (
            f"Of four ways to build, {way_names(best)} fits best, with "
            f"{points} of {WAY_MOST} points."
        )
    return (
        f"Of four ways to build, these lead with {points} of {WAY_MOST} "
        f"points: {way_names(best)}."
    )


def coming_words(period: dict) -> str:
    """Takes a period. Gives its result in words, with the side ahead
    first: "leans to business, 55% to 45%", "leans to a job, 58% to 42%" or
    "is balanced at 52% business to 48% job".
    """
    percent = period["percent"]
    if period["side"] == "business":
        return f"leans to business, {percent}% to {100 - percent}%"
    if period["side"] == "job":
        return f"leans to a job, {100 - percent}% to {percent}%"
    return f"is balanced at {percent}% business to {100 - percent}% job"


def today_words(facts: dict) -> str:
    """Gives today's result in words without numbers: "it leans to a job",
    "it clearly favours business" or "the two sides are about even".
    """
    if facts["side"] == "balanced":
        return "the two sides are about even"
    side, _, _ = leading_side(facts)
    if facts["clear"]:
        return f"it clearly favours {side}"
    return f"it leans to {side}"


def first_point(facts: dict) -> str:
    """Gives the first key point: the answer with both shares.

    When the answer changes within SOON_MONTHS, the coming answer leads with
    its shares, and today's result follows in words ("until then").
    """
    soon = near_flip(facts, SOON_MONTHS)
    if soon:
        return (
            f"From {soon['from']} your chart {coming_words(soon)}; until then "
            f"{today_words(facts)}."
        )
    if facts["side"] == "balanced":
        close = ", too close to call,"
        if facts["percent"] == 50:
            close = ","
        return (
            f"{hair_text(facts)}{close} so your answer is "
            f"{answer_form(facts)}."
        )
    side, share, other = leading_side(facts)
    gap = "a lean, not a wide gap"
    if facts["clear"]:
        gap = "a clear result"
    return (
        f"{side.capitalize()} is ahead with {share}%, and {other} has "
        f"{100 - share}%: {gap}."
    )


def low_words(timing: Timing) -> str:
    """Gives ", below our supportive mark" for a line whose strongest six
    months stay under 5.5, or "".
    """
    if average_of(timing, timing.best) < SUPPORTIVE:
        return ", below our supportive mark"
    return ""


def birth_point(facts: dict) -> str:
    """Gives the key point with the birth chart alone and today's share."""
    birth = facts["birth_percent"]
    if birth == facts["percent"]:
        return (
            f"Your birth chart alone gives the same {birth}% business, so the "
            "running dasha does not move your answer."
        )
    return (
        f"Your nature (birth chart alone) is {birth}% business; the running "
        f"dasha makes it {facts['percent']}% today."
    )


def window_points(facts: dict) -> list[str]:
    """Gives the key points on the strongest half-years of both paths.

    The same six months on both paths are told once, and the birth chart
    alone takes the free place. A line that reaches higher than that of the
    side the chart leans to is told in plain words.
    """
    business = facts["business_timing"]
    job = facts["job_timing"]
    if business.best.dates == job.best.dates:
        step = "good for a step such as a side project"
        if answer_kind(facts) == "serial":
            step = "the easiest time to switch paths"
        return [
            f"{business.best.dates} is your strongest half-year on both paths, "
            f"{step}.",
            birth_point(facts),
        ]
    high = higher_side(facts)
    own = (
        f"Strongest half-year for own business: {business.best.dates}"
        f"{low_words(business)}."
    )
    employed = (
        f"Strongest half-year for a job: {job.best.dates}{low_words(job)}."
    )
    if high == "business":
        own = (
            f"Your lean is a job, yet a business step is easiest from "
            f"{business.best.dates}, as a small side project."
        )
    elif high == "job":
        employed = (
            f"Your lean is business, yet a step in a job is easiest from "
            f"{job.best.dates}."
        )
    return [own, employed]


def key_points(facts: dict) -> list[str]:
    """Takes the facts. Gives the report in five or six short lines."""
    if facts["side"] == "balanced":
        partner = facts["partners"][0]["planet"]
        last = (
            f"A type of partner that may suit you: "
            f"{PARTNERS[partner].name.lower()}, read from {with_the(partner)}."
        )
    else:
        side, _, _ = leading_side(facts)
        house = BUSINESS_HOUSE
        if facts["side"] == "job":
            house = JOB_HOUSE
        last = f"This speaks for {side}: {main_sign(facts, house)}."
    points = [
        first_point(facts), *change_point(facts), *window_points(facts),
        way_point(facts),
    ]
    for line in [*maha_change_points(facts["book"]), last]:
        if len(points) < MOST_KEY_POINTS:
            points.append(line)
    return points


def focus_planets(facts: dict) -> list[dict]:
    """Takes the facts. Gives the planets to mark in the birth chart."""
    houses = facts["houses"]
    return pick_focus([
        (houses[BUSINESS_HOUSE]["lord"], "rules your 7th house of trade"),
        (houses[JOB_HOUSE]["lord"], "rules your 6th house of daily work"),
        ("Mercury", "is the planet of trade"),
        (houses[10]["lord"], "rules your 10th house of career"),
    ])


# --- Drawings --------------------------------------------------------------

# The seven rules once more, short enough for a drawing.
SHORT_RULES = (
    "Condition of the house lord", "Link with the 10th lord",
    "Planets in the house", "Condition of the key planets",
    "Key planets and the 10th house", "Link with the 11th lord",
    "Running dasha",
)


def rules_scene(facts: dict) -> dict:
    """Draws the points of both sides, one small box for each point.

    A job grows to the left and business to the right, as on the gauge and
    in the table. Boxes with only an edge are points that were possible.
    """
    tall = 44
    scene = Scene(26 + len(RULES) * tall + 30)
    scene.words(LEFT, 16, "Job", 15, bold=True, side="start")
    scene.words(310, 16, "Business", 15, bold=True, side="end")
    texts = []
    for number, (_, most) in enumerate(RULES):
        top = 26 + number * tall
        job = facts["job_rows"][number]["points"]
        business = facts["business_rows"][number]["points"]
        scene.words(160, top + 13, SHORT_RULES[number])
        for place in range(most):
            job_look = "soft"
            if place < job:
                job_look = "ink"
            scene.box(160 - 31 - place * 30, top + 20, 27, 14, job_look, 3,
                      "fade", number + place)
            business_look = "soft"
            if place < business:
                business_look = "marigold"
            scene.box(160 + 4 + place * 30, top + 20, 27, 14, business_look, 3,
                      "fade", number + place)
        scene.words(LEFT, top + 32, str(job), 15, bold=True, side="start")
        scene.words(310, top + 32, str(business), 15, bold=True, side="end")
        scene.line(160, top + 18, 160, top + 36, "line-ink", 1.5)
        texts.append(f"{SHORT_RULES[number]}: job {job}, business {business}")
    bottom = 26 + len(RULES) * tall
    scene.line(LEFT, bottom, 310, bottom, "line-ink", 1)
    scene.words(LEFT, bottom + 20, f"{facts['job']} of {MOST_POINTS}", 15,
                bold=True, side="start")
    scene.words(310, bottom + 20, f"{facts['business']} of {MOST_POINTS}", 15,
                bold=True, side="end")
    return scene.finish(
        "scores", "Where the points come from",
        "One box is one point. Filled boxes were given, boxes with only an "
        "edge were possible.", f"{'. '.join(texts)}.",
        legend=[
            ("ink", "A point for a job"), ("marigold", "A point for business"),
            ("soft", "A point that was possible"),
        ],
    )


def lines_scene(facts: dict) -> dict:
    """Draws the 60 months of both paths, one above the other, with the
    strongest and the next strongest stretch of each path.
    """
    business = facts["business_timing"]
    job = facts["job_timing"]
    count = len(business.months)
    wide = ROOM / count
    tall = 72  # of each of the two fields
    scene = Scene(234)
    fields = (("Support for own business", business, 26),
              ("Support for a job", job, 134))
    alt = []
    has_next = False
    for name, timing, top in fields:
        floor = top + tall
        scene.words(LEFT, top - 8, name, 14, bold=True, side="start")
        scene.box(LEFT, top, ROOM, tall, "paper")
        roles = path_roles(timing)
        for role, look in (("another", "pale"), ("strongest", "marigold")):
            if role not in roles:
                continue
            stretch = roles[role]["stretch"]
            scene.box(LEFT + stretch.first * wide, top, stretch.length * wide,
                      tall, look, 0, "fade", 3)
            alt.append(f"{name}: {roles[role]['name'].lower()} "
                       f"{stretch.dates}")
            has_next = has_next or role == "another"
        limit = floor - 5.5 * tall / 10
        scene.line(LEFT, limit, LEFT + ROOM, limit, "line-dots", 1.5)
        points = []
        for place, month in enumerate(timing.months):
            height = floor - month.score * tall / 10
            points.append((LEFT + place * wide, height))
            points.append((LEFT + (place + 1) * wide, height))
        scene.path(points, "line-ink", 2.5, move="trace", step=1)
        scene.line(LEFT, floor, LEFT + ROOM, floor, "line-ink", 1)
    bottom = 134 + tall
    for place, month in enumerate(business.months):
        if month.month.month != 1:
            continue
        x = LEFT + place * wide
        scene.line(x, bottom, x, bottom + 8, "line-ink", 1)
        if count - place >= 8:
            scene.words(x + 3, bottom + 16, str(month.month.year),
                        look="muted", side="start")
    place = max(facts["book"]["today"] - business.months[0].month, 0)
    x = LEFT + place * wide + 1
    for _, _, top in fields:
        scene.line(x, top, x, top + tall, "line-red", 2, "trace")
    legend = [("marigold", NAMES.strongest)]
    if has_next:
        legend.append(("pale", NAMES.another))
    legend += [("line-dots", "5.5, the supportive mark"), ("line-red", "Today")]
    return scene.finish(
        "lines", "Your two lines",
        f"From {business.months[0].month} to {business.months[-1].month}. The "
        "higher the line, the more support in that month.",
        f"{'. '.join(alt)}.", legend=legend,
    )


def compass_scene(facts: dict) -> dict:
    """Draws the four ways as a compass: the longer the arm, the more points."""
    scene = Scene(304)
    x, y = 160, 156
    longest = 88
    for points in (WAY_FAIR_FROM, WAY_CLEAR_FROM, WAY_MOST):
        scene.circle(x, y, points * longest / WAY_MOST, "line-soft", 1.5)
    best = best_ways(facts["ways"])
    corners = []
    texts = []
    for number, way in enumerate(facts["ways"]):
        # A way without points still needs a corner outside the middle.
        radius = max(way["points"], 0.5) * longest / WAY_MOST
        corners.append(point_at(x, y, radius, number * 90))
        texts.append(
            f"{WAYS[way['way']].name} {way['points']} of {WAY_MOST}"
        )
    scene.path(corners, "marigold", closed=True, move="fade", step=2)
    for angle in (0, 90):
        start = point_at(x, y, longest, angle)
        end = point_at(x, y, longest, angle + 180)
        scene.line(*start, *end, "line-ink", 1)
    for number, way in enumerate(facts["ways"]):
        if way in best:
            scene.line(x, y, *corners[number], "line-red", 4, "trace", 4)
        scene.circle(*corners[number], 6, "ink", 1, "pop", 5)
    # The names: top, right, bottom and left. Beside the compass there is only
    # room for one word in a line.
    places = ((160, 36, "middle"), (314, 152, "end"), (160, 276, "middle"),
              (6, 143, "start"))
    for way, (name_x, name_y, side) in zip(facts["ways"], places):
        lines = [WAYS[way["way"]].name]
        if side == "start":
            lines = lines[0].split(" ")
        for line in lines:
            scene.words(name_x, name_y, line, 14, bold=True, side=side)
            name_y += 18
        scene.words(name_x, name_y, f"{way['points']} of {WAY_MOST}", 14,
                    "muted", side=side)
    return scene.finish(
        "ways", "Your compass of four forms",
        f"The three rings stand for {WAY_FAIR_FROM}, {WAY_CLEAR_FROM} and "
        f"{WAY_MOST} points. Red shows where your needle points.",
        f"{', '.join(texts)}.",
        legend=[
            ("marigold", "Your points in the four forms"),
            ("line-red", "The form with the most points"),
        ],
    )


TASK_COLUMNS = (
    ("strong", "Yours", "marigold"), ("medium", "Practice", "field"),
    ("weak", "To share", "pale"),
)
TASK_ROW = 72  # units for one planet: its picture, its task and its name


def desk_scene(facts: dict) -> dict:
    """Draws the seven tasks in up to three fields: yours, practice and to
    share. A field without a planet is left out. Each planet carries its
    task and its name.
    """
    columns = []
    for level, name, look in TASK_COLUMNS:
        if planets_with(facts, level):
            columns.append((level, name, look))
    most = 1
    for level, _, _ in columns:
        most = max(most, len(planets_with(facts, level)))
    scene = Scene(40 + most * TASK_ROW + 8)
    texts = []
    # Fields of 100 units with 4 between them, in the middle of the width.
    start = (320 - (len(columns) * 104 - 4)) / 2
    for number, (level, name, look) in enumerate(columns):
        left = start + number * 104
        planets = planets_with(facts, level)
        scene.words(left + 50, 18, name, 15, bold=True)
        scene.box(left, 28, 100, most * TASK_ROW + 10, look, 8, "fade",
                  number)
        names = []
        for place, planet in enumerate(planets):
            top = 34 + place * TASK_ROW
            step = number * 2 + place
            scene.planet(planet, left + 50, top + 18, 32, "pop", step)
            scene.words(left + 50, top + 49, TASKS[planet].short)
            scene.words(left + 50, top + 65, planet, look="muted")
            names.append(f"{TASKS[planet].short} ({planet})")
        texts.append(f"{name}: {', '.join(names)}")
    return scene.finish(
        "tasks", "Who does what",
        "Each planet stands for one task. Its strength decides the field it "
        "stands in.", f"{'. '.join(texts)}.",
    )


def partners_scene(facts: dict) -> dict:
    """Draws the points of the seven types of partners as bars."""
    rows = []
    for place, row in enumerate(facts["partners"]):
        look = "field"
        if place < SHOWN_PARTNERS:
            look = "marigold"
        rows.append({
            "name": PARTNERS[row["planet"]].name, "value": row["points"],
            "text": points_word(row["points"]), "look": look,
            "planet": row["planet"],
        })
    return bars_scene(
        "fits", "Seven types of partners",
        "How closely each planet is linked with your 7th house. The yellow "
        "ones are described below, the grey ones are not.", rows,
        max(rows[0]["value"], 1),
    )


# The look of a month in the launch calendar, by its band for own business:
# the box and the letter in it.
LAUNCH_LOOKS = {
    "stronger": ("ink", "light"), "ordinary": ("field", "text"),
    "quieter": ("open", "text"),
}


def launch_scene(facts: dict) -> dict:
    """Draws five rows of twelve months, with the launch months marked.

    Each month has the band of its support for own business, measured
    against all the months of that line.
    """
    timing = facts["business_timing"]
    tall = 54
    wide = ROOM / 12
    scene = Scene(LAUNCH_YEARS * tall + 4)
    texts = []
    for number, year in enumerate(facts["launches"]):
        top = number * tall
        first = year["months"][0]["month"]
        last = year["months"][-1]["month"]
        best = year["best"]
        scene.words(
            LEFT, top + 16,
            f"{SHORT_MONTHS[first.month - 1]} {first.year} to "
            f"{SHORT_MONTHS[last.month - 1]} {last.year}",
            look="muted", side="start",
        )
        best_name = (
            f"{SHORT_MONTHS[best['month'].month - 1]} {best['month'].year}"
        )
        scene.words(310, top + 16, f"{best_name}: {best['points']}", 14,
                    bold=True, side="end")
        for place, month in enumerate(year["months"]):
            band = band_of(timing, month["support"])
            look, letter_look = LAUNCH_LOOKS[band]
            if month["points"] == best["points"]:
                look = "marigold"
                letter_look = "text"
            x = LEFT + place * wide
            scene.box(x + 1, top + 23, wide - 2, 23, look, 4, "fade", place)
            scene.words(x + wide / 2, top + 39,
                        SHORT_MONTHS[month["month"].month - 1][0], 13,
                        letter_look, bold=True)
        texts.append(f"{year['dates']}: {best['month']}, {best['points']}")
    return scene.finish(
        "launch", "Your launch calendar",
        "Each row is one year. Filled months are stronger for own business, "
        "grey ones ordinary and empty ones quieter, measured against your own "
        "months. Yellow marks the month with the most points.",
        f"{'. '.join(texts)}.",
        legend=[
            ("ink", "Stronger"), ("field", "Ordinary"), ("open", "Quieter"),
            ("marigold", "Launch month of the year"),
        ],
    )


# --- The whole report ------------------------------------------------------

def periods_graphic(facts: dict) -> list[dict]:
    """Gives the drawing with both shares in each coming period.

    A period that leans to business has a filled bar, one that leans to a
    job a red bar, and a balanced one a grey bar. These three looks are the
    same on the website and on paper.
    """
    look = {"business": "main", "balanced": "plain", "job": "below"}
    rows = []
    for period in facts["periods"]:
        rows.append({
            "name": f"{period['maha']} / {period['antar']}",
            "note": period["dates"],
            "value": period["percent"],
            "text": f"{100 - period['percent']}% job, "
                    f"{period['percent']}% business",
            "look": look[period["side"]],
        })
    if not rows:
        return []
    note = (
        "The line in the middle is 50%. A bar to the left leans towards a job, "
        "a bar to the right towards business. Bars from "
        f"{BALANCED_FROM}% to {BALANCED_TO}% are grey, because that counts as "
        "balanced. A lean to business is filled, a lean to a job red. The "
        "names are the planets of the mahadasha and the antardasha."
    )
    return [{
        "kind": "rows", "after": "changes",
        "title": "Job and business in each coming period",
        "note": note,
        "low": 0, "high": 100, "middle": 50, "rows": rows,
    }]


def one_wide_range(sections: list[dict]) -> None:
    """Takes the sections of the shared windows chapter. When the first tip
    names the nearest good stretch, the line "Support stays close to its
    highest from ..." leaves the "when" box of the windows section.

    The page then gives one wide range (the nearest good stretch) and one
    narrow one (the strongest stretch) instead of three that overlap. The
    paragraph above still explains the span.
    """
    for item in sections:
        if item["id"] != "when" or not item["helps"]:
            continue
        if "nearest good stretch" not in item["helps"][0]:
            continue
        kept = []
        for line in item["when"]:
            if not line.startswith("Support stays close to its highest"):
                kept.append(line)
        item["when"] = kept


def build_highlight(facts: dict) -> dict:
    """Gives the box at the top: the answer, how clear it is, and the birth
    chart alone next to today's share.

    A balanced result is answered with its form, a side project next to a
    job or one path at a time, and the line under it says which way it tips
    by a hair.
    """
    if facts["side"] == "balanced":
        return {
            "small": "Too close to call a lean, so your answer is",
            "big": capital(answer_form(facts).replace("next to", "beside")),
            "note": f"{hair_text(facts)}. {nature_line(facts)}",
        }
    small = "Your chart leans towards"
    if facts["clear"]:
        small = "Your chart clearly favours"
    return {
        "small": small,
        "big": "Business" if facts["side"] == "business" else "Job",
        "note": nature_line(facts),
    }


def build_text(facts: dict) -> dict:
    """Takes the facts. Gives the texts and drawings of the report."""
    percent = facts["percent"]
    # Far dasha turns are told once per book (turn_told).
    facts["told_turns"] = set()
    answer = [
        answer_section(facts), reasons_section(facts), scores_section(facts),
        section("steps", "How to use this result", IDEAS[answer_kind(facts)]),
    ]
    sides = [
        business_section(facts), job_section(facts), week_section(facts),
        style_section(facts), fields_section(facts),
    ]
    ways = [ways_section(facts)]
    for way in facts["ways"]:
        ways.append(way_section(facts, way))
    ways.append(tasks_section(facts))
    changes = [changes_section(facts)]
    next_periods = next_periods_section(facts)
    if next_periods:
        changes.append(next_periods)
    changes.append(lines_section(facts))
    by_period = periods_lines_section(facts)
    if by_period:
        changes.append(by_period)
    fits = [
        partners_section(facts), customers_section(facts),
        launch_section(facts),
    ]

    shared, shared_drawings = shared_chapters(facts["book"], HOW_SCORED)
    one_wide_range(shared["when"])
    sections = [
        *chapter("Your answer", answer), *shared["foundations"],
        *chapter("What each side looks like", sides),
        *chapter("Four ways to build", ways),
        *chapter("How the lean may change", changes), *shared["when"],
        *chapter(FITS, fits), *shared["planets"], *shared["houses"],
        *shared["year"], *shared["questions"],
        *remedies_chapter("business", facts["book"]),
        *chapter("How we worked this out", [method_section(facts)]),
    ]
    drawings = [
        rules_scene(facts), compass_scene(facts), desk_scene(facts),
        *periods_graphic(facts), lines_scene(facts), partners_scene(facts),
        launch_scene(facts), *shared_drawings,
    ]
    return {
        "highlight": build_highlight(facts),
        "key_points": key_points(facts),
        "focus": focus_planets(facts),
        "more_graphics": drawings,
        "graphic": {
            "kind": "scale",
            "left": {"name": "Job", "percent": 100 - percent,
                     "points": f"{facts['job']} of {MOST_POINTS} points"},
            "right": {"name": "Business", "percent": percent,
                      "points": f"{facts['business']} of {MOST_POINTS} points"},
            "middle_from": BALANCED_FROM, "middle_to": BALANCED_TO,
            "middle_name": "balanced",
        },
        "sections": sections,
    }


REPORT = ReportType(
    id="business",
    icon="scales",
    title="Business or Job Report",
    subtitle="Job or your own business: which way your chart leans, and when "
             "that could change",
    group="Career & Money",
    promise="Both paths scored side by side from your chart.",
    details="Seven rules checked for each path, the way your chart leans, "
            "four forms of building something of your own, and how both paths "
            "move over the next years.",
    calculated="the points of both sides, the percentages, the two scores of "
               "each month, the four forms, the partner types and launch "
               "months, and the planets, houses and dasha periods behind them",
    calculate=calculate,
    build_text=build_text,
    full_price=MIDDLE_PRICE,
    pages=59,  # the median of 9 random charts; the sample has 61
    graphics=18,
    inside=(
        "Job or business, as an honest percentage",
        "When the lean could change, with dates",
        "Founder, partner, freelancer or side project",
        "Both paths scored for 60 months",
        "Partner types, customers and launch months",
    ),
)
