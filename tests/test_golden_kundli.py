"""Fixed answers of the free kundli for six charts.

They are in tests/golden_kundli.json. Every value there was confirmed by
PyJHora, whose answers are saved in tests/pyjhora/reference.json. So a value is
never only a copy of our own output.

If a rule is changed on purpose, write the file again with:
    python tests/test_golden_kundli.py --write
It refuses to write when our engine and PyJHora do not agree.
"""

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(PROJECT / "tests"))

from made_up_charts import main_chart  # noqa: E402
from test_against_pyjhora import (  # noqa: E402
    OTHER_SPELLING, REFERENCES, SAVED, our_chart, pyjhora_stays, to_utc,
)
from vama.ashtakavarga import calculate_ashtakavarga  # noqa: E402
from vama.constants import NAKSHATRAS, SIGNS  # noqa: E402
from vama.dasha import pratyantardashas  # noqa: E402
from vama.dashamsa import calculate_dashamsa  # noqa: E402
from vama.panchang import calculate_panchang  # noqa: E402
from vama.sade_sati import LAST_AGE, YEAR, find_cycles  # noqa: E402

GOLDEN_FILE = PROJECT / "tests" / "golden_kundli.json"
FIXED_DAY = datetime(2026, 12, 8, 12, 0)  # noon at the place of birth
DAYS = (
    "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
    "Saturday",
)

# Written into the file, next to the values.
CONFIRMED_BY = {
    "panchang": (
        "PyJHora 5.0.6, all six charts. Charts 2 to 6 also by the almanac of "
        "prokerala.com, see test_panchang.py"
    ),
    "sun": (
        "PyJHora 5.0.6 with the upper edge of the Sun, to one minute. Also "
        "the NOAA formula, see test_panchang.py"
    ),
    "sade_sati": (
        "Saturn's sign changes in PyJHora 5.0.6, grouped by this test. Some "
        "also in published tables, see test_sade_sati.py"
    ),
    "d10": "PyJHora 5.0.6",
    "sarvashtakavarga": (
        "PyJHora 5.0.6. The tables behind it by Brihat Parashara Hora "
        "Shastra, see test_ashtakavarga.py"
    ),
    "pratyantardasha": "PyJHora 5.0.6 with a year of 365.25 days",
}


def get_chart(number: int):
    """Takes 0 to 5. Gives that chart from our engine. 0 is the main one."""
    if number == 0:
        return main_chart()
    return our_chart(REFERENCES[number])


def day_text(moment: datetime, chart) -> str:
    """Takes a moment. Gives the date at the place of birth: 2026-12-08."""
    return moment.astimezone(chart.local_time.tzinfo).date().isoformat()


def our_values(number: int) -> dict:
    """Takes a chart number. Gives the values from our engine."""
    chart = get_chart(number)
    panchang = calculate_panchang(chart)

    cycles = []
    for cycle in find_cycles(chart):
        cycles.append([
            day_text(cycle.start, chart), day_text(cycle.end, chart),
        ])

    dashamsa = calculate_dashamsa(chart)
    d10 = {"Lagna": SIGNS[dashamsa.lagna_sign_index]}
    for planet in dashamsa.planets:
        d10[planet.name] = SIGNS[planet.sign_index]

    now = FIXED_DAY.replace(tzinfo=chart.local_time.tzinfo)
    maha, antar = chart.dasha.at(now)
    running = []
    for period in pratyantardashas(maha, antar, chart.dasha.year_days):
        if period.start <= now < period.end:
            running = [
                maha.lord, antar.lord, period.lord,
                day_text(period.start, chart), day_text(period.end, chart),
            ]

    return {
        "panchang": {
            "weekday": panchang.weekday,
            "tithi": panchang.tithi_number,
            "tithi_name": panchang.tithi,
            "nakshatra": panchang.nakshatra,
            "pada": panchang.pada,
            "yoga": panchang.yoga,
            "karana": panchang.karana,
        },
        "sun": {
            "sunrise": panchang.sunrise.strftime("%H:%M"),
            "sunset": panchang.sunset.strftime("%H:%M"),
        },
        "sade_sati": cycles,
        "d10": d10,
        "sarvashtakavarga": list(calculate_ashtakavarga(chart).total),
        "pratyantardasha": running,
    }


def pyjhora_cycles(number: int) -> list:
    """Takes a chart number. Gives [start, end] of every Sade Sati."""
    reference = REFERENCES[number]
    chart = get_chart(number)
    groups = []
    for _, start, end in pyjhora_stays(reference):
        # Saturn can be outside for some months in the middle of a cycle.
        if groups and start - groups[-1][1] < timedelta(days=2 * 365):
            groups[-1][1] = end
        else:
            groups.append([start, end])

    birth = chart.utc_time
    cycles = []
    for start, end in groups:
        if end > birth and start < birth + LAST_AGE * YEAR:
            cycles.append([day_text(start, chart), day_text(end, chart)])
    return cycles


def pyjhora_values(number: int) -> dict:
    """Takes a chart number. Gives the same values from PyJHora's answers.

    Our engine is used here only for the time zone and moment of birth.
    """
    reference = REFERENCES[number]
    chart = get_chart(number)
    kundli = reference["kundli"]
    panchang = kundli["panchang"]
    names = {}
    for kind, position in (
        ("tithis", "tithi"), ("yogas", "yoga"), ("karanas", "karana"),
    ):
        name = SAVED["names"][kind][panchang[position] - 1]
        names[position] = OTHER_SPELLING.get(name, name)

    sun = {}
    for event in ("sunrise", "sunset"):
        minutes = int(panchang["upper_edge"][event] * 60)
        sun[event] = f"{minutes // 60:02}:{minutes % 60:02}"

    d10 = {}
    for name, sign in kundli["d10_signs"].items():
        d10[name] = SIGNS[sign]

    now = FIXED_DAY.replace(tzinfo=chart.local_time.tzinfo)
    running = []
    for row in kundli["pratyantardashas"]["on_day"]:
        start = to_utc(row[3], reference)
        end = to_utc(row[4], reference)
        if start <= now < end:
            running = row[:3] + [day_text(start, chart), day_text(end, chart)]

    return {
        "panchang": {
            "weekday": DAYS[panchang["upper_edge"]["hindu_weekday"]],
            "tithi": panchang["tithi"],
            "tithi_name": names["tithi"],
            "nakshatra": NAKSHATRAS[panchang["nakshatra"] - 1],
            "pada": panchang["pada"],
            "yoga": names["yoga"],
            "karana": names["karana"],
        },
        "sun": sun,
        "sade_sati": pyjhora_cycles(number),
        "d10": d10,
        "sarvashtakavarga": kundli["ashtakavarga"]["total"],
        "pratyantardasha": running,
    }


def minutes_of(text: str) -> int:
    """Takes "06:02". Gives 362."""
    hours, minutes = text.split(":")
    return int(hours) * 60 + int(minutes)


def check_confirmed(values: dict, theirs: dict) -> None:
    """Takes golden values and PyJHora's. Stops if they do not agree.

    Sunrise and sunset may be one minute apart. test_against_pyjhora.py
    explains why they differ by some seconds.
    """
    assert set(values) == set(theirs) == set(CONFIRMED_BY)
    for item in values:
        if item == "sun":
            for event in ("sunrise", "sunset"):
                ours = minutes_of(values["sun"][event])
                assert abs(ours - minutes_of(theirs["sun"][event])) <= 1
        else:
            assert values[item] == theirs[item], item


def read_golden() -> dict:
    """Gives the saved file."""
    return json.loads(GOLDEN_FILE.read_text(encoding="utf-8"))


each_number = pytest.mark.parametrize("number", range(6))


def test_main_chart_is_the_first_reference():
    assert main_chart() == our_chart(REFERENCES[0])


def test_file_has_six_charts_and_says_who_confirmed():
    golden = read_golden()
    assert len(golden["charts"]) == len(REFERENCES) == 6
    assert golden["confirmed_by"] == CONFIRMED_BY
    assert golden["fixed_day"] == FIXED_DAY.isoformat()


@each_number
def test_our_engine_gives_the_golden_values(number):
    assert our_values(number) == read_golden()["charts"][number]


@each_number
def test_golden_values_are_confirmed_by_pyjhora(number):
    golden = read_golden()["charts"][number]
    check_confirmed(golden, pyjhora_values(number))


def write_golden() -> None:
    """Writes the file, after PyJHora's answers have confirmed each value."""
    charts = []
    for number in range(len(REFERENCES)):
        values = our_values(number)
        check_confirmed(values, pyjhora_values(number))
        charts.append(values)
    golden = {
        "about": (
            "Charts in the order of tests/pyjhora/reference.json. The "
            "sarvashtakavarga goes from Aries to Pisces"
        ),
        "fixed_day": FIXED_DAY.isoformat(),
        "confirmed_by": CONFIRMED_BY,
        "charts": charts,
    }
    text = json.dumps(golden, indent=1, ensure_ascii=False)
    GOLDEN_FILE.write_text(text + "\n", encoding="utf-8")
    print(f"Wrote {GOLDEN_FILE}")


if __name__ == "__main__":
    if sys.argv[1:] == ["--write"]:
        write_golden()
    else:
        print("To write the file again: "
              "python tests/test_golden_kundli.py --write")
