"""Convert a local birth date and time to UTC.

A wrong offset moves the lagna by about one sign every two hours, so anything
unclear is rejected instead of guessed.
"""

import base64
import json
from datetime import datetime, timedelta, timezone
from functools import cache
from io import BytesIO
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


# The time zone data (tzdata) only keeps zones apart that have differed since
# 1970. Before that year these zones have the clock of a neighbour, which can be
# wrong: Stockholm gets the summer time of Berlin in 1945. So births before
# 1970 in these zones use their own clocks in OLD_CLOCKS_FILE, which
# scripts/build_old_clocks.py makes. The keepers of the data say that these are
# less certain, so the chart has a warning. A test compares this list with the
# installed data.
OLD_CLOCKS_FILE = Path(__file__).parent / "data" / "old_clocks.json"
SHARED_CLOCK_UNTIL = 1970
SHARED_CLOCKS = frozenset((
    "Africa/Accra", "Africa/Addis_Ababa", "Africa/Asmara", "Africa/Bamako",
    "Africa/Bangui", "Africa/Banjul", "Africa/Blantyre", "Africa/Brazzaville",
    "Africa/Bujumbura", "Africa/Conakry", "Africa/Dakar",
    "Africa/Dar_es_Salaam", "Africa/Djibouti", "Africa/Douala",
    "Africa/Freetown", "Africa/Gaborone", "Africa/Harare", "Africa/Kampala",
    "Africa/Kigali", "Africa/Kinshasa", "Africa/Libreville", "Africa/Lome",
    "Africa/Luanda", "Africa/Lubumbashi", "Africa/Lusaka", "Africa/Malabo",
    "Africa/Maseru", "Africa/Mbabane", "Africa/Mogadishu", "Africa/Niamey",
    "Africa/Nouakchott", "Africa/Ouagadougou", "Africa/Porto-Novo",
    "America/Antigua", "America/Aruba", "America/Cayman", "America/Curacao",
    "America/Dominica", "America/Guadeloupe", "America/Nassau",
    "America/Port_of_Spain", "America/St_Lucia", "America/St_Thomas",
    "America/St_Vincent", "Asia/Aden", "Asia/Bahrain", "Asia/Brunei",
    "Asia/Kuala_Lumpur", "Asia/Kuwait", "Asia/Muscat", "Asia/Phnom_Penh",
    "Asia/Vientiane", "Atlantic/Reykjavik", "Europe/Amsterdam",
    "Europe/Bratislava", "Europe/Copenhagen", "Europe/Guernsey",
    "Europe/Isle_of_Man", "Europe/Jersey", "Europe/Ljubljana",
    "Europe/Luxembourg", "Europe/Monaco", "Europe/Oslo", "Europe/Podgorica",
    "Europe/Sarajevo", "Europe/Skopje", "Europe/Stockholm", "Europe/Zagreb",
    "Indian/Antananarivo", "Indian/Comoro", "Indian/Mahe", "Indian/Mayotte",
    "Indian/Reunion", "Pacific/Majuro", "Pacific/Saipan",
))


class ClockChangeError(ValueError):
    """The local time was skipped or repeated when the clocks changed."""

    def __init__(self, message: str, repeated: bool):
        super().__init__(message)
        self.repeated = repeated


@cache
def _old_clock(tz: str) -> ZoneInfo:
    """Takes a zone in SHARED_CLOCKS. Gives its own clock before 1970."""
    clocks = json.loads(OLD_CLOCKS_FILE.read_text(encoding="utf-8"))
    return ZoneInfo.from_file(BytesIO(base64.b64decode(clocks[tz])), tz)


def clock_at(tz: str, year: int) -> ZoneInfo:
    """Takes a time zone and a year of birth. Gives the clock to use."""
    if year < SHARED_CLOCK_UNTIL and tz in SHARED_CLOCKS:
        return _old_clock(tz)
    return ZoneInfo(tz)


def to_utc(
    local: datetime,
    tz: str | None = None,
    utc_offset: timedelta | None = None,
) -> datetime:
    """Give exactly one of tz (e.g. "Asia/Kolkata") or utc_offset."""
    if local.tzinfo is not None:
        raise ValueError("Pass the local wall-clock time without tzinfo")
    if (tz is None) == (utc_offset is None):
        raise ValueError("Give exactly one of tz or utc_offset")

    if utc_offset is not None:
        return local.replace(tzinfo=timezone(utc_offset)).astimezone(
            timezone.utc
        )

    try:
        zone = clock_at(tz, local.year)
    except ZoneInfoNotFoundError as error:
        raise ValueError(f"Unknown timezone: {tz}") from error

    earlier = local.replace(tzinfo=zone, fold=0)
    later = local.replace(tzinfo=zone, fold=1)
    utc = earlier.astimezone(timezone.utc)
    if earlier.utcoffset() != later.utcoffset():
        # The clocks were changed around this time.
        repeated = utc.astimezone(zone).replace(tzinfo=None) == local
        problem = (
            "happened twice (clocks were set back)" if repeated
            else "did not exist (clocks jumped forward)"
        )
        raise ClockChangeError(
            f"{local} {problem} in {tz}; pass utc_offset instead of tz",
            repeated,
        )
    return utc


def offset_text(offset: timedelta) -> str:
    """Takes the difference to UTC. Gives "UTC+5:30" or "UTC-3:00"."""
    minutes = round(offset.total_seconds() / 60)
    sign = "+"
    if minutes < 0:
        sign = "-"
        minutes = -minutes
    return f"UTC{sign}{minutes // 60}:{minutes % 60:02d}"
