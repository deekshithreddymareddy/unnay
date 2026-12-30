"""The D2 (Hora) chart: every sign is cut into two halves of 15 degrees.

Rule: in an odd sign (Aries, Gemini and so on) the first half is the Sun's hora
and the second half the Moon's. In an even sign it is the other way round.
Four old books agree on it: Brihat Parashara Hora Shastra 6.5-6, Phaladeepika
3.4, Brihat Jataka 1.11 and Saravali 3.14. Other ways to draw a D2 exist, but
no verse was found for them.

The verses name only the Sun and the Moon. Writing the two halves as Leo and
Cancer is a custom. So a D2 of this kind has two signs, and no houses, lords or
aspects are read in it.
"""

from dataclasses import dataclass

from .chart import Chart
from .constants import SIGNS

HALF = 15  # degrees in one hora
SUN = "Sun"
MOON = "Moon"
SIGN_OF_HORA = {SUN: SIGNS.index("Leo"), MOON: SIGNS.index("Cancer")}

# In which hora a planet does well (Brihat Parashara Hora Shastra 7.13-16).
# Rahu and Ketu are not named there, so they are shown but not judged.
DOES_WELL_IN = {
    "Sun": (SUN,), "Mars": (SUN,), "Jupiter": (SUN,),
    "Moon": (MOON,), "Venus": (MOON,), "Saturn": (MOON,),
    "Mercury": (SUN, MOON),
}


@dataclass(frozen=True)
class HoraPlacement:
    """One planet in the D2 chart."""

    name: str
    hora: str  # "Sun" or "Moon"
    sign_index: int  # 4 for Leo, 3 for Cancer
    does_well: bool | None  # None for Rahu and Ketu


@dataclass(frozen=True)
class Hora:
    """The D2 chart: the hora of the lagna and of all nine planets."""

    lagna: str  # "Sun" or "Moon"
    planets: tuple[HoraPlacement, ...]

    def in_hora(self, hora: str) -> list[str]:
        """Takes "Sun" or "Moon". Gives the planets in that half, of nine."""
        names = []
        for planet in self.planets:
            if planet.hora == hora:
                names.append(planet.name)
        return names

    def doing_well(self) -> list[str]:
        """Gives the planets, of the seven, that are in a hora they like."""
        names = []
        for planet in self.planets:
            if planet.does_well:
                names.append(planet.name)
        return names


def hora_of(longitude: float) -> str:
    """Takes a sidereal longitude. Gives its hora, "Sun" or "Moon".

    Exactly 15 degrees belongs to the second half.
    """
    # The whole circle has 24 halves. The sign and the half both come from this
    # one number, so they can never disagree at a boundary.
    half_in_zodiac = int(longitude / HALF) % 24
    sign = half_in_zodiac // 2
    is_first_half = half_in_zodiac % 2 == 0
    # Aries is 0, so the odd signs of the books have even numbers here.
    is_odd_sign = sign % 2 == 0
    if is_odd_sign == is_first_half:
        return SUN
    return MOON


def calculate_hora(chart: Chart) -> Hora:
    """Takes a birth chart. Gives its D2 chart."""
    planets = []
    for planet in chart.planets.values():
        hora = hora_of(planet.point.longitude)
        does_well = None
        if planet.name in DOES_WELL_IN:
            does_well = hora in DOES_WELL_IN[planet.name]
        planets.append(HoraPlacement(
            name=planet.name, hora=hora, sign_index=SIGN_OF_HORA[hora],
            does_well=does_well,
        ))
    return Hora(hora_of(chart.lagna.point.longitude), tuple(planets))
