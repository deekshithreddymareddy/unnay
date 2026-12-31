"""The facts behind the chapters that every paid report has.

book_facts takes a chart, the time, a Topic and its Timing. It gives one
dictionary with everything that book.py needs to write the chapters. Nothing is
worded here, except short phrases that name a fact.

All days are days at the birth place, as everywhere in this project.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from .. import sky
from ..ashtakavarga import calculate_ashtakavarga
from ..chart import Chart
from ..chart_rules import (
    aspects_house, aspects_planet, condition, condition_text, lord_of_house,
    planets_in_house, same_sign, sign_of_house, sign_of_planet,
    strength_total,
)
from ..constants import PLANET_NAMES, SIGN_LORDS, SIGNS
from ..dasha import Period, pratyantardashas
from ..navamsa import calculate_navamsa
from ..planet_rules import (
    DIGNITY_NAMES, count_houses, dignity, is_combust,
)
from ..question_strength import SCORED_PLANETS, score_planet
from ..spouse_timing import NODES, Link, Month
from ..topic_timing import (
    Timing, TopicRules, link_total, local_month, one_decimal, topic_links,
)
from .base import age_on, with_the
from .shadbala_part import shadbala_facts
from .support import Again, clock_later, support_facts
from .timing_words import WindowNames, breaks_text, window_roles
from .topics.questions import Talk

SLOW_PLANETS = ("Jupiter", "Saturn", "Rahu", "Ketu")
YEAR_MONTHS = 12
MOST_PLANETS = 5  # that get a section of their own
FEWEST_PLANETS = 3  # filled up with the topic's natural planets if needed
MOST_DATES = 5  # in one month of the year ahead
# How far house_visits and next_times look without the last month of a
# report: the old horizon, kept for callers that do not give one.
VISIT_YEARS = {"Jupiter": 13, "Saturn": 31}
# Two stays in one sign less than this apart are one visit with a break: the
# planet turned back into the sign before for a few months.
RETURN_DAYS = 2 * 365.25
# A stay is looked up this much past the horizon, to give its real end.
STAY_MARGIN_DAYS = 4 * 365.25
# The order of planets of equal weight: the weekday order, then the nodes.
NATURAL_ORDER = PLANET_NAMES

# The good places from the birth Moon (Phaladeepika 26.2). Rahu and Ketu are
# read like the Sun there. All other places of Saturn, Rahu and Ketu ask for
# patience (26.22-24). Jupiter's other places are shown as neutral, because
# they take no points away in any of our scores.
HELPFUL_FROM_MOON = {
    "Jupiter": (2, 5, 7, 9, 11), "Saturn": (3, 6, 11),
    "Rahu": (3, 6, 10, 11), "Ketu": (3, 6, 10, 11),
}


@dataclass(frozen=True)
class Role:
    """What a dasha planet tends to do for one topic."""

    short: str  # a few words for a table: "steady progress through contacts"
    long: str  # two sentences


@dataclass(frozen=True)
class MonthTheme:
    """What a month is good for in one topic."""

    theme: str  # two sentences
    move: tuple[str, str]  # things to try, shown under "Try this"
    watch: tuple[str, str]  # things to watch
    # In a quieter month: a theme without superlatives, and things to
    # prepare. Empty means the usual ones are used.
    quiet: str = ""
    quiet_try: tuple = ()
    # In a stronger month: a theme that keeps income in front when the house
    # itself is about costs (the 6th, 8th and 12th). Empty means the usual.
    strong: str = ""


@dataclass(frozen=True)
class Topic:
    """What a report is about, for the chapters that all reports share."""

    name: str  # goes on after "your": "career"
    rules: TopicRules  # its houses and natural planets
    # What each of its houses says about the topic, as a full sentence.
    houses: dict[int, str]
    # {planet: Role} for all nine.
    roles: dict[str, Role]
    # {house: MonthTheme} for all twelve.
    months: dict[int, MonthTheme]
    # The sentence tags that the shared chapters keep (see
    # vama/meanings/sentence_tags.py). A sentence without a tag is kept.
    keeps: frozenset = frozenset({"work", "money", "love", "home"})
    # True for the marriage books: they get the D9 marriage reading.
    marriage: bool = False
    # {house: "marriage and partnership"}: the book's own name of a house.
    areas: dict = field(default_factory=dict)
    # The questions of the report and the steps of its plan. None leaves both
    # parts out.
    talk: Talk | None = None
    # The names of the windows and the month bands.
    names: WindowNames = field(default_factory=WindowNames)
    # False leaves the chapter on Jupiter, Saturn, Rahu and Ketu in the sky
    # out, for books that count the sky in their own scores.
    sky: bool = True
    # False leaves out where Jupiter and Saturn stand from the Moon in the
    # chapter on dates, for books whose scores read them another way (the
    # marriage books count them over the marriage points), so that "a
    # slower place" never stands next to months with a Saturn signal.
    moon_sky: bool = True
    # The divisional chart in which the main house itself is read, for
    # vama/cross_check.py: "D9" for marriage, "D10" for work, "" for others.
    division: str = ""
    # False leaves out the seven questions about the dates, for a book whose
    # dates are not about one house.
    checked: bool = True
    # {planet: {house: words}}: what a planet's change of house tends to
    # bring for this topic, for the month cards. It comes before the shared
    # words (vama/meanings/transits.py) and before "its work turns to".
    passing: dict = field(default_factory=dict)
    # True: the planet with the most points comes first, and not the lord of
    # the main house, for a book about planets and not about one house.
    by_points: bool = False

    @property
    def main_house(self) -> int:
        """The house that counts most."""
        return self.rules.main_house


# --- Days ------------------------------------------------------------------

def day_text(chart: Chart, moment: datetime) -> str:
    """Takes a moment. Gives its day at the birth place: "5 January 2027"."""
    local = moment.astimezone(chart.local_time.tzinfo)
    return f"{local.day} {local:%B %Y}"


def short_day(chart: Chart, moment: datetime) -> str:
    """Takes a moment. Gives its day without the year: "5 January"."""
    local = moment.astimezone(chart.local_time.tzinfo)
    return f"{local.day} {local:%B}"


def month_limits(chart: Chart, month: Month) -> tuple[datetime, datetime]:
    """Takes a month. Gives its first moment and that of the next month."""
    zone = chart.local_time.tzinfo
    following = month + 1
    return (
        datetime(month.year, month.month, 1, tzinfo=zone),
        datetime(following.year, following.month, 1, tzinfo=zone),
    )


# --- Dashas ----------------------------------------------------------------

def share_over(period: Period, now: datetime) -> float:
    """Takes a period that runs now. Gives how much of it is over, 0 to 1."""
    return (now - period.start) / (period.end - period.start)


def running_periods(chart: Chart, now: datetime) -> list[dict]:
    """Takes a chart. Gives the maha, antar and pratyantardasha of today.

    Empty for people over 120, for whom the cycle has ended.
    """
    running = chart.dasha.at(now)
    if running is None:
        return []
    maha, antar = running
    periods = [("Mahadasha", maha), ("Antardasha", antar)]
    for part in pratyantardashas(maha, antar, chart.dasha.year_days):
        if part.contains(now):
            periods.append(("Pratyantardasha", part))
    rows = []
    for name, period in periods:
        rows.append({
            "name": name, "lord": period.lord,
            "start": day_text(chart, period.start),
            "end": day_text(chart, period.end),
            "share": share_over(period, now),
        })
    return rows


def months_of_period(
    timing: Timing, period: Period
) -> tuple[int, int] | None:
    """Takes the months of a report and a dasha period. Gives the places of
    its first and its last month in the list, or None if it has no month.

    A month belongs to the period that runs on its 15th, because that is the
    day on which the month was scored. So a period that begins on 20 March
    gets its first month in April.
    """
    first = None
    last = None
    for place, scored in enumerate(timing.months):
        if period.contains(scored.month.middle):
            if first is None:
                first = place
            last = place
    if first is None:
        return None
    return first, last


def coming_antardashas(
    chart: Chart, timing: Timing, now: datetime
) -> list[dict]:
    """Takes a chart, its timing and the time. Gives the antardashas that
    have not ended yet and own at least one month of the report.

    "first" and "last" are places in the list of months, for the drawing and
    the averages. "runs_now" is True for the antardasha of today.
    """
    rows = []
    for maha in chart.dasha.mahadashas:
        for antar in maha.antardashas:
            if antar.end <= now:
                continue
            places = months_of_period(timing, antar)
            if places is None:
                continue
            first, last = places
            total = 0
            inside = timing.months[first:last + 1]
            for month in inside:
                total += month.score
            rows.append({
                "maha": maha.lord, "lord": antar.lord, "first": first,
                "last": last, "start": day_text(chart, antar.start),
                "end": day_text(chart, antar.end),
                "average": one_decimal(total / len(inside)),
                # The band is read from this one: a rounded average can fall
                # on the other side of the line between two bands.
                "mean": total / len(inside),
                "runs_now": antar.start <= now,
            })
    return rows


def coming_pratyantars(chart: Chart, now: datetime, count: int) -> list[dict]:
    """Takes a chart. Gives the running and the next pratyantardashas."""
    rows = []
    for maha in chart.dasha.mahadashas:
        for antar in maha.antardashas:
            if antar.end <= now:
                continue
            for part in pratyantardashas(maha, antar, chart.dasha.year_days):
                if part.end <= now:
                    continue
                rows.append({
                    "lord": part.lord, "antar": antar.lord,
                    "maha": maha.lord,
                    "start": part.start, "end": part.end,
                    "start_text": day_text(chart, part.start),
                    "end_text": day_text(chart, part.end),
                })
                if len(rows) == count:
                    return rows
    return rows


def end_of_month(chart: Chart, month: Month) -> datetime:
    """Takes a month. Gives the first moment after it at the birth place."""
    return month_limits(chart, month)[1]


def antardasha_line(
    chart: Chart, planet: str, now: datetime, until: datetime | None
) -> str:
    """Takes a planet. Gives the line about its mahadasha or antardasha that
    runs now or begins before until (None: at any time), or "".
    """
    name = with_the(planet)
    for maha in chart.dasha.mahadashas:
        if maha.end <= now:
            continue
        if maha.lord == planet and maha.start <= now:
            return (
                f"The mahadasha of {name} runs until "
                f"{day_text(chart, maha.end)}."
            )
        for antar in maha.antardashas:
            if antar.lord != planet or antar.end <= now:
                continue
            if antar.start <= now:
                return (
                    f"The antardasha of {name} runs now, until "
                    f"{day_text(chart, antar.end)}."
                )
            if until is not None and antar.start >= until:
                return ""
            start = day_text(chart, antar.start)
            end = day_text(chart, antar.end)
            if maha.lord == planet:
                # The first part of a new mahadasha: a headline fact.
                return (
                    f"The mahadasha of {name} begins on {start}; its first "
                    f"part, {planet} in {planet}, runs until {end}."
                )
            return (
                f"The next antardasha of {name} runs from {start} to {end}, "
                f"in the mahadasha of {with_the(maha.lord)}."
            )
    return ""


def pratyantar_line(
    chart: Chart, planet: str, now: datetime, until: datetime | None,
    also: bool,
) -> str:
    """Takes a planet. Gives the line about its short period of focus (a
    pratyantardasha) that runs now or begins before until, or "".

    The line always names the planet, so it stands alone: a report may drop
    the line before it. also adds "also" after another line of the planet.
    Without until, the next 40 short periods are searched, as before.
    """
    name = start_with_name(planet)
    word = " also" if also else ""
    count = 0
    for maha in chart.dasha.mahadashas:
        if maha.end <= now:
            continue
        for antar in maha.antardashas:
            if antar.end <= now:
                continue
            for part in pratyantardashas(maha, antar, chart.dasha.year_days):
                if part.end <= now:
                    continue
                if until is not None and part.start >= until:
                    return ""
                count += 1
                if until is None and count > 40:
                    return ""
                if part.lord != planet:
                    continue
                end = day_text(chart, part.end)
                if part.start <= now:
                    return (
                        f"{name}{word} has a short period of focus (a "
                        f"pratyantardasha) now, until {end}."
                    )
                return (
                    f"{name}{word} has a short period of focus (a "
                    f"pratyantardasha) from {day_text(chart, part.start)} to "
                    f"{end}."
                )
    return ""


def start_with_name(planet: str) -> str:
    """Takes a planet. Gives it for the start of a sentence: "The Sun"."""
    if planet in ("Sun", "Moon"):
        return f"The {planet}"
    return planet


def next_times(
    chart: Chart, planet: str, now: datetime, last: Month | None = None
) -> list[str]:
    """Takes a planet. Says when its dashas run, with exact days.

    last is the last month of the report. A period is only named when it
    runs now or begins before the end of that month. The first line is the
    mahadasha or antardasha, the second the short period of focus (a
    pratyantardasha), and each line names the planet, so it stands alone.
    When neither begins in time: "No dasha period of Venus begins before
    November 2031." Without last, the old horizon is used: any antardasha,
    and the next 40 short periods.

    Empty for people over 120, for whom the cycle has ended.
    """
    if chart.dasha.at(now) is None:
        return []
    until = None
    if last is not None:
        until = end_of_month(chart, last)
    lines = []
    first = antardasha_line(chart, planet, now, until)
    if first:
        lines.append(first)
    second = pratyantar_line(chart, planet, now, until, bool(first))
    if second:
        lines.append(second)
    if not lines and last is not None:
        lines.append(
            f"No dasha period of {with_the(planet)} begins before the end "
            f"of {last}."
        )
    return lines


# --- Planets and houses at birth -------------------------------------------

def planet_facts(
    chart: Chart, name: str, now: datetime, last: Month | None = None
) -> dict:
    """Takes a planet. Gives where it stands, how it does and when it runs.

    last is the last month of the report, for the dates (see next_times).
    """
    placement = chart.planets[name]
    point = placement.point
    ruled = []
    for house in range(1, 13):
        if lord_of_house(chart, house) == name:
            ruled.append(house)
    d9_planets = {}
    for planet in calculate_navamsa(chart).planets:
        d9_planets[planet.name] = planet
    d9 = d9_planets[name]
    companions = []
    aspected_by = []
    for other in PLANET_NAMES:
        if same_sign(chart, name, other):
            companions.append(other)
        elif other != name and aspects_planet(chart, other, name):
            if name in NODES and other in NODES:
                continue  # they always face each other, in every chart
            aspected_by.append(other)
    facts = {
        "name": name, "house": placement.house, "sign": point.sign,
        "star": point.nakshatra, "pada": point.pada,
        "star_lord": point.nakshatra_lord,
        "sign_lord": SIGN_LORDS[point.sign_index], "ruled": ruled,
        "retrograde": placement.retrograde and name not in NODES,
        "combust": is_combust(placement, chart.planets["Sun"]),
        "d9_sign": SIGNS[d9.sign_index], "d9_house": d9.house,
        "same_sign_in_d9": d9.sign_index == point.sign_index,
        "condition": condition(chart, name),
        "condition_text": condition_text(chart, name),
        "times": next_times(chart, name, now, last),
        "dignity": "", "d9_dignity": "", "dignity_text": "",
        "companions": companions, "aspected_by": aspected_by,
    }
    if name not in NODES:
        level = dignity(name, point.sign_index, point.degree_in_sign)
        facts["dignity"] = level
        facts["dignity_text"] = DIGNITY_NAMES[level]
        facts["d9_dignity"] = d9_dignity(name, d9.sign_index)
    return facts


def d9_dignity(planet: str, sign_index: int) -> str:
    """Takes a planet and its sign in a divisional chart. Gives its dignity.

    A divisional chart has no degrees here, so the moolatrikona part counts as
    the planet's own sign, and the whole sign of exaltation as exalted.
    """
    level = dignity(planet, sign_index, 0)
    if level == "moolatrikona":
        return "own"
    return level


def house_facts(
    chart: Chart, house: int, points: dict, now: datetime,
    last: Month | None = None,
) -> dict:
    """Takes a house. Gives its sign, its lord, its planets and its points.

    last is the last month of the report, for the visits of the sky.
    """
    lord = lord_of_house(chart, house)
    aspecting = []
    for name in PLANET_NAMES:
        if aspects_house(chart, name, house):
            aspecting.append(name)
    return {
        "house": house, "sign": SIGNS[sign_of_house(chart, house)],
        "lord": lord, "lord_house": chart.planets[lord].house,
        "lord_sign": chart.planets[lord].point.sign,
        "planets": planets_in_house(chart, house), "aspecting": aspecting,
        "points": points[house]["points"], "level": points[house]["level"],
        "visits": house_visits(chart, house, now, last),
    }


def month_text(chart: Chart, moment: datetime) -> str:
    """Takes a moment. Gives its month at the birth place: "October 2029"."""
    return str(local_month(chart, moment))


def visits_in(
    planet: str, sign: int, now: datetime, until: datetime
) -> list[list]:
    """Takes a slow planet and a sign. Gives its visits to the sign that
    begin before until, each as a list of stays [(start, end), ...].

    Stays less than RETURN_DAYS apart are one visit: the planet left the
    sign for a few months and turned back into it. The last stay of a visit
    keeps its real end, even after until.
    """
    later = until + timedelta(days=STAY_MARGIN_DAYS)
    visits = []
    for stay in sky.stays(planet, now, later):
        if stay.sign_index != sign:
            continue
        if stay.start >= until and not (
            visits and (stay.start - visits[-1][-1][1]).days < RETURN_DAYS
        ):
            break
        if visits and (stay.start - visits[-1][-1][1]).days < RETURN_DAYS:
            visits[-1].append((stay.start, stay.end))
        else:
            visits.append([(stay.start, stay.end)])
    return visits


def visit_line(
    chart: Chart, planet: str, sign: int, visit: list, now: datetime
) -> str:
    """Takes one visit of a planet to a house. Gives it as one sentence.

    A visit with a break: "Jupiter passes through Aries, this house, from 8
    August 2029 to 31 May 2032, with a break from October 2029 to April
    2030."
    """
    start = visit[0][0]
    until = day_text(chart, visit[-1][1])
    breaks = []
    for (_, gone), (back, _) in zip(visit, visit[1:]):
        breaks.append(
            f"from {month_text(chart, gone)} to {month_text(chart, back)}"
        )
    pause = breaks_text(breaks)
    if start <= now:
        return (
            f"{planet} is passing through this house now, until {until}"
            f"{pause}."
        )
    return (
        f"{planet} passes through {SIGNS[sign]}, this house, from "
        f"{day_text(chart, start)} to {until}{pause}."
    )


def house_visits(
    chart: Chart, house: int, now: datetime, last: Month | None = None
) -> list[str]:
    """Takes a house. Says when Jupiter and Saturn pass through it.

    Every visit that begins before the end of last, the last month of the
    report, is named, with a return after a turn joined into one visit. When
    there is none: "Jupiter does not pass through this house before the end
    of November 2031." Without last the old horizon is used: 13 years for
    Jupiter and 31 for Saturn, and then nothing is said for a planet that
    does not come.
    """
    sign = sign_of_house(chart, house)
    lines = []
    for planet, years in VISIT_YEARS.items():
        if last is None:
            until = now + timedelta(days=years * 365.25)
        else:
            until = end_of_month(chart, last)
        visits = visits_in(planet, sign, now, until)
        for visit in visits:
            lines.append(visit_line(chart, planet, sign, visit, now))
        if not visits and last is not None:
            lines.append(
                f"{planet} does not pass through this house before the end "
                f"of {last}."
            )
    return lines


def choose_planets(
    chart: Chart, topic: Topic, links: dict[str, list[Link]] | None = None
) -> list[str]:
    """Takes a chart. Gives the planets that matter most for the topic.

    The lord of the main house comes first, unless the topic goes by_points.
    Then come the other planets by
    the points of their links with the topic (links, the same points that
    drive the timing), the highest first; planets of equal points in the
    order Sun to Saturn, then Rahu and Ketu. Only planets with points count,
    at most MOST_PLANETS. If fewer than FEWEST_PLANETS have points, the
    natural planets of the topic fill up the list.
    """
    if links is None:
        links = topic_links(chart, topic.rules)
    chosen = []
    if not topic.by_points:
        chosen.append(lord_of_house(chart, topic.main_house))
    ranked = sorted(
        NATURAL_ORDER,
        key=lambda name: (-link_total(links.get(name, [])),
                          NATURAL_ORDER.index(name)),
    )
    for name in ranked:
        if len(chosen) == MOST_PLANETS:
            break
        if name not in chosen and link_total(links.get(name, [])) > 0:
            chosen.append(name)
    for name in topic.rules.planets:
        if len(chosen) >= FEWEST_PLANETS:
            break
        if name not in chosen:
            chosen.append(name)
    return chosen


# --- The sky in the coming years -------------------------------------------

def slow_stays(
    chart: Chart, timing: Timing, now: datetime
) -> dict[str, list[dict]]:
    """Takes a chart. Gives the signs that the slow planets pass through."""
    first = timing.months[0].month
    begin, _ = month_limits(chart, first)
    _, end = month_limits(chart, timing.months[-1].month)
    moon = sign_of_planet(chart, "Moon")
    lagna = chart.lagna.point.sign_index
    length = (end - begin) / timedelta(days=1)
    result = {}
    for planet in SLOW_PLANETS:
        rows = []
        for stay in sky.stays(planet, begin, end):
            from_moon = count_houses(moon, stay.sign_index)
            effect = "neutral"
            if from_moon in HELPFUL_FROM_MOON[planet]:
                effect = "helps"
            elif planet != "Jupiter":
                effect = "slows"
            months = len(timing.months)
            rows.append({
                "sign": stay.sign_index, "name": SIGNS[stay.sign_index],
                "from_moon": from_moon,
                "from_lagna": count_houses(lagna, stay.sign_index),
                "effect": effect,
                "start": day_text(chart, stay.start),
                # "enters", or "goes back into" for a planet moving backwards.
                "words": sky.entry_words(planet, stay.start),
                "end": day_text(chart, stay.end),
                "starts_before": stay.start <= begin,
                "ends_after": stay.end >= end,
                "is_over": stay.end <= now,
                "from": (stay.start - begin) / timedelta(days=1) / length
                * months,
                "to": (stay.end - begin) / timedelta(days=1) / length * months,
            })
        result[planet] = rows
    return result


# --- The year ahead --------------------------------------------------------

def month_dates(
    chart: Chart, month: Month, important: list[str], parts: list[dict],
    after: datetime | None = None,
) -> list[dict]:
    """Takes a month. Gives the days in it that matter, the first one first.

    important are the planets of the topic. parts are the coming
    pratyantardashas. Each day has a "rank": with too many days, those with a
    high number are left out. Days before after (today) are left out.
    """
    start, end = month_limits(chart, month)
    lagna = chart.lagna.point.sign_index
    found = []

    def add(moment: datetime, rank: int, kind: str, **facts) -> None:
        """Keeps one day with its facts."""
        local = moment.astimezone(chart.local_time.tzinfo)
        found.append({
            "moment": moment, "day": local.day, "rank": rank, "kind": kind,
            "date": short_day(chart, moment), **facts,
        })

    for part in parts:
        if start <= part["start"] < end:
            add(part["start"], 1, "dasha", planet=part["lord"],
                antar=part["antar"], maha=part.get("maha"))
    for planet in SLOW_PLANETS[:3]:  # Ketu always changes together with Rahu
        for change in sky.sign_changes(planet, start, end):
            add(change.moment, 0, "enters", planet=planet,
                words=sky.entry_words(planet, change.moment),
                sign=SIGNS[change.sign_index],
                house=count_houses(lagna, change.sign_index))
    for planet in ("Venus", "Mars", "Mercury", "Sun"):
        rank = 4
        if planet in important:
            rank = 2
        if planet == "Sun":
            rank = 3
        for change in sky.sign_changes(planet, start, end):
            add(change.moment, rank, "enters", planet=planet,
                words=sky.entry_words(planet, change.moment),
                sign=SIGNS[change.sign_index],
                house=count_houses(lagna, change.sign_index))
    for planet in sky.TURNING:
        rank = 5
        if planet in important:
            rank = 3
        for turn in sky.turns(planet, start, end):
            add(turn.moment, rank, "turns", planet=planet,
                backwards=turn.backwards, sign=SIGNS[turn.sign_index],
                house=count_houses(lagna, turn.sign_index))
    for moon in sky.moon_days(start, end):
        add(moon.moment, 5, "moon", moon=moon.kind,
            sign=SIGNS[moon.sign_index],
            house=count_houses(lagna, moon.sign_index))

    if after is not None:
        # Days of this month that are already over are left out.
        found = [item for item in found if item["moment"] >= after]
    found.sort(key=lambda item: (item["rank"], item["moment"]))
    chosen = found[:MOST_DATES]
    chosen.sort(key=lambda item: item["moment"])
    return chosen


def first_year_month(
    chart: Chart, now: datetime, timing: Timing, year_from: Month | None
) -> Month:
    """Gives the first month of the year ahead.

    It is this month at the birth place, or the first month of the timing if
    that is later, or year_from if a report asks for it. The twelve months
    always lie inside the timing, so each one has a score.
    """
    first = local_month(chart, now)
    if year_from is not None:
        first = year_from
    timing_first = timing.months[0].month
    if timing_first - first > 0:
        first = timing_first
    latest = timing.months[-1].month + (1 - YEAR_MONTHS)
    if first - latest > 0:
        first = latest
    return first


def year_facts(
    chart: Chart, now: datetime, topic: Topic, timing: Timing,
    important: list[str], year_from: Month | None = None,
) -> list[dict]:
    """Takes a chart. Gives twelve months, from this month on.

    The theme of a month is that of the house which the Sun enters in it,
    counted from the lagna. The Sun enters one sign in each calendar month, so
    all twelve houses come once. This way of naming a month is a modern one.

    The year begins with this month at the birth place (see
    first_year_month). Days of this month that are over are left out.
    """
    first = first_year_month(chart, now, timing, year_from)
    lagna = chart.lagna.point.sign_index
    parts = coming_pratyantars(chart, now, 400)
    rows = []
    for offset in range(YEAR_MONTHS):
        month = first + offset
        start, end = month_limits(chart, month)
        entered = sky.sign_changes("Sun", start, end)[0]
        scored = timing.find(month)
        running = chart.dasha.at(month.middle.astimezone(timezone.utc))
        lords = ()
        if running:
            lords = (running[0].lord, running[1].lord)
        rows.append({
            "month": month, "house": count_houses(lagna, entered.sign_index),
            "sign": entered.sign_index, "score": scored.score,
            "level": scored.level, "lords": lords,
            "dates": month_dates(chart, month, important, parts, now),
            "is_now": month == local_month(chart, now),
        })
    return rows


def maha_changes(chart: Chart, now: datetime, timing: Timing) -> list[dict]:
    """Gives the mahadashas that begin after now and inside the months of
    the report: {"lord", "start", "month", "end_year", "age"}.

    age is the age at the start, from the birth date at the birth place.
    """
    _, until = month_limits(chart, timing.months[-1].month)
    born = chart.local_time.date()
    zone = chart.local_time.tzinfo
    rows = []
    for maha in chart.dasha.mahadashas:
        if not now < maha.start < until:
            continue
        rows.append({
            "lord": maha.lord, "start": day_text(chart, maha.start),
            "month": local_month(chart, maha.start),
            "end_year": maha.end.astimezone(zone).year,
            "age": age_on(born, maha.start.astimezone(zone).date()),
        })
    return rows


# --- All facts -------------------------------------------------------------

def book_facts(
    chart: Chart, now: datetime, topic: Topic, timing: Timing,
    links: dict[str, list[Link]] | None = None,
    year_from: Month | None = None, again: Again | None = None,
) -> dict:
    """Takes a chart, the time, a topic and its timing. Gives all facts.

    links are the points behind the timing, if a report has rules of its own.
    Each text goes on after the planet: "rules your 10th house of career".
    year_from moves the twelve month cards, for a report that wants them
    around a window instead of from today (see first_year_month).
    again works out the same timing for another chart, for the two sections
    of support.py. Without it a report has neither of them.

    "born" is the birth date at the birth place, only to work out ages; it is
    never shown. "extra_dates" is {Month: [lines]}: a report may fill it
    after this, and its lines come first under "Dates that matter".
    "plan_steps" is {Month: {"texts": [lines], "step": step}}: a report may
    fill it for the three months that begin with that month, and "Your plan
    in four steps" then shows this step in place of the topic's own.
    "plan_note" is a sentence that a report may set: it stands under the
    first lines of that plan and says for whom its steps are meant.
    "own_windows" is the list of the dates of the one or two good
    stretches, in date order, that a report with windows of its own names
    (Couple Compatibility: ["June 2027", "August to October 2029"]), for
    the answer that repeats them. None: the windows of window_roles.
    """
    last = timing.months[-1].month
    if not links:
        links = topic_links(chart, topic.rules)
    points = {}
    point_rows = []
    for item in calculate_ashtakavarga(chart).signs:
        points[item.house] = {"points": item.points, "level": item.level}
        point_rows.append({
            "house": item.house, "points": item.points,
            "sign": SIGNS[item.sign_index],
        })
    all_planets = {}
    for name in PLANET_NAMES:
        all_planets[name] = planet_facts(chart, name, now, last)
    chosen = choose_planets(chart, topic, links)
    planets = []
    for name in chosen:
        planets.append(all_planets[name])
    houses = []
    for house in topic.houses:
        houses.append(house_facts(chart, house, points, now, last))
    scores = []
    for name in SCORED_PLANETS:
        scores.append(score_planet(chart, name))
    stars = []
    for name in PLANET_NAMES:
        stars.append({
            "name": name, "longitude": chart.planets[name].point.longitude,
        })
    moon = chart.planets["Moon"].point
    lagna_lord = lord_of_house(chart, 1)
    support = []
    clock = None
    if again is not None:
        clock = clock_later(chart, timing, again)
        if topic.checked:
            support = support_facts(
                chart, timing, window_roles(timing, topic.names), links,
                topic.main_house, topic.division,
            )
    return {
        "topic": topic, "timing": timing,
        "today": local_month(chart, now),
        "day": now.astimezone(chart.local_time.tzinfo).date(),
        "today_text": day_text(chart, now),
        "lagna_sign": chart.lagna.point.sign,
        "lagna_lord": lagna_lord,
        "lagna_lord_house": chart.planets[lagna_lord].house,
        "lagna_visits": house_visits(chart, 1, now, last),
        "moon": {
            "sign": moon.sign, "star": moon.nakshatra, "pada": moon.pada,
            "star_index": moon.nakshatra_index, "lord": moon.nakshatra_lord,
            "house": chart.planets["Moon"].house,
            "strength": strength_total(chart, "Moon"),
        },
        "d9_lagna": SIGNS[calculate_navamsa(chart).lagna_sign_index],
        "planets": planets, "all_planets": all_planets,
        "houses": houses, "points": point_rows, "scores": scores,
        "stars": stars,
        "links": links,
        "running": running_periods(chart, now),
        "antardashas": coming_antardashas(chart, timing, now),
        "pratyantars": coming_pratyantars(chart, now, 6),
        "slow": slow_stays(chart, timing, now),
        "year": year_facts(chart, now, topic, timing, chosen, year_from),
        "year_from": year_from,
        "born": chart.local_time.date(),
        "maha_changes": maha_changes(chart, now, timing),
        "extra_dates": {}, "plan_steps": {}, "plan_note": "",
        "own_windows": None,
        "support": support, "clock": clock,
        "shadbala": shadbala_facts(chart),
    }
