"""Finds the rising and setting lines of Rahu with PyJHora.

PyJHora has no planet lines on a map. But it can calculate the lagna of any
place. Where the lagna is exactly Rahu's degree, Rahu was rising. Where it is
the opposite degree, Rahu was setting. This works for Rahu and Ketu only,
because all other planets stand a little above or below the zodiac.

The places are searched here without any code of ours. They are saved in
places.json, and tests/test_places_report.py compares our lines with them.

Run from the project folder:
    .venv-pyjhora\\Scripts\\python tests/pyjhora/make_places.py
"""

import contextlib
import io
import json
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import swisseph
from make_reference import BIRTHS, FOLDER, load_pyjhora

LATITUDES = (-50, -30, -10, 12, 28, 45, 60)


def difference(jhora, julian_day, latitude, longitude, wanted) -> float:
    """Gives how far the lagna of a place is past the wanted degree.

    The answer is between -180 and 180.
    """
    place = jhora.drik.Place("x", latitude, longitude, 0.0)
    lagna = jhora.drik.ascendant(julian_day, place)
    degree = lagna[0] * 30 + lagna[1]
    return (degree - wanted + 180) % 360 - 180


def find_longitude(jhora, julian_day, latitude, wanted) -> float:
    """Takes a latitude and a degree. Gives where the lagna has that degree.

    Further east the lagna is always further on in the zodiac. So the search
    looks for the step where the difference changes from minus to plus, and
    halves it again and again.
    """
    for west in range(-180, 180, 5):
        before = difference(jhora, julian_day, latitude, west, wanted)
        after = difference(jhora, julian_day, latitude, west + 5, wanted)
        if before <= 0 < after and after - before < 180:
            low, high = float(west), west + 5.0
            while high - low > 1e-7:
                middle = (low + high) / 2
                if difference(jhora, julian_day, latitude, middle, wanted) > 0:
                    high = middle
                else:
                    low = middle
            return (low + high) / 2
    raise ValueError("No place found")


def main() -> None:
    """Works out all births and saves the answers."""
    # PyJHora prints a lot while it starts.
    with contextlib.redirect_stdout(io.StringIO()):
        jhora = load_pyjhora()
    answers = []
    for birth in BIRTHS:
        local = datetime.fromisoformat(birth["local_time"])
        moment = local.replace(tzinfo=ZoneInfo(birth["tz"]))
        moment = moment.astimezone(timezone.utc)
        hours = moment.hour + moment.minute / 60 + moment.second / 3600
        julian_day = swisseph.julday(
            moment.year, moment.month, moment.day, hours
        )
        rahu = jhora.drik.sidereal_longitude(julian_day, jhora.const._RAHU)
        lines = []
        for latitude in LATITUDES:
            rising = find_longitude(jhora, julian_day, latitude, rahu)
            setting = find_longitude(jhora, julian_day, latitude, rahu + 180)
            lines.append([latitude, round(rising, 5), round(setting, 5)])
        answers.append({
            "name": birth["name"], "julian_day": julian_day,
            "latitude_rising_setting": lines,
        })
    text = json.dumps(answers, indent=1)
    (FOLDER / "places.json").write_text(
        text + "\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    main()
