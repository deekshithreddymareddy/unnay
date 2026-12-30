"""Works out six charts with PyJHora and saves the answers in reference.json.

PyJHora is only a test tool, so that the comparison stays separate from our own
code and the website needs fewer packages. It lives in its own environment,
.venv-pyjhora. The website never imports it, and the normal
tests do not need it: tests/test_against_pyjhora.py reads reference.json.

Set up once, from the project folder (Windows):
    python -m venv .venv-pyjhora
    .venv-pyjhora\\Scripts\\python -m pip install -r tests/pyjhora/requirements.txt
    .venv-pyjhora\\Scripts\\python -m pip install --no-deps PyJHora==5.0.6

Run again only after changing this file, for example BIRTHS or YOGAS:
    .venv-pyjhora\\Scripts\\python tests/pyjhora/make_reference.py
"""

import contextlib
import io
import json
import sys
import types
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import swisseph

FOLDER = Path(__file__).resolve().parent
PROJECT = FOLDER.parent.parent
REFERENCE_FILE = FOLDER / "reference.json"

# All six are made up, not real people. They were chosen to cover many cases;
# "covers" says which. The first one is the main chart of the tests.
BIRTHS = [
    {
        "name": "Mysuru 1989", "local_time": "1989-09-06T08:40:00",
        "latitude": 12.29791, "longitude": 76.63925, "tz": "Asia/Kolkata",
        "covers": "eight yogas, Venus debilitated, Mars combust, Saturn retrograde",
    },
    {
        "name": "New York 2004", "local_time": "2004-04-22T15:41:00",
        "latitude": 40.71427, "longitude": -74.00597, "tz": "America/New_York",
        "covers": "Moon in Taurus, Sun and Mercury on both sides of 0 Aries",
    },
    {
        "name": "Sao Paulo 1949", "local_time": "1949-01-16T07:53:00",
        "latitude": -23.5475, "longitude": -46.63611, "tz": "America/Sao_Paulo",
        "covers": "south of the equator, Venus in Sagittarius, Mars exalted",
    },
    {
        "name": "Delhi 1999", "local_time": "1999-04-21T04:57:00",
        "latitude": 28.65195, "longitude": 77.23149, "tz": "Asia/Kolkata",
        "covers": "Sun exalted, Saturn debilitated and combust",
    },
    {
        "name": "London 1950", "local_time": "1950-10-13T14:43:00",
        "latitude": 51.50853, "longitude": -0.12574, "tz": "Europe/London",
        "covers": "summer time, Mercury in Virgo, Venus combust",
    },
    {
        "name": "Sydney 2007", "local_time": "2007-08-12T21:20:00",
        "latitude": -33.86785, "longitude": 151.20732, "tz": "Australia/Sydney",
        "covers": "Sun in Cancer, Venus retrograde close to the Sun",
    },
]

PLANETS = (
    "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu",
    "Ketu",
)
SEVEN_PLANETS = PLANETS[:7]

# PyJHora's numbers for how a planet likes a sign, or another planet.
SIGN_LEVELS = {
    5: "own", 4: "exalted", 3: "friend", 2: "neutral", 1: "enemy",
    0: "debilitated",
}

OUR_YEAR_DAYS = 365.25

# The day for which the running pratyantardashas are saved.
DASHA_DAY = datetime(2026, 12, 8, 12)

# Saturn's sign changes are saved from this many years before birth to this
# many years after it.
SATURN_YEARS_BEFORE = 10
SATURN_YEARS_AFTER = 110

# The yogas of the paid report, and PyJHora's names for them. Dhana, Raja and
# Yogakaraka are missing because PyJHora has no single yes-or-no rule for them.
YOGAS = {
    "Gajakesari": "gaja_kesari_yoga",
    "Budhaditya": "nipuna_yoga",
    "Ruchaka": "ruchaka_yoga",
    "Bhadra": "bhadra_yoga",
    "Hamsa": "hamsa_yoga",
    "Malavya": "maalavya_yoga",
    "Sasa": "sasa_yoga",
    "Chandra-Mangal": "chandra_mangala_yoga",
    "Sunapha": "sunaphaa_yoga",
    "Anapha": "anaphaa_yoga",
    "Durudhara": "duradhara_yoga",
    "Kemadruma": "kemadruma_yoga",
    "Adhi": "adhi_yoga",
    "Amala": "amala_yoga",
}

# These two are tested on pairs of planets. PyJHora only looks at pairs that
# also form a Raja yoga, and there it lets Ketu rule Scorpio and Rahu rule
# Aquarius.
PAIR_YOGAS = {
    "Viparita Raja": "vipareetha_raja_yoga_from_planet_positions",
    "Neecha Bhanga": "neecha_bhanga_raja_yoga_from_planet_positions",
}


def load_pyjhora():
    """Imports PyJHora and gives it the same settings as our engine.

    PyJHora's own defaults are different: True Pushya ayanamsa, true Rahu, and
    planets where they are now instead of where they are seen.
    """
    # The package timezonefinder needs a C compiler on Python 3.13. PyJHora
    # only uses it to look up towns, which we do not need.
    empty_module = types.ModuleType("timezonefinder")
    empty_module.TimezoneFinder = lambda *args, **kwargs: None
    sys.modules["timezonefinder"] = empty_module

    # Our Swiss Ephemeris package gives one value more than PyJHora expects.
    original_calc_ut = swisseph.calc_ut

    def calc_ut_with_two_values(*args, **kwargs):
        """Takes the same as calc_ut. Gives only its first two values."""
        return original_calc_ut(*args, **kwargs)[:2]

    swisseph.calc_ut = calc_ut_with_two_values

    from jhora import const, utils
    from jhora.horoscope.chart import (
        ashtakavarga, charts, dosha, raja_yoga, strength, yoga,
    )
    from jhora.horoscope.dhasa.graha import vimsottari
    from jhora.panchanga import drik

    # PyJHora can ask a website for the height of a place. It must never do
    # that, because it would send the birth place.
    const.get_place_elevation_from_internet = False

    const.set_node_mode(False)  # mean Rahu
    const.PLANET_POSITIONS_TRUE = False  # planets where they are seen
    drik.refresh_planet_flags()
    const._DEFAULT_AYANAMSA_MODE = "LAHIRI"
    drik.set_ayanamsa_mode("LAHIRI")
    drik.set_planet_list()
    swisseph.set_ephe_path(str(PROJECT / "vama" / "ephe"))

    return types.SimpleNamespace(
        const=const, utils=utils, charts=charts, yoga=yoga, drik=drik,
        raja_yoga=raja_yoga, strength=strength, vimsottari=vimsottari,
        ashtakavarga=ashtakavarga, dosha=dosha,
        default_year=const.dhasa_year_duration_default,
        default_sidereal_year=const.sidereal_year,
    )


def rows_by_name(rows) -> dict:
    """Takes PyJHora's rows [id, (sign, degree)]. Gives {"Sun": [4, 19.8]}."""
    result = {}
    for planet_id, (sign, degree) in rows[:10]:
        if planet_id == "L":
            name = "Lagna"
        else:
            name = PLANETS[planet_id]
        result[name] = [int(sign), float(degree)]
    return result


def set_dasha_year(jhora, year_days) -> None:
    """Takes the days in a dasha year, or None for PyJHora's own year."""
    const = jhora.const
    if year_days is None:
        const.sidereal_year = jhora.default_sidereal_year
        const.dhasa_year_duration_default = jhora.default_year
    else:
        const.sidereal_year = year_days
        const.dhasa_year_duration_default = (
            const.DHASA_YEAR_DURATION.MEAN_SIDEREAL_YEAR
        )


def dasha_rows(jhora, birth, place, year_days) -> list:
    """Takes a birth and the days in a year, or None for PyJHora's own year.

    Gives rows [mahadasha lord, antardasha lord, start, end] in local time.
    """
    set_dasha_year(jhora, year_days)
    _, rows = jhora.vimsottari.get_dhasa_antardhasa(
        (birth.year, birth.month, birth.day),
        (birth.hour, birth.minute, birth.second),
        place,
        return_exact_bounds=True,
    )
    result = []
    for (maha, antar), start, end, _ in rows:
        result.append([
            PLANETS[maha], PLANETS[antar], day_text(start), day_text(end),
        ])
    return result


def pratyantardasha_rows(jhora, birth, place) -> dict:
    """Takes a birth. Gives the third dasha level for two antardashas.

    One is the antardasha that runs at birth, with the parts before birth. The
    other one runs on DASHA_DAY. Each row is [mahadasha lord, antardasha lord,
    pratyantardasha lord, start, end] in local time.
    """
    set_dasha_year(jhora, OUR_YEAR_DAYS)
    _, rows = jhora.vimsottari.get_dhasa_antardhasa(
        (birth.year, birth.month, birth.day),
        (birth.hour, birth.minute, birth.second),
        place,
        dhasa_level_index=3,
        return_exact_bounds=True,
    )
    result = {}
    for name, moment in (("at_birth", birth), ("on_day", DASHA_DAY)):
        day = jhora.utils.julian_day_number(
            (moment.year, moment.month, moment.day),
            (moment.hour, moment.minute, moment.second),
        )
        running = None
        for lords, start, end, _ in rows:
            if start <= day < end:
                running = lords[:2]
        result[name] = []
        for lords, start, end, _ in rows:
            if lords[:2] == running:
                names = [PLANETS[lord] for lord in lords]
                result[name].append(names + [day_text(start), day_text(end)])
    return result


def day_text(julian_day: float) -> str:
    """Takes a Julian day. Gives "2031-05-13T07:30:25", to the second."""
    moment = datetime(2000, 1, 1, 12) + timedelta(days=julian_day - 2451545)
    moment = moment + timedelta(milliseconds=500)
    return moment.replace(microsecond=0).isoformat()


def planet_facts(jhora, julian_day, place, d1, d9) -> dict:
    """Takes a chart. Gives what PyJHora says about each planet's strength."""
    const = jhora.const
    d1_rows = jhora.charts.rasi_chart(julian_day, place)
    combust_ids = jhora.charts.planets_in_combustion(d1_rows)
    shadbala = jhora.strength.shad_bala(julian_day, place)
    result = {}
    for number, name in enumerate(SEVEN_PLANETS):
        sign, degree = d1[name]
        d9_sign = d9[name][0]

        trikona_sign, start, end = const.moola_trikona_range_of_planets[number]
        in_moolatrikona = sign == trikona_sign and start <= degree < end

        sign_lord = const._house_owners_list[sign]
        relation = const.planet_relations[number][sign_lord]

        # PyJHora lists the weakest house, counted from 0. The strongest one
        # is opposite.
        weakest_house = const.dig_bala_powerless_houses_of_planets[number] + 1
        best_house = (weakest_house + 5) % 12 + 1

        result[name] = {
            "sign_table": SIGN_LEVELS[const.house_strengths_of_planets[number][sign]],
            "moolatrikona": bool(in_moolatrikona),
            "sign_lord": PLANETS[sign_lord],
            "sees_sign_lord_as": SIGN_LEVELS[relation],
            "d9_sign_table": SIGN_LEVELS[
                const.house_strengths_of_planets[number][d9_sign]
            ],
            "best_direction_house": best_house,
            "combust": number in combust_ids,
            "shadbala": float(shadbala[6][number]),
            "shadbala_ratio": float(shadbala[8][number]),
        }
    return result


def mahadasha_ends(rows: list) -> list:
    """Takes rows from dasha_rows. Gives [lord, end] for each mahadasha."""
    ends = {}
    for maha, _, _, end in rows:
        ends[maha] = end  # the last antardasha wins
    return [[lord, end] for lord, end in ends.items()]


def yoga_facts(jhora, julian_day, place) -> dict:
    """Takes a chart. Gives which of these yogas PyJHora finds in D1."""
    found = jhora.yoga.get_yoga_details(julian_day, place)[0]
    known = jhora.yoga.get_yoga_resources()
    result = {}
    for our_name, their_name in YOGAS.items():
        if their_name not in known:
            raise KeyError(their_name)
        result[our_name] = their_name in found

    # PyJHora's ready-made list, get_raja_yoga_details, is not used. It takes
    # the lagna's degree inside its sign for the full longitude, so it reads
    # every chart with Aries rising. Here its rules get the true lagna.
    rows = jhora.charts.rasi_chart(julian_day, place)[:10]
    pairs = jhora.raja_yoga.get_raja_yoga_pairs_from_planet_positions(rows)
    for our_name, their_name in PAIR_YOGAS.items():
        rule = getattr(jhora.raja_yoga, their_name)
        result[our_name] = False
        for first, second in pairs:
            if rule(rows, first, second):
                result[our_name] = True
    return result


def sun_times(jhora, julian_day, place) -> dict:
    """Takes a chart. Gives PyJHora's sunrise and sunset, in hours after
    midnight, and its weekday from sunrise to sunrise (0 is Sunday).
    """
    return {
        "sunrise": float(jhora.drik.sunrise(julian_day, place)[0]),
        "sunset": float(jhora.drik.sunset(julian_day, place)[0]),
        "hindu_weekday": int(jhora.drik.vaara(julian_day, place)),
    }


def panchang_facts(jhora, julian_day, place) -> dict:
    """Takes a chart. Gives PyJHora's panchang at the moment of birth.

    PyJHora's normal sunrise is the one of some temple almanacs: the middle of
    the Sun, without refraction. Its settings can switch refraction on, and can
    choose the middle or the lower edge, but not the upper edge. So the upper
    edge is asked for directly here, and the normal values are saved as well.
    Everything is set back, because the planet strengths also use the sunrise.
    """
    drik = jhora.drik
    facts = {
        "tithi": int(drik.tithi(julian_day, place)[0]),
        "nakshatra": int(drik.nakshatra(julian_day, place)[0]),
        "pada": int(drik.nakshatra(julian_day, place)[1]),
        "yoga": int(drik.yogam(julian_day, place)[0]),
        "karana": int(drik.karana(julian_day, place)[0]),
        "civil_weekday": int(drik.vaara(julian_day, place, False)),
        "normal_setting": sun_times(jhora, julian_day, place),
    }
    # drik only passes calls on to the real module, so the two settings must be
    # changed where the function itself looks for them.
    real_module = drik.sunrise.__globals__
    real_module["RISE_FLAGS"] = swisseph.CALC_RISE
    real_module["SET_FLAGS"] = swisseph.CALC_SET
    facts["upper_edge"] = sun_times(jhora, julian_day, place)
    drik.refresh_planet_flags()
    return facts


def saturn_changes(jhora, julian_day, place, moon_sign) -> list:
    """Takes a chart. Gives when Saturn crosses the edges of the three signs.

    These are the signs before, of and after the birth Moon, so there are four
    edges. Saturn can also cross them backwards. Each row is [sign that Saturn
    enters, local time], in the order of time.
    """
    saturn = SEVEN_PLANETS.index("Saturn")
    first_day = julian_day - SATURN_YEARS_BEFORE * OUR_YEAR_DAYS
    last_day = julian_day + SATURN_YEARS_AFTER * OUR_YEAR_DAYS
    days = []
    for distance in (-1, 0, 1, 2):
        sign = (moon_sign + distance) % 12
        day = first_day
        while True:
            # PyJHora counts the signs from 1 here.
            day = jhora.drik.next_planet_entry_date(
                saturn, day, place, raasi=sign + 1
            )[0]
            if day > last_day:
                break
            days.append(day)
            day = day + 0.5  # go on after this crossing
    days.sort()

    rows = []
    for day in days:
        chart = jhora.charts.rasi_chart(day + 0.5, place)
        rows.append([rows_by_name(chart)["Saturn"][0], day_text(day)])
    return rows


def ashtakavarga_facts(jhora, rows) -> dict:
    """Takes PyJHora's D1 rows. Gives its points, from Aries to Pisces."""
    signs = jhora.utils.get_house_planet_list_from_planet_positions(rows)
    tables, total, _ = jhora.ashtakavarga.get_ashtaka_varga(signs)
    planets = {}
    for number, name in enumerate(SEVEN_PLANETS):
        planets[name] = [int(points) for points in tables[number]]
    return {"planets": planets, "total": [int(points) for points in total]}


def has_kala_sarpa(jhora, rows) -> bool:
    """Takes PyJHora's D1 rows. Gives its yes or no. It counts whole signs."""
    signs = jhora.utils.get_house_planet_list_from_planet_positions(rows)
    return bool(jhora.dosha.kala_sarpa(signs))


def kundli_facts(jhora, birth, julian_day, place) -> dict:
    """Takes a birth. Gives PyJHora's answers for the free kundli."""
    rows = jhora.charts.rasi_chart(julian_day, place)[:10]
    d10 = rows_by_name(jhora.charts.divisional_chart(
        julian_day, place, divisional_chart_factor=10
    ))
    d10_signs = {}
    for name in d10:
        d10_signs[name] = d10[name][0]
    moon_sign = rows_by_name(rows)["Moon"][0]
    return {
        "panchang": panchang_facts(jhora, julian_day, place),
        "saturn_changes": saturn_changes(
            jhora, julian_day, place, moon_sign
        ),
        "kala_sarpa": has_kala_sarpa(jhora, rows),
        "d10_signs": d10_signs,
        "ashtakavarga": ashtakavarga_facts(jhora, rows),
        "pratyantardashas": pratyantardasha_rows(jhora, birth, place),
    }


def name_lists(jhora) -> dict:
    """Gives PyJHora's names of the 30 tithis, 27 yogas and 60 karanas."""
    jhora.utils.set_language("en")
    result = {}
    for our_name, their_name in (
        ("tithis", "TITHI_LIST"), ("yogas", "YOGAM_LIST"),
        ("karanas", "KARANA_LIST"),
    ):
        result[our_name] = list(getattr(jhora.utils, their_name))
    return result


def reference_for(jhora, birth_details: dict) -> dict:
    """Takes one entry of BIRTHS. Gives all of PyJHora's answers for it."""
    birth = datetime.fromisoformat(birth_details["local_time"])
    zone = ZoneInfo(birth_details["tz"])
    offset = birth.replace(tzinfo=zone).utcoffset()
    place = jhora.drik.Place(
        birth_details["name"], birth_details["latitude"],
        birth_details["longitude"], offset.total_seconds() / 3600,
    )
    julian_day = jhora.utils.julian_day_number(
        (birth.year, birth.month, birth.day),
        (birth.hour, birth.minute, birth.second),
    )
    d1 = rows_by_name(jhora.charts.rasi_chart(julian_day, place))
    d9 = rows_by_name(jhora.charts.divisional_chart(
        julian_day, place, divisional_chart_factor=9
    ))
    retrograde = []
    for planet_id in jhora.drik.planets_in_retrograde(julian_day, place):
        retrograde.append(PLANETS[planet_id])

    d9_signs = {}
    for name in d9:
        d9_signs[name] = d9[name][0]
    return {
        "birth": birth_details,
        "utc_offset_hours": offset.total_seconds() / 3600,
        "d1": d1,
        "d9_signs": d9_signs,
        "retrograde": retrograde,
        "dasha": dasha_rows(jhora, birth, place, OUR_YEAR_DAYS),
        "mahadasha_ends_with_pyjhora_year": mahadasha_ends(
            dasha_rows(jhora, birth, place, None)
        ),
        "planets": planet_facts(jhora, julian_day, place, d1, d9),
        "yogas": yoga_facts(jhora, julian_day, place),
        "kundli": kundli_facts(jhora, birth, julian_day, place),
    }


def main():
    """Writes reference.json, or another file given after the command."""
    file = REFERENCE_FILE
    if len(sys.argv) > 1:
        file = Path(sys.argv[1])
    # PyJHora prints a lot while it loads.
    with contextlib.redirect_stdout(io.StringIO()):
        jhora = load_pyjhora()
        charts = []
        for birth_details in BIRTHS:
            charts.append(reference_for(jhora, birth_details))
        names = name_lists(jhora)
    content = {
        "made_with": "PyJHora 5.0.6", "charts": charts, "names": names,
    }
    text = json.dumps(content, indent=1, ensure_ascii=False)
    file.write_text(text + "\n", encoding="utf-8")
    print(f"Saved {len(charts)} charts in {file}")


if __name__ == "__main__":
    main()
