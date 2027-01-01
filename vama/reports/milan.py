"""Paid report: Kundli Milan, the 36-guna match of two charts.

The points are worked out in vama/matching.py, which also names the sources.
This file adds the rest of the two charts and turns everything into text:

1. Mars in both charts, with the rules of vama/question_manglik.py.
2. The lagna, the Moon star, the 7th house, Venus, Jupiter, D9 and the
   running dashas of both, side by side.
2a. The ten poruthams of South India (vama/matching.py), as match or no
   match, without points, and Papasamyam and Dasa Sandhi (milan_south.py).
3. The months in which both charts support marriage. Each chart gets its own
   scores from marriage_months.py, and a month counts with the lower of the
   two, so both have to support it. Joining them like this is a modern method.
   The months are then named in the words of timing_words.py: stronger,
   ordinary or quieter, compared with the other common months.

The buyer's chart is the first argument. The partner's chart comes in the
details. Nothing about the partner is ever sent to an AI service: a section that
uses the partner's chart has rewrite=False. Birth details are never printed.

Two versions of the text exist, chosen by the optional order question
"ordered_by" (see vama_web/extras.py): "couple" (or no answer) speaks to one
of the two as "you" and of the other as "your partner"; "family" is written
for a parent or relative and speaks of "the bride" and "the groom". The answer
only chooses fixed wording: the two sections that an AI may rewrite are the
same in both versions, so the answer never reaches an AI service.

"Groom" and "bride" only say from which side the old tables are counted.
"""

import re
from datetime import datetime, timedelta, timezone

from .. import sky
from ..chart import Chart, moved_chart
from ..chart_rules import sign_of_planet
from ..constants import SIGN_LORDS, SIGNS
from ..dasha import pratyantardashas
from ..drawing import Scene, point_at
from ..matching import (
    AVERAGE_POINTS, BHAKOOT_RULES, BRIDE, GANA_GROUPS, GANA_WORDS, GROOM,
    MOST_POINTS, NADI_GROUPS, NADI_RULES, RAJJU_OF_STAR, TARA_BAD, USUAL_MARK,
    VASHYA_GROUPS, Koota, Match, MoonPlace, StarFit, match_charts, match_for,
    moon_place, place_of_pada, poruthams_for, star_count, star_fits, tara_of,
    website_gana_points, website_total,
)
from ..meanings.nakshatras import NAKSHATRA_MEANINGS
from ..meanings.signs import SIGN_MEANINGS
from ..navamsa import calculate_navamsa
from ..planet_rules import count_houses, friendship, join_words
from ..question_manglik import (
    CANCELLED, MILD, MILD_CANCELLED, NOT_MANGLIK, PRESENT, answer_manglik,
)
from ..spouse_timing import NODES, MonthScore, ordinal, score_months
from ..topic_timing import (
    WINDOW, ScoredMonth, Timing, find_timing, level_of, local_month,
    one_decimal,
)
from .base import (
    GROOM_AGE, MATCHING_PRICE, MINIMUM_AGE, ReportType, age_on, birthday_of,
    card, chapter, is_old_enough, pick_focus, section, start_with_the,
    with_the,
)
from ..meanings.transits import PASSING
from .book import (
    BAND_LOOKS, FITS, WHEN, area, capital, in_paragraphs, names_text,
    sign_name, stretch_part, strongest_text, year_chapter,
)
from .book_facts import (
    HELPFUL_FROM_MOON, book_facts, choose_planets, coming_pratyantars,
    day_text, house_visits, maha_changes, month_limits, next_times,
    planet_facts, running_periods, short_day,
)
from .marriage_months import marriage_link_texts, points_of
from .milan_south import SOUTH_CHAPTER, papa_section, sandhi_section
from .remedies import couple_chapter, person_reasons
from .scenes import bars_scene, slope_scene, timeline_scene, year_scene
from .timing_words import (
    NEAR_MONTHS, WAIT, average_of, band_in, band_of, bands, edge_line,
    from_to, full_name, inside_line, low_support_line, month_lead,
    nearest_is_listed,
    nearest_is_the_top, nearest_stretch, next_year_line, score_range, sooner_rival,
    span_is_wider, span_places, strongest_is_soon, wait_is_free,
    window_roles,
)
from .timing_words import number_text as score_text
from .topics.milan import (
    BHAKOOT_MEANINGS, EQUAL_BY_SIGN, FAMILY_HELPS, FAMILY_TOPIC, GANA_NATURES,
    GANA_PAIRS, MAITRI_LEVELS, MAITRI_MINDS, MOON_IN_HOUSE, MOON_SHARE,
    NADI_NATURES, NADI_PAIRS, NO_PORUTHAMS, PERIODS_OF_PARTNER,
    PORUTHAM_COMPARES, PORUTHAM_FACT_ONLY, PORUTHAM_LINES,
    SEVENTH_LORD_PLACES, SEVENTH_LORDS, TARA_HELPS, TARA_MEANINGS, TARA_WORDS,
    TOPIC, VARNA_ELEMENTS, VARNA_PAIRS, VASHYA_PAIRS, VASHYA_WORDS, WAYS,
    YONI_LEVELS, YONI_NATURES,
)

# The owner of this project asked for these two, word for word.
SUMMARY_SENTENCE = (
    "The score is a traditional summary, not a test of a relationship."
)
CONSENT = (
    "Never pressure or reject a person only because of a score or a dosha. "
    "Marriage needs the free consent of both adults."
)
# Words that only the sections about them may use.
DOSHA_WORDS = ("dosha", "doshas")
MARS_WORDS = (*DOSHA_WORDS, "Manglik")

YEARS = 7  # in the months of vama/spouse_timing.py
CLOSE_TO_AVERAGE = 2  # points
STARS_SHOWN = 6  # in each table of stars
MOST_RUNS = 4  # stretches of good months named in the text
JUPITER_YEARS = 4  # for the signs that are good from both Moons
MOST_STAYS = 2
MONTHS_BEFORE = 3  # the twelve month cards begin this long before the window
# A family that checks a proposal plans its first steps within a year or so:
# the month cards follow a stretch only if it opens within this many months.
CARDS_REACH = 12
NEAREST_NAME = "Nearest good common stretch"
SOON_DAYS = 7  # a running period that ends this soon is not shown
PADAS = 108  # all possible Moons: 27 stars of 4 padas
PARTS = 300  # short dasha periods looked at: more than the months of a book

# The two versions of the book (the order question "ordered_by").
COUPLE = "couple"
FAMILY = "family"

# Chapter titles of this report.
ANSWER = "Your answer"
FAMILY_ANSWER = "The answer"
STARTS = "Where the two charts start"
KOOTAS = "The eight kootas, one by one"
ASIDE = "What tradition sets aside"
SIDE_BY_SIDE = "Two charts, side by side"
INTEREST = "For interest only"
METHOD = "How we worked this out"

# The two sentences for a pair that shares one nadi, in a calm tone.
NADI_SAME_TEXT = "Two similar rhythms can tire at the same moments."
NADI_SAME_HELP = (
    "Agree beforehand who slows down first when both are stretched."
)


# --- Who is who ----------------------------------------------------------------

def voice_of(details: dict) -> str:
    """Takes the details of the order. Gives COUPLE or FAMILY.

    Only the answer "family" to the question "ordered_by" gives FAMILY. No
    answer, or "couple", gives the version that says "you".
    """
    answers = details.get("answers") or {}
    if answers.get("ordered_by") == "family":
        return FAMILY
    return COUPLE


def person(name: str, own: str, alone: str = "") -> dict:
    """Takes "the bride" and "the bride's". Gives the words for one person:
    "name" and "of", "Name" and "Of" for the start of a sentence, and
    "alone" for the end of a phrase ("not in yours"), which is "of" unless
    given.
    """
    return {
        "name": name, "Name": capital(name), "of": own, "Of": capital(own),
        "alone": alone or own,
    }


def people(voice: str, side: str) -> dict:
    """Takes the voice and the side of the buyer's chart. Gives the words
    for "you" (the buyer's chart), "partner" and the pair.

    The pair words: "two" ("the two of you"), "both" ("both of you"),
    "them" ("you"), and "pair" ("you two" or "the couple") for headings.
    """
    if voice == FAMILY:
        other = other_side(side)
        return {
            "you": person(f"the {side}", f"the {side}'s"),
            "partner": person(f"the {other}", f"the {other}'s"),
            "two": "the two of them", "both": "both of them",
            "them": "them", "pair": "the couple",
        }
    return {
        "you": person("you", "your", "yours"),
        "partner": person("your partner", "your partner's"),
        "two": "the two of you", "both": "both of you",
        "them": "you", "pair": "you two",
    }


def about(text: str, who: dict) -> str:
    """Takes a fixed line written about "your" chart. Gives it about the
    person in who: "Mars is in your 7th house" becomes "Mars is in the
    bride's 7th house". For "you" nothing changes.
    """
    text = re.sub(r"\byour\b", who["of"], text)
    return re.sub(r"\bYour\b", who["Of"], text)


# The family version speaks of the couple. These parts of the shared year
# chapter name the pair or the common months, so they are changed first.
FAMILY_WORDS = (
    ("for your marriage", "for the marriage"),
    ("your marriage", "the marriage"),
    ("Your marriage", "The marriage"),
    ("your strongest stretch", "the strongest common stretch"),
    ("Your strongest stretch", "The strongest common stretch"),
    ("your nearest good stretch", "the nearest good common stretch"),
    ("Your nearest good stretch", "The nearest good common stretch"),
    ("your best window", "the best common window"),
    ("Your stronger months", "The couple's stronger months"),
    ("your coming months", "the coming common months"),
    ("Your coming months", "The coming common months"),
    ("Your months", "The common months"),
    ("your months", "the common months"),
    ("your other months", "the other common months"),
    # Three lines of the Sun's passage (meanings/transits.py) speak to
    # "you" without "your".
    ("a good moment to show who you are", "a good moment to be seen"),
    ("the way you speak", "the way of speaking"),
    ("attention turns from yourself to the people you meet one to one",
     "attention turns to the people met one to one"),
    # The family version has no games or hobbies.
    ("a project, a game or a person", "a project or a person"),
)


def for_family(text: str, facts: dict) -> str:
    """Takes a text of the shared chapters, written to "you". Gives it for
    the family version: the pair's words first (FAMILY_WORDS), "for you"
    becomes "for the couple", and every other "your" names the chart of the
    buyer ("the bride's 5th house").
    """
    for old, new in FAMILY_WORDS:
        text = text.replace(old, new)
    text = re.sub(r"\bfor you\b", "for the couple", text)
    return about(text, facts["who"]["you"])


# The months of the shared year chapter are the common months of both
# charts, so these lines name them so in both versions.
COMMON_WORDS = (
    ("Your score changes when a dasha period or Jupiter or Saturn changes",
     "The common score changes when a dasha period of either chart or "
     "Jupiter or Saturn changes"),
    ("your strongest stretch", "your strongest common stretch"),
)


def common_words(text: str, facts: dict) -> str:
    """Takes a text of the shared year chapter. Gives it with COMMON_WORDS
    changed, and in the family version also with for_family.
    """
    for old, new in COMMON_WORDS:
        text = text.replace(old, new)
    # The dasha periods of the month cards are those of the buyer's chart.
    text = text.replace(
        ", in the antardasha of", f", in {facts['who']['you']['of']} "
        "antardasha of"
    )
    if facts["voice"] == FAMILY:
        text = for_family(text.replace("your strongest common stretch",
                                       "your strongest stretch"), facts)
    return text


def change_texts(value, facts: dict):
    """Takes a section, a drawing or a part of one. Gives it with every text
    changed by common_words. Numbers and other values stay as they are.
    """
    if isinstance(value, str):
        return common_words(value, facts)
    if isinstance(value, list):
        return [change_texts(item, facts) for item in value]
    if isinstance(value, tuple):
        return tuple(change_texts(item, facts) for item in value)
    if isinstance(value, dict):
        changed = {}
        for key, item in value.items():
            # Ids, looks and shapes are names for the program, not words.
            if key in ("id", "after", "look", "kind", "shape", "planet",
                       "move", "side"):
                changed[key] = item
            else:
                changed[key] = change_texts(item, facts)
        return changed
    return value


def other_side(side: str) -> str:
    """Takes "bride" or "groom". Gives the other one."""
    if side == BRIDE:
        return GROOM
    return BRIDE


# --- Calculation: the months of both -----------------------------------------

def own_scores(chart: Chart, now: datetime) -> dict:
    """Takes one chart. Gives its months and the points of each, 0 to 10."""
    months = score_months(chart, now)
    points = []
    for month in months:
        points.append(points_of(month))
    return {"months": months, "points": points}


def join_months(first: dict, second: dict) -> list[ScoredMonth]:
    """Takes the scores of two people. Gives the months they have together.

    A month counts with the lower score of the two. So it is only supportive
    if it is supportive in both charts.
    """
    joined = []
    for place, month in enumerate(first["months"]):
        score = min(first["points"][place], second["points"][place])
        joined.append(ScoredMonth(month.month, score, level_of(score)))
    return joined


def average(scores: list[float]) -> float:
    """Takes some scores. Gives their average with one decimal."""
    return one_decimal(sum(scores) / len(scores))


def year_blocks(joined: list[ScoredMonth], you: dict, partner: dict) -> list:
    """Takes the joined months. Gives seven blocks of twelve months."""
    blocks = []
    for number in range(YEARS):
        start = number * 12
        inside = joined[start:start + 12]
        scores = []
        good = 0
        for month in inside:
            scores.append(month.score)
            if month.level == "good":
                good += 1
        blocks.append({
            "number": number + 1,
            "dates": f"{inside[0].month} to {inside[-1].month}",
            "you": average(you["points"][start:start + 12]),
            "partner": average(partner["points"][start:start + 12]),
            "together": average(scores),
            "good_months": good,
        })
    return blocks


def good_runs(joined: list[ScoredMonth]) -> list[dict]:
    """Gives every unbroken run of months that both charts support."""
    runs = []
    previous_good = False
    for month in joined:
        if month.level != "good":
            previous_good = False
            continue
        if previous_good:
            runs[-1]["last"] = month.month
            runs[-1]["length"] += 1
        else:
            runs.append({
                "first": month.month, "last": month.month, "length": 1,
            })
        previous_good = True
    return runs


def equal_windows(timing: Timing) -> list[str]:
    """Gives other six months with the same total as the best ones.

    None of them overlaps with the best window or with each other.
    """
    months = timing.months
    totals = []
    for start in range(len(months) - WINDOW + 1):
        total = 0
        for month in months[start:start + WINDOW]:
            total += month.score
        totals.append(round(total, 1))
    best = timing.best.first
    found = []
    last = best
    for start in range(best + WINDOW, len(totals)):
        if totals[start] == totals[best] and start - last >= WINDOW:
            end = months[start + WINDOW - 1].month
            found.append(f"{months[start].month} to {end}")
            last = start
    return found


def lower_side(you: dict, partner: dict, first: int = 0,
               length: int | None = None) -> dict:
    """Counts in how many months each of the two has the lower score.

    first and length limit the count to some months, such as one window.
    """
    if length is None:
        length = len(you["points"])
    counts = {"you": 0, "partner": 0, "equal": 0}
    pairs = zip(you["points"][first:first + length],
                partner["points"][first:first + length])
    for own, other in pairs:
        if own < other:
            counts["you"] += 1
        elif other < own:
            counts["partner"] += 1
        else:
            counts["equal"] += 1
    return counts


def window_reasons(months: list[MonthScore], first: int,
                   length: int = WINDOW) -> dict:
    """Takes one person's months and a window. Gives what acts in it.

    "lords" are the pairs of running dasha planets, "transits" what Jupiter and
    Saturn do, in the words of vama/spouse_timing.py.
    """
    lords = []
    transits = []
    for month in months[first:first + length]:
        if month.lords is not None and month.lords not in lords:
            lords.append(month.lords)
        for text in month.transits.values():
            if text not in transits:
                transits.append(text)
    return {"lords": lords, "transits": transits}


ROLE_ORDER = ("strongest", "another", "quiet", "least")


def sooner_line(facts: dict) -> list[str]:
    """Gives a line for the dates of the short answer when a stretch comes
    before the strongest one and scores almost as high (sooner_rival), or
    nothing.

    The strongest stretch is named first in every list. In about one pair
    in four another six months come within half a point of it years
    sooner, and a couple should not read the later date as the one to wait
    for. The line has no "you": the family version prints it too.
    """
    rival = sooner_rival(facts["timing"])
    if rival is None:
        return []
    return [
        f"{rival.start} to {rival.end} scores almost as high and comes "
        f"first, so there is no need to wait for {WAIT}."
    ]


def strongest_first(roles: list[dict]) -> list[dict]:
    """Takes the named windows in date order. Gives them in the order of
    ROLE_ORDER: the strongest stretch first, then the next strongest, then
    the quietest, so that a list never names "Next strongest" above
    "Strongest".
    """
    return sorted(roles, key=lambda role: ROLE_ORDER.index(role["role"]))


def exact_mean(mean: float) -> float:
    """Takes an average. Gives it without the tiny errors of adding floats
    (8.549999999 becomes 8.55), so that two averages of the same months
    round to the same tenth.
    """
    return round(mean, 6)


def common_average(facts: dict, stretch) -> float:
    """Takes a window. Gives the average of its common scores (exact_mean)."""
    return exact_mean(average_of(facts["timing"], stretch))


def window_side(scores: dict, stretch) -> dict:
    """Takes one person's scores and a window. Gives the average of that
    person in the window, and its band in that person's own range.

    The average is made like the common one (exact_mean) and rounded to
    one decimal only in the text, so that the common average never reads
    higher than the lower chart's.
    """
    points = scores["points"]
    inside = points[stretch.first:stretch.first + stretch.length]
    mean = exact_mean(sum(inside) / len(inside))
    return {
        "average": mean,
        "band": band_in(min(points), max(points), mean),
        "reasons": window_reasons(scores["months"], stretch.first,
                                  stretch.length),
    }


def window_facts(roles: list[dict], you: dict, partner: dict) -> list[dict]:
    """Takes the named windows. Gives for each of them what both charts do
    in it: {"role", "you", "partner", "lower"}.
    """
    found = []
    for role in roles:
        stretch = role["stretch"]
        found.append({
            "role": role,
            "you": window_side(you, stretch),
            "partner": window_side(partner, stretch),
            "lower": lower_side(you, partner, stretch.first, stretch.length),
        })
    return found


# --- Calculation: one person -------------------------------------------------

def seventh_facts(chart: Chart, now: datetime, last) -> dict:
    """Takes a chart. Gives its 7th house, the lord and the planets in it."""
    sign = (chart.lagna.point.sign_index + 6) % 12
    lord = SIGN_LORDS[sign]
    inside = []
    for name, placement in chart.planets.items():
        if placement.house == 7:
            inside.append(name)
    return {
        "sign": SIGNS[sign], "lord": lord, "planets": inside,
        "lord_facts": planet_facts(chart, lord, now, last),
        "visits": house_visits(chart, 7, now, last),
    }


def clock_time(now: datetime) -> datetime:
    """Gives the moment at which the running periods of the book are read:
    SOON_DAYS after now. A period that ends within that week is over by the
    time the book is read, so the one that follows it is shown instead.
    """
    return now + timedelta(days=SOON_DAYS)


def soon_end(chart: Chart, planet: str, now: datetime):
    """Gives the end of a period of the planet (maha, antar or
    pratyantardasha) that runs now and ends within SOON_DAYS, or None.
    """
    running = chart.dasha.at(now)
    if running is None:
        return None
    maha, antar = running
    periods = [maha, antar]
    for part in pratyantardashas(maha, antar, chart.dasha.year_days):
        if part.contains(now):
            periods.append(part)
    soon = clock_time(now)
    ends = [period.end for period in periods
            if period.lord == planet and period.end <= soon]
    if not ends:
        return None
    return min(ends)


def fresh_times(chart: Chart, planet: str, now: datetime, last) -> list[str]:
    """Gives the dasha lines of a planet (next_times), without a period
    that ends within SOON_DAYS: the next period of the planet is named
    instead.
    """
    moment = now
    end = soon_end(chart, planet, moment)
    while end is not None:
        moment = end + timedelta(seconds=1)
        end = soon_end(chart, planet, moment)
        if end is not None and end > clock_time(now):
            end = None
    return next_times(chart, planet, moment, last)


def person_facts(chart: Chart, now: datetime, last) -> dict:
    """Takes a chart. Gives what the report compares, besides the points.

    last is the last month of the report, so that every date lies inside
    the months of the book.
    """
    moon = moon_place(chart)
    links = marriage_link_texts(chart)
    planets = []
    for name in choose_planets(chart, TOPIC, links):
        planets.append(planet_facts(chart, name, now, last))
    star_lord = NAKSHATRA_MEANINGS[moon.star_name].lord
    lagna = chart.lagna.point.sign_index
    lagna_lord = SIGN_LORDS[lagna]
    venus = planet_facts(chart, "Venus", now, last)
    venus["times"] = fresh_times(chart, "Venus", now, last)
    jupiter = planet_facts(chart, "Jupiter", now, last)
    jupiter["times"] = fresh_times(chart, "Jupiter", now, last)
    return {
        "moon": moon,
        "lagna": lagna,
        "lagna_lord": planet_facts(chart, lagna_lord, now, last),
        "moon_lord_times": fresh_times(chart, moon.lord, now, last),
        "star_lord": star_lord,
        "star_lord_times": fresh_times(chart, star_lord, now, last),
        "mars_times": fresh_times(chart, "Mars", now, last),
        "mars": answer_manglik(chart),
        "mars_house": chart.planets["Mars"].house,
        "seventh": seventh_facts(chart, now, last),
        "d9_lagna": SIGNS[calculate_navamsa(chart).lagna_sign_index],
        "venus": venus,
        "jupiter": jupiter,
        "planets": planets,
        # The periods as they stand a week from now (clock_time), so that
        # none of them is over by the time the book is read.
        "running": running_periods(chart, clock_time(now)),
    }


def jupiter_for_both(
    chart: Chart, partner: Chart, now: datetime
) -> list[dict]:
    """Finds when Jupiter stands in a good sign from both Moons.

    The good places are the 2nd, 5th, 7th, 9th and 11th (Phaladeepika 26.2).
    Asking for both Moons at once is a modern way of reading it.
    """
    own = sign_of_planet(chart, "Moon")
    other = sign_of_planet(partner, "Moon")
    found = []
    end = now + timedelta(days=JUPITER_YEARS * 365.25)
    for stay in sky.stays("Jupiter", now, end):
        from_own = count_houses(own, stay.sign_index)
        from_other = count_houses(other, stay.sign_index)
        good = HELPFUL_FROM_MOON["Jupiter"]
        if from_own not in good or from_other not in good:
            continue
        found.append({
            "sign": SIGNS[stay.sign_index],
            "from_own": from_own, "from_other": from_other,
            "runs_now": stay.start <= now,
            "start": day_text(chart, stay.start),
            "end": day_text(chart, stay.end),
            "open_end": stay.end >= end,
        })
    return found


def partner_totals(own: MoonPlace, side: str) -> list[float]:
    """Takes a Moon and its side. Gives the totals that all 108 possible
    partner Moons (star and pada) would give with it.
    """
    totals = []
    for star in range(27):
        for pada in range(1, 5):
            other = place_of_pada(star, pada)
            totals.append(match_for(own, other, side).total)
    return totals


def share_below(totals: list[float], total: float) -> int:
    """Takes the totals of partner_totals and this pair's total. Gives the
    share of those totals that are lower, in percent.
    """
    lower = 0
    for other in totals:
        if other < total:
            lower += 1
    return round(100 * lower / PADAS)


def card_window(timing: Timing, roles: list[dict], today) -> dict | None:
    """Gives the window that the twelve month cards are placed around, as a
    role ({"role", "name", "stretch"}), or None for the next twelve months.

    The strongest common stretch, if it opens within CARDS_REACH months.
    A family that checks a proposal now plans the first steps within a
    year or so, so a strongest stretch further away gives way to the next
    strongest stretch, or else the nearest good common stretch, if one of
    them opens within CARDS_REACH months. With none of them, the cards show
    the next twelve months.
    """
    for role in roles:
        if role["role"] == "strongest":
            if role["stretch"].start - today <= CARDS_REACH:
                return role
    for role in roles:
        if role["role"] == "another":
            if role["stretch"].start - today <= CARDS_REACH:
                return role
    near = nearest_stretch(timing, today)
    if near is not None:
        return {"role": "nearest", "name": NEAREST_NAME, "stretch": near}
    return None


def year_start(chart: Chart, now: datetime, window: dict | None):
    """Takes the window of card_window. Gives the first month of the twelve
    month cards: three months before that window, or None (from today) if
    there is no such window or that month is not later than this month.
    """
    if window is None:
        return None
    start = window["stretch"].start + (-MONTHS_BEFORE)
    if start - local_month(chart, now) > 0:
        return start
    return None


def calculate(chart: Chart, now: datetime, details: dict) -> dict:
    """Takes the buyer's chart, the time and the partner. Gives all facts.

    details is {"chart": the partner's Chart, "buyer_is": "groom" or "bride",
    "answers": {"ordered_by": "couple" or "family"}}; the answers may be
    missing.
    """
    partner = details["chart"]
    side = details["buyer_is"]
    if not is_old_enough(partner, now):
        raise ValueError(f"The partner has to be over {MINIMUM_AGE} too")
    voice = voice_of(details)
    topic = TOPIC
    if voice == FAMILY:
        topic = FAMILY_TOPIC

    # Both lists of months begin with the next month at the buyer's birth
    # place, as in the chapter about the year ahead.
    local_now = now.astimezone(chart.local_time.tzinfo)
    you_months = own_scores(chart, local_now)
    partner_months = own_scores(partner, local_now)
    joined = join_months(you_months, partner_months)
    timing = find_timing(joined)
    last = timing.months[-1].month
    roles = strongest_first(window_roles(timing, topic.names))

    you = person_facts(chart, now, last)
    other = person_facts(partner, now, last)
    match = match_charts(chart, partner, side)
    totals = partner_totals(you["moon"], side)
    cards_around = card_window(timing, roles, local_month(chart, now))
    book = book_facts(
        chart, now, topic, timing, marriage_link_texts(chart),
        year_start(chart, now, cards_around),
    )
    return {
        "match": match,
        "website_total": website_total(match),
        "clock_rows": clock_rows(chart, partner, side),
        "website_gana": website_gana_points(match.bride, match.groom),
        "side": side,
        "voice": voice,
        "who": people(voice, side),
        "now": now,
        "you": you,
        "partner": other,
        "jupiter": jupiter_for_both(chart, partner, now),
        "timing": timing,
        "roles": roles,
        "cards_around": cards_around,
        "windows": window_facts(roles, you_months, partner_months),
        "points_you": you_months["points"],
        "points_partner": partner_months["points"],
        "blocks": year_blocks(joined, you_months, partner_months),
        "runs": good_runs(joined),
        "equal": equal_windows(timing),
        "lower": lower_side(you_months, partner_months),
        "maha_partner": maha_changes(partner, now, timing),
        # The two charts and their coming short periods, for the month
        # cards (pair_month_card).
        "charts": {"you": chart, "partner": partner},
        "parts": {
            "you": coming_pratyantars(chart, now, PARTS),
            "partner": coming_pratyantars(partner, now, PARTS),
        },
        "poruthams": poruthams_for(you["moon"], other["moon"], side),
        "share_below": share_below(totals, match.total),
        "total_range": (min(totals), max(totals)),
        # The partner is counted from the other side of the tables.
        "fits_you": star_fits(you["moon"], side),
        "fits_partner": star_fits(other["moon"], other_side(side)),
        "book": book,
    }


# --- Small words -------------------------------------------------------------

def number_text(points: float) -> str:
    """Takes 24.5 or 8.0. Gives "24.5" or "8"."""
    return f"{points:g}"


def points_tag(koota: Koota) -> str:
    """Takes a koota. Gives "1.5 of 3 points"."""
    word = "points"
    if koota.most == 1:
        word = "point"
    return f"{number_text(koota.points)} of {koota.most} {word}"


def share_of(koota: Koota) -> str:
    """Takes a koota. Gives "full", "some" or "none"."""
    if koota.points == koota.most:
        return "full"
    if koota.points > 0:
        return "some"
    return "none"


def koota_names(kootas: list[Koota]) -> str:
    """Takes kootas. Gives "Yoni, Gana and Nadi"."""
    names = []
    for koota in kootas:
        names.append(koota.name)
    return join_words(names)


def leading_kootas(match: Match) -> list[Koota]:
    """Takes the match. Gives the koota with the most points.

    If several have the same highest points, all of them are given, so that
    equal results are called equal.
    """
    highest = 0
    for koota in match.kootas:
        if koota.points > highest:
            highest = koota.points
    leads = []
    for koota in match.kootas:
        if koota.points == highest:
            leads.append(koota)
    return leads


def weakest_kootas(match: Match) -> list[Koota]:
    """Gives the kootas with the smallest share of their points, all of
    them if several share it.
    """
    lowest = min(koota.points / koota.most for koota in match.kootas)
    weak = []
    for koota in match.kootas:
        if koota.points / koota.most == lowest:
            weak.append(koota)
    return weak


def by_share(facts: dict) -> dict[str, list[Koota]]:
    """Gives the eight kootas in three groups: "full", "some" and "none"."""
    groups = {"full": [], "some": [], "none": []}
    for koota in facts["match"].kootas:
        groups[share_of(koota)].append(koota)
    return groups


def pair_key(first: str, second: str) -> tuple[str, str]:
    """Takes two names. Gives them in alphabetical order, as in the tables."""
    if first <= second:
        return first, second
    return second, first


def ordered_key(first: str, second: str, order: tuple) -> tuple[str, str]:
    """Takes two groups. Gives them in the order of the given list."""
    if order.index(first) <= order.index(second):
        return first, second
    return second, first


# First words that may lose their capital after a colon. Names of planets,
# stars and signs keep it.
SMALL_STARTS = (
    "The", "A", "An", "It", "Its", "This", "These", "Each", "In", "From",
    "One", "Your", "They", "Both", "Two", "Some", "Many", "Such", "Next",
)


def lower_first(words: str) -> str:
    """Takes words. Gives them with a small first letter, unless they begin
    with a name, such as "Mars has a short period".
    """
    first = words.split(" ", 1)[0]
    if first not in SMALL_STARTS:
        return words
    return words[0].lower() + words[1:]


def times_for(who: dict, lines: list[str]) -> list[str]:
    """Takes a person and dasha lines. Says whose they are."""
    texts = []
    for line in lines:
        texts.append(f"{who['Name']}: {lower_first(line)}")
    return texts


def lords_text(pairs: list[tuple[str, str]]) -> str:
    """Takes dasha pairs. Gives "Venus within Saturn, and then ..."."""
    names = []
    for maha, antar in pairs:
        if maha == antar:
            names.append(f"{with_the(antar)} in its own mahadasha")
        else:
            names.append(f"{with_the(antar)} within {with_the(maha)}")
    return ", and then ".join(names)


def area_of(house: int) -> str:
    """Takes a house. Gives the side of life it stands for in this book:
    the 7th is "marriage and partnership".
    """
    return TOPIC.areas.get(house, area(house))


def helps_for(facts: dict, koota: Koota, couple_help: str) -> str:
    """Takes a koota and its tip for the couple. Gives the tip of the
    version: for the family version, a tip for the families.
    """
    if facts["voice"] == FAMILY:
        return FAMILY_HELPS[koota.id][share_of(koota)]
    return couple_help


def chapter_title(facts: dict, couple_title: str, family_title: str) -> str:
    """Gives the chapter title of the version."""
    if facts["voice"] == FAMILY:
        return family_title
    return couple_title


# --- Your answer -------------------------------------------------------------

def compare_with_average(total: float) -> str:
    """Takes the total. Says how it stands to the average of all pairs."""
    if total >= AVERAGE_POINTS + CLOSE_TO_AVERAGE:
        return f"above the average of {AVERAGE_POINTS}"
    if total <= AVERAGE_POINTS - CLOSE_TO_AVERAGE:
        return f"below the average of {AVERAGE_POINTS}"
    return f"close to the average of {AVERAGE_POINTS}"


def mark_place(total: float) -> str:
    """Takes the total. Gives "above", "on" or "below" the mark of 18."""
    if total > USUAL_MARK:
        return "above"
    if total == USUAL_MARK:
        return "exactly on"
    return "below"


def total_meaning(total: float) -> str:
    """Takes the total. Says what it tells and what it does not tell."""
    if total >= AVERAGE_POINTS + CLOSE_TO_AVERAGE:
        return (
            "The two Moons agree in many of the eight old questions. This can "
            "feel like an easy start. It does not replace the talks, the "
            "patience and the kindness that every couple needs."
        )
    if total >= USUAL_MARK:
        return (
            "The two Moons agree in some of the eight old questions and "
            "differ in others. That is the most common picture of all, and it "
            "shows quite precisely where to listen more closely."
        )
    return (
        "The two Moons differ in several of the eight old questions. A "
        "difference is something for the two to know about each other, and "
        "the chapters below say where it may show. Affection, respect and the "
        "will to stay are not among the eight questions."
    )


def zero_sentence(facts: dict) -> str:
    """Says which of Nadi and Bhakoot have no points, and what tradition says.

    These two carry 15 of the 36 points, so families ask about them first.
    """
    match = facts["match"]
    if match.find("nadi").points == 0 and match.find("bhakoot").points == 0:
        if len(match.set_aside) == 2:
            return (
                "Nadi and Bhakoot both give no points. An old rule sets each "
                "of them aside."
            )
        if not match.set_aside:
            return (
                "Nadi and Bhakoot both give no points, and none of the old "
                "rules we use sets this aside."
            )
    texts = []
    for koota_id in ("nadi", "bhakoot"):
        koota = match.find(koota_id)
        if koota.points > 0:
            continue
        if match.rule_for(koota_id) is not None:
            texts.append(
                f"{koota.name} gives no points, and an old rule sets this "
                "aside."
            )
        else:
            texts.append(
                f"{koota.name} gives no points, and none of the old rules we "
                "use sets this aside."
            )
    if not texts:
        return (
            "Nadi and Bhakoot, the two kootas with the most weight, both have "
            "their full points."
        )
    return " ".join(texts)


def open_zero(facts: dict) -> bool:
    """True if Nadi or Bhakoot has 0 points and no rule sets it aside."""
    match = facts["match"]
    for koota_id in ("nadi", "bhakoot"):
        if match.find(koota_id).points == 0 and \
                match.rule_for(koota_id) is None:
            return True
    return False


def wider_point(facts: dict) -> str:
    """Gives the key point for a total below 18 with a 0 in Nadi or Bhakoot
    that no rule sets aside, or "". It says the same as wider_view in fewer
    words, because a key point never repeats a sentence of the book.
    """
    if not wider_view(facts):
        return ""
    return (
        "Below 18, many families read both whole charts; the chapter "
        f"\"{SIDE_BY_SIDE}\" does that."
    )


def wider_view(facts: dict) -> str:
    """Gives the line for a total below 18 with a 0 in Nadi or Bhakoot that
    no rule sets aside, or "". It names a chapter, not a page, because the
    pages differ between the PDF, the phone PDF and the website.
    """
    if facts["match"].total >= USUAL_MARK or not open_zero(facts):
        return ""
    return (
        "Below 18, many families read the whole charts side by side; the "
        f"chapter \"{SIDE_BY_SIDE}\" shows that wider view."
    )


def website_line(facts: dict) -> str:
    """Gives the sentence about the Gana table of other apps for this pair,
    or "" when it gives the same points.
    """
    ours = facts["match"].find("gana").points
    theirs = facts["website_gana"]
    if ours == theirs:
        return ""
    return (
        "Some apps read Gana from another table, the one in the open-source "
        f"program PyJHora. It gives {number_text(theirs)} here instead of "
        f"{number_text(ours)}, so with that one change their total would "
        f"read {number_text(facts['website_total'])}. Apps can differ in "
        f"other kootas too; the chapter \"{METHOD}\" says why."
    )


def total_line(facts: dict) -> str:
    """Gives the first fixed line: the total against 18 and 20.8."""
    total = facts["match"].total
    return (
        f"{number_text(total)} of {MOST_POINTS}: {mark_place(total)} the "
        f"usual mark of {USUAL_MARK}, and {compare_with_average(total)}."
    )


def heavy_line(facts: dict) -> str:
    """Gives the second fixed line: Nadi and Bhakoot, and the weakest koota.

    It never says "dosha", so it may stand in the key points.
    """
    match = facts["match"]
    nadi = match.find("nadi")
    bhakoot = match.find("bhakoot")
    zeros = [koota for koota in (nadi, bhakoot) if koota.points == 0]
    aside = [rule.koota for rule in match.set_aside]
    if not zeros:
        start = "Nadi and Bhakoot have their full points"
    elif len(zeros) == 2:
        start = "Nadi and Bhakoot have 0 points"
        if len(aside) == 2:
            start += ", both set aside by old rules"
        elif aside:
            start += "; an old rule sets one of them aside"
        else:
            start += " that no old rule sets aside"
    else:
        zero = zeros[0]
        full = bhakoot if zero is nadi else nadi
        start = f"{zero.name} has 0 points"
        if zero.id in aside:
            start += ", set aside by an old rule"
        else:
            start += " that no old rule sets aside"
        start += f", {full.name} its full {full.most}"
    # Kootas at 0 besides Nadi and Bhakoot, else the weakest share, always
    # with their points.
    others = [koota for koota in weakest_kootas(match) if koota not in zeros]
    ending = ""
    if zeros and len(others) == 1:
        ending = f"; {others[0].name} has 0 of {others[0].most} too"
    elif zeros and others:
        ending = f"; also at 0: {points_names(others)}"
    elif len(others) == 1:
        ending = f"; the weakest koota is {points_name(others[0])}"
    elif others:
        ending = f"; the weakest are {points_names(others)}"
    # Families often talk first about the koota that loses the most points,
    # so it is named too when it is not among the weakest.
    losing = most_lost(match)
    if not zeros and losing is not None and losing not in others:
        lost = losing.most - losing.points
        if all(lost > koota.most - koota.points for koota in others):
            ending += (
                f"; {losing.name} loses the most points, "
                f"{number_text(losing.points)} of {losing.most}"
            )
    line = f"{start}{ending}."
    if len(line) > 120:
        return f"{start}."
    return line


def points_name(koota: Koota) -> str:
    """Takes a koota. Gives "Vashya, 0 of 2"."""
    return f"{koota.name}, {number_text(koota.points)} of {koota.most}"


def points_names(kootas: list[Koota]) -> str:
    """Takes kootas. Gives "Yoni (0 of 4) and Gana (0 of 6)"."""
    names = []
    for koota in kootas:
        names.append(
            f"{koota.name} ({number_text(koota.points)} of {koota.most})"
        )
    return join_words(names)


def most_lost(match: Match):
    """Gives the koota that loses the most points, or None when two or more
    lose the same most, or when none loses any.
    """
    highest = max(koota.most - koota.points for koota in match.kootas)
    losing = [koota for koota in match.kootas
              if koota.most - koota.points == highest]
    if highest == 0 or len(losing) > 1:
        return None
    return losing[0]


MARS_SHORT = {True: "counts", False: "does not count"}


def mars_line(facts: dict) -> str:
    """Gives the third fixed line: Mars (Mangal) in both charts, after the
    usual exceptions. It names the chapter where the details are.
    """
    who = facts["who"]
    you = MARS_COUNTS[facts["you"]["mars"]["level"]]
    partner = MARS_COUNTS[facts["partner"]["mars"]["level"]]
    if you and partner:
        state = "counts in both charts"
    elif you:
        state = f"counts in {who['you']['of']} chart, not in {who['partner']['of']}"
    elif partner:
        state = f"counts in {who['partner']['of']} chart, not in {who['you']['alone']}"
    else:
        state = "counts in neither chart"
    return f"Mangal (Mars), after the usual exceptions, {state}."


def groom_age_lines(facts: dict) -> list[str]:
    """Gives one line when the groom is too young to marry in India on the
    day of the report, with the day from which he can. Otherwise nothing.
    """
    key = "you" if facts["side"] == GROOM else "partner"
    chart = facts["charts"][key]
    born = chart.local_time.date()
    today = facts["now"].astimezone(chart.local_time.tzinfo).date()
    age = age_on(born, today)
    if age >= GROOM_AGE:
        return []
    who = facts["who"][key]
    verb = "are" if who["name"] == "you" else "is"
    ready = birthday_of(born, GROOM_AGE)
    return [
        f"{who['Name']} {verb} {age} on the day of this report. In India the "
        f"law lets a man marry from {GROOM_AGE}, here from {ready.day} "
        f"{ready:%B %Y}, and a woman from {MINIMUM_AGE}. Read earlier dates "
        "in this report as times for talks, not for the wedding."
    ]


def answer_section(facts: dict) -> dict:
    """Gives the first section: the direct answer to the title."""
    match = facts["match"]
    who = facts["who"]
    total = number_text(match.total)
    paragraphs = [
        "In this tradition the stars describe two temperaments. They do not "
        f"decide a marriage. What they say about {who['two']} is this: "
        f"{total} of {MOST_POINTS} points in the old count, which is "
        f"{compare_with_average(match.total)} over all possible pairs of "
        "Moons.",
        total_meaning(match.total),
        zero_sentence(facts),
        porutham_count_line(facts),
    ]
    for line in (website_line(facts), wider_view(facts)):
        if line:
            paragraphs.append(line)
    paragraphs.extend([SUMMARY_SENTENCE, CONSENT, *groom_age_lines(facts)])
    when = []
    for role in facts["roles"]:
        if role["role"] in ("strongest", "another"):
            when.append(f"{role['name']} of common support: "
                        f"{role['stretch'].dates}.")
    when.extend(sooner_line(facts))
    return section(
        "answer", "The short answer", paragraphs,
        facts=[
            f"{who['you']['Of']} Moon: "
            f"{match_moon_text(facts['you']['moon'])}",
            f"{who['partner']['Of']} Moon: "
            f"{match_moon_text(facts['partner']['moon'])}",
        ],
        rewrite=False, own_words=DOSHA_WORDS,
        found=[total_line(facts), heavy_line(facts), mars_line(facts)],
        when=when,
        helps=[answer_help(facts)],
    )


def porutham_count_line(facts: dict) -> str:
    """Says how many of the ten South Indian poruthams match, for families
    who ask that first.
    """
    count = sum(1 for porutham in facts["poruthams"] if porutham.matches)
    words = f"{count} match"
    if count == 1:
        words = "1 matches"
    elif count == 0:
        words = "none matches"
    return (
        f"Of the ten poruthams of South India, {words}; the chapter "
        f"\"{SOUTH_CHAPTER}\" lists them without a verdict."
    )


def answer_help(facts: dict) -> str:
    """Gives the first tip of the book, for the version."""
    if facts["voice"] == FAMILY:
        return (
            "Share the koota table with both families before the next "
            "meeting, so that everybody looks at the same numbers."
        )
    return (
        "Read the chapter about the eight kootas together, and let each of "
        "you say where you recognise yourselves."
    )


def match_moon_text(moon: MoonPlace) -> str:
    """Takes a Moon. Gives "Chitra, pada 3, in Libra"."""
    return f"{moon.star_name}, pada {moon.pada}, in {sign_name(moon.sign_name)}"


def strongest_words(facts: dict) -> str:
    """Says which kootas bring the most and the least points."""
    groups = by_share(facts)
    full = groups["full"]
    none = groups["none"]
    if full and none:
        return (
            f"full points come from {koota_names(full)}, and none from "
            f"{koota_names(none)}."
        )
    if full:
        return (
            f"full points come from {koota_names(full)}, and no koota is "
            "without any."
        )
    if none:
        return (
            f"no koota has its full points, and {koota_names(none)} "
            f"{'has' if len(none) == 1 else 'have'} none."
        )
    return "every koota gives some points, and none gives all of them."


def mark_sentence(total: float) -> str:
    """Says how the total stands to the usual mark, and what the mark is."""
    place = "is below this mark"
    if total == USUAL_MARK:
        place = "is exactly on this mark"
    elif total > USUAL_MARK:
        place = "is above this mark"
    return (
        f"Many families look at {USUAL_MARK} points, half of the "
        f"{MOST_POINTS}. This mark is a custom. The old verses that we use "
        f"name no limit at all. The total of {number_text(total)} {place}. "
        "About seven of ten possible pairs reach it, so it is neither a prize "
        "nor a gate."
    )


def side_words(facts: dict) -> str:
    """Says from which side the old tables are read, in the version's words."""
    side = facts["side"]
    other = other_side(side)
    if facts["voice"] == FAMILY:
        return (
            "The old tables have a side for the groom and a side for the "
            f"bride. The first chart of the order is read as the {side}'s, "
            f"as chosen on the order page, and the second as the {other}'s. "
            "This only says from which side the tables are read, and with our "
            "tables it can only change Varna and Gana."
        )
    return (
        "The old tables have a side for the groom and a side for the bride. "
        f"You are counted as the {side}, as you chose on the order page, and "
        f"your partner as the {other}. This only says from which side the "
        "tables are read, and with our tables it can only change Varna and "
        "Gana."
    )


def score_section(facts: dict) -> dict:
    """Shows the eight results in one table and explains the number.

    When the Gana table of other apps gives another number, the table gets a
    column "Some apps", filled only in the rows that differ.
    """
    match = facts["match"]
    differs = facts["website_gana"] != match.find("gana").points
    rows = []
    for koota in match.kootas:
        row = [
            koota.name, capital(koota.measures),
            f"{number_text(koota.points)} of {koota.most}",
        ]
        if differs:
            other = ""
            if koota.id == "gana":
                other = f"{number_text(facts['website_gana'])} of {koota.most}"
            row.append(other)
        rows.append(row)
    total_row = ["Total", "", f"{number_text(match.total)} of {MOST_POINTS}"]
    head = ["Koota", "What it is read for", "Points"]
    paragraphs = [
        "Ashtakoota means eight groups. Each group compares one thing about "
        "the two Moons, and each is worth one point more than the group "
        "before: 1 for Varna, up to 8 for Nadi. Nothing else in the charts is "
        "counted.",
        NO_PORUTHAMS,
        mark_sentence(match.total),
        side_words(facts),
        "Two people with the same total can have quite different marriages, "
        "because the points may come from different kootas. The table says "
        "more than the sum.",
    ]
    if differs:
        head.append("Some apps")
        total_row.append(
            f"{number_text(facts['website_total'])} of {MOST_POINTS}"
        )
        paragraphs.append(
            "\"Some apps\" shows the Gana number of another table that "
            "some apps use. Our total follows Daivajna Manohara and does not "
            "change."
        )
    rows.append(total_row)
    return section(
        "score", "How to read the number", paragraphs,
        table={"head": head, "rows": rows},
        rewrite=False,
        found=[
            "Counted from the two Moons, the points are "
            f"{points_list(match.kootas)}, in the old order.",
            f"{capital(strongest_words(facts))}",
        ],
        facts=["Order and most points of the kootas: Muhurta Chintamani 6.21"],
    )


def points_list(kootas: tuple[Koota, ...]) -> str:
    """Takes the kootas. Gives "1, 0.5, 3, 1, 5, 6, 0 and 8"."""
    numbers = []
    for koota in kootas:
        numbers.append(number_text(koota.points))
    return join_words(numbers)


# --- Where the two charts start ---------------------------------------------

def starts_section(facts: dict) -> dict:
    """Puts the lagna and the Moon star of both charts side by side, in
    fixed words of our own (third person, so both versions can use it).
    """
    who = facts["who"]
    you = facts["you"]
    other = facts["partner"]
    rows = [
        ["Lagna (rising sign)", sign_name(SIGNS[you["lagna"]]),
         sign_name(SIGNS[other["lagna"]])],
        ["Lord of the lagna", you["lagna_lord"]["name"],
         other["lagna_lord"]["name"]],
        ["The lord sits in", f"{ordinal(you['lagna_lord']['house'])} house",
         f"{ordinal(other['lagna_lord']['house'])} house"],
        ["Moon star", f"{you['moon'].star_name}, pada {you['moon'].pada}",
         f"{other['moon'].star_name}, pada {other['moon'].pada}"],
        ["Lord of the star", you["star_lord"], other["star_lord"]],
    ]
    paragraphs = [
        "The lagna, the sign rising in the east at birth, sets the houses of "
        "a chart. The Moon star sets the clock of the dashas and decides the "
        "36 points. Here the two charts stand next to each other.",
        *lagna_lines(facts),
        *moon_lines(facts),
    ]
    when = []
    for key in ("you", "partner"):
        running = facts[key]["running"]
        if running:
            when.append(
                f"{who[key]['Of']} mahadasha of {with_the(running[0]['lord'])} "
                f"runs until {running[0]['end']}."
            )
    if not when:
        when = ["Both 120-year cycles of dashas are complete."]
    helps = [
        "Read the lines about the two lagnas aloud, and let each of you say "
        "which words fit.",
    ]
    if facts["voice"] == FAMILY:
        helps = ["Ask the couple which of these words fit them, and which do "
                 "not."]
    head = ["In the birth chart", who["you"]["Name"], who["partner"]["Name"]]
    return section(
        "starts", "Lagna and Moon star of both", paragraphs,
        table={"head": head, "rows": rows},
        rewrite=False,
        found=[
            f"{who['you']['Of']} lagna is {sign_name(SIGNS[you['lagna']])}, "
            f"{who['partner']['of']} {sign_name(SIGNS[other['lagna']])}.",
        ],
        when=when, helps=helps,
        facts=[
            f"{who['you']['Of']} chart: {lower_first(you['lagna_lord']['condition_text'])}",
            f"{who['partner']['Of']} chart: "
            f"{lower_first(other['lagna_lord']['condition_text'])}",
        ],
    )


def lagna_lines(facts: dict) -> list[str]:
    """Says how each chart meets life, from the style of its lagna sign."""
    who = facts["who"]
    first = SIGNS[facts["you"]["lagna"]]
    second = SIGNS[facts["partner"]["lagna"]]
    if first == second:
        return [
            f"Both charts have {sign_name(first)} rising: a way of meeting "
            f"life that is {SIGN_MEANINGS[first].style}.",
        ]
    return [
        f"{who['you']['Of']} lagna is {sign_name(first)}: a way of meeting "
        f"life that is {SIGN_MEANINGS[first].style}.",
        f"{who['partner']['Of']} lagna is {sign_name(second)}: a way of "
        f"meeting life that is {SIGN_MEANINGS[second].style}.",
    ]


def moon_lines(facts: dict) -> list[str]:
    """Says what the star of each Moon is known for, in its own words."""
    who = facts["who"]
    lines = []
    told = []
    for key in ("you", "partner"):
        moon = facts[key]["moon"]
        star = NAKSHATRA_MEANINGS[moon.star_name]
        if moon.star_name in told:
            lines.append(
                f"{who[key]['Of']} Moon stands in {moon.star_name} too, so "
                "the same words fit both."
            )
            continue
        told.append(moon.star_name)
        lines.append(
            f"{who[key]['Of']} Moon stands in {moon.star_name}, whose lord "
            f"is {with_the(star.lord)} and whose symbol is {star.symbol}. "
            f"The star tends to work {star.way}."
        )
    return lines


def share_section(facts: dict) -> dict:
    """Says what the buyer's Moon gives and needs. An AI may rewrite it.

    It only uses the buyer's chart, and it speaks of "a Moon in Aries", not
    of "you", so that its text is the same in both versions of the book. The
    box "What we found" names whose Moon it is; no AI sees the boxes.
    """
    moon = facts["you"]["moon"]
    sign = sign_name(moon.sign_name)
    return section(
        "your-share", f"The Moon in {sign}: what it brings, what it needs",
        [
            "A match is made of two people, so it helps to look at each half "
            f"on its own. This half is the Moon in {sign}. "
            f"{MOON_SHARE[moon.sign_name]}",
            f"The lord of this sign is {with_the(moon.lord)}. "
            f"{MAITRI_MINDS[moon.lord]} This is the voice such a Moon may "
            "bring into every conversation at home.",
            "Neither side of this is better or worse than that of another "
            "Moon. It is simply what a partner may meet in such a Moon on an "
            "ordinary day.",
        ],
        facts=[f"The Moon sign {moon.sign_name} is ruled by {with_the(moon.lord)}"],
        found=[
            f"{facts['who']['you']['Of']} Moon stands in {sign}.",
        ],
    )


def partner_share_section(facts: dict) -> dict:
    """Says what the partner's Moon gives and needs, as share_section does
    for the buyer's, so that both halves get the same room. It uses the
    partner's chart, so no AI rewrites it.
    """
    who = facts["who"]
    moon = facts["partner"]["moon"]
    sign = sign_name(moon.sign_name)
    owner = who["partner"]
    heading = f"{owner['Of']} Moon in {sign}: what it brings, what it needs"
    if moon.sign == facts["you"]["moon"].sign:
        paragraphs = [
            f"The other half of the match is {owner['of']} Moon. It stands "
            f"in {sign} too, so the lines above describe both halves. Two "
            "Moons in one sign tend to understand each other's moods "
            "quickly, and may have to look for a different view on purpose.",
        ]
    else:
        voice = (
            f"The lord of this sign is {with_the(moon.lord)}. "
            f"{MAITRI_MINDS[moon.lord]} This is the voice that "
            f"{owner['name']} may bring into conversations at home."
        )
        if moon.lord == facts["you"]["moon"].lord:
            # The same lord: its words stand above and in Graha Maitri.
            voice = (
                f"The lord of this sign is {with_the(moon.lord)} as well, so "
                f"{owner['name']} may bring the same voice into "
                "conversations at home, in the style of another sign."
            )
        paragraphs = [
            f"The other half of the match is {owner['of']} Moon, in {sign}. "
            f"{MOON_SHARE[moon.sign_name]}",
            voice,
        ]
    return section(
        "partner-share", heading, paragraphs,
        facts=[f"{owner['Of']} Moon sign {moon.sign_name} is ruled by "
               f"{with_the(moon.lord)}"],
        rewrite=False,
        found=[f"{owner['Of']} Moon stands in {sign}."],
    )


# --- The eight kootas --------------------------------------------------------

def koota_section(
    koota: Koota, heading: str, found: list[str], paragraphs: list[str],
    helps: str, source: str, when: list[str] | None = None,
) -> dict:
    """Builds the section of one koota. All of them have the same parts."""
    return section(
        koota.id, heading, paragraphs, facts=[source], rewrite=False,
        tag=points_tag(koota), found=found, helps=[helps], when=when,
    )


def kootas_section(facts: dict) -> dict:
    """Opens the chapter and shows the groups of both Moons."""
    who = facts["who"]
    you = facts["you"]["moon"]
    other = facts["partner"]["moon"]
    rows = [
        ["Moon sign", sign_cell(you), sign_cell(other)],
        ["Nakshatra", f"{you.star_name}, pada {you.pada}",
         f"{other.star_name}, pada {other.pada}"],
        ["Lord of the sign", you.lord, other.lord],
        ["Sign group (Varna)", str(you.varna), str(other.varna)],
        ["Kind of sign (Vashya)", you.vashya, other.vashya],
        ["Animal (Yoni)", you.yoni, other.yoni],
        ["Temperament (Gana)", GANA_WORDS[you.gana], GANA_WORDS[other.gana]],
        ["Nadi", you.nadi, other.nadi],
    ]
    shared = []
    for name, first, second in rows[2:]:
        if first == second:
            shared.append(name.split(" (")[0].lower())
    found = "The two Moons share none of these groups."
    if shared:
        found = f"The two Moons share: {join_words(shared)}."
    return section(
        "kootas", "Two Moons in the old groups",
        [
            "The Moon stands for the mind and for daily moods. That is why the "
            "old count looks at the Moons and leaves the Sun signs alone. From "
            "the sign and the star of each Moon follow all the groups below.",
            "Sharing a group is good in some kootas, such as Gana. In Nadi it "
            "is the other way round: there, two different groups get the "
            "points. The next pages go through all eight. The reading for "
            "daily life is our own, in calm words.",
        ],
        table={"head": ["Group", who["you"]["Name"], who["partner"]["Name"]],
               "rows": rows},
        rewrite=False, found=[found],
        facts=["Only the two Moons count. All 27 nakshatras are used, without "
               "Abhijit"],
    )


def sign_cell(moon: MoonPlace) -> str:
    """Takes a Moon. Gives its sign for a table cell."""
    return sign_name(moon.sign_name)


def varna_section(facts: dict) -> dict:
    """Writes about Varna, without any link to caste."""
    who = facts["who"]
    koota = facts["match"].find("varna")
    you = facts["you"]["moon"]
    other = facts["partner"]["moon"]
    low = min(you.varna, other.varna)
    high = max(you.varna, other.varna)
    meaning = VARNA_PAIRS[(low, high)]
    groom, bride = you, other
    if facts["side"] == BRIDE:
        groom, bride = other, you
    result = "so the point is given"
    if koota.points == 0:
        result = "so the point is not given"
    found = (
        f"{sign_name(you.sign_name)} belongs to group {you.varna}, the "
        f"{VARNA_ELEMENTS[you.varna]} signs. "
    )
    if you.varna == other.varna:
        found += f"{who['partner']['Of']} Moon is in the same group."
    else:
        found += (
            f"{who['partner']['Of']} Moon sign, {sign_name(other.sign_name)}, "
            f"belongs to group {other.varna}, the "
            f"{VARNA_ELEMENTS[other.varna]} signs."
        )
    return koota_section(
        koota, "Varna: outlook on life", [found],
        [
            "Varna sorts the twelve signs into four groups and asks whether "
            "two people look at life from a similar place. The old books used "
            "the names of the four varnas for these groups. Here they are only "
            "names of sign groups. Varna in this table is not caste, and it "
            "says nothing about anybody's family or worth, so we use numbers.",
            "The point is given if the group on the groom's side is the same "
            "as the one on the bride's side, or stands higher. Group 1 is the "
            f"highest. Here the groups are {groom.varna} and {bride.varna}, "
            f"{result}. With one point of 36 this is the lightest koota.",
            meaning.means,
        ],
        helps_for(facts, koota, meaning.helps),
        "Muhurta Chintamani 6.22. Reading the four groups as elements is "
        "modern",
    )


VASHYA_RESULTS = {
    2: "Two signs of one group get the full 2 points, because like follows "
       "like.",
    1: "These two groups get 1 point: there is some pull between them, and "
       "some resistance.",
    0.5: "These two groups get half a point, the smallest share in this "
         "table.",
    0: "These two groups get no points, because the old table sees no natural "
       "pull between them.",
}


def vashya_section(facts: dict) -> dict:
    """Writes about Vashya."""
    who = facts["who"]
    koota = facts["match"].find("vashya")
    you = facts["you"]["moon"]
    other = facts["partner"]["moon"]
    meaning = VASHYA_PAIRS[pair_key(you.vashya, other.vashya)]
    found = (
        f"{who['you']['Of']} Moon belongs to {VASHYA_WORDS[you.vashya]}, "
        f"{who['partner']['of']} Moon to {VASHYA_WORDS[other.vashya]}."
    )
    if you.vashya == other.vashya:
        found = f"Both Moons belong to {VASHYA_WORDS[you.vashya]}."
    return koota_section(
        koota, "Vashya: pull and influence", [found],
        [
            "Vashya asks who influences whom, and how gladly. The signs are "
            "sorted by their pictures: human signs, four-footed signs, water "
            "signs with Aquarius among them, and Scorpio alone.",
            VASHYA_RESULTS[koota.points],
            meaning.means,
            "Printed tables do not agree on Vashya, so another page may show "
            "another number here.",
        ],
        helps_for(facts, koota, meaning.helps),
        "Muhurta Chintamani 6.23. Points: the chart in the commentary "
        "Maniprabha",
    )


def tara_section(facts: dict) -> dict:
    """Writes about Tara, the count from star to star in both directions."""
    who = facts["who"]
    koota = facts["match"].find("tara")
    you = facts["you"]["moon"]
    other = facts["partner"]["moon"]
    to_other = tara_of(you, other)
    to_you = tara_of(other, you)
    if you.star == other.star:
        found = [f"Both Moons stand in {you.star_name}, so each count is 1."]
        result = [
            "One star for both counts as the first place from either side. "
            f"{TARA_MEANINGS[1]}",
        ]
    else:
        found = [
            f"From {who['you']['of']} star {you.star_name} to "
            f"{other.star_name} it is {star_count(you, other)} stars, and back "
            f"it is {star_count(other, you)}.",
        ]
    if you.star != other.star and to_other == to_you:
        # Only number 1 can be the same in both directions.
        result = [
            "After taking away full rounds of nine, each star is number 1 from "
            f"the other: {TARA_WORDS[1]}. {TARA_MEANINGS[1]}",
        ]
    elif you.star != other.star:
        result = [
            f"After taking away full rounds of nine, {who['partner']['of']} "
            f"star is number {to_other} counted from {who['you']['alone']}: "
            f"{TARA_WORDS[to_other]}. {TARA_MEANINGS[to_other]}",
            f"{who['you']['Of']} star is number {to_you} counted from "
            f"{who['partner']['of']}: {TARA_WORDS[to_you]}. "
            f"{TARA_MEANINGS[to_you]}",
        ]
    good = "Both counts are good here."
    if to_other in TARA_BAD:
        good = (
            f"Here the count from {who['you']['of']} side ends on such a "
            "number."
        )
    elif to_you in TARA_BAD:
        good = (
            f"Here the count from {who['partner']['of']} side ends on such a "
            "number."
        )
    own_lord = facts["you"]["star_lord"]
    other_lord = facts["partner"]["star_lord"]
    lords = (
        "The dates below belong to the planets that rule the two stars: "
        f"{with_the(own_lord)} for {who['you']['name']} and "
        f"{with_the(other_lord)} for {who['partner']['name']}. In their "
        "periods this koota may be felt more than usual."
    )
    if own_lord == other_lord:
        lords = (
            f"{start_with_the(own_lord)} rules the star of both Moons. In its "
            f"periods, which come at different times for {who['two']}, this "
            "koota may be felt more than usual."
        )
    when = times_for(who["you"], facts["you"]["star_lord_times"][:1])
    when += times_for(who["partner"], facts["partner"]["star_lord_times"][:1])
    return koota_section(
        koota, "Tara: star to star", found,
        [
            "Tara counts the 27 stars from one birth star to the other, and "
            "then back again. Each direction is worth 1.5 points. A count that "
            f"ends on 3, 5 or 7 gives nothing. {good} The two counts can never "
            "both end like that, so every couple has at least half of these "
            "points.",
            *result,
            lords,
        ],
        helps_for(facts, koota, TARA_HELPS[min(to_other, to_you)]),
        "Muhurta Chintamani 6.24. The words for the nine places are our own",
        when,
    )


YONI_RESULTS = {
    0: "The two animals are one of the seven pairs that the old verse names as "
       "opposites, so there are no points.",
    1: "The common table gives this pair 1 point.",
    2: "The common table gives this pair 2 points, the middle of the scale.",
    3: "The common table gives this pair 3 points.",
    4: "One animal for both stars gives all 4 points.",
}


def yoni_section(facts: dict) -> dict:
    """Writes about Yoni, only as instinct and closeness."""
    who = facts["who"]
    koota = facts["match"].find("yoni")
    you = facts["you"]["moon"]
    other = facts["partner"]["moon"]
    meaning = YONI_LEVELS[koota.points]
    if you.yoni == other.yoni:
        found = f"The animal of both stars is the {you.yoni}."
        natures = YONI_NATURES[you.yoni]
    else:
        found = (
            f"{you.star_name} has the {you.yoni}, {other.star_name} has the "
            f"{other.yoni}."
        )
        natures = (
            f"{who['you']['Of']} side: {lower_first(YONI_NATURES[you.yoni])} "
            f"{who['partner']['Of']} side: "
            f"{lower_first(YONI_NATURES[other.yoni])}"
        )
    return koota_section(
        koota, "Yoni: instinct and closeness", [found],
        [
            "Each star has an animal. The animals are a picture language for "
            "instinct: how somebody comes near, and how much room they like. "
            "No animal is better than another one.",
            natures,
            f"{YONI_RESULTS[koota.points]} {meaning.means}",
        ],
        helps_for(facts, koota, meaning.helps),
        "Muhurta Chintamani 6.25-26 for the animals. The steps 1 to 3 follow "
        "a commonly used table",
    )


SEES = {
    "friend": "as a friend", "neutral": "as neutral",
    "enemy": "as an opponent",
}


def maitri_key(you: MoonPlace, other: MoonPlace) -> str:
    """Takes two Moons. Gives the key of MAITRI_LEVELS."""
    if you.lord == other.lord:
        return "same"
    first, second = pair_key(
        friendship(you.lord, other.lord), friendship(other.lord, you.lord)
    )
    return f"{first} {second}"


def maitri_section(facts: dict) -> dict:
    """Writes about Graha Maitri, the friendship of the two sign lords."""
    who = facts["who"]
    koota = facts["match"].find("maitri")
    you = facts["you"]["moon"]
    other = facts["partner"]["moon"]
    meaning = MAITRI_LEVELS[maitri_key(you, other)]
    if you.lord == other.lord:
        found = [f"{start_with_the(you.lord)} rules both Moon signs."]
        minds = MAITRI_MINDS[you.lord]
    else:
        found = [
            f"{start_with_the(you.lord)} rules {who['you']['of']} Moon sign, "
            f"{with_the(other.lord)} that of {who['partner']['name']}.",
            f"{start_with_the(you.lord)} sees {with_the(other.lord)} "
            f"{SEES[friendship(you.lord, other.lord)]}, and "
            f"{with_the(other.lord)} sees {with_the(you.lord)} "
            f"{SEES[friendship(other.lord, you.lord)]}.",
        ]
        minds = (
            f"{who['you']['Of']} Moon: {lower_first(MAITRI_MINDS[you.lord])} "
            f"{who['partner']['Of']} Moon: "
            f"{lower_first(MAITRI_MINDS[other.lord])}"
        )
    when = times_for(who["you"], facts["you"]["moon_lord_times"][:1])
    when += times_for(who["partner"], facts["partner"]["moon_lord_times"][:1])
    return koota_section(
        koota, "Graha Maitri: two minds", found,
        [
            "Graha Maitri means friendship of the planets. It takes the lords "
            "of the two Moon signs and looks up how each sees the other in the "
            "old table of natural friendship. It is read as the way two minds "
            "get along.",
            minds,
            meaning.means,
            "When the planet of a Moon sign has its period, its way of "
            "thinking tends to become louder. The dates below show when.",
        ],
        helps_for(facts, koota, meaning.helps),
        "Muhurta Chintamani 6.27-28, with the natural friendship of planets",
        when,
    )


def gana_result(facts: dict, koota: Koota) -> str:
    """Says why Gana has its points, with the direction if it matters."""
    you = facts["you"]["moon"]
    other = facts["partner"]["moon"]
    if you.gana == other.gana:
        return "One temperament for both gives all 6 points."
    text = (
        f"The table gives {number_text(koota.points)} of 6 points for this "
        "pair."
    )
    if koota.points == 0:
        text = "The table gives no points for this pair."
    return (
        f"{text} Gana is one of the two kootas in which the number also "
        "depends on the side from which it is counted."
    )


def gana_section(facts: dict) -> dict:
    """Writes about Gana, with neutral words for the three groups."""
    who = facts["who"]
    koota = facts["match"].find("gana")
    you = facts["you"]["moon"]
    other = facts["partner"]["moon"]
    meaning = GANA_PAIRS[ordered_key(you.gana, other.gana, GANA_GROUPS)]
    if you.gana == other.gana:
        found = f"Both stars belong to the {GANA_WORDS[you.gana]} group."
        natures = GANA_NATURES[you.gana]
    else:
        found = (
            f"{who['you']['Of']} star belongs to the {GANA_WORDS[you.gana]} "
            f"group, {who['partner']['of']} star to the "
            f"{GANA_WORDS[other.gana]} group."
        )
        natures = f"{GANA_NATURES[you.gana]} {GANA_NATURES[other.gana]}"
    paragraphs = [
        "Gana sorts the stars into three temperaments with nine stars each. "
        "It is the koota that people usually recognise first, because it "
        "shows in tone of voice, in quarrels and on holidays.",
        natures,
        f"{gana_result(facts, koota)} {meaning.means}",
    ]
    if facts["website_gana"] != koota.points:
        paragraphs.append(
            "Gana is also the koota where apps differ most. Another table, "
            "used by some of them, gives "
            f"{number_text(facts['website_gana'])} of 6 for this pair."
        )
    return koota_section(
        koota, "Gana: temperament", [found], paragraphs,
        helps_for(facts, koota, meaning.helps),
        "Muhurta Chintamani 6.29-30. Points: Daivajna Manohara, quoted in "
        "Piyushadhara",
    )


def jupiter_lines(facts: dict) -> list[str]:
    """Says when Jupiter stands well from both Moons."""
    who = facts["who"]
    lines = []
    for stay in facts["jupiter"][:MOST_STAYS]:
        start = f"From {stay['start']}"
        if stay["runs_now"]:
            start = "From now on"
        end = f"to {stay['end']}"
        if stay["runs_now"]:
            end = f"and until {stay['end']}"
        places = (
            f"the {ordinal(stay['from_own'])} sign from {who['you']['of']} "
            f"Moon and the {ordinal(stay['from_other'])} from "
            f"{who['partner']['of']} Moon"
        )
        if stay["from_own"] == stay["from_other"]:
            places = f"the {ordinal(stay['from_own'])} sign from both Moons"
        lines.append(
            f"{start} {end}, Jupiter is in {sign_name(stay['sign'])}, {places}."
        )
    return lines


def bhakoot_section(facts: dict) -> dict:
    """Writes about Bhakoot, the distance between the two Moon signs."""
    who = facts["who"]
    koota = facts["match"].find("bhakoot")
    you = facts["you"]["moon"]
    other = facts["partner"]["moon"]
    there = count_houses(you.sign, other.sign)
    back = count_houses(other.sign, you.sign)
    meaning = BHAKOOT_MEANINGS[(min(there, back), max(there, back))]
    if you.sign == other.sign:
        found = f"Both Moons stand in {sign_name(you.sign_name)}."
    else:
        found = (
            f"Counted from {who['you']['of']} Moon sign, "
            f"{who['partner']['of']} Moon sign is the {ordinal(there)}. "
            f"Counted the other way, it is the {ordinal(back)}."
        )
    result = "That is not the case here, so all 7 points are given."
    if koota.points == 0:
        result = "Here this is the case, so Bhakoot stands at 0."
    sky_text = (
        "Jupiter in the sky can be read from both Moons at once, which is a "
        "modern idea. The dates below show when it stands in a helpful place "
        f"for {who['two']} together."
    )
    when = jupiter_lines(facts)
    if not when:
        sky_text = (
            "We also looked for times when Jupiter in the sky stands in a "
            "helpful place from both Moons at once. There is none in the next "
            "four years, so the common windows in the chapter of dates are the "
            "better guide."
        )
    return koota_section(
        koota, "Bhakoot: family life and shared plans", [found],
        [
            "Bhakoot, also called Rashi koota, counts from one Moon sign to "
            "the other. It is read for family life, money and the direction of "
            "shared plans. It gives 7 points or none. There are none if the "
            "signs are 2nd and 12th, 5th and 9th, or 6th and 8th from each "
            f"other. {result}",
            meaning.means,
            sky_text,
        ],
        helps_for(facts, koota, meaning.helps),
        "Muhurta Chintamani 6.31. Jupiter from the Moon: Phaladeepika 26.2",
        when,
    )


def nadi_section(facts: dict) -> dict:
    """Writes about Nadi. The harsh words of the old verses are left out.

    A pair that shares one nadi gets the calm sentences NADI_SAME_TEXT and
    NADI_SAME_HELP; the lighter tone of the tables stays with full points.
    """
    who = facts["who"]
    koota = facts["match"].find("nadi")
    you = facts["you"]["moon"]
    other = facts["partner"]["moon"]
    meaning = NADI_PAIRS[ordered_key(you.nadi, other.nadi, NADI_GROUPS)]
    means = meaning.means
    couple_help = meaning.helps
    if you.nadi == other.nadi:
        found = f"Both stars belong to the {you.nadi} group."
        result = (
            "Two different groups get all 8 points, one group for both gets "
            "none. These two stars share one, so Nadi stands at 0. The "
            f"{you.nadi} nature is described as {NADI_NATURES[you.nadi]}."
        )
        means = f"{means} {NADI_SAME_TEXT}"
        couple_help = NADI_SAME_HELP
    else:
        found = (
            f"{who['you']['Of']} star belongs to the {you.nadi} group, "
            f"{who['partner']['of']} star to the {other.nadi} group."
        )
        result = (
            "Two different groups get all 8 points, and these two are "
            f"different. The {you.nadi} nature of {who['you']['of']} star is "
            f"described as {NADI_NATURES[you.nadi]}, the {other.nadi} nature "
            f"of {who['partner']['of']} star as {NADI_NATURES[other.nadi]}."
        )
    return koota_section(
        koota, "Nadi: inner rhythm", [found],
        [
            "Nadi sorts the stars into three groups: Adi, Madhya and Antya. "
            "The old count prefers two rhythms that complete each other. It "
            "has the most points of all, which is why many families ask about "
            "it first. A later tradition compares the groups with three "
            "natures, and we use only that picture.",
            result,
            means,
        ],
        helps_for(facts, koota, couple_help),
        "Muhurta Chintamani 6.34. The three natures come from later writers",
    )


# --- The ten poruthams -------------------------------------------------------

MATCH_WORDS = {True: "Matches", False: "Does not match"}


def bride_and_groom(facts: dict) -> tuple[dict, dict]:
    """Gives the words for the person on the bride's side and the one on
    the groom's side of the tables.
    """
    who = facts["who"]
    if facts["side"] == BRIDE:
        return who["you"], who["partner"]
    return who["partner"], who["you"]


def porutham_line(facts: dict, porutham) -> str:
    """Gives the line of one porutham: its result and a calm reading, or
    for the four without a reading the fact and PORUTHAM_FACT_ONLY.
    """
    result = MATCH_WORDS[porutham.matches].lower()
    if porutham.id in PORUTHAM_LINES:
        return (
            f"{porutham.name} {result}. "
            f"{PORUTHAM_LINES[porutham.id][porutham.matches]}"
        )
    if porutham.id == "rajju":
        bride, groom = bride_and_groom(facts)
        bride_star = facts["match"].bride.star
        groom_star = facts["match"].groom.star
        if RAJJU_OF_STAR[bride_star] == RAJJU_OF_STAR[groom_star]:
            place = (
                f"Both stars are in the {RAJJU_OF_STAR[bride_star]} group"
            )
        else:
            place = (
                f"{bride['Of']} star is in the {RAJJU_OF_STAR[bride_star]} "
                f"group, {groom['alone']} in the "
                f"{RAJJU_OF_STAR[groom_star]} "
                "group"
            )
        return f"Rajju {result}. {place}. {PORUTHAM_FACT_ONLY}"
    return f"{porutham.name} {result}. {PORUTHAM_FACT_ONLY}"


def poruthams_section(facts: dict) -> dict:
    """Shows the ten poruthams of South India for the two Moons, as match
    or no match, without points. It uses the partner's Moon, so no AI
    rewrites it.
    """
    poruthams = facts["poruthams"]
    rows = []
    matching = []
    for porutham in poruthams:
        rows.append([
            porutham.name, PORUTHAM_COMPARES[porutham.id],
            MATCH_WORDS[porutham.matches],
        ])
        if porutham.matches:
            matching.append(porutham.name)
    count = len(matching)
    found = f"{count} of the ten poruthams match: {join_words(matching)}."
    if count == 0:
        found = "No porutham of the ten matches for these two stars."
    elif count == len(poruthams):
        found = "All ten poruthams match for these two stars."
    by_id = {porutham.id: porutham for porutham in poruthams}
    readable = [porutham_line(facts, porutham) for porutham in poruthams
                if porutham.id in PORUTHAM_LINES]
    helps = (
        "If an elder asks how many poruthams match, show this table next "
        "to the koota table."
    )
    if facts["voice"] == FAMILY:
        helps = (
            "Bring this table to the family meeting next to the koota table; "
            "it answers the porutham questions first."
        )
    return section(
        "poruthams", "Ten checks, match or no match",
        [
            "In Tamil Nadu and Kerala families ask for ten poruthams instead "
            "of 36 points. They come from the same two Moons, and each one "
            "only matches or does not. They add nothing to the 36 points.",
            "The counts go from the bride's star to the groom's, as in the "
            "Tamil tables. Panchangams differ on a few details, and families "
            "differ in how many poruthams they ask for, so this page gives "
            "no verdict.",
            *readable,
            porutham_line(facts, by_id["rajju"]),
            porutham_line(facts, by_id["vedha"]),
            "Mahendra and Stree Deergha are given in the table in the same "
            "way, as facts of the tables only.",
        ],
        table={"head": ["Porutham", "What it compares", "For this pair"],
               "rows": rows},
        rewrite=False,
        found=[found],
        helps=[helps],
        when=[
            "The poruthams do not change with time; the dates of the two "
            "charts are in the chapter \"When\".",
        ],
        proof="Where the rules come from",
        facts=[
            "The ten South Indian checks as named in B. V. Raman, Muhurtha, "
            "with the lists of the Tamil panchangams",
            "Dina, Gana, Yoni and Rasi Adhipathi follow the same rules as "
            "Tara, Gana, Yoni and Graha Maitri in the 36 points",
        ],
    )


# --- What tradition sets aside -----------------------------------------------

NADI_RULE_TEXTS = {
    "N1": "Both Moons stand in {sign}, but in two different stars. The old "
          "verse says that Nadi does not count against such a pair.",
    "N2": "Both Moons stand in {star}, but in two different signs. The old "
          "verse says that Nadi does not count against such a pair.",
    "N3": "Both Moons stand in {star} and in one sign, but in different padas. "
          "The old verse calls this good. Its commentary allows it only in "
          "case of need, so this is the weaker of the three rules.",
}
BHAKOOT_RULE_TEXTS = {
    "B1": "{lord} rules both Moon signs, so the two signs obey one planet. In "
          "this case the old verse does not count the distance between them.",
    "B2": "{lord} and {other} are friends of each other. In this case the old "
          "verse does not count the distance between the signs.",
    "B3": "The signs form a friendly six-eight, an even sign and the 6th from "
          "it. The commentary quotes an older work that lists such pairs as "
          "friendly.",
}


def nadi_paragraph(facts: dict) -> str:
    """Says whether a Nadi of 0 is set aside for this pair, and why."""
    match = facts["match"]
    rule = match.rule_for("nadi")
    you = facts["you"]["moon"]
    if match.find("nadi").points > 0:
        return (
            "Nadi: the two groups are different, so there is nothing to set "
            "aside."
        )
    if rule is None:
        return (
            "Nadi: the 0 stays, because none of the three rules fits these "
            "two Moons. About one couple in three shares a nadi, and most of "
            "them have no such rule either. The 0 tells which group two stars "
            f"belong to. It knows nothing else about {who_two(facts)}."
        )
    text = NADI_RULE_TEXTS[rule.id].format(
        sign=sign_name(you.sign_name), star=you.star_name
    )
    return f"Nadi: the 0 is set aside. {text}"


def who_two(facts: dict) -> str:
    """Gives "the two of you" or "the two of them"."""
    return facts["who"]["two"]


def bhakoot_paragraph(facts: dict) -> str:
    """Says whether a Bhakoot of 0 is set aside for this pair, and why."""
    match = facts["match"]
    rule = match.rule_for("bhakoot")
    you = facts["you"]["moon"]
    other = facts["partner"]["moon"]
    if match.find("bhakoot").points > 0:
        return (
            "Bhakoot: the two signs stand in a favoured distance, so no rule "
            "is needed."
        )
    if rule is None:
        nadi_is_clear = (
            match.find("nadi").points > 0 or match.rule_for("nadi") is not None
        )
        if not nadi_is_clear:
            return (
                "Bhakoot: the 0 stays. The three rules for it ask for a clear "
                "Nadi first, and that is not the case here."
            )
        return (
            "Bhakoot: the 0 stays. "
            f"{start_with_the(you.lord)} and {with_the(other.lord)}, the lords "
            "of the two signs, are not friends in both directions, and the "
            "pair is not on the list of friendly six-eights. Of the 36 sign "
            "pairs without points, 16 stay like this."
        )
    text = BHAKOOT_RULE_TEXTS[rule.id].format(
        lord=start_with_the(you.lord), other=with_the(other.lord)
    )
    six_eight = count_houses(you.sign, other.sign) in (6, 8)
    if six_eight:
        text += (
            " There are stricter views: the Narada Samhita does not accept an "
            "exception for signs that stand 6th and 8th from each other."
        )
    return f"Bhakoot: the 0 is set aside. {text}"


def rule_rows(facts: dict) -> list[list[str]]:
    """Gives the six rules with their source and the result for this pair."""
    match = facts["match"]
    rows = []
    for koota_id, rules in (("nadi", NADI_RULES), ("bhakoot", BHAKOOT_RULES)):
        koota = match.find(koota_id)
        applied = match.rule_for(koota_id)
        for rule in rules:
            result = "Does not apply"
            if koota.points > 0:
                result = "Not needed"
            elif applied is not None and applied.id == rule.id:
                result = "Applies"
            elif applied is not None:
                result = "Not needed"
            rows.append([koota.name, rule.condition, result, rule.source])
    return rows


def aside_result(facts: dict) -> str:
    """Says in one line what was found about the two heavy kootas."""
    match = facts["match"]
    zeros = []
    for koota_id in ("nadi", "bhakoot"):
        if match.find(koota_id).points == 0:
            zeros.append(match.find(koota_id).name)
    if not zeros:
        return "Neither a Nadi dosha nor a Bhakoot dosha is present."
    aside = []
    for rule in match.set_aside:
        aside.append(match.find(rule.koota).name)
    names = join_words(zeros)
    verb = "has" if len(zeros) == 1 else "have"
    if not aside:
        return f"{names} {verb} 0 points, and no rule sets this aside."
    if len(aside) == len(zeros):
        return f"{names} {verb} 0 points, and an old rule sets this aside."
    return (
        f"{names} {verb} 0 points. A rule sets {join_words(aside)} aside, the "
        "other 0 stays."
    )


def aside_section(facts: dict) -> dict:
    """Lists the rules by which tradition sets a 0 aside, with sources."""
    total = number_text(facts["match"].total)
    return section(
        "aside", "Nadi dosha, Bhakoot dosha and their exceptions",
        [
            "When Nadi or Bhakoot has 0 points, families speak of a Nadi dosha "
            "or a Bhakoot dosha. The word means a flaw. It is a flaw in a "
            "table of stars, never in a person. The same books that name these "
            "flaws also say when they do not count.",
            nadi_paragraph(facts),
            bhakoot_paragraph(facts),
            f"The total stays {total} in any case. Setting a 0 aside does not "
            "add points. The verses only say that the flaw is not there, so "
            "leaving the number as it is was our choice. Some programs add the "
            "points back and then show a higher total.",
            "Other exceptions circulate, such as lists of lucky stars or of "
            "certain sign lords. We could not find them in an old text, so we "
            "do not use them.",
        ],
        table={"head": ["Koota", "Rule", "For this pair", "Source"],
               "rows": rule_rows(facts)},
        rewrite=False, own_words=DOSHA_WORDS,
        found=[aside_result(facts)],
        facts=["Asking for a clear Nadi before a Bhakoot rule: Muhurta "
               "Chintamani 6.32"],
        helps=[
            "If a relative asks about this, show the table. It answers most "
            "questions faster than a discussion.",
        ],
    )


MARS_RESULTS = {
    NOT_MANGLIK: "not present",
    MILD: "mild, from one point of view only",
    MILD_CANCELLED: "mild, and a common exception applies",
    PRESENT: "present",
    CANCELLED: "present, and a common exception applies",
}
# The three points from which the houses of Mars are counted.
MARS_POINTS = {"Lagna": "the lagna", "Moon": "the Moon", "Venus": "Venus"}
# What is left when a common exception is counted.
CLOCK_MOVES = (-60, -15, 15, 60)  # minutes, for clock_rows
MARS_COUNTS = {
    NOT_MANGLIK: False, MILD: True, MILD_CANCELLED: False, PRESENT: True,
    CANCELLED: False,
}


def mars_counts_somewhere(facts: dict) -> bool:
    """True if Mars counts in at least one of the two charts."""
    return (
        MARS_COUNTS[facts["you"]["mars"]["level"]]
        or MARS_COUNTS[facts["partner"]["mars"]["level"]]
    )


def mars_pair_text(facts: dict) -> str:
    """Compares the two results and says what it may mean for daily life."""
    who = facts["who"]
    you = MARS_COUNTS[facts["you"]["mars"]["level"]]
    partner = MARS_COUNTS[facts["partner"]["mars"]["level"]]
    if you and partner:
        return (
            "Mars counts in both charts. A widespread custom says that two "
            "such charts balance each other. We mention it as a custom, not "
            f"as a calculation. In daily life {who['both']} may want plain "
            "words and a good deal of independence."
        )
    if you:
        return (
            f"After the exceptions, Mars counts in {who['you']['of']} chart "
            f"and not in {who['partner']['alone']}. In daily life "
            f"{who['you']['name']} may be the one who wants a quick, direct "
            "answer, and who needs a walk round the block after an argument."
        )
    if partner:
        return (
            f"After the exceptions, Mars counts in {who['partner']['of']} "
            f"chart and not in {who['you']['alone']}. In daily life "
            f"{who['partner']['name']} may be the one who speaks first and "
            "cools down later, and who likes to do some things alone."
        )
    return (
        "After the exceptions, Mars counts in neither of the two charts. For "
        "this old question there is nothing left to weigh. Mars still gives "
        f"each of {who['them']} energy, as in every chart."
    )


def mars_help(facts: dict) -> str:
    """Gives one idea that fits the result for Mars."""
    you = MARS_COUNTS[facts["you"]["mars"]["level"]]
    partner = MARS_COUNTS[facts["partner"]["mars"]["level"]]
    if you and partner:
        return (
            "Give the energy of both a job: a sport, a garden, or a trip that "
            "has to be organised."
        )
    if you or partner:
        return (
            "Let the one with the faster temper choose a pause signal, and let "
            "the other one respect it."
        )
    return (
        "If nobody likes to start a difficult talk, take turns in starting it."
    )


def mars_exceptions(who: dict, mars: dict) -> list[str]:
    """Takes a person and the Mars result of the chart. Gives the
    exceptions that apply. Where none applies or none is needed, one line
    says so.
    """
    owner = f"{who['Of']} chart"
    if mars["yes_count"] == 0:
        return [f"{owner}: no exception is needed"]
    lines = []
    for rule in mars["cancellations"]:
        if not rule["applies"]:
            continue
        lines.append(f"{owner}, exception: {about(rule['reason'], who)}")
    if not lines:
        return [f"{owner}: none of the three exceptions applies"]
    return lines


def mars_section(facts: dict) -> dict:
    """Writes about Mangal dosha in both charts, with the existing rules.

    The calm reading of a Mars that counts is only printed when Mars counts
    in at least one chart.
    """
    who = facts["who"]
    you = facts["you"]["mars"]
    partner = facts["partner"]["mars"]
    rows = []
    for own, other in zip(you["rows"], partner["rows"]):
        rows.append([
            f"From {MARS_POINTS[own['from']]}",
            f"{own['house']} house, {MARS_SHORT[own['manglik']]}",
            f"{other['house']} house, {MARS_SHORT[other['manglik']]}",
        ])
    when = times_for(who["you"], facts["you"]["mars_times"][:1])
    when += times_for(who["partner"], facts["partner"]["mars_times"][:1])
    paragraphs = [
        "Mangal is Mars. Families often ask about it next to the 36 points, "
        "though it has no part in them. Mars is counted from the lagna, from "
        "the Moon and from Venus. In the 1st, 2nd, 4th, 7th, 8th or 12th "
        "house it is called Mangal dosha, and the person Manglik. These are "
        "six of the twelve houses. So even from one point alone about half of "
        "all people have it, and it is an ordinary placement.",
        "Three common exceptions are checked as well: Mars in its own sign or "
        "exalted, Jupiter with Mars or aspecting it, and Mars in Leo or "
        "Aquarius in certain houses. Schools differ on all of this, and "
        "another reader may count in another way.",
        mars_pair_text(facts),
    ]
    if mars_counts_somewhere(facts):
        paragraphs.append(
            "Calmly read, a Mars that counts here is a wish for directness, "
            "movement and some independence inside a close bond. It says "
            "nothing about how a marriage will go."
        )
    return section(
        "mars", "Mangal dosha in both charts", paragraphs,
        table={"head": ["Counted", f"{who['you']['Of']} Mars",
                        f"{who['partner']['Of']} Mars"],
               "rows": rows},
        facts=[
            *mars_exceptions(who["you"], you),
            *mars_exceptions(who["partner"], partner),
        ],
        rewrite=False, own_words=MARS_WORDS,
        found=[
            f"Mangal dosha in {who['you']['of']} chart: "
            f"{MARS_RESULTS[you['level']]}.",
            f"Mangal dosha in {who['partner']['of']} chart: "
            f"{MARS_RESULTS[partner['level']]}.",
        ],
        when=when, helps=[mars_help(facts)],
    )


# --- Two charts, side by side ------------------------------------------------

CONDITION_WORDS = {
    "strong": "It is strong in this chart, so this side of life has a firm "
              "base.",
    "medium": "Its strength is medium, so it tends to give back what is put "
              "in.",
    "weak": "It is on the weak side in this chart, so this part of life may "
            "ask for more time and more talking.",
}


def your_bond_section(facts: dict) -> dict:
    """Writes about the buyer's own 7th house. An AI may rewrite it.

    It only uses the buyer's chart, and its words are the same in both
    versions of the book ("this 7th house", not "your"). The box "What we
    found" names whose house it is; no AI sees the boxes.
    """
    seventh = facts["you"]["seventh"]
    lord = seventh["lord"]
    house = seventh["lord_facts"]["house"]
    sign = sign_name(seventh["sign"])
    inside = (
        "No planet sits in this 7th house, which is common. The house then "
        "speaks through its lord."
    )
    if seventh["planets"]:
        verb = "sits" if len(seventh["planets"]) == 1 else "sit"
        inside = (
            f"{capital(names_text(seventh['planets']))} {verb} in this 7th "
            "house and may colour what is looked for in another person."
        )
    return section(
        "your-bond", f"A 7th house in {sign}",
        [
            "The points compare two Moons. A chart says more about marriage "
            "than that, above all through its 7th house. With "
            f"{sign} there, the search tends to be for "
            f"{EQUAL_BY_SIGN[seventh['sign']]}.",
            f"The lord of the house is {with_the(lord)}, in the "
            f"{ordinal(house)} house. So the idea of marriage tends to lean "
            f"on {SEVENTH_LORD_PLACES[house]}. "
            f"{CONDITION_WORDS[seventh['lord_facts']['condition']]}",
            inside,
        ],
        facts=[
            f"7th house: {seventh['sign']}, ruled by {with_the(lord)}",
            seventh["lord_facts"]["condition_text"],
        ],
        found=[
            f"{facts['who']['you']['Of']} 7th house is {sign}, and its lord "
            f"{with_the(lord)} sits in the {ordinal(house)} house.",
        ],
    )


def partner_bond_section(facts: dict) -> dict:
    """Writes about the partner's 7th house, as your_bond_section does for
    the buyer's, so that both charts get the same room. It uses the
    partner's chart, so no AI rewrites it.
    """
    owner = facts["who"]["partner"]
    seventh = facts["partner"]["seventh"]
    own = facts["you"]["seventh"]
    lord = seventh["lord"]
    house = seventh["lord_facts"]["house"]
    sign = sign_name(seventh["sign"])
    search = (
        f"With {sign} there, the search tends to be for "
        f"{EQUAL_BY_SIGN[seventh['sign']]}."
    )
    if seventh["sign"] == own["sign"]:
        search = (
            f"{sign} is on the 7th house of both charts, so both tend to "
            "look for the same things in a partner."
        )
    lean = (
        f"The lord of the house is {with_the(lord)}, in the {ordinal(house)} "
        f"house. So the idea of marriage in this chart tends to lean on "
        f"{SEVENTH_LORD_PLACES[house]}. "
    )
    if house == own["lord_facts"]["house"]:
        lean = (
            f"The lord of the house is {with_the(lord)}, in the "
            f"{ordinal(house)} house, the same house as in the other chart. "
        )
    if seventh["planets"]:
        verb = "sits" if len(seventh["planets"]) == 1 else "sit"
        inside = (
            f"{capital(names_text(seventh['planets']))} {verb} in this 7th "
            f"house and may colour what {owner['name']} looks for in "
            "another person."
        )
    elif not own["planets"]:
        inside = (
            "No planet sits in this 7th house either; it too speaks through "
            "its lord."
        )
    else:
        inside = (
            "No planet sits in this 7th house, so it speaks through its lord."
        )
    return section(
        "partner-bond", f"{owner['Of']} 7th house in {sign}",
        [
            f"The other 7th house of the match is {owner['of']}. {search}",
            f"{lean}{CONDITION_WORDS[seventh['lord_facts']['condition']]}",
            inside,
        ],
        facts=[
            f"{owner['Of']} 7th house: {seventh['sign']}, ruled by "
            f"{with_the(lord)}",
            f"{owner['Of']} chart: "
            f"{lower_first(seventh['lord_facts']['condition_text'])}",
        ],
        rewrite=False,
        found=[
            f"{owner['Of']} 7th house is {sign}, and its lord "
            f"{with_the(lord)} sits in the {ordinal(house)} house.",
        ],
    )


def lords_level(first: str, second: str) -> str:
    """Takes two planets. Gives a key of SEVENTH_LORDS."""
    if first == second:
        return "same"
    views = {friendship(first, second), friendship(second, first)}
    if views == {"friend"} or views == {"friend", "neutral"}:
        return "good"
    if views == {"neutral"}:
        return "neutral"
    if views == {"enemy"} or views == {"enemy", "neutral"}:
        return "opposed"
    return "mixed"


def planets_cell(planets: list[str]) -> str:
    """Takes planets. Gives them for a table cell, or "Empty"."""
    if not planets:
        return "Empty"
    return join_words(planets)


def jupiter_visits(facts: dict, key: str) -> list[str]:
    """Gives the visits of Jupiter to the 7th house of one chart, named for
    that chart. Saturn's visits can be decades away, so they are left out.
    """
    who = facts["who"][key]
    lines = []
    for line in facts[key]["seventh"]["visits"]:
        if line.startswith("Jupiter"):
            line = line.replace("this house", "the 7th house")
            lines.append(f"{who['Of']} chart: {lower_first(line)}")
    return lines


def sevenths_section(facts: dict) -> dict:
    """Compares the two 7th houses and the place of each Moon in the other."""
    who = facts["who"]
    you = facts["you"]
    partner = facts["partner"]
    own = you["seventh"]
    other = partner["seventh"]
    in_yours = count_houses(you["lagna"], partner["moon"].sign)
    in_theirs = count_houses(partner["lagna"], you["moon"].sign)
    rows = [
        ["Sign of the 7th", sign_name(own["sign"]), sign_name(other["sign"])],
        ["Lord of the 7th", own["lord"], other["lord"]],
        ["The lord sits in", f"{ordinal(own['lord_facts']['house'])} house",
         f"{ordinal(other['lord_facts']['house'])} house"],
        ["Strength of the lord", own["lord_facts"]["condition"],
         other["lord_facts"]["condition"]],
        ["Planets in the 7th", planets_cell(own["planets"]),
         planets_cell(other["planets"])],
    ]
    lords = (
        f"{who['you']['Of']} 7th lord is {with_the(own['lord'])}, that of "
        f"{who['partner']['name']} is {with_the(other['lord'])}. "
    )
    if own["lord"] == other["lord"]:
        lords = ""
    # Each 7th house has a section of its own before this one; here only
    # what the two have in common is said.
    other_house = other["lord_facts"]["house"]
    same_lean = []
    if other_house == own["lord_facts"]["house"]:
        same_lean = [
            f"The 7th lord sits in the {ordinal(other_house)} house in both "
            "charts, so both ideas of marriage tend to lean on the same side "
            f"of life: {SEVENTH_LORD_PLACES[other_house]}."
        ]
    meeting = [
        f"From {who['you']['of']} lagna, {who['partner']['of']} Moon is in "
        f"the {ordinal(in_yours)} house of {area_of(in_yours)}. "
        f"{MOON_IN_HOUSE[in_yours]}",
        f"From {who['partner']['of']} lagna, {who['you']['of']} Moon is in "
        f"the {ordinal(in_theirs)} house of {area_of(in_theirs)}. "
        f"{MOON_IN_HOUSE[in_theirs]}",
    ]
    if in_yours == in_theirs:
        meeting = [
            f"From either lagna, the other Moon is in the {ordinal(in_yours)} "
            f"house of {area_of(in_yours)}, so this is true in both "
            f"directions. {MOON_IN_HOUSE[in_yours]}",
        ]
    helps = [
        "Tell each other how your parents handled promises. Much of what "
        "we expect from a marriage was learned there.",
    ]
    if facts["voice"] == FAMILY:
        helps = [
            "Let each family tell how promises were kept at home. Much of what "
            "the couple expects from a marriage was learned there.",
        ]
    return section(
        "sevenths", "The two 7th houses, and where each Moon falls",
        [
            "Here the two 7th houses stand next to each other, the houses of "
            "marriage and partnership.",
            f"{lords}"
            f"{SEVENTH_LORDS[lords_level(own['lord'], other['lord'])]}",
            *same_lean,
            "There is another way to lay two charts over each other: look in "
            "which house of the one the Moon of the other falls. This is a "
            "modern method, common in Western astrology too, and it gives no "
            "points.",
            *meeting,
        ],
        table={"head": ["In the birth chart", who["you"]["Name"],
                        who["partner"]["Name"]], "rows": rows},
        rewrite=False,
        found=[
            f"{who['partner']['Of']} Moon falls in {who['you']['of']} "
            f"{ordinal(in_yours)} house.",
            f"{who['you']['Of']} Moon falls in {who['partner']['of']} "
            f"{ordinal(in_theirs)} house.",
        ],
        when=jupiter_visits(facts, "you") + jupiter_visits(facts, "partner"),
        facts=[
            "House lords of both charts compared by natural friendship, a "
            "modern method",
        ],
        helps=helps,
    )


# What a planet's sign at birth says, after "Venus stands in Leo, ".
BIRTH_WORDS = {
    "exalted": "its sign of exaltation",
    "moolatrikona": "its own sign",
    "own": "its own sign",
    "friend": "a friend's sign",
    "neutral": "a neutral sign",
    "enemy": "a sign where it has to adapt",
    "debilitated": "its most modest sign",
}
# What Venus and Jupiter are read for in a matching, and what shows through
# the house they sit in. The planets' meanings are the usual ones (BPHS 3);
# comparing them side by side is a modern method.
PAIR_PLANETS = {
    "Venus": (
        "Venus is the planet of affection, taste and agreement. Put side by "
        "side, the two placements show what each one finds lovely, and how "
        "each likes to please.",
        "affection tends to show through",
    ),
    "Jupiter": (
        "Jupiter is the planet of blessings, trust and shared values. "
        "Tradition reads it for the good sense that two people bring to a "
        "promise.",
        "trust and good counsel tend to grow through",
    ),
}
CONDITION_NAMES = {"strong": "strong", "medium": "medium", "weak": "weaker"}
CONDITION_ORDER = ("weak", "medium", "strong")


def planet_line(facts: dict, key: str, name: str) -> str:
    """Says where Venus or Jupiter stands in one chart, in fixed words."""
    who = facts["who"][key]
    planet = facts[key][name.lower()]
    house = planet["house"]
    dignity = planet["dignity"]
    place = f"{sign_name(planet['sign'])}"
    if dignity:
        place = f"{place}, {BIRTH_WORDS[dignity]}"
    return (
        f"In {who['of']} chart, {name} stands in the {ordinal(house)} house, "
        f"in {place}. So {PAIR_PLANETS[name][1]} "
        f"{SEVENTH_LORD_PLACES[house]}. Its strength is "
        f"{CONDITION_NAMES[planet['condition']]}."
    )


def planet_compare(facts: dict, name: str) -> str:
    """Says what the two placements of one planet have in common."""
    who = facts["who"]
    first = facts["you"][name.lower()]
    second = facts["partner"][name.lower()]
    if first["sign"] == second["sign"] and first["house"] == second["house"]:
        return (
            f"Both charts have {name} in {sign_name(first['sign'])} and in the "
            f"{ordinal(first['house'])} house, so this side may feel very "
            "familiar to both."
        )
    if first["sign"] == second["sign"]:
        return (
            f"Both charts have {name} in {sign_name(first['sign'])}, so its "
            "style may feel familiar to both."
        )
    if first["house"] == second["house"]:
        return (
            f"{name} sits in the {ordinal(first['house'])} house in both "
            "charts, so it tends to show in the same side of life."
        )
    own = CONDITION_ORDER.index(first["condition"])
    other = CONDITION_ORDER.index(second["condition"])
    if own == other:
        return (
            f"{name} has the same strength in both charts, so neither side "
            "carries more of it."
        )
    stronger = who["you"] if own > other else who["partner"]
    return (
        f"{name} is stronger in {stronger['of']} chart, so "
        f"{stronger['name']} may be the one who carries this side on busy "
        "days."
    )


def planet_pair_section(facts: dict, name: str) -> dict:
    """Puts Venus or Jupiter of both charts side by side, in fixed words."""
    who = facts["who"]
    first = facts["you"][name.lower()]
    second = facts["partner"][name.lower()]
    rows = [
        ["Sign", sign_name(first["sign"]), sign_name(second["sign"])],
        ["House", f"{ordinal(first['house'])} house",
         f"{ordinal(second['house'])} house"],
        ["Star", first["star"], second["star"]],
        ["Strength", first["condition"], second["condition"]],
    ]
    when = times_for(who["you"], first["times"][:1])
    when += times_for(who["partner"], second["times"][:1])
    helps = {
        "Venus": "Tell each other one small thing that always pleases you.",
        "Jupiter": "Name one value that each of you wants the home to keep.",
    }[name]
    if facts["voice"] == FAMILY:
        helps = {
            "Venus": "Ask the couple what small things please each of them.",
            "Jupiter": "Let each family name one value it hopes the new home "
                       "keeps.",
        }[name]
    return section(
        name.lower(), f"{name} in both charts",
        [
            PAIR_PLANETS[name][0],
            planet_line(facts, "you", name),
            planet_line(facts, "partner", name),
            planet_compare(facts, name),
        ],
        table={"head": ["", who["you"]["Name"], who["partner"]["Name"]],
               "rows": rows},
        rewrite=False,
        found=[
            f"{name}: {sign_name(first['sign'])} in the "
            f"{ordinal(first['house'])} house for {who['you']['name']}, "
            f"{sign_name(second['sign'])} in the {ordinal(second['house'])} "
            f"house for {who['partner']['name']}.",
        ],
        when=when, helps=[helps],
        facts=[
            f"{who['you']['Of']} chart: {lower_first(first['condition_text'])}",
            f"{who['partner']['Of']} chart: {lower_first(second['condition_text'])}",
        ],
    )


D9_LORD_WORDS = {
    "exalted": "stands in its sign of exaltation",
    "own": "stands in its own sign", "friend": "stands in a friend's sign",
    "neutral": "stands in a neutral sign",
    "enemy": "stands in a sign where it has to adapt",
    "debilitated": "stands in its most modest sign",
}


def d9_line(who: dict, planet: dict) -> str:
    """Takes a person and a planet. Gives its place in that person's D9."""
    sign = sign_name(planet["d9_sign"])
    return (
        f"In {who['of']} D9, {with_the(planet['name'])} is in {sign}, in the "
        f"{ordinal(planet['d9_house'])} house, and "
        f"{D9_LORD_WORDS[planet['d9_dignity']]}."
    )


def d9_pair_text(facts: dict, first: str, second: str) -> str:
    """Takes the two D9 lagnas. Says how their lords get along."""
    two = facts["who"]["two"]
    own_lord = SIGN_LORDS[SIGNS.index(first)]
    other_lord = SIGN_LORDS[SIGNS.index(second)]
    if first == second:
        return (
            f"{sign_name(first)} rises in D9 for both. With the years "
            f"{two} may grow towards the same picture of a good life."
        )
    start = (
        f"{start_with_the(own_lord)} and {with_the(other_lord)} rule the two "
        "D9 lagnas."
    )
    level = lords_level(own_lord, other_lord)
    if level == "same":
        return (
            f"{start_with_the(own_lord)} rules both D9 lagnas, so the later "
            "years may have a common teacher."
        )
    if level == "good":
        return (
            f"{start} They get along, so {two} may grow in directions that "
            "suit each other."
        )
    if level == "neutral":
        return (
            f"{start} They are neutral to each other, so each of the two may "
            "grow in their own way without getting in the way of the other."
        )
    if level == "mixed":
        return (
            f"{start} One is more open to the other, so {two} may grow at "
            "different speeds and meet again from time to time."
        )
    return (
        f"{start} They are unlike each other, so with the years each of the "
        "two may need a field of their own, and a fixed time to come "
        "together."
    )


def d9_rows(planets: list[dict]) -> list[dict]:
    """Takes chosen planets. Gives the rows of a slope drawing."""
    rows = []
    for planet in planets:
        if planet["name"] in NODES:
            continue
        rows.append({
            "name": planet["name"], "first": planet["dignity"],
            "second": planet["d9_dignity"],
        })
    return rows


def d9_pair_section(facts: dict) -> tuple[dict, list[dict]]:
    """Compares the two navamsas. Gives the section and two drawings."""
    who = facts["who"]
    you = facts["you"]
    partner = facts["partner"]
    lines = [d9_line(who["you"], you["seventh"]["lord_facts"])]
    if you["seventh"]["lord"] != "Venus":
        lines.append(d9_line(who["you"], you["venus"]))
    other = [d9_line(who["partner"], partner["seventh"]["lord_facts"])]
    if partner["seventh"]["lord"] != "Venus":
        other.append(d9_line(who["partner"], partner["venus"]))
    found = (
        f"The D9 lagna is {sign_name(you['d9_lagna'])} for "
        f"{who['you']['name']} and {sign_name(partner['d9_lagna'])} for "
        f"{who['partner']['name']}."
    )
    if you["d9_lagna"] == partner["d9_lagna"]:
        found = f"Both charts have {sign_name(you['d9_lagna'])} as the D9 lagna."
    helps = (
        "Once a year, on a day you both like, ask each other: what has "
        "become easier between us?"
    )
    if facts["voice"] == FAMILY:
        helps = (
            "Give the couple time each year to look back on what has become "
            "easier between them."
        )
    item = section(
        "d9-both", "D9 for both: what may grow with the years",
        [
            "D9, the navamsa, is the second chart that tradition reads for "
            "marriage. It is read as the fruit of the birth chart: what a "
            "planet can keep up over the years.",
            d9_pair_text(facts, you["d9_lagna"], partner["d9_lagna"]),
            "Two planets count most here: the lord of the 7th house and Venus. "
            f"{' '.join(lines)}",
            " ".join(other),
        ],
        facts=[
            "The lagna of D9 changes about every 13 minutes, so both birth "
            "times have to be exact",
            "D9 calculated as in Brihat Parashara Hora Shastra, chapter 6",
        ],
        rewrite=False,
        found=[found],
        when=[
            "D9 shows what grows over the years, so it has no dates of its "
            "own; the common dates are in the chapter \"When\".",
        ],
        helps=[helps],
    )
    drawings = []
    for key in ("you", "partner"):
        drawing = slope_scene("d9-both", "D9", d9_rows(facts[key]["planets"]))
        drawing["title"] = f"{who[key]['Of']} planets, from birth to D9"
        drawing["note"] = (
            "Higher means more at home in the sign. The planets are those "
            "that count most for marriage in this chart."
        )
        drawings.append(drawing)
    return item, drawings


def card_lord_text(facts: dict, key: str, lord: str) -> str:
    """Gives the text of a running period's card: for the buyer in the
    couple version the role of the planet for a couple, otherwise what the
    period may bring for that person ("They may ...").
    """
    if key == "you" and facts["voice"] == COUPLE:
        return TOPIC.roles[lord].long
    return PERIODS_OF_PARTNER[lord]


def clock_cards(facts: dict, key: str) -> list[dict]:
    """Gives the cards of one person's running periods. They are read a
    week from today (clock_time), so a period that ends within that week is
    replaced by the one that follows it.
    """
    who = facts["who"][key]
    cards = []
    told = []
    for row in facts[key]["running"]:
        lord = row["lord"]
        paragraphs = [card_lord_text(facts, key, lord)]
        if lord in told:
            paragraphs = [
                f"The {row['name'].lower()} belongs to {with_the(lord)} as "
                "well, which makes its tone clearer."
            ]
        told.append(lord)
        cards.append(card(
            f"{who['Name']}: {row['name'].lower()} of {with_the(lord)}",
            paragraphs, tag=f"until {row['end']}", planet=lord,
        ))
    return cards


def clocks_section(facts: dict) -> dict:
    """Writes about the dashas that run today in both charts."""
    who = facts["who"]
    you = facts["you"]["running"]
    partner = facts["partner"]["running"]
    if not you or not partner:
        return section(
            "clocks", "Two dasha clocks",
            ["The Vimshottari cycle covers 120 years. For one of the two it is "
             "complete, so the two clocks cannot be compared."],
            rewrite=False,
            found=["One of the two 120-year cycles of dashas is complete."],
            when=["Only the common months above give dates."],
            helps=["Use the common windows above for planning."],
            facts=["Vimshottari dasha, counted from the Moon star"],
        )
    cards = clock_cards(facts, "you") + clock_cards(facts, "partner")
    own_lord = you[1]["lord"]
    other_lord = partner[1]["lord"]
    if own_lord == other_lord:
        compare = (
            f"Both are in an antardasha of {with_the(own_lord)}, so the theme "
            "of these months is the same on both sides: "
            f"{TOPIC.roles[own_lord].short}."
        )
    else:
        compare = (
            "Two people seldom stand at the same hour. The theme of "
            f"{who['you']['of']} antardasha is {TOPIC.roles[own_lord].short}, "
            f"and that of {who['partner']['of']} is "
            f"{TOPIC.roles[other_lord].short}. If one of the two seems far "
            "away at the moment, this difference may be part of it."
        )
    return section(
        "clocks", "Two dasha clocks",
        [
            "Each chart has its own clock of planetary periods, counted from "
            f"the star of the Moon. This is where {who['two']} stand in the "
            "coming weeks, side by side; a period that ends within a week is "
            "left out for the one that follows it.",
            compare,
        ],
        rewrite=False, cards=cards,
        found=[
            f"{who['you']['Name']}: {with_the(own_lord)} within "
            f"{with_the(you[0]['lord'])}. {who['partner']['Name']}: "
            f"{with_the(other_lord)} within {with_the(partner[0]['lord'])}.",
        ],
        when=[
            f"{who['you']['Of']} antardasha changes on {you[1]['end']}.",
            f"{who['partner']['Of']} antardasha changes on "
            f"{partner[1]['end']}.",
        ],
        facts=[
            f"{who['you']['Of']} mahadasha of {with_the(you[0]['lord'])} ends "
            f"on {you[0]['end']}",
            f"{who['partner']['Of']} mahadasha of "
            f"{with_the(partner[0]['lord'])} ends on {partner[0]['end']}",
        ],
        helps=[
            "Note both dates in one calendar. A change of period is a good day "
            "to ask how the other one is doing.",
        ],
    )


# --- The years together ------------------------------------------------------

HOW_TOGETHER = (
    "These are the dates of two people. In each chart every month is checked "
    "for four signals: the planet of the mahadasha, the planet of the "
    "antardasha, Jupiter and Saturn. A signal counts when that planet is "
    "clearly linked with the 7th house of marriage or touches it in the sky. "
    "Each gives two points, and the strength behind them up to two more, so a "
    "month has 0 to 10 points in each chart.",
    "Then the two charts are joined, and a month keeps the lower score of "
    "the two, so both charts have to support it. Joining two charts like "
    "this is a modern method.",
    "The common months are then compared with each other: the top third of "
    "their own range counts as stronger, the middle third as ordinary and "
    "the bottom third as quieter. When all of them lie within one point of "
    "each other, they count as even. On the scale itself, six months that "
    "average 5.5 or more count as supportive.",
)

BAND_PAIR = {
    "stronger": "one of the stronger common months",
    "ordinary": "an ordinary common month",
    "quieter": "one of the quieter common months",
}


def common_band(facts: dict, score: float) -> str:
    """Takes a common score. Gives its band among all common months."""
    low, high = score_range(facts["timing"])
    return band_in(low, high, score)


def today_text(facts: dict) -> str:
    """Gives the line about today: the first common month and its band."""
    book = facts["book"]
    timing = facts["timing"]
    month = timing.find(book["today"])
    if month is None:
        month = timing.months[0]
        start = f"the common months begin with {month.month}"
    else:
        start = f"{month.month} is"
    return (
        f"Today is {book['today_text']}; {start}, "
        f"{BAND_PAIR[common_band(facts, month.score)]}."
    )


def side_words_of(band: str) -> str:
    """Takes a band. Gives it for one chart: "in one of its stronger
    stretches"."""
    if band == "ordinary":
        return "in an ordinary stretch"
    return f"in one of its {band} stretches"


def window_paragraph(facts: dict, window: dict) -> str:
    """Says why one named window has its common score: what each chart does
    in it, and which chart sets the pace (the lower score counts).
    """
    who = facts["who"]
    role = window["role"]
    stretch = role["stretch"]
    sides = {}
    for key in ("you", "partner"):
        side = window[key]
        lords = side["reasons"]["lords"]
        dasha = "with no running dasha"
        if lords:
            dasha = f"with the antardasha of {lords_text(lords)}"
        sides[key] = f"{side_words_of(side['band'])} here, {dasha}"
    lower = window["lower"]
    # The window's name keeps the sentence from repeating in the book.
    inside = f"In the {role['name'].lower()}"
    slower = ""
    pace = f"{inside}, the two charts set the pace in turn."
    for key in ("you", "partner"):
        if lower[key] >= 4:
            count = f"{lower[key]} of the six months"
            if lower[key] == stretch.length:
                count = "every month"
            pace = (
                f"{inside}, {who[key]['of']} chart has the lower score in "
                f"{count}, so it sets the pace."
            )
            slower = key
    average = score_text(common_average(facts, stretch))
    head = (
        f"{full_name(role)}, {from_to(stretch.start, stretch.end)}: the "
        f"common score averages {average}."
    )
    if role["role"] in ("quiet", "least") and slower:
        other = "partner" if slower == "you" else "you"
        return (
            f"{head} This window is slower because of {who[slower]['of']} "
            f"chart, which is {sides[slower]}. {who[other]['Of']} chart is "
            f"{sides[other]}. {pace}"
        )
    return (
        f"{head} {who['you']['Of']} chart is {sides['you']}; "
        f"{who['partner']['of']} chart is {sides['partner']}. {pace}"
    )


def window_tips(facts: dict) -> list[str]:
    """Gives two tips that fit today, without "your": the strongest common
    stretch is open, near, some months away or far away.
    """
    timing = facts["timing"]
    today = facts["book"]["today"]
    best = timing.best
    goal = "matters most to both of you"
    if facts["voice"] == FAMILY:
        goal = "matters most to both families"
    away = best.start - today
    if away <= 0:
        first = (
            "The strongest common stretch is open already. Choose the step "
            f"that {goal} and begin with it."
        )
    elif away <= NEAR_MONTHS:
        first = (
            f"Note {best.start}, the first month of the strongest common "
            "stretch, and use the months before it to get ready."
        )
    else:
        first = far_tip(facts)
    return [
        first,
        "Use the quieter months to get ready. A stretch of support helps most "
        "with what is already prepared.",
    ]


def far_tip(facts: dict) -> str:
    """Gives the first tip when the strongest common stretch is more than
    NEAR_MONTHS away.

    "Nothing here asks anyone to wait" is only said when it is true
    (timing_words.wait_is_free): a good common stretch is open or opens
    within a few months. Otherwise the nearest good common stretch is named
    with its first month, and without one the line about the next twelve
    months stands alone.
    """
    timing = facts["timing"]
    today = facts["book"]["today"]
    line = coming_year_line(facts)
    if wait_is_free(timing, today):
        return f"Nothing here asks anyone to wait. {line}"
    near = nearest_stretch(timing, today)
    if near is None:
        return line
    return (
        f"The nearest good common stretch opens in {near.start}, "
        f"{near.start - today} months from now; the strongest one is further "
        "away."
    )


def coming_year_line(facts: dict, short: bool = False) -> str:
    """Gives the line about the next twelve months (timing_words), in the
    words of the version.
    """
    book = facts["book"]
    line = next_year_line(
        facts["timing"], book["today"], book, book["topic"].names, short,
    )
    # The months are common months; a dasha change named here is one of
    # the buyer's chart.
    for old, new in (
        ("Your strongest stretch", "The strongest common stretch"),
        ("Your nearest good stretch", "The nearest good common stretch"),
        ("Your months stay even", "The common months stay even"),
        ("Your coming months are even", "The coming common months are even"),
        ("when the antardasha of",
         f"when {facts['who']['you']['of']} antardasha of"),
    ):
        line = line.replace(old, new)
    if facts["voice"] == FAMILY:
        return for_family(line, facts)
    return line


def maha_lines(facts: dict) -> list[str]:
    """Gives a line for each new mahadasha inside the months, in both
    charts, without an age.
    """
    who = facts["who"]
    lines = []
    for key, changes in (("you", facts["book"]["maha_changes"]),
                         ("partner", facts["maha_partner"])):
        for change in changes:
            lines.append(
                f"On {change['start']} a new long period begins in "
                f"{who[key]['of']} chart: the {change['lord']} mahadasha, "
                f"until {change['end_year']}."
            )
    return lines


# The line on the months inside a window (timing_words.inside_line), in the
# words of a book on two charts.
INSIDE_COMMON = (
    ("your own range", "the range of the common months"),
    ("one of your", "one of the"), ("among your", "among the"),
    (" months by ", " common months by "),
)


def when_section(facts: dict) -> dict:
    """Names the common windows in date order, each with the part both
    charts play in it, the coming year and today. Nothing here comes from
    one chart alone.
    """
    timing = facts["timing"]
    names = facts["book"]["topic"].names
    low, high = score_range(timing)
    paragraphs = list(HOW_TOGETHER)
    found = [
        f"The common months run from {score_text(low)} to {score_text(high)} "
        "on our 0 to 10 scale.",
    ]
    when = []
    proof = []
    for window in facts["windows"]:
        role = window["role"]
        stretch = role["stretch"]
        text = window_paragraph(facts, window)
        # What the table of the common months says of the months inside.
        inside = inside_line(timing, role, names)
        for yours, common in INSIDE_COMMON:
            inside = inside.replace(yours, common)
        if inside:
            text = f"{text} {inside}"
        lead = ""
        if role["role"] == "strongest":
            lead = strongest_text(facts["book"], role)
        paragraphs += in_paragraphs(text, lead)
        found.append(
            f"{full_name(role)}: {stretch.dates}; common average "
            f"{score_text(common_average(facts, stretch))} of 10."
        )
        when.append(f"{role['name']} from {stretch.dates}.")
        proof.append(
            f"{role['name']}: average {score_text(window['you']['average'])} "
            f"in {facts['who']['you']['of']} chart and "
            f"{score_text(window['partner']['average'])} in "
            f"{facts['who']['partner']['of']} chart; each month keeps the "
            "lower one"
        )
    if span_is_wider(timing):
        first, last = span_places(timing)
        when.append(
            f"Support stays close to its highest from "
            f"{timing.months[first].month} to {timing.months[last].month}."
        )
    low_line = low_support_line(timing, names).replace(
        "your months", "the common months"
    )
    if low_line and facts["voice"] == FAMILY:
        low_line = for_family(low_line, facts)
    for line in (low_line, edge_line(timing)):
        if line:
            paragraphs.append(line)
    tips = window_tips(facts)
    year_line = coming_year_line(facts)
    if (year_line not in tips[0]
            and not nearest_is_listed(
                timing, facts["book"]["today"],
                [window["role"] for window in facts["windows"]],
            )):
        when.append(year_line)
    when.extend(maha_lines(facts))
    found.append(today_text(facts))
    return section(
        "when", f"The common marriage windows until {timing.months[-1].month}",
        paragraphs, facts=proof, rewrite=False, found=found, when=when,
        helps=tips,
    )


def best_blocks(facts: dict) -> list[dict]:
    """Gives the year with the highest common average, or all that share it."""
    highest = 0
    for block in facts["blocks"]:
        highest = max(highest, block["together"])
    found = []
    for block in facts["blocks"]:
        if block["together"] == highest:
            found.append(block)
    return found


def best_block_text(facts: dict) -> str:
    """Names the best of the seven years, or says that several are equal."""
    best = best_blocks(facts)
    value = best[0]["together"]
    if len(best) == len(facts["blocks"]):
        return f"All seven years have the same common average, {value}."
    if len(best) == 1:
        return (
            f"The best whole year for {facts['who']['two']} is "
            f"{best[0]['dates']}, with a common average of {value} out of 10."
        )
    dates = []
    for block in best:
        dates.append(block["dates"])
    return (
        f"{len(best)} years share the first place with a common average of "
        f"{value}: {join_words(dates)}."
    )


def run_text(run: dict) -> str:
    """Takes a run of good months. Gives its dates and its length."""
    if run["length"] == 1:
        return f"{run['first']} alone"
    return f"{run['first']} to {run['last']}"


def runs_paragraph(facts: dict) -> str:
    """Names the longest stretches that both charts support."""
    runs = facts["runs"]
    if not runs:
        return (
            "In no month of these seven years do both charts reach 5.5 at the "
            "same time. That is not rare when two calendars are laid over each "
            "other. The common windows are then the months in which the "
            "weaker side is at its best."
        )
    total = 0
    for run in runs:
        total += run["length"]
    if len(runs) == 1:
        if total == 1:
            return (
                "One single month reaches 5.5 in both charts: "
                f"{runs[0]['first']}."
            )
        return (
            f"{total} months reach 5.5 in both charts, and they come in one "
            f"piece: {run_text(runs[0])}."
        )
    longest = sorted(runs, key=lambda run: -run["length"])[:MOST_RUNS]
    longest.sort(key=lambda run: run["first"] - runs[0]["first"])
    texts = []
    for run in longest:
        texts.append(run_text(run))
    words = "These are"
    if len(runs) > MOST_RUNS:
        words = "The longest stretches are"
    return (
        f"{total} of the 84 months reach 5.5 in both charts. {words} "
        f"{join_words(texts)}."
    )


def lower_paragraph(facts: dict) -> str:
    """Says whose chart sets the common score in how many months."""
    who = facts["who"]
    lower = facts["lower"]
    equal = ""
    if lower["equal"]:
        equal = f" In {lower['equal']} both are equal."
    return (
        "Because the lower score counts, the slower chart sets the pace. In "
        f"{lower['you']} of the 84 months that is {who['you']['of']} chart, "
        f"and in {lower['partner']} it is {who['partner']['of']}.{equal} This "
        "is nobody's fault. It only shows who may need a little more time."
    )


def years_section(facts: dict) -> dict:
    """Compares the seven years, for each of the two and together."""
    who = facts["who"]
    rows = []
    for block in facts["blocks"]:
        rows.append([
            block["dates"], str(block["you"]), str(block["partner"]),
            str(block["together"]), str(block["good_months"]),
        ])
    paragraphs = [
        best_block_text(facts), runs_paragraph(facts), lower_paragraph(facts),
    ]
    if facts["equal"]:
        paragraphs.append(
            "The best six months are not alone. These have exactly the same "
            f"average: {join_words(facts['equal'])}."
        )
    paragraphs.append(
        "The common number is usually lower than both single numbers, because "
        "two good times have to fall together. So compare the years with each "
        "other, and not with those of one person alone."
    )
    return section(
        "together-years", "Seven years, side by side", paragraphs,
        table={
            "head": ["Dates", who["you"]["Name"], who["partner"]["Name"],
                     "Together", "Months at 5.5 in both"],
            "rows": rows,
        },
        rewrite=False,
        found=[
            f"Average over all seven years: {average(facts['points_you'])} for "
            f"{who['you']['name']}, {average(facts['points_partner'])} for "
            f"{who['partner']['name']}.",
        ],
        when=[f"Years with the most common support: {years_dates(facts)}."],
        helps=[
            "Pick a season first and an exact day much later. The season is "
            "what this table can show.",
        ],
        facts=["Each year is twelve months from the first month of this "
               "report; the averages have one decimal"],
    )


def years_dates(facts: dict) -> str:
    """Gives the dates of the best year, or of the first two that are equal."""
    dates = []
    for block in best_blocks(facts)[:2]:
        dates.append(block["dates"])
    return join_words(dates)


def reason_texts(
    facts: dict, key: str, reasons: dict, name: str = "", like: str = ""
) -> str:
    """Takes "you" or "partner" and what acts in a window in that chart.

    name is the name of the window when a window before it had the same
    antardasha, and like is the name of the first window in which Jupiter
    and Saturn touched the same points. The text then says so, instead of
    coming a second and a third time in the same words.
    """
    who = facts["who"][key]
    lords = (
        f"In {who['of']} chart the 120-year cycle of dashas is complete, so "
        "only the sky counts"
    )
    if reasons["lords"]:
        lords = (
            f"In {who['of']} chart it is the antardasha of "
            f"{lords_text(reasons['lords'])}"
        )
        if name:
            lords = (
                f"In {who['of']} chart the {name} has the antardasha of "
                f"{lords_text(reasons['lords'])} too"
            )
    transits = []
    for text in reasons["transits"]:
        transits.append(about(text, who))
    if not transits:
        return f"{lords}. Jupiter and Saturn touch no marriage point there."
    if like:
        return (
            f"{lords}. Jupiter and Saturn touch the same points of "
            f"{who['of']} chart as in the {like}."
        )
    # Semicolons, because the texts can contain commas of their own.
    return f"{lords}. {'; '.join(transits)}."


def why_section(facts: dict) -> dict:
    """Says what acts in both charts in each named window."""
    who = facts["who"]
    paragraphs = []
    told = []
    skies = {}  # the points that Jupiter and Saturn touch: the first window
    for window in facts["windows"]:
        role = window["role"]
        window_name = role["name"][0].lower() + role["name"][1:]
        texts = []
        for key in ("you", "partner"):
            reasons = window[key]["reasons"]
            said = (key, reasons["lords"])
            sky = (key, frozenset(reasons["transits"]))
            texts.append(reason_texts(
                facts, key, reasons, window_name if said in told else "",
                skies.get(sky, ""),
            ))
            told.append(said)
            skies.setdefault(sky, window_name)
        paragraphs.append(
            f"{full_name(role)}, {role['stretch'].dates}. {texts[0]}"
        )
        paragraphs.append(texts[1])
    paragraphs.append(
        "A window is a time in which steps towards a marriage tend to find "
        "less resistance: a first meeting of the families, an engagement, "
        "the wedding itself. It is a help for choosing a date. Two people who "
        "are ready have no reason to wait for it."
    )
    lower = facts["lower"]
    helps = (
        "Agree on what the window is for. The same six months can carry an "
        "engagement or a move, seldom everything at once."
    )
    if facts["voice"] == FAMILY:
        helps = (
            "Agree between the families what the window is for. The same six "
            "months can carry an engagement or a move, seldom everything at "
            "once."
        )
    return section(
        "together-why", "Why these months, in both charts", paragraphs,
        rewrite=False,
        found=[
            f"The lower chart sets the pace each month: {who['you']['of']} "
            f"chart in {lower['you']} of the 84 months, {who['partner']['of']} "
            f"in {lower['partner']}.",
        ],
        when=[
            f"{full_name(window['role'])}: {window['role']['stretch'].dates}."
            for window in facts["windows"]
        ],
        facts=["Signals of both charts as in our report on marriage timing"],
        helps=[helps],
    )


# --- Fits best with ----------------------------------------------------------

LOW_SHARE = 20  # percent: below it the share reads like a ranking


def share_line(facts: dict) -> str:
    """Says how the total compares with all possible partner Moons.

    Below LOW_SHARE percent a share reads like a verdict, so then only the
    range of all totals for this Moon is given, without a ranking.
    """
    moon = facts["you"]["moon"]
    start = (
        f"For {facts['who']['you']['of']} Moon in {moon.star_name}, pada "
        f"{moon.pada}"
    )
    if facts["share_below"] < LOW_SHARE:
        low, high = facts["total_range"]
        return (
            f"{start}, the totals of all 108 possible partner Moons range "
            f"from {number_text(low)} to {number_text(high)}; this pair has "
            f"{number_text(facts['match'].total)}."
        )
    return (
        f"{start}, a total of {number_text(facts['match'].total)} is "
        f"higher than {facts['share_below']}% of the totals that all 108 "
        "possible partner Moons would give."
    )


# A calm first step for a heavy koota without points, instead of the
# lighter "it costs one evening".
HEAVY_ZERO_STEPS = {
    "nadi": (
        "An early agreement on who rests first when both are tired helps "
        "most there."
    ),
    "bhakoot": (
        "A plan for home and savings, made early and written down, helps "
        "most there."
    ),
}


def zero_start(koota: Koota) -> str:
    """Takes a koota without points. Gives the line that names it as the
    other good place to begin.
    """
    start = (
        f"The other good place to begin is {koota.name}, where this pair has "
        "no points."
    )
    if koota.id in HEAVY_ZERO_STEPS:
        return f"{start} {HEAVY_ZERO_STEPS[koota.id]}"
    return (
        f"{start} A clear agreement helps there sooner than anywhere else, "
        "and it costs one evening."
    )


def fits_section(facts: dict) -> dict:
    """Gives one way of living together for each koota."""
    who = facts["who"]
    match = facts["match"]
    rows = []
    for koota in match.kootas:
        rows.append([
            koota.name, f"{number_text(koota.points)} of {koota.most}",
            WAYS[koota.id][share_of(koota)],
        ])
    groups = by_share(facts)
    leads = leading_kootas(match)
    begin = (
        f"{leads[0].name} brings the most points, so its line in the table is "
        "a good place to begin."
    )
    if len(leads) > 1:
        begin = (
            f"{koota_names(leads)} bring the most points, equal for each, so "
            "their lines in the table are a good place to begin."
        )
    paragraphs = [
        f"What fits best with {who['two']} is a way of living together, and "
        "each koota has an idea for it. Where a koota has all its points, the "
        "idea uses what comes easily. Where it has few or none, the idea gives "
        "the difference a place of its own.",
        begin,
    ]
    if groups["none"]:
        paragraphs.append(zero_start(groups["none"][-1]))
    paragraphs.append(
        f"{share_line(facts)} The tables of all 27 stars are in the chapter "
        f"\"{INTEREST}\"."
    )
    when = []
    for role in facts["roles"]:
        dates = role["stretch"].dates
        if role["role"] == "strongest":
            when.append(f"New habits for two have the most common support from "
                        f"{dates}.")
        elif role["role"] == "another":
            when.append(f"Another time to settle something new is {dates}.")
        else:
            when.append(f"From {dates}, keep agreements simple and change "
                        "little.")
    helps = "Choose two lines of the table, one each, and try them for a month."
    if facts["voice"] == FAMILY:
        helps = (
            "Show the couple this table and let each of the two choose one "
            "line to try for a month."
        )
    return section(
        "fits", f"Ways of living together that suit {who['pair']}",
        paragraphs,
        table={"head": ["Koota", "Points", "A way that suits this pair"],
               "rows": rows},
        rewrite=False,
        found=[
            f"Kootas with all their points: {len(groups['full'])}. With a part "
            f"of them: {len(groups['some'])}. With none: "
            f"{len(groups['none'])}.",
        ],
        when=when, helps=[helps],
        facts=["Each line follows from the points of that koota. The ideas are "
               "our own"],
    )


# Two questions for a quiet evening from each koota. Our own words.
TALKS = {
    "varna": (
        "What does a good life look like when nobody else is watching?",
        "Which belief from home is worth keeping, and which one is not?",
    ),
    "vashya": (
        "Who decides about small things, and who about large ones?",
        "How would each of the two like to be asked for a favour?",
    ),
    "tara": (
        "What gives each of the two strength after a hard week?",
        "How would one notice that the other is tired?",
    ),
    "yoni": (
        "How much closeness feels right on an ordinary day?",
        "Which small gesture says more than words?",
    ),
    "maitri": (
        "What do the two laugh about together?",
        "When opinions differ, what helps both to stay friends?",
    ),
    "gana": (
        "Is the best evening loud, quiet or a bit of both?",
        "What does each of the two do in the first minute of a quarrel?",
    ),
    "bhakoot": (
        "Where may the two live in five years, and near whom?",
        "How are earning, saving and spending to be shared?",
    ),
    "nadi": (
        "How do the days begin and end: early or late, fast or slow?",
        "Which habit may the other one find hardest to live with?",
    ),
}
TALKS_SHOWN = 4  # kootas with the smallest share of their points


def talks_section(facts: dict) -> dict:
    """Gives questions for the two, from the kootas with the smallest share
    of their points: there a talk may tell more than any table.
    """
    match = facts["match"]
    chosen = sorted(
        match.kootas, key=lambda koota: (koota.points / koota.most,
                                         -koota.most),
    )[:TALKS_SHOWN]
    cards = []
    for koota in chosen:
        cards.append(card(
            koota.name, [],
            tag=f"{number_text(koota.points)} of {koota.most}",
            look="plain", lists=[("Questions for both", list(TALKS[koota.id]))],
        ))
    return section(
        "talks", "Questions worth asking before a decision",
        [
            "A count of stars cannot know how two people talk to each other. "
            f"In this match {koota_names(chosen)} have the smallest share of "
            "their points, so these questions come from them. There are no "
            "right answers. What counts is that both can speak freely.",
        ],
        rewrite=False, cards=cards,
        helps=[
            "Take one question an evening, let each of the two answer without "
            "being interrupted, and stop while it is still pleasant.",
        ],
    )


def padas_text(fit: StarFit) -> str:
    """Takes a star part. Gives "all padas" or "padas 1 and 2"."""
    if len(fit.padas) == 4:
        return "all padas"
    if len(fit.padas) == 1:
        return f"pada {fit.padas[0]}"
    numbers = []
    for pada in fit.padas:
        numbers.append(str(pada))
    return f"padas {join_words(numbers)}"


def star_rows(fits: list[StarFit]) -> list[list[str]]:
    """Takes the stars, best first. Gives the rows of the table."""
    rows = []
    for fit in fits[:STARS_SHOWN]:
        rows.append([
            f"{fit.place.star_name}, {padas_text(fit)}",
            sign_name(fit.place.sign_name), number_text(fit.total), fit.reason,
        ])
    return rows


def top_stars(fits: list[StarFit]) -> str:
    """Says which star has the highest total, or which ones share it."""
    highest = fits[0].total
    names = []
    for fit in fits:
        name = f"{fit.place.star_name} in {sign_name(fit.place.sign_name)}"
        if fit.total == highest:
            names.append(name)
    verb = "has" if len(names) == 1 else "share"
    return (
        f"{join_words(names)} {verb} the highest total, "
        f"{number_text(highest)} of {MOST_POINTS}."
    )


def your_stars_section(facts: dict) -> dict:
    """Shows which stars get the most points with the buyer's Moon. It
    stands in the chapter "For interest only".
    """
    who = facts["who"]
    moon = facts["you"]["moon"]
    return section(
        "fits-you", f"The 27 stars and {who['you']['of']} Moon",
        [
            "For interest only, here are the stars that get the most points "
            f"with {who['you']['of']} Moon in {moon.star_name}. The reason "
            "names the lords, the distance of the signs, the animals, the "
            "temperaments and the nadis. This side always comes first.",
            "This is a table of numbers about Moons. It is no reason to look "
            "for somebody else. A star with many points belongs to millions of "
            "people, and the table knows none of them.",
        ],
        table={"head": ["Star", "Sign", "Points", "Why"],
               "rows": star_rows(facts["fits_you"])},
        rewrite=False, found=[top_stars(facts["fits_you"])],
        facts=["A star that lies in two signs is counted once for each sign"],
        when=["These tables do not change with time; the dates of the two "
              "charts are in the chapter \"When\"."],
        helps=["Read the tables for curiosity only. A proposal is about two "
               "people, not about a list of stars."],
    )


def partner_stars_section(facts: dict) -> dict:
    """Shows the same for the partner's Moon."""
    who = facts["who"]
    moon = facts["partner"]["moon"]
    shared = []
    own_names = []
    for fit in facts["fits_you"][:STARS_SHOWN]:
        own_names.append((fit.place.star, fit.place.sign))
    for fit in facts["fits_partner"][:STARS_SHOWN]:
        if (fit.place.star, fit.place.sign) in own_names:
            shared.append(
                f"{fit.place.star_name} in {sign_name(fit.place.sign_name)}"
            )
    # With one Moon for both, the two lines would be the same.
    found = top_stars(facts["fits_partner"])
    if found == top_stars(facts["fits_you"]):
        found = "Here too, " + found
    common = (
        "The two tables have no star in common. Each Moon has its own circle "
        "of easy company, which can be an idea for whom to invite."
    )
    if shared:
        common = (
            f"Both lists contain {join_words(shared)}. Friends and relatives "
            f"with such a Moon may get along easily with {who['both']}."
        )
    return section(
        "fits-partner", f"The 27 stars and {who['partner']['of']} Moon",
        [
            f"The same for {who['partner']['of']} Moon in {moon.star_name}, "
            "counted from the other side of the tables.",
            common,
            "Points between friends or relatives have no old rule behind them. "
            "Using the table in this way is a modern idea, for curiosity "
            "only.",
        ],
        table={"head": ["Star", "Sign", "Points", "Why"],
               "rows": star_rows(facts["fits_partner"])},
        rewrite=False, found=[found],
    )


# --- How we worked this out --------------------------------------------------

# The same in every report. The public method page can show it too.
METHOD_TEXT = [
    "The match uses the sidereal Moon of both people, with Lahiri ayanamsha. "
    "Sign, nakshatra and pada of the two Moons decide all 36 points. The "
    "eight kootas and their weights are those of Muhurta Chintamani, chapter "
    "6, verse 21. The points inside each koota follow Daivajna Manohara, as "
    "quoted in the commentary Piyushadhara.",
    "Three things are custom and not verse: the half point in Vashya, the "
    "steps 1 to 3 in Yoni, and the mark of 18 points. For Vashya we use the "
    "chart of the commentary Maniprabha, because it comes with a complete "
    "worked example, and our program gives the same 24.5 points for it.",
    "A 0 in Nadi or Bhakoot can be set aside by six rules. Five of them stand "
    "in Muhurta Chintamani 6.32, 6.33 and 6.37, and one is quoted in its "
    "commentary from an older work. The points never change. Exceptions that "
    "we only found on modern websites are not used.",
    "Mars is checked from the lagna, the Moon and Venus, with three common "
    "exceptions, just as in the free kundli. It has no part in the 36 points.",
    "For the dates, each chart gets its own monthly scores for marriage, with "
    "the same rules as in the Marriage Timing Report. Then each month takes the "
    "lower score of the two. The classical texts time the marriage of one "
    "chart at a time, so this way of joining two charts is a modern method.",
    "Where each Moon falls in the other chart, the friendship of the two 7th "
    "lords and of the two D9 lagna lords, and Venus and Jupiter put side by "
    "side are modern ways of comparing charts. They give no points.",
    NO_PORUTHAMS,
]


def method_section() -> dict:
    """Explains the calculation and names the sources. No AI touches it."""
    return section(
        "method", "How the match was calculated", list(METHOD_TEXT),
        rewrite=False,
    )


def limits_section() -> dict:
    """Says why other pages show other numbers, and what is not counted."""
    return section(
        "limits", "Why another page may show another total",
        [
            "Printed tables have differed for centuries. Vashya can differ by "
            "up to 2 points, Yoni by 1 or 2, and Gana by up to 2 in common "
            "charts, depending on the edition. Some programs give Bhakoot its "
            "7 points back when it is set aside.",
            "Gana differs most often. Some apps use a table that is also in "
            "the open-source program PyJHora 5.0.6, which names the Saravali "
            "website as its source. Where that table gives another number "
            "for this pair, the first chapter shows it, with the total it "
            "would give. Our own total does not change.",
            "A birth time that is wrong by an hour moves the Moon by about "
            "half a degree. Near the border of a star or a sign this can "
            "change the total. The lagna and D9 need an exact time, the Moon "
            "is more patient.",
            "We compared all 11,664 pairs of padas with PyJHora, another "
            "program. Graha Maitri and Nadi are the same everywhere. In the "
            "other kootas we looked up each difference in the old texts and "
            "wrote down the reason.",
            "Astrology is a tradition, and there is no scientific proof for "
            "it. No count of points can know how two people treat each other.",
        ],
        rewrite=False,
    )


def clock_rows(chart: Chart, partner: Chart, side: str) -> list[dict]:
    """Works the match out again with one birth moved by 15 and 60 minutes.
    Gives who moved, the minutes, the points and in which charts Mars counts.
    """
    charts = {"you": chart, "partner": partner}
    rows = []
    for name in ("", "you", "partner"):
        for minutes in (CLOCK_MOVES if name else (0,)):
            pair = dict(charts)
            if name:
                pair[name] = moved_chart(charts[name], minutes)
            rows.append({
                "who": name, "minutes": minutes,
                "total": match_charts(
                    pair["you"], pair["partner"], side
                ).total,
                "mars": tuple(
                    MARS_COUNTS[answer_manglik(one)["level"]]
                    for one in pair.values()
                ),
            })
    return rows


def clock_result(facts: dict) -> str:
    """Says what the moved births change in the points and in Mars."""
    rows = facts["clock_rows"]
    first = rows[0]
    changed = sorted({
        row["total"] for row in rows if row["total"] != first["total"]
    })
    if changed:
        others = join_words([number_text(total) for total in changed])
        points = (
            f"With one of these births moved, the total becomes {others} at "
            "least once. The Moon stands near the border of a star or a sign, "
            "so it is worth checking that birth time."
        )
    else:
        points = (
            "The total stays the same every time, even with an error of a "
            "whole hour. The 36 points need the right day and roughly the "
            "right hour."
        )
    if any(row["mars"] != first["mars"] for row in rows):
        mars = (
            "The answer on Mars changes in at least one line. It is counted "
            "from the lagna as well, which moves on about every two hours."
        )
    else:
        mars = "The answer on Mars does not change either."
        if changed:
            mars = "The answer on Mars does not change."
    return f"{points} {mars}"


def clock_section(facts: dict) -> dict:
    """Shows what a wrong birth time would change in the match."""
    who = facts["who"]
    names = {
        "you": f"{who['you']['Of']} birth",
        "partner": f"{who['partner']['Of']} birth",
    }
    counts_for = {
        (True, True): "both", (False, False): "neither",
        (True, False): who["you"]["name"],
        (False, True): who["partner"]["name"],
    }
    rows = []
    for row in facts["clock_rows"]:
        born = "As given"
        if row["who"]:
            size = "1 hour" if abs(row["minutes"]) == 60 else "15 minutes"
            way = "later" if row["minutes"] > 0 else "earlier"
            born = f"{names[row['who']]}, {size} {way}"
        rows.append([
            born, number_text(row["total"]), counts_for[row["mars"]],
        ])
    return section(
        "clock", "If a birth time is not exact",
        [
            "In many families nobody knows both birth times to the minute. "
            "So the match was worked out again with one of the two births a "
            "quarter of an hour and a whole hour earlier and later.",
            clock_result(facts),
        ],
        table={
            "head": ["Births", "Of 36", "Mars counts for"], "rows": rows,
        },
        rewrite=False,
        helps=[
            "Ask both families where the birth time comes from: a certificate, "
            "a note or memory.",
        ],
    )


def last_section(facts: dict) -> dict:
    """Ends the book with the sentences about free consent."""
    heading = "Before you close this book"
    if facts["voice"] == FAMILY:
        heading = "Before this book is closed"
    return section(
        "last-word", heading,
        [
            "As said at the start, the points are a summary from tradition. "
            "If this book gave a few good questions to ask each other, it has "
            "done its work.",
            CONSENT,
        ],
        rewrite=False, own_words=DOSHA_WORDS,
    )


# --- Drawings ----------------------------------------------------------------

def you_and_partner(facts: dict) -> list[tuple[str, str]]:
    """Gives the legend of the drawings with two coloured points: red for
    the buyer's chart, yellow for the partner's.
    """
    who = facts["who"]
    return [
        ("red", who["you"]["Name"]), ("marigold", who["partner"]["Name"]),
    ]


def gauge_drawing(facts: dict) -> dict:
    """Draws 36 small fields in a half circle, filled up to the total."""
    total = facts["match"].total
    scene = Scene(224)
    x, y = 160, 158
    wide = 180 / MOST_POINTS
    for number in range(MOST_POINTS):
        start = -90 + number * wide
        end = start + wide - 0.8
        step = number // 3
        look = "field"
        if number + 1 <= total:
            look = "marigold"
        scene.ring(x, y, 92, 124, start, end, look, "fade", step)
        if number + 0.5 == total:
            middle = start + wide / 2
            scene.ring(x, y, 92, 124, start, middle, "marigold", "fade", step)
    scene.line(x, y - 126, x, y - 134, "line-ink", 1.5)
    scene.words(x, 18, f"{USUAL_MARK}, half", look="muted")
    tip = point_at(x, y, 84, -90 + total / MOST_POINTS * 180)
    scene.line(x, y, tip[0], tip[1], "line-ink", 4, "swing")
    scene.circle(x, y, 8, "ink")
    scene.words(48, y + 18, "0", look="muted")
    scene.words(272, y + 18, str(MOST_POINTS), look="muted")
    words = f"{number_text(total)} of {MOST_POINTS} points"
    scene.words(x, y + 44, words, 22, bold=True)
    return scene.finish(
        "answer", "The old count of 36",
        "Each small field is one guna, one point. Yellow fields are the "
        "points of the two Moons, grey fields the points they do not have.",
        f"{words}. The usual mark is {USUAL_MARK}.",
        [("marigold", "A point of the two Moons"),
         ("field", "A point they do not have")],
    )


def stairs_drawing(facts: dict) -> dict:
    """Draws each koota as a row with one box for each possible point."""
    kootas = facts["match"].kootas
    tall = 29
    scene = Scene(len(kootas) * tall + 6)
    texts = []
    for number, koota in enumerate(kootas):
        top = number * tall + 4
        scene.words(10, top + 15, koota.name, 14, bold=True, side="start")
        for place in range(koota.most):
            x = 108 + place * 20
            step = number + place // 2
            scene.box(x, top, 17, 20, "open", 3)
            if place + 1 <= koota.points:
                scene.box(x, top, 17, 20, "marigold", 3, "pop", step)
            elif place + 0.5 == koota.points:
                scene.box(x, top, 8.5, 20, "marigold", 3, "pop", step)
        text = f"{number_text(koota.points)} of {koota.most}"
        scene.words(312, top + 15, text, look="muted", side="end")
        texts.append(f"{koota.name} {text}")
    return scene.finish(
        "score", "Eight steps of one to eight points",
        "A yellow box is a point the pair has, an empty one a point it does "
        "not have.",
        f"{', '.join(texts)}.",
        [("marigold", "A point the pair has"),
         ("open", "A point it does not have")],
    )


def groups_drawing(facts: dict) -> dict:
    """Draws in which of the old groups the two Moons stand."""
    who = facts["who"]
    you = facts["you"]["moon"]
    other = facts["partner"]["moon"]
    varna = ("1", "2", "3", "4")
    gana = []
    for group in GANA_GROUPS:
        gana.append(GANA_WORDS[group])
    lines = (
        ("Varna", varna, str(you.varna), str(other.varna)),
        ("Vashya", VASHYA_GROUPS, you.vashya, other.vashya),
        ("Gana", gana, GANA_WORDS[you.gana], GANA_WORDS[other.gana]),
        ("Nadi", NADI_GROUPS, you.nadi, other.nadi),
    )
    scene = Scene(len(lines) * 72)
    texts = []
    for number, (name, groups, own, others) in enumerate(lines):
        top = number * 72
        scene.words(10, top + 15, name, 14, bold=True, side="start")
        wide = 300 / len(groups)
        for place, group in enumerate(groups):
            x = 10 + place * wide
            look = "paper"
            if group in (own, others):
                look = "field"
            scene.box(x + 1, top + 22, wide - 2, 40, look, 5)
            scene.words(x + wide / 2, top + 37, group)
            spots = []
            if group == own:
                spots.append("red")
            if group == others:
                spots.append("marigold")
            for spot, colour in enumerate(spots):
                shift = (spot - (len(spots) - 1) / 2) * 16
                scene.circle(x + wide / 2 + shift, top + 51, 6, colour, 1,
                             "pop", number * 2 + spot)
        texts.append(
            f"{name}: {who['you']['name']} {own}, {who['partner']['name']} "
            f"{others}"
        )
    return scene.finish(
        "kootas", "Where the two Moons stand",
        "Four of the eight kootas are such groups. Grey fields hold a Moon; "
        "two points in one field mean the same group.",
        f"{'. '.join(texts)}.",
        you_and_partner(facts),
    )


def arc_points(
    x: float, y: float, radius: float, start: float, end: float
) -> list[tuple]:
    """Gives points on a part of a circle, clockwise from start to end."""
    count = max(int((end - start) / 6), 2)
    points = []
    for number in range(count + 1):
        angle = start + (end - start) * number / count
        points.append(point_at(x, y, radius, angle))
    return points


def tara_drawing(facts: dict) -> dict:
    """Draws the ring of 27 stars and the two counts between the Moons."""
    who = facts["who"]
    you = facts["you"]["moon"]
    other = facts["partner"]["moon"]
    scene = Scene(260)
    x, y = 160, 126
    part = 360 / 27
    for number in range(27):
        look = "field" if number % 2 else "pale"
        if number == other.star:
            look = "marigold"
        if number == you.star:
            look = "red"
        scene.ring(x, y, 94, 118, number * part, (number + 1) * part, look)
    scene.circle(x, y, 118, "line-ink", 1.5, "trace")
    scene.circle(x, y, 94, "line-ink", 1, "trace", 1)
    own_angle = (you.star + 0.5) * part
    other_angle = (other.star + 0.5) * part
    words = f"Both Moons are in {you.star_name}."
    if you.star == other.star:
        # One field for both: the outer half is the buyer's, the inner half
        # the partner's.
        scene.ring(x, y, 94, 106, you.star * part, (you.star + 1) * part,
                   "marigold")
        scene.words(x, y - 2, "one star", 18, bold=True)
        scene.words(x, y + 18, "for both", 14, "muted")
    else:
        counts = (
            (own_angle, other_angle, star_count(you, other), 78, "line-red"),
            (other_angle, own_angle, star_count(other, you), 78,
             "line-marigold"),
        )
        for number, (start, end, count, radius, look) in enumerate(counts):
            if end < start:
                end += 360
            scene.path(
                arc_points(x, y, radius, start + 2, end - 2), look, 3,
                move="trace", step=number * 4,
            )
            spot = point_at(x, y, radius - 24, (start + end) / 2)
            scene.words(spot[0], spot[1] + 6, str(count), 18, bold=True,
                        move="fade", step=number * 4 + 2)
        words = (
            f"{star_count(you, other)} stars from {you.star_name} to "
            f"{other.star_name}, {star_count(other, you)} stars back."
        )
    return scene.finish(
        "tara", "From star to star",
        "The ring begins at the top with Ashwini and runs clockwise. The "
        "numbers count the stars on each way, with both ends.",
        words,
        [("red", f"{who['you']['Name']}: {you.star_name}"),
         ("marigold", f"{who['partner']['Name']}: {other.star_name}")],
    )


def maitri_drawing(facts: dict) -> dict:
    """Draws the two lords of the Moon signs and how they see each other."""
    who = facts["who"]
    you = facts["you"]["moon"]
    other = facts["partner"]["moon"]
    words = {"friend": "friend", "neutral": "neutral", "enemy": "opponent"}
    scene = Scene(156)
    scene.planet(you.lord, 46, 66, 64, "pop", 0)
    scene.planet(other.lord, 274, 66, 64, "pop", 1)
    scene.words(46, 122, you.lord, 15, bold=True)
    scene.words(274, 122, other.lord, 15, bold=True)
    scene.words(46, 141, who["you"]["name"], look="muted")
    scene.words(274, 141, who["partner"]["name"], look="muted",
                side="end" if facts["voice"] == FAMILY else "middle")
    if you.lord == other.lord:
        scene.line(90, 66, 230, 66, "line-marigold", 4, "trace", 2)
        scene.words(160, 54, "one planet", 15, bold=True)
        alt = f"{you.lord} rules both Moon signs."
    else:
        there = words[friendship(you.lord, other.lord)]
        back = words[friendship(other.lord, you.lord)]
        scene.line(90, 48, 228, 48, "line-ink", 2, "trace", 2)
        scene.path([(220, 42), (230, 48), (220, 54)], "line-ink", 2,
                   move="fade", step=4)
        scene.words(160, 38, there, 15, bold=True, move="fade", step=4)
        scene.line(230, 86, 92, 86, "line-ink", 2, "trace", 5)
        scene.path([(100, 80), (90, 86), (100, 92)], "line-ink", 2,
                   move="fade", step=7)
        scene.words(160, 108, back, 15, bold=True, move="fade", step=7)
        alt = (
            f"{you.lord} sees {other.lord} as {there}. {other.lord} sees "
            f"{you.lord} as {back}."
        )
    return scene.finish(
        "maitri", "How the two lords see each other",
        f"The upper arrow goes from {who['you']['of']} planet to "
        f"{who['partner']['of']}, the lower one comes back.",
        alt,
    )


def bhakoot_drawing(facts: dict) -> dict:
    """Draws the twelve signs and the distance between the two Moons."""
    you = facts["you"]["moon"]
    other = facts["partner"]["moon"]
    there = count_houses(you.sign, other.sign)
    back = count_houses(other.sign, you.sign)
    scene = Scene(264)
    x, y = 160, 130
    for number in range(12):
        look = "pale" if number % 2 else "field"
        glyph = "line-ink"
        if number == other.sign:
            look = "marigold"
        elif number == you.sign:
            look = "red"
            glyph = "line-light"
        start = number * 30
        scene.ring(x, y, 84, 122, start + 0.6, start + 29.4, look, "fade",
                   number)
        point = point_at(x, y, 103, start + 15)
        scene.sign(number, point[0], point[1], 22, glyph, "fade", number)
    if you.sign == other.sign:
        spot = point_at(x, y, 72, you.sign * 30 + 15)
        scene.circle(spot[0], spot[1], 6, "red", 1, "pop", 8)
        scene.words(x, y - 4, "same", 20, bold=True)
        scene.words(x, y + 18, "sign", 20, bold=True)
        alt = f"Both Moons are in {you.sign_name}."
    else:
        first = point_at(x, y, 80, you.sign * 30 + 15)
        second = point_at(x, y, 80, other.sign * 30 + 15)
        scene.line(first[0], first[1], second[0], second[1], "line-marigold",
                   3, "trace", 6)
        scene.box(x - 47, y - 22, 94, 44, "white", 10)
        scene.words(x, y + 6, f"{there} and {back}", 18, bold=True)
        alt = (
            f"{other.sign_name} is sign {there} from {you.sign_name}, and "
            f"{you.sign_name} is sign {back} from {other.sign_name}."
        )
    return scene.finish(
        "bhakoot", "The distance between the Moon signs",
        "The signs run clockwise from Aries at the top. The sign of the one is "
        "counted from the sign of the other.",
        alt,
        you_and_partner(facts),
    )


def mars_drawing(facts: dict) -> dict:
    """Draws the house of Mars from three points, in both charts."""
    who = facts["who"]
    you = facts["you"]["mars"]
    partner = facts["partner"]["mars"]
    scene = Scene(206)
    scene.planet("Mars", 26, 22, 34, "pop")
    scene.words(48, 27, "Mars", 14, bold=True, side="start")
    scene.words(150, 27, who["you"]["Name"], 14, bold=True)
    scene.words(256, 27, who["partner"]["Name"], 14, bold=True)
    texts = []
    for number, rows in enumerate(zip(you["rows"], partner["rows"])):
        top = 48 + number * 53
        point = MARS_POINTS[rows[0]["from"]].removeprefix("the ")
        scene.words(10, top + 27, f"from {point}", side="start")
        for place, row in enumerate(rows):
            x = 100 + place * 106
            look = "marigold" if row["manglik"] else "field"
            scene.box(x, top, 100, 44, look, 7, "pop", number * 2 + place)
            scene.words(x + 50, top + 19, f"{row['house']} house", 14,
                        bold=True)
            result = MARS_SHORT[row["manglik"]]
            scene.words(x + 50, top + 36, result)
            owner = who["you"]["name"] if place == 0 else who["partner"]["name"]
            texts.append(
                f"From {MARS_POINTS[row['from']]}, {owner}: {row['house']} "
                f"house, {result}"
            )
    return scene.finish(
        "mars", "Mars, counted three times",
        "Yellow fields are the houses in which the old rule counts Mars, "
        "grey fields those in which it does not.",
        f"{'. '.join(texts)}.",
        [("marigold", "Mars counts here"), ("field", "Mars does not count")],
    )


def clocks_drawing(facts: dict) -> dict:
    """Draws the three running dashas of both people next to each other."""
    who = facts["who"]
    you = facts["you"]["running"]
    partner = facts["partner"]["running"]
    scene = Scene(len(you) * 82 + 24)
    scene.words(10, 15, who["you"]["Name"], 14, bold=True, side="start")
    scene.words(310, 15, who["partner"]["Name"], 14, bold=True, side="end")
    texts = []
    for number, (own, other) in enumerate(zip(you, partner)):
        top = 24 + number * 82
        scene.box(10, top, 300, 74, "paper", 8)
        scene.planet(own["lord"], 38, top + 28, 38, "pop", number * 3)
        scene.planet(other["lord"], 282, top + 28, 38, "pop", number * 3 + 1)
        scene.words(160, top + 20, own["name"], 14, bold=True)
        scene.words(62, top + 40, own["lord"], side="start")
        scene.words(258, top + 40, other["lord"], side="end")
        scene.words(18, top + 65, f"to {own['end']}", look="muted",
                    side="start")
        scene.words(302, top + 65, f"to {other['end']}", look="muted",
                    side="end")
        texts.append(
            f"{own['name']}: {who['you']['name']} {own['lord']} until "
            f"{own['end']}, {who['partner']['name']} {other['lord']} until "
            f"{other['end']}"
        )
    return scene.finish(
        "clocks", "Two clocks on one day",
        "The long, the middle and the short period of each chart. A period "
        "that ends within a week of the day this book was made is shown "
        "with the one that follows it.",
        f"{'. '.join(texts)}.",
    )


def calendars_drawing(facts: dict) -> dict:
    """Draws the scores of both people and the months good for both."""
    timing = facts["timing"]
    count = len(timing.months)
    # The calendar leaves room for the number 5.5 on its left.
    left = 36
    wide = (310 - left) / count
    floor = 128
    scene = Scene(156)
    for place, month in enumerate(timing.months):
        if month.level == "good":
            scene.box(left + place * wide, 14, wide + 0.2, floor - 14,
                      "pale", 0, "fade", place * 10 // count)
    for score in (0, 5.5):
        line = floor - score * 11
        look = "line-ink" if score == 0 else "line-dots"
        scene.line(left, line, 310, line, look, 1.2)
    scene.words(left - 6, floor - 5.5 * 11 + 5, "5.5", look="muted",
                side="end")
    for number, (points, look) in enumerate((
        (facts["points_partner"], "line-marigold"),
        (facts["points_you"], "line-red"),
    )):
        path = []
        for place, score in enumerate(points):
            height = floor - score * 11
            path.append((left + place * wide, height))
            path.append((left + (place + 1) * wide, height))
        scene.path(path, look, 2.2, move="trace", step=number * 3)
    for place, month in enumerate(timing.months):
        if month.month.month != 1:
            continue
        x = left + place * wide
        scene.line(x, floor, x, floor + 7, "line-ink", 1)
        if count - place >= 10:
            scene.words(x + 2, floor + 18, str(month.month.year), look="muted",
                        side="start")
    good = 0
    for block in facts["blocks"]:
        good += block["good_months"]
    who = facts["who"]
    return scene.finish(
        "together-years", "Two calendars, laid over each other",
        "The higher a line, the more support for marriage in that chart. Above "
        "the dotted line a month reaches 5.5, the supportive mark.",
        f"{good} of {count} months are supportive in both charts. Best common "
        f"window: {timing.best.dates}.",
        [("line-red", who["you"]["Name"]),
         ("line-marigold", who["partner"]["Name"]),
         ("pale", "Months at 5.5 or more in both charts"),
         ("line-dots", "The mark of 5.5")],
    )


def blocks_drawing(facts: dict) -> dict:
    """Draws the common average of each of the seven years."""
    best = best_blocks(facts)
    rows = []
    for block in facts["blocks"]:
        look = "field"
        if block in best:
            look = "marigold"
        rows.append({
            "name": block["dates"], "value": block["together"],
            "text": str(block["together"]), "look": look,
        })
    return bars_scene(
        "together-years", "The seven years, compared",
        "Common average from 0 to 10. Yellow marks the highest, grey the "
        "others.", rows, 10,
    )


def timeline_drawing(facts: dict) -> dict:
    """Draws the common months with their bands and the named windows. The
    antardashas and new mahadashas of one chart are left out, because the
    months belong to two charts; the text names those of both.
    """
    timing = facts["timing"]
    book = facts["book"]
    names = book["topic"].names
    drawing = timeline_scene(
        "when", "marriage", timing, [], book["today"],
        roles=facts["roles"], bands=bands(timing), names=names,
    )
    drawing["title"] = "The common marriage timeline"
    drawing["note"] = (
        f"Each bar is one month from {timing.months[0].month} to "
        f"{timing.months[-1].month}; its height is the common score, the "
        "lower of the two charts. Filled bars are the stronger common months, "
        "grey bars ordinary and empty bars quieter."
    )
    drawing["alt"] = drawing["alt"].replace(
        "No antardasha runs in these months, because the 120-year cycle of "
        "dashas is complete.", ""
    ).strip()
    for entry in drawing.get("legend", []):
        entry["label"] = re.sub(
            r"^Your (\w+) months$", r"\1 common months", entry["label"]
        )
        entry["label"] = capital(entry["label"])
    return drawing


def stars_drawing(after: str, title: str, fits: list[StarFit]) -> dict:
    """Draws the 27 stars around one Moon: the longer, the more points.

    For a star that lies in two signs the higher total is drawn. The numbers 1
    to 3 are the first three rows of the table.
    """
    scene = Scene(296)
    x, y = 160, 148
    part = 360 / 27
    best = {}
    places = {}
    for number, fit in enumerate(fits):
        star = fit.place.star
        best[star] = max(best.get(star, 0), fit.total)
        if number < 3:
            places.setdefault(star, []).append(str(number + 1))
    for radius in (80, 120):
        scene.circle(x, y, radius, "line-soft", 1)
    for star in range(27):
        look = "marigold" if star in places else "field"
        outer = 40 + best[star] / MOST_POINTS * 80
        scene.ring(x, y, 38, outer, star * part + 0.6, (star + 1) * part - 0.6,
                   look, "fade", star // 3)
        if star in places:
            spot = point_at(x, y, 134, (star + 0.5) * part)
            scene.words(spot[0], spot[1] + 5, "+".join(places[star]), 14,
                        bold=True)
    scene.words(x, y - 3, "this", 14, bold=True)
    scene.words(x, y + 14, "Moon", 14, bold=True)
    texts = []
    for fit in fits[:3]:
        texts.append(f"{fit.place.star_name} {number_text(fit.total)}")
    return scene.finish(
        after, title,
        "Ashwini is at the top, and the stars run clockwise. The inner line is "
        "18 points, the outer one 36. Yellow marks the first three rows of the "
        "table.",
        f"The highest totals: {', '.join(texts)}.",
    )


# --- The top of the report ---------------------------------------------------

def strongest_point(facts: dict) -> str:
    """Gives the key point about the strongest common stretch, with its
    margin: the span close to the top when it is wider, or "by a small
    margin" when another stretch comes close.
    """
    timing = facts["timing"]
    best = timing.best
    if span_is_wider(timing):
        first, last = span_places(timing)
        return (
            "Common support stays close to its highest from "
            f"{timing.months[first].month} to {timing.months[last].month}."
        )
    return f"Both charts support marriage most from {best.dates}."


def maha_point(facts: dict) -> str:
    """Gives the key point about the first new mahadasha in either chart,
    or "". No age is given, because there are two people.
    """
    who = facts["who"]
    for key, changes in (("you", facts["book"]["maha_changes"]),
                         ("partner", facts["maha_partner"])):
        for change in changes:
            line = (
                f"{who[key]['Of']} {change['lord']} mahadasha begins on "
                f"{change['start']}."
            )
            return capital(line)
    return ""


def key_points(facts: dict) -> list[str]:
    """Takes the facts. Gives the report in four to six short lines.

    Three fixed lines come first: the total against 18 and 20.8, Nadi and
    Bhakoot with the weakest koota, and Mars in both charts. Then the
    strongest common stretch, the next twelve months and, if there is room,
    the wider view below 18 or a new mahadasha.
    """
    points = [total_line(facts), heavy_line(facts), mars_line(facts),
              strongest_point(facts)]
    timing = facts["timing"]
    today = facts["book"]["today"]
    if not (strongest_is_soon(timing, today)
            or nearest_is_the_top(timing, today)):
        line = coming_year_line(facts, short=True)
        if len(line) <= 120:
            points.append(line)
    extra = wider_point(facts)
    if not extra:
        extra = maha_point(facts)
    if extra and len(extra) <= 120:
        points.append(extra)
    return points[:6]


def focus_planets(facts: dict) -> list[dict]:
    """Takes the facts. Gives the buyer's planets to mark in the chart."""
    you = facts["you"]
    owner = facts["who"]["you"]
    candidates = [
        (you["moon"].lord, about("rules your Moon sign", owner)),
        (you["seventh"]["lord"], about("rules your 7th house", owner)),
        ("Moon", "decides the 36 points"),
    ]
    lords = facts["windows"][0]["you"]["reasons"]["lords"] \
        if facts["windows"] else []
    for window in facts["windows"]:
        if window["role"]["role"] == "strongest":
            lords = window["you"]["reasons"]["lords"]
    if lords:
        candidates.append((
            lords[0][1], "runs a period in the strongest common stretch",
        ))
    candidates.append(("Venus", "is the planet of love and marriage"))
    return pick_focus(candidates)


def drawings_for(facts: dict) -> list[dict]:
    """Gives the report's own drawings, without the one at the top."""
    who = facts["who"]
    drawings = [
        stairs_drawing(facts), groups_drawing(facts), tara_drawing(facts),
        maitri_drawing(facts), bhakoot_drawing(facts), mars_drawing(facts),
        timeline_drawing(facts), calendars_drawing(facts),
        blocks_drawing(facts),
        stars_drawing("fits-you", f"The stars around {who['you']['of']} Moon",
                      facts["fits_you"]),
        stars_drawing(
            "fits-partner", f"The stars around {who['partner']['of']} Moon",
            facts["fits_partner"],
        ),
    ]
    if facts["you"]["running"] and facts["partner"]["running"]:
        drawings.append(clocks_drawing(facts))
    return drawings


# --- The twelve months, from both charts ---------------------------------------

# The planets whose sign changes can touch a 7th house. Ketu is kept, because
# it can enter the 7th house of one chart while Rahu enters the 1st.
MOVERS = (
    "Jupiter", "Saturn", "Rahu", "Ketu", "Venus", "Mars", "Mercury", "Sun",
)
MOST_MONTH_DATES = 6
# Which days come first when a month has too many: a new antardasha, a slow
# planet that changes sign, a fast one entering a 7th house, a short
# period or a turn, a new or full moon or a fast 7th lord that moves on.
DATE_RANKS = {
    "antar": 0, "slow": 1, "enters": 2, "part": 3, "turns": 3, "moon": 4,
    "lord": 4,
}
SLOW = ("Jupiter", "Saturn", "Rahu", "Ketu")
YEAR_DATES_NOTE = (
    "Under \"Dates that matter\" each card lists only the days that touch "
    "the 7th house or the 7th lord of either chart, and the start of a new "
    "dasha period in either chart. Each card also names the chart that sets "
    "the pace that month, the one with the lower score."
)


def sky_days(chart: Chart, month) -> list[dict]:
    """Takes a month (at the buyer's birth place). Gives its sign changes,
    turns and new and full moons, the same for both charts.
    """
    start, end = month_limits(chart, month)
    days = []
    for planet in MOVERS:
        for change in sky.sign_changes(planet, start, end):
            days.append({"moment": change.moment, "kind": "enters",
                         "planet": planet, "sign": change.sign_index,
                         "words": sky.entry_words(planet, change.moment)})
    for planet in sky.TURNING:
        for turn in sky.turns(planet, start, end):
            days.append({"moment": turn.moment, "kind": "turns",
                         "planet": planet, "sign": turn.sign_index,
                         "backwards": turn.backwards})
    for moon in sky.moon_days(start, end):
        days.append({"moment": moon.moment, "kind": "moon", "planet": "Moon",
                     "sign": moon.sign_index, "moon": moon.kind})
    return days


def touches(facts: dict, day: dict) -> tuple[list[str], list[str]]:
    """Takes a day of sky_days. Gives the charts whose 7th house it falls
    in, and those whose 7th lord moves on it ("you", "partner").
    """
    houses = []
    lords = []
    for key in ("you", "partner"):
        seventh = facts[key]["seventh"]
        if day["sign"] == SIGNS.index(seventh["sign"]):
            houses.append(key)
        if day["kind"] != "moon" and day["planet"] == seventh["lord"]:
            lords.append(key)
    return houses, lords


def owners_text(facts: dict, keys: list[str], what: str) -> str:
    """Takes "you" and/or "partner". Gives "the bride's 7th house" or "the
    7th house of both charts".
    """
    if len(keys) == 2:
        return f"the {what} of both charts"
    return f"{facts['who'][keys[0]]['of']} {what}"


def sky_line(facts: dict, day: dict, houses: list[str],
             lords: list[str]) -> str:
    """Takes a day that touches a 7th house or a 7th lord. Gives its line."""
    date = short_day(facts["charts"]["you"], day["moment"])
    sign = sign_name(SIGNS[day["sign"]])
    place = sign
    if houses:
        place = f"{sign}, {owners_text(facts, houses, '7th house')}"
    subject = with_the(day["planet"])
    if lords:
        subject = f"{subject}, {owners_text(facts, lords, '7th lord')},"
    if day["kind"] == "moon":
        words = "a day when results tend to show"
        if day["moon"] == "new moon":
            words = "a quiet point to begin something small"
        return (
            f"{date}, {day['moon']} in {place}: {words} in matters of "
            f"{area_of(7)}."
        )
    if day["kind"] == "turns":
        if day["backwards"]:
            return (
                f"{date}, {subject} turns retrograde in {place}: a time to "
                "check and revise."
            )
        return (
            f"{date}, {subject} moves forward again in {place}: what was "
            "held up may start to move."
        )
    if houses and day["planet"] in PASSING:
        return (
            f"{date}, {subject} {day['words']} {place}: "
            f"{PASSING[day['planet']][7]}."
        )
    if houses:
        return (
            f"{date}, {subject} {day['words']} {place}: its slow work turns to "
            f"{area_of(7)}."
        )
    return f"{date}, {subject} {day['words']} {place}."


def dasha_days(facts: dict, key: str, month) -> list[dict]:
    """Gives the dasha periods of one chart that begin in a month, as days
    with a line: a new antardasha, or a short period (pratyantardasha).
    """
    chart = facts["charts"]["you"]
    start, end = month_limits(chart, month)
    owner = facts["who"][key]["of"]
    days = []
    for part in facts["parts"][key]:
        if not start <= part["start"] < end or part["start"] < facts["now"]:
            continue
        date = short_day(chart, part["start"])
        lord = part["lord"]
        role = TOPIC.roles[lord].short
        # The first short period of an antardasha has the planet of the
        # antardasha itself, so it marks the start of a new antardasha.
        if lord == part["antar"]:
            days.append({
                "moment": part["start"], "rank": DATE_RANKS["antar"],
                "line": f"{date}, {owner} antardasha of {with_the(lord)} "
                        f"begins: {role}.",
            })
        else:
            days.append({
                "moment": part["start"], "rank": DATE_RANKS["part"],
                "line": f"{date}, {owner} short period of {with_the(lord)} "
                        f"(pratyantardasha) begins: {role}.",
            })
    return days


def month_days(facts: dict, month) -> list[dict]:
    """Gives the days of a month that matter for the pair: those of
    sky_days that touch a 7th house or a 7th lord, and the dasha periods of
    both charts that begin in it. At most MOST_MONTH_DATES, in date order.
    """
    found = dasha_days(facts, "you", month) + dasha_days(
        facts, "partner", month
    )
    for day in sky_days(facts["charts"]["you"], month):
        if day["moment"] < facts["now"]:
            continue
        houses, lords = touches(facts, day)
        if not houses and not lords:
            continue
        rank = DATE_RANKS[day["kind"]]
        if day["kind"] == "enters" and day["planet"] in SLOW:
            rank = DATE_RANKS["slow"]
        elif day["kind"] == "enters" and not houses:
            # A fast 7th lord changes sign every few weeks.
            rank = DATE_RANKS["lord"]
        found.append({
            "moment": day["moment"], "rank": rank,
            "line": sky_line(facts, day, houses, lords),
        })
    found.sort(key=lambda day: (day["rank"], day["moment"]))
    chosen = found[:MOST_MONTH_DATES]
    chosen.sort(key=lambda day: day["moment"])
    return chosen


def pace_words(facts: dict, place: int, month) -> str:
    """Takes the place of a month in the timing. Gives the words for the
    lead of its card: whose antardasha sets the pace, or that both charts
    stand level.
    """
    own = facts["points_you"][place]
    other = facts["points_partner"][place]
    if own == other:
        return ", with both charts at the same level"
    key = "you" if own < other else "partner"
    running = facts["charts"][key].dasha.at(
        month.middle.astimezone(timezone.utc)
    )
    if running is None:
        return f", with {facts['who'][key]['of']} chart setting the pace"
    antar = with_the(running[1].lord)
    return (
        f", with {facts['who'][key]['of']} antardasha of {antar} setting "
        "the pace"
    )


def pair_month_card(
    facts: dict, row: dict, before: dict | None = None
) -> dict:
    """Takes one of the twelve months and the one before it. Gives its card from both charts: the
    chart that sets the pace, the Sun's theme and the days that matter for
    the pair (month_days).
    """
    book = facts["book"]
    timing = facts["timing"]
    names = book["topic"].names
    month = row["month"]
    place = month - timing.months[0].month
    band = band_of(timing, row["score"])
    theme = book["topic"].months[row["house"]]
    last = None
    if before:
        last = {
            "month": before["month"], "score": before["score"],
            "band": band_of(timing, before["score"]),
            "dasha": pace_words(facts, place - 1, before["month"]),
        }
    paragraphs = [month_lead(
        names, row, band, pace_words(facts, place, month), last
    )]
    text = theme.theme
    tries = list(theme.move)
    if band == "quieter":
        text = theme.quiet or text
        tries = list(theme.quiet_try) or tries
    if not text.startswith("The Sun"):
        paragraphs.append(
            f"The Sun enters your {ordinal(row['house'])} house this month."
        )
    paragraphs.append(text)
    dates = [day["line"] for day in month_days(facts, month)]
    if not dates:
        dates = [
            f"No day of {month} after today touches either 7th house or "
            "begins a new dasha period."
        ]
    tag = names.bands[band]
    part = stretch_part(book, month)
    if part and band != "quieter":  # see month_card() in book.py
        tag = f"{tag}, {part}"
    return card(
        str(month), paragraphs, tag=tag, look=BAND_LOOKS[band],
        lists=[
            ("Try this", tries), ("Watch", list(theme.watch)),
            ("Dates that matter", dates),
        ],
    )


def pair_year_drawing(facts: dict) -> dict:
    """Draws the twelve months like the shared chapter, with the days of
    month_days marked.
    """
    book = facts["book"]
    timing = facts["timing"]
    rows = []
    for row in book["year"]:
        days = []
        for day in month_days(facts, row["month"]):
            local = day["moment"].astimezone(
                facts["charts"]["you"].local_time.tzinfo
            )
            days.append(local.day)
        rows.append({
            "month": row["month"], "score": row["score"],
            "level": row["level"], "band": band_of(timing, row["score"]),
            "sign": row["sign"], "days": days,
        })
    return year_scene("year", book["topic"].name, rows, book["topic"].names)


def year_part(facts: dict) -> tuple[list[dict], list[dict]]:
    """Gives the shared chapter of twelve months and its drawing, with the
    words of change_texts: the months are common months, and in the family
    version every "your" names the couple or the buyer's chart.

    The month cards and the drawing are made here from both charts
    (pair_month_card), not from the buyer's chart alone.
    """
    sections, _ = year_chapter(facts["book"])
    for item in sections:
        if item["id"] == "year-months":
            rows = facts["book"]["year"]
            item["cards"] = [
                pair_month_card(facts, row, before)
                for before, row in zip([None, *rows], rows)
            ]
        if item["id"] == "year":
            item["paragraphs"] = [
                text.replace(
                    "and the start of your own short dasha periods",
                    "and the start of the dasha periods of both charts",
                )
                for text in item["paragraphs"]
            ]
            item["paragraphs"].append(YEAR_DATES_NOTE)
    drawings = [pair_year_drawing(facts)]
    return change_texts(sections, facts), change_texts(drawings, facts)


def couple_reasons(facts: dict) -> list[dict]:
    """Says which planets of both charts are in the chapter on remedies."""
    reasons = []
    for key, chart in facts["charts"].items():
        who = facts["who"][key]
        reasons += person_reasons(
            chart, running_periods(chart, facts["now"]), who["name"],
            who["of"],
        )
    return reasons


def build_text(facts: dict) -> dict:
    """Takes the facts. Gives the top box, key points, drawing and sections."""
    year, drawings = year_part(facts)
    d9, slopes = d9_pair_section(facts)
    drawings = [*drawings_for(facts), *slopes, *drawings]

    kootas = [
        kootas_section(facts), varna_section(facts), vashya_section(facts),
        tara_section(facts), yoni_section(facts), maitri_section(facts),
        gana_section(facts), bhakoot_section(facts), nadi_section(facts),
    ]
    sections = [
        *chapter(chapter_title(facts, ANSWER, FAMILY_ANSWER),
                 [answer_section(facts), score_section(facts)]),
        *chapter(STARTS, [
            starts_section(facts), share_section(facts),
            partner_share_section(facts),
        ]),
        *chapter(KOOTAS, kootas),
        *chapter(SOUTH_CHAPTER, [
            poruthams_section(facts), papa_section(facts),
            sandhi_section(facts),
        ]),
        *chapter(ASIDE, [aside_section(facts), mars_section(facts)]),
        *chapter(SIDE_BY_SIDE, [
            your_bond_section(facts), partner_bond_section(facts),
            sevenths_section(facts),
            planet_pair_section(facts, "Venus"),
            planet_pair_section(facts, "Jupiter"), d9,
        ]),
        *chapter(WHEN, [
            when_section(facts), years_section(facts), why_section(facts),
            clocks_section(facts),
        ]),
        *chapter(FITS, [fits_section(facts), talks_section(facts)]),
        *year,
        *chapter(INTEREST, [
            your_stars_section(facts), partner_stars_section(facts),
        ]),
        *couple_chapter("milan", couple_reasons(facts)),
        *chapter(METHOD, [
            method_section(), limits_section(), clock_section(facts),
            last_section(facts),
        ]),
    ]
    small = "Your 36-guna match"
    if facts["voice"] == FAMILY:
        small = "The 36-guna match"
        # The boxes of facts name both charts, never "your" chart.
        for item in sections:
            if not item["proof"]:
                item["proof"] = FAMILY_PROOF
    return {
        "highlight": {
            "small": small,
            "big": f"{number_text(facts['match'].total)} of {MOST_POINTS}",
            "note": "A traditional summary, not a test of a relationship",
        },
        "key_points": key_points(facts),
        "focus": focus_planets(facts),
        "graphic": gauge_drawing(facts),
        "more_graphics": drawings,
        "sections": sections,
        "chart_names": chart_names(facts),
    }


# The title of the boxes of facts in the family version.
FAMILY_PROOF = "From the charts"


def chart_names(facts: dict) -> dict:
    """Gives the titles of the four chart drawings for the family version,
    which names the bride's and the groom's chart; {} keeps the usual
    titles ("Your birth chart (D1)").
    """
    if facts["voice"] != FAMILY:
        return {}
    you = facts["who"]["you"]["Of"]
    partner = facts["who"]["partner"]["Of"]
    return {
        "d1": f"{you} birth chart (D1)",
        "partner-d1": f"{partner} birth chart (D1)",
        "d9": f"{you} navamsa (D9), for marriage",
        "partner-d9": f"{partner} navamsa (D9), for marriage",
    }


REPORT = ReportType(
    id="milan",
    icon="match",
    title="Kundli Matching Report",
    # The cover shows the subtitle in both versions, so it does not say
    # "your": a parent may order it for a son or a daughter.
    subtitle="Kundali Milan: the 36-guna match, every koota explained, doshas "
             "and cancellations, and the best years for the couple",
    group="Love & Marriage",
    promise="The 36 points of two Moons, explained one by one, with the years "
            "that suit the couple.",
    details="Two birth charts side by side: the total out of 36, all eight "
            "kootas with the reason for each point, the old rules that set a 0 "
            "aside, Mars in both charts, and the months in which both charts "
            f"support marriage. {NO_PORUTHAMS}",
    calculated="the 36 points, the rules that set a 0 aside, Mars, the 7th "
               "houses, Venus, Jupiter, D9 and dashas of both charts, and the "
               "score of each month",
    calculate=calculate,
    build_text=build_text,
    full_price=MATCHING_PRICE,
    method_label="A traditional summary",
    method_note=f"{SUMMARY_SENTENCE} The points follow Muhurta Chintamani and "
                "its commentaries. Joining the timing of two charts is a "
                "modern method.",
    charts=("d1", "partner-d1", "d9", "partner-d9"),
    needs="partner",
    asks=("ordered_by",),
    pages=47,  # the median of 9 random charts; the sample has 46
    graphics=20,
    inside=(
        "The total out of 36, and all eight kootas with the reason",
        "Nadi, Bhakoot and Mars: what tradition sets aside, with sources",
        "For South India: ten poruthams, Papasamyam and Dasa Sandhi",
        "The months in which both charts support marriage, and why",
        "A version for a parent or relative, and one page to send to both "
        "families",
    ),
)
