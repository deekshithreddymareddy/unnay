"""The lines of the planets on the world map, and the cities near them.

At the moment of birth each planet stood straight above one point of the Earth.
From that point four lines follow, one for each place in the daily round:

MC   the places where the planet stood highest ("peak line")
IC   the places where it stood lowest, under the Earth ("root line")
ASC  the places where it was rising ("rising line")
DSC  the places where it was setting ("setting line")

This way of reading a birth chart is a modern Western method, known since the
1970s. It is not part of classical Jyotish. The positions are astronomy:
the real planet, seen from the centre of the Earth, on a horizon without air.
The zodiac plays no part in it, so the ayanamsa has no effect on the lines.

The themes, the points and the limits in kilometres are modern practice and our
own choice. DECISIONS.md names the sources.

Longitudes are in degrees, east is positive, and go from -180 to 180.
"""

import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import swisseph as swe

from . import ephemeris
from .chart import Chart
from .constants import PLANET_NAMES

CITIES_FILE = Path(__file__).resolve().parent / "data" / "cities.json"

EARTH_RADIUS = 6371.0  # km
CLOSE = 500  # km; about the figure most often traced to Jim Lewis
REACH = 1100  # km; beyond this a line does not count
LEAST_GAP = 300  # km between two cities of one list
MOST_PER_COUNTRY = 2
HOME_COUNTRY = "India"
# "Near India" means within this many km of Nagpur, in the middle of India.
MIDDLE_OF_INDIA = (21.15, 79.09)
NEAR_INDIA = 4000

ANGLES = ("ASC", "MC", "DSC", "IC")

# {theme: {(planet, angle): weight}}. The lines follow modern articles by
# named authors, the weights are our own.
THEME_LINES = {
    "career": {("Sun", "MC"): 3, ("Jupiter", "MC"): 3, ("Venus", "MC"): 2},
    "love": {
        ("Venus", "DSC"): 3, ("Venus", "ASC"): 2, ("Moon", "DSC"): 2,
        ("Jupiter", "DSC"): 2,
    },
    "calm": {("Moon", "IC"): 3, ("Venus", "IC"): 3, ("Jupiter", "IC"): 3},
}
# A line of a slower planet on one of these angles takes a city off the list.
THEME_ANGLES = {"career": ("MC",), "love": ("DSC", "ASC"), "calm": ("IC",)}
SLOWER_PLANETS = ("Saturn", "Mars", "Rahu", "Ketu")


@dataclass(frozen=True)
class GroundPoint:
    """The point of the Earth that a planet stood straight above."""

    longitude: float
    latitude: float  # the same as the planet's declination


@dataclass(frozen=True)
class City:
    """One place from our own list."""

    id: str  # the GeoNames id
    name: str
    country: str
    latitude: float
    longitude: float
    zone: str
    population: int

    @property
    def full_name(self) -> str:
        """The city with its country, or one name if both are the same."""
        if self.name == self.country:
            return self.name
        return f"{self.name}, {self.country}"


@dataclass(frozen=True)
class LineNear:
    """A line and its distance from a place."""

    planet: str
    angle: str
    km: float


@dataclass(frozen=True)
class RankedCity:
    """A city with its points for one theme."""

    city: City
    score: float
    # The lines of the theme in reach. The one with the most points is first.
    lines: tuple[LineNear, ...]
    # The closest line of a slower planet on the theme's own angle, if there is
    # one within the limit. Such a city is left out of the lists.
    blocked_by: LineNear | None


# --- Angles ----------------------------------------------------------------

def wrap(longitude: float) -> float:
    """Takes any longitude. Gives the same one between -180 and 180."""
    return (longitude + 180.0) % 360.0 - 180.0


def sine(degrees: float) -> float:
    """Takes degrees. Gives the sine."""
    return math.sin(math.radians(degrees))


def cosine(degrees: float) -> float:
    """Takes degrees. Gives the cosine."""
    return math.cos(math.radians(degrees))


def arc_sine(value: float) -> float:
    """Takes a sine. Gives degrees. Rounding can push it a little over 1."""
    return math.degrees(math.asin(max(-1.0, min(1.0, value))))


# --- Where the planets stood -----------------------------------------------

def sky_position(julian_day: float, body: int) -> tuple[float, float]:
    """Takes a Julian day and a body. Gives right ascension and declination.

    Both are degrees for the equator of that day. Call it inside the lock.
    """
    flags = swe.FLG_SWIEPH | swe.FLG_EQUATORIAL
    result = swe.calc_ut(julian_day, body, flags)
    values, used = result[0], result[1]
    # Without its data files the library uses a less accurate model.
    if not used & swe.FLG_SWIEPH:
        raise ephemeris.EphemerisError("Swiss Ephemeris data files not loaded")
    return values[0], values[1]


def ground_points(
    julian_day: float, node_type: str = "mean"
) -> dict[str, GroundPoint]:
    """Takes a Julian day in UT. Gives the ground point of all nine planets.

    Ketu is opposite to Rahu in the sky, so its point is on the other side of
    the Earth.
    """
    bodies = dict(ephemeris._BODIES)
    bodies["Rahu"] = ephemeris.NODE_TYPES[node_type]
    points = {}
    # Swiss Ephemeris keeps its settings for the whole program, so we wait for
    # the same lock as ephemeris.py.
    with ephemeris._lock:
        ephemeris._prepare()
        # The sidereal time of Greenwich, from hours to degrees.
        greenwich = swe.sidtime(julian_day) * 15.0
        for name, body in bodies.items():
            right_ascension, declination = sky_position(julian_day, body)
            points[name] = GroundPoint(
                wrap(right_ascension - greenwich), declination
            )
    rahu = points["Rahu"]
    points["Ketu"] = GroundPoint(wrap(rahu.longitude + 180), -rahu.latitude)
    return points


def birth_points(chart: Chart, minutes: float = 0) -> dict[str, GroundPoint]:
    """Takes a chart. Gives the ground points at birth, or minutes later."""
    moment = ephemeris.julian_day(chart.utc_time) + minutes / 1440
    return ground_points(moment, chart.node_type)


# --- The lines -------------------------------------------------------------

def line_longitude(
    point: GroundPoint, angle: str, latitude: float
) -> float | None:
    """Takes a planet's ground point, an angle and a latitude.

    Gives the longitude of that line there, or None where the planet neither
    rises nor sets on that day.
    """
    if angle == "MC":
        return point.longitude
    if angle == "IC":
        return wrap(point.longitude + 180)
    value = -math.tan(math.radians(latitude)) * math.tan(
        math.radians(point.latitude)
    )
    if abs(value) > 1:
        return None
    # Half of the time above the horizon, as an angle.
    half_day = math.degrees(math.acos(value))
    if angle == "ASC":
        return wrap(point.longitude - half_day)
    return wrap(point.longitude + half_day)


def height_in_sky(
    point: GroundPoint, latitude: float, longitude: float
) -> float:
    """Takes a ground point and a place. Gives the planet's height there.

    90 degrees is straight above, 0 is the horizon, and below 0 the planet is
    under the Earth.
    """
    return arc_sine(
        sine(latitude) * sine(point.latitude)
        + cosine(latitude) * cosine(point.latitude)
        * cosine(longitude - point.longitude)
    )


def daily_round(
    point: GroundPoint, latitude: float, longitude: float
) -> float:
    """Takes a ground point and a place. Gives where the planet is in its day.

    -90 is rising, 0 the highest point, 90 setting and 180 the lowest point.
    Far north or south a planet can stay up, or down, for the whole day. It
    then only gets values above, or below, the horizon.
    """
    passed = wrap(longitude - point.longitude)
    rising = line_longitude(point, "ASC", latitude)
    if rising is not None:
        half_day = (point.longitude - rising) % 360
    elif latitude * point.latitude > 0:
        half_day = 180.0
    else:
        half_day = 0.0
    if half_day and abs(passed) <= half_day:
        return passed / half_day * 90
    share = (abs(passed) - half_day) / (180 - half_day)
    return math.copysign(90 + share * 90, passed)


def km_between(
    latitude: float, longitude: float, other_latitude: float,
    other_longitude: float,
) -> float:
    """Takes two places. Gives the distance over the ground in km."""
    half = (
        sine((other_latitude - latitude) / 2) ** 2
        + cosine(latitude) * cosine(other_latitude)
        * sine((other_longitude - longitude) / 2) ** 2
    )
    return 2 * EARTH_RADIUS * math.asin(math.sqrt(min(1.0, half)))


def km_to_line(
    point: GroundPoint, angle: str, latitude: float, longitude: float
) -> float:
    """Takes a ground point, an angle and a place.

    Gives the shortest distance from the place to that line in km.
    """
    if angle in ("MC", "IC"):
        away = wrap(longitude - line_longitude(point, angle, latitude))
        if abs(away) > 90:
            # The line is on the other side, so its end at the pole is closer.
            return EARTH_RADIUS * math.radians(90 - abs(latitude))
        return EARTH_RADIUS * abs(math.asin(cosine(latitude) * sine(away)))

    # The rising and the setting line together are a circle around the Earth,
    # 90 degrees away from the ground point. West of the point is the half
    # where the planet rises.
    is_west = sine(longitude - point.longitude) < 0
    if is_west == (angle == "ASC"):
        height = height_in_sky(point, latitude, longitude)
        return EARTH_RADIUS * math.radians(abs(height))
    # The place is beside the other half. The closest points are the two ends.
    side = 1 if point.latitude >= 0 else -1
    end = 90 - abs(point.latitude)
    return min(
        km_between(latitude, longitude, side * end, point.longitude + 180),
        km_between(latitude, longitude, -side * end, point.longitude),
    )


def line_path(
    point: GroundPoint, angle: str, south: float, north: float, step: int = 4
) -> list[list[tuple[float, float]]]:
    """Takes a ground point, an angle and the limits of a map.

    Gives the line as one or more parts, each a list of (longitude, latitude).
    It is cut where it leaves the map and where it crosses 180 degrees, so that
    no stroke runs across the whole map.
    """
    if angle in ("MC", "IC"):
        longitude = line_longitude(point, angle, 0)
        return [[(longitude, south), (longitude, north)]]

    # Steps along the line itself. Steps of latitude would miss the flat parts.
    side = -1 if angle == "ASC" else 1
    places = []
    for turned in range(0, 180 + step, step):
        turned = min(turned, 180)
        latitude = arc_sine(cosine(point.latitude) * cosine(turned))
        longitude = point.longitude + math.degrees(math.atan2(
            side * sine(turned), -sine(point.latitude) * cosine(turned)
        ))
        places.append((wrap(longitude), latitude))
    return cut_at_map_edge(places, south, north)


def cut_at_map_edge(
    places: list[tuple[float, float]], south: float, north: float
) -> list[list[tuple[float, float]]]:
    """Takes a line from north to south. Gives its parts inside the map."""
    parts = []
    part = []
    for number, place in enumerate(places):
        if number > 0:
            before = places[number - 1]
            for edge in (north, south):
                if (before[1] - edge) * (place[1] - edge) < 0:
                    share = (edge - before[1]) / (place[1] - before[1])
                    across = wrap(place[0] - before[0]) * share
                    part.append((wrap(before[0] + across), edge))
        if south <= place[1] <= north:
            part.append(place)

    current = []
    for place in part:
        if current and abs(place[0] - current[-1][0]) > 180:
            before = current[-1]
            edge = 180.0 if before[0] > 0 else -180.0
            whole = wrap(place[0] - before[0])
            share = 0.0
            if whole:
                share = (edge - before[0]) / whole
            latitude = before[1] + (place[1] - before[1]) * share
            current.append((edge, latitude))
            parts.append(current)
            current = [(-edge, latitude)]
        current.append(place)
    if len(current) > 1:
        parts.append(current)
    return parts


def lines_near(
    points: dict[str, GroundPoint], latitude: float, longitude: float,
    limit: float = REACH,
) -> list[LineNear]:
    """Takes a place. Gives all lines within the limit, the closest first."""
    found = []
    for planet in PLANET_NAMES:
        for angle in ANGLES:
            km = km_to_line(points[planet], angle, latitude, longitude)
            if km <= limit:
                found.append(LineNear(planet, angle, km))
    found.sort(key=lambda line: line.km)
    return found


def direction(
    latitude: float, longitude: float, other_latitude: float,
    other_longitude: float,
) -> float:
    """Takes two places. Gives the way to the second one on the compass.

    0 is north and 90 is east. It is the start of the shortest way.
    """
    across = other_longitude - longitude
    east = sine(across) * cosine(other_latitude)
    north = (
        cosine(latitude) * sine(other_latitude)
        - sine(latitude) * cosine(other_latitude) * cosine(across)
    )
    return math.degrees(math.atan2(east, north)) % 360


# --- The cities ------------------------------------------------------------

@lru_cache(maxsize=1)
def all_cities() -> tuple[City, ...]:
    """Reads our list of cities. Gives all of them."""
    rows = json.loads(CITIES_FILE.read_text("utf-8"))["cities"]
    cities = []
    for row in rows:
        cities.append(City(
            row["id"], row["name"], row["country"], row["latitude"],
            row["longitude"], row["tz"], row["population"],
        ))
    return tuple(cities)


def is_near_india(city: City) -> bool:
    """True for a city outside India that is not too far from it."""
    if city.country == HOME_COUNTRY:
        return False
    away = km_between(*MIDDLE_OF_INDIA, city.latitude, city.longitude)
    return away <= NEAR_INDIA


def score_city(
    points: dict[str, GroundPoint], city: City, theme: str
) -> RankedCity:
    """Takes a city and a theme. Gives its points for that theme.

    A line on top of the city gives its full weight. A line at the limit of
    1,100 km gives nothing.
    """
    earned = []
    for (planet, angle), weight in THEME_LINES[theme].items():
        km = km_to_line(
            points[planet], angle, city.latitude, city.longitude
        )
        if km <= REACH:
            part = weight * (1 - km / REACH)
            earned.append((part, LineNear(planet, angle, km)))
    earned.sort(key=lambda item: -item[0])
    score = 0.0
    lines = []
    for part, line in earned:
        score += part
        lines.append(line)

    blocked_by = None
    for planet in SLOWER_PLANETS:
        for angle in THEME_ANGLES[theme]:
            km = km_to_line(
                points[planet], angle, city.latitude, city.longitude
            )
            if km > CLOSE:
                continue
            if blocked_by is None or km < blocked_by.km:
                blocked_by = LineNear(planet, angle, km)
    return RankedCity(city, score, tuple(lines), blocked_by)


def rank_cities(
    points: dict[str, GroundPoint], theme: str
) -> list[RankedCity]:
    """Takes a theme. Gives all cities with a line in reach, the best first.

    It also holds the cities that a line of a slower planet takes off the list.
    """
    rows = []
    for city in all_cities():
        row = score_city(points, city, theme)
        if row.lines:
            rows.append(row)
    rows.sort(key=lambda row: (
        -round(row.score, 4), -row.city.population, row.city.id
    ))
    return rows


def pick_cities(
    rows: list[RankedCity], most: int, per_country: int = MOST_PER_COUNTRY
) -> list[RankedCity]:
    """Takes ranked cities. Gives the first ones that are not too alike.

    Two of them are at least 300 km apart, and only a few are from one country.
    """
    chosen = []
    for row in rows:
        if len(chosen) == most:
            break
        if row.blocked_by:
            continue
        same_country = 0
        too_close = False
        for other in chosen:
            if other.city.country == row.city.country:
                same_country += 1
            gap = km_between(
                row.city.latitude, row.city.longitude,
                other.city.latitude, other.city.longitude,
            )
            if gap < LEAST_GAP:
                too_close = True
        if same_country < per_country and not too_close:
            chosen.append(row)
    return chosen


# --- One place at a time ---------------------------------------------------

def city_by_id(city_id: str) -> City | None:
    """Takes a GeoNames id. Gives that city of our list, or None."""
    for city in all_cities():
        if city.id == city_id:
            return city
    return None


def theme_of_line(planet: str, angle: str) -> str | None:
    """Takes a line. Gives the theme it earns points for, or None."""
    for theme, lines in THEME_LINES.items():
        if (planet, angle) in lines:
            return theme
    return None


def helpful_lines(
    points: dict[str, GroundPoint], latitude: float, longitude: float
) -> list[LineNear]:
    """Takes a place. Gives the ten helpful lines with their distance to it,
    the closest first, however far away they are.
    """
    found = []
    for lines in THEME_LINES.values():
        for planet, angle in lines:
            km = km_to_line(points[planet], angle, latitude, longitude)
            found.append(LineNear(planet, angle, km))
    found.sort(key=lambda line: line.km)
    return found


def slower_lines(
    points: dict[str, GroundPoint], latitude: float, longitude: float,
    limit: float = CLOSE,
) -> list[LineNear]:
    """Takes a place. Gives the lines of Saturn, Mars, Rahu and Ketu on any
    angle within the limit, the closest first.
    """
    found = []
    for planet in SLOWER_PLANETS:
        for angle in ANGLES:
            km = km_to_line(points[planet], angle, latitude, longitude)
            if km <= limit:
                found.append(LineNear(planet, angle, km))
    found.sort(key=lambda line: line.km)
    return found
