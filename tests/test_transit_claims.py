"""Checks every Jupiter and Saturn claim in the reports against the real sky.

This file reads the finished text of the reports, as a buyer sees it. It works
out the sky again with Swiss Ephemeris directly and has its own tables of lords
and aspects. It does not use the report code for that, so a mistake there cannot
hide itself.

The charts are the main one and five others, the same as in the comparison with
other software (tests/pyjhora/reference.json).

Run it alone to print the tables:  python tests/test_transit_claims.py
"""

import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
import swisseph as swe

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))

from vama import calculate_chart  # noqa: E402
from vama.reports import find_report  # noqa: E402
from vama.reports.base import create_report  # noqa: E402
from vama.writer import SampleWriter  # noqa: E402

NOW = datetime(2026, 12, 8, tzinfo=timezone.utc)
REFERENCE_FILE = PROJECT / "tests" / "pyjhora" / "reference.json"
BIRTHS = [
    item["birth"]
    for item in json.loads(REFERENCE_FILE.read_text(encoding="utf-8"))["charts"]
]
each_birth = pytest.mark.parametrize(
    "birth", BIRTHS, ids=[birth["name"] for birth in BIRTHS]
)

SIGN_NAMES = (
    "Aries Taurus Gemini Cancer Leo Virgo Libra Scorpio Sagittarius Capricorn "
    "Aquarius Pisces"
).split()
LORDS = (
    "Mars Venus Mercury Moon Sun Mercury Venus Mars Jupiter Saturn Saturn "
    "Jupiter"
).split()
MONTH_NAMES = (
    "January February March April May June July August September October "
    "November December"
).split()
BODIES = {
    "Sun": swe.SUN, "Moon": swe.MOON, "Mars": swe.MARS, "Mercury": swe.MERCURY,
    "Jupiter": swe.JUPITER, "Venus": swe.VENUS, "Saturn": swe.SATURN,
}
# Houses counted from the planet, with its own as the 1st.
ASPECTS = {"Jupiter": (5, 7, 9), "Saturn": (3, 7, 10)}
# Signs counted from the Moon (Phaladeepika 26).
HELPS = {"Jupiter": (2, 5, 7, 9, 11), "Saturn": (3, 6, 11)}
SLOWS = {"Jupiter": (), "Saturn": (12, 1, 2, 4, 8)}


# --- The sky, worked out again ---------------------------------------------

def longitude(moment: datetime, body: int) -> float:
    """Takes a UTC time and a body. Gives its Lahiri sidereal longitude."""
    swe.set_ephe_path(str(PROJECT / "vama" / "ephe"))
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    hours = moment.hour + moment.minute / 60 + moment.second / 3600
    day = swe.julday(moment.year, moment.month, moment.day, hours)
    return swe.calc_ut(day, body, swe.FLG_SWIEPH | swe.FLG_SIDEREAL)[0][0]


def sky_sign(planet: str, month: tuple[int, int]) -> int:
    """Takes a planet and (year, month). Gives its sign on the 15th."""
    moment = datetime(month[0], month[1], 15, tzinfo=timezone.utc)
    return int(longitude(moment, BODIES[planet]) // 30)


def count_from(start: int, end: int) -> int:
    """Takes two signs. Gives 1 for the same sign, 2 for the next, and so on."""
    return (end - start) % 12 + 1


def touch(planet: str, sign: int, target: int) -> str:
    """Gives "passes", "aspects" or "", for a planet in sign and a target."""
    if sign == target:
        return "passes"
    if count_from(sign, target) in ASPECTS[planet]:
        return "aspects"
    return ""


def birth_signs(birth: dict) -> dict:
    """Takes a birth. Gives the signs of the lagna and of seven planets."""
    local = datetime.fromisoformat(birth["local_time"])
    moment = local.replace(tzinfo=ZoneInfo(birth["tz"])).astimezone(timezone.utc)
    signs = {}
    for name, body in BODIES.items():
        signs[name] = int(longitude(moment, body) // 30)
    hours = moment.hour + moment.minute / 60
    day = swe.julday(moment.year, moment.month, moment.day, hours)
    angles = swe.houses_ex(
        day, birth["latitude"], birth["longitude"], b"W", swe.FLG_SIDEREAL
    )[1]
    signs["lagna"] = int(angles[0] // 30)
    return signs


# --- Reading dates in the text ---------------------------------------------

DATE = re.compile(rf"({'|'.join(MONTH_NAMES)}) (\d{{4}})")
SPAN = re.compile(
    rf"(?:{DATE.pattern}) to (?:{DATE.pattern})|{DATE.pattern}"
)


def month_number(name: str, year: str) -> int:
    """Takes "March" and "2027". Gives the months since the year 0."""
    return int(year) * 12 + MONTH_NAMES.index(name)


def months_in(text: str) -> set[tuple[int, int]]:
    """Takes "from May 2027 to June 2027 and in August 2027". Gives its months."""
    months = set()
    for match in SPAN.finditer(text):
        groups = match.groups()
        if groups[0]:
            first = month_number(groups[0], groups[1])
            last = month_number(groups[2], groups[3])
        else:
            first = last = month_number(groups[4], groups[5])
        for number in range(first, last + 1):
            months.add((number // 12, number % 12 + 1))
    return months


def make_report(report_id: str, birth: dict):
    """Takes a report id and a birth. Gives the finished report."""
    chart = calculate_chart(
        datetime.fromisoformat(birth["local_time"]), birth["latitude"],
        birth["longitude"], tz=birth["tz"],
    )
    return create_report(find_report(report_id), chart, NOW, SampleWriter())


def claim(report: str, part: str, text: str, sky: str, right: bool) -> dict:
    """Builds one line of the table."""
    return {
        "report": report, "part": part, "claim": text, "sky": sky,
        "right": right,
    }


# --- Career ----------------------------------------------------------------

# The sentences about the place from the Moon, and what each one claims.
CAREER_SENTENCES = (
    ("Jupiter", "helps", re.compile(
        r"Jupiter, the planet of growth, is well placed from your Moon "
        r"([^.]*)\.|Jupiter favours growth ([^.]*)\.")),
    ("Saturn", "helps", re.compile(
        r"Saturn is well placed from your Moon ([^.,]*),|"
        r"Saturn supports steady, lasting work ([^.]*)\.")),
    ("Saturn", "slows", re.compile(r"Saturn asks for patience ([^.,]*)[.,]")),
)
NEUTRAL = re.compile(
    r"Jupiter and Saturn neither help nor slow your work ([^.]*)\."
)
TOUCH_FACT = re.compile(
    r"(Jupiter|Saturn) (passes through|aspects) (your 10th house|the sign of "
    r"your 10th lord, (?:its own place at birth|\w+)): (.*)"
)


def effect_months(planet, effect, months, moon) -> set:
    """Gives the months in which a planet really helps or slows."""
    places = HELPS if effect == "helps" else SLOWS
    found = set()
    for month in months:
        if count_from(moon, sky_sign(planet, month)) in places[planet]:
            found.add(month)
    return found


def real_touch(planet, month, tenth, lord_sign) -> tuple:
    """Gives what a planet touches in a month. The 10th house comes first."""
    sign = sky_sign(planet, month)
    if touch(planet, sign, tenth):
        return touch(planet, sign, tenth), "house"
    if touch(planet, sign, lord_sign):
        return touch(planet, sign, lord_sign), "lord"
    return "", ""


def career_claims(birth: dict) -> list[dict]:
    """Takes a birth. Gives every checked claim of its career report."""
    signs = birth_signs(birth)
    tenth = (signs["lagna"] + 9) % 12
    lord_sign = signs[LORDS[tenth]]
    report = make_report("career", birth)
    claims = []
    for item in report.sections:
        if item["id"].startswith("year_"):
            months = months_in(item["heading"])
            part = item["heading"].split(":")[0]
        elif item["id"] in ("windows", "quiet"):
            months = months_in(item["paragraphs"][0])
            part = "Best months" if item["id"] == "windows" else "Quietest"
            months = set(sorted(months)[:6])
        elif item["id"] == "sky":
            claims.extend(sky_table_claims(item, signs["Moon"]))
            continue
        else:
            continue
        assert len(months) in (6, 12), item["heading"]
        text = " ".join(item["paragraphs"])

        something_acts = False
        for planet, effect, pattern in CAREER_SENTENCES:
            real = effect_months(planet, effect, months, signs["Moon"])
            something_acts = something_acts or bool(real)
            matches = list(pattern.finditer(text))
            assert len(matches) <= 1
            if not matches:
                # Saying nothing is a claim too: nothing may happen then.
                assert not real, (birth["name"], part, planet, effect)
                continue
            dates = matches[0].group(1) or matches[0].group(2)
            places = sorted({
                count_from(signs["Moon"], sky_sign(planet, month))
                for month in months_in(dates)
            })
            claims.append(claim(
                "Career", part, f"{planet} {effect} {dates}",
                f"{planet} in sign {', '.join(map(str, places))} from the Moon",
                months_in(dates) == real,
            ))
        match = NEUTRAL.search(text)
        assert bool(match) == (not something_acts)
        if match:
            claims.append(claim(
                "Career", part,
                f"Both neutral {match.group(1)}",
                "No helping or slowing sign from the Moon",
                months_in(match.group(1)) == months,
            ))

        told = {}
        for fact in item["facts"]:
            match = TOUCH_FACT.fullmatch(fact)
            if not match:
                assert "Jupiter passes" not in fact and "Saturn passes" not in fact
                continue
            planet, verb, target, dates = match.groups()
            key = (verb.split()[0], "house" if "house" in target else "lord")
            right = True
            seen = set()
            for month in months_in(dates):
                right = right and real_touch(
                    planet, month, tenth, lord_sign
                ) == key
                seen.add(SIGN_NAMES[sky_sign(planet, month)])
                told[(planet, month)] = key
            claims.append(claim(
                "Career", part, fact, f"{planet} in {', '.join(sorted(seen))}",
                right,
            ))
        for planet in ("Jupiter", "Saturn"):
            for month in months:
                real = real_touch(planet, month, tenth, lord_sign)
                assert told.get((planet, month), ("", "")) == real
    return claims


def sky_table_claims(item: dict, moon: int) -> list[dict]:
    """Takes the section "sign by sign". Checks each row, month by month.

    A month that is not in the table must be neutral.
    """
    claims = []
    covered = {"Jupiter": set(), "Saturn": set()}
    for name, dates, from_moon, effect in item["table"]["rows"]:
        planet, sign_name = name.split(" in ")
        right = True
        for month in months_in(dates):
            right = right and SIGN_NAMES[sky_sign(planet, month)] == sign_name
            covered[planet].add(month)
        place = count_from(moon, SIGN_NAMES.index(sign_name))
        expected = "Neutral"
        if place in HELPS[planet]:
            expected = "Helps"
        if place in SLOWS[planet]:
            expected = "Asks for patience"
        right = right and effect == expected
        right = right and int(re.match(r"\d+", from_moon).group()) == place
        claims.append(claim(
            "Career", "Sign by sign", f"{name}, {dates}: {from_moon}, {effect}",
            f"{place} from the Moon", right,
        ))
    first = NOW.year * 12 + NOW.month - 1
    for planet in ("Jupiter", "Saturn"):
        all_months = set()
        for number in range(first, first + 60):
            all_months.add((number // 12, number % 12 + 1))
        acts = effect_months(planet, "helps", all_months, moon)
        acts |= effect_months(planet, "slows", all_months, moon)
        assert covered[planet] == acts
    return claims


# --- Spouse ----------------------------------------------------------------

SPOUSE_TOTALS = re.compile(
    r"Jupiter touches at least one of these points in (\d+) of the next 84 "
    r"months, and Saturn in (\d+)\. The number of months in which both do so is "
    r"(\d+)\."
)
SPOUSE_REASON = re.compile(
    r"(For most of this period, |For part of this period, |For another part, )?"
    r"(Jupiter|Saturn) "
    r"(passes through|aspects) (your 7th house|the 7th house counted from your "
    r"Moon|the sign of your 7th lord)\."
)


def spouse_claims(birth: dict) -> list[dict]:
    """Takes a birth. Gives every checked claim of its spouse report."""
    signs = birth_signs(birth)
    seventh = (signs["lagna"] + 6) % 12
    targets = {
        "your": seventh,
        "the 7th": (signs["Moon"] + 6) % 12,
        "the sign": signs[LORDS[seventh]],
    }
    sections = {item["id"]: item for item in make_report("spouse", birth).sections}
    claims = []

    text = " ".join(sections["slow_planets"]["paragraphs"])
    told = {"Jupiter": [], "Saturn": []}
    for planet, dates in sections["slow_planets"]["table"]["rows"]:
        told[planet].append(dates)
    touched = {}
    first = month_number("January", "2027")  # the month after NOW
    for planet in ("Jupiter", "Saturn"):
        real = set()
        for number in range(first, first + 84):
            month = (number // 12, number % 12 + 1)
            for target in targets.values():
                if touch(planet, sky_sign(planet, month), target):
                    real.add(month)
        dates = "; ".join(told[planet])
        claims.append(claim(
            "Spouse", "Seven years",
            f"{planet} touches a marriage point: {dates or 'never'}",
            f"{len(real)} of 84 months", months_in(dates) == real,
        ))
        touched[planet] = real
    totals = SPOUSE_TOTALS.search(text).groups()
    both = touched["Jupiter"] & touched["Saturn"]
    assert [int(number) for number in totals] == [
        len(touched["Jupiter"]), len(touched["Saturn"]), len(both),
    ]

    for section_id, part, opening in (
        ("why", "Best window", "This is what we find from "),
        ("second_window", "Second window", "The period from "),
    ):
        text = " ".join(sections[section_id]["paragraphs"])
        dates = SPAN.search(text.split(opening)[1]).group()
        months = months_in(dates)
        assert len(months) == 6
        for match in SPOUSE_REASON.finditer(text):
            how_long, planet, verb, target = match.groups()
            target_sign = None
            for start, sign in targets.items():
                if target.startswith(start):
                    target_sign = sign
                    break
            number = 0
            for month in months:
                sign = sky_sign(planet, month)
                if touch(planet, sign, target_sign) == verb.split()[0]:
                    number += 1
            needed = 6
            if how_long and "most of" in how_long:
                needed = 4
            elif how_long:
                needed = 2
            claims.append(claim(
                "Spouse", f"{part}, {dates}", match.group().rstrip("."),
                f"{number} of 6 months", number >= needed,
            ))
    return claims


# --- Yogas -----------------------------------------------------------------

# One clause can name several planets, and both slow planets if they do the
# same: "Jupiter and Saturn in the sky both aspect your Sun and Moon".
_BODY = "(?:Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn)"
_TOUCH = (
    rf"(pass(?:es)? over|aspects?) your ((?:{_BODY}, )*{_BODY}(?: and {_BODY})?)"
)
YOGA_TOUCH = re.compile(_TOUCH)
YOGA_CLAUSE = re.compile(
    r"(Jupiter and Saturn|Jupiter|Saturn) in the sky (?:both )?"
    rf"({_TOUCH}(?:,? and {_TOUCH})?)"
)


def yoga_touches(text: str) -> list[tuple]:
    """Takes a text. Gives each (slow planet, what it does, birth planet)."""
    touches = []
    for clause in YOGA_CLAUSE.finditer(text):
        slow, rest = clause.group(1), clause.group(2)
        for verb, names in YOGA_TOUCH.findall(rest):
            kind = "passes over" if "over" in verb else "aspects"
            for planet in slow.split(" and "):
                for name in re.split(", | and ", names):
                    touches.append((planet, kind, name))
    return touches


def test_reading_the_clauses_of_a_yoga():
    """The check below is only as good as this reading."""
    assert yoga_touches(
        "because the Mars mahadasha is running, Jupiter in the sky passes over "
        "your Moon and Mars, and aspects your Sun, and Saturn in the sky "
        "aspects your Moon, Mars and Sun."
    ) == [
        ("Jupiter", "passes over", "Moon"), ("Jupiter", "passes over", "Mars"),
        ("Jupiter", "aspects", "Sun"), ("Saturn", "aspects", "Moon"),
        ("Saturn", "aspects", "Mars"), ("Saturn", "aspects", "Sun"),
    ]
    assert yoga_touches(
        "Jupiter and Saturn in the sky both pass over your Venus and aspect "
        "your Mercury."
    ) == [
        ("Jupiter", "passes over", "Venus"), ("Saturn", "passes over", "Venus"),
        ("Jupiter", "aspects", "Mercury"), ("Saturn", "aspects", "Mercury"),
    ]


def yoga_claims(birth: dict) -> list[dict]:
    """Takes a birth. Gives every checked claim of its yogas report."""
    signs = birth_signs(birth)
    claims = []
    for item in make_report("yogas", birth).sections:
        if not re.fullmatch(r"yoga_\d+", item["id"]):
            continue
        listed = yoga_touches(" ".join(item["paragraphs"]))
        told = set(listed)
        assert len(listed) == len(told)  # nothing is said twice
        real = set()
        names = re.findall(r"\w+", item["heading"].split("(")[-1])
        for planet in ("Jupiter", "Saturn"):
            sign = int(longitude(NOW, BODIES[planet]) // 30)
            for name in names:
                if name in BODIES:
                    kind = touch(planet, sign, signs[name])
                    if kind:
                        verb = "passes over" if kind == "passes" else kind
                        real.add((planet, verb, name))
        assert told == real, (birth["name"], item["heading"])
        for planet, verb, name in sorted(told):
            sign = int(longitude(NOW, BODIES[planet]) // 30)
            claims.append(claim(
                "Yogas", item["heading"].split(" (")[0],
                f"{planet} in the sky {verb} your {name}",
                f"{planet} in {SIGN_NAMES[sign]}, {name} in "
                f"{SIGN_NAMES[signs[name]]}",
                (planet, verb, name) in real,
            ))
    return claims


def all_claims(birth: dict) -> list[dict]:
    """Takes a birth. Gives the claims of all reports that use transits."""
    return career_claims(birth) + spouse_claims(birth) + yoga_claims(birth)


# --- Tests -----------------------------------------------------------------

@each_birth
def test_every_claim_matches_the_sky(birth):
    claims = all_claims(birth)
    for report in ("Career", "Spouse", "Yogas"):
        assert [item for item in claims if item["report"] == report]
    wrong = [item for item in claims if not item["right"]]
    assert wrong == []
    assert len(claims) > 25


@each_birth
def test_business_and_love_make_no_transit_claims(birth):
    for report_id in ("business", "love"):
        for item in make_report(report_id, birth).sections:
            if item["id"] == "when-support":  # checked by the next test
                continue
            text = " ".join([*item["paragraphs"], *item["facts"]])
            # The method may say that Jupiter and Saturn in the sky are
            # counted. A claim about one planet and one point is not allowed,
            # because it is not checked against the sky above.
            assert not re.search(r"in the sky \w+ your", text)
            assert not re.search("(Jupiter|Saturn) passes", text)


def in_four_of_six(answers: list[bool]) -> bool:
    assert len(answers) == 6
    return sum(answers) >= 4


@pytest.mark.parametrize("report_id", [
    "spouse", "love", "career", "business", "wealth", "year", "places",
    "karmic",
])
@each_birth
def test_seven_methods_tell_the_truth_about_the_sky(birth, report_id):
    """The rows of Jupiter and Saturn in "How many methods agree on these
    dates", for every stretch, and the signs that Jupiter passes."""
    item = next(
        item for item in make_report(report_id, birth).sections
        if item["id"] == "when-support"
    )
    signs = birth_signs(birth)
    rows = {row[0]: row[1:] for row in item["table"]["rows"]}
    facts = " ".join(item["facts"])
    house = int(re.search(
        r"(?:Jupiter|Saturn) (?:passes or aspects|reaches) your (\d+)", facts
    )[1])
    main = (signs["lagna"] + house - 1) % 12
    targets = (main, signs[LORDS[main]])
    spans = [sorted(months_in(line)) for line in item["found"]]
    assert len(spans) == len(rows["In all"]) >= 2
    for planet in ("Jupiter", "Saturn"):
        for months, shown in zip(spans, rows[f"{planet} in the sky"]):
            real = in_four_of_six([
                any(touch(planet, sky_sign(planet, month), target)
                    for target in targets)
                for month in months
            ])
            assert (shown == "Yes") == real, (planet, months)
    best = next(
        number for number, line in enumerate(item["found"])
        if line.startswith(("Strongest", "Most active"))
    )
    passed = re.search(r"Jupiter passes (.+?) points; 28", facts)[1]
    named = {name for name in SIGN_NAMES if name in passed}
    assert named == {
        SIGN_NAMES[sky_sign("Jupiter", month)] for month in spans[best]
    }


def test_a_wrong_claim_would_be_found():
    """Moves one date, to show that the check can fail."""
    moon = birth_signs(BIRTHS[0])["Moon"]
    report = make_report("career", BIRTHS[0])
    table = [item for item in report.sections if item["id"] == "sky"][0]
    assert all(item["right"] for item in sky_table_claims(table, moon))
    row = table["table"]["rows"][1]
    assert row[:2] == ["Jupiter in Leo", "July 2027 to November 2027"]
    row[0] = "Jupiter in Virgo"
    assert not all(item["right"] for item in sky_table_claims(table, moon))


# --- Tables ----------------------------------------------------------------

def sign_changes(planet: str, start: datetime, end: datetime) -> list[tuple]:
    """Gives each (time, new sign) at which a planet changes its sign."""
    changes = []
    day = start
    sign = int(longitude(day, BODIES[planet]) // 30)
    while day < end:
        following = day + timedelta(days=1)
        new_sign = int(longitude(following, BODIES[planet]) // 30)
        if new_sign != sign:
            low, high = day, following
            while high - low > timedelta(minutes=1):
                middle = low + (high - low) / 2
                if int(longitude(middle, BODIES[planet]) // 30) == sign:
                    low = middle
                else:
                    high = middle
            changes.append((high, SIGN_NAMES[new_sign]))
        sign = new_sign
        day = following
    return changes


def print_tables() -> None:
    """Prints the sign changes, the totals and every claim, as Markdown."""
    print("## When Jupiter and Saturn change sign\n")
    print("| Planet | Enters | Date (India) |\n|---|---|---|")
    for planet in ("Jupiter", "Saturn"):
        end = datetime(2033, 12, 31, tzinfo=timezone.utc)
        for moment, sign in sign_changes(planet, NOW, end):
            local = moment.astimezone(ZoneInfo("Asia/Kolkata"))
            print(f"| {planet} | {sign} | {local.day} {local:%B %Y} |")

    rows = [(birth, all_claims(birth)) for birth in BIRTHS]
    print("\n## Totals\n")
    print("| Chart | Career | Spouse | Yogas | Right | Wrong |")
    print("|---|---|---|---|---|---|")
    for birth, claims in rows:
        numbers = []
        for report in ("Career", "Spouse", "Yogas"):
            numbers.append(sum(item["report"] == report for item in claims))
        right = sum(item["right"] for item in claims)
        print(f"| {birth['name']} | {numbers[0]} | {numbers[1]} | {numbers[2]} "
              f"| {right} | {len(claims) - right} |")

    for birth, claims in rows:
        print(f"\n## {birth['name']}\n")
        print("| Report | Part | Claim in the report | Swiss Ephemeris | Result |")
        print("|---|---|---|---|---|")
        for item in claims:
            result = "Right" if item["right"] else "WRONG"
            print(f"| {item['report']} | {item['part']} | {item['claim']} "
                  f"| {item['sky']} | {result} |")


if __name__ == "__main__":
    print_tables()
