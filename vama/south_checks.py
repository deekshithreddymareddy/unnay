"""Two checks that families in Kerala and Tamil Nadu ask for besides the ten
poruthams: Papasamyam and Dasa Sandhi. Both read the whole charts, not only
the two Moons.

Papasamyam means "equal papa". The planets that the books call papa (Mars,
Saturn, the Sun and Rahu) are counted in the houses 1, 2, 4, 7, 8 and 12 of
both charts, and custom asks that the groom's sum is not lower than the
bride's. We found no old book with a table of points for it. The count here is
the one that three independent sites describe in the same way (read on
25 December 2026: roxyapi.com, kundlivala.com and rasilagnam.com, which gives
the Sun half a point and adds Ketu): a full point from the lagna, half a point
from the Moon and a quarter from Venus. The houses are those of Mangal dosha
(vama/manglik.py), which is why the count is seen as its wider form.

Dasa Sandhi means the seam between two dashas. Custom asks that the
mahadashas of the two people do not change close to each other: within six
months, and in Kerala often within a year, looking 30 years ahead. This is
custom too, and sites that describe it name no verse.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

from .chart import Chart

PAPA_PLANETS = ("Mars", "Saturn", "Sun", "Rahu")
PAPA_HOUSES = (1, 2, 4, 7, 8, 12)
# Where the houses are counted from, and the points of one planet.
PAPA_STARTS = (("Lagna", 1.0), ("Moon", 0.5), ("Venus", 0.25))
MOST_PAPA = len(PAPA_PLANETS) * sum(points for _, points in PAPA_STARTS)

SANDHI_YEARS = 30
NEAR_DAYS = 183  # six months
WIDE_DAYS = 365  # the wider rule of a year


@dataclass(frozen=True)
class PapaRow:
    """The count from one starting point: the planets that stand in one of
    PAPA_HOUSES with their houses, and their points."""

    start: str  # "Lagna", "Moon" or "Venus"
    placed: tuple[tuple[str, int], ...]
    points: float


@dataclass(frozen=True)
class Seam:
    """Two changes of mahadasha, one in each chart, and the days between."""

    first: datetime
    first_lords: tuple[str, str]  # the one that ends, the one that begins
    second: datetime
    second_lords: tuple[str, str]
    days: int


def papa_rows(chart: Chart) -> list[PapaRow]:
    """Takes a chart. Gives the three counts of Papasamyam."""
    rows = []
    for start, points in PAPA_STARTS:
        place = chart.lagna if start == "Lagna" else chart.planets[start]
        first = place.point.sign_index
        placed = []
        for name in PAPA_PLANETS:
            sign = chart.planets[name].point.sign_index
            house = (sign - first) % 12 + 1
            if house in PAPA_HOUSES:
                placed.append((name, house))
        rows.append(PapaRow(start, tuple(placed), points * len(placed)))
    return rows


def papa_total(chart: Chart) -> float:
    """Takes a chart. Gives its sum, from 0 to MOST_PAPA."""
    return sum(row.points for row in papa_rows(chart))


def is_balanced(groom: Chart, bride: Chart) -> bool:
    """Tells if the custom is met: the groom's sum is not the lower one."""
    return papa_total(groom) >= papa_total(bride)


def maha_changes(chart: Chart, start: datetime, end: datetime
                 ) -> list[tuple[datetime, tuple[str, str]]]:
    """Takes a chart and two moments. Gives each change of mahadasha between
    them, with the lord that ends and the lord that begins."""
    periods = chart.dasha.mahadashas
    return [
        (after.start, (before.lord, after.lord))
        for before, after in zip(periods, periods[1:])
        if start <= after.start < end
    ]


def nearest_seam(first: Chart, second: Chart, now: datetime) -> Seam | None:
    """Takes two charts and the time. Gives the two changes of the coming
    SANDHI_YEARS that lie closest together, or None if one of the two has no
    change in that time."""
    end = now + timedelta(days=SANDHI_YEARS * 365.25)
    seams = []
    for day, lords in maha_changes(first, now, end):
        for other_day, other_lords in maha_changes(second, now, end):
            seams.append(Seam(day, lords, other_day, other_lords,
                              abs(other_day - day).days))
    return min(seams, key=lambda seam: (seam.days, seam.first), default=None)
