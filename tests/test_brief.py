"""Your chart in brief: the five short texts at the top of the free kundli."""

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from made_up_charts import main_chart
from vama import brief, calculate_chart
from vama.brief import (
    BIRTH_STARS, LAGNAS, MOON_SIGNS, SHORT_AREAS, chart_brief, dasha_item,
    strength_item,
)
from vama.constants import NAKSHATRAS, SIGNS
from vama.planet_rules import HOUSE_AREAS, houses_touched
from vama.question_dasha import answer_dasha
from vama.question_strength import answer_strength
from vama.reports.checks import FORBIDDEN, count_words

NOW = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
MOST_WORDS = 35
# Two planets can bring up the areas of four houses each.
MOST_WORDS_FOR_DASHA = 48

PROJECT = Path(__file__).resolve().parent.parent
REFERENCE_FILE = PROJECT / "tests" / "pyjhora" / "reference.json"
# The six births of the comparison with PyJHora, with PyJHora's answers.
REFERENCE = json.loads(REFERENCE_FILE.read_text(encoding="utf-8"))["charts"]

TABLES = {
    "Moon signs": MOON_SIGNS,
    "birth stars": BIRTH_STARS,
    "lagnas": LAGNAS,
}
EVERY_ROW = []
for table_name, table in TABLES.items():
    for key, (text, source) in table.items():
        EVERY_ROW.append(
            pytest.param(text, source, id=f"{table_name}: {key}")
        )

# Subjects the old books write about and this page does not. The word list of
# the reports (FORBIDDEN) covers death, illness, fear and remedies.
LEFT_OUT = re.compile(
    r"\b(?:wife|wives|husband|women|woman|man|men|he|his|him|she|her|sons?"
    r"|daughters?|children|caste|brahmins?|servants?|body|limbs|eyes|nose"
    r"|tall|short|fat|lean|beautiful|handsome|thie(?:f|ves)|cruel|sinful"
    r"|wicked|stupid|silly|dull|greedy|miser|lust\w*|sexual|poor|rich|king"
    r"|will)\b",
    re.IGNORECASE,
)


def chart_of(birth):
    """Takes a birth of reference.json. Gives its chart."""
    return calculate_chart(
        datetime.fromisoformat(birth["local_time"]),
        birth["latitude"], birth["longitude"], tz=birth["tz"],
    )


def many_charts():
    """Gives 200 charts spread over 90 years and all times of day."""
    charts = []
    for number in range(200):
        born = datetime(1930, 1, 1) + timedelta(days=165 * number,
                                                hours=7 * number)
        charts.append(calculate_chart(born, 17.385, 78.4867,
                                      tz="Asia/Kolkata"))
    return charts


def check_item(item):
    """Takes one of the five dicts. Checks its shape, length and words."""
    assert set(item) == {"title", "text", "source"}
    for value in item.values():
        assert value == value.strip() and value
        assert "—" not in value and "–" not in value
        assert "  " not in value
        assert not FORBIDDEN.search(value), value
    most = MOST_WORDS
    if item["title"].startswith("Now: "):
        most = MOST_WORDS_FOR_DASHA
    assert count_words(item["text"]) <= most, item["text"]
    assert item["text"].endswith(".")


# --- The tables ------------------------------------------------------------

def test_tables_are_complete():
    """All 12 signs, 27 stars and 12 lagnas, in the order of the zodiac."""
    assert tuple(MOON_SIGNS) == SIGNS
    assert tuple(BIRTH_STARS) == NAKSHATRAS
    assert tuple(LAGNAS) == SIGNS


@pytest.mark.parametrize("text, source", EVERY_ROW)
def test_every_row(text, source):
    """One or two short sentences, calm words and a verse to look up."""
    check_item({"title": "Title", "text": text, "source": source})
    assert 12 <= count_words(text)
    assert text.count(".") in (1, 2)
    assert not LEFT_OUT.search(text), LEFT_OUT.search(text)
    # Every sentence must read as tradition, not as a fact about the visitor.
    for sentence in text.split(". "):
        assert re.search(
            r"Tradition links|The old books describe|(?:is|are)(?: also)? said",
            sentence,
        ), sentence
    for part in re.split(r", | and ", source):
        assert re.fullmatch(
            r"(?:Brihat Jataka|Saravali|Phaladeepika|Jataka Parijata|Horasara)"
            r" \d+\.\d+|Satyacharya", part
        ), part


@pytest.mark.parametrize("table", TABLES.values(), ids=TABLES)
def test_rows_differ(table):
    texts = {text for text, source in table.values()}
    assert len(texts) == len(table)


def test_verse_numbers():
    """The verses follow the zodiac, so a wrong number would show."""
    for number, sign in enumerate(SIGNS, start=1):
        assert f"Brihat Jataka 17.{number}" in re.split(
            r" and ", MOON_SIGNS[sign][1]
        )
        if sign != "Scorpio":
            assert f"Phaladeepika 9.{number}" in re.split(
                r", | and ", LAGNAS[sign][1]
            )
    # Brihat Jataka 16 has two stars in each verse. Only verse 4 has one,
    # Punarvasu. The row of Ashlesha uses other books.
    verses = [1, 1, 2, 2, 3, 3, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11,
              11, 12, 12, 13, 13, 14, 14]
    for star, verse in zip(NAKSHATRAS, verses, strict=True):
        if star != "Ashlesha":
            assert BIRTH_STARS[star][1].startswith(f"Brihat Jataka 16.{verse}")


def test_short_areas_agree_with_the_long_ones():
    """No life area here that the free question does not name."""
    assert list(SHORT_AREAS) == list(HOUSE_AREAS)
    for house, words in SHORT_AREAS.items():
        for word in words:
            assert word in HOUSE_AREAS[house]


# --- Golden charts ---------------------------------------------------------

def test_main_chart():
    """Vishakha, Virgo lagna, Mercury until 2036, the Moon until 2027."""
    moon, star, lagna, dasha, strongest = chart_brief(main_chart(), NOW)

    assert moon["title"] == "Moon in Libra (Tula rashi)"
    assert moon["text"] == MOON_SIGNS["Libra"][0]
    assert moon["source"] == "Brihat Jataka 17.7, the Moon in the signs"

    assert star["title"] == "Birth star Vishakha (nakshatra)"
    assert star["text"] == BIRTH_STARS["Vishakha"][0]
    assert star["source"] == (
        "Brihat Jataka 16.9 and Horasara 28.16, the birth stars"
    )

    assert lagna["title"] == "Kanya lagna (Virgo rising)"
    assert lagna["text"] == LAGNAS["Virgo"][0]
    assert "Phaladeepika 9.6 and Jataka Parijata 9.106" in lagna["source"]

    # Mercury rules 1 and 10 and sits in 1. The Moon rules 11 and sits in 2.
    assert dasha["title"] == "Now: Mercury mahadasha, Moon antardasha"
    assert dasha["text"] == (
        "Mercury leads the long period, until April 2036. It tends to bring "
        "up: self and career. The shorter one, until October 2027, belongs to "
        "the Moon: family, money, gains and friends."
    )

    assert strongest["title"] == "Strongest planet: Mercury"
    assert strongest["text"] == (
        "Mercury scores highest in this chart. It stands for thinking, speech "
        "and trade, and its strength often shows as quick learning and clear "
        "communication."
    )


# Titles on 8 December 2026: Moon sign, star, lagna, dasha, strongest.
OTHER_GOLDEN = {
    "New York 2004": (
        "Taurus", "Rohini", "Leo", ("Rahu", "Mercury"), "planet: Moon"),
    "Sao Paulo 1949": (
        "Cancer", "Ashlesha", "Aquarius", ("Jupiter", "Jupiter"),
        "planet: Jupiter"),
    "Delhi 1999": (
        "Gemini", "Ardra", "Pisces", ("Saturn", "Saturn"), "planet: Venus"),
    "London 1950": (
        "Libra", "Vishakha", "Sagittarius", ("Sun", "Jupiter"),
        "planets: Sun and Saturn"),
    "Sydney 2007": (
        "Cancer", "Ashlesha", "Pisces", ("Ketu", "Mercury"),
        "planet: Jupiter"),
}


def test_other_golden_charts():
    births = {item["birth"]["name"]: item["birth"] for item in REFERENCE}
    for name, expected in OTHER_GOLDEN.items():
        moon_sign, star_name, lagna_sign, lords, planets = expected
        moon, star, lagna, dasha, strongest = chart_brief(
            chart_of(births[name]), NOW
        )
        assert moon["title"].startswith(f"Moon in {moon_sign} (")
        assert star["title"] == f"Birth star {star_name} (nakshatra)"
        assert lagna["title"].endswith(f"lagna ({lagna_sign} rising)")
        assert dasha["title"] == (
            f"Now: {lords[0]} mahadasha, {lords[1]} antardasha"
        )
        assert strongest["title"] == f"Strongest {planets}"


@pytest.mark.parametrize("number", range(len(REFERENCE)))
def test_agrees_with_pyjhora(number):
    """The signs, the star and the running lords are those of PyJHora."""
    reference = REFERENCE[number]
    moon, star, lagna, dasha, strongest = chart_brief(
        chart_of(reference["birth"]), NOW
    )
    moon_sign, moon_degree = reference["d1"]["Moon"]
    moon_star = int((moon_sign * 30 + moon_degree) * 27 / 360)
    assert moon["text"] == MOON_SIGNS[SIGNS[moon_sign]][0]
    assert star["text"] == BIRTH_STARS[NAKSHATRAS[moon_star]][0]
    assert lagna["text"] == LAGNAS[SIGNS[reference["d1"]["Lagna"][0]]][0]

    running = None
    for maha, antar, start, end in reference["dasha"]:
        if start <= NOW.isoformat() < end:
            running = (maha, antar)
    assert dasha["title"] == (
        f"Now: {running[0]} mahadasha, {running[1]} antardasha"
    )


# --- Every kind of chart ---------------------------------------------------

def test_many_charts():
    """Always five good texts, and no two that open in the same way."""
    for chart in many_charts():
        items = chart_brief(chart, NOW)
        assert len(items) == 5
        for item in items:
            check_item(item)
        openings = {" ".join(item["text"].split()[:2]) for item in items}
        # A planet can lead the dasha and also be the strongest, so the last
        # two are compared by three words.
        assert len({i["text"].split()[0] for i in items[:3]}) == 3
        assert len(openings) >= 4
        assert items[3]["text"].split()[:3] != items[4]["text"].split()[:3]


def test_dasha_in_every_period():
    """Lords, dates and life areas are those of dasha.py and question 1."""
    for chart in many_charts()[::25]:
        zone = chart.local_time.tzinfo
        for maha in chart.dasha.mahadashas:
            for antar in maha.antardashas:
                middle = antar.start + (antar.end - antar.start) / 2
                item = dasha_item(chart, middle)
                check_item(item)
                assert item["title"] == (
                    f"Now: {maha.lord} mahadasha, {antar.lord} antardasha"
                )
                maha_end = f"{maha.end.astimezone(zone):%B %Y}"
                antar_end = f"{antar.end.astimezone(zone):%B %Y}"
                dates = re.findall(r"until (\w+ \d{4})", item["text"])
                assert dates == [maha_end, antar_end]

                answer = answer_dasha(chart, middle)
                assert answer["maha"]["end"].endswith(maha_end[-4:])
                assert answer["antar"]["end"].endswith(antar_end[-4:])
                for lord in (maha.lord, antar.lord):
                    for house in houses_touched(chart, lord):
                        for word in SHORT_AREAS[house]:
                            assert word in item["text"]


def test_rahu_and_ketu_are_read_through_the_lord_of_their_sign():
    """They rule no sign. The free question uses the same houses."""
    for chart in many_charts()[::10]:
        for node in ("Rahu", "Ketu"):
            placement = chart.planets[node]
            houses = {placement.house}
            houses.update(houses_touched(chart, placement.point.sign_lord))
            expected = []
            for house in sorted(houses):
                expected += SHORT_AREAS[house]
            words = brief.short_areas_text(chart, node)
            assert words == brief.join_words(expected)


# --- No period is running --------------------------------------------------

def test_before_birth():
    """A birth in the future has no period yet, but the first is known."""
    chart = main_chart()
    first = chart.dasha.mahadashas[0]
    for moment in (chart.utc_time - timedelta(seconds=1),
                   chart.utc_time - timedelta(days=20000)):
        item = dasha_item(chart, moment)
        check_item(item)
        assert item["title"] == "Dasha periods start at birth"
        assert f"the {first.lord} mahadasha" in item["text"]
        end = first.end.astimezone(chart.local_time.tzinfo)
        assert f"until {end:%B %Y}." in item["text"]
        assert len(chart_brief(chart, moment)) == 5


def test_chart_of_a_future_birth():
    chart = calculate_chart(
        datetime(2030, 1, 1, 6, 0), 17.385, 78.4867, tz="Asia/Kolkata"
    )
    items = chart_brief(chart, NOW)
    assert items[3]["title"] == "Dasha periods start at birth"
    for item in items:
        check_item(item)


def test_first_and_last_moment():
    """The first period starts at birth. The end itself is outside."""
    chart = main_chart()
    last = chart.dasha.mahadashas[-1]
    assert dasha_item(chart, chart.utc_time)["title"].startswith("Now: ")
    just_before = last.end - timedelta(seconds=1)
    assert dasha_item(chart, just_before)["title"].startswith("Now: ")

    item = dasha_item(chart, last.end)
    check_item(item)
    assert item["title"] == "No dasha period now"
    end = last.end.astimezone(chart.local_time.tzinfo)
    assert f"ended in {end:%B %Y}" in item["text"]


def test_the_last_period_is_at_least_120_years_after_birth():
    for chart in many_charts()[::25]:
        years = (chart.dasha.mahadashas[-1].end - chart.utc_time).days / 365.25
        assert years >= 120 - 0.01


# --- Strongest planet ------------------------------------------------------

def test_strongest_is_that_of_question_2():
    for chart in many_charts():
        names = answer_strength(chart)["ranking"][0]["names"]
        assert strength_item(chart)["title"].endswith(f": {names}")


@pytest.mark.parametrize("planets", [
    ["Sun"], ["Moon", "Venus"], ["Sun", "Mercury", "Saturn"],
    ["Sun", "Moon", "Mars", "Mercury"],
    ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"],
])
def test_ties(monkeypatch, planets):
    """One to seven planets can share the first place."""
    names = brief.join_words(planets)
    answer = {"ranking": [{"planets": planets, "names": names}]}
    monkeypatch.setattr(brief, "answer_strength", lambda chart: answer)
    item = strength_item(SimpleNamespace())
    check_item(item)
    for planet in planets:
        assert planet in item["text"]
    if len(planets) == 1:
        assert item["text"].startswith("The Sun scores highest")
    elif len(planets) <= 3:
        assert item["text"].count("stands for") == len(planets)
    else:
        assert "No single planet stands out" in item["text"]
