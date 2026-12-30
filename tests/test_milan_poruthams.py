"""Tests for the ten poruthams of South India (vama/matching.py) and their
chapter in the Kundli Matching Report.

The golden pairs were worked out by hand from the rules in vama/matching.py.
PyJHora's results for all 11,664 pairs of padas are in
tests/pyjhora/poruthams.json (made by tests/pyjhora/make_poruthams.py).
"""

import json
import re
from pathlib import Path

import pytest

from vama.matching import (
    BRIDE, GROOM, PORUTHAMS, RAJJU_OF_STAR, VEDHA_PAIRS, place_of_pada,
    porutham_checks, poruthams_for,
)
from vama.reports import milan
from vama.reports.topics.milan import PORUTHAM_FACT_ONLY

PORUTHAMS_FILE = Path(__file__).parent / "pyjhora" / "poruthams.json"


def moon(star: int, pada: int = 1):
    """Takes a star counted 1 to 27 and a pada. Gives its MoonPlace."""
    return place_of_pada(star - 1, pada)


# Bride, groom and the ten results, worked out by hand.
GOLDEN = [
    # Ashwini (Aries) and Jyeshtha (Scorpio): count 18, a vedha pair, both
    # stars in the foot group, Scorpio is vasya to Aries, one lord (Mars).
    ((1, 1), (18, 1), {
        "dina": True, "gana": False, "mahendra": False, "stree": True,
        "yoni": True, "rasi": True, "rasi_lord": True, "vasya": True,
        "rajju": False, "vedha": False,
    }),
    # Rohini (Taurus) and Hasta (Virgo): count 10, Manushya and Deva, both
    # in the neck group, Virgo is the 5th sign from Taurus.
    ((4, 1), (13, 1), {
        "dina": False, "gana": True, "mahendra": True, "stree": False,
        "yoni": True, "rasi": False, "rasi_lord": True, "vasya": False,
        "rajju": False, "vedha": True,
    }),
    # Bharani (Aries) and Pushya (Cancer): count 7, Elephant and Sheep,
    # Manushya and Deva, both stars in the waist group.
    ((2, 1), (8, 1), {
        "dina": False, "gana": True, "mahendra": True, "stree": False,
        "yoni": True, "rasi": False, "rasi_lord": True, "vasya": False,
        "rajju": False, "vedha": True,
    }),
]


@pytest.mark.parametrize("bride, groom, expected", GOLDEN)
def test_golden_pairs(bride, groom, expected):
    assert porutham_checks(moon(*bride), moon(*groom)) == expected


def test_the_side_decides_who_is_counted_first():
    first, second = moon(1), moon(18)
    as_bride = poruthams_for(first, second, BRIDE)
    as_groom = poruthams_for(second, first, GROOM)
    assert as_bride == as_groom
    assert [item.id for item in as_bride] == [name for name, _ in PORUTHAMS]


def test_rajju_and_vedha_tables():
    groups = {}
    for star, group in enumerate(RAJJU_OF_STAR, start=1):
        groups.setdefault(group, []).append(star)
    assert groups == {
        "foot": [1, 9, 10, 18, 19, 27], "waist": [2, 8, 11, 17, 20, 26],
        "navel": [3, 7, 12, 16, 21, 25], "neck": [4, 6, 13, 15, 22, 24],
        "head": [5, 14, 23],
    }
    # Every star but Mrigashira, Chitra and Dhanishta has one partner in
    # vedha; those three are in vedha with each other.
    counts = {}
    for first, second in VEDHA_PAIRS:
        counts[first] = counts.get(first, 0) + 1
        counts[second] = counts.get(second, 0) + 1
    assert {star for star, count in counts.items() if count == 2} == {
        5, 14, 23,
    }
    assert len(counts) == 27


def pyjhora_differences(name: str) -> list[tuple]:
    """Gives every pair of padas where our result for one porutham is not
    PyJHora's: (bride, groom, ours).
    """
    tables = json.loads(PORUTHAMS_FILE.read_text(encoding="utf-8"))["tables"]
    found = []
    for bride in range(108):
        for groom in range(108):
            first = place_of_pada(bride // 4, bride % 4 + 1)
            second = place_of_pada(groom // 4, groom % 4 + 1)
            ours = porutham_checks(first, second)[name]
            theirs = tables[name][bride][groom] == "1"
            if ours != theirs:
                found.append((first, second, ours))
    return found


@pytest.mark.parametrize("name", [
    "mahendra", "stree", "rasi", "vasya", "rajju",
])
def test_same_as_pyjhora(name):
    assert pyjhora_differences(name) == []


def test_differences_from_pyjhora_have_a_reason():
    # Vedha: PyJHora adds the two star numbers (19, 28 or 37), which also
    # catches pairs that are not on the list, such as Ashwini and Revati.
    for first, second, ours in pyjhora_differences("vedha"):
        assert ours is True
        assert first.star + second.star + 2 in (19, 28, 37)
    # Yoni: PyJHora's South Indian list adds Serpent and Rat to the seven
    # opposite pairs of Muhurta Chintamani 6.25-26.
    for first, second, ours in pyjhora_differences("yoni"):
        assert ours is True
        assert {first.yoni, second.yoni} == {"Serpent", "Rat"}
    # Gana: PyJHora's South Indian method accepts two Rakshasa stars only
    # when the bride's star is after the 14th; we take one group for both.
    for first, second, ours in pyjhora_differences("gana"):
        assert ours is True
        assert first.gana == second.gana == "Rakshasa"
    # Dina and Rasi Adhipathi: PyJHora counts Dina from the groom's star with
    # a list of its own (from vysyamala.com) and uses its own table of
    # friends; we keep the rules of Tara and Graha Maitri. The number of
    # pairs is fixed, so that a change shows.
    assert len(pyjhora_differences("dina")) == 6980
    assert len(pyjhora_differences("rasi_lord")) == 5832


@pytest.fixture(scope="module")
def two_versions():
    """The sample pair in both versions of the book."""
    from made_up_charts import main_chart
    from test_milan_report import make_pair, partner_chart
    return [
        make_pair(main_chart(), partner_chart(), "groom"),
        make_pair(main_chart(), partner_chart(), "groom",
                  ordered_by="family"),
    ]


def test_the_chapter_shows_facts_only_for_four_poruthams(two_versions):
    for report in two_versions:
        item = [part for part in report.sections
                if part["id"] == "poruthams"][0]
        assert item["chapter"] == milan.SOUTH_CHAPTER
        assert item["rewrite"] is False
        assert len(item["table"]["rows"]) == 10
        text = " ".join(item["paragraphs"])
        assert text.count(PORUTHAM_FACT_ONLY) == 2
        for line in item["paragraphs"]:
            if line.startswith(("Rajju", "Vedha")):
                assert line.endswith(PORUTHAM_FACT_ONLY)
            # Mahendra and Stree Deergha get no reading line at all.
            assert not re.match(r"(?:Mahendra|Stree Deergha) (?:matches|does)",
                                line)
        everything = " ".join(
            [text, *item["found"], *item["helps"], *item["facts"]]
            + [" ".join(row) for row in item["table"]["rows"]]
        )
        assert not re.search(
            r"\b(?:child\w*|progeny|long life|longevity|lifespan|death|"
            r"widow\w*|husband's life|health|danger\w*)\b", everything, re.I,
        )
