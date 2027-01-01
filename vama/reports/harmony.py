"""Paid report: the Couple Compatibility Report.

Two charts are read side by side: the buyer's (the first argument) and the
partner's (in the details). The rules, with their sources (MC is Muhurta
Chintamani, chapter 6; BPHS is Brihat Parashara Hora Shastra; PD is
Phaladeepika):

1. Temper and mind: Gana (MC 6.29-30) and Graha Maitri (MC 6.27-28), with the
   points of vama/matching.py. The 36-point total is never used as a verdict.
2. The distance of the two Moon signs: Bhakoot (MC 6.31), with the rules that
   set a 0 aside, also from vama/matching.py.
3. The element and the pace of a sign (BPHS chapter 4) for the Moon, Venus and
   Mercury of both. Reading them for a couple is a modern method.
4. Mars in the 1st, 4th or 7th house, and firm planets in the 2nd or the 4th
   house (PD chapter 8, as in vama/meanings/planet_in_house.py).
5. One chart's Mars, Saturn, Jupiter or Venus on the other chart's Moon, the
   two 7th lords and the two running antardashas compared by natural
   friendship: modern methods.
6. Every month of the next three years gets a score for each chart from
   vama/topic_timing.py, with the houses of living together (7, 4, 5, 2, 3).
   The two are joined by taking the lower score, and Mars in either Moon sign
   takes 1 point away. Joining two charts like this is a modern method.

Each possible point of friction or agreement has a weight. The three heaviest
frictions are "the likeliest friction points". The weights are our own.

The months are described in the words of timing_words.py: each joined month
is calmer, ordinary or more strained compared with the couple's own other
months, and the windows are the calmest, also calm and most strained
stretches (topics/harmony.py NAMES). No joined score is printed in running
text, because the lower of two charts runs low for almost every couple.

Nothing about the partner is ever sent to an AI service: every section that
uses the partner's chart has rewrite=False. No birth details are printed.
"Groom" and "bride" only say from which side the old tables are counted; the
text says "you" and "your partner". Readings borrowed from the shared tables
are left out in the sections on the couple when they speak of loyalty or
jealousy (AVOIDED), because about a partner they could sound like a verdict.
About the partner, only their trait sentences are borrowed, in the third
person (partner_traits), and the strength table says "quieter" instead of
"weak", without numbers.
"""

import re
from datetime import datetime, timedelta

from .. import sky
from ..chart import Chart
from ..chart_rules import (
    condition, lord_of_house, planet_for_condition, planets_in_house,
    sign_of_house, sign_of_planet, sign_on_date, strength_total,
)
from ..constants import SIGN_LORDS, SIGNS
from ..drawing import FILLS, LINES, Scene, point_at
from ..matching import (
    BRIDE, GANA_GROUPS, GANA_WORDS, GROOM, Match, MoonPlace, match_charts,
    moon_place,
)
from ..meanings.lord_in_house import LORD_IN_HOUSE
from ..meanings.planet_in_house import PLANET_IN_HOUSE
from ..meanings.planet_in_sign import PLANET_IN_SIGN
from ..meanings.sentence_tags import is_kept, pick, split_sentences
from ..meanings.signs import SIGN_MEANINGS
from ..planet_rules import count_houses, friendship, join_words
from ..question_strength import SCORED_PLANETS
from ..spouse_timing import Month, ordinal
from ..topic_timing import (
    ScoredMonth, Timing, find_timing, level_of, make_stretch, one_decimal,
    score_months,
)
from .base import (
    MAIN_PRICE, MINIMUM_AGE, ReportType, card, chapter, is_old_enough,
    local_month, pick_focus, section, start_with_the, with_the,
)
from .book import (
    FITS, WHEN, area, best_links, capital, mahadasha_marks, names_text,
    no_link_words, shared_chapters, sign_name, window_dashas, window_sky,
    window_sky_proof,
)
from .book_facts import (
    book_facts, coming_pratyantars, day_text, maha_changes, planet_facts,
    running_periods, short_day,
)
from .remedies import couple_chapter, person_reasons
from .timing_words import (
    NEAR_MONTHS, band_in, bands, from_to, is_even, span_text,
)
from .harmony_words import (
    ACTIVITIES, AGREEMENT, CLOCK_TEXTS, DISTANCE_DAILY, DISTANCE_TALK,
    DISTANCE_TITLES, FIFTH_PLAY, FRICTION, GANA_PAIRS, GANA_TEMPER,
    HOME_TASKS, MERCURY_TALK, MINDS, MOON_PAIRS, MOON_SETTLES, MOON_UPSET,
    ONE_MOON_DAILY, ONE_MOON_SHORT, ONE_MOON_TITLE, PEACE, SAFETY,
    SEVENTH_PAIRS, TALK_PAIRS, TEMPER_MEETS, VENUS_DIGNITY,
    VENUS_LOVE, VENUS_PAIRS, element_of, element_pair, pace_of,
)
from .scenes import bars_scene, timeline_scene
from .topics.harmony import TOPIC

MONTHS = 36  # three years, from the month in which the report is made
MARS_POINTS = 1  # taken from a joined month when Mars is in a Moon sign
FRICTIONS_SHOWN = 3
AGREEMENTS_SHOWN = 3
MOST_WEIGHT = 8  # the heaviest weight any single point can reach
MILD_BELOW = 3  # a point with less weight is called mild
CLEAR_FROM = 5  # and one with this much or more is called clear
MOST_RUNS = 3  # calmer or more strained stretches named in the text
WINDOW_MOST = 6  # the longest named window, in months
WINDOW_LEAST = 2  # the shortest one, whenever a longer one can be found

# Planets that count as firm in the 2nd house of speech and the 4th of home
# (PD chapter 8). Mars has its own point for the 4th house.
FIRM_IN_SECOND = ("Sun", "Mars", "Saturn", "Rahu", "Ketu")
FIRM_IN_FOURTH = ("Sun", "Saturn", "Rahu", "Ketu")
FIRM_POINTS = 1.5
FIRM_MOST = 4.5
MARS_HOME_HOUSES = (1, 4, 7)
MARS_HOME_POINTS = 2.5
# Houses that tradition counts as strong: the kendras and trikonas.
STRONG_HOUSES = (1, 4, 5, 7, 9, 10)

# The planets of each person that the report reads closely.
READ_PLANETS = ("Moon", "Venus", "Mars", "Mercury")
# The aspects that count when one chart's planet falls on the other's Moon,
# as distances in signs. 1 is the same sign.
CONTACT_REACH = {
    "Mars": (1, 4, 7, 8), "Saturn": (1, 3, 7, 10), "Jupiter": (1, 5, 7, 9),
    "Venus": (1, 7),
}
CONTACT_POINTS = {"Mars": 4, "Saturn": 3, "Jupiter": 3, "Venus": 3}

HOW_CALM = (
    "Here a month is scored for two people. In each chart it gets 0 to 10 "
    "points: up to five from how closely the two running dasha planets are "
    "linked with the houses of living together (the 7th, 4th, 5th, 2nd and "
    "3rd), up to two from their strength, and the rest from Jupiter and "
    "Saturn in the sky.",
    "Then the two charts are joined: a month keeps the lower score of the "
    "two, and loses one point while Mars passes through either Moon sign. "
    "Joining two charts like this is a modern method. Because the lower of "
    "your two charts counts, these numbers run low for almost every couple.",
    "Compare months with each other, not with 10. That is what this book "
    "does: the top third of your joined range counts as calmer, the middle "
    "third as ordinary, and the bottom third as more strained, which means "
    "more friction than usual, nothing more. When all your months lie within "
    "one point of each other, they count as even.",
    "Each named stretch below begins and ends on a month of its own kind: a "
    "calm stretch holds no more strained month, and the most strained "
    "stretch holds no calmer one.",
)

# Words that mark a borrowed sentence as a fault rather than a trait. About a
# partner, read aloud, such a sentence could start the quarrel it describes.
FAULT_WORDS = re.compile(
    r"\b(strain\w*|cost\w*|risk\w*|hurt\w*|disappoint\w*|harden\w*|slip\w*|"
    r"lose|loses|losing|lost|careless\w*|mistake\w*|worr\w*|trouble\w*|"
    r"problem\w*|difficult\w*|fault\w*|weak\w*|tension\w*|stress\w*|"
    r"quarrel\w*|argu\w*|harsh\w*|stubborn\w*|impatien\w*|anger|angry|"
    r"cold\w*|ignor\w*|criticis\w*|blame\w*|restless\w*|bor(?:ed|ing|edom)|"
    r"too|drop\w*|hide\w*|hidden|sulk\w*|moody|moods|demand\w*|sting\w*|"
    r"shadow\w*|downside|catch|pressure\w*|tire\w*|tiring|exhaust\w*|"
    r"burn\w*|clash\w*|friction|sharp\w*|rigid\w*|cool|guilt\w*|"
    r"afraid|anxi\w*|lonel\w*|alone|withdraw\w*|distance|distant|"
    r"scatter\w*|vague\w*|forget\w*|neglect\w*|rush\w*|reckless\w*|"
    r"overdo\w*|overwork\w*|stiff\w*|dry|bossy|control\w*|pride|proud|"
    r"vain\w*|laz\w*|indulg\w*|spend\w*|debt\w*|hard|harder|heavy|"
    r"sorrow\w*|sad\w*|grief|doubt\w*|unsure|uneasy|less|lack\w*|miss\w*|"
    r"struggl\w*|debilitat\w*|flaw\w*|unspoken|displeas\w*|rival\w*|"
    r"grudge\w*|confus\w*|touchy|stretched|escape\w*|drift\w*|scorch\w*|"
    r"rough\w*|contest\w*|annoy\w*|preach\w*|cancel\w*|managed|crowd out|"
    r"passed on|strangers|however|but|yet|though|although)\b",
    re.IGNORECASE,
)
# A borrowed sentence that already speaks of others, or of "both of you",
# would become unclear in the third person, so it is left out.
OTHERS = re.compile(
    r"\b(they|them|their|theirs|themselves|both of you|each of you)\b",
    re.IGNORECASE,
)
# A sentence that leans on the one before it.
LEANS_BACK = re.compile(
    r"^(This|That|These|Those|Such|It|They|So|But|Yet|There|Then|Here|"
    r"Even so|Still)\b"
)
# Words after which "you" starts a clause, so it becomes "they".
CLAUSE_STARTS = {
    "", "and", "but", "or", "so", "when", "if", "because", "as", "that",
    "while", "until", "before", "after", "once", "though", "where", "than",
    "what", "how", "who", "whom", "unless", "since", "whether", "even",
    "yet", "often", "also", "usually", "rarely", "sometimes", "then",
}
# Words before "you" that make it an object: "for you" becomes "for them".
BEFORE_OBJECT = {
    "to", "for", "with", "at", "on", "about", "from", "by", "of", "around",
    "near", "behind", "toward", "towards", "like", "into", "onto", "upon",
    "without", "against", "among", "between", "over", "under", "through",
    "than", "beside", "past", "feed", "find", "make", "makes", "give",
    "gives", "let", "lets", "help", "helps", "tell", "tells", "ask", "asks",
    "see", "sees", "keep", "keeps", "bring", "brings", "show", "shows",
    "take", "takes", "call", "calls", "pull", "pulls", "draw", "draws",
    "lift", "lifts", "upset", "upsets", "calm", "calms", "settle",
    "settles", "steady", "steadies", "suit", "suits", "please", "pleases",
    "attract", "attracts", "push", "pushes", "trust", "trusts", "teach",
    "teaches", "leave", "leaves", "need", "needs", "notice", "notices",
    "put", "puts", "move", "moves", "carry", "carries", "lead", "leads",
    "send", "sends", "meet", "meets", "allow", "allows", "remind",
    "reminds", "thank", "praise", "praises", "soothe", "soothes", "cheer",
    "cheers", "join", "joins", "follow", "follows", "seek", "seeks",
    "choose", "chooses", "invite", "invites", "drive", "drives", "lend",
    "lends", "offer", "offers", "pay", "pays", "serve", "serves", "hold",
    "holds", "spur", "spurs", "change", "changes", "interest", "interests",
    "disturb", "disturbs",
}
# Words after "you" that make it an object: "feed you like a meal".
AFTER_OBJECT = {
    "", "like", "to", "a", "an", "the", "and", "or", "as", "in", "on", "at",
    "from", "into", "up", "down", "out", "back", "off", "more", "most",
    "well", "again", "very", "for", "with", "by", "about",
}
THIRD_PERSON = {
    "you're": "they're", "you've": "they've", "you'll": "they'll",
    "you'd": "they'd", "yourself": "themselves", "yourselves": "themselves",
    "yours": "theirs", "your": "their",
}
# How the strength table is named for the side-by-side tables. Neither of
# you is called "weak", and the partner's points are not printed.
CONDITION_WORDS = {"strong": "strong", "medium": "medium", "weak": "quieter"}
# The buyer's own lines say "quieter" too, without the points, which can be
# 0 or below: "Mars is weak in the strength table (-1 point)" becomes "Mars
# is quieter in the strength table", "which is weak (-4 points)" becomes
# "which is quieter", and "(weak)" becomes "(quieter)".
WEAK_POINTS = re.compile(r"\bis weak( in the strength table)? \(-?[\d.]+ points?\)")
WEAK_IN_BRACKETS = re.compile(r"\(weak\)")


# Words about faithfulness and jealousy, which this book leaves to the couple.
AVOIDED = re.compile(
    r"\b(loyal\w*|disloyal\w*|jealous\w*|faithful\w*|unfaithful|"
    r"affairs?|cheat\w*|possessive\w*|suspicio\w*)\b",
    re.IGNORECASE,
)


# --- Small words -------------------------------------------------------------

def an(word: str) -> str:
    """Takes a word. Gives it with "a" or "an": "an earth", "a fire"."""
    if word[0] in "aeiou":
        return f"an {word}"
    return f"a {word}"


# --- Calculation: one person -------------------------------------------------

def fifth_facts(chart: Chart) -> dict:
    """Takes a chart. Gives its 5th house: sign, lord, the lord's house."""
    lord = lord_of_house(chart, 5)
    return {
        "sign": sign_of_house(chart, 5), "lord": lord,
        "lord_house": chart.planets[lord].house,
        "planets": planets_in_house(chart, 5),
    }


def seventh_facts(chart: Chart, now: datetime, last: Month) -> dict:
    """Takes a chart. Gives its 7th house, its lord and the planets in it."""
    lord = lord_of_house(chart, 7)
    return {
        "sign": sign_of_house(chart, 7), "lord": lord,
        "lord_facts": planet_facts(chart, lord, now, last),
        "planets": planets_in_house(chart, 7),
    }


def person_facts(chart: Chart, now: datetime, last: Month) -> dict:
    """Takes one chart and the last month of the book. Gives everything
    this report compares. Dasha dates are only named up to the last month,
    so that no line points years beyond the book.
    """
    planets = {}
    for name in READ_PLANETS:
        planets[name] = planet_facts(chart, name, now, last)
    signs = {}
    for name in chart.planets:
        signs[name] = sign_of_planet(chart, name)
    strengths = {}
    for name in SCORED_PLANETS:
        strengths[name] = strength_total(chart, name)
    return {
        "moon": moon_place(chart),
        "lagna": chart.lagna.point.sign_index,
        "planets": planets,
        "signs": signs,
        "houses": {
            name: placement.house for name, placement in chart.planets.items()
        },
        "fifth": fifth_facts(chart),
        "seventh": seventh_facts(chart, now, last),
        "in_second": planets_in_house(chart, 2),
        "in_fourth": planets_in_house(chart, 4),
        "strengths": strengths,
        "running": running_periods(chart, now),
        "chart": chart,
    }


# --- Calculation: the months of both -----------------------------------------

def couple_months(chart: Chart, partner: Chart, now: datetime) -> dict:
    """Takes both charts. Gives the months of each and the joined months.

    A joined month keeps the lower score of the two and loses MARS_POINTS
    while Mars passes through either Moon sign in the middle of the month.
    """
    local_now = now.astimezone(chart.local_time.tzinfo)
    own = score_months(chart, local_now, TOPIC.rules, MONTHS)
    other = score_months(partner, local_now, TOPIC.rules, MONTHS)
    moons = (sign_of_planet(chart, "Moon"), sign_of_planet(partner, "Moon"))
    joined = []
    hot = []
    for first, second in zip(own, other):
        score = min(first.score, second.score)
        mars_sign = sign_on_date("Mars", first.month.middle)
        is_hot = mars_sign in moons
        if is_hot:
            score -= MARS_POINTS
        score = round(max(0, score), 1)
        joined.append(ScoredMonth(first.month, score, level_of(score)))
        hot.append(is_hot)
    return {"own": own, "other": other, "joined": joined, "hot": hot}


def runs_of(months: list[ScoredMonth], band_list: list[str],
            band: str) -> list[dict]:
    """Gives every unbroken run of months in the given band ("stronger" is
    calmer, "quieter" more strained), with its first and last month.
    """
    runs = []
    previous = False
    for place, month in enumerate(months):
        if band_list[place] != band:
            previous = False
            continue
        if previous:
            runs[-1]["last"] = month.month
            runs[-1]["scores"].append(month.score)
        else:
            runs.append({
                "first": month.month, "last": month.month, "place": place,
                "scores": [month.score],
            })
        previous = True
    for run in runs:
        run["average"] = one_decimal(sum(run["scores"]) / len(run["scores"]))
        run["length"] = len(run["scores"])
    return runs


def lower_side(own: list[ScoredMonth], other: list[ScoredMonth]) -> dict:
    """Counts in how many months each of the two has the lower score."""
    counts = {"you": 0, "partner": 0, "equal": 0}
    for first, second in zip(own, other):
        if first.score < second.score:
            counts["you"] += 1
        elif second.score < first.score:
            counts["partner"] += 1
        else:
            counts["equal"] += 1
    return counts


def own_bands(months: list[ScoredMonth]) -> list[str]:
    """Takes the months of one chart. Gives the band of each, measured
    against that chart's own lowest and highest month.
    """
    scores = [month.score for month in months]
    low, high = min(scores), max(scores)
    return [band_in(low, high, score) for score in scores]


def window_value(months: list[ScoredMonth], middle: float, first: int,
                 last: int) -> float:
    """Takes the months first ... last. Gives how far their scores lie
    above the middle of the range, added up (below it counts as less than
    zero).
    """
    total = 0.0
    for month in months[first:last + 1]:
        total += month.score - middle
    return total


def is_near(first: int, last: int, other, gap: int) -> bool:
    """True if the months first ... last overlap a stretch, or come closer
    to it than gap months.
    """
    other_last = other.first + other.length - 1
    return first <= other_last + gap and other.first <= last + gap


def band_window(timing, band_list: list[str], edge: str, barred: str,
                higher: bool, avoid: list, gap: int,
                shortest: int):
    """Gives the named window of one band, or None.

    The window holds WINDOW_MOST months or fewer, at least shortest. It
    begins and ends on a month of the band edge, holds no month of the band
    barred, and keeps gap months away from every stretch in avoid. Of these,
    the one whose scores lie highest above the middle of the range (or
    lowest below it, when higher is False) is taken; of equal ones, the
    earliest. So a calm window never holds a more strained month, and a
    strained window never holds a calmer one.
    """
    months = list(timing.months)
    scores = [month.score for month in months]
    middle = (min(scores) + max(scores)) / 2
    sign = 1 if higher else -1
    found = None
    found_value = None
    for first, band in enumerate(band_list):
        if band != edge:
            continue
        for last in range(first, min(len(months), first + WINDOW_MOST)):
            if band_list[last] == barred:
                break
            if band_list[last] != edge or last - first + 1 < shortest:
                continue
            if any(is_near(first, last, other, gap) for other in avoid):
                continue
            value = sign * window_value(months, middle, first, last)
            if found_value is None or value > found_value + 1e-6:
                found, found_value = (first, last), value
    if found is None:
        return None
    first, last = found
    return make_stretch(months, first, last - first + 1)


def couple_windows(timing, band_list: list[str]) -> dict:
    """Takes the joined months and their bands. Gives the named windows:
    {"calm", "also", "strained"}, each a Stretch or None.

    The windows are chosen from the bands, not from the best six-month
    average, so that a window never contradicts the band of its own
    months (see band_window). The calmest and the also-calm window lie at
    least one month apart. When the months are even (no calmer month), the
    best six months stand for the calmest stretch and nothing else is
    named. A modern method, like the joined score itself.
    """
    if "stronger" not in band_list:
        return {"calm": timing.best, "also": None, "strained": None}
    calm = None
    for shortest in (WINDOW_LEAST, 1):
        calm = calm or band_window(timing, band_list, "stronger", "quieter",
                                   True, [], 0, shortest)
    also = band_window(timing, band_list, "stronger", "quieter", True,
                       [calm], 1, WINDOW_LEAST)
    strained = None
    for shortest in (WINDOW_LEAST, 1):
        strained = strained or band_window(
            timing, band_list, "quieter", "stronger", False, [], 0, shortest,
        )
    return {"calm": calm, "also": also, "strained": strained}


def couple_roles(windows: dict, names) -> list[dict]:
    """Takes the named windows. Gives them as window roles in date order:
    {"role", "name", "note", "label", "stretch", "band"}, as in
    timing_words.window_roles, so that the shared drawing can show them.
    """
    kinds = (
        ("calm", "strongest", names.strongest, "", "stronger"),
        ("also", "another", names.another, "", "stronger"),
        ("strained", "quiet", names.quiet, names.quiet_note, "quieter"),
    )
    roles = []
    for key, role, name, note, band in kinds:
        stretch = windows[key]
        if stretch is None:
            continue
        roles.append({
            "role": role, "name": name, "note": note,
            "label": names.labels[role], "stretch": stretch, "band": band,
        })
    roles.sort(key=lambda item: item["stretch"].first)
    return roles


def partner_dates(chart: Chart, partner: Chart, now: datetime) -> dict:
    """Gives {month: [lines]} for the partner's short periods
    (pratyantardashas) that begin from now on, by month at the buyer's birth
    place. The month cards show them first under "Dates that matter".
    """
    dates = {}
    for part in coming_pratyantars(partner, now, 400):
        if part["start"] <= now:
            continue
        month = local_month(chart, part["start"])
        dates.setdefault(month, []).append(
            f"{short_day(chart, part['start'])}, your partner's short period "
            f"of {with_the(part['lord'])} (pratyantardasha) begins."
        )
    return dates


def window_antardashas(chart: Chart, months: list[ScoredMonth],
                       first: int, length: int) -> list[str]:
    """Takes a chart and a window. Gives the antardasha lords in it."""
    lords = []
    for month in months[first:first + length]:
        middle = month.month.middle
        for day in (1, 15, 28):
            running = chart.dasha.at(middle.replace(day=day))
            if running is None:
                continue
            lord = running[1].lord
            if lord not in lords:
                lords.append(lord)
    return lords


# --- Calculation: dates in the sky -------------------------------------------

def stays_in(planet: str, signs: dict[int, str], now: datetime,
             years: int) -> list[dict]:
    """Takes a planet and {sign: whose}. Gives its stays in those signs."""
    end = now + timedelta(days=years * 365.25)
    found = []
    for stay in sky.stays(planet, now, end):
        if stay.sign_index in signs:
            found.append({
                "sign": stay.sign_index, "whose": signs[stay.sign_index],
                "start": stay.start, "end": stay.end,
                "open_start": stay.start <= now, "open_end": stay.end >= end,
            })
    return found


def backward_spells(planet: str, now: datetime, years: int) -> list[dict]:
    """Takes Mercury or Venus. Gives its next periods of moving backwards."""
    end = now + timedelta(days=years * 365.25)
    spells = []
    for turn in sky.turns(planet, now, end):
        if turn.backwards:
            spells.append({"start": turn.moment, "end": None})
        elif spells and spells[-1]["end"] is None:
            spells[-1]["end"] = turn.moment
    finished = []
    for spell in spells:
        if spell["end"] is not None:
            finished.append(spell)
    return finished


def entries_into(planet: str, signs: dict[int, str], now: datetime,
                 years: int) -> list[dict]:
    """Takes a planet and {sign: whose}. Gives when it enters those signs."""
    end = now + timedelta(days=years * 365.25)
    found = []
    for change in sky.sign_changes(planet, now, end):
        if change.sign_index in signs:
            found.append({
                "moment": change.moment, "whose": signs[change.sign_index],
            })
    return found


def full_moons_in(signs: dict[int, str], now: datetime) -> list[dict]:
    """Gives the full moons of the next year that fall in the given signs."""
    end = now + timedelta(days=365.25)
    found = []
    for day in sky.moon_days(now, end):
        if day.kind == sky.FULL_MOON and day.sign_index in signs:
            found.append({"moment": day.moment,
                          "whose": signs[day.sign_index]})
    return found


def owners(first: int, second: int) -> dict[int, str]:
    """Takes a sign of yours and one of your partner's. Says whose they are."""
    if first == second:
        return {first: "both"}
    return {first: "you", second: "partner"}


def sky_dates(you: dict, partner: dict, now: datetime) -> dict:
    """Gives the dated events that the friction points refer to."""
    moons = owners(you["moon"].sign, partner["moon"].sign)
    fourths = owners(sign_of_house(you["chart"], 4),
                     sign_of_house(partner["chart"], 4))
    sevenths = owners(you["seventh"]["sign"], partner["seventh"]["sign"])
    return {
        "mars_moons": stays_in("Mars", moons, now, 3),
        "mars_fourths": stays_in("Mars", fourths, now, 3),
        # Only the three years of the book, so that no date lies beyond it.
        "jupiter_sevenths": stays_in("Jupiter", sevenths, now, 3),
        "sun_moons": entries_into("Sun", moons, now, 1),
        "saturn_changes": entries_into(
            "Saturn", {sign: "sky" for sign in range(12)}, now, 3
        ),
        "full_moons": full_moons_in(moons, now),
        "mercury_back": backward_spells("Mercury", now, 1),
        "venus_back": backward_spells("Venus", now, 2),
    }


# --- Calculation: friction and agreement -------------------------------------

def lords_level(first: str, second: str) -> str:
    """Takes two planets. Gives "same", "good", "neutral", "mixed" or
    "opposed", by how they see each other in the natural friendship table.
    """
    if first == second:
        return "same"
    views = {friendship(first, second), friendship(second, first)}
    if views in ({"friend"}, {"friend", "neutral"}):
        return "good"
    if views == {"neutral"}:
        return "neutral"
    if views in ({"enemy"}, {"enemy", "neutral"}):
        return "opposed"
    return "mixed"


def falls_on(planet: str, from_sign: int, moon_sign: int) -> str:
    """Takes a planet's sign and a Moon sign. Says how it falls on the Moon.

    Gives "sits in" for the same sign, "aspects" for an aspect of
    CONTACT_REACH, or "".
    """
    distance = count_houses(from_sign, moon_sign)
    if distance not in CONTACT_REACH[planet]:
        return ""
    if distance == 1:
        return "sits in"
    return "aspects"


def contact_lines(planet: str, you: dict, partner: dict) -> list[str]:
    """Gives a line for each way one chart's planet falls on the other Moon."""
    lines = []
    for owner, other, whose, others in (
        (you, partner, "Your", "your partner's"),
        (partner, you, "Your partner's", "your"),
    ):
        how = falls_on(planet, owner["signs"][planet], other["moon"].sign)
        if how:
            lines.append(
                f"{whose} {planet} in "
                f"{sign_name(SIGNS[owner['signs'][planet]])} {how} the sign "
                f"of {others} Moon."
            )
    return lines


def add_point(found: list[dict], table: dict, point_id: str, weight: float,
              fact: str, detail: str = "") -> None:
    """Adds a point of friction or agreement, if it has any weight."""
    if weight <= 0:
        return
    words = table[point_id]
    found.append({
        "id": point_id, "weight": round(weight, 1), "short": words.short,
        "title": words.title, "source": words.source, "daily": words.daily,
        "talk": words.talk, "fact": fact, "detail": detail,
    })


def temper_points(match: Match, you: dict, partner: dict,
                  rub: list, fit: list) -> None:
    """Gana: the temper of the two Moon stars."""
    points = match.find("gana").points
    own = GANA_WORDS[you["moon"].gana]
    other = GANA_WORDS[partner["moon"].gana]
    if own == other:
        tempers = f"Both your Moon stars count as {own}."
    else:
        tempers = (
            f"Your Moon star counts as {own}, your partner's as {other}."
        )
    fact = f"{tempers} Gana gives {points:g} of 6 points."
    if points >= 5:
        add_point(fit, AGREEMENT, "temper", {6: 6, 5: 3}[points], fact)
    else:
        add_point(rub, FRICTION, "temper", (6 - points) * 4 / 3, fact)


def minds_points(match: Match, you: dict, partner: dict,
                 rub: list, fit: list) -> None:
    """Graha Maitri: how the lords of the two Moon signs see each other."""
    points = match.find("maitri").points
    own = you["moon"].lord
    other = partner["moon"].lord
    fact = (
        f"Your Moon sign is ruled by {with_the(own)}, your partner's by "
        f"{with_the(other)}. Graha Maitri gives {points:g} of 5 points."
    )
    if own == other:
        fact = (
            f"{start_with_the(own)} rules both Moon signs. Graha Maitri gives "
            f"{points:g} of 5 points."
        )
    detail = f"The two planets {MINDS[points]}."
    if own == other:
        detail = (
            "One planet rules both Moon signs, so your ways of judging a "
            "matter tend to meet easily."
        )
    if points >= 4:
        add_point(fit, AGREEMENT, "minds", {5: 6, 4: 4}[points], fact, detail)
    else:
        add_point(rub, FRICTION, "minds", (5 - points) * 1.6, fact, detail)


def distance_points(match: Match, you: dict, partner: dict,
                    rub: list, fit: list) -> None:
    """Bhakoot: the distance of the two Moon signs."""
    there = count_houses(you["moon"].sign, partner["moon"].sign)
    back = count_houses(partner["moon"].sign, you["moon"].sign)
    near = min(there, back)
    fact = (
        f"Your partner's Moon sign is the {ordinal(there)} from yours, and "
        f"yours is the {ordinal(back)} from theirs."
    )
    if there == 1:
        fact = "Both Moons stand in one sign."
    if match.find("bhakoot").points > 0:
        weight = 5 if near in (1, 7) else 4
        add_point(fit, AGREEMENT, "distance", weight, fact)
        return
    weights = {6: 7, 2: 5, 5: 4}
    weight = weights[near]
    rule = match.rule_for("bhakoot")
    detail = ""
    if rule is not None:
        weight = weight / 2
        detail = (
            f"An old rule sets this distance aside ({rule.condition.lower()}, "
            f"{rule.source}), so it counts as a milder point here."
        )
    add_point(rub, FRICTION, "distance", weight, fact, detail)
    rub[-1]["title"] = DISTANCE_TITLES[near]
    rub[-1]["daily"] = DISTANCE_DAILY[near]
    rub[-1]["talk"] = DISTANCE_TALK[near]
    rub[-1]["near"] = near


def element_points(kind: str, planet: str, you: dict, partner: dict,
                   rub: list, fit: list, weights: dict) -> None:
    """Compares the elements of one planet's sign in both charts.

    kind is the id of the point. weights gives the weight for "same", "easy",
    "far" and "mixed"; a positive weight is agreement for "same" and "easy",
    and friction for "far" and "mixed".
    """
    own = element_of(you["signs"][planet])
    other = element_of(partner["signs"][planet])
    pair = element_pair(own, other)
    name = with_the(planet)
    fact = (
        f"Your {name.removeprefix('the ')} is in {an(own)} sign, your "
        f"partner's in {an(other)} sign."
    )
    if pair == "same":
        fact = f"Both of you have {name} in {an(own)} sign."
    if pair in ("same", "easy"):
        add_point(fit, AGREEMENT, kind, weights[pair], fact)
    else:
        add_point(rub, FRICTION, kind, weights[pair], fact)


PACE_DETAILS = {
    ("dual", "fixed"): "A dual sign tends to adapt and see both sides, so "
                       "here the difference is gentler: one of you may agree "
                       "to a change and later open the question again, while "
                       "the other likes a decision to stay made.",
    ("dual", "movable"): "A dual sign tends to adapt and see both sides, so "
                         "here the difference is gentler: one of you starts "
                         "quickly, the other agrees easily and then thinks "
                         "it over once more.",
}


def pace_points(you: dict, partner: dict, rub: list) -> None:
    """The pace of the two Moon signs: movable, fixed or dual."""
    own = pace_of(you["moon"].sign)
    other = pace_of(partner["moon"].sign)
    if own == other:
        return
    weights = {
        ("fixed", "movable"): 5, ("dual", "fixed"): 3, ("dual", "movable"): 2,
    }
    pair = tuple(sorted((own, other)))
    fact = (
        f"Your Moon is in {an(own)} sign, "
        f"{sign_name(you['moon'].sign_name)}; your partner's is in "
        f"{an(other)} sign, {sign_name(partner['moon'].sign_name)}."
    )
    detail = PACE_DETAILS.get(pair, "")
    add_point(rub, FRICTION, "pace", weights[pair], fact, detail)


def mars_home_points(you: dict, partner: dict, rub: list) -> None:
    """Mars in the 1st, 4th or 7th house of either chart."""
    weight = 0
    parts = []
    for person, whose in ((you, "your"), (partner, "your partner's")):
        house = person["houses"]["Mars"]
        if house in MARS_HOME_HOUSES:
            weight += MARS_HOME_POINTS
            parts.append(f"in {whose} {ordinal(house)} house")
    if parts:
        fact = f"Mars sits {join_words(parts)}."
        add_point(rub, FRICTION, "mars-home", weight, fact)


def contact_points(kind: str, planet: str, you: dict, partner: dict,
                   found: list, table: dict) -> None:
    """One chart's planet on the other chart's Moon, both ways."""
    lines = contact_lines(planet, you, partner)
    weight = CONTACT_POINTS[planet] * len(lines)
    add_point(found, table, kind, weight, " ".join(lines))


def sevenths_points(you: dict, partner: dict, rub: list, fit: list) -> None:
    """The lords of the two 7th houses, by natural friendship."""
    own = you["seventh"]["lord"]
    other = partner["seventh"]["lord"]
    level = lords_level(own, other)
    fact = (
        f"Your 7th lord is {with_the(own)}, your partner's is "
        f"{with_the(other)}."
    )
    if own == other:
        fact = f"{start_with_the(own)} rules both 7th houses."
    weights = {"same": 4, "good": 3, "opposed": 4, "mixed": 2}
    if level in ("same", "good"):
        add_point(fit, AGREEMENT, "sevenths", weights[level], fact)
    elif level in ("opposed", "mixed"):
        add_point(rub, FRICTION, "sevenths", weights[level], fact)


def firm_points(kind: str, house: int, firm: tuple, you: dict, partner: dict,
                rub: list) -> None:
    """Firm planets in the 2nd or the 4th house of either chart."""
    weight = 0
    parts = []
    for person, whose in ((you, "your"), (partner, "your partner's")):
        inside = []
        key = "in_second" if house == 2 else "in_fourth"
        for planet in person[key]:
            if planet in firm:
                inside.append(planet)
        if inside:
            weight += FIRM_POINTS * len(inside)
            verb = "sits" if len(inside) == 1 else "sit"
            parts.append(
                f"{names_text(inside)} {verb} in {whose} "
                f"{ordinal(house)} house"
            )
    if parts:
        fact = f"{capital('; '.join(parts))}."
        add_point(rub, FRICTION, kind, min(weight, FIRM_MOST), fact)


def step_points(you: dict, partner: dict, rub: list, fit: list) -> None:
    """The two antardashas that run now, by natural friendship."""
    if not you["running"] or not partner["running"]:
        return
    own = you["running"][1]["lord"]
    other = partner["running"][1]["lord"]
    # Rahu and Ketu are read through the lord of their sign.
    own_read = planet_for_condition(you["chart"], own)
    other_read = planet_for_condition(partner["chart"], other)
    fact = (
        f"Your antardasha is that of {with_the(own)} until "
        f"{you['running'][1]['end']}; your partner's is that of "
        f"{with_the(other)} until {partner['running'][1]['end']}."
    )
    level = lords_level(own_read, other_read)
    if own == other:
        add_point(fit, AGREEMENT, "steps", 3, fact)
    elif level in ("same", "good"):
        add_point(fit, AGREEMENT, "steps", 2, fact)
    elif level in ("opposed", "mixed"):
        add_point(rub, FRICTION, "steps", 3, fact)


def placed_points(you: dict, partner: dict, fit: list) -> None:
    """Each Moon counted from the other chart's lagna."""
    in_yours = count_houses(you["lagna"], partner["moon"].sign)
    in_theirs = count_houses(partner["lagna"], you["moon"].sign)
    weight = 0
    if in_yours in STRONG_HOUSES:
        weight += 1.5
    if in_theirs in STRONG_HOUSES:
        weight += 1.5
    fact = (
        f"Your partner's Moon falls in your {ordinal(in_yours)} house, your "
        f"Moon in their {ordinal(in_theirs)} house."
    )
    add_point(fit, AGREEMENT, "moons-placed", weight, fact)
    if weight != 1.5:
        return
    # Only one of the two: the card said "Each Moon in a good house of the
    # other" for a Moon in the 6th house of the other chart.
    whose, other = "Your", "your partner's"
    if in_yours in STRONG_HOUSES:
        whose, other = "Your partner's", "your"
    fit[-1]["short"] = ONE_MOON_SHORT
    fit[-1]["title"] = ONE_MOON_TITLE
    fit[-1]["daily"] = ONE_MOON_DAILY.format(whose=whose, other=other)


def rank(points: list[dict], table: dict) -> list[dict]:
    """Sorts points by weight. Of equal ones, the table order comes first."""
    order = list(table)
    return sorted(points, key=lambda item: (-item["weight"],
                                            order.index(item["id"])))


def all_points(match: Match, you: dict, partner: dict) -> tuple[list, list]:
    """Takes the match and both people. Gives (frictions, agreements), ranked.

    Every possible point of the two tables is checked. Only those with weight
    are kept.
    """
    rub = []
    fit = []
    temper_points(match, you, partner, rub, fit)
    minds_points(match, you, partner, rub, fit)
    distance_points(match, you, partner, rub, fit)
    pace_points(you, partner, rub)
    element_points("elements", "Moon", you, partner, rub, fit,
                   {"same": 4, "easy": 3, "far": 5, "mixed": 3})
    mars_home_points(you, partner, rub)
    contact_points("mars-moon", "Mars", you, partner, rub, FRICTION)
    contact_points("saturn-moon", "Saturn", you, partner, rub, FRICTION)
    contact_points("jupiter-moon", "Jupiter", you, partner, fit, AGREEMENT)
    contact_points("venus-moon", "Venus", you, partner, fit, AGREEMENT)
    sevenths_points(you, partner, rub, fit)
    firm_points("speech", 2, FIRM_IN_SECOND, you, partner, rub)
    firm_points("home", 4, FIRM_IN_FOURTH, you, partner, rub)
    element_points("mercury", "Mercury", you, partner, rub, fit,
                   {"same": 3, "easy": 2, "far": 3, "mixed": 2})
    element_points("venus", "Venus", you, partner, rub, fit,
                   {"same": 3, "easy": 2, "far": 3, "mixed": 2})
    step_points(you, partner, rub, fit)
    placed_points(you, partner, fit)
    return rank(rub, FRICTION), rank(fit, AGREEMENT)


# --- Calculation: fits -------------------------------------------------------

def activity_links(person: dict) -> dict[str, list[str]]:
    """Gives each of the seven planets its links with play and affection.

    3 for the lord of the 5th house, 2 for a planet in it, 1 for the lord of
    the Moon sign and 1 for the lord of the sign of Venus.
    """
    links = {}
    for name in SCORED_PLANETS:
        links[name] = []
    fifth = person["fifth"]
    links[fifth["lord"]].append((3, "rules the 5th house"))
    for planet in fifth["planets"]:
        if planet in links:
            links[planet].append((2, "sits in the 5th house"))
    links[person["moon"].lord].append((1, "rules the Moon sign"))
    venus_lord = SIGN_LORDS[person["signs"]["Venus"]]
    links[venus_lord].append((1, "rules the sign of Venus"))
    return links


def activity_rows(you: dict, partner: dict) -> list[dict]:
    """Ranks the seven planets as things to do together.

    A planet linked in both charts comes before one linked in only one.
    """
    own = activity_links(you)
    other = activity_links(partner)
    rows = []
    for name in SCORED_PLANETS:
        own_points = sum(points for points, _ in own[name])
        other_points = sum(points for points, _ in other[name])
        rows.append({
            "planet": name, "you": own_points, "partner": other_points,
            "total": own_points + other_points,
            "both": own_points > 0 and other_points > 0,
            "own_why": [why for _, why in own[name]],
            "other_why": [why for _, why in other[name]],
        })
    order = list(SCORED_PLANETS)
    rows.sort(key=lambda row: (not row["both"], -row["total"],
                               order.index(row["planet"])))
    return rows


def task_rows(you: dict, partner: dict) -> list[dict]:
    """Says for each planet's work at home whose planet is stronger."""
    rows = []
    for name in SCORED_PLANETS:
        own = you["strengths"][name]
        other = partner["strengths"][name]
        lead = "both"
        if own > other:
            lead = "you"
        elif other > own:
            lead = "partner"
        rows.append({"planet": name, "you": own, "partner": other,
                     "lead": lead})
    return rows


def compare(chart: Chart, partner_chart: Chart, side: str,
            now: datetime) -> dict:
    """Takes both charts, the buyer's side and the time. Gives both people,
    the match, and the points of friction and of agreement.

    The free love compatibility check of the website uses this too.
    """
    last = local_month(chart, now) + (MONTHS - 1)
    you = person_facts(chart, now, last)
    partner = person_facts(partner_chart, now, last)
    match = match_charts(chart, partner_chart, side)
    frictions, agreements = all_points(match, you, partner)
    return {
        "match": match, "you": you, "partner": partner,
        "frictions": frictions, "agreements": agreements,
    }


def calculate(chart: Chart, now: datetime, details: dict) -> dict:
    """Takes the buyer's chart, the time and the partner. Gives all facts.

    details is {"chart": the partner's Chart, "buyer_is": "groom" or "bride"}.
    """
    partner_chart = details["chart"]
    side = details["buyer_is"]
    if side not in (BRIDE, GROOM):
        raise ValueError(f"Unknown side: {side}")
    if not is_old_enough(partner_chart, now):
        raise ValueError(f"The partner has to be over {MINIMUM_AGE} too")

    compared = compare(chart, partner_chart, side, now)
    you = compared["you"]
    partner = compared["partner"]
    months = couple_months(chart, partner_chart, now)
    found = find_timing(months["joined"])
    band_list = bands(found)
    windows = couple_windows(found, band_list)
    # The shared chapters read the windows from the timing (the tag of a
    # month card, for one), so it carries the windows of this book.
    timing = Timing(
        found.months, windows["calm"], windows["also"] or found.second,
        windows["strained"] or found.careful,
    )
    roles = couple_roles(windows, TOPIC.names)
    for role in roles:
        stretch = role["stretch"]
        role["you"] = window_antardashas(chart, timing.months, stretch.first,
                                         stretch.length)
        role["partner"] = window_antardashas(
            partner_chart, timing.months, stretch.first, stretch.length
        )
    book = book_facts(chart, now, TOPIC, timing)
    # "Questions people ask" repeats the calm stretches of this book only,
    # in its own words: a stretch can be a single month here.
    calm = [windows["calm"]]
    if windows["also"] is not None:
        calm.append(windows["also"])
    calm.sort(key=lambda stretch: stretch.first)
    book["own_windows"] = [
        from_to(stretch.start, stretch.end) for stretch in calm
    ]
    extra = partner_dates(chart, partner_chart, now)
    for row in book["year"]:
        if row["month"] in extra:
            book["extra_dates"][row["month"]] = extra[row["month"]]
    return {
        "side": side,
        **compared,
        "months": months,
        "timing": timing,
        "bands": band_list,
        "roles": roles,
        "today": book["today"],
        "calm_runs": runs_of(timing.months, band_list, "stronger"),
        "storm_runs": runs_of(timing.months, band_list, "quieter"),
        "lower": lower_side(months["own"], months["other"]),
        "partner_mahas": maha_changes(partner_chart, now, timing),
        "sky": sky_dates(you, partner, now),
        "activities": activity_rows(you, partner),
        "tasks": task_rows(you, partner),
        "remedies": [
            *person_reasons(chart, running_periods(chart, now), "you",
                            "your"),
            *person_reasons(
                partner_chart, running_periods(partner_chart, now),
                "your partner", "your partner's",
            ),
        ],
        "book": book,
    }


# --- Text: small helpers -----------------------------------------------------

YOU = "You"
PARTNER = "Your partner"
WHOSE = {"you": "your", "partner": "your partner's", "both": "your shared"}
TAG_WORDS = {"mild": "mild", "moderate": "moderate", "clear": "clear"}


def lower_first(words: str) -> str:
    """Takes words. Gives them with a small first letter, unless they
    begin with the name of a planet.
    """
    first = words.split(" ")[0]
    names = (*SCORED_PLANETS, "Rahu", "Ketu")
    if first in names or first.removesuffix("s") in names:
        return words
    return words[0].lower() + words[1:]


def calm_paragraphs(paragraphs: list[str]) -> list[str]:
    """Leaves out borrowed readings that touch on faithfulness or jealousy.

    The shared tables were written for one person. Read about a partner,
    such words could sound like a judgement, so this book does not use them.
    """
    kept = []
    for words in paragraphs:
        if not AVOIDED.search(words):
            kept.append(words)
    return kept


def next_word(tokens: list[str], index: int) -> str:
    """Takes the words and gaps of a sentence. Gives the word after
    tokens[index] in small letters, or "" if a stop or a comma comes first.
    """
    for token in tokens[index + 1:]:
        if re.fullmatch(r"[A-Za-z']+", token):
            return token.lower()
        if re.search(r"[.,;:!?]", token):
            return ""
    return ""


def third_person(sentence: str) -> str:
    """Takes a sentence written to "you". Gives it about "them".

    "your" becomes "their" and "yourself" "themselves". "you" becomes "they"
    at the start of a clause, and "them" after a preposition or a verb such
    as "feed", or before words such as "like" and "for". "They" takes the
    same verb as "you", so nothing else changes.
    """
    tokens = re.findall(r"[A-Za-z']+|[^A-Za-z']+", sentence)
    written = []
    previous = ""
    for index, token in enumerate(tokens):
        low = token.lower()
        new = THIRD_PERSON.get(low, token)
        if low == "you":
            new = "they"
            if previous not in CLAUSE_STARTS and (
                previous in BEFORE_OBJECT
                or next_word(tokens, index) in AFTER_OBJECT
            ):
                new = "them"
        if new != token and token[0].isupper():
            new = new[0].upper() + new[1:]
        written.append(new)
        if re.fullmatch(r"[A-Za-z']+", token):
            previous = low
        elif re.search(r"[.,;:!?]", token):
            previous = ""
    return "".join(written)


def partner_traits(text: str) -> str:
    """Takes a reading from the shared tables, written to "you". Gives its
    trait sentences about the partner, in the third person, or "".

    A sentence is left out when it is about a side of life that this book
    does not keep (sentence_tags), names a fault (FAULT_WORDS), touches on
    faithfulness (AVOIDED), already speaks of others (OTHERS) or of career
    (CAREER_WORDS). A sentence that leans on a left-out one goes too.
    """
    kept = []
    dropped = False
    for sentence in split_sentences(text):
        if (not is_kept(sentence, TOPIC.keeps) or FAULT_WORDS.search(sentence)
                or AVOIDED.search(sentence) or OTHERS.search(sentence)
                or CAREER_WORDS.search(sentence)):
            dropped = True
            continue
        if dropped and LEANS_BACK.match(sentence):
            continue
        dropped = False
        kept.append(third_person(sentence))
    return " ".join(kept)


def condition_word(planet: dict) -> str:
    """Takes the facts of a planet. Gives "strong", "medium" or "quieter"
    for the side-by-side tables.
    """
    return CONDITION_WORDS[planet["condition"]]


def partner_condition(planet: dict) -> str:
    """Takes the facts of a planet of the partner. Gives a line for the
    facts box, such as "Your partner's Venus is quieter in the strength
    table", without the points.
    """
    return (
        f"Your partner's {planet['name']} is {condition_word(planet)} in the "
        "strength table"
    )


def gentle_strength(text: str) -> str:
    """Takes a line that may call a planet "weak" with its points. Gives it
    with "quieter" and without the points (WEAK_POINTS), as the tables of
    this book say: "Mars is quieter in the strength table".
    """
    text = WEAK_POINTS.sub(r"is quieter\1", text)
    return WEAK_IN_BRACKETS.sub("(quieter)", text)


def gentle_lines(texts: list[str]) -> list[str]:
    """Takes lines or paragraphs. Gives each through gentle_strength."""
    return [gentle_strength(text) for text in texts]


def strength_of(weight: float) -> str:
    """Takes the weight of a point. Gives "mild", "moderate" or "clear"."""
    if weight < MILD_BELOW:
        return "mild"
    if weight >= CLEAR_FROM:
        return "clear"
    return "moderate"


def partner_lines(lines: list[str]) -> list[str]:
    """Takes dasha lines of the partner's chart. Says whose they are."""
    texts = []
    for line in lines:
        texts.append(f"In your partner's chart: {lower_first(line)}")
    return texts


def shown_for_you(facts: dict, planet: str, key: str, value) -> bool:
    """True if the shared chapter on planets reads the buyer's planet with
    the same sign or house. Then its text is not printed a second time.
    """
    for row in facts["book"]["planets"]:
        if row["name"] == planet and row[key] == value:
            return True
    return False


def lord_shown_for_you(facts: dict, house: int, lord_house: int) -> bool:
    """True if the shared chapter on houses reads the buyer's lord of this
    house in the same house as the partner's.
    """
    for row in facts["book"]["houses"]:
        if row["house"] == house and row["lord_house"] == lord_house:
            return True
    return False


def moon_text(moon: MoonPlace) -> str:
    """Takes a Moon. Gives "Chitra, pada 3, in Libra"."""
    return (
        f"{moon.star_name}, pada {moon.pada}, in {sign_name(moon.sign_name)}"
    )


def sign_text(sign: int) -> str:
    """Takes a sign index. Gives its name as the text prints it."""
    return sign_name(SIGNS[sign])


def dates_of(facts: dict, start: datetime, end: datetime) -> str:
    """Takes two moments. Gives "5 January 2027 to 2 March 2027"."""
    chart = facts["you"]["chart"]
    return f"{day_text(chart, start)} to {day_text(chart, end)}"


def stay_line(facts: dict, stay: dict, opening: str, place: str) -> str:
    """Takes a stay of a planet. Gives one sentence with its dates.

    opening is such as "Mars passes through", place such as "Moon sign".
    """
    chart = facts["you"]["chart"]
    where = f"{WHOSE[stay['whose']]} {place}"
    if stay["open_start"]:
        return (
            f"{opening.split()[0]} is in {where} now, until "
            f"{day_text(chart, stay['end'])}."
        )
    return (
        f"{opening} {where} from "
        f"{dates_of(facts, stay['start'], stay['end'])}."
    )


def run_dates(run: dict) -> str:
    """Takes a run of months. Gives "May to July 2027" or one month."""
    return span_text(run["first"], run["last"])


def window_dates(stretch) -> str:
    """Takes a named window. Gives "November 2027 to February 2028", "July
    to October 2027", "April and May 2027" or one month.
    """
    return span_text(stretch.start, stretch.end)


# --- Windows and today ---------------------------------------------------------

def role_named(facts: dict, *kinds: str) -> dict | None:
    """Gives the first named window of one of the given roles ("strongest",
    "another" or "quiet"), or None.
    """
    for role in facts["roles"]:
        if role["role"] in kinds:
            return role
    return None


def calmest(facts: dict) -> dict:
    """Gives the calmest stretch, which every book has."""
    return role_named(facts, "strongest")


def strained(facts: dict) -> dict | None:
    """Gives the most strained stretch, or None when the months are even."""
    return role_named(facts, "quiet")


def place_of(facts: dict, month: Month) -> int:
    """Takes a month. Gives its place in the 36 months (may be outside)."""
    return month - facts["timing"].months[0].month


def band_at(facts: dict, month: Month) -> str:
    """Gives the band of a month inside the report: "stronger" (calmer),
    "ordinary" or "quieter" (more strained).
    """
    return facts["bands"][place_of(facts, month)]


def ease_month(facts: dict) -> Month | None:
    """Gives the first month after today whose band is above the strained
    band, or None if there is none in the report.
    """
    today = facts["today"]
    for month in facts["timing"].months:
        if month.month - today > 0 and band_at(facts, month.month) != "quieter":
            return month.month
    return None


def strained_run_end(facts: dict) -> Month:
    """Gives the last month of the run of more strained months that
    includes today.
    """
    month = facts["today"]
    last = facts["timing"].months[-1].month
    while last - month > 0 and band_at(facts, month + 1) == "quieter":
        month = month + 1
    return month


def right_now(facts: dict) -> dict | None:
    """Says whether the couple is in a strained time today.

    Gives None, or {"in_stretch": True when today lies in the most strained
    stretch, "until": its last month (or that of the run of more strained
    months), "ease": the first lighter month after today or None}.
    """
    today = facts["today"]
    role = role_named(facts, "quiet")
    if role is not None:
        stretch = role["stretch"]
        if stretch.start - today <= 0 <= stretch.end - today:
            return {"in_stretch": True, "until": stretch.end,
                    "ease": ease_month(facts)}
    if band_at(facts, today) == "quieter":
        return {"in_stretch": False, "until": strained_run_end(facts),
                "ease": ease_month(facts)}
    return None


def right_now_text(facts: dict) -> str:
    """Gives the sentences about a strained today for the answer and the
    talk plan, or "".

    "Right now you are in the most strained stretch of these three years,
    until May 2027. It tends to ease from June 2027, and the calmest stretch
    is February to July 2028."
    """
    now = right_now(facts)
    if now is None:
        return ""
    if now["in_stretch"]:
        first = (
            "Right now you are in the most strained stretch of these three "
            f"years, until {now['until']}."
        )
        run_end = strained_run_end(facts)
        if run_end - now["until"] > 0:
            first = (
                f"{first[:-1]}, and more strained months go on until "
                f"{run_end}."
            )
    elif now["until"] == facts["today"]:
        first = "Right now you are in one of your more strained months."
    else:
        first = (
            "Right now you are in a run of more strained months, until "
            f"{now['until']}."
        )
    best = calmest(facts)["stretch"]
    calm = f"the calmest stretch is {from_to(best.start, best.end)}"
    ease = now["ease"]
    if ease is None:
        return f"{first} Within these three years, {calm}."
    if ease - now["until"] > 0:
        return f"{first} It tends to ease from {ease}, and {calm}."
    return f"{first} A lighter month comes in {ease}, and {calm}."


def right_now_point(facts: dict) -> str:
    """Gives the key point about a strained today, one sentence of at most
    120 letters, or "".
    """
    now = right_now(facts)
    if now is None:
        return ""
    run_end = strained_run_end(facts)
    if now["in_stretch"] and run_end == now["until"]:
        line = (
            "Right now you are in your most strained stretch, until "
            f"{now['until']}"
        )
    elif now["in_stretch"]:
        # More strained months go on after the stretch: the line names
        # no end, only the first lighter month.
        line = "Right now you are in your most strained stretch"
    elif run_end == facts["today"]:
        line = "Right now your month together is more strained"
    else:
        line = (
            f"Right now your months together are more strained, until "
            f"{run_end}"
        )
    if now["ease"] is not None and now["ease"] - run_end > 0:
        line += f"; it tends to ease from {now['ease']}"
    return f"{line}."


def roles_text(facts: dict) -> str:
    """Gives the calmest and the most strained stretch as one sentence."""
    best = calmest(facts)["stretch"]
    text = (
        "The calmest stretch for the two of you together is "
        f"{from_to(best.start, best.end)}"
    )
    role = strained(facts)
    if role is None:
        return (
            f"{text}. Your joined months are even, within one point of each "
            "other, so no stretch stands out as strained."
        )
    return (
        f"{text}, and the most strained is {window_dates(role['stretch'])}."
    )


def strained_when(facts: dict, opening: str) -> str:
    """Takes the start of a sentence, such as "Tempers may run shorter".
    Gives it with the most strained stretch, or with the even months.
    """
    role = strained(facts)
    if role is None:
        return (
            f"{opening} in a tired week than in a rested one; your joined "
            "months are even, so no stretch stands out."
        )
    return (
        f"{opening} in the {role['name'].lower()}, "
        f"{window_dates(role['stretch'])}."
    )


def role_lines(facts: dict) -> list[str]:
    """Gives one line for each named window, in date order, such as
    "Calmest stretch: February to July 2028.".
    """
    lines = []
    for role in facts["roles"]:
        lines.append(f"{role['name']}: {window_dates(role['stretch'])}.")
    return lines


# --- Your answer -------------------------------------------------------------

def leaders(points: list[dict]) -> list[dict]:
    """Takes ranked points. Gives the first one with all that weigh as much:
    of equal ones, only the order of our own table puts one first.
    """
    return [point for point in points
            if point["weight"] == points[0]["weight"]]


def titles_text(points: list[dict]) -> str:
    """Gives the titles of points for the middle of a sentence."""
    return join_words([lower_first(point["title"]) for point in points])


def key_titles(points: list[dict]) -> str:
    """Gives the title of one point, or the short names of several, for a
    line on the first page.
    """
    if len(points) == 1:
        return titles_text(points)
    return join_words([lower_first(point["short"]) for point in points])


def answer_section(facts: dict) -> dict:
    """Gives the first section: why the two of you clash, in short."""
    rub = facts["frictions"][:FRICTIONS_SHOWN]
    fit = facts["agreements"][:AGREEMENTS_SHOWN]
    paragraphs = []
    found = []
    now = right_now_text(facts)
    if now:
        paragraphs.append(now)
    if rub:
        first = rub[0]
        paragraphs.append(
            "Where friction may come from: your two charts point first to "
            "this: "
            f"{lower_first(first['title'])}. {first['fact']}"
        )
        first_ones = leaders(rub)
        if len(rub) > 1:
            others = rub[len(first_ones):]
            texts = []
            if len(first_ones) > 1:
                texts.append(
                    f"With just as much weight: {titles_text(first_ones[1:])}."
                )
                if others:
                    texts.append(f"After that: {titles_text(others)}.")
            else:
                texts.append(f"Next come {titles_text(others)}.")
            texts.append(
                "Each has a section of its "
                "own in the chapter on fit and friction, with how it tends to "
                "show in daily life and a way to talk it through."
            )
            paragraphs.append(" ".join(texts))
        if first["weight"] < MILD_BELOW:
            paragraphs.append(
                "All of these are mild. Friction between you may have more to "
                "do with the season of life you are in than with your charts."
            )
        many = len(first_ones) > 1
        found.append(
            f"Likeliest friction point{'s' if many else ''}: "
            f"{titles_text(first_ones)}, with "
            f"{first['weight']:g} of {MOST_WEIGHT} points"
            f"{' each' if many else ''}."
        )
    else:
        paragraphs.append(
            "Among the points we check, your two charts "
            "show no friction at all. Quarrels then tend to come from the "
            "season of life more than from the charts."
        )
        found.append("No friction point shows up in your two charts.")
    if fit:
        names = []
        for point in fit:
            names.append(lower_first(point["title"]))
        paragraphs.append(
            f"Where you fit: {join_words(names)}. These are the places to "
            "stand on when the friction points are loud."
        )
        found.append(
            f"Strongest common ground: {titles_text(leaders(fit))}."
        )
    else:
        paragraphs.append(
            "None of the points of agreement we check stands out in your two "
            "charts. Common ground then has to be built by habit rather than "
            "found, which many couples do well."
        )
    paragraphs.extend([
        f"{roles_text(facts)} More strained only means more friction than "
        "usual in your two charts together. It does not say how anything "
        "ends.",
        "This book reads tendencies in two charts. It adds up no score and "
        "gives no verdict on your bond, which only the two of you can judge.",
        SAFETY,
    ])
    return section(
        "answer", "Why you two clash, in short", paragraphs,
        facts=[
            f"Your Moon: {moon_text(facts['you']['moon'])}",
            f"Your partner's Moon: {moon_text(facts['partner']['moon'])}",
        ],
        rewrite=False, found=found,
        when=role_lines(facts),
        helps=[
            "Read the friction points together, and let each of you mark the "
            "sentence that sounds most like your home.",
        ],
    )


# --- How each of you shows love ----------------------------------------------

def fifth_lord_sentence(person: dict, whose: str) -> str:
    """Says where the lord of the 5th house sits, for "your" or "their"."""
    fifth = person["fifth"]
    lord = fifth["lord"]
    house = fifth["lord_house"]
    if house == 5:
        return (
            f"Its lord, {with_the(lord)}, sits in the house itself, which "
            "tends to keep this side lively."
        )
    return (
        f"Its lord, {with_the(lord)}, sits in {whose} {ordinal(house)} "
        f"house{house_of(house)}, so play and affection are often found "
        "there too."
    )


def house_of(house: int) -> str:
    """Takes a house. Gives " of home and peace of mind" for the text
    after its number, or "" for a house whose name speaks of work, which
    this book about a couple does not dwell on.
    """
    words = area(house)
    if CAREER_WORDS.search(words) or "work" in words:
        return ""
    return f" of {words}"


def love_you_section(facts: dict) -> dict:
    """Writes how the buyer shows love. Only the buyer's chart is used, so an
    AI may rewrite it.
    """
    you = facts["you"]
    venus = you["planets"]["Venus"]
    venus_sign = you["signs"]["Venus"]
    moon = you["moon"]
    element = element_of(moon.sign)
    fifth = you["fifth"]
    return section(
        "love-you", "How you show love",
        [
            "Venus shows how a person gives and receives affection. Yours is "
            f"in {sign_name(venus['sign'])}, in your "
            f"{ordinal(venus['house'])} house. With Venus there, your love "
            "tends to show "
            f"{VENUS_LOVE[venus_sign]}.",
            VENUS_DIGNITY[venus["dignity"]],
            "The Moon shows what you need in return. Yours is in "
            f"{sign_name(moon.sign_name)}, {an(element)} sign, so your heart "
            f"tends to settle with {MOON_SETTLES[element]}.",
            "Your 5th house, the light side of love, is "
            f"{sign_text(fifth['sign'])}. That side of you tends to come out "
            f"through {FIFTH_PLAY[fifth['sign']]}. "
            f"{fifth_lord_sentence(you, 'your')}",
        ],
        facts=[
            f"Venus in {venus['sign']}: {venus['dignity_text']}",
            venus["condition_text"],
            f"5th lord {fifth['lord']} in your {ordinal(fifth['lord_house'])} "
            "house",
        ],
        found=[
            f"Venus in {sign_name(venus['sign'])}, your "
            f"{ordinal(venus['house'])} house. Moon in "
            f"{sign_name(moon.sign_name)}. 5th house "
            f"{sign_text(fifth['sign'])}.",
        ],
        when=venus["times"][:1],
        helps=[
            "Tell your partner which of these ways is yours. People tend to "
            "give the kind of love they would like to receive.",
        ],
    )


def love_partner_section(facts: dict) -> dict:
    """Writes how the partner shows love. Never rewritten by an AI."""
    you = facts["you"]
    partner = facts["partner"]
    venus = partner["planets"]["Venus"]
    venus_sign = partner["signs"]["Venus"]
    moon = partner["moon"]
    element = element_of(moon.sign)
    fifth = partner["fifth"]
    paragraphs = [
        "These lines are about your partner. They are written so that you can "
        "read them aloud together and ask what fits.",
        f"Your partner's Venus is in {sign_name(venus['sign'])}, in their "
        f"{ordinal(venus['house'])} house. With Venus there, your partner's "
        f"love tends to show {VENUS_LOVE[venus_sign]}.",
    ]
    if venus["dignity"] != you["planets"]["Venus"]["dignity"]:
        paragraphs.append(VENUS_DIGNITY[venus["dignity"]])
    traits = partner_traits(PLANET_IN_SIGN["Venus"][venus["sign"]].means)
    if shown_for_you(facts, "Venus", "sign", venus["sign"]):
        paragraphs.append(
            f"Venus stands in {sign_name(venus['sign'])} in both charts, so "
            "the section on your Venus in the chapter on planets speaks to "
            "your partner as well."
        )
    elif traits:
        paragraphs.append(
            f"A few traits of this Venus, from the old reading: {traits}"
        )
    paragraphs.append(
        f"Your partner's Moon is in {sign_name(moon.sign_name)}, "
        f"{an(element)} sign, so their heart tends to settle with "
        f"{MOON_SETTLES[element]}."
    )
    traits = partner_traits(SIGN_MEANINGS[moon.sign_name].moon)
    if moon.sign == you["moon"].sign:
        paragraphs.append(
            "Your Moons share one sign, so what the chapter on where you "
            "start from says about your Moon sign fits your partner too."
        )
    elif traits:
        paragraphs.append(
            f"The old reading of this Moon sign adds a few traits: {traits}"
        )
    fifth_text = (
        f"Your partner's 5th house is {sign_text(fifth['sign'])}, so the "
        f"light side of their love tends to come out through "
        f"{FIFTH_PLAY[fifth['sign']]}. {fifth_lord_sentence(partner, 'their')}"
    )
    paragraphs.append(fifth_text)
    traits = partner_traits(LORD_IN_HOUSE[5][fifth["lord_house"]].means)
    if not lord_shown_for_you(facts, 5, fifth["lord_house"]) and traits:
        paragraphs.append(
            f"Read for your partner, the lord of the 5th house there adds "
            f"this: {traits}"
        )
    paragraphs = calm_paragraphs(paragraphs)
    return section(
        "love-partner", "How your partner shows love", paragraphs,
        facts=[
            f"Your partner's Venus in {venus['sign']}: "
            f"{venus['dignity_text']}",
            partner_condition(venus),
        ],
        rewrite=False,
        found=[
            f"Your partner's Venus is in {sign_name(venus['sign'])}, in their "
            f"{ordinal(venus['house'])} house, and their Moon in "
            f"{sign_name(moon.sign_name)}.",
        ],
        when=partner_lines(venus["times"][:1]),
        helps=[
            "Ask your partner which sentence here is true and which is not. "
            "The answer tells you more than the chart.",
        ],
    )


FIFTH_LORD_PAIRS = {
    "same": "One planet rules both 5th houses, so the same kinds of fun tend "
            "to suit both of you.",
    "good": "The lords of your two 5th houses get along, so shared fun is "
            "usually easy to find.",
    "neutral": "The lords of your two 5th houses are neutral to each other, "
               "so each of you may need your own kind of fun now and then.",
    "mixed": "The lords of your two 5th houses pull in different directions, "
             "so taking turns at choosing the plan for the evening keeps it "
             "fair.",
}
FIFTH_LORD_PAIRS["opposed"] = FIFTH_LORD_PAIRS["mixed"]


def love_side_section(facts: dict) -> dict:
    """Puts the two ways of loving side by side, in a table."""
    you = facts["you"]
    partner = facts["partner"]
    rows = []
    for name, key in (("Venus", "Venus"), ("Moon", "Moon")):
        own = you["signs"][key]
        other = partner["signs"][key]
        rows.append([name, sign_text(own), sign_text(other)])
        rows.append([f"Element of {with_the(name)}", element_of(own),
                     element_of(other)])
    rows.append(["5th house", sign_text(you["fifth"]["sign"]),
                 sign_text(partner["fifth"]["sign"])])
    rows.append(["Lord of the 5th", you["fifth"]["lord"],
                 partner["fifth"]["lord"]])
    venus_pair = element_pair(element_of(you["signs"]["Venus"]),
                              element_of(partner["signs"]["Venus"]))
    moon_pair = element_pair(element_of(you["moon"].sign),
                             element_of(partner["moon"].sign))
    fifth_level = lords_level(you["fifth"]["lord"], partner["fifth"]["lord"])
    return section(
        "love-side", "Two ways of loving, side by side",
        [
            "Two people seldom love in the same language. The table puts "
            "yours next to each other, and the lines below say how they meet.",
            VENUS_PAIRS[venus_pair],
            MOON_PAIRS[moon_pair],
            FIFTH_LORD_PAIRS[fifth_level],
        ],
        table={"head": ["In the chart", "You", "Your partner"], "rows": rows},
        rewrite=False,
        found=[
            f"Venus: {element_of(you['signs']['Venus'])} for you, "
            f"{element_of(partner['signs']['Venus'])} for your partner. Moon: "
            f"{element_of(you['moon'].sign)} and "
            f"{element_of(partner['moon'].sign)}.",
        ],
        facts=["Elements of the signs as in Brihat Parashara Hora Shastra, "
               "chapter 4; reading them for a couple is a modern method"],
        helps=[
            "Swap for one week: each of you shows love in the other's way, "
            "and then you talk about how it felt.",
        ],
    )


# --- Where you fit and where you rub -----------------------------------------

# Said on the card "In step at the moment" while the joined months are more
# strained, so that the card and the dates agree.
STEPS_WHILE_STRAINED = (
    "The periods that run now in your two charts point the same way. That "
    "tends to help most once the present strained months pass."
)

def agree_section(facts: dict) -> dict:
    """Shows the strongest points of agreement as cards."""
    fit = facts["agreements"][:AGREEMENTS_SHOWN]
    cards = []
    for point in fit:
        texts = [point["fact"]]
        if point["detail"]:
            texts.append(point["detail"])
        daily = point["daily"]
        if point["id"] == "steps" and right_now(facts) is not None:
            daily = STEPS_WHILE_STRAINED
        texts.append(daily)
        cards.append(card(
            point["title"], texts,
            tag=f"weight {point['weight']:g} of {MOST_WEIGHT}",
            look="good", lists=[("How to use it", [point["talk"]])],
        ))
    paragraphs = [
        "Before the friction, the common ground. We check "
        f"{len(AGREEMENT)} possible points of agreement between two charts. "
        "These weigh the most in yours.",
    ]
    if 0 < len(fit) < AGREEMENTS_SHOWN:
        paragraphs.append(
            f"Only {len(fit)} of them show up, fewer than in most pairs, so "
            "the ones below matter all the more."
        )
    if not fit:
        paragraphs = [
            f"We check {len(AGREEMENT)} possible points of agreement between "
            "two charts, and none of them shows up in yours. Common ground "
            "then grows from shared habits more than from the charts.",
        ]
    sources = []
    for point in fit:
        sources.append(point["source"])
    return section(
        "agree", "Where you naturally agree", paragraphs,
        rewrite=False, cards=cards, facts=sources,
        found=[
            f"{len(facts['agreements'])} of {len(AGREEMENT)} points of "
            "agreement show up in your two charts.",
        ],
        when=[
            "A calm stretch to build on them: "
            f"{window_dates(calmest(facts)['stretch'])}.",
        ],
        helps=[
            "When a quarrel starts, name one of these out loud first. It "
            "reminds both of you what is not in question.",
        ],
    )


def rub_section(facts: dict) -> dict:
    """Lists every friction point that shows up, ranked by weight."""
    rows = []
    for number, point in enumerate(facts["frictions"]):
        kind = "old rule"
        if "modern" in point["source"]:
            kind = "modern"
        rows.append([str(number + 1), point["title"], f"{point['weight']:g}",
                     kind])
    count = len(facts["frictions"])
    paragraphs = [
        f"We check {len(FRICTION)} possible points of friction between two "
        "charts. Each one that shows up gets a weight from 0 to "
        f"{MOST_WEIGHT}: the heavier, the more often it tends to show in "
        f"daily life. Below {MILD_BELOW} a point is mild, from {CLEAR_FROM} "
        "it is clear.",
        "Some rules come from the old texts on matching, others are modern "
        "ways of laying two charts over each other. The table says which. "
        + ("The first three of the table follow, each in a section of its "
           "own." if count >= FRICTIONS_SHOWN else
           "What shows up has a section of its own below."),
    ]
    if count < FRICTIONS_SHOWN:
        paragraphs.append(
            f"Only {count} show up in your charts, fewer than in most pairs. "
            "That is good news, and it is said plainly here."
        )
    else:
        top = facts["frictions"][0]["weight"]
        paragraphs.append(
            f"The heaviest point in your charts weighs {top:g}, which counts "
            f"as {strength_of(top)}."
        )
    return section(
        "rub", "Where you rub: every point we checked", paragraphs,
        table={"head": ["Rank", "Friction point", "Weight", "Kind"],
               "rows": rows},
        rewrite=False,
        found=[
            f"{count} of {len(FRICTION)} possible friction points show up in "
            "your two charts.",
        ],
        facts=["The weights are our own; the rules behind them are listed at "
               "the end of the book"],
    )


def friction_when(facts: dict, point: dict) -> list[str]:
    """Gives the dates on which a friction point tends to show more."""
    sky_facts = facts["sky"]
    you = facts["you"]["running"]
    partner = facts["partner"]["running"]
    point_id = point["id"]
    if point_id == "temper":
        return [strained_when(facts, "Tempers may run shorter")]
    if point_id in ("minds", "steps") and you and partner:
        return [
            f"Your antardasha changes on {you[1]['end']}, your partner's on "
            f"{partner[1]['end']}. Around such days small decisions may need "
            "more talk.",
        ]
    if point_id == "distance" and sky_facts["sun_moons"]:
        parts = []
        for entry in sky_facts["sun_moons"][:2]:
            day = day_text(facts["you"]["chart"], entry["moment"])
            parts.append(f"{WHOSE[entry['whose']]} Moon sign on {day}")
        return [
            f"The Sun enters {join_words(parts)}. The difference tends to be "
            "felt around those days.",
        ]
    spells = sky_facts["mercury_back"]
    if point_id in ("pace", "speech", "mercury") and spells:
        dates = dates_of(facts, spells[0]["start"], spells[0]["end"])
        openings = {
            "pace": f"Plans tend to change while Mercury moves backwards, "
                    f"from {dates}.",
            "speech": f"Words are easily misread from {dates}, while Mercury "
                      "moves backwards.",
            "mercury": f"From {dates} Mercury moves backwards, so messages "
                       "between you may need a second reading.",
        }
        return [openings[point_id]]
    if point_id == "elements" and sky_facts["full_moons"]:
        days = []
        for entry in sky_facts["full_moons"][:2]:
            days.append(day_text(facts["you"]["chart"], entry["moment"]))
        return [f"Feelings tend to run high around the full moons in your "
                f"Moon signs: {join_words(days)}."]
    if point_id == "mars-moon" and sky_facts["mars_moons"]:
        return [stay_line(facts, sky_facts["mars_moons"][0],
                          "Mars passes through", "Moon sign")]
    if point_id in ("mars-home", "home") and sky_facts["mars_fourths"]:
        return [stay_line(facts, sky_facts["mars_fourths"][0],
                          "Mars crosses", "4th house sign")]
    if point_id == "saturn-moon" and sky_facts["saturn_changes"]:
        day = day_text(facts["you"]["chart"],
                       sky_facts["saturn_changes"][0]["moment"])
        return [f"In the sky, Saturn next changes sign on {day}. The mood "
                "of a season tends to change with it, while this point "
                "itself stays in your charts."]
    if point_id == "sevenths" and sky_facts["jupiter_sevenths"]:
        return [stay_line(facts, sky_facts["jupiter_sevenths"][0],
                          "Jupiter moves through", "7th house sign")]
    if point_id == "venus" and sky_facts["venus_back"]:
        spell = sky_facts["venus_back"][0]
        return [f"Venus moves backwards from "
                f"{dates_of(facts, spell['start'], spell['end'])}, when old "
                "questions of affection tend to come back."]
    return [strained_when(facts, "It tends to show most")]


def friction_section(facts: dict, number: int, point: dict) -> dict:
    """Writes one of the three likeliest friction points."""
    level = strength_of(point["weight"])
    paragraphs = [point["daily"]]
    if point["detail"]:
        paragraphs.append(point["detail"])
    paragraphs.append(
        f"As friction point {number}, it weighs {point['weight']:g} of "
        f"{MOST_WEIGHT} points in your two charts, which counts as {level}."
    )
    first_mild = next(
        (place for place, one in enumerate(facts["frictions"], 1)
         if strength_of(one["weight"]) == "mild"), None
    )
    if number == first_mild:  # said once, not under each mild point
        paragraphs.append(
            "A mild point may hardly show in a good month. It is named so "
            "that you recognise it if it does."
        )
    return section(
        f"friction-{number}", f"Friction point {number}: {point['title']}",
        paragraphs, rewrite=False, tag=TAG_WORDS[level],
        found=[point["fact"]], when=friction_when(facts, point),
        helps=[point["talk"]], facts=[point["source"]],
    )


def mars_contacts(facts: dict) -> str:
    """Says whether one chart's Mars shares a sign with the other's Venus."""
    you = facts["you"]["signs"]
    partner = facts["partner"]["signs"]
    lines = []
    if you["Mars"] == partner["Venus"]:
        lines.append(
            f"Your Mars and your partner's Venus share "
            f"{sign_text(you['Mars'])}."
        )
    if partner["Mars"] == you["Venus"]:
        lines.append(
            f"Your partner's Mars and your Venus share "
            f"{sign_text(partner['Mars'])}."
        )
    if not lines:
        return (
            "Neither Mars stands in the sign of the other's Venus, so drive "
            "and affection meet in the usual way, through daily life."
        )
    return (
        f"{' '.join(lines)} Drive meets affection here, which tends to keep "
        "things lively and warm. Reading it so is a modern method."
    )


def mars_venus_section(facts: dict) -> dict:
    """Compares Mars and Venus in both charts."""
    you = facts["you"]
    partner = facts["partner"]
    rows = []
    for planet in ("Mars", "Venus"):
        own = you["planets"][planet]
        other = partner["planets"][planet]
        rows.append([f"{planet} in", sign_name(own["sign"]),
                     sign_name(other["sign"])])
        rows.append([f"{planet} in house", ordinal(own["house"]),
                     ordinal(other["house"])])
        rows.append([f"Strength of {planet}", condition_word(own),
                     condition_word(other)])
    own_mars = you["planets"]["Mars"]
    other_mars = partner["planets"]["Mars"]
    paragraphs = [
        "Mars shows how each of you pushes, argues and gets things done. "
        "Venus shows how each of you softens, enjoys and makes up. Between "
        "them they decide much of the weather at home.",
    ]
    own_text = without_career(pick(
        PLANET_IN_HOUSE["Mars"][own_mars["house"]].means, TOPIC.keeps,
    ))
    if shown_for_you(facts, "Mars", "house", own_mars["house"]):
        paragraphs.append(
            "Your own Mars has a section in the chapter on planets."
        )
    else:
        paragraphs.append(
            f"Your Mars sits in your {ordinal(own_mars['house'])} house. "
            f"{own_text}".strip()
        )
    traits = partner_traits(PLANET_IN_HOUSE["Mars"][other_mars["house"]].means)
    if other_mars["house"] == own_mars["house"]:
        paragraphs.append(
            f"Your partner's Mars sits in the {ordinal(other_mars['house'])} "
            "house as well, so the same house reading fits both of you."
        )
    elif traits:
        paragraphs.append(
            f"Your partner's Mars sits in their "
            f"{ordinal(other_mars['house'])} house. Read for them, it "
            f"suggests this: {traits}"
        )
    else:
        paragraphs.append(
            f"Your partner's Mars sits in their "
            f"{ordinal(other_mars['house'])} "
            f"house{house_of(other_mars['house'])}, where its drive tends to "
            "show most."
        )
    paragraphs.append(mars_contacts(facts))
    paragraphs = calm_paragraphs(paragraphs)
    return section(
        "mars-venus", "Mars and Venus in both charts", paragraphs,
        table={"head": ["In the birth chart", "You", "Your partner"],
               "rows": rows},
        rewrite=False,
        found=[
            f"Your Mars is in {sign_name(own_mars['sign'])}, your partner's "
            f"in {sign_name(other_mars['sign'])}.",
        ],
        when=own_mars["times"][:1],
        facts=[
            own_mars["condition_text"],
            partner_condition(other_mars),
        ],
        helps=[
            "When Mars runs hot in either of you, give it a job with an end: "
            "a repair, a run, a clean-up.",
        ],
    )


def sevenths_section(facts: dict) -> dict:
    """Compares the two 7th houses and their lords."""
    you = facts["you"]["seventh"]
    partner = facts["partner"]["seventh"]
    own_lord = you["lord_facts"]
    other_lord = partner["lord_facts"]
    rows = [
        ["Sign of the 7th", sign_text(you["sign"]),
         sign_text(partner["sign"])],
        ["Lord of the 7th", you["lord"], partner["lord"]],
        ["The lord sits in", f"{ordinal(own_lord['house'])} house",
         f"{ordinal(other_lord['house'])} house"],
        ["Strength of the lord", condition_word(own_lord),
         condition_word(other_lord)],
    ]
    paragraphs = [
        "The 7th house is the place of the partner in every chart. Its lord "
        "shows what each of you tends to expect from the other person, often "
        "without saying it.",
        SEVENTH_PAIRS[lords_level(you["lord"], partner["lord"])],
    ]
    traits = partner_traits(LORD_IN_HOUSE[7][other_lord["house"]].means)
    if lord_shown_for_you(facts, 7, other_lord["house"]):
        paragraphs.append(
            "Both 7th lords sit in the same house of their charts, so the "
            "section on your 7th house in the chapter on houses fits your "
            "partner too."
        )
    elif traits:
        paragraphs.append(
            "Your partner's 7th lord sits in their "
            f"{ordinal(other_lord['house'])} house. Read for them, it "
            f"suggests this: {traits}"
        )
    when = []
    for stay in facts["sky"]["jupiter_sevenths"][:2]:
        when.append(stay_line(facts, stay, "Jupiter visits", "7th house sign"))
    paragraphs = calm_paragraphs(paragraphs)
    return section(
        "sevenths", "What each of you looks for in a partner", paragraphs,
        table={"head": ["In the birth chart", "You", "Your partner"],
               "rows": rows},
        rewrite=False,
        found=[
            f"Your 7th house is {sign_text(you['sign'])} with the lord "
            f"{with_the(you['lord'])}; your partner's is "
            f"{sign_text(partner['sign'])} with the lord "
            f"{with_the(partner['lord'])}.",
        ],
        when=when,
        facts=[
            f"Your partner's 7th lord, {with_the(other_lord['name'])}, is "
            f"{condition_word(other_lord)} in the strength table",
        ],
        helps=[
            "Each of you finishes the sentence 'A good partner is someone "
            "who' three times. Compare the lists over tea.",
        ],
    )


# --- How to talk when it is tense --------------------------------------------

MERCURY_DIGNITY = {
    "exalted": "Mercury is at its best in this sign, so words are a strength "
               "to lean on in a tense moment.",
    "moolatrikona": "Mercury is at home in this sign, so words are a strength "
                    "to lean on in a tense moment.",
    "own": "Mercury is at home in this sign, so words are a strength to lean "
           "on in a tense moment.",
    "friend": "",
    "neutral": "",
    "enemy": "Mercury has to adapt in this sign, so under stress words may "
             "come out sharper or vaguer than they are meant.",
    "debilitated": "Mercury stands in its most modest sign, so in a tense "
                   "moment the right words may come late, often after the "
                   "talk is over.",
}
# The shared readings of Mercury in Gemini and in Virgo
# (meanings/planet_in_sign.py) open with the strength of the sign too. Next
# to the sentence above they would say it twice.
OWN_SIGN_AGAIN = re.compile(r"^Mercury is in its own sign, so (\w)")
STRONG_SEAT_AGAIN = (
    "Mercury is both exalted and at home here, its strongest seat. "
)


def traits_said_once(traits: str, dignity: str) -> str:
    """Takes the partner's traits of Mercury and Mercury's dignity. Gives the
    traits without their opening words on the strength of the sign, if the
    sentence of MERCURY_DIGNITY has said them already. Nothing else is left
    out."""
    if not MERCURY_DIGNITY[dignity]:
        return traits
    traits = traits.removeprefix(STRONG_SEAT_AGAIN)
    return OWN_SIGN_AGAIN.sub(lambda found: found[1].upper(), traits)


def talk_paragraphs(person: dict, subject: str, whose: str) -> list[str]:
    """Writes how one person talks when it is tense.

    subject is "you" or "your partner", whose is "your" or "their".
    """
    mercury = person["planets"]["Mercury"]
    sign = person["signs"]["Mercury"]
    moon = person["moon"]
    element = element_of(moon.sign)
    opening = capital(subject)
    if subject == "you":
        lead = "Mercury shows how a person speaks and listens."
    else:
        lead = "Your partner's way with words is read from Mercury too."
    paragraphs = [
        f"{lead} {capital(whose)} "
        f"Mercury is in {sign_name(mercury['sign'])}, in {whose} "
        f"{ordinal(mercury['house'])} house, so {whose} words tend to come "
        f"{MERCURY_TALK[sign]}.",
    ]
    if MERCURY_DIGNITY[mercury["dignity"]]:
        paragraphs.append(MERCURY_DIGNITY[mercury["dignity"]])
    verb = "tend" if subject == "you" else "tends"
    paragraphs.append(
        f"{capital(whose)} Moon star, {moon.star_name}, counts as "
        f"{GANA_WORDS[moon.gana]} in the old tables. {opening} {verb} to be "
        f"{GANA_TEMPER[moon.gana]}."
    )
    be = "are" if subject == "you" else "is"
    mood = (
        f"{capital(whose)} Moon is in {an(element)} sign. When {subject} "
        f"{be} upset, {whose} mood often {MOON_UPSET[element]}."
    )
    if (moon.gana, element) in TEMPER_MEETS:
        mood += f" {TEMPER_MEETS[moon.gana, element]}"
    paragraphs.append(mood)
    return paragraphs


def talk_you_section(facts: dict) -> dict:
    """Writes how the buyer talks when it is tense. Only the buyer's chart is
    used, so an AI may rewrite it.
    """
    you = facts["you"]
    mercury = you["planets"]["Mercury"]
    return section(
        "talk-you", "How you talk when it is tense",
        talk_paragraphs(you, "you", "your"),
        facts=[
            mercury["condition_text"],
            f"Mercury in {mercury['sign']}: {mercury['dignity_text']}",
        ],
        found=[
            f"Mercury in {sign_name(mercury['sign'])}, your "
            f"{ordinal(mercury['house'])} house. Moon star "
            f"{you['moon'].star_name}, {GANA_WORDS[you['moon'].gana]} in "
            "temper.",
        ],
        when=mercury["times"][:1],
        helps=[
            "Notice the first sentence you say in a quarrel. It sets the tone "
            "for the rest, and it is the easiest one to change.",
        ],
    )


def talk_partner_section(facts: dict) -> dict:
    """Writes how the partner talks when it is tense. Never sent to an AI."""
    partner = facts["partner"]
    mercury = partner["planets"]["Mercury"]
    paragraphs = talk_paragraphs(partner, "your partner", "their")
    paragraphs[0] = paragraphs[0].replace("Their Mercury", "Your partner's "
                                          "Mercury", 1)
    traits = traits_said_once(
        partner_traits(PLANET_IN_SIGN["Mercury"][mercury["sign"]].means),
        mercury["dignity"],
    )
    if shown_for_you(facts, "Mercury", "sign", mercury["sign"]):
        paragraphs.append(
            f"Mercury stands in {sign_name(mercury['sign'])} in both charts, "
            "so the section on your Mercury in the chapter on planets fits "
            "your partner as well."
        )
    elif traits:
        paragraphs.append(
            f"A few traits of this Mercury, from the old reading: {traits}"
        )
    paragraphs = calm_paragraphs(paragraphs)
    return section(
        "talk-partner", "How your partner talks when it is tense", paragraphs,
        facts=[partner_condition(mercury)],
        rewrite=False,
        found=[
            f"Your partner's Mercury is in {sign_name(mercury['sign'])}, and "
            f"their Moon star {partner['moon'].star_name} counts as "
            f"{GANA_WORDS[partner['moon'].gana]}.",
        ],
        when=partner_lines(mercury["times"][:1]),
        helps=[
            "Ask your partner how they would like to be spoken to when they "
            "are upset, and write the answer down.",
        ],
    )


def gana_key(first: str, second: str) -> tuple[str, str]:
    """Takes two ganas. Gives them in the order Deva, Manushya, Rakshasa."""
    if GANA_GROUPS.index(first) <= GANA_GROUPS.index(second):
        return first, second
    return second, first


def talk_together_section(facts: dict) -> dict:
    """Says how the two of you may talk when it is tense."""
    you = facts["you"]
    partner = facts["partner"]
    own = element_of(you["signs"]["Mercury"])
    other = element_of(partner["signs"]["Mercury"])
    key = tuple(sorted((own, other)))
    match = facts["match"]
    maitri = match.find("maitri").points
    gana = match.find("gana").points
    minds = f"The lords of your two Moon signs {MINDS[maitri]}."
    shown = [point["id"] for point in facts["agreements"][:AGREEMENTS_SHOWN]]
    if "minds" in shown:
        # The chapter on fit has said it already; here it becomes a step.
        minds = (
            "Your minds tend to meet, as the chapter on fit shows, so in a "
            "tense talk start from the point you already agree on."
        )
    elif you["moon"].lord == partner["moon"].lord:
        minds = (
            f"{start_with_the(you['moon'].lord)} rules both your Moon signs, "
            "so the way you judge a matter tends to be alike."
        )
    when = []
    spells = facts["sky"]["mercury_back"]
    if spells:
        when.append(
            "Mercury next moves backwards from "
            f"{dates_of(facts, spells[0]['start'], spells[0]['end'])}. "
            "Important talks tend to go better before or after it."
        )
    return section(
        "talk-together", "A way to talk that suits you both",
        [
            "When it gets tense, three things decide how a talk goes: how "
            "each of you speaks, how each of you gets upset, and how your "
            "minds weigh a matter. All three are read from your charts here.",
            TALK_PAIRS[key],
            GANA_PAIRS[gana_key(you["moon"].gana, partner["moon"].gana)],
            minds,
        ],
        rewrite=False,
        found=[
            f"Mercury: {own} for you, {other} for your partner. Temper: "
            f"{GANA_WORDS[you['moon'].gana]} and "
            f"{GANA_WORDS[partner['moon'].gana]}.",
        ],
        when=when,
        facts=[
            f"Graha Maitri {maitri:g} of 5 points, Gana {gana:g} of 6 points",
            "Mercury and the Moon of both charts; elements as in Brihat "
            "Parashara Hora Shastra, chapter 4",
        ],
        helps=[PAUSE],
    )


# The question that the talk plan puts first.
ASK_FIRST = "Do you want me to listen, help or give you time?"
# The step that the talk plan and the talk chapter share.
PAUSE = (
    "Agree now, while it is calm, on one sentence that either of you may say "
    "to pause a quarrel."
)


def counted(number: int, word: str) -> str:
    """Takes a count and a word. Gives "1 way", "3 friction points" or
    "no Mars months".
    """
    if number == 0:
        return f"no {word}s"
    if number == 1:
        return f"1 {word}"
    return f"{number} {word}s"


def peace_cards(facts: dict) -> list[dict]:
    """Gives the cards on making peace for the talk plan: one if both Moons
    share an element, otherwise one for each of you.
    """
    own = element_of(facts["you"]["moon"].sign)
    other = element_of(facts["partner"]["moon"].sign)
    if own == other:
        return [card("When either of you is upset", [PEACE[own]], tag=own,
                     look="good")]
    return [
        card("When you are upset", [PEACE[own]], tag=own, look="good"),
        card("When your partner is upset", [PEACE[other]], tag=other,
             look="good"),
    ]


def calm_today_text(facts: dict) -> str:
    """Gives the sentences about today when it is not strained: its band,
    and the next more strained month or run of months, if one follows.
    """
    today = facts["today"]
    band = band_at(facts, today)
    first = f"Right now, {today} is an ordinary month for the two of you."
    if band == "stronger":
        first = f"Right now, {today} is one of your calmer months together."
    for run in facts["storm_runs"]:
        if run["first"] - today <= 0:
            continue
        # A single month is no run: the table beside it shows one month.
        if run["length"] == 1:
            return f"{first} The next more strained month is {run['first']}."
        return (
            f"{first} The next run of more strained months begins in "
            f"{run['first']}."
        )
    return f"{first} No more strained month follows in this report."


def dates_card(facts: dict) -> dict:
    """Gives the card with today's strain, the windows and the Mars
    months, for the talk plan.
    """
    texts = [right_now_text(facts) or calm_today_text(facts)]
    months = mars_months_text(facts)
    lists = [("The named stretches", role_lines(facts))]
    if months:
        texts.append(
            "Quick words come more easily while Mars passes through one of "
            "your Moon signs. Keep teasing light in those months."
        )
        lists.append(("Mars on a Moon sign", [months]))
    return card("Dates to keep in mind", texts, look="steady", lists=lists)


def talk_plan_section(facts: dict) -> dict:
    """Puts the advice of the book in one place: a way to talk through each
    friction point, how each of you makes peace, the question to ask first,
    the strained stretch of now and the months of Mars on a Moon. Never
    rewritten by an AI, because it uses the partner's chart.
    """
    rub = facts["frictions"][:FRICTIONS_SHOWN]
    talks = [point["talk"] for point in rub]
    cards = []
    if ASK_FIRST not in " ".join(talks):
        cards.append(card(
            "Ask first", [f"Before a hard talk, ask: \"{ASK_FIRST}\""],
            look="good",
        ))
    if talks:
        cards.append(card(
            "Your friction points", [
                f"{capital(join_words([lower_first(p['short']) for p in rub]))}"
                ": one way to talk each through.",
            ], look="plain", lists=[("Try this", talks)],
        ))
    cards.extend(peace_cards(facts))
    cards.append(card("A pause sentence", [PAUSE], look="good"))
    cards.append(dates_card(facts))
    hot = hot_months(facts)
    peace = len(peace_cards(facts))
    best = calmest(facts)["stretch"]
    when = [f"Your calmest stretch begins in {best.start}."]
    if best.start - facts["today"] <= 0:
        when = [f"Your calmest stretch lasts until {best.end}."]
    for month in hot:
        if month - facts["today"] >= 0:
            when.append(f"The next Mars month: {month}.")
            break
    return section(
        "talk-plan", "Your talk plan, all in one place",
        [
            "This section gathers the advice of the book in one place. Keep "
            "it where both of you see it, or take a photo of it.",
        ],
        rewrite=False, cards=cards,
        found=[
            f"{counted(len(talks), 'friction point')}, "
            f"{counted(peace, 'way')} of making peace and "
            f"{counted(len(hot), 'Mars month')}, in one place.",
        ],
        when=when,
        helps=["Read this plan together once a month, on a calm evening."],
        facts=["Gathered from the chapters on friction, talk, peace and dates "
               "in this book"],
    )


# --- WHEN: the named windows -------------------------------------------------

# Today's month in the words of the month cards.
TODAY_BANDS = {
    "stronger": "one of your calmer months together",
    "ordinary": "an ordinary month for the two of you",
    "quieter": "one of your more strained months together",
}
SOON = 2  # a calmest stretch that opens this many months from now is near
YEAR_AHEAD = 12  # the months of "the coming year"


def today_found(facts: dict) -> str:
    """Gives the line about today: "Today is 8 December 2026. December 2026
    is one of your more strained months together."
    """
    today = facts["today"]
    return (
        f"Today is {facts['book']['today_text']}. {today} is "
        f"{TODAY_BANDS[band_at(facts, today)]}."
    )


def coming_line(facts: dict) -> str:
    """Gives one sentence about the coming twelve months. It only names the
    calmest stretch or a run of calmer months, so that it never names a
    range that differs from them.
    """
    today = facts["today"]
    best = calmest(facts)["stretch"]
    if is_even(facts["timing"]):
        return (
            "Your joined months are even, so steady habits count for more "
            "than dates."
        )
    if best.start - today <= 0:
        return f"Your calmest stretch is open now, until {best.end}."
    if best.start - today <= SOON:
        return f"Your calmest stretch is near: it opens in {best.start}."
    run = next_calm_run(facts)
    if run is not None and run["first"] - today <= 0:
        return (
            "You are in a run of calmer months together now, until "
            f"{run['last']}."
        )
    if run is not None:
        return f"Your next calmer months together: {run_dates(run)}."
    return (
        "No calmer month falls in the next twelve months; your calmest "
        f"stretch opens in {best.start}."
    )


def next_calm_run(facts: dict) -> dict | None:
    """Gives the first run of calmer months that is open now or begins
    within the coming year, or None.
    """
    today = facts["today"]
    for run in facts["calm_runs"]:
        if run["last"] - today < 0:
            continue
        if run["first"] - today >= YEAR_AHEAD:
            return None
        return run
    return None


def far_tip(facts: dict) -> str:
    """Gives the tip when the calmest stretch is more than NEAR_MONTHS
    away. It never says that nothing asks you to wait: it names the first
    calmer month of the coming year for the postponed talk, or, without one,
    says how to raise a hard subject until the calmest stretch opens.
    """
    best = calmest(facts)["stretch"]
    run = next_calm_run(facts)
    if run is None:
        return (
            f"Until your calmest stretch opens in {best.start}, raise hard "
            "subjects one at a time, on a rested evening."
        )
    if run["first"] - facts["today"] <= 0:
        return (
            "You are in a run of calmer months together now, until "
            f"{run['last']}. Use it for the one conversation you keep "
            "postponing."
        )
    return (
        f"Your next calmer months together: {run_dates(run)}. Save the one "
        f"conversation you keep postponing for {run['first']}."
    )


def window_tip(facts: dict) -> str:
    """Gives the tip for the calmest stretch. It always points at its first
    month, which is a calmer month by the way the windows are chosen, or,
    when that stretch is far away, at the first calmer month before it
    (far_tip).
    """
    names = TOPIC.names
    best = calmest(facts)["stretch"]
    if is_even(facts["timing"]):
        return (
            "Your months are even, so any rested evening suits the one "
            "conversation you keep postponing."
        )
    away = best.start - facts["today"]
    if away <= 0:
        return names.open_tip
    if away == 1:
        return names.near_tip.format(start=best.start)
    if away <= NEAR_MONTHS:
        return names.middle_tip.format(start=best.start)
    return far_tip(facts)


def maha_lines(facts: dict) -> list[str]:
    """Gives a line for each new mahadasha of either of you inside the
    book, without ages.
    """
    lines = []
    for change in facts["book"]["maha_changes"]:
        lines.append(
            f"On {change['start']} your long period changes: your "
            f"{change['lord']} mahadasha begins. For your relationship it "
            f"tends to bring {TOPIC.roles[change['lord']].short}."
        )
    for change in facts["partner_mahas"]:
        lines.append(
            f"On {change['start']} your partner's long period changes: their "
            f"{change['lord']} mahadasha begins."
        )
    return lines


def maha_point(facts: dict) -> str:
    """Gives the key point about a new mahadasha, for the couple, in one
    sentence of at most 120 letters, or "" if neither begins one.
    """
    own = facts["book"]["maha_changes"]
    other = facts["partner_mahas"]
    you = facts["you"]["running"]
    partner = facts["partner"]["running"]
    if own and other:
        return (
            f"Your long period changes on {own[0]['start']}, and your "
            f"partner's on {other[0]['start']}."
        )
    if own and partner:
        return (
            f"Your long period changes on {own[0]['start']}; your partner's "
            f"stays {partner[0]['lord']} for these three years."
        )
    if other and you:
        return (
            f"Your partner's long period changes on {other[0]['start']}; "
            f"yours stays {you[0]['lord']} for these three years."
        )
    return ""


def windows_section(facts: dict) -> dict:
    """Names the windows in date order, today, the coming year and the new
    mahadashas of both. It stands in for the shared section, whose windows
    are the best six-month averages: here each window begins and ends on a
    month of its own band (couple_windows), and no age is printed.
    """
    book = facts["book"]
    paragraphs = list(HOW_CALM)
    found = []
    when = []
    proof = []
    for row in book["running"][:2]:
        links = best_links(book, row["lord"])
        link = links[0] if links else no_link_words(book, row["lord"])
        proof.append(f"{row['lord']}, {row['name'].lower()} lord now, {link}")
    for role in facts["roles"]:
        text = f"{window_dashas(book, role)} {window_sky(book, role)}"
        if role["role"] == "quiet":
            text += (
                " Such months suit small plans, short talks and early nights."
            )
        paragraphs.append(text)
        stretch = role["stretch"]
        found.append(
            f"{role['name']}, {months_text(stretch.length)}: "
            f"{window_dates(stretch)}."
        )
        when.append(
            f"{role['name']} from {from_to(stretch.start, stretch.end)}."
        )
        proof.append(window_sky_proof(book, role))
    found.append(today_found(facts))
    line = coming_line(facts)
    tip = window_tip(facts)
    if line not in tip:
        when.append(line)
    when.extend(maha_lines(facts))
    last = facts["timing"].months[-1].month
    return section(
        "when", f"Your relationship windows until {last}", paragraphs,
        facts=proof, rewrite=False, found=found, when=when,
        helps=[
            tip,
            "In the more strained months, agree to pause a quarrel and sleep "
            "on it before any decision.",
        ],
    )


def timeline_drawing(facts: dict) -> dict:
    """Draws the shared timeline with the windows of this book and the words
    of a couple. It stands in for the shared drawing.
    """
    book = facts["book"]
    roles = []
    for role in facts["roles"]:
        roles.append({**role, "note": ""})
    graphic = timeline_scene(
        "when", TOPIC.name, facts["timing"], book["antardashas"],
        facts["today"], roles=roles, bands=facts["bands"],
        marks=mahadasha_marks(book), names=TOPIC.names,
    )
    graphic["note"] = graphic["note"].replace(
        "Filled bars are your stronger months, grey bars ordinary and empty "
        "bars quieter.",
        "Filled bars are your calmer months together, grey bars ordinary and "
        "empty bars more strained.",
    )
    return graphic


# --- WHEN: calmer and more strained periods ----------------------------------

def runs_text(runs: list[dict]) -> str:
    """Takes runs of months. Gives the first few as one phrase."""
    texts = []
    for run in runs[:MOST_RUNS]:
        texts.append(run_dates(run))
    text = join_words(texts)
    more = len(runs) - MOST_RUNS
    if more == 1:
        text += ", and one shorter or later one"
    elif more > 1:
        text += f", and {more} shorter or later ones"
    return text


def months_text(number: int) -> str:
    """Takes a count of months. Gives "1 month" or "5 months"."""
    if number == 1:
        return "1 month"
    return f"{number} months"


def window_names_text(window: dict) -> str:
    """Takes a window with the antardashas of both people. Names them.

    Gives "Venus for you, Mars for your partner". A side whose 120-year
    cycle is complete has no antardasha left, and gets "none left".
    """
    yours = "none left"
    if window["you"]:
        yours = names_text(window["you"])
    partners = "none left"
    if window["partner"]:
        partners = names_text(window["partner"])
    return f"{yours} for you, {partners} for your partner"


def lower_text(lower: dict) -> str:
    """Says whose chart has the lower score, and in how many months."""
    total = lower["you"] + lower["partner"] + lower["equal"]
    for side, words in (("you", "Your chart"),
                        ("partner", "Your partner's chart")):
        if lower[side] == total:
            return f"{words} has the lower score in all {total} months."
    parts = []
    for side, words in (("you", "yours"), ("partner", "your partner's")):
        if lower[side]:
            months = "month" if lower[side] == 1 else "months"
            parts.append(f"{words} in {lower[side]} {months}")
    if lower["equal"]:
        months = "month" if lower["equal"] == 1 else "months"
        parts.append(f"both are equal in {lower['equal']} {months}")
    return f"The lower score is {join_words(parts)}."


def hot_months(facts: dict) -> list[Month]:
    """Gives the months in which Mars passes through either Moon sign."""
    months = []
    for month, is_hot in zip(facts["timing"].months, facts["months"]["hot"]):
        if is_hot:
            months.append(month.month)
    return months


def month_spans_text(months: list[Month]) -> str:
    """Takes months in date order. Joins months in a row into spans:
    "March and April 2027, November 2027 and July to September 2029".
    """
    spans = []
    for month in months:
        if spans and month - spans[-1][1] == 1:
            spans[-1][1] = month
        else:
            spans.append([month, month])
    return join_words([span_text(first, last) for first, last in spans])


def mars_months_text(facts: dict) -> str:
    """Gives the Mars months as words, or "" if there are none."""
    return month_spans_text(hot_months(facts))


def calm_inside_text(facts: dict) -> str:
    """Says how the calmest stretch was chosen and which of its months are
    calmer, which means calm in both charts.

    A joined month keeps the lower score of the two, so a calmer joined
    month is calm in both charts. The stretch begins and ends on a calmer
    month and holds no more strained one (couple_windows).
    """
    best = calmest(facts)["stretch"]
    calm = []
    for month in facts["timing"].months[best.first:best.first + best.length]:
        if band_at(facts, month.month) == "stronger":
            calm.append(month.month)
    if not calm:
        return (
            f"Your calmest stretch, {window_dates(best)}, is the best "
            "block of your even months; no single month in it stands out."
        )
    opening = (
        f"Your calmest stretch, {window_dates(best)}, begins and ends on a "
        "calmer month and holds no more strained one"
    )
    if len(calm) == best.length:
        return f"{opening}: every month in it is calm in both charts."
    verb = "is" if len(calm) == 1 else "are"
    return (
        f"{opening}. Inside it, {month_spans_text(calm)} {verb} calm in both "
        "charts, and the rest are ordinary."
    )


# Each named window as it is called inside a sentence.
ROLE_PHRASES = {
    "strongest": "the calmest stretch", "another": "the other calm stretch",
    "quiet": "the most strained stretch",
}


def partner_window_line(role: dict) -> str:
    """Takes a named window. Names the partner's antardashas in it, in one
    sentence.
    """
    stretch = role["stretch"]
    opening = (
        f"In {ROLE_PHRASES[role['role']]}, {from_to(stretch.start, stretch.end)}"
    )
    if not role["partner"]:
        return (
            f"{opening}, your partner's 120-year cycle of dashas is complete, "
            "so no antardasha runs for them."
        )
    periods = []
    for lord in role["partner"]:
        periods.append(f"{with_the(lord)}")
    return (
        f"{opening}, your partner is in the antardasha of "
        f"{' and then '.join(periods)}."
    )


def calm_storm_section(facts: dict) -> dict:
    """Names the calmer and more strained stretches of the three years,
    the partner's periods in each window and the months of Mars on a Moon.
    No joined score is printed: the months are compared with each other.
    """
    calm = facts["calm_runs"]
    storm = facts["storm_runs"]
    lower = facts["lower"]
    hot = hot_months(facts)
    good = sum(run["length"] for run in calm)
    careful = sum(run["length"] for run in storm)
    paragraphs = [
        "This is the dated part of the answer. The rule is given at the top "
        "of this chapter: each month keeps the lower score of your two "
        "charts, and Mars in either Moon sign takes a point away. The months "
        "are then compared with each other, not with 10.",
    ]
    if is_even(facts["timing"]):
        paragraphs.append(
            "Your joined months are even: all of them lie within one point of "
            "each other. So no stretch is clearly calmer or more strained, "
            "and steady habits count for more than dates."
        )
    else:
        if calm:
            paragraphs.append(
                "Calmer stretches, in the top third of your joined months: "
                f"{runs_text(calm)}."
            )
        if storm:
            paragraphs.append(
                "More strained stretches, in the bottom third, with more "
                f"friction than usual: {runs_text(storm)}."
            )
    paragraphs.append(calm_inside_text(facts))
    for role in facts["roles"]:
        paragraphs.append(partner_window_line(role))
    paragraphs.append(
        f"{lower_text(lower)} The calm of a home tends to follow the more "
        "strained of two people, which is why the lower score counts."
    )
    if hot:
        paragraphs.append(
            f"Mars passes through one of your Moon signs in {len(hot)} of "
            f"these {MONTHS} months: {mars_months_text(facts)}. Each of them "
            "loses a point, because quick words come more easily then."
        )
    else:
        paragraphs.append(
            f"Mars passes through neither Moon sign in these {MONTHS} months, "
            "so no month loses a point for it."
        )
    rows = []
    for run, kind in sorted(
        [(run, "calmer") for run in calm]
        + [(run, "more strained") for run in storm],
        key=lambda pair: pair[0]["place"],
    ):
        rows.append([run_dates(run), kind, months_text(run["length"])])
    when = []
    for run in calm[:MOST_RUNS]:
        when.append(f"Calmer: {run_dates(run)}.")
    for run in storm[:MOST_RUNS]:
        when.append(f"More strained: {run_dates(run)}.")
    if hot:
        when.append(f"Mars on a Moon sign: {mars_months_text(facts)}.")
    table = None
    if rows:
        table = {"head": ["Months", "Kind", "Length"], "rows": rows}
    found = [
        f"Calmer joined months: {good} of {MONTHS} months. More strained: "
        f"{careful}.",
    ]
    return section(
        "calm-storm", "Calmer and more strained months for the two of you",
        paragraphs, table=table, rewrite=False, found=found, when=when,
        helps=[
            "Mark the Mars months in a shared calendar, and keep teasing "
            "light while they last.",
        ],
        facts=[
            f"Lower score: you in {months_text(lower['you'])}, your partner "
            f"in {lower['partner']}",
            "Joined score: the lower of the two charts, 1 point less with "
            "Mars in a Moon sign (a modern method)",
        ],
    )


CLOCK_LEVELS = {
    "same": "One planet runs both periods, so you are going through the same "
            "season at the same time.",
    "shared": "Rahu and Ketu act for the lord of their sign, and read that "
              "way both periods come from one planet. So you tend to go "
              "through a similar season at the same time.",
    "good": "The two periods get along, so shared plans may move more easily "
            "now.",
    # Said instead of "good" while the joined months are more strained, so
    # that the book does not promise ease in a strained month.
    "good-strained": "The two periods get along, which helps once this "
                     "strained stretch passes; for now keep plans small.",
    "neutral": "The two periods are neutral to each other, neither helping "
               "nor blocking the other.",
    "mixed": "The two periods pull in somewhat different directions, which "
             "may explain some of the distance you feel at present.",
    "opposed": "The two periods pull in different directions, which may "
               "explain some of the distance you feel at present.",
}


def clocks_section(facts: dict) -> dict:
    """Writes about the dashas that run now in both charts."""
    you = facts["you"]["running"]
    partner = facts["partner"]["running"]
    if not you or not partner:
        return section(
            "clocks", "The periods both of you are in",
            ["The Vimshottari cycle covers 120 years, and for one of you it "
             "is complete. So the two clocks cannot be compared here."],
            rewrite=False,
        )
    own = you[1]["lord"]
    other = partner[1]["lord"]
    if own == other:
        themes = (
            f"Both of you are in an antardasha of {with_the(own)}, a period "
            f"of {CLOCK_TEXTS[own]}."
        )
        level = "same"
    else:
        themes = (
            f"Your antardasha is that of {with_the(own)}, a period of "
            f"{CLOCK_TEXTS[own]}. Your partner's is that of "
            f"{with_the(other)}, a period of {CLOCK_TEXTS[other]}."
        )
        level = lords_level(
            planet_for_condition(facts["you"]["chart"], own),
            planet_for_condition(facts["partner"]["chart"], other),
        )
        if level == "same":
            level = "shared"
    if level == "good" and right_now(facts) is not None:
        level = "good-strained"
    if you[0]["lord"] == partner[0]["lord"]:
        behind = (
            f"Behind them runs the mahadasha of {with_the(you[0]['lord'])} "
            "for both of you."
        )
    else:
        behind = (
            f"Behind them run the mahadashas of {with_the(you[0]['lord'])} "
            f"for you and {with_the(partner[0]['lord'])} for your partner."
        )
    rows = []
    for own_row, other_row in zip(you, partner):
        rows.append([
            own_row["name"], f"{own_row['lord']} to {own_row['end']}",
            f"{other_row['lord']} to {other_row['end']}",
        ])
    return section(
        "clocks", "The periods both of you are in",
        [
            "Each chart has its own clock of planetary periods, counted from "
            "its Moon star. The two clocks seldom show the same hour, and "
            "much of what a couple feels as distance is simply this.",
            themes,
            behind,
            CLOCK_LEVELS[level],
        ],
        table={"head": ["Period", "You", "Your partner"], "rows": rows},
        rewrite=False,
        found=[
            f"You: {with_the(own)} within {with_the(you[0]['lord'])}. Your "
            f"partner: {with_the(other)} within "
            f"{with_the(partner[0]['lord'])}.",
        ],
        when=[
            f"Your antardasha ends on {you[1]['end']}.",
            f"Your partner's antardasha ends on {partner[1]['end']}.",
        ],
        facts=[
            f"Your mahadasha of {with_the(you[0]['lord'])} ends on "
            f"{you[0]['end']}",
            f"Your partner's mahadasha of {with_the(partner[0]['lord'])} "
            f"ends on {partner[0]['end']}",
        ],
        helps=[
            "On the day a period changes for either of you, take an hour to "
            "talk about what the last one taught you.",
        ],
    )


# --- FITS BEST WITH ----------------------------------------------------------

def why_text(reasons: list[str]) -> str:
    """Takes the links of a planet. Gives them for a table cell."""
    if not reasons:
        return "no link"
    return join_words(reasons)


def fits_section(facts: dict) -> dict:
    """Says which things to do together suit both charts, with reasons."""
    rows = facts["activities"]
    top = rows[:4]
    table_rows = []
    for row in top:
        table_rows.append([
            ACTIVITIES[row["planet"]], why_text(row["own_why"]),
            why_text(row["other_why"]),
        ])
    first = top[0]
    best = calmest(facts)["stretch"]
    when = [
        "A calm stretch to start something new together: "
        f"{window_dates(best)}."
    ]
    also = role_named(facts, "another")
    if also is not None:
        when.append(
            f"Another calm time for it: {window_dates(also['stretch'])}."
        )
    if first["both"]:
        lead = (
            f"{start_with_the(first['planet'])} speaks for both of you most "
            f"clearly, so these tend to suit you as a pair: "
            f"{ACTIVITIES[first['planet']]}."
        )
    else:
        lead = (
            "No planet speaks for play in both charts at once. So the list "
            "takes turns: what suits one of you first, then the other."
        )
    return section(
        "fits", "Things to do together that suit both charts",
        [
            "Things to do together are read from the 5th house of play, the "
            "lord of the Moon sign and the lord of the sign of Venus, in both "
            "charts. A planet that speaks in both charts comes first.",
            lead,
        ],
        table={"head": ["Together", "In your chart",
                        "In your partner's chart"], "rows": table_rows},
        rewrite=False,
        found=[
            f"{start_with_the(first['planet'])}: {first['you']} from your "
            f"chart, {first['partner']} from your partner's, by the points "
            "below.",
        ],
        when=when,
        helps=[
            "Try one line of the table this month, and give it three tries "
            "before you judge it.",
        ],
        facts=["Points in each chart: 3 for the lord of the 5th house, 2 for "
               "a planet in it, 1 for the lord of the Moon sign, 1 for the "
               "lord of the sign of Venus"],
    )


LEAD_WORDS = {"you": "you", "partner": "your partner", "both": "either"}


def strongest_names(points: dict[str, int]) -> str:
    """Takes a strength table. Gives the planet with the most points, or all
    that share them.
    """
    most = max(points.values())
    return join_words([
        with_the(name) for name in points if points[name] == most
    ])


def strongest_text(you: dict[str, int], partner: dict[str, int]) -> str:
    """Takes both strength tables. Names the strongest planet of each."""
    own = strongest_names(you)
    other = strongest_names(partner)
    if own == other:
        verb = "are the strongest planets" if " and " in own else (
            "is the strongest planet"
        )
        return f"{own[0].upper()}{own[1:]} {verb} in both tables."
    return (
        f"Strongest in your table: {own}. Strongest in your partner's: "
        f"{other}."
    )


def fits_home_section(facts: dict) -> dict:
    """Says which jobs at home each of you may enjoy leading, by the
    strength of the planet behind the job. No count is given, and the
    section ends with an even split: a chart is no reason to load the work
    on one person.
    """
    rows = []
    for row in facts["tasks"]:
        rows.append([
            HOME_TASKS[row["planet"]], row["planet"], LEAD_WORDS[row["lead"]],
        ])
    paragraphs = [
        "Who does what at home is one of the most common sources of "
        "friction for any couple. Each job here belongs to a planet, and the "
        "one of you whose planet is stronger in the strength table may enjoy "
        "leading it. This is a suggestion for what each of you might like, "
        "not a rule about who has to do what.",
        "Read the table together and swap freely. Whatever the table says, "
        "split the work so that each of you leads about half.",
    ]
    return section(
        "fits-home", "Which jobs each of you may enjoy leading", paragraphs,
        table={"head": ["Work at home", "Planet", "May enjoy leading"],
               "rows": rows},
        rewrite=False,
        found=[strongest_text(
            facts["you"]["strengths"], facts["partner"]["strengths"]
        )],
        helps=[
            "Share the tasks out again every few months. A list that was fair "
            "in one season may not be fair in the next.",
        ],
        facts=["Strength table: sign, house, direction, D9 and closeness to "
               "the Sun, as in the free kundli"],
    )


def fits_peace_section(facts: dict) -> dict:
    """Says which ways of making peace suit the two Moons."""
    own = element_of(facts["you"]["moon"].sign)
    other = element_of(facts["partner"]["moon"].sign)
    cards = []
    if own == other:
        cards.append(card(
            "When either of you is upset", [PEACE[own]], tag=own,
            look="good",
        ))
    else:
        cards.append(card(
            "When you are upset", [PEACE[own]], tag=own, look="good",
        ))
        cards.append(card(
            "When your partner is upset", [PEACE[other]], tag=other,
            look="good",
        ))
    pair = element_pair(own, other)
    if pair in ("same", "easy"):
        after = (
            "Your two ways of making peace are close, so one shared habit "
            "after a quarrel may work for both of you."
        )
    else:
        after = (
            "Your two ways of making peace differ. Take them in turns: first "
            "what calms the one who is more upset, then what calms the other."
        )
    cards.append(card("After a quarrel", [after], tag=pair, look="steady"))
    return section(
        "fits-peace", "Ways of making peace that fit you",
        [
            "Making peace works best in the way that calms the person who is "
            "hurt, not the person who says sorry. Here that way is read from "
            "the element of each Moon.",
        ],
        rewrite=False, cards=cards,
        found=[
            f"Moon elements: {own} for you, {other} for your partner.",
        ],
        facts=["Element of the Moon sign, Brihat Parashara Hora Shastra "
               "chapter 4; the reading is a modern method"],
        helps=[
            "Keep a short list of what helps each of you after a quarrel, "
            "written on a calm day.",
        ],
    )


# --- How we worked this out --------------------------------------------------

METHOD_TEXT = [
    "Both charts use the sidereal zodiac with Lahiri ayanamsha, calculated "
    "with Swiss Ephemeris. Houses are whole signs from the lagna.",
    "Temper and mind come from two of the eight old kootas. Gana, the "
    "temper of the Moon star, follows Muhurta Chintamani 6.29-30, and Graha "
    "Maitri, how the lords of the two Moon signs see each other, follows "
    "6.27-28. Their points are those of Daivajna Manohara, as quoted in the "
    "commentary Piyushadhara. The distance of the two Moon signs, Bhakoot, "
    "follows 6.31, and the old rules that set it aside follow 6.32-33.",
    "This book does not add up the 36 points and uses no total as a "
    "verdict. The full count is the subject of the Kundli Matching Report.",
    "Element and pace of a sign, fire, earth, air and water, and movable, "
    "fixed and dual, are from Brihat Parashara Hora Shastra chapter 4. "
    "Reading them for the Moon, Venus and Mercury of a couple is a modern "
    "method.",
    "Mars in the 1st, 4th or 7th house, and firm planets in the 2nd or 4th "
    "house, follow the house readings of Phaladeepika chapter 8, in the calm "
    "words of our shared tables.",
    "One chart's Mars, Saturn, Jupiter or Venus on the other chart's Moon, "
    "the two 7th lords, the two 5th lords and the two running antardashas "
    "compared by natural friendship are modern ways of laying two charts "
    "over each other.",
    "Every point that shows up gets a weight from 0 to 8. The three heaviest "
    "frictions are the likeliest friction points; of equal ones, the order "
    "of the next table decides. The weights are our own choice and are "
    "listed there.",
    "For the dates, each chart gets a score from 0 to 10 for each month, "
    "from the houses of living together (BPHS 11.3-8), the dasha planets "
    "(BPHS chapter 47) and Jupiter and Saturn counted from the Moon "
    "(Phaladeepika 26.2 and 26.22-23). The two scores are joined by taking "
    "the lower one, and Mars in either Moon sign takes 1 point away. Both "
    "steps are modern methods.",
]

WEIGHT_RULES = {
    "temper": "6 minus the Gana points, times 4/3",
    "minds": "5 minus the Graha Maitri points, times 1.6",
    "distance": "7 for 6/8, 5 for 2/12, 4 for 5/9; half if set aside",
    "pace": "5 movable and fixed, 3 fixed and dual, 2 movable and dual",
    "elements": "5 for far elements, 3 for mixed ones",
    "mars-home": "2.5 for each chart",
    "mars-moon": "4 for each direction",
    "saturn-moon": "3 for each direction",
    "sevenths": "4 if opposed, 2 if mixed",
    "speech": "1.5 for each planet, at most 4.5",
    "home": "1.5 for each planet, at most 4.5",
    "mercury": "3 for far elements, 2 for mixed ones",
    "steps": "3 if the lords are opposed or mixed",
    "venus": "3 for far elements, 2 for mixed ones",
}
AGREEMENT_RULES = {
    "temper": "6 for the same gana, 3 for 5 points",
    "minds": "6 for 5 points, 4 for 4 points",
    "distance": "5 for 1/1 or 7/7, 4 for 3/11 or 4/10",
    "elements": "4 for the same element, 3 for close ones",
    "jupiter-moon": "3 for each direction",
    "venus-moon": "3 for each direction",
    "sevenths": "4 for one lord, 3 if they get along",
    "venus": "3 for the same element, 2 for close ones",
    "mercury": "3 for the same element, 2 for close ones",
    "moons-placed": "1.5 for each Moon in a kendra or trikona",
    "steps": "3 for one lord, 2 if they get along",
}


def method_section(facts: dict) -> dict:
    """Explains the rules, their sources and the side of the old tables."""
    side = facts["side"]
    return section(
        "method", "How this book was calculated",
        [
            *METHOD_TEXT,
            "The old tables count from a groom's side and a bride's side. You "
            f"asked for the {side}'s side to be yours. This only decides from "
            "which side the tables are read, and here only the points of Gana "
            "depend on it. It says nothing about either of you.",
        ],
        rewrite=False,
    )


def points_table_section(facts: dict) -> dict:
    """Lists every rule of friction and agreement with its weight."""
    found_rub = {}
    for point in facts["frictions"]:
        found_rub[point["id"]] = point["weight"]
    found_fit = {}
    for point in facts["agreements"]:
        found_fit[point["id"]] = point["weight"]
    rows = []
    for point_id, words in FRICTION.items():
        weight = "no"
        if point_id in found_rub:
            weight = f"{found_rub[point_id]:g}"
        rows.append([words.short, "friction", WEIGHT_RULES[point_id], weight])
    for point_id, words in AGREEMENT.items():
        weight = "no"
        if point_id in found_fit:
            weight = f"{found_fit[point_id]:g}"
        rows.append([words.short, "agreement", AGREEMENT_RULES[point_id],
                     weight])
    return section(
        "points", "Every rule, with its weight",
        [
            "This table lists all the points this book checks, the way each "
            "one is weighed, and its weight in your two charts. \"No\" means "
            "the point does not show up for you.",
        ],
        table={"head": ["Point", "Kind", "How it is weighed", "Yours"],
               "rows": rows},
        rewrite=False,
    )


def limits_section() -> dict:
    """Says what the book cannot do."""
    return section(
        "limits", "What this book cannot tell you",
        [
            "Astrology is a tradition, and there is no scientific proof for "
            "it. A chart shows tendencies. It cannot know how two people "
            "treat each other, and it cannot decide whether a bond is right.",
            "A birth time that is wrong by an hour can move the lagna and "
            "with it the houses. The Moon sign and the star are more patient, "
            "so the parts on temper and mind are the firmest.",
            "Old printed tables differ slightly on a few temper pairs. We "
            "follow Muhurta Chintamani with the points of Daivajna Manohara.",
            "Nothing about your partner's chart is sent to an AI service. The "
            "sections about your partner always keep the standard wording.",
        ],
        rewrite=False,
    )


# --- Drawings ----------------------------------------------------------------

def with_legend(graphic: dict, entries: list[tuple[str, str]]) -> dict:
    """Takes a finished drawing and (look, label) pairs. Gives the drawing
    with a legend, which the website and the PDF draw under the note.
    """
    legend = []
    for look, label in entries:
        if look not in FILLS + LINES:
            raise ValueError(f"Unknown legend look: {look}")
        legend.append({"look": look, "label": label})
    graphic["legend"] = legend
    return graphic


def planet_key(scene: Scene, y: float, names: tuple[str, ...]) -> None:
    """Draws each planet's picture with its name in one row, so that the
    pictures of a drawing can be read without knowing the signs.
    """
    slot = 320 / max(len(names), 4)
    for place, name in enumerate(names):
        left = 4 + place * slot
        scene.planet(name, left + 9, y - 5, 18, "pop", place)
        scene.words(left + 22, y, name, look="muted", side="start")


def fit_rub_drawing(facts: dict) -> dict:
    """Draws the strongest points of agreement and friction, side by side."""
    fit = facts["agreements"][:AGREEMENTS_SHOWN]
    rub = facts["frictions"][:FRICTIONS_SHOWN]
    rows = max(len(fit), len(rub), 1)
    scene = Scene(40 + rows * 50)
    scene.words(80, 18, "Where you fit", 14, bold=True)
    scene.words(240, 18, "Where you rub", 14, bold=True)
    scene.line(160, 28, 160, 32 + rows * 50, "line-soft", 1)
    texts = []
    for number, point in enumerate(fit):
        top = 34 + number * 50
        scene.words(152, top + 13, point["short"], side="end")
        length = max(140 * min(point["weight"] / MOST_WEIGHT, 1), 4)
        scene.box(152 - length, top + 20, length, 12, "marigold", 6, "fade",
                  number)
        texts.append(f"fit: {point['short']} {point['weight']:g}")
    for number, point in enumerate(rub):
        top = 34 + number * 50
        scene.words(168, top + 13, point["short"], side="start")
        length = max(140 * min(point["weight"] / MOST_WEIGHT, 1), 4)
        scene.box(168, top + 20, length, 12, "ink", 6, "stretch", number)
        texts.append(f"rub: {point['short']} {point['weight']:g}")
    if not fit:
        scene.words(80, 60, "none found", look="muted")
    if not rub:
        scene.words(240, 60, "none found", look="muted")
    return scene.finish(
        "answer", "Fit and friction at a glance",
        f"The longer a bar, the heavier the point, up to {MOST_WEIGHT}.",
        f"{', '.join(texts) or 'No points found'}.",
    )


def love_styles_drawing(facts: dict) -> dict:
    """Draws the signs of Venus, the Moon and the 5th house of both."""
    you = facts["you"]
    partner = facts["partner"]
    scene = Scene(262)
    scene.words(172, 18, "You", 14, bold=True)
    scene.words(270, 18, "Your partner", 14, bold=True)
    lines = (
        ("Venus", you["signs"]["Venus"], partner["signs"]["Venus"]),
        ("Moon", you["moon"].sign, partner["moon"].sign),
        ("5th house", you["fifth"]["sign"], partner["fifth"]["sign"]),
    )
    texts = []
    for number, (name, own, other) in enumerate(lines):
        top = 30 + number * 76
        if name in ("Venus", "Moon"):
            scene.planet(name, 26, top + 33, 30, "pop", number)
            scene.words(48, top + 38, name, 14, bold=True, side="start")
        else:
            scene.words(10, top + 38, name, 14, bold=True, side="start")
        for place, (sign, look) in enumerate(
            ((own, "line-red"), (other, "line-marigold"))
        ):
            x = 172 + place * 98
            scene.box(x - 44, top, 88, 68, "paper", 8)
            scene.sign(sign, x, top + 26, 28, look, "fade", number * 2 + place)
            scene.words(x, top + 60, element_of(sign), look="muted")
        texts.append(
            f"{name}: you {SIGNS[own]} ({element_of(own)}), your partner "
            f"{SIGNS[other]} ({element_of(other)})"
        )
    return scene.finish(
        "love-side", "Three signs of love, for each of you",
        "The sign and its element for Venus, the Moon and the 5th house.",
        f"{'. '.join(texts)}.",
    )


def rub_drawing(facts: dict) -> dict:
    """Draws every friction point that shows up, as a bar."""
    rows = []
    for number, point in enumerate(facts["frictions"]):
        look = "field"
        if number < FRICTIONS_SHOWN:
            look = "marigold"
        rows.append({
            "name": point["short"], "value": point["weight"],
            "text": f"{point['weight']:g} of {MOST_WEIGHT}", "look": look,
        })
    if not rows:
        rows.append({"name": "None found", "value": 0, "text": "0",
                     "look": "field"})
    graphic = bars_scene(
        "rub", "All friction points, by weight",
        "Yellow marks the three likeliest, which have sections of their own.",
        rows, MOST_WEIGHT,
    )
    return with_legend(graphic, [
        ("marigold", "The three likeliest"), ("field", "The others"),
    ])


WHEEL_TURNS = (0, -10, 10, -5, 5)


def free_spot(middle: tuple, sign: int, radii: tuple, size: int,
              taken: list) -> tuple:
    """Finds a place for a planet in its sign of the wheel.

    Tries each radius with small turns inside the sign, and takes the first
    place whose square does not touch a planet already drawn. The place is
    added to taken.
    """
    width = size * 0.84 + 2
    for radius in radii:
        for turn in WHEEL_TURNS:
            angle = sign * 30 + 15 + turn
            spot = point_at(middle[0], middle[1], radius, angle)
            free = True
            for other in taken:
                if (abs(spot[0] - other[0]) < width
                        and abs(spot[1] - other[1]) < width):
                    free = False
            if free:
                taken.append(spot)
                return spot
    spot = point_at(middle[0], middle[1], radii[0], sign * 30 + 15)
    taken.append(spot)
    return spot


def wheel_drawing(facts: dict) -> dict:
    """Draws both charts' Moon, Venus, Mars and Mercury on one zodiac."""
    you = facts["you"]["signs"]
    partner = facts["partner"]["signs"]
    scene = Scene(394)
    x, y = 160, 170
    for number in range(12):
        look = "pale" if number % 2 else "field"
        start = number * 30
        scene.ring(x, y, 84, 116, start + 0.6, start + 29.4, look, "fade",
                   number)
        point = point_at(x, y, 100, start + 15)
        scene.sign(number, point[0], point[1], 20, "line-ink", "fade", number)
    scene.circle(x, y, 84, "line-ink", 1, "trace")
    texts = []
    taken = []
    for place, name in enumerate(READ_PLANETS):
        sign = you[name]
        spot = free_spot((x, y), sign, (70, 48, 26, 0), 18, taken)
        scene.planet(name, spot[0], spot[1], 18, "pop", place)
        texts.append(f"your {name} in {SIGNS[sign]}")
    taken = []
    for place, name in enumerate(READ_PLANETS):
        sign = partner[name]
        spot = free_spot((x, y), sign, (134, 152), 18, taken)
        scene.planet(name, spot[0], spot[1], 18, "pop", place + 4)
        texts.append(f"your partner's {name} in {SIGNS[sign]}")
    planet_key(scene, 350, READ_PLANETS)
    scene.words(10, 370, "Inside the ring: your planets.", look="muted",
                side="start")
    scene.words(10, 388, "Outside: your partner's.", look="muted",
                side="start")
    return scene.finish(
        "mars-venus", "Two charts on one zodiac",
        "The Moon, Venus, Mars and Mercury of both of you. Aries is at the "
        "top, and the signs run clockwise.",
        f"{', '.join(texts)}.",
    )


def talk_drawing(facts: dict) -> dict:
    """Draws the elements of Mercury and the Moon for both of you."""
    you = facts["you"]["signs"]
    partner = facts["partner"]["signs"]
    scene = Scene(236)
    places = {"fire": (10, 8), "earth": (164, 8), "air": (10, 112),
              "water": (164, 112)}
    items = {}
    for element in places:
        items[element] = []
    for planet in ("Mercury", "Moon"):
        items[element_of(you[planet])].append((planet, "red"))
        items[element_of(partner[planet])].append((planet, "marigold"))
    texts = []
    for number, (element, (left, top)) in enumerate(places.items()):
        look = "field" if items[element] else "paper"
        scene.box(left, top, 146, 96, look, 8, "fade", number)
        scene.words(left + 73, top + 22, element, 15, bold=True)
        count = len(items[element])
        for place, (planet, colour) in enumerate(items[element]):
            spot_x = left + 73 + (place - (count - 1) / 2) * 32
            scene.planet(planet, spot_x, top + 52, 24, "pop", number + place)
            scene.circle(spot_x, top + 78, 5, colour, 1, "pop",
                         number + place)
            whose = "your" if colour == "red" else "your partner's"
            texts.append(f"{whose} {planet} in {element}")
    planet_key(scene, 230, ("Mercury", "Moon"))
    graphic = scene.finish(
        "talk-together", "How you speak, how you feel",
        "Mercury and the Moon of both of you, in the four elements. A dot "
        "under a planet says whose it is: red for you, yellow for your "
        "partner.",
        f"{', '.join(texts)}.",
    )
    return with_legend(graphic, [("red", "You"), ("marigold", "Your partner")])


WEATHER_LOOKS = {"stronger": "ink", "ordinary": "field", "quieter": "open"}


def weather_drawing(facts: dict) -> dict:
    """Draws the 36 months for you, your partner and both together.

    Each row is coloured by its own bands: calmer, ordinary or more
    strained compared with the other months of that row.
    """
    months = facts["months"]
    timing = facts["timing"]
    rows = (
        ("You", own_bands(months["own"])),
        ("Your partner", own_bands(months["other"])),
        ("Both together", facts["bands"]),
    )
    wide = 300 / MONTHS
    scene = Scene(206)
    for number, (name, band_list) in enumerate(rows):
        top = 8 + number * 56
        scene.words(10, top + 13, name, 14, bold=True, side="start")
        for place, band in enumerate(band_list):
            scene.box(10 + place * wide + 0.4, top + 20, wide - 0.8, 24,
                      WEATHER_LOOKS[band], 2, "fade", place * 10 // MONTHS)
    hot_top = 8 + 2 * 56 + 50
    for place, is_hot in enumerate(months["hot"]):
        if is_hot:
            scene.circle(10 + place * wide + wide / 2, hot_top, 3, "red", 1,
                         "pop", place * 10 // MONTHS)
    for place, month in enumerate(timing.months):
        if month.month.month != 1:
            continue
        x = 10 + place * wide
        scene.line(x, 176, x, 184, "line-ink", 1)
        if MONTHS - place >= 6:
            scene.words(x + 2, 198, str(month.month.year), look="muted",
                        side="start")
    good = facts["bands"].count("stronger")
    careful = facts["bands"].count("quieter")
    role = strained(facts)
    strained_part = ""
    if role is not None:
        strained_part = (
            f", {role['name'].lower()} {window_dates(role['stretch'])}"
        )
    graphic = scene.finish(
        "calm-storm", "Three years of weather between you",
        f"Each square is one month from {timing.months[0].month} to "
        f"{timing.months[-1].month}, compared with the other months of its "
        "row. The lowest row keeps the lower score of the two.",
        f"Together {good} calmer and {careful} more strained months. Calmest "
        f"stretch {window_dates(calmest(facts)['stretch'])}{strained_part}.",
    )
    return with_legend(graphic, [
        ("ink", "Calmer months"), ("field", "Ordinary months"),
        ("open", "More strained months"), ("red", "Mars on a Moon sign"),
    ])


def fits_drawing(facts: dict) -> dict:
    """Draws the planets as things to do together, by their points."""
    rows = []
    most = max(max(row["total"] for row in facts["activities"]), 1)
    for number, row in enumerate(facts["activities"]):
        look = "field"
        if row["both"]:
            look = "ink"
        if number == 0 and row["both"]:
            look = "marigold"
        rows.append({
            "name": row["planet"], "value": row["total"],
            "text": f"{row['you']} + {row['partner']}", "look": look,
            "planet": row["planet"],
        })
    graphic = bars_scene(
        "fits", "Which planets speak for fun together",
        "Your points plus your partner's. Filled bars speak in both charts, "
        "and yellow is the first of them.", rows, most,
    )
    return with_legend(graphic, [
        ("marigold", "First in both charts"), ("ink", "Speaks in both charts"),
        ("field", "Speaks in one chart"),
    ])


STRENGTH_LOW = -8  # the lowest total of the strength table
STRENGTH_HIGH = 14  # and the highest
LANE = 104  # the width of each person's lane in the drawing
LANES = (("you", 92, "red"), ("partner", 208, "marigold"))
LEAD_ALT = {"you": "stronger for you", "partner": "stronger for your partner",
            "both": "even"}


def home_drawing(facts: dict) -> dict:
    """Draws the strength of each planet in both charts as bars from zero:
    to the right for points above zero, to the left for points below.
    """
    tasks = facts["tasks"]
    scene = Scene(30 + len(tasks) * 36 + 6)
    scale = LANE / (STRENGTH_HIGH - STRENGTH_LOW)
    scene.words(92 + LANE / 2, 16, "You", 14, bold=True)
    scene.words(208 + LANE / 2, 16, "Your partner", 14, bold=True)
    bottom = 26 + len(tasks) * 36
    for _, left, _ in LANES:
        zero = left - STRENGTH_LOW * scale
        scene.line(zero, 24, zero, bottom, "line-soft", 1)
    texts = []
    for number, row in enumerate(tasks):
        top = 26 + number * 36
        scene.planet(row["planet"], 16, top + 14, 22, "pop", number)
        scene.words(32, top + 19, row["planet"], look="muted", side="start")
        for key, left, look in LANES:
            value = max(min(row[key], STRENGTH_HIGH), STRENGTH_LOW)
            zero = left - STRENGTH_LOW * scale
            length = max(abs(value) * scale, 2)
            start = zero if value >= 0 else zero - length
            scene.box(start, top + 8, length, 12, look, 6, "stretch", number)
        texts.append(f"{row['planet']} {LEAD_ALT[row['lead']]}")
    graphic = scene.finish(
        "fits-home", "Whose planet is stronger",
        "Each bar starts at the thin line, the zero of the strength table: "
        "to the right means stronger, to the left quieter. The one whose bar "
        "reaches further right may enjoy leading that planet's work.",
        f"{', '.join(texts)}.",
    )
    return with_legend(graphic, [("red", "You"), ("marigold", "Your partner")])


# --- The shared chapters, fitted to a couple ---------------------------------

# Words that turn a borrowed reading towards career or trade. In a book about
# a couple such a sentence is left out, with any sentence that leans on it.
CAREER_WORDS = re.compile(
    r"\b(careers?|colleagues?|a deal|reputation|skill in competition|"
    r"work and competition|playing field|"
    r"time zones|working day|meetings|presentations|public role|"
    r"people in charge|late night orders|your work)\b",
    re.I,
)
# What a planet passing through a house tends to mean for life at home. The
# month cards use these instead of the general readings, which speak of work
# for the 6th, 10th and 11th houses. Our own wording, a modern method.
HOME_HOUSES = {
    1: "your own mood tends to set the tone at home",
    2: "family talk, meals and shared money come up",
    3: "everyday talk, messages and short trips together",
    4: "home, comfort and peace of mind",
    5: "affection, play and time for fun",
    6: "chores and small daily frictions; share the load",
    7: "the partnership itself is in focus",
    8: "private worries may come up; patience helps",
    9: "shared beliefs, elders and a trip together",
    10: "work may pull on shared evenings",
    11: "friends and shared hopes",
    12: "rest, quiet time and a little time apart",
}
# A date line about a planet or a moon in a house, as book.date_line writes
# it: "14 August, Mercury enters Leo, your 10th house: meetings, ...".
HOUSE_LINE = re.compile(r"^(?P<head>.*?, your (?P<house>\d+)(?:st|nd|rd|th) "
                        r"house): ")
TURNS = ("turns retrograde", "moves forward")
LEADING_DAY = re.compile(r"^(\d+) ")
# The houses of the shared chapter that keep a section of their own.
HOUSES_KEPT = ("houses", "house-7", "house-4")
FOR_YOU = re.compile(r" for you\.$")
# The shared year chapter speaks of "your score", which this book never
# prints; its months are joined for two charts and named in bands.
SCORE_CHANGES = "Your score changes when"
JOINED_CHANGES = (
    "Your joined months change when a dasha period of either of you, or "
    "Jupiter or Saturn, changes, so months in one period often share a band."
)


def without_career(text: str) -> str:
    """Takes a borrowed reading. Leaves out its sentences about career or
    trade (CAREER_WORDS), and a sentence that leans on a left-out one.
    """
    kept = []
    dropped = False
    for sentence in split_sentences(text):
        if CAREER_WORDS.search(sentence):
            dropped = True
            continue
        if dropped and LEANS_BACK.match(sentence):
            continue
        dropped = False
        kept.append(sentence)
    return " ".join(kept)


def career_free(texts: list[str]) -> list[str]:
    """Takes paragraphs or list items. Gives them without career sentences,
    leaving out any that become empty.
    """
    kept = []
    for text in texts:
        text = without_career(text)
        if text:
            kept.append(text)
    return kept


def lagna_paragraphs(item: dict, facts: dict) -> list[str]:
    """Takes the shared lagna section. Gives its paragraphs without the
    reading of the lagna lord's house, which speaks of where one works.
    One plain sentence names the lord and its house instead.
    """
    book = facts["book"]
    kept = []
    for text in item["paragraphs"]:
        if text.startswith("The lord of the lagna"):
            break
        kept.append(text)
    kept.append(
        f"Your lagna lord, {with_the(book['lagna_lord'])}, sits in your "
        f"{ordinal(book['lagna_lord_house'])} house. For a couple, this book "
        "reads the Moon and Venus more closely than the lagna."
    )
    return kept


def partner_planet_line(facts: dict, planet: str) -> str:
    """Takes a planet. Gives one fixed line about it in the partner's chart:
    sign, house and strength word, never the points.
    """
    partner = facts["partner"]
    level = condition(partner["chart"], planet)
    return (
        f"Your partner's {planet} is in "
        f"{sign_text(partner['signs'][planet])}, in their "
        f"{ordinal(partner['houses'][planet])} house, and "
        f"{CONDITION_WORDS[level]} in the strength table."
    )


def partner_house_line(facts: dict, house: int) -> str:
    """Takes a house. Gives one line about it in the partner's chart."""
    chart = facts["partner"]["chart"]
    lord = lord_of_house(chart, house)
    return (
        f"Your partner's {ordinal(house)} house is "
        f"{sign_text(sign_of_house(chart, house))}, and its lord, "
        f"{with_the(lord)}, sits in their "
        f"{ordinal(chart.planets[lord].house)} house."
    )


def house_line(line: str) -> str:
    """Takes a date line of a month card. Gives it with the home reading of
    its house (HOME_HOUSES), or as it is if it is not about a house or
    tells of a planet turning.
    """
    found = HOUSE_LINE.match(line)
    if found is None or any(words in found["head"] for words in TURNS):
        return line
    return f"{found['head']}: {HOME_HOUSES[int(found['house'])]}."


def day_order(line: str) -> int:
    """Takes a date line. Gives its day of the month, for sorting; a line
    without a day goes last.
    """
    found = LEADING_DAY.match(line)
    if found is None:
        return 99
    return int(found.group(1))


def fit_month_cards(item: dict) -> None:
    """Takes the section of month cards. Reads each date line for the home
    and puts the lines of both of you in the order of their days.
    """
    for one_card in item["cards"]:
        for named in one_card["lists"]:
            if named["name"] == "Dates that matter":
                lines = [house_line(line) for line in named["items"]]
                named["items"] = sorted(lines, key=day_order)
            else:
                named["items"] = career_free(named["items"])


def fit_shared(shared: dict, facts: dict) -> None:
    """Takes the shared chapters. Fits them to a couple: no career readings,
    a line about the partner in each planet section, only the 7th and 4th
    houses, month cards read for the home with their dates in order, and
    joined months that belong to "the two of you".
    """
    for item in shared["foundations"] + shared["planets"] + shared["houses"]:
        if item["id"] == "lagna":
            item["paragraphs"] = lagna_paragraphs(item, facts)
        item["paragraphs"] = career_free(item["paragraphs"])
        item["helps"] = career_free(item["helps"])
        planet = item["id"].removeprefix("planet-").capitalize()
        if item["id"].startswith("planet-") and planet in facts["partner"][
                "houses"]:
            item["found"].append(partner_planet_line(facts, planet))
        if item["id"] in ("house-7", "house-4"):
            house = int(item["id"].removeprefix("house-"))
            item["found"].append(partner_house_line(facts, house))
    shared["houses"] = [
        item for item in shared["houses"] if item["id"] in HOUSES_KEPT
    ]
    for item in shared["year"] + shared["when"]:
        paragraphs = []
        for text in item["paragraphs"]:
            if text.startswith(SCORE_CHANGES):
                text = JOINED_CHANGES
            paragraphs.append(FOR_YOU.sub(" for the two of you.", text))
        item["paragraphs"] = paragraphs
        if item["id"] == "year-months":
            fit_month_cards(item)


# --- The top of the report ---------------------------------------------------

def timing_point(facts: dict) -> str:
    """Gives the key point about the months from now: the strained run of
    today, or the next twelve months, or the most strained stretch when the
    calmest one is open or near.
    """
    now = right_now_point(facts)
    if now:
        return now
    today = facts["today"]
    best = calmest(facts)["stretch"]
    role = strained(facts)
    if role is not None and best.start - today <= SOON:
        return (
            "More friction than usual may come in the "
            f"{role['name'].lower()}, {window_dates(role['stretch'])}."
        )
    if is_even(facts["timing"]):
        return "Your joined months are even, so steady habits count most."
    for run in facts["calm_runs"]:
        if run["last"] - today < 0:
            continue
        if run["first"] - today >= YEAR_AHEAD:
            break
        verb = "is" if run["length"] == 1 else "are"
        return (
            f"In the coming year, {run_dates(run)} {verb} calmer for the two "
            "of you."
        )
    return (
        "No calmer month falls in the coming year; the calmest stretch opens "
        f"in {best.start}."
    )


def key_points(facts: dict) -> list[str]:
    """Gives the report in four to six short lines: the friction points,
    the common ground, the calmest stretch, the months from now and a new
    mahadasha of either of you, if one begins (maha_point).
    """
    rub = facts["frictions"][:FRICTIONS_SHOWN]
    fit = facts["agreements"]
    points = []
    if rub:
        first_ones = leaders(rub)
        points.append(
            f"Likeliest reason{'s' if len(first_ones) > 1 else ''} for "
            f"friction: {key_titles(first_ones)}."
        )
    else:
        points.append("None of the friction points we check shows up for you.")
    others = []
    for point in rub[len(leaders(rub)) if rub else 0:]:
        others.append(lower_first(point["short"]))
    if others:
        points.append(f"Also worth knowing: {join_words(others)}.")
    if fit:
        best = leaders(fit)[:AGREEMENTS_SHOWN]
        points.append(f"Your best common ground: {key_titles(best)}.")
    points.append(
        f"Your calmest stretch together: "
        f"{window_dates(calmest(facts)['stretch'])}."
    )
    points.append(timing_point(facts))
    line = maha_point(facts)
    if line and len(points) < 6:
        points.append(line)
    return points


def highlight_note(facts: dict) -> str:
    """Gives the line on the cover card: the calmest stretch, and the
    strained run of today next to it when there is one.
    """
    best = calmest(facts)["stretch"]
    note = f"Calmest stretch together: {window_dates(best)}"
    now = right_now(facts)
    if now is None:
        return note
    if now["in_stretch"]:
        return (
            f"{note}. Right now: the most strained stretch, until "
            f"{now['until']}"
        )
    return f"{note}. Right now: more strained months, until {now['until']}"


def focus_planets(facts: dict) -> list[dict]:
    """Gives the buyer's planets to mark in the birth chart."""
    candidates = [
        ("Venus", "shows how you give affection"),
        ("Moon", "sets your temper in the old tables"),
        ("Mercury", "shapes how you talk when it is tense"),
        (facts["you"]["seventh"]["lord"], "rules your 7th house"),
    ]
    for point in facts["frictions"][:FRICTIONS_SHOWN]:
        if point["id"] in ("mars-home", "mars-moon"):
            candidates.insert(2, ("Mars", "plays a part in a friction point"))
    return pick_focus(candidates)


def drawings_for(facts: dict) -> list[dict]:
    """Gives the report's own drawings, without the one at the top."""
    return [
        love_styles_drawing(facts), rub_drawing(facts), wheel_drawing(facts),
        talk_drawing(facts), weather_drawing(facts), fits_drawing(facts),
        home_drawing(facts),
    ]


# The parts of the shared chapters that print a joined score as a number.
AVERAGE_PART = re.compile(r"; average [^;]*? of 10\.$")
RANGE_LINE = "Your months run from"
SCORES_LINE = "Scores on our 0 to 10 scale"


def without_joined_scores(shared: dict) -> None:
    """Takes the shared chapters. Leaves out the joined scores they print.

    The lower of two charts runs low for almost every couple, so a joined
    score reads like a grade on the bond. The months are compared in words
    instead (HOW_CALM), and the drawings show the heights.
    """
    for item in shared["when"] + shared["year"]:
        found = []
        for line in item["found"]:
            if line.startswith(RANGE_LINE):
                continue
            found.append(AVERAGE_PART.sub(".", line))
        item["found"] = found
        item["facts"] = [
            line for line in item["facts"] if not line.startswith(SCORES_LINE)
        ]


def build_text(facts: dict) -> dict:
    """Takes the facts. Gives the top box, key points, drawings, sections."""
    shared, drawings = shared_chapters(facts["book"], HOW_CALM)
    without_joined_scores(shared)
    fit_shared(shared, facts)
    for place, graphic in enumerate(drawings):
        if graphic["after"] == "when":
            drawings[place] = timeline_drawing(facts)
    drawings += drawings_for(facts)
    frictions = []
    for number, point in enumerate(facts["frictions"][:FRICTIONS_SHOWN]):
        frictions.append(friction_section(facts, number + 1, point))
    # The shared windows section is replaced by this book's own, whose
    # windows never contradict the bands of their months.
    periods = shared["when"][1:]
    when = chapter(WHEN, [
        windows_section(facts), calm_storm_section(facts),
        clocks_section(facts), *periods,
    ])
    rub = facts["frictions"]
    big = "No clear friction point"
    if rub:
        big = rub[0]["title"]
    sections = [
        *chapter("Your answer", [answer_section(facts)]),
        *chapter("How each of you shows love", [
            love_you_section(facts), love_partner_section(facts),
            love_side_section(facts),
        ]),
        *chapter("Where you fit and where you rub", [
            agree_section(facts), rub_section(facts), *frictions,
            mars_venus_section(facts), sevenths_section(facts),
        ]),
        *chapter("How to talk when it is tense", [
            talk_you_section(facts), talk_partner_section(facts),
            talk_together_section(facts), talk_plan_section(facts),
        ]),
        *when,
        *chapter(FITS, [
            fits_section(facts), fits_home_section(facts),
            fits_peace_section(facts),
        ]),
        # The chapters on the buyer alone come after those on the couple.
        *shared["foundations"], *shared["planets"], *shared["houses"],
        *shared["year"], *shared["questions"],
        *couple_chapter("harmony", facts["remedies"]),
        *chapter("How we worked this out", [
            method_section(facts), points_table_section(facts),
            limits_section(),
        ]),
    ]
    return {
        "highlight": {
            "small": "Your likeliest friction point",
            "big": big,
            "note": highlight_note(facts),
        },
        "key_points": key_points(facts),
        "focus": focus_planets(facts),
        "graphic": fit_rub_drawing(facts),
        "more_graphics": drawings,
        "sections": sections,
    }


REPORT = ReportType(
    id="harmony",
    icon="talk",
    title="Couple Compatibility Report",
    subtitle="For couples already together: where you agree, where you "
             "clash, and how to talk",
    group="Love & Marriage",
    promise="Two charts side by side: where you fit, where you rub, and "
            "when it is calmer.",
    details="Two birth charts side by side: how each of you shows love, "
            "where you naturally agree, the three likeliest friction points "
            "with a way to talk each through, a talk plan in one place, and "
            "the calmer and more strained months of the next three years.",
    calculated="the points of friction and agreement with their weights, "
               "the Moon, Venus, Mars and Mercury of both charts, the 7th "
               "lords, the running dashas of both, and the joined score of "
               "each month",
    calculate=calculate,
    build_text=build_text,
    full_price=MAIN_PRICE,
    method_label="Two charts, read together",
    method_note="Temper and mind follow Muhurta Chintamani. Reading two "
                "charts over each other and joining their dates are modern "
                "methods.",
    charts=("d1", "partner-d1", "d9", "partner-d9"),
    needs="partner",
    pages=50,  # the median of 9 random charts; the sample has 48
    graphics=20,
    inside=(
        "The three likeliest friction points, each with a way to talk it "
        "through",
        "Where you naturally agree, and how each of you shows love",
        "How to talk when it is tense, read from Mercury and the Moon",
        "Calmer and more strained months for both of you, with dates",
        "Things to do, work at home and ways of making peace that fit you",
    ),
)
