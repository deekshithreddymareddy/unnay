"""Saves when the planets change sign and direction, as PyJHora finds it.

tests/test_sky.py compares vama/sky.py with it. The paid reports take all their
transit dates from there.

See make_reference.py for the set-up. Run it again only after changing it:
    .venv-pyjhora\\Scripts\\python tests/pyjhora/make_sky.py
"""

import contextlib
import io
import json
from pathlib import Path

from make_reference import PLANETS, load_pyjhora

FILE = Path(__file__).resolve().parent / "sky.json"

FIRST_YEAR = 2026
LAST_YEAR = 2033
# The others have so many sign changes that one year of them is enough.
SLOW = ("Jupiter", "Saturn", "Rahu", "Ketu")
TURNING = ("Mercury", "Venus", "Mars", "Jupiter", "Saturn")
RAHU = PLANETS.index("Rahu")
KETU = PLANETS.index("Ketu")
STEP = 0.5  # days between two looks at the sky


def moment_text(jhora, julian_day: float) -> str:
    """Takes a Julian day. Gives it as a text such as 2026-12-08T14:30:05."""
    year, month, day, hour = jhora.utils.jd_to_gregorian(julian_day)
    seconds = round(hour * 3600)
    text = f"{year}-{month:02}-{day:02}"
    return (
        f"{text}T{seconds // 3600:02}:{seconds // 60 % 60:02}:"
        f"{seconds % 60:02}"
    )


def find_change(number_at, before: float, after: float) -> float:
    """Takes a function of the Julian day that changes between two days.

    Gives the moment of the change, to a fraction of a second.
    """
    old = number_at(before)
    while after - before > 0.000001:
        middle = (before + after) / 2
        if number_at(middle) == old:
            before = middle
        else:
            after = middle
    return after


def all_changes(number_at, first: float, last: float) -> list:
    """Gives [moment, new number] for each change between two Julian days."""
    rows = []
    day = first
    old = number_at(day)
    while day < last:
        following = min(day + STEP, last)
        new = number_at(following)
        if new != old:
            rows.append([find_change(number_at, day, following), new])
        day = following
        old = new
    return rows


def main() -> None:
    """Asks PyJHora for all dates and writes them to sky.json."""
    with contextlib.redirect_stdout(io.StringIO()):
        jhora = load_pyjhora()
    drik = jhora.drik
    # The time zone is 0, so local time is UTC.
    place = drik.Place("Greenwich", 51.48, 0.0, 0.0)
    answers = {"signs": {}, "turns": {}, "moons": []}

    for number, name in enumerate(PLANETS):
        last_year = LAST_YEAR if name in SLOW else FIRST_YEAR + 1
        first = jhora.utils.julian_day_number((FIRST_YEAR, 1, 1), (0, 0, 0))
        last = jhora.utils.julian_day_number((last_year, 1, 1), (0, 0, 0))

        def sign_at(day, planet=number):
            """Gives the sign of the planet on a Julian day, 0 for Aries.

            PyJHora's charts are rounded to the second of an arc. Rahu needs
            minutes for that, so this is the position before the rounding.
            """
            if planet == KETU:
                return (sign_at(day, RAHU) + 6) % 12
            code = drik.ephemeris_planet_index(planet)
            return int(drik.sidereal_longitude(day, code) // 30) % 12

        rows = []
        for day, sign in all_changes(sign_at, first, last):
            rows.append([moment_text(jhora, day), sign])
        answers["signs"][name] = rows

        if name in TURNING:
            def backwards(day, planet=number):
                """Gives 1 while the planet moves backwards, or else 0."""
                return int(planet in drik.planets_in_retrograde(day, place))

            rows = []
            for day, now_back in all_changes(backwards, first, last):
                rows.append([moment_text(jhora, day), now_back])
            answers["turns"][name] = rows
        print(name, len(answers["signs"][name]))

    first = jhora.utils.julian_day_number((FIRST_YEAR, 1, 1), (0, 0, 0))
    last = jhora.utils.julian_day_number((FIRST_YEAR + 1, 1, 1), (0, 0, 0))

    def growing(day):
        """Gives 1 while the Moon gets smaller, or else 0."""
        return int(drik.lunar_phase(day, place) // 180) % 2

    for day, half in all_changes(growing, first, last):
        answers["moons"].append([moment_text(jhora, day), half])
    FILE.write_text(json.dumps(answers, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
