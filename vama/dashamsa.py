"""The D10 (Dashamsa) chart: every sign is cut into ten equal parts.

Rule: Brihat Parashara Hora Shastra 6.13-14. In an odd sign (Aries, Gemini and
so on) the ten parts are counted from the sign itself. In an even sign they are
counted from the 9th sign from it.
"""

from dataclasses import dataclass

from .chart import Chart

PART = 3  # degrees in one part


@dataclass(frozen=True)
class DashamsaPlacement:
    name: str
    sign_index: int  # sign in D10, 0 = Aries and 11 = Pisces
    house: int  # 1 to 12, counted from the D10 lagna
    retrograde: bool


@dataclass(frozen=True)
class Dashamsa:
    lagna_sign_index: int
    planets: tuple[DashamsaPlacement, ...]


def dashamsa_sign_index(longitude: float) -> int:
    """Takes a sidereal longitude. Gives its sign in D10, 0 to 11."""
    # The whole circle has 120 parts. Both numbers come from one, so the sign
    # and the part can never disagree at a boundary.
    part_in_zodiac = int(longitude / PART) % 120
    sign = part_in_zodiac // 10
    part = part_in_zodiac % 10
    # Aries is 0, so the odd signs of the books have even numbers here.
    is_odd_sign = sign % 2 == 0
    if is_odd_sign:
        first_sign = sign
    else:
        first_sign = sign + 8
    return (first_sign + part) % 12


def calculate_dashamsa(chart: Chart) -> Dashamsa:
    """Takes a birth chart. Gives the D10 lagna and planets."""
    lagna_sign = dashamsa_sign_index(chart.lagna.point.longitude)
    planets = []
    for planet in chart.planets.values():
        sign = dashamsa_sign_index(planet.point.longitude)
        planets.append(DashamsaPlacement(
            name=planet.name,
            sign_index=sign,
            house=(sign - lagna_sign) % 12 + 1,
            retrograde=planet.retrograde,
        ))
    return Dashamsa(lagna_sign, tuple(planets))
