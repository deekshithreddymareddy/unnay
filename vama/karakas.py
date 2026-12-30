"""The Atmakaraka, the Karakamsha and the Darakaraka, three ideas of the
Jaimini tradition.

Atmakaraka means "planet of the soul". It is the planet that has gone furthest
through its sign, whatever the sign is (Brihat Parashara Hora Shastra 32.3-8,
Jaimini Sutras 1.1). The Karakamsha is its sign in the navamsa, D9 (33.1).
The Darakaraka, "planet of the spouse", is the last one of the same ranking.

Schools differ on how many planets take part. Brihat Parashara Hora Shastra
32.1-2 names the seven planets from the Sun to Saturn, and says that some add
Rahu. We use the seven. Rahu moves backwards, so the eight-planet school counts
its degrees from the end of the sign. The answer tells if that school would
name Rahu, so that the page can say so.
"""

from dataclasses import dataclass

from .chart import Chart
from .constants import PLANET_NAMES
from .kala_sarpa import SEVEN_PLANETS
from .navamsa import navamsa_sign_index

# The Moon moves about half a degree in an hour. If it is this close to the
# first place, a birth time that is half an hour off could change the result.
MOON_IS_CLOSE = 0.25  # degrees


@dataclass(frozen=True)
class KarakaRow:
    """One planet and how far it has gone through its sign."""

    planet: str
    degree: float  # 0 to 30


@dataclass(frozen=True)
class Atmakaraka:
    """The planet of the soul, and how clear the result is."""

    # Nearly always one planet. Two have the same place only if they are equal
    # to the second of arc (Brihat Parashara Hora Shastra 32.13-17).
    planets: tuple[str, ...]
    ranking: tuple[KarakaRow, ...]  # all seven, the furthest one first
    rahu_degree: float  # counted from the end of its sign
    rahu_would_win: bool  # in the school that counts eight planets
    moon_is_close: bool  # the birth time has to be exact for this result

    @property
    def planet(self) -> str:
        """The first one, for places where only one can stand."""
        return self.planets[0]


@dataclass(frozen=True)
class Darakaraka:
    """The planet of the spouse, and how clear the result is."""

    planets: tuple[str, ...]  # more than one only if equal to the second
    ranking: tuple[KarakaRow, ...]  # all seven, the furthest one first
    rahu_would_win: bool  # in the school that counts eight planets
    moon_is_close: bool  # the birth time has to be exact for this result

    @property
    def planet(self) -> str:
        """The last one, for places where only one can stand."""
        return self.planets[-1]


@dataclass(frozen=True)
class Karakamsha:
    """The sign of the Atmakaraka in D9, and the planets beside it there."""

    sign_index: int  # 0 = Aries
    companions: tuple[str, ...]


def arc_seconds(degree: float) -> int:
    """Takes degrees. Gives full seconds of arc, which the old text compares.

    The tiny amount added keeps a number such as 12.5 from slipping below its
    second because of how a computer stores it.
    """
    return int(degree * 3600 + 1e-6)


def rank_planets(chart: Chart) -> list[KarakaRow]:
    """Takes a chart. Gives the seven planets, the furthest one first."""
    ranking = []
    for name in SEVEN_PLANETS:
        degree = chart.planets[name].point.longitude % 30
        ranking.append(KarakaRow(name, degree))
    ranking.sort(key=lambda row: -row.degree)
    return ranking


def equal_to(ranking: list[KarakaRow], place: KarakaRow) -> tuple[str, ...]:
    """Gives the planets at the same second of arc as one of them."""
    wanted = arc_seconds(place.degree)
    found = []
    for row in ranking:
        if arc_seconds(row.degree) == wanted:
            found.append(row.planet)
    return tuple(found)


def rahu_counted_back(chart: Chart) -> float:
    """Gives Rahu's degrees from the end of its sign."""
    return 30 - chart.planets["Rahu"].point.longitude % 30


def find_atmakaraka(chart: Chart) -> Atmakaraka:
    """Takes a chart. Gives its Atmakaraka among the seven planets."""
    ranking = rank_planets(chart)
    rahu_degree = rahu_counted_back(chart)
    gap = ranking[0].degree - ranking[1].degree
    moon_in_front = "Moon" in (ranking[0].planet, ranking[1].planet)
    return Atmakaraka(
        planets=equal_to(ranking, ranking[0]),
        ranking=tuple(ranking),
        rahu_degree=rahu_degree,
        rahu_would_win=rahu_degree > ranking[0].degree,
        moon_is_close=moon_in_front and gap < MOON_IS_CLOSE,
    )


def find_darakaraka(chart: Chart) -> Darakaraka:
    """Takes a chart. Gives its Darakaraka among the seven planets.

    The Moon can lose or take the last place in half an hour in two ways: it
    is next to another planet there, or it is about to enter a new sign and
    would start again at 0 degrees.
    """
    ranking = rank_planets(chart)
    last = ranking[-1]
    gap = ranking[-2].degree - last.degree
    moon_is_near = "Moon" in (last.planet, ranking[-2].planet)
    moon = chart.planets["Moon"].point.longitude % 30
    turns_soon = moon > 30 - MOON_IS_CLOSE or moon < MOON_IS_CLOSE
    return Darakaraka(
        planets=equal_to(ranking, last),
        ranking=tuple(ranking),
        rahu_would_win=rahu_counted_back(chart) < last.degree,
        moon_is_close=(moon_is_near and gap < MOON_IS_CLOSE) or turns_soon,
    )


def find_karakamsha(chart: Chart, atmakaraka: str) -> Karakamsha:
    """Takes a chart and its Atmakaraka. Gives its sign in D9.

    The companions are all other planets in that sign of D9, with Rahu and
    Ketu. Some modern schools read this sign in the birth chart. We stay in D9.
    """
    longitude = chart.planets[atmakaraka].point.longitude
    sign = navamsa_sign_index(longitude)
    companions = []
    for name in PLANET_NAMES:
        if name == atmakaraka:
            continue
        if navamsa_sign_index(chart.planets[name].point.longitude) == sign:
            companions.append(name)
    return Karakamsha(sign, tuple(companions))
