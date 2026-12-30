"""Asks PyJHora for the facts behind the Rahu and Ketu report.

These are the Atmakaraka in the school of seven and of eight planets, its sign
in D9, the D9 signs of Rahu and Ketu, the returns of Rahu to its birth place
and to the place of Ketu, and the next signs that Rahu enters.

The answers are saved in karmic.json. tests/test_karmic_report.py compares our
own results with them.

Run from the project folder:
    .venv-pyjhora/Scripts/python tests/pyjhora/make_karmic.py
"""

import contextlib
import io
import json
from datetime import datetime
from zoneinfo import ZoneInfo

from make_reference import (
    BIRTHS, FOLDER, PLANETS, day_text, load_pyjhora, rows_by_name,
)

RAHU = PLANETS.index("Rahu")
RETURNS = 4  # two half returns and two full ones for each person
SIGN_CHANGES_FROM = 2461382.5  # 8 December 2026, 0:00 UTC
SIGN_CHANGES = 6


def atmakaraka(jhora, rows, method) -> str:
    """Takes PyJHora's D1 rows and a school. Gives the first planet of it."""
    karakas = jhora.charts.chara_karakas(rows, chara_karaka_method=method)
    for planet_id, names in karakas.items():
        if jhora.const.chara_karaka_names[0] in names:
            return PLANETS[planet_id]
    raise ValueError("PyJHora names no Atmakaraka")


def rahu_returns(jhora, julian_day, place, longitude) -> list[str]:
    """Takes a birth. Gives the UTC times of the first four returns.

    Rahu first meets the birth place of Ketu, then its own, and so on.
    """
    days = []
    day = julian_day
    for number in range(RETURNS):
        target = longitude
        if number % 2 == 0:
            target = (longitude + 180) % 360
        day = jhora.drik.next_planet_entry_date_general(
            day + 30, place, RAHU, planet_longitude=target
        )[0]
        days.append(day_text(day - place.timezone / 24))
    return days


def sign_changes(jhora) -> list:
    """Gives the next signs that Rahu enters, as [sign, UTC time]."""
    place = jhora.drik.Place("x", 0.0, 0.0, 0.0)
    sign = int(jhora.drik.sidereal_longitude(
        SIGN_CHANGES_FROM, jhora.const._RAHU
    ) // 30)
    day = SIGN_CHANGES_FROM
    rows = []
    for _ in range(SIGN_CHANGES):
        # Rahu moves backwards, so it leaves a sign at its first degree.
        day = jhora.drik.next_planet_entry_date_general(
            day + 1, place, RAHU, planet_longitude=sign * 30
        )[0]
        sign = (sign - 1) % 12
        rows.append([sign, day_text(day)])
    return rows


def karmic_for(jhora, birth_details: dict) -> dict:
    """Takes one entry of BIRTHS. Gives PyJHora's answers for it."""
    birth = datetime.fromisoformat(birth_details["local_time"])
    zone = ZoneInfo(birth_details["tz"])
    offset = birth.replace(tzinfo=zone).utcoffset().total_seconds() / 3600
    place = jhora.drik.Place(
        birth_details["name"], birth_details["latitude"],
        birth_details["longitude"], offset,
    )
    julian_day = jhora.utils.julian_day_number(
        (birth.year, birth.month, birth.day),
        (birth.hour, birth.minute, birth.second),
    )
    d1 = jhora.charts.rasi_chart(julian_day, place)
    d9 = rows_by_name(jhora.charts.divisional_chart(
        julian_day, place, divisional_chart_factor=9
    ))
    schools = jhora.const.CHARA_KARAKA_METHOD
    seven = atmakaraka(jhora, d1, schools.SEVEN_KARAKA_KNRAO_NOPiK)
    rahu_sign, rahu_degree = rows_by_name(d1)["Rahu"]
    return {
        "birth": birth_details,
        "atmakaraka_of_seven": seven,
        "atmakaraka_of_eight": atmakaraka(
            jhora, d1, schools.EIGHT_KARAKA_PARASHARI
        ),
        "karakamsha": d9[seven][0],
        "rahu_d9": d9["Rahu"][0],
        "ketu_d9": d9["Ketu"][0],
        "returns_utc": rahu_returns(
            jhora, julian_day, place, rahu_sign * 30 + rahu_degree
        ),
    }


def main() -> None:
    """Works out all births and saves the answers."""
    # PyJHora prints a lot while it loads.
    with contextlib.redirect_stdout(io.StringIO()):
        jhora = load_pyjhora()
        charts = []
        for birth_details in BIRTHS:
            charts.append(karmic_for(jhora, birth_details))
        changes = sign_changes(jhora)
    content = {
        "made_with": "PyJHora 5.0.6", "charts": charts,
        "rahu_enters_utc": changes,
    }
    text = json.dumps(content, indent=1, ensure_ascii=False)
    (FOLDER / "karmic.json").write_text(
        text + "\n", encoding="utf-8", newline="\n"
    )
    print(f"Saved {len(charts)} charts")


if __name__ == "__main__":
    main()
