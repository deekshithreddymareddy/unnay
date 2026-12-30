"""Works out the panchang of some days with PyJHora and saves muhurta.json.

tests/test_muhurta.py compares our own search with it. PyJHora has no search
for good dates, so its parts are compared: tithi, karana, yoga, nakshatra, Moon
sign, lagna, weekday, the moments at which they change, the parts of the day,
the tara, the direction rule, the lunar month and the two Siddhi tables.
Durmuhurtam and Varjyam are saved too (tests/test_durmuhurtam.py), with the
sunrise and sunset that PyJHora counts them from.

See make_reference.py for the set-up. Run it again only after changing it:
    .venv-pyjhora\\Scripts\\python tests/pyjhora/make_muhurta.py
"""

import contextlib
import io
import json
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from make_reference import load_pyjhora

FILE = Path(__file__).resolve().parent / "muhurta.json"

# Two of them change their clocks in spring and autumn.
PLACES = [
    ("Mysuru", 12.2958, 76.6394, "Asia/Kolkata"),
    ("Delhi", 28.6139, 77.2090, "Asia/Kolkata"),
    ("London", 51.5085, -0.1257, "Europe/London"),
    ("New York", 40.7143, -74.0060, "America/New_York"),
    ("Sydney", -33.8679, 151.2073, "Australia/Sydney"),
]
FIRST_DAY = datetime(2026, 12, 9)
DAYS = 120
STEP = 8  # every eighth day, so that all weekdays come
HOURS = (9, 12, 16)
BIRTH_STAR = 15  # Swati, as PyJHora counts: 1 is Ashwini


def find_change(number_at, start: datetime) -> str:
    """Takes a function that gives a number at a local time.

    Gives the next time at which the number changes, to the second.
    """
    old = number_at(start)
    before = start
    after = start + timedelta(hours=1)
    while number_at(after) == old:
        before = after
        after += timedelta(hours=1)
    while after - before > timedelta(seconds=1):
        middle = before + (after - before) / 2
        if number_at(middle) == old:
            before = middle
        else:
            after = middle
    return after.isoformat(timespec="seconds")


def clock_hours(text: str) -> float:
    """Takes "13:30:00", or "01:30:00 (+1)" for the next day. Gives 13.5,
    or 25.5.
    """
    days = 0
    if "(+" in text:
        text, after = text.split("(+")
        days = int(after.strip(") "))
    hours, minutes, seconds = text.strip().split(":")
    return days * 24 + int(hours) + int(minutes) / 60 + int(seconds) / 3600


def varjyam_rows(drik, place, julian_day, day: datetime) -> list:
    """Takes a date. Gives each star that runs on it, with PyJHora's start
    and end of the star and its Varjyams, in hours from local midnight.
    """
    rows = []
    hour = 0.02
    while hour < 24:
        moment = julian_day(day + timedelta(hours=hour))
        star = drik.nakshatra(moment, place)
        varjyam = []
        for value in drik.varjyam(moment, place):
            varjyam.append(float(value))
        rows.append({
            "star": star[0] - 1, "start": star[2], "end": star[3],
            "varjyam": varjyam,
        })
        hour = star[3] + 0.02
    return rows


def read_day(jhora, name, latitude, longitude, zone, day) -> dict:
    """Takes a place and a date. Gives what PyJHora says about the day."""
    drik = jhora.drik
    noon = day + timedelta(hours=12)
    offset = noon.replace(tzinfo=ZoneInfo(zone)).utcoffset()
    place = drik.Place(
        name, latitude, longitude, offset.total_seconds() / 3600
    )

    def julian_day(local: datetime) -> float:
        """Takes a local time. Gives the Julian day in PyJHora's form."""
        seconds = local.second + local.microsecond / 1e6
        return jhora.utils.julian_day_number(
            drik.Date(local.year, local.month, local.day),
            (local.hour, local.minute, seconds),
        )

    moments = []
    for hour in HOURS:
        moment = julian_day(day + timedelta(hours=hour))
        moments.append({
            "hour": hour,
            "tithi": drik.tithi(moment, place)[0],
            "half": drik.karana(moment, place)[0],
            "yoga": drik.yogam(moment, place)[0],
            "star": drik.nakshatra(moment, place)[0] - 1,
            "moon_sign": drik.raasi(moment, place)[0] - 1,
            "lagna": drik.ascendant(moment, place)[0],
        })
    middle = julian_day(noon)
    sunrise = drik.sunrise(middle, place)[0]
    sunset = drik.sunset(middle, place)[0]
    parts = {}
    for key, option in (
        ("rahu", "raahu kaalam"), ("yamaganda", "yamagandam"),
        ("gulika", "gulikai"),
    ):
        start = clock_hours(drik.trikalam(middle, place, option=option)[0])
        parts[key] = round((start - sunrise) / (sunset - sunrise) * 8) + 1
    morning = day + timedelta(hours=6)
    month = drik.lunar_month(middle, place)
    return {
        "day": day.date().isoformat(), "offset": offset.total_seconds(),
        "sunrise": sunrise, "sunset": sunset,
        "weekday": (drik.vaara(middle, place) - 1) % 7,  # 0 is Monday
        "moments": moments, "parts": parts,
        "abhijit": list(drik.abhijit_muhurta(middle, place)),
        "good_tara": BIRTH_STAR in drik.thaaraabalam(middle, place),
        "direction": ["East", "South", "West", "North"][
            drik.disha_shool(middle, place)
        ],
        "lunar_month": [int(month[0]), bool(month[1])],
        "next_sunrise": 24 + drik.sunrise(middle + 1, place)[0],
        "durmuhurtam": [
            clock_hours(text) for text in drik.durmuhurtam(middle, place)
        ],
        "varjyam": varjyam_rows(drik, place, julian_day, day),
        "changes": {
            "tithi": find_change(
                lambda t: drik.tithi(julian_day(t), place)[0], morning),
            "half": find_change(
                lambda t: drik.karana(julian_day(t), place)[0], morning),
            "yoga": find_change(
                lambda t: drik.yogam(julian_day(t), place)[0], morning),
            "star": find_change(
                lambda t: drik.nakshatra(julian_day(t), place)[0], morning),
        },
    }


def main():
    """Writes muhurta.json."""
    with contextlib.redirect_stdout(io.StringIO()):
        jhora = load_pyjhora()
        places = []
        for name, latitude, longitude, zone in PLACES:
            days = []
            for offset in range(0, DAYS, STEP):
                days.append(read_day(
                    jhora, name, latitude, longitude, zone,
                    FIRST_DAY + timedelta(days=offset),
                ))
            places.append({
                "name": name, "latitude": latitude, "longitude": longitude,
                "zone": zone, "days": days,
            })
        # PyJHora counts the weekdays from Sunday, we count from Monday.
        sarvartha = []
        amrita = []
        for weekday in (1, 2, 3, 4, 5, 6, 0):
            sarvartha.append(
                sorted(jhora.const.sarvartha_siddha_yoga[weekday])
            )
            amrita.append(jhora.const.amrita_siddha_yoga_dict[weekday])
    content = {
        "made_with": "PyJHora 5.0.6", "birth_star": BIRTH_STAR,
        "places": places, "sarvartha_siddhi": sarvartha,
        "amrita_siddhi": amrita,
    }
    text = json.dumps(content, indent=1, ensure_ascii=False)
    FILE.write_text(text + "\n", encoding="utf-8", newline="\n")
    print(f"Saved {len(places)} places in {FILE}")


if __name__ == "__main__":
    main()
