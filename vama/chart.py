"""Calculate a Vedic birth chart: lagna, planets, houses, nakshatras, dasha."""

from dataclasses import dataclass, replace
from datetime import datetime, timedelta, tzinfo, timezone

from . import ephemeris
from .birthtime import (
    SHARED_CLOCK_UNTIL, SHARED_CLOCKS, clock_at, offset_text, to_utc,
)
from .constants import PLANET_NAMES, SIGN_LORDS, SIGNS
from .dasha import DEFAULT_YEAR_DAYS, Period, Vimshottari, vimshottari
from .zodiac import ZodiacPoint, format_degree, locate

DEFAULT_NODE_TYPE = "mean"

# Beyond this the ascendant behaves erratically and Jyotish rules do not apply.
MAX_LATITUDE = 66.0

# Warn when a point is this close (degrees) to the next sign or nakshatra.
# On average the lagna needs 4 minutes for one degree. Far from the equator some
# signs rise much faster, so the lagna is also worked out 4 minutes earlier and
# later.
_LAGNA_MARGIN = 1.0
_LAGNA_MINUTES = timedelta(minutes=4)
_MOON_MARGIN = 0.25  # about 30 minutes of birth time


@dataclass(frozen=True)
class Placement:
    name: str
    point: ZodiacPoint
    house: int  # 1 to 12, whole-sign houses counted from the lagna
    retrograde: bool

    def to_dict(self) -> dict:
        point = self.point
        return {
            "name": self.name,
            "longitude": round(point.longitude, 6),
            "sign": point.sign,
            "rashi": point.rashi,
            "degree": format_degree(point.degree_in_sign),
            "house": self.house,
            "nakshatra": point.nakshatra,
            "nakshatra_lord": point.nakshatra_lord,
            "pada": point.pada,
            "retrograde": self.retrograde,
        }


@dataclass(frozen=True)
class Chart:
    local_time: datetime  # aware
    utc_time: datetime
    latitude: float
    longitude: float
    node_type: str
    ayanamsha: float
    lagna: Placement
    planets: dict[str, Placement]
    dasha: Vimshottari
    warnings: tuple[str, ...]

    @property
    def rashi(self) -> str:
        """The Moon sign."""
        return self.planets["Moon"].point.rashi

    @property
    def nakshatra(self) -> str:
        """The Moon's nakshatra (janma nakshatra)."""
        return self.planets["Moon"].point.nakshatra

    def houses(self) -> list[dict]:
        first = self.lagna.point.sign_index
        result = []
        for number in range(1, 13):
            sign_index = (first + number - 1) % 12
            result.append({
                "house": number,
                "sign": SIGNS[sign_index],
                "lord": SIGN_LORDS[sign_index],
                "planets": [
                    p.name for p in self.planets.values() if p.house == number
                ],
            })
        return result

    def to_dict(self) -> dict:
        """JSON-ready form of the chart, with dasha dates in birth timezone."""
        zone = self.local_time.tzinfo
        return {
            "birth": {
                "local_time": self.local_time.isoformat(),
                "utc_time": self.utc_time.isoformat(),
                "latitude": self.latitude,
                "longitude": self.longitude,
            },
            "settings": {
                "ayanamsha": "Lahiri",
                "ayanamsha_degrees": round(self.ayanamsha, 6),
                "node": self.node_type,
                "houses": "whole sign",
                "dasha_year_days": self.dasha.year_days,
            },
            "rashi": self.rashi,
            "nakshatra": self.nakshatra,
            "lagna": self.lagna.to_dict(),
            "planets": [p.to_dict() for p in self.planets.values()],
            "houses": self.houses(),
            "dasha": {
                "birth_lord": self.dasha.birth_lord,
                "balance_years": round(self.dasha.balance_years, 4),
                "mahadashas": [
                    _period_dict(m, zone) for m in self.dasha.mahadashas
                ],
            },
            "warnings": list(self.warnings),
        }


def _period_dict(period: Period, zone: tzinfo) -> dict:
    result = {
        "lord": period.lord,
        "start": period.start.astimezone(zone).date().isoformat(),
        "end": period.end.astimezone(zone).date().isoformat(),
    }
    if period.antardashas:
        result["antardashas"] = [
            _period_dict(a, zone) for a in period.antardashas
        ]
    return result


def _distance_to_edge(longitude: float, span: float) -> float:
    inside = longitude % span
    return min(inside, span - inside)


# Zones that shared British India's clocks, and the year by which old local
# times were gone.
_BRITISH_INDIA = {
    "Asia/Kolkata": 1956, "Asia/Calcutta": 1956,
    "Asia/Karachi": 1948, "Asia/Dhaka": 1948,
}
_WAR_TIME = timedelta(hours=6, minutes=30)


def _lagna_may_change(
    utc: datetime, latitude: float, longitude: float, lagna: ZodiacPoint
) -> bool:
    """Takes a birth and its lagna. Gives True if a few minutes change it."""
    if _distance_to_edge(lagna.longitude, 30.0) < _LAGNA_MARGIN:
        return True
    for moment in (utc - _LAGNA_MINUTES, utc + _LAGNA_MINUTES):
        _, ascendant, _ = ephemeris.sidereal_positions(
            ephemeris.julian_day(moment), latitude, longitude,
            DEFAULT_NODE_TYPE,
        )
        if locate(ascendant).sign_index != lagna.sign_index:
            return True
    return False


def _warnings(
    local: datetime, tz: str | None, lagna_may_change: bool, moon: ZodiacPoint
) -> tuple[str, ...]:
    found = []
    if lagna_may_change:
        found.append(
            "Lagna is close to a sign boundary; a few minutes' error in the "
            "birth time could change it."
        )
    if _distance_to_edge(moon.longitude, 30.0) < _MOON_MARGIN:
        found.append(
            "Moon is close to a sign boundary; check the birth time before "
            "relying on the rashi."
        )
    if _distance_to_edge(moon.longitude, 360.0 / 27) < _MOON_MARGIN:
        found.append(
            "Moon is close to a nakshatra boundary; check the birth time "
            "before relying on the nakshatra and dasha dates."
        )
    if tz in _BRITISH_INDIA and local.year < _BRITISH_INDIA[tz]:
        found.append(
            "At this date some places in the region kept their own local time "
            "(such as Bombay or Calcutta time); confirm which clock the "
            "birth time was read from."
        )
        offset = local.replace(tzinfo=clock_at(tz, local.year)).utcoffset()
        if offset == _WAR_TIME and local.year <= 1945:
            found.append(
                "Clocks in British India ran one hour ahead at this date (war time, "
                "UTC+6:30). If the birth time was already corrected to "
                "standard time, enter it one hour later."
            )
    if tz in SHARED_CLOCKS and local.year < SHARED_CLOCK_UNTIL:
        offset = local.replace(tzinfo=clock_at(tz, local.year)).utcoffset()
        found.append(
            "Old clock times at this place are not fully recorded. We used "
            f"{offset_text(offset)}. If clocks there showed another time, "
            "change the birth time by the difference."
        )
    return tuple(found)


def calculate_chart(
    local_time: datetime,
    latitude: float,
    longitude: float,
    tz: str | None = None,
    utc_offset: timedelta | None = None,
    node_type: str = DEFAULT_NODE_TYPE,
    dasha_year_days: float = DEFAULT_YEAR_DAYS,
) -> Chart:
    """Calculate a chart.

    local_time is the wall-clock birth time without tzinfo. latitude is
    positive north, longitude positive east. Give tz or utc_offset.
    Raises ValueError for input that cannot give a reliable chart.
    """
    if not ephemeris.FIRST_YEAR <= local_time.year <= ephemeris.LAST_YEAR:
        raise ValueError(
            f"Birth year must be {ephemeris.FIRST_YEAR} to "
            f"{ephemeris.LAST_YEAR}"
        )
    if not -MAX_LATITUDE <= latitude <= MAX_LATITUDE:
        raise ValueError(f"Latitude must be within {MAX_LATITUDE} degrees")
    if not -180.0 <= longitude <= 180.0:
        raise ValueError("Longitude must be within 180 degrees")
    if node_type not in ephemeris.NODE_TYPES:
        raise ValueError("node_type must be 'mean' or 'true'")

    utc = to_utc(local_time, tz=tz, utc_offset=utc_offset)
    zone = clock_at(tz, local_time.year) if tz else timezone(utc_offset)
    chart = _chart_of(
        utc, zone, latitude, longitude, node_type, dasha_year_days
    )
    return replace(chart, warnings=_warnings(
        local_time, tz,
        _lagna_may_change(utc, latitude, longitude, chart.lagna.point),
        chart.planets["Moon"].point,
    ))


def moved_chart(chart: Chart, minutes: float) -> Chart:
    """Takes a chart. Gives the chart of a birth at the same place so many
    minutes later, or earlier for a negative number. It has no warnings.
    """
    return _chart_of(
        chart.utc_time + timedelta(minutes=minutes),
        chart.local_time.tzinfo, chart.latitude, chart.longitude,
        chart.node_type, chart.dasha.year_days,
    )


def _chart_of(
    utc: datetime, zone: tzinfo, latitude: float, longitude: float,
    node_type: str, dasha_year_days: float,
) -> Chart:
    """Calculates the chart of a moment in UTC, without any check."""
    ayanamsha, ascendant, raw = ephemeris.sidereal_positions(
        ephemeris.julian_day(utc), latitude, longitude, node_type
    )

    lagna_point = locate(ascendant)
    planets = {}
    for name in PLANET_NAMES:
        degrees, speed = raw[name]
        point = locate(degrees)
        planets[name] = Placement(
            name=name,
            point=point,
            house=(point.sign_index - lagna_point.sign_index) % 12 + 1,
            retrograde=speed < 0,
        )

    moon = planets["Moon"].point
    return Chart(
        local_time=utc.astimezone(zone),
        utc_time=utc,
        latitude=latitude,
        longitude=longitude,
        node_type=node_type,
        ayanamsha=ayanamsha,
        lagna=Placement("Lagna", lagna_point, 1, False),
        planets=planets,
        dasha=vimshottari(moon.longitude, utc, dasha_year_days),
        warnings=(),
    )
