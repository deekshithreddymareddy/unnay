"""Positions from Swiss Ephemeris.

All other modules ask this one, except vama/astro_map.py: the lines on the
world map need positions on the sky's equator, which it reads with the lock
and the settings of this module.
"""

import os
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

import swisseph as swe

EPHE_DIR = Path(__file__).parent / "ephe"

# The bundled .se1 files cover 1800 to 2399. One year is left off each end so
# that converting to UTC can never step outside them.
FIRST_YEAR, LAST_YEAR = 1801, 2398

_BODIES = {
    "Sun": swe.SUN,
    "Moon": swe.MOON,
    "Mars": swe.MARS,
    "Mercury": swe.MERCURY,
    "Jupiter": swe.JUPITER,
    "Venus": swe.VENUS,
    "Saturn": swe.SATURN,
}

NODE_TYPES = {"mean": swe.MEAN_NODE, "true": swe.TRUE_NODE}

# Swiss Ephemeris keeps its settings in global (or per-thread) state, so they
# are checked again inside the lock for every chart.
_lock = threading.Lock()
# Remembers for each thread which data folder was set.
_thread = threading.local()


def _start_in_copy() -> None:
    """Runs in a copy of the process (a fork, as gunicorn --preload makes it).

    A copy shares the open data files and their reading places with the
    others, and could get wrong positions. Without a remembered folder,
    _prepare() closes the files and opens them again.
    """
    _thread.folder = None
    _lock.release()


# Windows has no fork. The lock is held while the process is copied, so that
# no thread is in the middle of reading.
if hasattr(os, "register_at_fork"):
    os.register_at_fork(
        before=_lock.acquire, after_in_parent=_lock.release,
        after_in_child=_start_in_copy,
    )

# Air at sea level. At this temperature it bends light at the horizon by 34
# minutes of arc, the value that printed almanacs use.
_AIR_PRESSURE = 1013.25  # hPa
_AIR_TEMPERATURE = 13.0  # degrees Celsius


class EphemerisError(RuntimeError):
    pass


def julian_day(utc: datetime) -> float:
    hours = (
        utc.hour
        + utc.minute / 60
        + (utc.second + utc.microsecond / 1e6) / 3600
    )
    return swe.julday(utc.year, utc.month, utc.day, hours)


def moment_from_julian_day(jd: float) -> datetime:
    """Takes a Julian day. Gives the same moment in UTC."""
    noon_in_2000 = datetime(2000, 1, 1, 12, tzinfo=timezone.utc)
    return noon_in_2000 + timedelta(days=jd - 2451545.0)


def _prepare() -> None:
    """Sets our data folder and the Lahiri ayanamsa. Call it in the lock."""
    folder = str(EPHE_DIR)
    # Setting the folder closes the data files, and opening them again is slow.
    # So this only happens once in each thread.
    if getattr(_thread, "folder", None) != folder:
        swe.set_ephe_path(folder)
        _thread.folder = folder
    swe.set_sid_mode(swe.SIDM_LAHIRI)


def _body(jd: float, body: int) -> tuple[float, float]:
    """Sidereal longitude and daily speed of one body."""
    flags = swe.FLG_SWIEPH | swe.FLG_SPEED | swe.FLG_SIDEREAL
    result = swe.calc_ut(jd, body, flags)
    # pysweph returns (values, flags, warning); pyswisseph (values, flags).
    values, used = result[0], result[1]
    # Without its data files the library silently switches to a less accurate
    # built-in model. Fail loudly instead.
    if not used & swe.FLG_SWIEPH:
        raise EphemerisError(
            f"Swiss Ephemeris data files not loaded from {EPHE_DIR}"
        )
    return values[0], values[3]


def longitude_and_speed(jd: float, planet: str) -> tuple[float, float]:
    """Takes a Julian day and one of the nine planets.

    Gives its Lahiri sidereal longitude and its daily speed. Rahu is the mean
    node, as in our charts, and Ketu is the point opposite to it.
    """
    with _lock:
        _prepare()
        if planet in ("Rahu", "Ketu"):
            longitude, speed = _body(jd, NODE_TYPES["mean"])
            if planet == "Ketu":
                longitude = (longitude + 180.0) % 360.0
            return longitude, speed
        return _body(jd, _BODIES[planet])


def sidereal_longitude(jd: float, planet: str) -> float:
    """Takes a Julian day and a planet. Gives its Lahiri longitude."""
    return longitude_and_speed(jd, planet)[0]


def sidereal_positions(
    jd: float, latitude: float, longitude: float, node_type: str
) -> tuple[float, float, dict[str, tuple[float, float]]]:
    """Return (ayanamsha, ascendant, {planet: (longitude, speed)}).

    All angles are Lahiri sidereal degrees, geocentric.
    """
    node = NODE_TYPES[node_type]
    with _lock:
        _prepare()

        planets = {name: _body(jd, body) for name, body in _BODIES.items()}

        rahu, rahu_speed = _body(jd, node)
        planets["Rahu"] = (rahu, rahu_speed)
        planets["Ketu"] = ((rahu + 180.0) % 360.0, rahu_speed)

        _, angles = swe.houses_ex(
            jd, latitude, longitude, b"W", swe.FLG_SIDEREAL
        )[:2]
        ayanamsha = swe.get_ayanamsa_ex_ut(jd, swe.FLG_SWIEPH)[1]

    return ayanamsha, angles[0], planets


def turning_sky(
    jd: float, latitude: float, longitude: float
) -> tuple[float, float, float]:
    """Takes a Julian day and a place. Gives three angles in degrees.

    They are the Lahiri sidereal midheaven, the right ascension that stands in
    the south (the sidereal time), and the tilt of the Earth.
    """
    with _lock:
        _prepare()
        _, angles = swe.houses_ex(
            jd, latitude, longitude, b"W", swe.FLG_SIDEREAL
        )[:2]
        tilt = swe.calc_ut(jd, swe.ECL_NUT)[0][0]
    return angles[1], angles[2], tilt


def _rise_or_set(
    event: int, start: float, end: float, latitude: float, longitude: float,
    body: int = swe.SUN,
) -> float | None:
    """Takes swe.CALC_RISE or swe.CALC_SET. Call it inside the lock.

    Gives the first such moment of the Sun, or of another body, from start up
    to end, or None.
    """
    place = (longitude, latitude, 0.0)  # at sea level
    # Swiss Ephemeris can miss a moment just after the time where the search
    # begins, so the search begins six hours early.
    search_from = start - 0.25
    while search_from < end:
        result, times = swe.rise_trans(
            search_from, body, event, place, _AIR_PRESSURE, _AIR_TEMPERATURE
        )
        if result == 0:
            if start <= times[0] < end:
                return times[0]
            if times[0] >= end:
                return None
            # This one was before the start. The next is about a day later.
            search_from = times[0] + 0.02
        elif search_from < start:
            # The Sun stayed up, or down, before the start.
            search_from = start
        else:
            return None
    return None


def sunrise_and_sunset(
    start: float, end: float, latitude: float, longitude: float
) -> tuple[float | None, float | None]:
    """Takes the start and end of one day as Julian days, and a place.

    Gives the first sunrise and the first sunset in that time as Julian days,
    or None for one that does not happen. This is the sunrise of newspapers and
    weather apps: the upper edge of the Sun on a flat horizon, with the bending
    of light in the air (refraction).
    """
    with _lock:
        _prepare()
        sunrise = _rise_or_set(swe.CALC_RISE, start, end, latitude, longitude)
        sunset = _rise_or_set(swe.CALC_SET, start, end, latitude, longitude)
    return sunrise, sunset


def moonrise(
    start: float, end: float, latitude: float, longitude: float
) -> float | None:
    """Takes two Julian days and a place. Gives the first moonrise between
    them, or None. It is counted as the sunrise is: the upper edge."""
    with _lock:
        _prepare()
        return _rise_or_set(
            swe.CALC_RISE, start, end, latitude, longitude, swe.MOON
        )
