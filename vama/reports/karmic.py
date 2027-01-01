"""Paid report: Rahu and Ketu, what comes easily and what is being learned.

What is classical (BPHS is Brihat Parashara Hora Shastra, PD is Phaladeepika):

1. Rahu and Ketu give the results of the planet that joins them and of the
   house they are in (BPHS 34.16), and can act like a yogakaraka (34.17).
2. The Atmakaraka is the planet with the most degrees in its sign, out of seven
   (BPHS 32.1-8), and the Karakamsha is its sign in D9 (33.1-18).
3. A node gives most at the end, in the middle or at the beginning of its
   dasha, by the third of the sign it is in (BPHS 47.3-4).

What is modern: Ketu as "what comes easily", Rahu as "what you are learning",
the return of the nodes to their birth place, the chain of sign lords, and the
comparison of both ends. The report says so on the card and in its last
chapter. The points of the months come from topic_timing.py.
"""

from datetime import datetime, timedelta

from .. import ephemeris, sky
from ..chart import Chart
from ..chart_rules import (
    LIFE_AREAS, are_related, condition, condition_text, lord_of_house,
    relation_words, strength_total,
)
from ..constants import SIGN_LORDS, SIGNS
from ..dasha import Period, pratyantardashas
from ..drawing import Scene, point_at
from ..kala_sarpa import SEVEN_PLANETS
from ..karakas import find_atmakaraka, find_karakamsha
from ..meanings.nakshatras import NAKSHATRA_MEANINGS
from ..planet_rules import count_houses, degrees_apart, join_words
from ..spouse_timing import NODES, ordinal
from ..topic_timing import Timing, topic_timing
from ..zodiac import format_degree
from .base import (
    SHORT_PRICE, ReportType, age_on, area, card, chapter, pick_focus, section,
    start_with_the, with_the,
)
from .book import (
    FITS, WHEN, antardasha_words, capital, names_text, shared_chapters,
    sign_name,
)
from .book_facts import book_facts, day_text, month_limits
from .remedies import reason, remedies_chapter
from .support import Again
from .timing_words import (
    OLDEST_AGE, band_of, close_span, low_support_line, nearest_is_the_top,
    next_year_line, span_is_wider, window_roles,
)
from .topics.karmic import (
    ATMAKARAKA, COMPANY_NOTES, EASY_PRACTICE, HOST_PEOPLE, HOST_SETTING,
    HOUSE_AXES, KARAKAMSHA, KETU_HOST, KETU_HOST_STRENGTH, KETU_STAR,
    KETU_WITH, PATTERN_STEPS, PERIOD_WORDS, RAHU_D9, RAHU_HOST,
    RAHU_HOST_STRENGTH, RAHU_STAR, RAHU_WITH, RETURN_QUESTIONS, SEASON_WORDS,
    SIGN_AXES, STAR_LEARN, STRONGEST_PART, WITH_KARAKAMSHA, make_topic,
)

# The mean node needs about 18.6 years for a full circle.
HALF_CIRCLE = timedelta(days=3399)
# How far from a guess the search for an exact day goes. Rahu passes through a
# little more than one sign in this time.
SEARCH_DAYS = 700
YEARS_AHEAD = 19  # so that a full and a half return always lie ahead
SEASONS = 6  # in these, Rahu and Ketu together pass through all twelve houses
# No dasha of the nodes that begins later than this is named: dates 50 years
# ahead help nobody and could read like a hint at the length of a life.
LOOK_YEARS = 25
# A mahadasha of Rahu or Ketu that runs now or begins this soon is a headline
# fact of the book.
SOON_YEARS = 3
LABEL_ROOM = 26  # units that an age of three digits needs in a drawing
YEAR_DAYS = 365.25
MAHA_YEARS = {"Rahu": 18, "Ketu": 7}
# What each node's mahadasha is read as in this book. Not as a bad time.
MAHA_READING = {
    "Rahu": "the time when the learning end of your axis comes forward",
    "Ketu": "the time when the easy end of your axis is sorted: what to keep "
            "and what to put down",
}
ONE_PAGE = "Your lesson on one page"
# How the months are scored and named, in this book's words (book.HOW_SCORED
# with the bands of topics/karmic.py NAMES).
HOW_ACTIVE = (
    "Each month gets a score from 0 to 10. Up to five points come from how "
    "closely the two running dasha planets are linked with your axis: the "
    "houses of Rahu and Ketu and their lords, Rahu and Ketu themselves and "
    "your Atmakaraka, with a little weight for the 9th, 5th or 1st house. Up "
    "to two points come from their strength, and Jupiter and Saturn in the "
    "sky add or take away the rest.",
    "The book then compares your months with each other: the top third of "
    "your own range counts as most active, the middle third as active and "
    "the bottom third as quiet, which is good for noticing the pattern. When "
    "all your months lie within one point of each other, they count as even. "
    "On the scale itself, six months that average 5.5 or more count as "
    "supportive.",
)
# The calm sentence for readers who have heard fearful talk about the nodes.
CALM_WORDS = (
    "You may have heard Rahu spoken of with fear. This report reads Rahu and "
    "Ketu as a direction of growth, not as punishment or bad years."
)

ANGLES = (1, 4, 7, 10)
TRINES = (1, 5, 9)


# --- Where the nodes pass --------------------------------------------------

def rahu_reaches(longitude: float, guess: datetime) -> datetime:
    """Takes a point of the zodiac and a rough date. Gives the exact moment.

    It is the moment when Rahu in the sky stands on that point. Our Rahu is the
    mean node. It only moves backwards, so it passes the point once.
    """
    middle_day = ephemeris.julian_day(sky.to_utc(guess))
    before = middle_day - SEARCH_DAYS
    after = middle_day + SEARCH_DAYS
    while after - before > sky.ONE_SECOND:
        middle = (before + after) / 2
        place = ephemeris.sidereal_longitude(middle, "Rahu")
        # How far Rahu has gone past the point, from -180 to 180 degrees.
        passed = (longitude - place + 180) % 360 - 180
        if passed < 0:
            before = middle
        else:
            after = middle
    return ephemeris.moment_from_julian_day(after)


def age_text(chart: Chart, moment: datetime) -> str:
    """Takes a moment. Gives the age then: "18 years and 7 months"."""
    born = chart.local_time
    local = moment.astimezone(born.tzinfo)
    months = (local.year - born.year) * 12 + local.month - born.month
    if local.day < born.day:
        months -= 1
    years = months // 12
    rest = months % 12
    year_word = "years"
    if years == 1:
        year_word = "year"
    if rest == 0:
        return f"{years} {year_word}"
    month_word = "months"
    if rest == 1:
        month_word = "month"
    if years == 0:
        return f"{rest} {month_word}"
    return f"{years} {year_word} and {rest} {month_word}"


def node_returns(chart: Chart, now: datetime) -> list[dict]:
    """Takes a chart. Gives all returns and half returns of the nodes.

    In a return, Rahu is back at its birth place. In a half return it stands on
    the birth place of Ketu. The list begins after the birth and ends 19 years
    from now. Each one has its exact day, and the season in which Rahu passes
    through that whole sign.
    """
    birth = chart.local_time
    rahu = chart.planets["Rahu"].point
    ketu = chart.planets["Ketu"].point
    last = now + timedelta(days=YEARS_AHEAD * 365.25)
    rows = []
    number = 1
    while birth + number * HALF_CIRCLE <= last:
        full = number % 2 == 0
        target = ketu
        if full:
            target = rahu
        moment = rahu_reaches(target.longitude, birth + number * HALF_CIRCLE)
        # Rahu moves backwards, so it enters a sign at its last degree.
        first_degree = target.sign_index * 30
        start = rahu_reaches((first_degree + 30) % 360, moment)
        end = rahu_reaches(first_degree, moment)
        rows.append({
            "number": number, "full": full, "moment": moment,
            "date": day_text(chart, moment), "age": age_text(chart, moment),
            "start": day_text(chart, start), "end": day_text(chart, end),
            "past": moment <= now, "season_now": start <= now < end,
            "years_old": (moment - birth) / timedelta(days=365.25),
        })
        number += 1
    return rows


def coming_return(rows: list[dict], full: bool) -> dict:
    """Takes the returns. Gives the next full or the next half one."""
    for row in rows:
        if row["full"] == full and not row["past"]:
            return row
    raise ValueError("The list of returns is too short")


def node_seasons(chart: Chart, now: datetime) -> list[dict]:
    """Takes a chart. Gives the next six sign pairs of the nodes in the sky."""
    lagna = chart.lagna.point.sign_index
    end = now + timedelta(days=11 * 365.25)
    rows = []
    for stay in sky.stays("Rahu", now, end)[:SEASONS]:
        meets = ""
        if stay.sign_index == chart.planets["Rahu"].point.sign_index:
            meets = "return"
        elif stay.sign_index == chart.planets["Ketu"].point.sign_index:
            meets = "half return"
        house = count_houses(lagna, stay.sign_index)
        rows.append({
            "sign": SIGNS[stay.sign_index], "house": house,
            "ketu_house": opposite(house), "meets": meets,
            "runs_now": stay.start <= now,
            "start": day_text(chart, stay.start),
            "end": day_text(chart, stay.end),
            "year": stay.start.astimezone(chart.local_time.tzinfo).year,
            "last_year": stay.end.astimezone(chart.local_time.tzinfo).year,
        })
    return rows


def opposite(house: int) -> int:
    """Takes a house. Gives the house on the other side of the chart."""
    return (house + 5) % 12 + 1


# --- The dashas of the nodes -----------------------------------------------

def period_row(
    chart: Chart, period: Period, now: datetime, inside: str
) -> dict:
    """Takes a dasha. Gives its dates and if it is past, now or next.

    inside is the lord of the mahadasha it belongs to, or "".
    """
    state = "next"
    if period.end <= now:
        state = "past"
    elif period.start <= now:
        state = "now"
    birth = chart.local_time
    return {
        "state": state, "inside": inside, "from": period.start,
        "to": period.end,
        "start": day_text(chart, period.start),
        "end": day_text(chart, period.end),
        "age": (period.start - birth) / timedelta(days=365.25),
    }


def choose_mahadasha(rows: list[dict], horizon: datetime) -> dict | None:
    """Takes the mahadashas of one node. Gives the one to write about.

    That is the one that runs now, or the next one if it begins before the
    horizon (LOOK_YEARS from now), or else the last one that is over. None
    if there is none of these.
    """
    past = None
    for row in rows:
        if row["state"] == "past":
            past = row
        elif row["state"] == "now" or row["from"] < horizon:
            return row
    return past


def node_periods(chart: Chart, now: datetime, node: str) -> dict:
    """Takes Rahu or Ketu. Gives its dashas on all three levels.

    "mahadasha" is one row or None. "mahadashas" and "antardashas" have all of
    them, for the drawing. "coming" are the next three antardashas with the one
    that runs, as far as LOOK_YEARS ahead; "past" is the last one that is
    over, or None. "short" are the next three pratyantardashas.
    """
    horizon = now + timedelta(days=LOOK_YEARS * YEAR_DAYS)
    mahadashas = []
    antardashas = []
    short = []
    for maha in chart.dasha.mahadashas:
        if maha.lord == node:
            mahadashas.append(period_row(chart, maha, now, ""))
        for antar in maha.antardashas:
            if antar.lord == node:
                antardashas.append(period_row(chart, antar, now, maha.lord))
            if antar.end <= now or len(short) == 3:
                continue
            parts = pratyantardashas(maha, antar, chart.dasha.year_days)
            for part in parts:
                if part.lord != node or part.end <= now or len(short) == 3:
                    continue
                row = period_row(chart, part, now, maha.lord)
                row["antar"] = antar.lord
                short.append(row)

    coming = []
    past = None
    for row in antardashas:
        if row["state"] == "past":
            past = row
        elif len(coming) < 3 and (
            row["state"] == "now" or row["from"] < horizon
        ):
            coming.append(row)
    return {
        "mahadasha": choose_mahadasha(mahadashas, horizon),
        "mahadashas": mahadashas,
        "antardashas": antardashas, "coming": coming, "past": past,
        "short": short,
    }


# --- The nodes at birth ----------------------------------------------------

def host_chain(chart: Chart, node: str) -> dict:
    """Takes Rahu or Ketu. Follows the sign lords from one to the next.

    The lord of the node's sign sits in a sign with a lord of its own, and so
    on. It ends at a planet in its own sign, or in a circle of planets that
    sit in each other's signs. "end" holds that planet or those planets.
    """
    sign = chart.planets[node].point.sign_index
    planets = []
    while True:
        lord = SIGN_LORDS[sign]
        if lord in planets:
            return {"planets": planets, "end": planets[planets.index(lord):]}
        planets.append(lord)
        sign = chart.planets[lord].point.sign_index


def acts_as_yogakaraka(chart: Chart, node: str) -> list[str]:
    """Takes a node. Gives the planets that make it work like a yogakaraka.

    The node sits in an angle and is joined by the lord of a trine, or the
    other way round (BPHS 34.17). Only sharing the sign counts as joined,
    because Rahu and Ketu rule no sign and cast no aspect here.
    """
    house = chart.planets[node].house
    wanted = []
    if house in ANGLES:
        wanted.extend(TRINES)
    if house in TRINES:
        wanted.extend(ANGLES)
    found = []
    for ruled in wanted:
        lord = lord_of_house(chart, ruled)
        if ruled == house or lord in found:
            continue
        if chart.planets[lord].house == house:
            found.append(lord)
    return found


def node_facts(chart: Chart, node: str, now: datetime) -> dict:
    """Takes Rahu or Ketu. Gives where it stands, its host and its company."""
    place = chart.planets[node]
    point = place.point
    host = SIGN_LORDS[point.sign_index]
    company = []
    for name in SEVEN_PLANETS:
        if chart.planets[name].house != place.house:
            continue
        apart = degrees_apart(
            point.longitude, chart.planets[name].point.longitude
        )
        company.append({"planet": name, "apart": apart})
    company.sort(key=lambda row: row["apart"])
    return {
        "name": node, "house": place.house, "sign": point.sign,
        "sign_index": point.sign_index,
        "degree": format_degree(point.degree_in_sign)[:6],
        "third": min(int(point.degree_in_sign // 10), 2) + 1,
        "star": point.nakshatra, "pada": point.pada,
        "star_lord": point.nakshatra_lord,
        "host": host, "host_house": chart.planets[host].house,
        "host_sign": chart.planets[host].point.sign,
        "host_level": condition(chart, host),
        "host_total": strength_total(chart, host),
        "host_text": condition_text(chart, host),
        "company": company, "chain": host_chain(chart, node),
        "yogakaraka": acts_as_yogakaraka(chart, node),
        "periods": node_periods(chart, now, node),
    }


def compare_ends(rahu: dict, ketu: dict, points: list[dict]) -> dict:
    """Takes both nodes and the house points. Compares the two ends.

    Three things are compared: the sarvashtakavarga points of the house, the
    strength of the host, and the number of planets in the sign. "better" is
    "Rahu", "Ketu" or "" if they are equal. This comparison is our own.
    """
    by_house = {}
    for row in points:
        by_house[row["house"]] = row["points"]
    rows = [
        {"name": "Points of the house", "Rahu": by_house[rahu["house"]],
         "Ketu": by_house[ketu["house"]]},
        {"name": "Strength of the host", "Rahu": rahu["host_total"],
         "Ketu": ketu["host_total"]},
        {"name": "Planets in the sign", "Rahu": len(rahu["company"]),
         "Ketu": len(ketu["company"])},
    ]
    wins = {"Rahu": 0, "Ketu": 0}
    for row in rows:
        if row["Rahu"] > row["Ketu"]:
            wins["Rahu"] += 1
        elif row["Ketu"] > row["Rahu"]:
            wins["Ketu"] += 1
    better = ""
    if wins["Rahu"] > wins["Ketu"]:
        better = "Rahu"
    elif wins["Ketu"] > wins["Rahu"]:
        better = "Ketu"
    return {"rows": rows, "wins": wins, "better": better}


def soul_links(chart: Chart, soul: str, rahu: dict, ketu: dict) -> list[dict]:
    """Takes the Atmakaraka. Gives how it is tied to the axis.

    Each link has the node it belongs to and words that go on after the planet:
    "shares the sign of Rahu". Without any link, the list is empty.
    """
    links = []
    for node in (rahu, ketu):
        name = node["name"]
        if chart.planets[soul].house == node["house"]:
            links.append({"node": name, "words": f"shares the sign of {name}"})
        if node["host"] == soul:
            links.append({"node": name, "words": f"is the host of {name}"})
        elif are_related(chart, soul, node["host"]):
            words = relation_words(chart, soul, node["host"])
            links.append({
                "node": name,
                "words": f"and {with_the(node['host'])}, the host of {name}, "
                         f"{words}",
            })
        if node["star_lord"] == soul:
            links.append({
                "node": name, "words": f"rules the star in which {name} stands",
            })
    return links


def span_words(chart: Chart, start: datetime, end: datetime) -> str:
    """Takes two moments. Gives "from 2 to 21 January", "from 26 June to 13
    November 2027" or "from 20 December 2027 to 4 January 2028", at the
    birth place.
    """
    zone = chart.local_time.tzinfo
    first = start.astimezone(zone)
    last = end.astimezone(zone)
    if (first.year, first.month) == (last.year, last.month):
        return f"from {first.day} to {last.day} {last:%B}"
    if first.year == last.year:
        return f"from {first.day} {first:%B} to {last.day} {last:%B %Y}"
    return f"from {day_text(chart, start)} to {day_text(chart, end)}"


def node_focus(chart: Chart, now: datetime, until: datetime) -> list[dict]:
    """Takes a chart and two moments. Gives every pratyantardasha of Rahu
    or Ketu that runs between them: {"node", "start", "end", "span"}.

    These short periods are named in the month cards, so that a quiet month
    still shows when the axis is in focus.
    """
    rows = []
    for maha in chart.dasha.mahadashas:
        if maha.end <= now or maha.start >= until:
            continue
        for antar in maha.antardashas:
            if antar.end <= now or antar.start >= until:
                continue
            for part in pratyantardashas(maha, antar, chart.dasha.year_days):
                if part.lord not in NODES:
                    continue
                if part.end <= now or part.start >= until:
                    continue
                rows.append({
                    "node": part.lord, "start": part.start, "end": part.end,
                    "span": span_words(chart, part.start, part.end),
                })
    return rows


def node_maha(chart: Chart, now: datetime, rahu: dict, ketu: dict
              ) -> dict | None:
    """Gives the mahadasha of Rahu or Ketu that runs now or begins within
    SOON_YEARS, or None. Only one of them can: their mahadashas lie more
    than 40 years apart.

    {"node", "row", "first", "age", "part"}: row is the mahadasha, first its
    own antardasha (Rahu in Rahu), the start of the mahadasha. age is the
    age at its start, or None above OLDEST_AGE. part is (start, end) of the
    third of the mahadasha in which the node gives most (BPHS 47.3-4).
    """
    soon = now + timedelta(days=SOON_YEARS * YEAR_DAYS)
    for node in (rahu, ketu):
        row = node["periods"]["mahadasha"]
        if row is None or row["state"] == "past":
            continue
        if row["state"] == "next" and row["from"] > soon:
            continue
        first = None
        for antar in node["periods"]["antardashas"]:
            if antar["inside"] == node["name"] and antar["from"] == row["from"]:
                first = antar
        age = age_on(chart.local_time.date(),
                     row["from"].astimezone(chart.local_time.tzinfo).date())
        if age > OLDEST_AGE:
            age = None
        # The node gives most in the end, the middle or the beginning of its
        # dasha, by the third of the sign it stands in.
        third = {1: 2, 2: 1, 3: 0}[node["third"]]
        length = (row["to"] - row["from"]) / 3
        start = row["from"] + third * length
        return {
            "node": node["name"], "row": row, "first": first, "age": age,
            "part": (day_text(chart, start),
                     day_text(chart, start + length)),
        }
    return None


def lesson_timing(chart: Chart, now: datetime) -> Timing:
    """Takes a chart and the time. Gives the months of its life lesson."""
    topic = make_topic(
        chart.planets["Rahu"].house, find_atmakaraka(chart).planets
    )
    return topic_timing(chart, now, topic.rules)


def calculate(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the time. Gives all facts of the report."""
    soul = find_atmakaraka(chart)
    rahu = node_facts(chart, "Rahu", now)
    ketu = node_facts(chart, "Ketu", now)
    topic = make_topic(rahu["house"], soul.planets)
    timing = topic_timing(chart, now, topic.rules)
    book = book_facts(
        chart, now, topic, timing,
        again=Again(lambda other: lesson_timing(other, now)),
    )
    _, until = month_limits(chart, book["year"][-1]["month"])
    karakamshas = []
    links = {}
    for planet in soul.planets:
        karakamshas.append((planet, find_karakamsha(chart, planet)))
        links[planet] = soul_links(chart, planet, rahu, ketu)
    others = {}
    for row in book["stars"]:
        others[row["name"]] = chart.planets[row["name"]].house
    return {
        "rahu": rahu, "ketu": ketu, "soul": soul, "karakamshas": karakamshas,
        "soul_links": links,
        "soul_house": chart.planets[soul.planet].house,
        "returns": node_returns(chart, now),
        "seasons": node_seasons(chart, now),
        "ends": compare_ends(rahu, ketu, book["points"]),
        "houses": others, "lagna": chart.lagna.point.sign_index,
        "years_old": (now - chart.local_time) / timedelta(days=365.25),
        "birth": chart.local_time, "now": now,
        "book": book,
        "focus": node_focus(chart, now, until),
        "maha": node_maha(chart, now, rahu, ketu),
    }


# --- Drawings --------------------------------------------------------------

def axis_scene(facts: dict) -> dict:
    """Draws the twelve houses, the axis through them and all planets."""
    rahu = facts["rahu"]
    ketu = facts["ketu"]
    scene = Scene(320)
    x, y = 160, 160
    for house in range(1, 13):
        angle = (house - 1) * 30
        look = "field"
        if house == rahu["house"]:
            look = "marigold"
        elif house == ketu["house"]:
            look = "pale"
        scene.ring(x, y, 66, 106, angle - 14.2, angle + 14.2, look, "fade",
                   house - 1)
        number = point_at(x, y, 78, angle)
        scene.words(number[0], number[1] + 5, str(house), 14,
                    bold=house in (rahu["house"], ketu["house"]))
        sign = point_at(x, y, 95, angle)
        scene.sign((facts["lagna"] + house - 1) % 12, sign[0], sign[1], 14)
    start = point_at(x, y, 64, (ketu["house"] - 1) * 30)
    end = point_at(x, y, 64, (rahu["house"] - 1) * 30)
    scene.line(start[0], start[1], end[0], end[1], "line-marigold", 5, "trace")
    scene.circle(x, y, 37, "white")
    scene.circle(x, y, 37, "line-marigold", 2, "trace", 3)
    scene.words(x, y - 6, f"from {ketu['house']}", 15, bold=True)
    scene.words(x, y + 15, f"to {rahu['house']}", 15, bold=True)

    in_house = {}
    for name, house in facts["houses"].items():
        in_house.setdefault(house, []).append(name)
    for house, names in in_house.items():
        # Three planets stand side by side. More of them begin a new row.
        for place, name in enumerate(names):
            row = names[place // 3 * 3:place // 3 * 3 + 3]
            turn = (place % 3 - (len(row) - 1) / 2) * 10.5
            radius = (121, 143, 50)[place // 3]
            spot = point_at(x, y, radius, (house - 1) * 30 + turn)
            size = 21
            if name in NODES and len(names) == 1:
                size = 30
            scene.planet(name, spot[0], spot[1], size, "pop", house)
    return scene.finish(
        "answer", "Your Rahu-Ketu axis",
        "The numbers are your houses, and the pictures are your planets in "
        "them. The line runs from Ketu, where things come easily, to Rahu, "
        "where you are learning.",
        f"Ketu in the {ordinal(ketu['house'])} house in {ketu['sign']}, Rahu "
        f"in the {ordinal(rahu['house'])} house in {rahu['sign']}.",
        legend=[
            ("marigold", "Rahu's house: what you are learning"),
            ("pale", "Ketu's house: what comes easily"),
            ("field", "The other houses"),
        ],
    )


def balance_scene(facts: dict) -> dict:
    """Draws a seesaw. The end with more support hangs lower."""
    ends = facts["ends"]
    scene = Scene(252)
    tilt = (ends["wins"]["Rahu"] - ends["wins"]["Ketu"]) * 7
    left = (48, 74 - tilt)
    right = (272, 74 + tilt)
    scene.path([(160, 76), (142, 116), (178, 116)], "field", closed=True)
    scene.line(left[0], left[1], right[0], right[1], "line-ink", 6, "trace")
    scene.planet("Ketu", left[0], left[1] - 22, 38, "pop", 3)
    scene.planet("Rahu", right[0], right[1] - 22, 38, "pop", 5)
    scene.circle(160, 75, 6, "marigold")
    scene.words(48, 124, "Ketu: easy", bold=True)
    scene.words(272, 124, "Rahu: learning", bold=True)
    texts = []
    for number, row in enumerate(ends["rows"]):
        line = 154 + number * 34
        scene.line(16, line - 18, 304, line - 18, "line-soft", 1)
        scene.words(160, line + 5, row["name"], look="muted")
        for node, other, side in (("Ketu", "Rahu", 48), ("Rahu", "Ketu", 272)):
            if row[node] > row[other]:
                scene.circle(side, line, 14, "marigold", move="pop",
                             step=number * 2 + 4)
            scene.words(side, line + 5, str(row[node]), 14, bold=True)
        texts.append(f"{row['name']}: Ketu {row['Ketu']}, Rahu {row['Rahu']}")
    return scene.finish(
        "balance", "Which end has more support",
        "Three comparisons. Yellow marks the higher number, and the better "
        "supported end hangs lower.",
        f"{'. '.join(texts)}.",
    )


def chain_scene(facts: dict) -> dict:
    """Draws the two chains of hosts, one below the other."""
    scene = Scene(238)
    texts = []
    for number, node in enumerate((facts["rahu"], facts["ketu"])):
        top = number * 120
        chain = node["chain"]
        names = [node["name"], *chain["planets"]]
        scene.words(10, top + 18, f"From {node['name']}", 14, bold=True,
                    side="start")
        # Short chains have room for full names, long ones for three letters.
        step = 62 if len(names) <= 5 else 38
        letters = 8 if len(names) <= 5 else 3
        spots = []
        for place in range(len(names)):
            spots.append(34 + place * step)
        line = top + 50
        for place, name in enumerate(names):
            if place:
                scene.line(spots[place - 1] + 18, line, spots[place] - 18, line,
                           "line-ink", 2, "trace", place)
            if name in chain["end"]:
                scene.circle(spots[place], line, 17, "pale")
                scene.circle(spots[place], line, 17, "line-marigold", 2.5)
            scene.planet(name, spots[place], line, 25, "pop", place)
            scene.words(spots[place], line + 33, name[:letters])
        if len(chain["end"]) > 1:
            # The way back from the last planet to where the circle begins.
            first = spots[names.index(chain["end"][0])]
            last = spots[-1]
            scene.path([
                (last, line + 37), (last, line + 47), (first, line + 47),
                (first, line + 37),
            ], "line-marigold", 2.5, move="trace", step=8)
        texts.append(f"{' to '.join(names)}, ending with "
                     f"{join_words(chain['end'])}")
    return scene.finish(
        "hosts", "Who hosts whom",
        "Each planet is a guest in the sign of the next one. Yellow marks "
        "where the chain comes to rest.",
        f"{'. '.join(texts)}.",
    )


def d9_scene(facts: dict) -> dict:
    """Draws the axis in the birth chart and in D9, as two small wheels."""
    scene = Scene(222)
    planets = facts["book"]["all_planets"]
    wheels = (
        (82, "Birth chart", "sign"), (238, "D9", "d9_sign"),
    )
    texts = []
    for x, title, key in wheels:
        y = 102
        rahu = SIGNS.index(planets["Rahu"][key])
        ketu = SIGNS.index(planets["Ketu"][key])
        scene.words(x, 14, title, 14, bold=True)
        for sign in range(12):
            look = "field"
            if sign == rahu:
                look = "marigold"
            elif sign == ketu:
                look = "pale"
            scene.ring(x, y, 33, 57, sign * 30 - 14, sign * 30 + 14, look,
                       "fade", sign)
            spot = point_at(x, y, 45, sign * 30)
            scene.sign(sign, spot[0], spot[1], 14)
        start = point_at(x, y, 31, ketu * 30)
        end = point_at(x, y, 31, rahu * 30)
        scene.line(start[0], start[1], end[0], end[1], "line-marigold", 4,
                   "trace", 4)
        for node, sign in (("Rahu", rahu), ("Ketu", ketu)):
            spot = point_at(x, y, 69, sign * 30)
            scene.planet(node, spot[0], spot[1], 19, "pop", 6)
        scene.words(x, 198, f"Rahu: {SIGNS[rahu]}")
        scene.words(x, 216, f"Ketu: {SIGNS[ketu]}", look="muted")
        texts.append(f"{title}: Rahu in {SIGNS[rahu]}, Ketu in {SIGNS[ketu]}")
    return scene.finish(
        "node-d9", "The axis at birth and in D9",
        "Both wheels begin with Aries at the top and run clockwise.",
        f"{'. '.join(texts)}.",
        legend=[
            ("marigold", "The sign of Rahu"), ("pale", "The sign of Ketu"),
        ],
    )


def soul_scene(facts: dict) -> dict:
    """Draws how far each planet has gone through its sign, with Rahu apart."""
    soul = facts["soul"]
    scene = Scene(224)
    floor = 178
    high = 4.2  # units for one degree
    for degree in (10, 20, 30):
        line = floor - degree * high
        scene.line(30, line, 270, line, "line-dots", 1)
        scene.words(26, line + 5, f"{degree}°", look="muted", side="end")
    texts = []
    for place, row in enumerate(soul.ranking):
        x = 46 + place * 33
        look = "field"
        if row.planet in soul.planets:
            look = "marigold"
        tall = max(row.degree * high, 2)
        scene.box(x - 12, floor - tall, 24, tall, look, 4, "rise", place)
        scene.planet(row.planet, x, floor - tall - 14, 24, "pop", place + 1)
        scene.words(x, floor + 18, f"{int(row.degree)}°", bold=True)
        scene.words(x, floor + 36, row.planet[:3], look="muted")
        texts.append(f"{row.planet} {format_degree(row.degree)[:6]}")
    x = 296
    tall = max(min(soul.rahu_degree, 30) * high, 2)
    scene.box(x - 12, floor - tall, 24, tall, "open", 4, "rise", 8)
    scene.planet("Rahu", x, floor - tall - 14, 24, "pop", 9)
    scene.words(x, floor + 18, f"{int(soul.rahu_degree)}°", look="muted")
    scene.words(x, floor + 36, "Rah", look="muted")
    scene.line(30, floor, 310, floor, "line-ink", 1.5)
    return scene.finish(
        "atmakaraka", "How far each planet has gone",
        "Degrees inside the sign, from 0 to 30. The highest of the seven is "
        "the Atmakaraka.",
        f"{', '.join(texts)}. Rahu, counted backwards: "
        f"{format_degree(soul.rahu_degree)[:6]}.",
        legend=[
            ("marigold", "Your Atmakaraka"), ("field", "The other planets"),
            ("open", "Rahu, counted only by some schools"),
        ],
    )


def life_scene(facts: dict) -> dict:
    """Draws the returns and the node dashas from birth to 19 years ahead."""
    scene = Scene(180)
    years = facts["years_old"] + YEARS_AHEAD
    left = 14
    room = 296

    def place(age: float) -> float:
        """Takes an age in years. Gives its place from left to right."""
        return left + min(max(age, 0), years) / years * room

    line = 52
    scene.line(left, line, left + room, line, "line-ink", 2, "trace")
    # Two returns lie about 9.3 years apart. In a very long life they come
    # so close that the ages would touch, so then only full returns get one.
    gap = 9.3 / years * room
    every_age = gap >= LABEL_ROOM
    texts = []
    for row in facts["returns"]:
        x = place(row["years_old"])
        step = round(row["years_old"] / years * 10)
        look = "open"
        size = 6
        if row["full"]:
            look = "marigold"
            size = 10
        scene.circle(x, line, size, look, move="pop", step=step)
        if (row["full"] or every_age) and shows_age(row):
            scene.words(
                x, line - 18, str(int(row["years_old"])), bold=row["full"],
                look="text" if row["full"] else "muted",
            )
        kind = "return" if row["full"] else "half return"
        texts.append(f"{kind} on {row['date']}")
    scene.words(left, 14, "Your age at each return", look="muted", side="start")

    for number, node in enumerate(("Rahu", "Ketu")):
        top = 86 + number * 46
        periods = facts[node.lower()]["periods"]
        scene.words(left, top + 10, f"{node} periods", look="muted",
                    side="start")
        scene.box(left, top + 16, room, 16, "paper", 4)
        for kind, look in (("mahadashas", "pale"), ("antardashas", "ink")):
            for row in periods[kind]:
                start = row["age"]
                end = (row["to"] - facts["birth"]) / timedelta(days=365.25)
                if start >= years:
                    continue
                wide = place(end) - place(start)
                scene.box(place(start), top + 16, max(wide, 1.5), 16, look, 2,
                          "stretch", round(start / years * 10))
    today = place(facts["years_old"])
    # The line begins below the ages, so that it never cuts through one.
    scene.line(today, 42, today, 172, "line-red", 2, "trace")
    return scene.finish(
        "node-returns", "The nodes along your life",
        "Yellow points are full returns, empty points are half returns. The "
        "two bars below show the dasha periods of Rahu and of Ketu.",
        f"{', '.join(texts)}.",
        legend=[
            ("marigold", "Full return"), ("open", "Half return"),
            ("pale", "Mahadasha of Rahu or Ketu"),
            ("ink", "Antardasha of Rahu or Ketu"),
            ("line-red", "Today"),
        ],
    )


def shows_age(row: dict) -> bool:
    """Takes a return. True if its age may be printed: a past one, or a
    coming one at no more than OLDEST_AGE, so that no age hints at the
    length of a life.
    """
    return row["past"] or row["years_old"] <= OLDEST_AGE


def seasons_scene(facts: dict) -> dict:
    """Draws the houses that the nodes pass in the next six seasons."""
    scene = Scene(306)
    x, y = 160, 152
    seasons = facts["seasons"]
    texts = []
    for number, season in enumerate(seasons):
        for node, house, look in (
            ("Rahu", season["house"], "marigold"),
            ("Ketu", season["ketu_house"], "pale"),
        ):
            angle = (house - 1) * 30
            outer = 110 if number == 0 else 98
            scene.ring(x, y, 52, outer, angle - 14, angle + 14, look, "fade",
                       number * 2)
            spot = point_at(x, y, 66, angle)
            scene.words(spot[0], spot[1] + 5, str(house), 14, bold=True)
            spot = point_at(x, y, 86, angle)
            scene.planet(node, spot[0], spot[1], 19, "pop", number * 2)
            spot = point_at(x, y, 130, angle)
            words = str(season["year"])
            if number == 0:
                words = "now"
            scene.words(spot[0], spot[1] + 5, words, bold=number == 0,
                        look="alert" if number == 0 else "text")
        texts.append(
            f"Rahu in the {ordinal(season['house'])} and Ketu in the "
            f"{ordinal(season['ketu_house'])} house until {season['end']}"
        )
    scene.words(x, y - 2, "until", look="muted")
    scene.words(x, y + 17, str(seasons[-1]["last_year"]), 17, bold=True)
    return scene.finish(
        "node-seasons", "Nine years through all your houses",
        "The numbers inside are your houses. Outside stands the year in which "
        "Rahu or Ketu enters, and the red word marks the pair of today.",
        f"{'. '.join(texts)}.",
        legend=[
            ("marigold", "A house that Rahu passes"),
            ("pale", "A house that Ketu passes"),
        ],
    )


# --- Words that several sections use ---------------------------------------

def place_words(node: dict) -> str:
    """Takes a node. Gives "your 7th house of partnership and trade"."""
    return f"your {ordinal(node['house'])} house of {LIFE_AREAS[node['house']]}"


def period_lines(node: dict) -> list[str]:
    """Takes a node. Says when its next antardasha and short period run."""
    name = node["name"]
    lines = []
    coming = node["periods"]["coming"]
    title = f"{name} antardasha"
    if coming and coming[0]["inside"] == name:
        title = f"The start of your {name} mahadasha ({name} in {name})"
    if coming and coming[0]["state"] == "now":
        lines.append(f"{title}: now, until {coming[0]['end']}.")
    elif coming:
        lines.append(
            f"{title}: {coming[0]['start']} to {coming[0]['end']}."
        )
    for row in node["periods"]["short"][:1]:
        if row["state"] == "now":
            lines.append(f"{name} pratyantardasha: now, until {row['end']}.")
        else:
            lines.append(
                f"{name} pratyantardasha: {row['start']} to {row['end']}."
            )
    return lines


def nearest_return(facts: dict) -> dict:
    """Gives the next return or half return, whichever comes first."""
    for row in facts["returns"]:
        if not row["past"]:
            return row
    raise ValueError("The list of returns is too short")


def return_name(row: dict) -> str:
    """Takes a return. Gives "full return" or "half return"."""
    return "full return" if row["full"] else "half return"


# --- Chapter: your answer --------------------------------------------------

def answer_section(facts: dict) -> dict:
    """Gives the first section: the direct answer to the title."""
    rahu = facts["rahu"]
    ketu = facts["ketu"]
    axis = HOUSE_AXES[rahu["house"]]
    manner = SIGN_AXES[rahu["sign_index"]]
    book = facts["book"]
    timing = book["timing"]
    names = book["topic"].names
    nearest = nearest_return(facts)
    soul = names_text(list(facts["soul"].planets))
    when = [
        f"{names.strongest} to practise your Rahu side: "
        f"{timing.best.dates}.",
    ]
    if span_is_wider(timing):
        # The lead of the most active stretch is small: say so here too.
        first, last = close_span(timing)
        when.append(
            f"Support stays close to its highest from {first} to {last}."
        )
    if not nearest_is_the_top(timing, book["today"]):
        when.append(next_year_line(timing, book["today"], book, names))
    low = low_support_line(timing, names)
    if low:
        when.append(low)
    when.append(f"Next {return_name(nearest)} of the nodes: {nearest['date']}.")
    return section(
        "answer", "The short answer",
        [
            f"In this tradition, your Rahu and Ketu story runs {axis.theme}. "
            f"Ketu stands in {place_words(ketu)}. This is the end where things "
            f"tend to come easily. Rahu stands in {place_words(rahu)}. This is "
            "the end where you are still learning.",
            "The houses name the side of life, and the signs name the manner. "
            f"Ketu is in {sign_name(ketu['sign'])} and Rahu in "
            f"{sign_name(rahu['sign'])}, so the manner may change from "
            f"{manner.theme}.",
            "This story is not settled in one step: most people do not move "
            "from one end to the other once. They go back and forth many "
            "times, and each round can go a little deeper. This book shows "
            "what your round looks like, and when it tends to turn.",
            f"The planet that the Jaimini school calls the planet of the soul "
            f"is {soul} in your chart. It may show what you care about while "
            "you learn.",
            "Nobody can prove where such patterns come from, and this report "
            "does not claim to know. Please read it as a mirror, and keep only "
            "what you recognise.",
        ],
        facts=[
            # No degrees: from Rahu's exact degree one could work out the birth
            # date, and an AI service may see this section.
            f"Rahu: {rahu['sign']}, {rahu['star']}",
            f"Ketu: {ketu['sign']}, {ketu['star']}",
        ],
        found=[
            f"Ketu in the {ordinal(ketu['house'])} house, Rahu in the "
            f"{ordinal(rahu['house'])} house. They are always opposite each "
            "other.",
        ],
        when=when,
        helps=[
            "Before you read on, write down one situation that has come back "
            "in your life at least three times. Keep it beside you.",
        ],
    )


def maha_section(facts: dict) -> dict | None:
    """Writes about a mahadasha of Rahu or Ketu that runs now or begins
    within SOON_YEARS, or gives None. It is the date relatives tend to
    mention first, so it stands in the first chapter, and it is read as a
    time of growth, not as a bad time.
    """
    maha = facts["maha"]
    if maha is None:
        return None
    name = maha["node"]
    node = facts[name.lower()]
    row = maha["row"]
    years = MAHA_YEARS[name]
    article = "an" if years == 18 else "a"
    if row["state"] == "now":
        opening = (
            f"You are in your {name} mahadasha, {article} {years}-year "
            f"chapter that began on {row['start']} and runs until "
            f"{row['end']}."
        )
        found = f"Your {name} mahadasha runs now, until {row['end']}."
    else:
        opening = (
            f"Your {name} mahadasha, {article} {years}-year chapter, begins "
            f"on {row['start']}."
        )
        found = f"Your {name} mahadasha begins on {row['start']}."
    paragraphs = [
        f"{opening} Here it is read as {MAHA_READING[name]}, in your "
        f"{ordinal(node['house'])} house of {LIFE_AREAS[node['house']]}. It "
        "is not read as a bad time.",
    ]
    when = []
    first = maha["first"]
    if first is not None and first["state"] != "past":
        paragraphs.append(
            f"Its first part, {name} in {name}, runs from {first['start']} to "
            f"{first['end']}. This is the start of your {name} mahadasha, "
            f"when {name} speaks most plainly for itself."
        )
        when.append(
            f"The start of your {name} mahadasha ({name} in {name}): "
            f"{first['start']} to {first['end']}."
        )
    start, end = maha["part"]
    third = {"end": "last", "middle": "middle", "beginning": "first"}[
        STRONGEST_PART[node["third"]]
    ]
    paragraphs.append(
        f"{name} stands in the {ordinal(node['third'])} third of its sign, and "
        "an "
        f"old rule ties that to the {third} third of its mahadasha: here from "
        f"{start} to {end}. In those years its results tend to show most "
        "clearly."
    )
    paragraphs.append(MAHA_PRACTICE[name])
    when.append(f"Where {name} gives most: {start} to {end}.")
    if maha["age"] is not None and row["state"] != "now":
        found += f" That is at age {maha['age']}."
    return section(
        "node-maha", f"Your {name} mahadasha", paragraphs,
        facts=[
            f"{name} mahadasha: {row['start']} to {row['end']}",
            "Vimshottari dasha from the Moon; the part of a dasha by the "
            "third of the sign: Brihat Parashara Hora Shastra 47.3-4",
        ],
        rewrite=False, found=[found], when=when,
        helps=[MAHA_HELPS[name]],
    )


# How a node's mahadasha tends to feel in daily life, in this book's reading.
MAHA_PRACTICE = {
    "Rahu": "In daily life this tends to mean more offers, new people and "
            "fresh wishes at the learning end than you can take up. The art "
            "of these years is to try much, bind yourself to little at first, "
            "and keep one old strength from Ketu's end as your tool.",
    "Ketu": "In daily life this tends to mean that some old habits lose their "
            "taste. What remains after that is often the real gift, and it "
            "can be carried to Rahu's end as a tool.",
}
MAHA_HELPS = {
    "Rahu": "Keep a short note of each new offer or wish in these years, and "
            "sleep on it before you say yes.",
    "Ketu": "When something loses its taste, ask which part of it you would "
            "still do for no reward, and keep that part.",
}


def reading_section(facts: dict) -> dict:
    """Explains what the nodes are, and what is old and new in the reading."""
    circle = 1
    for row in facts["returns"]:
        if row["full"] and row["past"]:
            circle += 1
    return section(
        "reading", "What Rahu and Ketu are",
        [
            "Rahu and Ketu are not bodies in the sky. They are the two points "
            "where the path of the Moon crosses the path of the Sun. Eclipses "
            "happen near them. The old stories speak of a being who tasted the "
            "drink of the gods and was parted in two: Rahu the head, always "
            "hungry, and Ketu the body, which wants nothing.",
            "From this picture comes the reading of this book. The head looks "
            "for what it has not tasted yet. The body knows its way without "
            "thinking. One end pulls you forward, the other holds what you can "
            "do in your sleep.",
            f"{CALM_WORDS} Nothing here asks you to buy anything, and the "
            "small traditional acts near the end are yours to take or leave.",
            "To be fair to the old books: they describe Rahu and Ketu house by "
            "house, but the idea of one line from an easy end to a learning "
            "end is modern. It spread in the 20th century. Some teachers tie "
            "it to earlier lives. That is a belief, and nothing in this report "
            "depends on it.",
        ],
        rewrite=False,
        found=[
            "The two points go once round the zodiac in about 18.6 years. You "
            f"are in your {ordinal(circle)} circle.",
        ],
    )


# --- Chapter: your axis ----------------------------------------------------

def company_line(node: dict) -> str:
    """Takes a node. Says what the planets in its sign add, or gives "".

    Only chart facts, so that the line may stand in a section for the AI.
    """
    names = [row["planet"] for row in node["company"]]
    if not names:
        return ""
    closest = names[0]
    what = "this ease" if node["name"] == "Ketu" else "this lesson"
    note = COMPANY_NOTES[closest]
    if len(names) == 1:
        return (
            f"{start_with_the(closest)} shares the sign of {node['name']}, so "
            f"{what} also carries {note}."
        )
    return (
        f"{capital(names_text(names))} share the sign of {node['name']}. The "
        f"closest, {with_the(closest)}, adds {note} to {what}."
    )


def host_line(node: dict) -> str:
    """Takes a node. Says where its host sits, in one sentence."""
    host = node["host"]
    what = "the old ease" if node["name"] == "Ketu" else "the lesson"
    if node["host_house"] == node["house"]:
        return (
            f"{start_with_the(host)}, the host of {node['name']}, sits in the "
            f"same house, so {what} has a strong voice of its own."
        )
    house = node["host_house"]
    return (
        f"{start_with_the(host)}, the host of {node['name']}, sits in your "
        f"{ordinal(house)} house of {LIFE_AREAS[house]}, so {what} often "
        "shows there as well."
    )


def own_details(node: dict) -> str:
    """Takes a node. Gives the sentences of its core page that come from
    this chart alone: its company, if any, and where its host sits.
    """
    lines = [company_line(node), host_line(node)]
    return " ".join(line for line in lines if line)


def easy_section(facts: dict) -> dict:
    """Writes about Ketu's house: what comes easily."""
    ketu = facts["ketu"]
    axis = HOUSE_AXES[facts["rahu"]["house"]]
    number = ordinal(ketu["house"])
    return section(
        "easy", f"What comes easily: Ketu in your {number} house",
        [
            axis.easy,
            own_details(ketu),
            "What is easy is seldom noticed. You may even look down on this "
            "gift a little, because it never cost you anything. Others tend to "
            "see it more clearly than you do.",
        ],
        facts=[f"Ketu in {ketu['sign']}, {number} house"],
        found=[f"Ketu sits in {place_words(ketu)}."],
        when=period_lines(ketu)[:1],
        helps=[
            "Ask two people who know you well what you do without effort. "
            "Compare their answers with this page.",
        ],
    )


def learning_section(facts: dict) -> dict:
    """Writes about Rahu's house: what is being learned.

    Its "When it matters" names the start of a Rahu mahadasha as such (Rahu
    in Rahu), and the mahadasha itself when it runs or begins soon.
    """
    rahu = facts["rahu"]
    axis = HOUSE_AXES[rahu["house"]]
    number = ordinal(rahu["house"])
    when = period_lines(rahu)[:1]
    maha = facts["maha"]
    if maha is not None and maha["node"] == "Rahu":
        row = maha["row"]
        if row["state"] == "now":
            when.insert(0, f"Your Rahu mahadasha runs until {row['end']}.")
        else:
            when.insert(0, f"Your Rahu mahadasha begins on {row['start']}.")
    return section(
        "learning", f"What you are learning: Rahu in your {number} house",
        [
            axis.learning,
            own_details(rahu),
            "Learning at this end may feel like speaking a foreign language. "
            "You can be too loud, too shy or too eager for a while. Beginners "
            "are, and it tends to pass.",
        ],
        facts=[f"Rahu in {rahu['sign']}, {number} house"],
        found=[f"Rahu sits in {place_words(rahu)}."],
        when=when,
        helps=[axis.helps[0]],
    )


def soul_place_line(facts: dict) -> str:
    """Says where the Atmakaraka stands, as seen from the axis."""
    soul = facts["soul"].planet
    house = facts["soul_house"]
    if house == facts["rahu"]["house"]:
        return (
            f"Your Atmakaraka, {with_the(soul)}, stands at Rahu's end, so the "
            "pattern touches what you care about most, and the wish to break "
            "it tends to be strong."
        )
    if house == facts["ketu"]["house"]:
        return (
            f"Your Atmakaraka, {with_the(soul)}, stands at Ketu's end, so the "
            "familiar side holds what you care about most, and the pull back "
            "to it tends to be strong."
        )
    return (
        f"Your Atmakaraka, {with_the(soul)}, stands in your {ordinal(house)} "
        f"house of {LIFE_AREAS[house]}. Matters of that house are often where "
        "you first notice the pattern coming round again."
    )


def pattern_section(facts: dict) -> dict:
    """Writes about the pattern that repeats between the two houses."""
    axis = HOUSE_AXES[facts["rahu"]["house"]]
    last = None
    for row in facts["returns"]:
        if row["past"]:
            last = row
    when = []
    if last:
        when.append(
            f"The sky last touched this axis on {last['date']}, when you were "
            f"{last['age']} old."
        )
    nearest = nearest_return(facts)
    when.append(f"It touches the axis again on {nearest['date']}.")
    return section(
        "pattern", "The pattern that repeats",
        [
            axis.pattern,
            axis.daily,
            soul_place_line(facts),
            "Not every detail has to fit. Look for the order of the steps and "
            "for the moment when you could turn off the road. It is often "
            "earlier than it seems.",
        ],
        found=[
            f"The pattern moves between your {ordinal(facts['ketu']['house'])} "
            f"and your {ordinal(facts['rahu']['house'])} house.",
        ],
        when=when,
        helps=[axis.helps[1]],
    )


ENDS_WORDS = {
    "Rahu": "Rahu's end has the better support in your chart. New ground may "
            "carry you sooner than you expect. The quieter risk is that you "
            "forget the old strength while you chase the new one.",
    "Ketu": "Ketu's end has the better support in your chart. The familiar "
            "side is well furnished, which makes it tempting to stay there. "
            "Steps towards Rahu tend to work best when they are small, dated "
            "and shared with someone.",
    "": "The two ends are equally supported in your chart. Neither side pulls "
        "you much harder than the other, so habit may decide more than talent "
        "which of them you use.",
}


def compare_fact(row: dict) -> str:
    """Takes one comparison. Gives it as a line for the facts list."""
    return (
        f"{row['name']}: {row['Ketu']} at Ketu's end, {row['Rahu']} at Rahu's "
        "end"
    )


def balance_section(facts: dict) -> dict:
    """Writes about both ends together, and compares their support."""
    ends = facts["ends"]
    axis = HOUSE_AXES[facts["rahu"]["house"]]
    best = facts["book"]["timing"].best
    proof = []
    for row in ends["rows"]:
        proof.append(compare_fact(row))
    wins = ends["wins"]
    count = (
        f"Of three comparisons, {wins['Rahu']} "
        f"{'goes' if wins['Rahu'] == 1 else 'go'} to Rahu's end and "
        f"{wins['Ketu']} to Ketu's end."
    )
    return section(
        "balance", "Both ends together",
        [
            axis.balance,
            ENDS_WORDS[ends["better"]],
            "The comparison looks at the points of the two houses, the "
            "strength of the planets that rule the two signs, and the number "
            "of planets in each sign. It is our own simple method. It says how "
            "much help an end has, not how good it is.",
        ],
        facts=proof, rewrite=False, found=[count],
        when=[
            f"Your most active months, good for bringing both ends "
            f"together: {best.dates}."
        ],
        helps=[
            "Use something from Ketu's end as a tool for one step at Rahu's "
            "end. That is usually easier than starting from nothing.",
        ],
    )


def same_story_text(facts: dict) -> str:
    """Compares the house axis with the sign axis where they share a theme.

    The first house is like Aries, the second like Taurus and so on. Only with
    Aries rising do houses and signs say the same, and with Libra rising they
    say the opposite. Gives "" for all other charts.
    """
    if facts["lagna"] == 0:
        return (
            "Aries is rising in your chart, so houses and signs run side by "
            "side. Your axis says the same thing twice, once as a side of life "
            "and once as a manner. It tends to be easy to recognise."
        )
    if facts["lagna"] == 6:
        return (
            "Libra is rising in your chart, so the signs stand opposite to "
            "their natural houses. The side of life pulls one way and the "
            "manner the other. You may be learning the new subject with the "
            "very style you are used to, or the other way round."
        )
    return ""


def manner_section(facts: dict) -> dict:
    """Writes about the two signs of the axis."""
    rahu = facts["rahu"]
    ketu = facts["ketu"]
    manner = SIGN_AXES[rahu["sign_index"]]
    paragraphs = [manner.old_way, manner.new_way, star_line(rahu, ketu)]
    both = same_story_text(facts)
    if both:
        paragraphs.append(both)
    return section(
        "manner",
        f"The manner: from {sign_name(ketu['sign'])} to "
        f"{sign_name(rahu['sign'])}",
        paragraphs,
        found=[
            f"Ketu stands at {ketu['degree']} of {ketu['sign']}, and Rahu at "
            f"the same degree of {rahu['sign']}.",
        ],
        helps=[manner.helps[0]],
    )


def star_line(rahu: dict, ketu: dict) -> str:
    """Names the stars of both nodes and what Rahu's star adds to the new
    manner. Only chart facts.
    """
    text = (
        f"Within these signs, Rahu stands in the star {rahu['star']} and Ketu "
        f"in {ketu['star']}."
    )
    lord = rahu["star_lord"]
    if lord == "Rahu":
        return (
            f"{text} {rahu['star']} is Rahu's own star, so the new manner "
            "tends to grow when you try things yourself."
        )
    return (
        f"{text} The lord of Rahu's star is {with_the(lord)}, so the new "
        f"manner may grow through {STAR_LEARN[lord]}."
    )


def hosts_line(rahu: dict, ketu: dict) -> str:
    """Names the signs in which the hosts of both nodes stand."""
    return (
        f"The host of Rahu, {with_the(rahu['host'])}, stands in "
        f"{sign_name(rahu['host_sign'])}, and the host of Ketu, "
        f"{with_the(ketu['host'])}, in {sign_name(ketu['host_sign'])}. Their "
        "manners mix into the two you have just read about."
    )


def manner_daily_section(facts: dict) -> dict:
    """Writes about how the two signs meet on an ordinary day."""
    manner = SIGN_AXES[facts["rahu"]["sign_index"]]
    short = period_lines(facts["rahu"])[-1:]
    return section(
        "manner-daily", "When the two manners meet",
        [
            manner.pattern, manner.daily,
            hosts_line(facts["rahu"], facts["ketu"]), manner.balance,
        ],
        found=[
            "Rahu stays in a sign for about eighteen months, so many people of "
            "your age share these two signs. The houses, stars and planets "
            "around them add your own details.",
        ],
        when=short,
        helps=[manner.helps[1]],
    )


def axis_chapter(facts: dict) -> tuple[list[dict], list[dict]]:
    """Writes about the houses and the signs of the axis."""
    sections = [
        easy_section(facts), learning_section(facts), pattern_section(facts),
        balance_section(facts), manner_section(facts),
        manner_daily_section(facts),
    ]
    return chapter("Your axis, end to end", sections), [balance_scene(facts)]


# --- Chapter: Rahu and Ketu up close ---------------------------------------

def star_section(node: dict) -> dict:
    """Takes a node. Writes about its star, its pada and its host."""
    name = node["name"]
    star = NAKSHATRA_MEANINGS[node["star"]]
    host = node["host"]
    if name == "Rahu":
        star_words = RAHU_STAR[node["star_lord"]]
        host_words = RAHU_HOST[host]
        strength = RAHU_HOST_STRENGTH[node["host_level"]]
        helps = (
            "If the lesson feels stuck, look after the host first. "
            f"{start_with_the(host)} speaks through {HOST_THEMES[host]}."
        )
    else:
        star_words = KETU_STAR[node["star_lord"]]
        host_words = KETU_HOST[host]
        strength = KETU_HOST_STRENGTH[node["host_level"]]
        helps = (
            "To wake up the old skill, give its host something to do. "
            f"{start_with_the(host)} likes {HOST_THEMES[host]}."
        )
    when = []
    short = node["periods"]["short"]
    if len(short) == 3:
        # The first two are named in other sections.
        when.append(
            f"A later short {name} period: {short[2]['start']} to "
            f"{short[2]['end']}."
        )
    return section(
        f"{name.lower()}-star",
        f"{name} in {node['star']}, guest of {with_the(host)}",
        [
            f"The star {node['star']} has the symbol of {star.symbol}. "
            f"{star_words}",
            f"{name} rules no sign of its own. It lives in the sign of "
            f"{with_the(host)}, like a guest in a house. {host_words}",
            strength,
            pada_text(node),
        ],
        facts=[
            f"{name} in {node['star']}, pada {node['pada']}, star lord "
            f"{node['star_lord']}",
            f"Host: {host} in {node['host_sign']}, "
            f"{ordinal(node['host_house'])} house",
            node["host_text"],
        ],
        rewrite=False,
        found=[
            f"{name} stands at {node['degree']} of {sign_name(node['sign'])}, "
            f"in pada {node['pada']} of {node['star']}.",
        ],
        when=when, helps=[helps],
    )


HOST_THEMES = {
    "Sun": "a clear role, early mornings and honest recognition",
    "Moon": "good company, regular meals and enough sleep",
    "Mars": "movement, a target and a fair contest",
    "Mercury": "reading, writing and a lively exchange",
    "Jupiter": "study, a good teacher and time to think",
    "Venus": "music, friendship and a beautiful place to work",
    "Saturn": "a fixed routine, simple tools and no hurry",
}

PADA_WORDS = {
    1: "The first quarter of a star is the one of the beginning",
    2: "The second quarter of a star gives things weight and form",
    3: "The third quarter of a star looks for exchange with others",
    4: "The fourth quarter of a star rounds things off",
}


def pada_text(node: dict) -> str:
    """Takes a node. Says what its quarter of the star adds."""
    ends = {
        "Rahu": {
            1: "so the learning may come in fresh starts more than in long "
               "courses",
            2: "so the learning may stick once it earns, builds or produces "
               "something",
            3: "so the learning may need a partner to talk with",
            4: "so the learning may become clear only towards the end of a "
               "phase",
        },
        "Ketu": {
            1: "so the old skill tends to show in the first minutes of a task",
            2: "so the old skill tends to be practical, something you can hand "
               "to a person",
            3: "so the old skill tends to come alive in company",
            4: "so the old skill tends to lie in finishing and letting go",
        },
    }[node["name"]]
    return f"{PADA_WORDS[node['pada']]}, {ends[node['pada']]}."


def company_paragraph(node: dict) -> list[str]:
    """Takes a node. Writes about the planets that share its sign."""
    name = node["name"]
    words = RAHU_WITH if name == "Rahu" else KETU_WITH
    if not node["company"]:
        return [
            f"{name} stands alone in its sign. It is then read through its "
            f"host, {with_the(node['host'])}, and its voice tends to be purer "
            "and a little lonelier."
        ]
    paragraphs = []
    for row in node["company"]:
        paragraphs.append(words[row["planet"]])
    return paragraphs


def yogakaraka_text(node: dict, told: bool = False) -> str:
    """Takes a node. Says if it can work like a yogakaraka, or gives "".

    told: the other node had the rule just before, so it is not told twice.
    """
    if not node["yogakaraka"]:
        return ""
    if node["house"] == 1:
        place = "the 1st house, which is an angle and a trine"
        rules = "an angle or a trine"
    elif node["house"] in ANGLES:
        place = f"the {ordinal(node['house'])} house, an angle"
        rules = "a trine"
    else:
        place = f"the {ordinal(node['house'])} house, a trine"
        rules = "an angle"
    lords = f"the lord of {rules}"
    if len(node["yogakaraka"]) > 1:
        lords = f"each of them the lord of {rules}"
    if told:
        return (
            f"The same old rule favours you with {node['name']}: it sits in "
            f"{place}, and is joined by {names_text(node['yogakaraka'])}, "
            f"{lords}."
        )
    return (
        f"There is also an old rule that favours you here. {node['name']} sits "
        f"in {place}, and is joined by {names_text(node['yogakaraka'])}, "
        f"{lords}. Brihat Parashara Hora Shastra says that such a node can "
        "lift a person in its periods."
    )


def company_section(facts: dict) -> dict:
    """Writes about the planets that stand with Rahu and with Ketu."""
    rahu = facts["rahu"]
    ketu = facts["ketu"]
    paragraphs = [
        "The old rule says that Rahu and Ketu take on the colour of the planet "
        "that shares their sign. So their company matters as much as their "
        "own nature.",
    ]
    found = []
    proof = []
    both_alone = not rahu["company"] and not ketu["company"]
    if both_alone:
        paragraphs.append(
            "Both nodes stand alone in their signs. They are then read through "
            f"their hosts, {with_the(rahu['host'])} for Rahu and "
            f"{with_the(ketu['host'])} for Ketu. Without a planet beside them, "
            "easy end and learning end tend to show in a pure form."
        )
    lifted = False
    for node in (rahu, ketu):
        if not both_alone:
            paragraphs.extend(company_paragraph(node))
        lift = yogakaraka_text(node, told=lifted)
        if lift:
            lifted = True
            paragraphs.append(lift)
        names = []
        for row in node["company"]:
            names.append(row["planet"])
            proof.append(
                f"{start_with_the(row['planet'])} is {row['apart']:.1f} "
                f"degrees away from {node['name']}"
            )
        if names:
            found.append(
                f"In the sign of {node['name']}: {names_text(names)}."
            )
        else:
            found.append(f"No planet shares the sign of {node['name']}.")
    helps = (
        "The closer a planet stands to a node in degrees, the more the two "
        "tend to act as one. Begin with the closest pair when you look for "
        "examples in your life."
    )
    if not proof:
        proof.append("Rahu and Ketu each have a sign to themselves")
        helps = (
            "With no company on either side, the two hosts speak for the axis. "
            f"Keep an eye on {with_the(rahu['host'])} and "
            f"{with_the(ketu['host'])} in the chapters on dates."
        )
    return section(
        "company", "Who stands with them", paragraphs, facts=proof,
        rewrite=False, found=found,
        helps=[helps],
    )


def chain_words(node: dict) -> str:
    """Takes a node. Describes its chain of hosts in one or two sentences."""
    chain = node["chain"]
    names = []
    for planet in chain["planets"]:
        names.append(with_the(planet))
    end = chain["end"]
    text = f"{node['name']} is the guest of {names[0]}"
    for name in names[1:]:
        text += f", who is the guest of {name}"
    if len(end) == 1:
        return (
            f"{text}. There the chain ends, because {with_the(end[0])} is at "
            "home in its own sign."
        )
    if len(end) == 2:
        return (
            f"{text}. From there the chain goes round in a circle, because "
            f"{names_text(end)} sit in each other's signs."
        )
    return (
        f"{text}. From there the chain goes back to {with_the(end[0])}, so "
        f"{names_text(end)} form a circle."
    )


def hosts_section(facts: dict) -> dict:
    """Writes about the two chains of sign lords, and whether they meet."""
    rahu = facts["rahu"]["chain"]
    ketu = facts["ketu"]["chain"]
    same = set(rahu["end"]) == set(ketu["end"])
    if same and len(rahu["end"]) == 1:
        planet = rahu["end"][0]
        meeting = (
            f"Both chains end with {with_the(planet)}. Whatever you do at "
            "either end of the axis may come back to this one planet, so "
            f"{HOST_THEMES[planet]} can do you good at both."
        )
        found = f"Both chains of hosts end with {with_the(planet)}."
    elif same:
        meeting = (
            "Both chains run into the same circle of "
            f"{names_text(rahu['end'])}. "
            "These planets pass your questions on to each other. You may think "
            "that a matter is settled with one of them and meet it again with "
            "the next."
        )
        found = (
            f"Both chains of hosts end in one circle: "
            f"{names_text(rahu['end'])}."
        )
    else:
        meeting = (
            f"The chains end in different places: Rahu's with "
            f"{names_text(rahu['end'])}, Ketu's with "
            f"{names_text(ketu['end'])}. "
            "Old skill and new lesson may therefore live in separate corners "
            "of your life until you introduce them to each other."
        )
        found = (
            f"Rahu's chain of hosts ends with {names_text(rahu['end'])}, "
            f"Ketu's with {names_text(ketu['end'])}."
        )
    first = rahu["end"][0]
    when = facts["book"]["all_planets"][first]["times"][:1]
    if not when:
        # The dashas of a very old person are over. The sky goes on.
        when = [
            "The hosts in the sky change next on "
            f"{facts['seasons'][1]['start']}, when Rahu and Ketu change signs."
        ]
    return section(
        "hosts", "The chain of hosts",
        [
            "A guest depends on the host, and the host may be a guest too. If "
            "you follow the lords of the signs from one to the next, you find "
            "out who has the last word.",
            chain_words(facts["rahu"]),
            chain_words(facts["ketu"]),
            meeting,
        ],
        facts=[
            facts["book"]["all_planets"][first]["condition_text"],
            "Following the sign lords is common practice today. No old verse "
            "was found for it",
        ],
        rewrite=False, found=[found],
        when=when,
    )


def node_d9_section(facts: dict) -> dict:
    """Writes about the axis in the navamsa."""
    planets = facts["book"]["all_planets"]
    rahu = planets["Rahu"]
    ketu = planets["Ketu"]
    d9_sign = SIGNS.index(rahu["d9_sign"])
    if rahu["same_sign_in_d9"]:
        compare = (
            "Both nodes keep their birth signs in D9. The lesson of your early "
            "years and that of your later ones are the same, so time tends to "
            "deepen this story and not to change its subject."
        )
    elif rahu["d9_sign"] == ketu["sign"]:
        compare = (
            "In D9 the axis is turned round: Rahu stands in the sign that Ketu "
            "has at birth. What comes easily now may become a lesson again "
            "later, on a higher step. Your old skill deserves care for that "
            "reason."
        )
    else:
        compare = (
            "The axis lies on other signs than at birth. A second subject may "
            "therefore grow with the years beside the first one."
        )
    host = SIGN_LORDS[d9_sign]
    return section(
        "node-d9", "The axis in D9",
        [
            "The navamsa, or D9, is read as the fruit of the birth chart. "
            "Because Rahu and Ketu are exactly opposite at birth, they are "
            "opposite in D9 as well.",
            "In the long run the learning may lean towards "
            f"{RAHU_D9[d9_sign]}.",
            compare,
            f"The lord of Rahu's D9 sign is {with_the(host)}. Its place at "
            f"birth, your {ordinal(planets[host]['house'])} house, can show "
            "where this later subject begins.",
        ],
        facts=[
            f"Rahu in D9: {rahu['d9_sign']}, {ordinal(rahu['d9_house'])} house "
            "from the D9 lagna",
            f"Ketu in D9: {ketu['d9_sign']}, {ordinal(ketu['d9_house'])} house "
            "from the D9 lagna",
        ],
        rewrite=False,
        found=[
            f"In D9, Rahu stands in {sign_name(rahu['d9_sign'])} and Ketu in "
            f"{sign_name(ketu['d9_sign'])}.",
        ],
    )


def close_chapter(facts: dict) -> tuple[list[dict], list[dict]]:
    """Writes about stars, hosts, company and D9 of the nodes."""
    sections = [
        star_section(facts["ketu"]), star_section(facts["rahu"]),
        company_section(facts), hosts_section(facts), node_d9_section(facts),
    ]
    drawings = [chain_scene(facts), d9_scene(facts)]
    return chapter("Rahu and Ketu up close", sections), drawings


# --- Chapter: the planet of the soul ---------------------------------------

def atmakaraka_section(facts: dict) -> dict:
    """Writes about the Atmakaraka and how it was found."""
    soul = facts["soul"]
    first = soul.ranking[0]
    second = soul.ranking[1]
    planets = facts["book"]["all_planets"]
    names = names_text(list(soul.planets))
    paragraphs = [
        "Atmakaraka means planet of the soul. The old book compares it with a "
        "king whom the other planets follow. It is found in a simple way: the "
        "planet that has gone furthest through its sign wins.",
    ]
    for planet in soul.planets:
        paragraphs.append(ATMAKARAKA[planet].means)
    if len(soul.planets) > 1:
        paragraphs.append(
            f"{capital(names)} have exactly the same degree, minute and "
            "second. This is very rare, and the old text lets them share the "
            "place."
        )
        found = f"{start_with_the(soul.planets[0])} shares the first place."
    else:
        gap = first.degree - second.degree
        closeness = "a clear lead"
        if gap < 1:
            closeness = "a narrow lead"
        paragraphs.append(
            f"{start_with_the(second.planet)} comes second, "
            f"{format_degree(gap)[:6]} behind. That is {closeness}."
        )
        found = (
            f"Your Atmakaraka is {names}, at {format_degree(first.degree)[:6]} "
            f"of {sign_name(planets[first.planet]['sign'])}."
        )
    if soul.moon_is_close:
        paragraphs.append(
            "The Moon is one of the first two, and they are very close. The "
            "Moon moves quickly, so a birth time that is half an hour off "
            "could change this result."
        )
    if soul.rahu_would_win:
        paragraphs.append(
            "Some schools also count Rahu. They would name Rahu here. In that "
            "reading the planet of the soul and the learning end of your axis "
            "are the same, which gives the whole subject more weight."
        )
    helps = []
    for planet in soul.planets:
        helps.append(ATMAKARAKA[planet].helps)
    return section(
        "atmakaraka", f"Your Atmakaraka: {names}", paragraphs,
        facts=[
            f"{start_with_the(second.planet)} at "
            f"{format_degree(second.degree)[:6]} of "
            f"{planets[second.planet]['sign']}",
            f"Rahu, counted backwards: {format_degree(soul.rahu_degree)[:6]}",
            "Method: seven planets, Brihat Parashara Hora Shastra 32.1-8",
        ],
        rewrite=False,  # the exact degrees would give away the birth date
        found=[found], when=planets[soul.planet]["times"], helps=helps,
    )


def karakamsha_section(facts: dict) -> dict:
    """Writes about the Atmakaraka's sign in D9."""
    paragraphs = [
        "The sign in which the Atmakaraka stands in D9 has a name of its own: "
        "Karakamsha. The Jaimini school reads from it what a person is drawn "
        "to at heart.",
    ]
    found = []
    proof = []
    for planet, place in facts["karakamshas"]:
        sign = sign_name(SIGNS[place.sign_index])
        paragraphs.append(KARAKAMSHA[place.sign_index])
        found.append(
            f"In D9, {with_the(planet)} stands in {sign}. This is your "
            "Karakamsha."
        )
        proof.append(
            f"{start_with_the(planet)} at birth in "
            f"{facts['book']['all_planets'][planet]['sign']}, in D9 in "
            f"{SIGNS[place.sign_index]}"
        )
        if not place.companions:
            paragraphs.append(
                f"{start_with_the(planet)} stands alone there, so the sign "
                "itself speaks, without a second voice."
            )
        for other in place.companions:
            paragraphs.append(
                f"{start_with_the(other)} stands beside it in D9. In the old "
                f"text this adds {WITH_KARAKAMSHA[other]}."
            )
    proof.append("Brihat Parashara Hora Shastra 33.1-18, in calm words")
    return section(
        "karakamsha", "Your Karakamsha", paragraphs, facts=proof,
        rewrite=False, found=found,
        helps=[
            "Think of the last time you forgot to look at the clock. Compare "
            "what you were doing with the sign named here.",
        ],
    )


def soul_axis_section(facts: dict) -> dict:
    """Says how the Atmakaraka is tied to Rahu and Ketu."""
    soul = facts["soul"].planet
    links = facts["soul_links"][soul]
    nodes = []
    lines = []
    for link in links:
        if link["node"] not in nodes:
            nodes.append(link["node"])
        lines.append(f"{start_with_the(soul)} {link['words']}")
    distance = count_houses(
        facts["rahu"]["house"] - 1, facts["soul_house"] - 1
    )
    if nodes == ["Rahu"]:
        meaning = (
            "So the thing you care about most is tied to the learning end. "
            "Effort there may feel meaningful even when it is clumsy. Your "
            "heart is usually in the new subject before your hands are."
        )
    elif nodes == ["Ketu"]:
        meaning = (
            "So the thing you care about most is tied to the easy end. You may "
            "wonder why you would leave a place that suits you so well. The "
            "answer of this tradition is that you can take it along: the old "
            "gift gives the new lesson its purpose."
        )
    elif nodes:
        meaning = (
            "So it is tied to both ends at once and can stand between them "
            "like a translator. When old habit and new wish argue, the "
            "concerns of this planet may be the point on which both agree."
        )
    else:
        lines.append(
            f"{start_with_the(soul)} has no direct tie to Rahu, Ketu or "
            "their hosts"
        )
        meaning = (
            "It stands apart from the axis. This can be restful. Whatever "
            "happens between the two ends, there is one side of you that does "
            "not swing with them, and you may judge both more calmly from "
            "there."
        )
    if links:
        # Every tie gets a sentence of its own, so that the reader sees why
        # the planet belongs to one end or to both.
        sentences = []
        for line in lines:
            sentences.append(f"{line}.")
        start = " ".join(sentences)
    else:
        start = (
            f"{start_with_the(soul)} shares no sign with the nodes and is not "
            "connected with their hosts."
        )
    best = facts["book"]["timing"].best
    return section(
        "soul-axis", "The planet of the soul and your axis",
        [
            f"{start} {meaning}",
            f"Counted from Rahu, {with_the(soul)} is in the "
            f"{ordinal(distance)} house. Counted from your lagna, it is in the "
            f"{ordinal(facts['soul_house'])} house of "
            f"{LIFE_AREAS[facts['soul_house']]}. That side of life is a good "
            "place to look for the purpose behind your efforts.",
        ],
        facts=lines, rewrite=False,
        found=[
            f"Ties between {with_the(soul)} and the axis: "
            f"{len(links) or 'none'}.",
        ],
        when=[f"A time to bring purpose and practice together: {best.dates}."],
        helps=[
            "When you choose between two next steps, take the one that also "
            f"serves {with_the(soul)}: {SOUL_VALUES[soul]}.",
        ],
    )


SOUL_VALUES = {
    "Sun": "self-respect and honest service",
    "Moon": "care and inner calm",
    "Mars": "courage and protection",
    "Mercury": "understanding and clear words",
    "Jupiter": "meaning and generosity",
    "Venus": "love and beauty",
    "Saturn": "constancy and good work",
}


def soul_chapter(facts: dict) -> tuple[list[dict], list[dict]]:
    """Writes about the Atmakaraka and the Karakamsha."""
    sections = [
        atmakaraka_section(facts), karakamsha_section(facts),
        soul_axis_section(facts),
    ]
    return chapter("The planet of your soul", sections), [soul_scene(facts)]


# --- WHEN: the dates of the nodes ------------------------------------------

def return_card(facts: dict, row: dict) -> dict:
    """Takes a return. Gives its card, with a question or a look ahead."""
    title = "Full return" if row["full"] else "Half return"
    if row["past"]:
        return card(
            f"{title}, {row['date']}", [RETURN_QUESTIONS[row["number"] - 1]],
            tag=f"at {row['age']}", planet="Ketu",
        )
    rahu = ordinal(facts["rahu"]["house"])
    ketu = ordinal(facts["ketu"]["house"])
    words = (
        f"Rahu in the sky crosses into your {ketu} house, to the point where "
        "Ketu stood at your birth. The easy side may ask for an update. What "
        "you do by habit there can be looked at with fresh eyes, kept or put "
        "down."
    )
    if row["full"]:
        words = (
            f"Rahu comes home to your {rahu} house, to the degree of your "
            "birth. Old questions of this house may return in a new form. Many "
            "people use such a time to begin the next round more consciously."
        )
    return card(
        f"{title}, {row['date']}", [words], tag=age_tag(row),
        planet="Rahu", look="good",
    )


def age_tag(row: dict) -> str:
    """Takes a return. Gives "at 18 years and 7 months", or "" for a coming
    one above OLDEST_AGE (see shows_age).
    """
    if shows_age(row):
        return f"at {row['age']}"
    return ""


def returns_section(facts: dict) -> dict:
    """Writes about the returns of the nodes, past and future."""
    rows = []
    cards = []
    past = []
    season_now = None
    for row in facts["returns"]:
        rows.append([
            "Full" if row["full"] else "Half", row["date"],
            row["age"] if shows_age(row) else "-",
            f"{row['start']} to {row['end']}",
        ])
        if row["season_now"]:
            season_now = row
        # Each card has a question of its own. They reach to the age of 93.
        if row["past"] and row["number"] <= len(RETURN_QUESTIONS):
            past.append(row)
    # The last four are enough to see a rhythm.
    for row in past[-4:]:
        cards.append(return_card(facts, row))
    full = coming_return(facts["returns"], True)
    half = coming_return(facts["returns"], False)
    coming = [full, half]
    coming.sort(key=lambda row: row["moment"])
    for row in coming:
        cards.append(return_card(facts, row))

    found = [
        f"Your next full return is on {full['date']}, and your next half "
        f"return on {half['date']}.",
    ]
    if season_now:
        found.append(
            f"You are in the season of a {return_name(season_now)} now. It "
            f"lasts until {season_now['end']}."
        )
    return section(
        "node-returns", "When the nodes come back to your axis",
        [
            "About every 18 and a half years, Rahu and Ketu in the sky stand "
            "where they stood at your birth. This is called a nodal return. "
            "Half-way, after about nine years, they stand there the other way "
            "round. These are the two moments when the sky repeats your axis.",
            "The exact day lies inside a longer time. Rahu needs about a year "
            "and a half for a sign, and the theme tends to be in the air for "
            "that whole season. The table has both.",
            "Reading the returns is a modern practice. The days themselves are "
            "astronomy, and you can check the past ones against your own "
            "memory. That check is worth more than any description.",
        ],
        facts=["Calculated with Swiss Ephemeris for the mean node"],
        table={"head": ["Return", "Exact day", "Your age", "Season"],
               "rows": rows},
        rewrite=False, cards=cards, found=found,
        when=[
            f"Season around the next full return: {full['start']} to "
            f"{full['end']}.",
            f"Season around the next half return: {half['start']} to "
            f"{half['end']}.",
        ],
        helps=[
            "Take the past dates and write one line about each: who was "
            "there, what began, what ended. Then read the lines in a row.",
        ],
    )


def mahadasha_text(node: dict) -> str:
    """Takes a node. Says when its mahadasha ran, runs or comes."""
    name = node["name"]
    years = MAHA_YEARS[name]
    row = node["periods"]["mahadasha"]
    if row is None:
        return (
            f"The {name} mahadasha, a chapter of {years} years, does not "
            f"begin in the next {LOOK_YEARS} years. Its theme may come "
            "through the shorter periods below."
        )
    if row["state"] == "now":
        return (
            f"You are living in the {name} mahadasha itself. It began on "
            f"{row['start']} and runs until {row['end']}."
        )
    if row["state"] == "past":
        return (
            f"Your {name} mahadasha ran from {row['start']} to {row['end']}. "
            "What you learned in it may still be the ground you stand on."
        )
    return (
        f"Your {name} mahadasha, a chapter of {years} years, begins on "
        f"{row['start']} and runs until {row['end']}."
    )


def periods_card(node: dict) -> dict:
    """Takes a node. Gives the card with its periods.

    The old rule on the part of the dasha that gives most is only named when
    the node's mahadasha runs now or begins within LOOK_YEARS.
    """
    name = node["name"]
    words, helps = PERIOD_WORDS[name]
    part = f"at the {STRONGEST_PART[node['third']]}"
    if node["third"] == 2:
        part = "in the middle"
    coming = []
    for row in node["periods"]["coming"]:
        inside = f"in the mahadasha of {with_the(row['inside'])}"
        if row["inside"] == name:
            inside = f"the start of its own mahadasha ({name} in {name})"
        now = "now, " if row["state"] == "now" else ""
        coming.append(f"{now}{row['start']} to {row['end']}, {inside}")
    short = []
    for row in node["periods"]["short"]:
        short.append(f"{row['start']} to {row['end']}")
    paragraphs = [
        mahadasha_text(node), words.format(area=LIFE_AREAS[node["house"]]),
    ]
    row = node["periods"]["mahadasha"]
    if row is not None and row["state"] != "past":
        paragraphs.append(
            f"{name} stands in the {ordinal(node['third'])} third of its sign. "
            "By an old rule its results then show most clearly "
            f"{part} of the {name} mahadasha."
        )
    return card(
        f"The periods of {name}", paragraphs,
        planet=name,
        lists=[
            (f"{name} antardashas", coming),
            (f"{name} pratyantardashas, the short periods", short),
            ("What helps", [helps]),
        ],
    )


def periods_section(facts: dict) -> dict:
    """Writes about the dashas of Rahu and Ketu on all three levels."""
    rahu = facts["rahu"]
    ketu = facts["ketu"]
    found = []
    when = []
    proof = []
    for node in (rahu, ketu):
        name = node["name"]
        past = node["periods"]["past"]
        if past:
            proof.append(
                f"Last {name} antardasha: {past['start']} to {past['end']}"
            )
        coming = node["periods"]["coming"]
        own = coming and coming[0]["inside"] == name
        if own and coming[0]["state"] == "now":
            found.append(
                f"You are at the start of your {name} mahadasha ({name} in "
                f"{name}) now, until {coming[0]['end']}."
            )
        elif own:
            found.append(
                f"The start of your {name} mahadasha ({name} in {name}) comes "
                f"on {coming[0]['start']}."
            )
        elif coming and coming[0]["state"] == "now":
            found.append(
                f"You are in a {name} antardasha now, until {coming[0]['end']}."
            )
        elif coming:
            found.append(
                f"The next {name} antardasha begins on {coming[0]['start']}."
            )
        else:
            found.append(
                f"No {name} antardasha begins in the next {LOOK_YEARS} years."
            )
        for row in node["periods"]["short"][:2]:
            if row["state"] == "now":
                when.append(f"{name} in focus: now, until {row['end']}.")
            else:
                when.append(
                    f"{name} in focus: {row['start']} to {row['end']}."
                )
    proof.append("Vimshottari dasha from the Moon, with years of 365.25 days")
    return section(
        "node-periods", "When Rahu and Ketu run your calendar",
        [
            "Besides their path through the sky, the nodes have periods of "
            "their own in the Vimshottari calendar. In these the axis tends to "
            "move from the background to the front.",
            "A mahadasha lasts for years, an antardasha for months or a few "
            "years, and a pratyantardasha for days or months. The short ones "
            "are good for small experiments, because you soon see what "
            "they bring.",
        ],
        facts=proof, rewrite=False, found=found, when=when,
        cards=[periods_card(rahu), periods_card(ketu)],
    )


def season_note(season: dict) -> str:
    """Takes a season. Gives its words for the table."""
    words = SEASON_WORDS[season["house"]]
    if season["meets"]:
        return f"{words} ({season['meets']})"
    return words


def seasons_section(facts: dict) -> dict:
    """Writes about the next six pairs of houses that the nodes pass."""
    seasons = facts["seasons"]
    now = seasons[0]
    following = seasons[1]
    rows = []
    for season in seasons:
        dates = f"{season['start']} to {season['end']}"
        if season["runs_now"]:
            dates = f"now, until {season['end']}"
        rows.append([
            dates, f"Rahu {season['house']}, Ketu {season['ketu_house']}",
            season_note(season),
        ])
    when = []
    for season in seasons[1:4]:
        when.append(
            f"From {season['start']}: Rahu in your "
            f"{ordinal(season['house'])}, Ketu in your "
            f"{ordinal(season['ketu_house'])} house."
        )
    return section(
        "node-seasons", "Where the nodes pass next",
        [
            "Between the returns, Rahu and Ketu walk through all the other "
            "pairs of houses, backwards and in step. Every pair gets its own "
            "season. For that time you may practise your lesson on another "
            "side of life.",
            f"At the moment the pair is the {ordinal(now['house'])} and the "
            f"{ordinal(now['ketu_house'])} house. In {following['year']} it "
            f"shifts to the {ordinal(following['house'])} and the "
            f"{ordinal(following['ketu_house'])}. After six seasons, each of "
            "your twelve houses has been touched once.",
        ],
        facts=[
            "Houses counted from your lagna. Reading them for Rahu and Ketu in "
            "the sky is a modern method",
        ],
        table={"head": ["Dates", "Houses", "What tends to move"],
               "rows": rows},
        rewrite=False,
        found=[
            f"Rahu is in {sign_name(now['sign'])} in the sky, your "
            f"{ordinal(now['house'])} house, until {now['end']}.",
        ],
        when=when,
        helps=[
            "At the start of a season, choose one small wish for Rahu's house "
            "and one thing to put down in Ketu's house.",
        ],
    )


# --- Chapter: fits best with -----------------------------------------------

def star_reason(rahu: dict) -> str:
    """Says why the star of Rahu points to a way of learning."""
    if rahu["star_lord"] == "Rahu":
        return (
            f"{rahu['star']} is Rahu's own star, so Rahu learns best by trying "
            "things itself"
        )
    return f"{rahu['star_lord']} rules {rahu['star']}, the star of Rahu"


def fits_section(facts: dict) -> dict:
    """Says which ways of learning, people and settings suit the axis."""
    rahu = facts["rahu"]
    axis = HOUSE_AXES[rahu["house"]]
    manner = SIGN_AXES[rahu["sign_index"]]
    host = rahu["host"]
    timing = facts["book"]["timing"]
    names = facts["book"]["topic"].names
    best = timing.best
    house = ordinal(rahu["host_house"])
    first_place = HOST_SETTING[rahu["host_house"]]
    if rahu["host_house"] == rahu["house"]:
        # The host is at home, so its house would only say the same again.
        first_place = f"any place that gives you {HOST_THEMES[host]}"
    rows = [
        ["Learning", manner.learn, manner.learn_why],
        ["Learning", STAR_LEARN[rahu["star_lord"]], star_reason(rahu)],
        ["People", axis.people, axis.people_why],
        ["People", HOST_PEOPLE[host],
         f"{start_with_the(host)} is the host of Rahu"],
        ["Setting", axis.setting, axis.setting_why],
        ["Setting", first_place,
         f"{start_with_the(host)}, the host of Rahu, sits in your {house} "
         "house"],
    ]
    when = [
        f"The best months to try something from this table: {best.dates}.",
    ]
    for role in window_roles(timing, names):
        if role["role"] == "another":
            when.append(
                f"{role['name']}, also good for it: "
                f"{role['stretch'].dates}."
            )
    return section(
        "fits", "Ways of learning, people and settings",
        [
            "What fits you here is whatever balances the axis. It brings "
            "Rahu's end a little closer and does not throw away what Ketu can "
            "do.",
            f"For learning, your chart points to {manner.learn}. Another way "
            f"in is {STAR_LEARN[rahu['star_lord']]}.",
            f"In company, {axis.people} may do you good, and so may "
            f"{HOST_PEOPLE[host]}. They need not share your interests. It is "
            "their manner that rubs off.",
            f"A setting that suits the lesson is {axis.setting}. For the very "
            f"first step, this can be enough: {first_place}.",
        ],
        table={"head": ["For", "What fits", "Why"], "rows": rows},
        rewrite=False,
        found=[
            f"Six matches from four facts: Rahu's house, Rahu's sign, its star "
            f"{rahu['star']} and its host {with_the(host)}.",
        ],
        when=when,
        helps=[
            "Choose one line of the table for the next three months. One that "
            "you do is better than six that you like.",
        ],
        facts=[
            f"Rahu: {ordinal(rahu['house'])} house, {rahu['sign']}, "
            f"{rahu['star']}, host {host} in the {house} house",
        ],
    )


def old_ground_section(facts: dict) -> dict:
    """Says what feels like home and teaches less, from Ketu's end."""
    ketu = facts["ketu"]
    # The table of the opposite axis describes Ketu's house and sign as if they
    # were the new ground. For this chart they are the old one.
    old_axis = HOUSE_AXES[ketu["house"]]
    old_manner = SIGN_AXES[ketu["sign_index"]]
    host = ketu["host"]
    rows = [
        ["Learning", old_manner.learn, f"Ketu stands in {ketu['sign']}"],
        ["People", HOST_PEOPLE[host],
         f"{start_with_the(host)} is the host of Ketu"],
        ["Setting", old_axis.setting,
         f"Ketu stands in your {ordinal(ketu['house'])} house"],
    ]
    return section(
        "old-ground", "What feels like home",
        [
            "The other end has its favourites too. With these you tend to feel "
            "at ease from the first day. They are good for rest, for earning "
            "and for helping others. They teach you less, simply because you "
            "know them.",
            f"You may recognise it in {old_axis.setting}, or in "
            f"{old_manner.learn}. If your whole week looks like this, the "
            "pattern has an easy time.",
            "A good mixture has no fixed numbers. Many people do well with a "
            "familiar setting and one unfamiliar element in it, or the other "
            "way round.",
        ],
        table={"head": ["For", "Familiar to you", "Why"], "rows": rows},
        rewrite=False,
        found=[
            f"Ketu's house and sign describe your familiar ground: the "
            f"{ordinal(ketu['house'])} house and {sign_name(ketu['sign'])}.",
        ],
        helps=[
            "After a tiring stretch at the new end, go back to this list on "
            "purpose, for a weekend and not for five years.",
        ],
    )


def fits_chapter(facts: dict) -> list[dict]:
    """Writes the chapter on what fits."""
    return chapter(FITS, [fits_section(facts), old_ground_section(facts)])


# --- How we worked this out ------------------------------------------------

# The same in every report, because the public method page can show it too.
METHOD_TEXT = [
    "Rahu and Ketu are calculated with Swiss Ephemeris and the Lahiri "
    "ayanamsha. We use the mean node, as most Indian almanacs do. Programs "
    "that use the true node can place them up to about two degrees away, and "
    "can show a return about a month earlier or later.",
    "Modern part: Ketu's end as what comes easily and Rahu's end as what you "
    "are learning. The old books that we read do not have this idea. It became "
    "known through Western writers of the 20th century, such as Dane Rudhyar "
    "and Martin Schulman. The texts for the twelve house axes and the "
    "twelve sign axes are our own.",
    "Also modern: the nodal return, the houses that the nodes pass counted "
    "from the lagna, the chain of hosts, and the comparison of both ends. The "
    "comparison gives one mark each for more house points in the "
    "sarvashtakavarga, a stronger sign lord and more planets in the sign.",
    "Old part: Rahu and Ketu give the results of their house and of the planet "
    "that joins them (Brihat Parashara Hora Shastra 34.16). In an angle with "
    "the lord of a trine, or in a trine with the lord of an angle, they can "
    "work like a yogakaraka (34.17). What they do house by house leans on "
    "Phaladeepika 8.25-33.",
    "The Atmakaraka is the planet with the most degrees in its sign (Brihat "
    "Parashara Hora Shastra 32.1-8). We count the seven planets from the Sun "
    "to Saturn, which the text names first. Some schools add Rahu and count "
    "its degrees from the end of the sign. Where they would name Rahu, the "
    "report says so.",
    "The Karakamsha is the Atmakaraka's sign in D9 (33.1). The old verses on "
    "the signs are short, and some only speak of fears. For those signs we use "
    "the nature of the sign. What each planet means as Atmakaraka is our own "
    "wording, taken from what the planet stands for.",
    "The dashas are Vimshottari, with years of 365.25 days. Which part of a "
    "dasha speaks most clearly comes from the third of the sign in which the "
    "node stands (47.3-4). For Rahu and Ketu that order is turned round: first "
    "third, end of the dasha; last third, beginning.",
    "For the score of a month, the lord of Rahu's house gets 4 points, the "
    "lord of Ketu's house 2, and the lords of the 9th, 5th or 1st house 1 "
    "each, until there are four houses. Rahu, Ketu and the Atmakaraka get 2 "
    "more. A planet in Rahu's house gets 3, one beside its lord 2, and one "
    "that aspects the house 1. The points are our own choice.",
    "Old books do speak of other births. Phaladeepika 14.24 reads them from "
    "the lords of the 9th and the 5th house, not from Rahu and Ketu. We "
    "mention this for completeness. Nobody can check such a statement, and no "
    "sentence of this report rests on it.",
]


def method_section(facts: dict) -> dict:
    """Explains the calculation, with the ranking of the seven planets."""
    rows = []
    for place, row in enumerate(facts["soul"].ranking):
        sign = facts["book"]["all_planets"][row.planet]["sign"]
        rows.append([
            str(place + 1), row.planet, sign, format_degree(row.degree),
        ])
    return section(
        "method", "Rules, sources and limits", list(METHOD_TEXT),
        table={"head": ["Place", "Planet", "Sign", "Degree in the sign"],
               "rows": rows},
        rewrite=False,
    )


# --- Your lesson on one page -------------------------------------------------

def node_date_line(facts: dict) -> str:
    """Gives the next date of the nodes' own dasha periods, for the summary
    page: the mahadasha of the book, or the next antardasha of a node, or
    the next short period of a node.
    """
    maha = facts["maha"]
    if maha is not None:
        row = maha["row"]
        if row["state"] == "now":
            return f"{maha['node']} mahadasha: now, until {row['end']}."
        return f"{maha['node']} mahadasha: from {row['start']}."
    coming = []
    for node in (facts["rahu"], facts["ketu"]):
        for row in node["periods"]["coming"]:
            if row["state"] == "next":
                coming.append((row["from"], node["name"], row))
                break
    if coming:
        coming.sort(key=lambda item: item[0])
        _, name, row = coming[0]
        return f"Next {name} antardasha: from {row['start']}."
    shorts = []
    for node in (facts["rahu"], facts["ketu"]):
        for row in node["periods"]["short"][:1]:
            shorts.append((row["from"], node["name"], row))
    if not shorts:
        # The dashas of a very old person are over. The sky goes on.
        return (
            f"Rahu and Ketu change signs in the sky next on "
            f"{facts['seasons'][1]['start']}."
        )
    shorts.sort(key=lambda item: item[0])
    _, name, row = shorts[0]
    return f"Next short {name} focus: {row['start']} to {row['end']}."


def one_page_section(facts: dict) -> dict:
    """Sums up the book on one page: the axis, the pattern in three steps,
    one practice for each end and three dates. It closes the exercise of the
    first section.
    """
    rahu = facts["rahu"]
    ketu = facts["ketu"]
    axis = HOUSE_AXES[rahu["house"]]
    steps = PATTERN_STEPS[rahu["house"]]
    names = facts["book"]["topic"].names
    nearest = nearest_return(facts)
    kind = "full" if nearest["full"] else "half"
    return section(
        "one-page", "The whole story, briefly",
        [
            f"The whole book in one line: Ketu in {place_words(ketu)} is the "
            f"easy end, Rahu in {place_words(rahu)} the learning end, and the "
            f"road between them runs {axis.theme}.",
            "The pattern tends to come round in three steps. The table names "
            "them, and the third is the place where you can turn.",
            "Now read the situation you wrote down at the start, under \"The "
            "short answer\". Where in these three steps does it sit, and "
            "where could you turn next time?",
        ],
        table={
            "head": ["Step", "What tends to happen"],
            "rows": [
                ["It starts", steps[0]], ["It grows", steps[1]],
                ["Where you can turn", steps[2]],
            ],
        },
        facts=[
            f"Rahu: {ordinal(rahu['house'])} house, {rahu['sign']}, "
            f"{rahu['star']}; Ketu: {ordinal(ketu['house'])} house, "
            f"{ketu['sign']}, {ketu['star']}",
        ],
        rewrite=False,
        found=[
            f"Your axis: from Ketu in the {ordinal(ketu['house'])} house to "
            f"Rahu in the {ordinal(rahu['house'])}.",
        ],
        when=[
            f"Your {names.strongest.lower()}, to practise the Rahu side, runs "
            f"from {facts['book']['timing'].best.dates}.",
            f"The nodes come back to your axis on {nearest['date']}, a {kind} "
            "return.",
            node_date_line(facts),
        ],
        helps=[
            f"At Ketu's end: {EASY_PRACTICE[rahu['house']]}",
            f"At Rahu's end: {axis.helps[0]}",
        ],
    )


# --- The whole report ------------------------------------------------------

def maha_point(facts: dict) -> str:
    """Gives the key point about a mahadasha of the nodes, or "".

    It is worded apart from the sentences of the book, so that no key point
    repeats one of them.
    """
    maha = facts["maha"]
    if maha is None:
        return ""
    name = maha["node"]
    row = maha["row"]
    if row["state"] == "now":
        return f"Long chapter now: your {name} mahadasha runs until {row['end']}."
    age = ""
    if maha["age"] is not None:
        age = f", at age {maha['age']}"
    return f"New chapter: your {name} mahadasha begins on {row['start']}{age}."


def key_points(facts: dict) -> list[str]:
    """Takes the facts. Gives the report in six short lines.

    A mahadasha of Rahu or Ketu that runs now or begins soon takes the place
    of the Atmakaraka, which has its own chapter.
    """
    rahu = facts["rahu"]
    ketu = facts["ketu"]
    timing = facts["book"]["timing"]
    nearest = nearest_return(facts)
    points = [
        f"Your story runs {HOUSE_AXES[rahu['house']].theme}.",
        f"Comes easily: Ketu in the {ordinal(ketu['house'])} house, "
        f"{LIFE_AREAS[ketu['house']]}.",
        f"Still learning: Rahu in the {ordinal(rahu['house'])} house, "
        f"{LIFE_AREAS[rahu['house']]}.",
    ]
    maha = maha_point(facts)
    if maha:
        points.append(maha)
    else:
        points.append(
            f"Planet of the soul (Atmakaraka): "
            f"{names_text(list(facts['soul'].planets))}."
        )
    points.extend([
        f"Most active months to practise your Rahu side "
        f"({LIFE_AREAS[rahu['house']]}): {timing.best.dates}.",
        f"Next {return_name(nearest)} of the nodes: {nearest['date']}.",
    ])
    return points


def focus_planets(facts: dict) -> list[dict]:
    """Takes the facts. Gives the planets to mark in the birth chart."""
    candidates = [
        ("Rahu", "shows what you are learning"),
        ("Ketu", "shows what comes easily"),
        (facts["rahu"]["host"], "rules the sign of Rahu"),
    ]
    for planet in facts["soul"].planets:
        candidates.append((planet, "is your Atmakaraka"))
    candidates.append((facts["ketu"]["host"], "rules the sign of Ketu"))
    return pick_focus(candidates)


def focus_in(facts: dict, month) -> list[dict]:
    """Takes a month. Gives the short periods of the nodes inside it, by the
    calendar of the birth place.
    """
    zone = facts["birth"].tzinfo
    following = month + 1
    start = datetime(month.year, month.month, 1, tzinfo=zone)
    end = datetime(following.year, following.month, 1, tzinfo=zone)
    found = []
    for row in facts["focus"]:
        if row["start"] < end and row["end"] > start:
            found.append(row)
    return found


def name_node_focus(facts: dict, sections: list[dict]) -> None:
    """Names the short periods of Rahu and Ketu in the first sentence of the
    month cards: "January 2027 is one of your quiet months, with a short
    Rahu focus from 2 to 21 January: good for noticing ...". So a quiet
    month does not read as if the lesson were on hold.
    """
    book = facts["book"]
    names = book["topic"].names
    for item in sections:
        if item["id"] != "year-months":
            continue
        last = []
        for one_card, row in zip(item["cards"], book["year"]):
            parts = focus_in(facts, row["month"])
            before, last = last, parts
            if not parts:
                continue
            band = band_of(book["timing"], row["score"])
            dasha = antardasha_words(row)
            words = []
            for part in parts:
                words.append(f"a short {part['node']} focus {part['span']}")
            lead = one_card["paragraphs"][0]
            whole = names.month_leads[band]
            if lead == whole.format(month=row["month"], dasha=dasha):
                lead = whole.format(
                    month=row["month"],
                    dasha=f"{dasha}, with {join_words(words)}",
                )
            elif parts == before:
                # The month goes on like the one before (month_lead), and so
                # does its focus: the dates stand on that card.
                nodes = [f"the short {part['node']} focus" for part in parts]
                verb = "goes" if len(parts) == 1 else "go"
                lead = f"{lead[:-1]}, and {join_words(nodes)} {verb} on."
            else:
                lead = f"{lead[:-1]}, and with {join_words(words)}."
            one_card["paragraphs"][0] = lead


def name_mahadasha_starts(sections: list[dict]) -> None:
    """In the shared table of coming changes, names an antardasha whose lord
    is the lord of its mahadasha as what it is: the start of that
    mahadasha ("Rahu in Rahu, the start of your Rahu mahadasha"). Its line
    under "When it matters" says so too.
    """
    for item in sections:
        if item["id"] != "when-next" or not item["table"]:
            continue
        renamed = {}
        for row in item["table"]["rows"]:
            planets = row[1].split(" in ")
            if len(planets) != 2 or planets[0] != planets[1]:
                continue
            lord = planets[0]
            row[1] = f"{lord} in {lord}, the start of your {lord} mahadasha"
            start = row[0].split(" to ")[0]
            old = f"The antardasha of {with_the(lord)} begins on {start}."
            renamed[old] = (
                f"Your {lord} mahadasha begins on {start} ({lord} in {lord})."
            )
        item["when"] = [renamed.get(line, line) for line in item["when"]]


# The shared drawings call the bands stronger, ordinary and quieter. This
# book calls them most active, active and quiet.
BAR_WORDS = (
    "Filled bars are your stronger months, grey bars ordinary and empty bars "
    "quieter.",
    "Filled bars are your most active months, grey bars active and empty bars "
    "quiet.",
)
DAYS_LABEL = "The dated events listed in each month card, from the 1st down"


def name_bands_in_drawings(drawings: list[dict]) -> None:
    """Puts this book's band words into the notes and legends of the shared
    timeline and year drawings.
    """
    for drawing in drawings:
        drawing["note"] = drawing["note"].replace(*BAR_WORDS)
        if drawing["after"] != "year":
            continue
        for entry in drawing.get("legend", []):
            if entry["look"] == "marigold":
                entry["label"] = DAYS_LABEL


def node_reasons(facts: dict) -> list[dict]:
    """Says why Rahu and Ketu open the chapter on remedies."""
    reasons = []
    for name in ("Rahu", "Ketu"):
        house = facts[name.lower()]["house"]
        reasons.append(reason(
            name, "Your axis",
            f"{name} stands in your {ordinal(house)} house of {area(house)}, "
            "one end of the axis of this report.",
        ))
    return reasons


def build_text(facts: dict) -> dict:
    """Takes the facts. Gives the top box, key points, drawings and sections."""
    rahu = facts["rahu"]
    ketu = facts["ketu"]
    shared, drawings = shared_chapters(facts["book"], HOW_ACTIVE)
    name_bands_in_drawings(drawings)
    axis, more = axis_chapter(facts)
    drawings += more
    close, more = close_chapter(facts)
    drawings += more
    soul, more = soul_chapter(facts)
    drawings += more
    drawings += [life_scene(facts), seasons_scene(facts)]
    node_dates = chapter(WHEN, [
        returns_section(facts), periods_section(facts), seasons_section(facts),
    ])
    first = [answer_section(facts), reading_section(facts)]
    maha = maha_section(facts)
    if maha is not None:
        first.insert(1, maha)
    sections = [
        *chapter("Your answer", first),
        *shared["foundations"], *axis, *close, *soul, *shared["when"],
        *node_dates, *fits_chapter(facts), *shared["planets"],
        *shared["houses"], *shared["year"], *shared["questions"],
        *remedies_chapter("karmic", facts["book"], node_reasons(facts)),
        *chapter(ONE_PAGE, [one_page_section(facts)]),
        *chapter("How we worked this out", [method_section(facts)]),
    ]
    name_node_focus(facts, sections)
    name_mahadasha_starts(sections)
    return {
        "highlight": {
            "small": "Your story runs",
            "big": f"From house {ketu['house']} to house {rahu['house']}",
            "note": HOUSE_AXES[rahu["house"]].theme,
        },
        "key_points": key_points(facts),
        "focus": focus_planets(facts),
        "graphic": axis_scene(facts),
        "more_graphics": drawings,
        "sections": sections,
    }


REPORT = ReportType(
    id="karmic",
    icon="knot",
    title="Rahu Ketu Report",
    subtitle="What Rahu and Ketu in your chart say about lessons, purpose "
             "and the patterns you repeat",
    group="Self & Destiny",
    promise="What comes easily, what you are learning, and when it turns.",
    details="Your Rahu-Ketu axis by house, sign and star: the pattern that "
            "repeats, your planet of the soul, and the dates when the nodes "
            "come back to their birth place.",
    calculated="the places of Rahu and Ketu, their hosts, D9 and Atmakaraka, "
               "the returns of the nodes, and the dasha periods and scores of "
               "the months",
    calculate=calculate,
    build_text=build_text,
    full_price=SHORT_PRICE,
    method_label="Partly a modern reading",
    method_note="Places, dashas and Atmakaraka follow the old books. Reading "
                "Ketu as what comes easily and Rahu as what you are learning, "
                "and the returns of the nodes, are modern. Nothing here claims "
                "to know a past life.",
    charts=("d1", "d9"),
    pages=55,  # the median of 9 random charts; the sample has 53
    graphics=18,
    inside=(
        "What comes easily to you, and what you are learning",
        "The pattern that repeats, and how both ends can meet",
        "Your Atmakaraka, the planet of the soul",
        "Returns of the nodes: exact days, past and future",
        "People, settings and ways of learning that balance you",
    ),
)
