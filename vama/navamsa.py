"""The D9 (Navamsa) chart: every sign is cut into nine equal parts."""

from dataclasses import dataclass

from .chart import Chart


@dataclass(frozen=True)
class NavamsaPlacement:
    name: str
    sign_index: int  # sign in D9, 0 = Aries and 11 = Pisces
    house: int  # 1 to 12, counted from the D9 lagna
    retrograde: bool


@dataclass(frozen=True)
class Navamsa:
    lagna_sign_index: int
    planets: tuple[NavamsaPlacement, ...]


def navamsa_sign_index(longitude: float) -> int:
    """Takes a sidereal longitude in degrees. Gives its sign in D9, 0 to 11."""
    return int(longitude * 9 / 30) % 12


def calculate_navamsa(chart: Chart) -> Navamsa:
    """Takes a birth chart. Gives the D9 lagna and planets."""
    lagna_sign = navamsa_sign_index(chart.lagna.point.longitude)
    planets = []
    for planet in chart.planets.values():
        sign = navamsa_sign_index(planet.point.longitude)
        planets.append(NavamsaPlacement(
            name=planet.name,
            sign_index=sign,
            house=(sign - lagna_sign) % 12 + 1,
            retrograde=planet.retrograde,
        ))
    return Navamsa(lagna_sign, tuple(planets))
