"""The shared meaning of "related", and every yoga with its power."""

import re
import sys
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

import pytest
from made_up_charts import main_chart, simple_chart
from test_reports import random_adult_charts

from vama.chart_rules import (
    are_related, good_planets, link_text, lord_of_house, sign_of_planet,
    with_or_aspected_by,
)
from vama.constants import SIGN_LORDS
from vama.question_strength import SCORED_PLANETS
from vama.reports import yogas as yogas_report
from vama.reports.base import MINIMUM_WORDS, create_report, section_words
from vama.reports.book_facts import day_text
from vama.writer import SampleWriter
from vama.yogas import (
    ANTARDASHA_EXTRA, DEBILITATED_POINTS, EXTRA_CONDITION, HARD_HOUSE_POINTS,
    MAHADASHA_EXTRA, MEDIUM_POWER, MOST_HELP, RAJA_HOUSES, STRONG_POWER,
    TRANSIT_EXTRA, WEAKER_RAJA_LESS, YOGA_TYPES, find_yogas, has_popular_gajakesari_only,
    rank_yogas, touch_texts, wakes_yoga,
)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from count_yogas import CHARTS, count_shares, random_charts  # noqa: E402

NOW = datetime(2026, 12, 8, tzinfo=timezone.utc)
# The sections that only this report has, besides one for each yoga.
OWN_SECTIONS = (
    "answer", "raja", "ranking", "web", "kemadruma", "popular_gajakesari",
    "wake", "mahadashas", "periods", "near", "carriers", "ground",
    "not_found", "fits", "fits-planets", "fits-person", "method",
    "method-dates",
)


def ids(chart) -> list[str]:
    """Takes a chart. Gives the ids of its yogas."""
    return [yoga["id"] for yoga in find_yogas(chart)]


def one(chart, yoga_id) -> dict:
    """Takes a chart and an id. Gives the only yoga with that id."""
    found = [yoga for yoga in find_yogas(chart) if yoga["id"] == yoga_id]
    assert len(found) == 1
    return found[0]


# --- Related, linked, lords ------------------------------------------------

def test_mars_rules_scorpio_and_saturn_rules_aquarius():
    chart = simple_chart("Scorpio", Ketu="Scorpio", Rahu="Aquarius")
    assert lord_of_house(chart, 1) == "Mars"
    assert lord_of_house(chart, 4) == "Saturn"
    for house in range(1, 13):
        assert lord_of_house(chart, house) not in ("Rahu", "Ketu")


def test_related_by_sign_exchange_or_mutual_aspect():
    same = simple_chart("Aries", Venus="Leo", Saturn="Leo")
    assert are_related(same, "Venus", "Saturn")
    # Venus in Saturn's Capricorn, Saturn in Venus's Taurus. No aspects.
    exchange = simple_chart("Aries", Venus="Capricorn", Saturn="Taurus")
    assert are_related(exchange, "Venus", "Saturn")
    opposite = simple_chart("Aries", Venus="Aries", Saturn="Libra")
    assert are_related(opposite, "Venus", "Saturn")
    apart = simple_chart("Aries", Venus="Aries", Saturn="Taurus")
    assert not are_related(apart, "Venus", "Saturn")


def test_an_aspect_in_one_direction_is_not_related():
    # Mars aspects the 8th sign from itself. Venus only aspects the 7th.
    chart = simple_chart("Aries", Mars="Aquarius", Venus="Virgo")
    assert with_or_aspected_by(chart, "Venus", "Mars")
    assert not with_or_aspected_by(chart, "Mars", "Venus")
    assert not are_related(chart, "Venus", "Mars")
    assert not are_related(chart, "Mars", "Venus")


def test_linked_also_counts_one_planet_and_sitting_in_the_others_house():
    # Aries lagna: Venus rules the 2nd and 7th, the Sun the 5th.
    chart = simple_chart("Aries", Venus="Leo", Sun="Gemini")
    assert link_text(chart, 2, 7) == "Venus rules both the 2nd and the 7th house"
    assert link_text(chart, 5, 7) == (
        "Venus, lord of the 7th, sits in the 5th house"
    )
    assert link_text(simple_chart("Aries", Venus="Virgo"), 5, 7) == ""


def test_good_planets():
    # The Moon is 60 degrees ahead of the Sun, so it is waxing.
    chart = simple_chart("Aries", Sun="Aries", Moon="Gemini", Mercury="Taurus")
    assert set(good_planets(chart)) == {"Jupiter", "Venus", "Moon", "Mercury"}
    chart = simple_chart("Aries", Sun="Aries", Moon="Pisces", Mercury="Aries")
    assert set(good_planets(chart)) == {"Jupiter", "Venus"}


# --- Every yoga, with a chart that has it and one that does not ------------

GAJAKESARI = {"Sun": "Virgo", "Jupiter": "Cancer", "Venus": "Cancer"}


def test_gajakesari_from_the_lagna_or_the_moon():
    from_lagna = simple_chart("Aries", Moon="Gemini", **GAJAKESARI)
    assert one(from_lagna, "gajakesari")["planets"] == ["Jupiter"]
    from_moon = simple_chart("Gemini", Moon="Aries", **GAJAKESARI)
    assert one(from_moon, "gajakesari")["planets"] == ["Moon", "Jupiter"]
    assert "gajakesari" not in ids(
        simple_chart("Gemini", Moon="Gemini", **GAJAKESARI)
    )


@pytest.mark.parametrize("places", [
    # No kind planet with Jupiter or aspecting it.
    {"Sun": "Virgo", "Jupiter": "Cancer", "Venus": "Leo"},
    # Jupiter debilitated, in an enemy's sign, and combust.
    {"Sun": "Virgo", "Jupiter": "Capricorn", "Venus": "Capricorn"},
    {"Sun": "Virgo", "Jupiter": "Libra", "Venus": "Libra"},
    {"Sun": "Cancer", "Jupiter": ("Cancer", 14), "Venus": "Cancer"},
])
def test_strict_gajakesari_is_missing_but_the_popular_one_is_noted(places):
    chart = simple_chart("Gemini", Moon="Aries", **places)
    assert "gajakesari" not in ids(chart)
    assert has_popular_gajakesari_only(chart)


def test_popular_note_is_not_shown_with_the_strict_yoga():
    chart = simple_chart("Gemini", Moon="Aries", **GAJAKESARI)
    assert not has_popular_gajakesari_only(chart)


@pytest.mark.parametrize("yoga_id, planet, own, exalted", [
    ("ruchaka", "Mars", "Scorpio", "Capricorn"),
    ("bhadra", "Mercury", "Gemini", "Virgo"),
    ("hamsa", "Jupiter", "Pisces", "Cancer"),
    ("malavya", "Venus", "Taurus", "Pisces"),
    ("sasa", "Saturn", "Aquarius", "Libra"),
])
def test_mahapurusha(yoga_id, planet, own, exalted):
    for sign in (own, exalted):
        assert yoga_id in ids(simple_chart(sign, **{planet: sign}))
    # A good sign outside the angles, and an angle in an ordinary sign.
    neighbour = {"Scorpio": "Libra", "Gemini": "Taurus", "Pisces": "Aquarius",
                 "Taurus": "Aries", "Aquarius": "Capricorn"}[own]
    assert yoga_id not in ids(simple_chart(neighbour, **{planet: own}))
    assert yoga_id not in ids(simple_chart("Leo", **{planet: "Leo"}))


def test_raja():
    # Aries lagna: the Moon rules the 4th, the Sun the 5th. Neither rules a
    # hard house.
    chart = simple_chart("Aries", Moon="Leo", Sun="Leo")
    assert one(chart, "raja")["planets"] == ["Sun", "Moon"]
    # In one sign it counts only in an angle or a trine.
    assert "raja" not in ids(simple_chart("Aries", Moon="Virgo", Sun="Virgo"))
    # An aspect of both counts from any house.
    assert "raja" in ids(simple_chart("Aries", Moon="Virgo", Sun="Pisces"))


def test_weaker_raja_when_a_planet_also_rules_a_hard_house():
    # Aries lagna: Jupiter rules the 9th and also the 12th.
    chart = simple_chart("Aries", Moon="Leo", Jupiter="Leo")
    assert one(chart, "raja_weaker")["planets"] == ["Moon", "Jupiter"]
    assert "raja" not in ids(chart)


@pytest.mark.parametrize("lagna, planet", [
    ("Taurus", "Saturn"), ("Cancer", "Mars"), ("Leo", "Mars"),
    ("Libra", "Saturn"), ("Capricorn", "Venus"), ("Aquarius", "Venus"),
    ("Aries", None), ("Gemini", None), ("Virgo", None), ("Scorpio", None),
    ("Sagittarius", None), ("Pisces", None),
])
def test_yogakaraka(lagna, planet):
    chart = simple_chart(lagna)
    if planet is None:
        assert "yogakaraka" not in ids(chart)
    else:
        assert one(chart, "yogakaraka")["planets"] == [planet]


def test_dhana():
    # Aries lagna: the Sun rules the 5th, Venus the 2nd, Saturn the 11th.
    shared = simple_chart("Aries", Sun="Virgo", Venus="Virgo", Jupiter="Leo")
    assert one(shared, "dhana")["planets"] == ["Sun", "Venus"]
    exchange = simple_chart(
        "Aries", Venus="Aquarius", Saturn="Taurus", Jupiter="Leo"
    )
    assert one(exchange, "dhana")["planets"] == ["Venus", "Saturn"]
    # An aspect alone is not in the verse.
    assert "dhana" not in ids(
        simple_chart("Aries", Sun="Virgo", Venus="Pisces", Saturn="Aries")
    )


def test_special_dhana():
    # BPHS 41.4: the Sun in Leo in the 5th; Saturn, Moon and Jupiter in the 11th.
    others = {"Saturn": "Aquarius", "Moon": "Aquarius", "Jupiter": "Aquarius"}
    assert "dhana_special" in ids(simple_chart("Aries", Sun="Leo", **others))
    others["Moon"] = "Pisces"
    assert "dhana_special" not in ids(
        simple_chart("Aries", Sun="Leo", **others)
    )
    # BPHS 41.9: the Sun in Leo in the lagna, with Mars and Jupiter.
    assert "dhana_special" in ids(
        simple_chart("Leo", Sun="Leo", Mars="Leo", Jupiter="Aquarius")
    )
    assert "dhana_special" not in ids(
        simple_chart("Leo", Sun="Leo", Mars="Leo", Jupiter="Virgo")
    )


def test_viparita():
    # Aries lagna: Mercury rules the 6th, Mars the 8th, Jupiter the 12th.
    chart = simple_chart("Aries", Mercury="Pisces", Mars="Virgo", Jupiter="Leo")
    assert "harsha" in ids(chart)
    assert "sarala" in ids(chart)
    assert "vimala" not in ids(chart)
    assert "vimala" in ids(simple_chart("Aries", Jupiter="Scorpio"))


def test_neecha_bhanga_conditions():
    # Venus is debilitated in Virgo. Mercury rules Virgo, and Jupiter rules
    # Pisces, where Venus is exalted.
    places = {"Venus": "Virgo", "Moon": "Aries"}
    nothing = simple_chart("Aries", Mercury="Taurus", Jupiter="Gemini", **places)
    assert "neecha_bhanga" not in ids(nothing)

    host = simple_chart("Aries", Mercury="Cancer", Jupiter="Gemini", **places)
    yoga = one(host, "neecha_bhanga")
    assert yoga["planets"] == ["Venus", "Mercury"]
    assert yoga["conditions"] == 1
    assert "Mercury, the lord of its sign Virgo, is in an angle" in yoga["how"]

    lifter = simple_chart("Aries", Mercury="Taurus", Jupiter="Cancer", **places)
    yoga = one(lifter, "neecha_bhanga")
    assert "Jupiter, the lord of its exaltation" in yoga["how"]
    # Mercury does nothing for Venus here, so the yoga names Jupiter.
    assert yoga["planets"] == ["Venus", "Jupiter"]
    each_other = simple_chart(
        "Aries", Mercury="Taurus", Jupiter="Leo", **places
    )
    assert "in an angle from each other" in (
        one(each_other, "neecha_bhanga")["how"]
    )
    aspect = simple_chart("Aries", Mercury="Pisces", Jupiter="Aquarius", **places)
    assert "Mercury aspects Venus" in one(aspect, "neecha_bhanga")["how"]


def test_neecha_bhanga_names_a_planet_that_lifts():
    """The planet named beside the lifted one is named in a condition. It
    used to be the lord of the sign, also when only the other lord helped.
    """
    names = {"host": 0, "lifter": 0}
    for chart in random_charts(300):
        for yoga in find_yogas(chart):
            if yoga["id"] != "neecha_bhanga":
                continue
            planet, partner = yoga["planets"]
            if planet == "Mercury":
                continue
            assert partner in yoga["how"]
            host = SIGN_LORDS[sign_of_planet(chart, planet)]
            names["host" if partner == host else "lifter"] += 1
    assert names["host"] and names["lifter"]


def test_neecha_bhanga_names_the_point_that_fits():
    """It used to say "from the lagna or the Moon" every time."""
    places = {"Venus": "Virgo", "Mercury": "Cancer", "Jupiter": "Gemini",
              "Mars": "Leo"}
    for lagna, moon, points in (
        ("Aries", "Taurus", "the lagna."),
        ("Taurus", "Aries", "the Moon."),
        ("Aries", "Aries", "the lagna and the Moon."),
    ):
        chart = simple_chart(lagna, Moon=moon, **places)
        how = one(chart, "neecha_bhanga")["how"] + "."
        assert f"Virgo, is in an angle from {points}" in how


def test_the_moon_is_never_in_an_angle_from_itself():
    """Mars is debilitated in Cancer, the sign of the Moon."""
    # The Moon in the 12th still counts, but the reason says why.
    chart = simple_chart("Gemini", Mars="Cancer", Moon="Taurus", Saturn="Leo")
    assert "Moon, the lord of its sign Cancer, is itself one of the two points" in (
        one(chart, "neecha_bhanga")["how"]
    )
    chart = simple_chart("Taurus", Mars="Cancer", Moon="Taurus", Saturn="Cancer")
    assert "Moon, the lord of its sign Cancer, is in an angle from the lagna" in (
        one(chart, "neecha_bhanga")["how"]
    )
    for chart in random_charts(300):
        for yoga in find_yogas(chart):
            assert not re.search(
                r"Moon, the lord of [^,;]*, is in an angle from [^;]*the Moon",
                yoga["how"],
            )


def test_budhaditya_and_chandra_mangal_need_one_sign():
    chart = simple_chart("Aries", Sun="Leo", Mercury="Leo", Moon="Virgo",
                         Mars="Virgo")
    assert {"budhaditya", "chandra_mangal"} <= set(ids(chart))
    chart = simple_chart("Aries", Sun="Leo", Mercury="Virgo", Moon="Virgo",
                         Mars="Pisces")
    assert not {"budhaditya", "chandra_mangal"} & set(ids(chart))


# Aries lagna with the Moon in Taurus. Aries is the 12th sign from the Moon
# and Gemini the 2nd. The other planets stay away from both.
AWAY = {"Moon": "Taurus", "Mars": "Virgo", "Mercury": "Virgo",
        "Jupiter": "Virgo", "Venus": "Virgo", "Saturn": "Virgo",
        "Sun": "Virgo", "Rahu": "Virgo", "Ketu": "Pisces"}


@pytest.mark.parametrize("places, expected", [
    ({"Venus": "Gemini"}, "sunapha"),
    ({"Venus": "Aries"}, "anapha"),
    ({"Venus": "Gemini", "Saturn": "Aries"}, "durudhara"),
    # The Sun, Rahu and Ketu do not count, and do not cancel anything either.
    ({"Venus": "Gemini", "Sun": "Gemini"}, "sunapha"),
    ({"Venus": "Gemini", "Sun": "Aries"}, "sunapha"),
    ({"Sun": "Gemini"}, "kemadruma"),
    ({"Rahu": "Gemini", "Ketu": "Sagittarius"}, "kemadruma"),
    # Help with the Moon, or in an angle from the lagna, ends Kemadruma.
    ({"Venus": "Taurus"}, None),
    ({"Venus": "Cancer"}, None),
    ({}, "kemadruma"),
])
def test_yogas_around_the_moon(places, expected):
    moon_yogas = {"sunapha", "anapha", "durudhara", "kemadruma"}
    found = moon_yogas & set(ids(simple_chart("Aries", **(AWAY | places))))
    assert found == ({expected} if expected else set())


def test_adhi():
    places = {"Moon": "Aries", "Mercury": "Virgo", "Venus": "Libra"}
    assert "adhi" in ids(simple_chart("Aries", Jupiter="Scorpio", **places))
    assert "adhi" not in ids(
        simple_chart("Aries", Jupiter="Sagittarius", **places)
    )


def test_amala_needs_only_kind_planets():
    places = {"Moon": "Gemini", "Sun": "Virgo"}
    chart = simple_chart("Aries", Jupiter="Capricorn", **places)
    assert "lagna" in one(chart, "amala")["how"]
    assert "amala" not in ids(
        simple_chart("Aries", Jupiter="Capricorn", Mars="Capricorn", **places)
    )
    # Pisces is the 10th from the Moon in Gemini.
    chart = simple_chart("Aries", Jupiter="Pisces", **places)
    assert "the Moon" in one(chart, "amala")["how"]


# --- Shares, power and activity --------------------------------------------

def test_saved_shares_match_the_trial():
    shares = count_shares(random_charts(CHARTS))
    for yoga_id, share in shares.items():
        assert abs(share - YOGA_TYPES[yoga_id]["share"]) <= 0.5, yoga_id
        assert share > 0, f"{yoga_id} never occurs"


def test_yogas_and_power_of_the_main_chart():
    result = {}
    for yoga in rank_yogas(main_chart(), NOW):
        result[yoga["id"]] = (yoga["planets"], yoga["power"], yoga["extra"])
    assert result == {
        "bhadra": (["Mercury"], 70, 20),
        "neecha_bhanga": (["Venus", "Mercury"], 63, 20),
        "raja": (["Mercury", "Venus"], 53, 20),
        "anapha": (["Mercury", "Venus"], 53, 20),
        "vimala": (["Sun"], 35, 5),
        "raja_weaker": (["Jupiter", "Saturn"], 15, 5),
        "amala": (["Jupiter"], 15, 0),
        "sarala": (["Mars"], 10, 5),
    }


def test_neecha_bhanga_working():
    """Venus 40 and Mercury 65 give 52.5. Two extra conditions add 10."""
    for yoga in rank_yogas(main_chart(), NOW):
        if yoga["id"] == "neecha_bhanga":
            break
    venus, mercury = yoga["parts"]
    assert (venus["power"], mercury["power"]) == (40, 65)
    assert venus["working"] == [
        "-1 in the strength table",
        "+5 because its debilitation is cancelled",
        "-1 for harsh Saturn with it or aspecting it",
    ]
    # Venus forms the yoga too, so it does not count as a kind helper here.
    assert mercury["working"] == [
        "+9 in the strength table",
        "-1 for harsh Saturn with it or aspecting it",
    ]
    assert yoga["conditions"] == 3
    assert yoga["adjustment"] == "+10 because 3 cancelling conditions are met"
    assert yoga["power"] == 63  # (40 + 65) / 2 + 10 is 62.5


def test_weaker_raja_loses_15_points():
    for yoga in rank_yogas(main_chart(), NOW):
        if yoga["id"] == "raja_weaker":
            powers = [part["power"] for part in yoga["parts"]]
            assert powers == [20, 40]
            assert yoga["power"] == 15  # 30 - 15


def test_halves_are_rounded_up():
    halves = set()
    for chart in random_charts(200):
        for yoga in rank_yogas(chart, NOW):
            powers = [part["power"] for part in yoga["parts"]]
            if yoga["id"] != "dhana" or sum(powers) % 2 == 0:
                continue
            assert yoga["power"] == (sum(powers) + 1) / 2
            halves.add(yoga["power"] % 2)
    assert halves == {0, 1}  # so even and odd numbers were tested


def test_power_stays_in_range_and_the_list_is_sorted():
    for chart in random_charts(200):
        last = 1000
        for yoga in rank_yogas(chart, NOW):
            if yoga["id"] == "kemadruma":
                assert yoga["power"] is None
                continue
            assert 0 <= yoga["power"] <= yoga["power_now"] <= 100
            assert yoga["power"] + yoga["extra"] <= last
            last = yoga["power"] + yoga["extra"]


# --- Rahu and Ketu act for the lord of their sign -------------------------

def test_a_rahu_period_wakes_the_yoga_of_saturn():
    """Rahu in Aquarius acts for Saturn, which forms the weaker Raja yoga."""
    chart = main_chart()
    facts = yogas_report.calculate(chart, NOW)
    rahu = [item for item in facts["periods"] if item["antar"] == "Rahu"][0]
    assert rahu["acts"] == "Saturn"
    assert rahu["yogas"] == ["Raja yoga (weaker form)"]

    text = ""
    for item in yogas_report.build_text(facts)["sections"]:
        text += " ".join(item["paragraphs"])
    assert "acts for Saturn. " in text
    assert (
        "This Rahu period is a time for your Raja yoga (weaker form)." in text
    )


def test_a_yoga_is_active_in_the_period_of_rahu():
    """In 2015 the Saturn mahadasha and the Rahu antardasha run."""
    then = datetime(2015, 6, 1, tzinfo=timezone.utc)
    chart = main_chart()
    yogas = {yoga["id"]: yoga for yoga in rank_yogas(chart, then)}
    raja = yogas["raja_weaker"]
    assert raja["planets"] == ["Jupiter", "Saturn"]
    assert raja["active_reasons"][:2] == [
        "the Saturn mahadasha is running",
        "the Rahu antardasha is running (Rahu acts for Saturn)",
    ]
    assert raja["extra"] in (25, 30)  # 15 + 10, and 5 if the sky touches it
    # Mars forms the Sarala yoga alone, and Rahu does not act for Mars.
    assert not yogas["sarala"]["in_dasha"]


def test_every_period_of_rahu_and_ketu_in_many_charts():
    """A node's period must name exactly the yogas of the lord of its sign."""
    with_yoga = {"Rahu": 0, "Ketu": 0}
    for chart in random_charts(120):
        facts = yogas_report.calculate(chart, NOW)
        for period in facts["periods"]:
            planet = period["antar"]
            if planet in with_yoga:
                planet = SIGN_LORDS[chart.planets[planet].point.sign_index]
            expected = set()
            for yoga in facts["yogas"]:
                if planet in yoga["planets"]:
                    expected.add(yogas_report.short_name(yoga["name"]))
            names = set()
            for label in period["yogas"]:
                names.add(label.split(" with ")[0].replace("yogas", "yoga"))
            assert names == expected
            if period["antar"] in with_yoga and expected:
                with_yoga[period["antar"]] += 1
    assert min(with_yoga.values()) > 5


# --- How long a yoga stays active ------------------------------------------

def test_a_turn_lasts_until_the_first_period_without_the_yoga():
    """It used to end with the running period, also if the next one counts."""
    longer = 0
    for chart in random_charts(200):
        maha_now, antar_now = chart.dasha.at(NOW)
        for yoga in rank_yogas(chart, NOW):
            end = yoga["turn_end"]
            assert (end is not None) == yoga["in_dasha"]
            if end is None:
                continue
            for maha in chart.dasha.mahadashas:
                for antar in maha.antardashas:
                    is_awake = (
                        wakes_yoga(chart, maha.lord, yoga)
                        or wakes_yoga(chart, antar.lord, yoga)
                    )
                    if NOW < antar.end <= end:
                        assert is_awake
                    if antar.start == end:
                        assert not is_awake
            running_end = antar_now.end
            if wakes_yoga(chart, maha_now.lord, yoga):
                running_end = maha_now.end
            assert end >= running_end
            longer += end > running_end
    assert longer > 20


def test_the_report_gives_the_end_of_the_whole_turn():
    for chart in random_charts(60):
        facts = yogas_report.calculate(chart, NOW)
        text = str(yogas_report.build_text(facts)["sections"])
        for yoga in facts["yogas"]:
            if yoga["in_dasha"]:
                end = day_text(chart, yoga["turn_end"])
                assert yoga["active_until"] == end
                assert f"is awake, without a break until {end}." in text
                assert f"'Active until {end}'" in text


# --- The texts of the report -----------------------------------------------

@pytest.fixture(scope="module")
def made_reports():
    """Gives (facts, finished report) for 300 random adults."""
    made = []
    for chart in random_adult_charts(300):
        facts = yogas_report.calculate(chart, NOW)
        # The report is made from the same facts, so they are calculated once.
        kind = replace(
            yogas_report.REPORT, calculate=lambda chart, now, facts=facts: facts
        )
        report = create_report(kind, chart, NOW, SampleWriter())
        made.append((facts, report))
    return made


def text_of(report, section_id="") -> str:
    """Takes a report. Gives the paragraphs of one section, or of all."""
    texts = []
    for item in report.sections:
        if section_id in ("", item["id"]):
            texts.extend(item["paragraphs"])
    return " ".join(texts)


def test_touches_of_jupiter_and_saturn_are_joined():
    nothing = ([], [])
    assert touch_texts({"Jupiter": nothing, "Saturn": nothing}) == []
    assert touch_texts({"Jupiter": ([], ["Sun", "Saturn"]), "Saturn": nothing}) == [
        "Jupiter in the sky aspects your Sun and Saturn"
    ]
    assert touch_texts({
        "Jupiter": (["Moon", "Mars"], ["Sun"]), "Saturn": (["Sun"], ["Mars"]),
    }) == [
        "Jupiter in the sky passes over your Moon and Mars, and aspects your Sun",
        "Saturn in the sky passes over your Sun and aspects your Mars",
    ]
    assert touch_texts({"Jupiter": ([], ["Sun"]), "Saturn": ([], ["Sun"])}) == [
        "Jupiter and Saturn in the sky both aspect your Sun"
    ]


def test_headings_have_no_number_and_sources_have_full_names(made_reports):
    for kind in YOGA_TYPES.values():
        assert "Brihat Parashara Hora Shastra" in kind["source"] or (
            "Phaladeepika" in kind["source"]
        )
    for facts, report in made_reports:
        sections = [
            item for item in report.sections if item["id"].startswith("yoga_")
        ]
        for yoga, item in zip(facts["yogas"], sections, strict=True):
            planets = " and ".join(
                ", ".join(yoga["planets"]).rsplit(", ", 1)
            )
            assert item["heading"] == f"{yoga['name']} ({planets})"
            assert item["tag"] == f"found in about {yoga['share']}% of charts"
        for item in report.sections:
            for line in [*item["paragraphs"], *item["facts"]]:
                assert not re.search(r"\bBPHS\b|\bPD\b", line), line
                assert not re.search(r"\b[Nn]umber \d", line), line
                assert not re.search(r"[+-]1 points", line), line


def test_a_tie_for_the_most_power_is_shared(made_reports):
    ties = 0
    for facts, report in made_reports:
        powers = [yoga["power_now"] for yoga in facts["yogas"]]
        if not powers:
            continue
        shared = powers.count(max(powers))
        answer = text_of(report, "answer")
        if shared == 1:
            assert "share" not in report.highlight["big"]
            assert "first place is shared" not in answer
            continue
        ties += 1
        assert report.highlight["note"].startswith(
            f"{shared} yogas share the first place now"
        )
        assert f"The first place is shared by {shared} of them" in answer
        assert "The one with the most power" not in answer
        assert "share the first place, each with" in report.key_points[1]
    assert ties > 20


def test_a_tie_for_the_rarest_is_shared(made_reports):
    ties = 0
    for facts, report in made_reports:
        if len(facts["yogas"]) < 2:
            continue
        lowest = min(yoga["share"] for yoga in facts["yogas"])
        names = set()
        for yoga in facts["yogas"]:
            if yoga["share"] == lowest:
                names.add(yoga["name"])
        point, = [line for line in report.key_points if "Rarest" in line]
        for name in names:
            assert yogas_report.short_name(name) in point
        assert ("each found" in point) == (len(names) > 1)
        ties += len(names) > 1
    assert ties > 5


def test_a_tie_of_planets_is_shared(made_reports):
    first_ties = last_ties = 0
    for facts, report in made_reports:
        totals = [planet["total"] for planet in facts["planets"]]
        points = [line for line in report.key_points if "Most points" in line]
        # A new mahadasha within the months takes the place of this point.
        assert len(points) == (0 if facts["book"]["maha_changes"] else 1)
        for point in points:
            for planet in facts["planets"]:
                is_first = planet["total"] == totals[0]
                assert (planet["name"] in point) == is_first
            first_ties += totals.count(totals[0]) > 1

        # No planet is left out that has as many points as one that is named.
        if len(facts["yogas"]) >= yogas_report.FEW_YOGAS:
            text = text_of(report, "carriers")
            number = sum(total >= totals[2] for total in totals)
            assert f"These {number} planets have the most points" in text
            assert "better support" not in text  # some of them can be weak
            last = text.split("The fewest points, ")[1]
            for planet in facts["planets"]:
                is_last = planet["total"] == totals[-1]
                assert (f"{planet['name']} (" in last) == is_last
            last_ties += totals.count(totals[-1]) > 1
    assert first_ties > 20 and last_ties > 20


def test_houses_of_a_planet_are_told_once(made_reports):
    """The yogas, the periods and the planets shared the same long lists."""
    for _, report in made_reports:
        text = text_of(report)
        for planet in SCORED_PLANETS:
            assert len(re.findall(rf"\b{planet} rules your", text)) <= 1


def test_active_touched_and_quiet_are_explained_in_the_answer(made_reports):
    for facts, report in made_reports:
        if facts["yogas"]:
            answer = text_of(report, "answer")
            assert "A yoga is active while a planet that forms it" in answer
            assert "runs the mahadasha or the antardasha" in answer
            assert "It is lightly touched if only a short period or " in answer
            assert "quiet if nothing does" in answer


def test_names_that_come_twice_get_their_planet():
    """Two yogas can be called Raja yoga. The period has to say which one."""
    chart = simple_chart("Aries")
    yogas = [
        {"name": "Raja yoga", "planets": ["Moon", "Saturn"]},
        {"name": "Raja yoga", "planets": ["Sun", "Jupiter"]},
        {"name": "Dhana yoga", "planets": ["Mars", "Saturn"]},
        {"name": "Dhana yoga", "planets": ["Mars", "Venus"]},
        {"name": "Anapha yoga", "planets": ["Mars"]},
    ]
    for lord, expected in (
        ("Sun", ["Raja yoga with the Sun"]),
        ("Saturn", ["Raja yoga with Saturn", "Dhana yoga with Saturn"]),
        ("Mars", ["Dhana yogas with Mars", "Anapha yoga"]),
        ("Mercury", []),
    ):
        assert yogas_report.woken_yogas(chart, lord, yogas) == expected


def test_the_scale_is_explained_with_the_first_score(made_reports):
    for facts, report in made_reports:
        if not facts["yogas"]:
            continue
        answer = text_of(report, "answer") + text_of(report, "ranking")
        assert "The power score goes from 0 to 100" in answer
        assert "50 or more is strong, 30 to 49 is medium" in answer
        assert "Up to 30 points are added" in answer
        highest = max(yoga["power_now"] for yoga in facts["yogas"])
        assert f"{highest} out of 100" in answer


def test_method_says_the_house_rule_of_the_raja_yoga():
    """Without it, a reader finds Raja yogas that the report does not list."""
    text = " ".join(yogas_report.method_section()["paragraphs"])
    *houses, last = RAJA_HOUSES
    listed = f"{', '.join(str(house) for house in houses)} or {last}"
    assert (
        f"For a Raja yoga, the two lords must share a sign in house {listed}, "
        "sit in each other's signs, or both aspect each other."
    ) in text


def test_method_says_the_numbers_of_the_rules():
    text = " ".join(yogas_report.method_section()["paragraphs"])
    for sentence in (
        f"at most {MOST_HELP} each way. A planet whose debilitation is "
        f"cancelled gets {DEBILITATED_POINTS} more, and the planet of a "
        f"Viparita yoga gets {HARD_HOUSE_POINTS} more.",
        "The power of the yoga is the average of its planets. The weaker form "
        f"of Raja yoga then loses {WEAKER_RAJA_LESS}, and Neecha Bhanga gains "
        f"{EXTRA_CONDITION} for each cancelling condition after the first.",
        f"{STRONG_POWER} or more is strong, {MEDIUM_POWER} to "
        f"{STRONG_POWER - 1} is medium",
        f"Active now: {MAHADASHA_EXTRA} more if",
        f"{ANTARDASHA_EXTRA} more for the antardasha, and {TRANSIT_EXTRA} more",
    ):
        assert sentence in text


def test_few_and_many_yogas_both_read_well(made_reports):
    """One yoga or twelve: enough words, short paragraphs, right counts."""
    sizes = set()
    for facts, report in made_reports:
        number = len(facts["yogas"])
        sizes.add(number)
        assert report.words >= MINIMUM_WORDS
        for item in report.sections:
            if item["id"] not in OWN_SECTIONS and not item["id"].startswith(
                "yoga_"
            ):
                continue  # the shared chapters are tested with all reports
            for paragraph in item["paragraphs"]:
                assert len(paragraph.split()) <= 75, paragraph
        if number == 1:
            answer = text_of(report, "answer")
            assert answer.startswith("Your chart has 1 yoga. It is ")
            assert re.search(r"It is (not )?active now\.", answer)
            assert "Its name is the" in answer
            assert "The most powerful one" not in answer
    assert 1 in sizes and max(sizes) >= 10


def test_a_chart_without_yogas_has_enough_words(made_reports):
    """The shortest report. It had fewer than 1,200 words for some charts."""
    for facts, _ in made_reports:
        empty = dict(facts, yogas=[], has_kemadruma=False,
                     popular_gajakesari=False)
        empty["periods"] = [dict(item, yogas=[]) for item in facts["periods"]]
        text = yogas_report.build_text(empty)
        total = sum(section_words(item) for item in text["sections"])
        assert total >= MINIMUM_WORDS
        for item in text["sections"]:
            for paragraph in item["paragraphs"]:
                assert "None" not in paragraph
                assert "is a time for your" not in paragraph


def test_lines_for_the_order_page():
    lines = yogas_report.REPORT.inside
    assert 3 <= len(lines) <= 5
    for line in lines:
        assert len(line.split()) <= 7
