"""Scores the coming months for one topic, such as money or a new home.

It works like the career report, for any topic. A topic names its houses and
its natural planets (TopicRules). Then:

1. Each planet earns points for its links to the topic (topic_links).
2. Each month gets 0 to 10 points: up to 5 for the links of the two running
   dasha lords, up to 2 for their condition, and small amounts for where
   Jupiter and Saturn pass.
3. The best, the second and the slowest six months are read from those scores.

The rules are the usual ones: a house works through its lord, the planets in
it and the planets that aspect it (Brihat Parashara Hora Shastra 11.14-16), a
planet gives its results in its dasha (chapter 47), and Jupiter and Saturn are
read from the Moon (Phaladeepika 26.2 and 26.22-23). The points are our own
weighting. Rahu and Ketu in the sky are shown with their dates but give no
points, because the old texts differ about them.
"""

from dataclasses import dataclass
from datetime import datetime

from .chart import Chart
from .chart_rules import (
    aspects_house, condition, lord_of_house, reaches_sign, same_sign,
    sign_of_house, sign_of_planet, sign_on_date,
)
from .constants import PLANET_NAMES, SIGN_LORDS
from .planet_rules import count_houses
from .question_strength import SCORED_PLANETS
from .spouse_timing import NODES, Link, Month, ordinal

MONTHS = 60
WINDOW = 6  # months
GAP = 6  # months between the best and the second window

# --- Points for a planet's links to the topic ---
SITS_IN_MAIN = 3
SITS_WITH_MAIN_LORD = 2
ASPECTS_MAIN = 1

# --- Points for a month ---
DASHA_MOST = 5
MAHADASHA_SHARE = 0.4
ANTARDASHA_SHARE = 0.6
CONDITION_POINTS = {"strong": 2, "medium": 1, "weak": 0}
# Houses counted from the Moon (Phaladeepika 26.2 and 26.22-23).
JUPITER_HELPS = (2, 5, 7, 9, 11)
SATURN_HELPS = (3, 6, 11)
SATURN_SLOWS = (12, 1, 2, 4, 8)
MOON_TRANSIT_POINTS = 1
TOUCH_POINTS = 0.5  # over the main house or its lord; modern practice

GOOD_FROM = 5.5
STEADY_FROM = 2.5


@dataclass(frozen=True)
class TopicRules:
    """The houses and planets that stand for a topic."""

    # {house: (points for its lord, what it stands for)}. The first one is the
    # main house: "rules your 4th house of home".
    houses: dict[int, tuple[float, str]]
    # {planet: (points, why)}: "is the planet of wealth and good advice".
    planets: dict[str, tuple[float, str]]

    @property
    def main_house(self) -> int:
        """The house that counts most."""
        return next(iter(self.houses))


@dataclass(frozen=True)
class ScoredMonth:
    """One month with its support for the topic."""

    month: Month
    score: float  # 0 to 10
    level: str  # "good", "steady" or "careful"


@dataclass(frozen=True)
class Stretch:
    """Some months in a row."""

    start: Month
    end: Month  # inclusive
    first: int  # its place in the list of months, 0 for the first one
    length: int
    average: float

    @property
    def dates(self) -> str:
        """Such as "June 2030 to November 2030"."""
        return f"{self.start} to {self.end}"


@dataclass(frozen=True)
class Timing:
    """The months of a report and the windows found in them."""

    months: tuple[ScoredMonth, ...]
    best: Stretch
    second: Stretch
    careful: Stretch

    def find(self, month: Month) -> ScoredMonth | None:
        """Takes a month. Gives its score, or None if it is too far away."""
        place = month - self.months[0].month
        if 0 <= place < len(self.months):
            return self.months[place]
        return None


def one_decimal(average: float) -> float:
    """Takes an average. Gives it with one decimal, as every page shows it.

    5.47 gives 5.4, not 5.5: a printed 5.5 always counts as supportive, so
    an average under GOOD_FROM never looks as if it had reached it.
    """
    shown = round(average, 1)
    if average < GOOD_FROM - 1e-6 and shown >= GOOD_FROM:
        return round(GOOD_FROM - 0.1, 1)
    return shown


def level_of(score: float) -> str:
    """Takes a score, 0 to 10. Gives "good", "steady" or "careful"."""
    if score >= GOOD_FROM:
        return "good"
    if score >= STEADY_FROM:
        return "steady"
    return "careful"


# --- Links between planets and the topic -----------------------------------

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
    if they sit alone (Brihat Parashara Hora Shastra 34.16, adapted).
    """
    best = ""
    for name in SCORED_PLANETS:
        if not same_sign(chart, name, node):
            continue
        if not best or link_total(links[name]) > link_total(links[best]):
            best = name
    if best:
        return best, "which shares its sign"
    return SIGN_LORDS[sign_of_planet(chart, node)], "the lord of its sign"


def topic_links(chart: Chart, rules: TopicRules) -> dict[str, list[Link]]:
    """Takes a chart and a topic. Gives each planet's links, with points.

    The text of a link goes on after the name of the planet, such as "rules
    your 4th house of home".
    """
    links = {}
    for name in PLANET_NAMES:
        links[name] = []

    for house, (points, meaning) in rules.houses.items():
        links[lord_of_house(chart, house)].append(Link(
            points, f"rules your {ordinal(house)} house of {meaning}"
        ))

    main = rules.main_house
    main_lord = lord_of_house(chart, main)
    for name in PLANET_NAMES:
        if chart.planets[name].house == main:
            links[name].append(Link(
                SITS_IN_MAIN, f"sits in your {ordinal(main)} house"
            ))
        elif aspects_house(chart, name, main):
            links[name].append(Link(
                ASPECTS_MAIN, f"aspects your {ordinal(main)} house"
            ))
        if same_sign(chart, name, main_lord):
            links[name].append(Link(
                SITS_WITH_MAIN_LORD, f"sits with your {ordinal(main)} lord"
            ))

    for name, (points, why) in rules.planets.items():
        links[name].append(Link(points, why))

    for node in NODES:
        acts_for, reason = node_acts_for(chart, links, node)
        points = link_total(links[acts_for]) / 2
        if points:
            name = acts_for
            if acts_for in ("Sun", "Moon"):
                name = f"the {acts_for}"
            links[node].append(Link(points, f"acts for {name}, {reason}"))
    return links


# --- Months ----------------------------------------------------------------

def transit_points(
    chart: Chart, planet: str, moment: datetime, main_house: int
) -> float:
    """Takes Jupiter or Saturn and a date. Gives its points for the topic."""
    sky_sign = sign_on_date(planet, moment)
    from_moon = count_houses(sign_of_planet(chart, "Moon"), sky_sign)
    points = 0
    if planet == "Jupiter":
        if from_moon in JUPITER_HELPS:
            points += MOON_TRANSIT_POINTS
    elif from_moon in SATURN_HELPS:
        points += MOON_TRANSIT_POINTS
    elif from_moon in SATURN_SLOWS:
        points -= MOON_TRANSIT_POINTS

    main_lord = lord_of_house(chart, main_house)
    for target in (
        sign_of_house(chart, main_house), sign_of_planet(chart, main_lord)
    ):
        if sky_sign == target or reaches_sign(planet, sky_sign, target):
            return points + TOUCH_POINTS
    return points


def local_month(chart: Chart, moment: datetime) -> Month:
    """Takes a chart and a moment. Gives the month of that moment at the birth
    place, such as December 2026.

    Near the turn of a month the month in UTC can be another one: 1 January
    at 01:30 in India is still 31 December in UTC.
    """
    local = moment.astimezone(chart.local_time.tzinfo)
    return Month(local.year, local.month)


def score_months(
    chart: Chart, now: datetime, rules: TopicRules, count: int = MONTHS
) -> list[ScoredMonth]:
    """Takes a chart, a moment and a topic. Gives the score of each month,
    beginning with the month of that moment.

    The month is read in the time zone of the moment as it is given. So give
    the time at the birth place, as topic_timing does, or the first month can
    be one that is already over there.
    """
    links = topic_links(chart, rules)
    totals = {}
    for name in PLANET_NAMES:
        totals[name] = link_total(links[name])
    best = max(totals.values())

    months = []
    for offset in range(count):
        month = Month(now.year, now.month) + offset
        score = 0
        running = chart.dasha.at(month.middle)
        if running:
            shares = (MAHADASHA_SHARE, ANTARDASHA_SHARE)
            for period, share in zip(running, shares):
                lord = period.lord
                score += DASHA_MOST * share * totals[lord] / best
                score += share * CONDITION_POINTS[condition(chart, lord)]
        for planet in ("Jupiter", "Saturn"):
            score += transit_points(
                chart, planet, month.middle, rules.main_house
            )
        # One decimal, so that the level always fits the number on the page.
        score = round(max(0, min(10, score)), 1)
        months.append(ScoredMonth(month, score, level_of(score)))
    return months


def make_stretch(months: list[ScoredMonth], first: int, length: int) -> Stretch:
    """Takes the months, a place in them and a length. Gives that stretch."""
    inside = months[first:first + length]
    total = 0
    for month in inside:
        total += month.score
    return Stretch(
        inside[0].month, inside[-1].month, first, length,
        one_decimal(total / length),
    )


def find_timing(months: list[ScoredMonth]) -> Timing:
    """Takes scored months. Gives the best, second and slowest six of them.

    Of equal stretches the earliest one is taken. The second one lies at least
    six months away from the best. The slowest one never overlaps with either.
    """
    sums = []
    for start in range(len(months) - WINDOW + 1):
        total = 0
        for month in months[start:start + WINDOW]:
            total += month.score
        sums.append(round(total, 1))

    best = sums.index(max(sums))
    second = None
    for start, total in enumerate(sums):
        if abs(start - best) < WINDOW + GAP:
            continue
        if second is None or total > sums[second]:
            second = start
    careful = None
    for start, total in enumerate(sums):
        if abs(start - best) < WINDOW or abs(start - second) < WINDOW:
            continue
        if careful is None or total < sums[careful]:
            careful = start
    return Timing(
        tuple(months),
        make_stretch(months, best, WINDOW),
        make_stretch(months, second, WINDOW),
        make_stretch(months, careful, WINDOW),
    )


def topic_timing(chart: Chart, now: datetime, rules: TopicRules) -> Timing:
    """Takes a chart, the time and a topic. Gives its months and windows.

    The months begin with this month at the birth place, the month that the
    chapters call today.
    """
    local_now = now.astimezone(chart.local_time.tzinfo)
    months = score_months(chart, local_now, rules)
    return find_timing(months)
