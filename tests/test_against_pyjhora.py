"""Compares our engine with PyJHora for the main chart and five others.

PyJHora's answers are saved in tests/pyjhora/reference.json. PyJHora itself is
not needed here: see tests/pyjhora/make_reference.py.

Run it alone with:  python tests/test_against_pyjhora.py
It prints every difference, and the strongest planets by both methods.
"""

import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))

from vama import calculate_chart  # noqa: E402
from vama.ashtakavarga import calculate_ashtakavarga  # noqa: E402
from vama.constants import NAKSHATRAS  # noqa: E402
from vama.dasha import pratyantardashas  # noqa: E402
from vama.dashamsa import calculate_dashamsa  # noqa: E402
from vama.kala_sarpa import PRESENT, answer_kala_sarpa  # noqa: E402
from vama.navamsa import calculate_navamsa  # noqa: E402
from vama.panchang import (  # noqa: E402
    YOGAS, calculate_panchang, karana_name, tithi_name,
)
from vama.planet_rules import (  # noqa: E402
    degrees_apart, dignity, friendship, is_combust,
)
from vama.question_strength import (  # noqa: E402
    DIRECTION_HOUSE, SCORED_PLANETS, answer_strength,
)
from vama.sade_sati import (  # noqa: E402
    LAST_AGE, YEAR, find_cycles,
)
from vama.yogas import YOGA_TYPES, find_yogas  # noqa: E402

REFERENCE_FILE = PROJECT / "tests" / "pyjhora" / "reference.json"
SAVED = json.loads(REFERENCE_FILE.read_text(encoding="utf-8"))
REFERENCES = SAVED["charts"]
CHART_NAMES = [reference["birth"]["name"] for reference in REFERENCES]
each_chart = pytest.mark.parametrize("reference", REFERENCES, ids=CHART_NAMES)

ONE_ARCSECOND = 1 / 3600

SIGN_TABLE = (
    "PyJHora's sign table contradicts its own friendship table, which agrees "
    "with ours"
)
WRONG_ROW = (
    "PyJHora's function uses the limit of the planet before it in the list"
)

# Differences where ours was checked and stays. Each line is:
# chart, planet, what is compared: (ours, PyJHora's, why ours stays)
KNOWN_DIFFERENCES = {
    ("New York 2004", "Mercury", "combust"): (
        True, False,
        "9° from the Sun, but on the other side of 0° Aries, which PyJHora's "
        "function does not handle",
    ),
    ("Sao Paulo 1949", "Venus", "sign"): ("neutral", "friend", SIGN_TABLE),
    ("Sao Paulo 1949", "Mars", "combust"): (
        True, False, f"13° from the Sun, limit 17°. {WRONG_ROW} (Moon, 12°)",
    ),
    ("Sao Paulo 1949", "Jupiter", "combust"): (
        False, True,
        f"12° from the Sun, limit 11°. {WRONG_ROW} (Mercury, 14°)",
    ),
    ("London 1950", "Mercury", "sign"): (
        "exalted", "own",
        "Virgo up to 15° is both. PyJHora's table has room for one word",
    ),
    ("Sydney 2007", "Sun", "sign"): ("friend", "neutral", SIGN_TABLE),
    ("Sydney 2007", "Venus", "combust"): (
        False, True,
        f"8.9° from the Sun and retrograde, limit 8°. {WRONG_ROW} "
        "(Jupiter, 11°)",
    ),
}

# PyJHora's yogas, and our ids for the same yoga. PyJHora has one answer for
# the three Viparita yogas.
SAME_YOGA = {
    "Gajakesari": ("gajakesari",),
    "Budhaditya": ("budhaditya",),
    "Ruchaka": ("ruchaka",),
    "Bhadra": ("bhadra",),
    "Hamsa": ("hamsa",),
    "Malavya": ("malavya",),
    "Sasa": ("sasa",),
    "Chandra-Mangal": ("chandra_mangal",),
    "Sunapha": ("sunapha",),
    "Anapha": ("anapha",),
    "Durudhara": ("durudhara",),
    "Kemadruma": ("kemadruma",),
    "Adhi": ("adhi",),
    "Amala": ("amala",),
    "Viparita Raja": ("harsha", "sarala", "vimala"),
    "Neecha Bhanga": ("neecha_bhanga",),
}
# PyJHora has no single yes-or-no rule for these.
NOT_COMPARED = {"raja", "raja_weaker", "yogakaraka", "dhana", "dhana_special"}

SUN_IN_THE_WAY = (
    "The Sun does not count in this yoga. PyJHora lets a Sun in that sign "
    "cancel it"
)
VIPARITA_RULE = (
    "PyJHora does not test the lords of the 6th, 8th and 12th. It tests the "
    "two planets of a Raja yoga"
)
NEECHA_RULE = "PyJHora only looks at planets that also form a Raja yoga"
NOT_ONLY_KIND = (
    "The rule says only kind planets. PyJHora accepts one kind planet among "
    "others"
)

# Yoga differences where ours was checked against the verse and stays.
# chart, yoga: (ours, PyJHora's, why ours stays)
KNOWN_YOGA_DIFFERENCES = {
    ("Mysuru 1989", "Viparita Raja"): (
        True, False,
        "Mars rules the 8th and the Sun rules the 12th, and both sit in the "
        f"12th. {VIPARITA_RULE}",
    ),
    ("New York 2004", "Gajakesari"): (
        False, True,
        "No kind planet is with Jupiter or aspects it. PyJHora counts Jupiter "
        "as its own helper, so this test always passes",
    ),
    ("New York 2004", "Amala"): (
        False, True, f"Mars is also in the 10th. {NOT_ONLY_KIND}",
    ),
    ("New York 2004", "Neecha Bhanga"): (
        True, False,
        "Mercury is debilitated in Pisces, and Jupiter, lord of Pisces, is in "
        f"the 1st. {NEECHA_RULE}",
    ),
    ("Delhi 1999", "Sunapha"): (
        False, True,
        "Only Rahu is in the 2nd from the Moon. The yoga needs one of Mars, "
        "Mercury, Jupiter, Venus and Saturn",
    ),
    ("Delhi 1999", "Durudhara"): (
        False, True, "The same Rahu. Only Venus, in the 12th, counts",
    ),
    ("London 1950", "Sunapha"): (
        False, True,
        "Planets are on both sides of the Moon, so the name is Durudhara",
    ),
    ("London 1950", "Durudhara"): (
        True, False,
        "Mars is in the 2nd from the Moon, and Mercury, Venus and Saturn are "
        f"in the 12th. {SUN_IN_THE_WAY}",
    ),
    ("London 1950", "Amala"): (
        False, True,
        "The Sun, Saturn and Ketu are also in the 10th. " + NOT_ONLY_KIND,
    ),
    ("London 1950", "Viparita Raja"): (
        True, False,
        f"Mars, lord of the 12th, sits in the 12th. {VIPARITA_RULE}",
    ),
    ("London 1950", "Neecha Bhanga"): (
        True, False,
        "Venus is debilitated in Virgo, and Mercury, lord of Virgo, is in the "
        f"10th. {NEECHA_RULE}",
    ),
    ("Sydney 2007", "Viparita Raja"): (
        True, False,
        "Venus, lord of the 8th, and Saturn, lord of the 12th, sit in the "
        f"6th. {VIPARITA_RULE}",
    ),
}

# Sunrise and sunset. PyJHora was asked twice, with two settings.
# setting: (ours, PyJHora's, least and most seconds apart, why ours stays)
KNOWN_SUN_DIFFERENCES = {
    "upper_edge": (
        "upper edge of the Sun, light bent by 34' at the horizon",
        "upper edge of the Sun, light bent by 37' at the horizon",
        10, 20,
        "PyJHora gives no air temperature, so freezing air is taken. 34' is "
        "the value of printed almanacs, and our times agree with "
        "timeanddate.com to the minute",
    ),
    "normal_setting": (
        "upper edge of the Sun, light bent by 34' at the horizon",
        "middle of the Sun, without the bending of light",
        180, 360,
        "That is the sunrise of some temple almanacs. Newspapers, weather "
        "apps and most websites print ours",
    ),
}

# chart: (ours, PyJHora's yes or no, why ours stays)
KNOWN_KALA_SARPA_DIFFERENCES = {
    "London 1950": (
        "Not present, but close", True,
        "Saturn is 1° outside the line, in the same sign as Ketu. PyJHora "
        "counts whole signs, we count degrees. The page says that rules "
        "differ",
    ),
}

# PyJHora writes these two names in another way.
OTHER_SPELLING = {"Vishti (Bhadra)": "Vishti", "Variyan": "Variyana"}


def our_chart(reference: dict):
    """Takes one saved chart. Gives the same chart from our engine."""
    birth = reference["birth"]
    return calculate_chart(
        datetime.fromisoformat(birth["local_time"]),
        birth["latitude"],
        birth["longitude"],
        tz=birth["tz"],
    )


def pyjhora_sign_level(facts: dict) -> str:
    """Takes PyJHora's facts about a planet. Gives a word like our dignity."""
    if facts["moolatrikona"]:
        return "moolatrikona"
    return facts["sign_table"]


def strength_differences(reference: dict) -> dict:
    """Takes one saved chart. Gives {(chart, planet, what): (ours, theirs)}."""
    chart = our_chart(reference)
    chart_name = reference["birth"]["name"]
    sun = chart.planets["Sun"]
    differences = {}
    for name in SCORED_PLANETS:
        planet = chart.planets[name]
        facts = reference["planets"][name]

        our_level = dignity(
            name, planet.point.sign_index, planet.point.degree_in_sign
        )
        their_level = pyjhora_sign_level(facts)
        if our_level != their_level:
            key = (chart_name, name, "sign")
            differences[key] = (our_level, their_level)

        we_say_combust = is_combust(planet, sun)
        if we_say_combust != facts["combust"]:
            key = (chart_name, name, "combust")
            differences[key] = (we_say_combust, facts["combust"])
    return differences


def yoga_differences(reference: dict) -> dict:
    """Takes one saved chart. Gives {(chart, yoga): (ours, theirs)}."""
    chart_name = reference["birth"]["name"]
    our_ids = set()
    for yoga in find_yogas(our_chart(reference)):
        our_ids.add(yoga["id"])

    differences = {}
    for name, theirs in reference["yogas"].items():
        ours = False
        for yoga_id in SAME_YOGA[name]:
            if yoga_id in our_ids:
                ours = True
        if ours != theirs:
            differences[(chart_name, name)] = (ours, theirs)
    return differences


def our_dasha_rows(chart) -> list:
    """Takes a chart. Gives [mahadasha lord, antardasha lord, start, end]."""
    rows = []
    for maha in chart.dasha.mahadashas:
        for antar in maha.antardashas:
            rows.append([maha.lord, antar.lord, antar.start, antar.end])
    return rows


def to_utc(text: str, reference: dict) -> datetime:
    """Takes a saved local time. Gives the moment in UTC.

    PyJHora keeps the birth's distance from UTC for the whole life.
    """
    offset = timedelta(hours=reference["utc_offset_hours"])
    return datetime.fromisoformat(text).replace(tzinfo=timezone(offset))


# --- Positions and D9 ------------------------------------------------------

def test_there_are_six_charts_and_the_first_is_the_main_one():
    assert len(REFERENCES) == 6
    birth = REFERENCES[0]["birth"]
    assert birth["local_time"] == "1989-09-06T08:40:00"
    assert birth["name"] == "Mysuru 1989"


@each_chart
def test_positions(reference):
    """The lagna and all nine planets, to one second of arc."""
    chart = our_chart(reference)
    points = {"Lagna": chart.lagna.point}
    for planet in chart.planets.values():
        points[planet.name] = planet.point
    assert set(points) == set(reference["d1"])
    for name, point in points.items():
        sign, degree = reference["d1"][name]
        assert point.sign_index == sign, name
        distance = degrees_apart(point.longitude, sign * 30 + degree)
        assert distance < ONE_ARCSECOND, name


@each_chart
def test_retrograde_planets(reference):
    chart = our_chart(reference)
    ours = []
    for planet in chart.planets.values():
        if planet.retrograde:
            ours.append(planet.name)
    assert sorted(ours) == sorted(reference["retrograde"])


@each_chart
def test_d9(reference):
    """The D9 sign and house of the lagna and all nine planets."""
    navamsa = calculate_navamsa(our_chart(reference))
    theirs = reference["d9_signs"]
    assert navamsa.lagna_sign_index == theirs["Lagna"]
    assert len(navamsa.planets) == 9
    for planet in navamsa.planets:
        assert planet.sign_index == theirs[planet.name], planet.name
        their_house = (theirs[planet.name] - theirs["Lagna"]) % 12 + 1
        assert planet.house == their_house, planet.name


# --- Dashas ----------------------------------------------------------------

@each_chart
def test_every_dasha_date(reference):
    """All mahadashas and antardashas, to two seconds, with the same year."""
    chart = our_chart(reference)
    theirs = []
    for maha, antar, start, end in reference["dasha"]:
        start = to_utc(start, reference)
        end = to_utc(end, reference)
        # PyJHora also lists the periods before birth. Ours begin at birth.
        if end > chart.utc_time:
            theirs.append([maha, antar, max(start, chart.utc_time), end])
    # Ours go on for one more mahadasha, to cover 120 years.
    ours = our_dasha_rows(chart)[:len(theirs)]
    assert len(ours) == len(theirs) > 70
    for our_row, their_row in zip(ours, theirs):
        assert our_row[:2] == their_row[:2]
        for column in (2, 3):
            gap = abs(our_row[column] - their_row[column])
            assert gap < timedelta(seconds=2), our_row


@each_chart
def test_pyjhoras_own_year_moves_dates_by_days_only(reference):
    """PyJHora normally uses the Sun's true year. Ours has 365.25 days."""
    shift = largest_year_shift(reference)
    assert timedelta(0) < shift < timedelta(days=5)


def largest_year_shift(reference: dict) -> timedelta:
    """Takes one saved chart. Gives how far the mahadasha ends move at most."""
    largest = timedelta(0)
    mahadashas = our_chart(reference).dasha.mahadashas
    theirs = reference["mahadasha_ends_with_pyjhora_year"]
    for ours, (lord, end) in zip(mahadashas, theirs):
        assert ours.lord == lord
        largest = max(largest, abs(ours.end - to_utc(end, reference)))
    return largest


# --- Planet strengths ------------------------------------------------------

@each_chart
def test_friendship_and_best_direction(reference):
    for name in SCORED_PLANETS:
        facts = reference["planets"][name]
        assert DIRECTION_HOUSE[name] == facts["best_direction_house"], name
        if facts["sign_lord"] != name:
            ours = friendship(name, facts["sign_lord"])
            assert ours == facts["sees_sign_lord_as"], name


@each_chart
def test_sign_strength_and_combustion(reference):
    """Only the known differences, and every one of those."""
    chart_name = reference["birth"]["name"]
    expected = {}
    for key, (ours, theirs, _) in KNOWN_DIFFERENCES.items():
        if key[0] == chart_name:
            expected[key] = (ours, theirs)
    assert strength_differences(reference) == expected


def test_moon_in_taurus_is_moolatrikona_after_3_degrees():
    """This comparison found the mistake: we called it exalted."""
    new_york = REFERENCES[CHART_NAMES.index("New York 2004")]
    moon = our_chart(new_york).planets["Moon"].point
    assert moon.sign == "Taurus" and moon.degree_in_sign > 3
    assert new_york["planets"]["Moon"]["moolatrikona"]
    assert dignity("Moon", moon.sign_index, moon.degree_in_sign) == "moolatrikona"


# --- Yogas -----------------------------------------------------------------

@each_chart
def test_yogas(reference):
    """Only the known differences, and every one of those."""
    chart_name = reference["birth"]["name"]
    expected = {}
    for key, (ours, theirs, _) in KNOWN_YOGA_DIFFERENCES.items():
        if key[0] == chart_name:
            expected[key] = (ours, theirs)
    assert set(reference["yogas"]) == set(SAME_YOGA)
    assert yoga_differences(reference) == expected


def test_every_yoga_is_compared_or_listed_as_not_compared():
    compared = set()
    for yoga_ids in SAME_YOGA.values():
        compared.update(yoga_ids)
    assert compared | NOT_COMPARED == set(YOGA_TYPES)
    assert not compared & NOT_COMPARED


# --- The free kundli -------------------------------------------------------

def hours_after_midnight(moment: datetime) -> float:
    """Takes a local time. Gives for example 6.5 for 6:30 in the morning."""
    seconds = moment.second + moment.microsecond / 1e6
    return moment.hour + moment.minute / 60 + seconds / 3600


def sun_gaps(reference: dict, setting: str) -> tuple[float, float]:
    """Takes one saved chart and one of PyJHora's two settings.

    Gives how many seconds PyJHora's sunrise is after ours, and its sunset.
    """
    panchang = calculate_panchang(our_chart(reference))
    theirs = reference["kundli"]["panchang"][setting]
    sunrise = theirs["sunrise"] - hours_after_midnight(panchang.sunrise)
    sunset = theirs["sunset"] - hours_after_midnight(panchang.sunset)
    return sunrise * 3600, sunset * 3600


@each_chart
def test_panchang(reference):
    """Tithi, nakshatra, pada, yoga, karana and both weekdays."""
    ours = calculate_panchang(our_chart(reference))
    theirs = reference["kundli"]["panchang"]
    assert ours.tithi_number == theirs["tithi"]
    assert ours.nakshatra == NAKSHATRAS[theirs["nakshatra"] - 1]
    assert ours.pada == theirs["pada"]
    assert ours.yoga_number == theirs["yoga"]
    assert ours.karana_number == theirs["karana"]

    days = (
        "Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
        "Saturday",
    )
    assert ours.civil_weekday == days[theirs["civil_weekday"]]
    for setting in KNOWN_SUN_DIFFERENCES:
        assert ours.weekday == days[theirs[setting]["hindu_weekday"]]


def test_names_of_tithis_yogas_and_karanas():
    """All 30, 27 and 60 of them, in the right places."""
    ours = {
        "tithis": [tithi_name(number) for number in range(1, 31)],
        "yogas": list(YOGAS),
        "karanas": [karana_name(number) for number in range(1, 61)],
    }
    for kind, names in SAVED["names"].items():
        theirs = [OTHER_SPELLING.get(name, name) for name in names]
        assert ours[kind] == theirs


@each_chart
@pytest.mark.parametrize("setting", KNOWN_SUN_DIFFERENCES)
def test_sunrise_and_sunset(reference, setting):
    """Only the known difference, in the same direction everywhere."""
    _, _, least, most, _ = KNOWN_SUN_DIFFERENCES[setting]
    sunrise, sunset = sun_gaps(reference, setting)
    if setting == "upper_edge":
        assert least < -sunrise < most  # theirs is earlier
        assert least < sunset < most
    else:
        assert least < sunrise < most
        assert least < -sunset < most


def pyjhora_stays(reference: dict) -> list:
    """Takes one saved chart. Gives [sign, start, end] of Saturn's stays.

    Only stays in the three signs of Sade Sati, from about ten years before
    birth to age 110.
    """
    rows = []
    for sign, text in reference["kundli"]["saturn_changes"]:
        rows.append((sign, to_utc(text, reference)))
    moon_sign = reference["d1"]["Moon"][0]
    stays = []
    for (sign, start), (_, end) in zip(rows, rows[1:]):
        # 0, 1 and 2 are the signs before, of and after the Moon.
        if (sign - moon_sign + 1) % 12 <= 2:
            stays.append([sign, start, end])
    return stays


@each_chart
def test_saturn_in_sade_sati(reference):
    """Every stay of every cycle, to ten seconds, and none is missing."""
    chart = our_chart(reference)
    cycles = find_cycles(chart)
    ours = []
    for cycle in cycles:
        ours.extend(cycle.stays)
    assert len(ours) > 12

    # PyJHora's list also has stays of cycles before birth and after age 100.
    ten_seconds = timedelta(seconds=10)
    theirs = []
    for sign, start, end in pyjhora_stays(reference):
        if end < cycles[0].start - ten_seconds:
            assert end < chart.utc_time
        elif start > cycles[-1].end + ten_seconds:
            assert start > chart.utc_time + LAST_AGE * YEAR
        else:
            theirs.append([sign, start, end])

    assert len(ours) == len(theirs)
    for stay, (sign, start, end) in zip(ours, theirs):
        assert stay.sign_index == sign
        assert abs(stay.start - start) < ten_seconds
        assert abs(stay.end - end) < ten_seconds


def kala_sarpa_differences() -> dict:
    """Gives {chart: (our result, PyJHora's yes or no)} where they differ."""
    differences = {}
    for reference in REFERENCES:
        ours = answer_kala_sarpa(our_chart(reference))["result"]
        theirs = reference["kundli"]["kala_sarpa"]
        if (ours == PRESENT) != theirs:
            differences[reference["birth"]["name"]] = (ours, theirs)
    return differences


def test_kala_sarpa():
    """Only the known difference."""
    expected = {}
    for name, (ours, theirs, _) in KNOWN_KALA_SARPA_DIFFERENCES.items():
        expected[name] = (ours, theirs)
    assert kala_sarpa_differences() == expected


@each_chart
def test_d10(reference):
    """The D10 sign and house of the lagna and all nine planets."""
    dashamsa = calculate_dashamsa(our_chart(reference))
    theirs = reference["kundli"]["d10_signs"]
    assert dashamsa.lagna_sign_index == theirs["Lagna"]
    assert len(dashamsa.planets) == 9
    for planet in dashamsa.planets:
        assert planet.sign_index == theirs[planet.name], planet.name
        their_house = (theirs[planet.name] - theirs["Lagna"]) % 12 + 1
        assert planet.house == their_house, planet.name


@each_chart
def test_ashtakavarga(reference):
    """All seven tables and their sum, for all twelve signs."""
    ours = calculate_ashtakavarga(our_chart(reference))
    theirs = reference["kundli"]["ashtakavarga"]
    assert set(ours.planets) == set(theirs["planets"])
    for name, points in ours.planets.items():
        assert list(points) == theirs["planets"][name], name
    assert list(ours.total) == theirs["total"]


@each_chart
@pytest.mark.parametrize("which", ["at_birth", "on_day"])
def test_pratyantardashas(reference, which):
    """The third level of two antardashas, to two seconds."""
    chart = our_chart(reference)
    rows = reference["kundli"]["pratyantardashas"][which]
    assert len(rows) == 9
    maha_lord, antar_lord = rows[0][:2]
    middle = to_utc(rows[8][4], reference) - timedelta(days=1)
    maha, antar = chart.dasha.at(middle)
    assert (maha.lord, antar.lord) == (maha_lord, antar_lord)

    theirs = []
    for _, _, lord, start, end in rows:
        start = to_utc(start, reference)
        end = to_utc(end, reference)
        # PyJHora also lists the parts before birth. Ours begin at birth.
        if end > chart.utc_time:
            theirs.append((lord, max(start, chart.utc_time), end))
    ours = pratyantardashas(maha, antar, chart.dasha.year_days)
    assert len(ours) == len(theirs)
    for period, (lord, start, end) in zip(ours, theirs):
        assert period.lord == lord
        assert abs(period.start - start) < timedelta(seconds=2)
        assert abs(period.end - end) < timedelta(seconds=2)


# --- Only a test tool ------------------------------------------------------

def test_the_live_app_never_uses_pyjhora():
    """No file imports it. The website may name it in a sentence."""
    files = [PROJECT / "app.py"]
    for folder in ("vama", "vama_web", "scripts"):
        files.extend((PROJECT / folder).rglob("*.py"))
    assert len(files) > 20
    # The package is called jhora: "import jhora", "from jhora.x import y" or
    # its name as a text for an import function.
    use = re.compile(r"""\b(import|from)\s+jhora|["']jhora""", re.IGNORECASE)
    for file in files:
        assert not use.search(file.read_text(encoding="utf-8")), file

    requirements = (PROJECT / "requirements.txt").read_text(encoding="utf-8")
    assert "jhora" not in requirements.lower()


# --- Tables ----------------------------------------------------------------

def print_tables():
    """Prints the differences and the strongest planets."""
    print("Differences in planet strength")
    for reference in REFERENCES:
        for key, (ours, theirs) in strength_differences(reference).items():
            reason = "NOT EXPLAINED"
            if key in KNOWN_DIFFERENCES:
                reason = KNOWN_DIFFERENCES[key][2]
            chart_name, planet, what = key
            print(f"- {chart_name}, {planet}, {what}: ours {ours}, "
                  f"PyJHora {theirs}. {reason}.")

    print("\nDifferences in yogas")
    for reference in REFERENCES:
        for key, (ours, theirs) in yoga_differences(reference).items():
            reason = "NOT EXPLAINED"
            if key in KNOWN_YOGA_DIFFERENCES:
                reason = KNOWN_YOGA_DIFFERENCES[key][2]
            chart_name, yoga = key
            print(f"- {chart_name}, {yoga}: ours {ours}, PyJHora {theirs}. "
                  f"{reason}.")

    print("\nDifferences in Kala Sarpa")
    for name, (ours, theirs) in kala_sarpa_differences().items():
        reason = "NOT EXPLAINED"
        if name in KNOWN_KALA_SARPA_DIFFERENCES:
            reason = KNOWN_KALA_SARPA_DIFFERENCES[name][2]
        print(f"- {name}: ours {ours}, PyJHora {theirs}. {reason}.")

    print("\nDifferences in sunrise and sunset, PyJHora minus ours")
    for setting, known in KNOWN_SUN_DIFFERENCES.items():
        print(f"- Ours: {known[0]}. PyJHora: {known[1]}. {known[4]}.")
        for reference in REFERENCES:
            sunrise, sunset = sun_gaps(reference, setting)
            print(f"  {reference['birth']['name']}: sunrise {sunrise:+.0f} "
                  f"seconds, sunset {sunset:+.0f} seconds")

    print("\nLargest move of a mahadasha end with PyJHora's own year")
    for reference in REFERENCES:
        days = largest_year_shift(reference) / timedelta(days=1)
        print(f"- {reference['birth']['name']}: {days:.1f} days")

    print("\nStrongest planet: our points, and PyJHora's Shadbala (strength "
          "divided by what the planet needs)")
    for reference in REFERENCES:
        ranking = answer_strength(our_chart(reference))["ranking"]
        facts = reference["planets"]
        strongest = max(facts, key=lambda name: facts[name]["shadbala_ratio"])
        print(f"- {reference['birth']['name']}: {ranking[0]['names']}, "
              f"and {strongest}")


if __name__ == "__main__":
    print_tables()
