"""Find when a chart most favours meeting a spouse.

The rules are the usual Parashari ones for marriage timing:

1. Each planet earns points for its links to marriage (marriage_links).
2. Each coming month is scored by the planets whose dasha is running, plus
   Jupiter and Saturn passing over or aspecting the marriage points.
3. Each month also has zero to four signals: mahadasha lord, antardasha lord,
   Jupiter and Saturn. A six-month stretch is rated by the number of signals
   that act together in most of its months. The one with the most signals,
   then the highest score, is the main window. The next best that is clearly
   separate from it is the second window.

The points are our own weighting of those rules. They are plain numbers so
that an astrologer can review and change them.
"""

from dataclasses import dataclass
from datetime import datetime, timezone

from . import ephemeris
from .chart import Chart
from .constants import SIGN_LORDS

HORIZON_MONTHS = 84
WINDOW_MONTHS = 6
GAP_MONTHS = 6  # between the two windows
MOST_MONTHS = 4  # of the six

# Houses a planet aspects, counted from its own position as 1.
ASPECTS = {"Mars": (4, 7, 8), "Jupiter": (5, 7, 9), "Saturn": (3, 7, 10)}
DEFAULT_ASPECTS = (7,)
NODES = ("Rahu", "Ketu")

HOUSE_LORD_POINTS = {
    7: (4, "marriage"),
    2: (2, "family"),
    5: (2, "romance"),
    11: (2, "hopes fulfilled"),
}

# A dasha lord with at least this many points counts as clearly supportive.
CLEAR_LINK = 3

MAHADASHA_SHARE, ANTARDASHA_SHARE = 0.4, 0.6
DASHA_MAX = 10.0
# Points when the planet reaches the 7th house, and one of the other points.
TRANSIT_POINTS = {"Jupiter": (2.0, 1.0), "Saturn": (1.5, 0.5)}


@dataclass(frozen=True)
class Link:
    points: float
    text: str


@dataclass(frozen=True)
class Month:
    year: int
    month: int

    @property
    def middle(self) -> datetime:
        return datetime(self.year, self.month, 15, tzinfo=timezone.utc)

    def __add__(self, months: int) -> "Month":
        index = self.year * 12 + self.month - 1 + months
        return Month(index // 12, index % 12 + 1)

    def __sub__(self, other: "Month") -> int:
        return (self.year - other.year) * 12 + self.month - other.month

    def __str__(self) -> str:
        return f"{self.middle:%B %Y}"


@dataclass(frozen=True)
class MonthScore:
    month: Month
    score: float
    signals: int  # 0 to 4
    lords: tuple[str, str] | None  # mahadasha, antardasha
    transits: dict[str, str]  # planet -> what it does this month


@dataclass(frozen=True)
class Window:
    start: Month
    end: Month  # inclusive
    score: float
    signals: int  # 0 to 4

    @property
    def strength(self) -> str:
        return {4: "strong", 3: "good"}.get(self.signals, "moderate")

    @property
    def label(self) -> str:
        return f"{self.start} to {self.end}"


@dataclass(frozen=True)
class SpouseTiming:
    first_month: Month  # of the months that were searched
    main: Window
    second: Window
    quietest: Window


def _sign_from(sign_index: int, house: int) -> int:
    return (sign_index + house - 1) % 12


def _aspected_signs(planet: str, sign_index: int) -> set[int]:
    if planet in NODES:
        return set()
    return {
        _sign_from(sign_index, house)
        for house in ASPECTS.get(planet, DEFAULT_ASPECTS)
    }


def marriage_links(chart: Chart) -> dict[str, list[Link]]:
    """Why each planet can bring marriage in its dasha, and how strongly."""
    lagna = chart.lagna.point.sign_index
    moon = chart.planets["Moon"].point.sign_index
    seventh_sign = _sign_from(lagna, 7)
    seventh_lord = SIGN_LORDS[seventh_sign]
    lord_sign = chart.planets[seventh_lord].point.sign_index

    links: dict[str, list[Link]] = {name: [] for name in chart.planets}
    links["Venus"].append(Link(3, "Venus is the planet of love and marriage"))
    links["Jupiter"].append(
        Link(2, "Jupiter is the planet that blesses marriage")
    )
    for house, (points, meaning) in HOUSE_LORD_POINTS.items():
        lord = SIGN_LORDS[_sign_from(lagna, house)]
        links[lord].append(
            Link(points, f"{lord} rules your {ordinal(house)} house ({meaning})")
        )
    moon_lord = SIGN_LORDS[_sign_from(moon, 7)]
    links[moon_lord].append(
        Link(2, f"{moon_lord} rules the 7th house counted from your Moon")
    )

    for name, placement in chart.planets.items():
        sign = placement.point.sign_index
        if sign == seventh_sign:
            links[name].append(Link(3, f"{name} sits in your 7th house"))
        elif seventh_sign in _aspected_signs(name, sign):
            links[name].append(Link(1, f"{name} aspects your 7th house"))
        if name != seventh_lord and sign == lord_sign:
            links[name].append(
                Link(2, f"{name} sits with your 7th lord, {seventh_lord}")
            )

    # Rahu and Ketu have no signs of their own and act for their sign's lord.
    for node in NODES:
        lord = SIGN_LORDS[chart.planets[node].point.sign_index]
        points = sum(link.points for link in links[lord]) / 2
        if points:
            links[node].append(
                Link(points, f"{node} acts for {lord}, the lord of its sign")
            )
    return links


def ordinal(number: int) -> str:
    """Takes a number. Gives "1st", "11th" or "22nd"."""
    ending = "th"
    if number % 100 not in (11, 12, 13):
        ending = {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return f"{number}{ending}"


def _transit(
    planet: str, sign: int, seventh_sign: int, others: dict[int, str]
) -> tuple[float, str | None]:
    """Points and description for a planet passing through a sign."""
    main_points, other_points = TRANSIT_POINTS[planet]
    touched = _aspected_signs(planet, sign)
    if sign == seventh_sign:
        score, text = main_points, f"{planet} passes through your 7th house"
    elif seventh_sign in touched:
        score, text = main_points, f"{planet} aspects your 7th house"
    else:
        score, text = 0.0, None
    for other, name in others.items():
        if other == sign or other in touched:
            score += other_points
            verb = "passes through" if other == sign else "aspects"
            text = text or f"{planet} {verb} {name}"
    return score, text


def score_months(chart: Chart, now: datetime) -> list[MonthScore]:
    points = {
        name: sum(link.points for link in links)
        for name, links in marriage_links(chart).items()
    }
    best = max(points.values())

    seventh_sign = _sign_from(chart.lagna.point.sign_index, 7)
    lord = SIGN_LORDS[seventh_sign]
    # with_the of planet_rules.py cannot be used: it imports this module.
    lord_name = f"the {lord}" if lord in ("Sun", "Moon") else lord
    others = {
        _sign_from(chart.planets["Moon"].point.sign_index, 7):
            "the 7th house counted from your Moon",
        chart.planets[lord].point.sign_index:
            f"the sign of your 7th lord, {lord_name}",
    }
    others.pop(seventh_sign, None)

    # The month at the birth place, not in UTC: near the turn of a month
    # the two can differ.
    local = now.astimezone(chart.local_time.tzinfo)
    scores = []
    for offset in range(1, HORIZON_MONTHS + 1):
        month = Month(local.year, local.month) + offset
        running = chart.dasha.at(month.middle)
        score, signals, lords = 0.0, 0, None
        if running:
            lords = (running[0].lord, running[1].lord)
            score = DASHA_MAX / best * (
                MAHADASHA_SHARE * points[lords[0]]
                + ANTARDASHA_SHARE * points[lords[1]]
            )
            signals = sum(points[lord] >= CLEAR_LINK for lord in lords)
        transits = {}
        for planet in TRANSIT_POINTS:
            sign = int(ephemeris.sidereal_longitude(
                ephemeris.julian_day(month.middle), planet
            ) // 30)
            extra, text = _transit(planet, sign, seventh_sign, others)
            score += extra
            if text:
                transits[planet] = text
        signals += len(transits)
        scores.append(MonthScore(month, score, signals, lords, transits))
    return scores


def make_window(months: list[MonthScore]) -> Window:
    """Takes the six months of a window. Gives its signals and its score."""
    return Window(
        start=months[0].month,
        end=months[-1].month,
        # Rounded so that equal stretches tie.
        score=round(sum(m.score for m in months) / len(months), 6),
        # The number that MOST_MONTHS of the months reach.
        signals=sorted((m.signals for m in months), reverse=True)[
            MOST_MONTHS - 1
        ],
    )


def find_windows(chart: Chart, now: datetime) -> SpouseTiming:
    """The two best six-month windows in the next seven years, and the quietest."""
    scores = score_months(chart, now)
    windows = [
        make_window(scores[start:start + WINDOW_MONTHS])
        for start in range(len(scores) - WINDOW_MONTHS + 1)
    ]

    def rank(index: int) -> tuple[int, float]:
        return windows[index].signals, windows[index].score

    # max() keeps the first of equals, so the earlier window wins a tie.
    first = max(range(len(windows)), key=rank)
    apart = WINDOW_MONTHS + GAP_MONTHS
    second = max(
        (i for i in range(len(windows)) if abs(i - first) >= apart), key=rank
    )
    quietest = min(range(len(windows)), key=rank)
    return SpouseTiming(
        scores[0].month, windows[first], windows[second], windows[quietest]
    )
