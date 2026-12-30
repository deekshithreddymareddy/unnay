"""The 36 points: the printed example, worked pairs, all pairs and PyJHora."""

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from made_up_charts import main_chart

from vama.constants import NAKSHATRAS, SIGNS
from vama.matching import (
    AVERAGE_POINTS, BHAKOOT_BAD, GANA_OF_STAR, KOOTAS, MOST_POINTS,
    TARA_BAD, USUAL_MARK, VASHYA_POINTS, YONI_GROUPS, YONI_OF_STAR,
    YONI_POINTS, MoonPlace, bhakoot_rule, is_friendly_six_eight, match_charts,
    match_for, match_moons, moon_place, place_of_pada, star_count, star_fits,
    star_parts, tara_of,
)
from vama.planet_rules import count_houses

ORDER = [koota[0] for koota in KOOTAS]
PYJHORA_FILE = Path(__file__).parent / "pyjhora" / "matching.json"
LETTERS = {"h": 0.5, "a": 1.5}


def place(star: str, pada: int) -> MoonPlace:
    """Takes the name of a star and a pada. Gives the place."""
    return place_of_pada(NAKSHATRAS.index(star), pada)


def points_of(match) -> list[float]:
    """Takes a match. Gives its eight points in the old order."""
    return [koota.points for koota in match.kootas]


def rule_ids(match) -> list[str]:
    """Takes a match. Gives the ids of the rules that apply."""
    return [rule.id for rule in match.set_aside]


@pytest.fixture(scope="module")
def all_pairs():
    """Gives the match of every bride's pada with every groom's pada."""
    places = []
    for number in range(108):
        places.append(place_of_pada(number // 4, number % 4 + 1))
    rows = []
    for bride in places:
        for groom in places:
            rows.append(match_moons(bride, groom))
    return rows


# --- Known pairs -----------------------------------------------------------

def test_the_printed_example_of_maniprabha():
    """Groom Chitra 3, bride Shatabhisha 3 (Maniprabha, pages 176 to 190)."""
    match = match_moons(place("Shatabhisha", 3), place("Chitra", 3))
    assert points_of(match) == [1, 0.5, 3, 1, 5, 6, 0, 8]
    assert match.total == 24.5
    assert rule_ids(match) == ["B2"]
    assert star_count(match.bride, match.groom) == 18
    assert star_count(match.groom, match.bride) == 11


# groom, bride, the eight points, the total, the rules that apply
WORKED = (
    (("Rohini", 2), ("Krittika", 3), [1, 2, 3, 2, 5, 0, 7, 0], 20, ["N1"]),
    (("Ashwini", 2), ("Ashwini", 3), [1, 2, 3, 4, 5, 6, 7, 0], 28, ["N3"]),
    (("Purva Bhadrapada", 3), ("Purva Bhadrapada", 4),
     [0, 2, 3, 4, 3, 6, 0, 0], 18, ["N2"]),
    (("Pushya", 2), ("Shatabhisha", 2), [1, 2, 1.5, 2, 0.5, 0, 0, 8], 15, []),
    (("Purva Phalguni", 1), ("Revati", 2), [0, 1, 1.5, 2, 5, 4, 0, 8], 21.5,
     ["B2"]),
    (("Anuradha", 2), ("Shatabhisha", 1), [1, 1, 1.5, 3, 0.5, 0, 7, 8], 22,
     []),
    (("Mula", 3), ("Uttara Phalguni", 3), [1, 1, 1.5, 2, 0.5, 1, 7, 0], 14,
     []),
)


@pytest.mark.parametrize("groom, bride, points, total, rules", WORKED)
def test_worked_pairs(groom, bride, points, total, rules):
    match = match_moons(place(*bride), place(*groom))
    assert points_of(match) == points
    assert match.total == total
    assert rule_ids(match) == rules


def test_the_main_chart_as_both_sides():
    """Mysuru 1989 has the Moon in Vishakha 2, Libra."""
    chart = main_chart()
    own = moon_place(chart)
    assert (own.star_name, own.pada, own.sign_name) == ("Vishakha", 2, "Libra")
    assert (own.lord, own.varna, own.vashya) == ("Venus", 4, "human")
    assert (own.yoni, own.gana, own.nadi) == ("Tiger", "Rakshasa", "Antya")
    partner = SimpleNamespace(planets={"Moon": SimpleNamespace(
        point=SimpleNamespace(sign_index=0, nakshatra_index=0, pada=1)
    )})
    # Ashwini 1 in Aries: Deva, so the direction changes Gana and Varna.
    as_groom = match_charts(chart, partner, "groom")
    assert points_of(as_groom) == [0, 1, 1.5, 1, 3, 2, 7, 8]
    as_bride = match_charts(chart, partner, "bride")
    assert points_of(as_bride) == [1, 1, 1.5, 1, 3, 0, 7, 8]
    with pytest.raises(ValueError):
        match_charts(chart, partner, "other")


# --- All pairs -------------------------------------------------------------

def test_the_eight_kootas_are_worth_one_to_eight():
    assert [koota[2] for koota in KOOTAS] == list(range(1, 9))
    assert sum(koota[2] for koota in KOOTAS) == MOST_POINTS == 36


def test_totals_over_all_pairs(all_pairs):
    totals = [match.total for match in all_pairs]
    assert len(totals) == 11664
    assert min(totals) == 3 and max(totals) == 35
    assert sum(totals) == 242920
    assert round(sum(totals) / len(totals), 1) == AVERAGE_POINTS
    enough = [total for total in totals if total >= USUAL_MARK]
    assert round(len(enough) / len(totals), 5) == 0.69993
    for match in all_pairs:
        assert match.total == sum(points_of(match))
        for koota in match.kootas:
            assert 0 <= koota.points <= koota.most


def test_set_aside_over_all_pairs(all_pairs):
    same_nadi = [m for m in all_pairs if m.find("nadi").points == 0]
    bad_bhakoot = [m for m in all_pairs if m.find("bhakoot").points == 0]
    assert len(same_nadi) == 3888 and len(bad_bhakoot) == 5832
    assert sum(m.rule_for("nadi") is not None for m in same_nadi) == 468
    assert sum(m.rule_for("bhakoot") is not None for m in bad_bhakoot) == 2320
    for match in all_pairs:
        if match.find("nadi").points == 8:
            assert match.rule_for("nadi") is None
        if match.find("bhakoot").points == 7:
            assert match.rule_for("bhakoot") is None


def test_tara_is_never_zero(all_pairs):
    """For two different stars the two counts add up to 29."""
    for match in all_pairs:
        first = star_count(match.bride, match.groom)
        second = star_count(match.groom, match.bride)
        if match.bride.star == match.groom.star:
            assert first == second == 1
        else:
            assert first + second == 29
        assert match.find("tara").points in (1.5, 3)


def test_only_varna_and_gana_know_a_direction(all_pairs):
    changed = set()
    for match in all_pairs:
        turned = match_moons(match.groom, match.bride)
        for koota, other in zip(match.kootas, turned.kootas):
            if koota.points != other.points:
                changed.add(koota.id)
        assert rule_ids(match) == rule_ids(turned)
    assert changed == {"varna", "gana"}


# --- The tables ------------------------------------------------------------

def test_yoni_table():
    enemies = (
        ("Horse", "Buffalo"), ("Elephant", "Lion"), ("Sheep", "Monkey"),
        ("Serpent", "Mongoose"), ("Dog", "Deer"), ("Cat", "Rat"),
        ("Cow", "Tiger"),
    )
    zeros = 0
    for row in range(14):
        for column in range(14):
            points = YONI_POINTS[row][column]
            assert points == YONI_POINTS[column][row]
            assert (points == 4) == (row == column)
            zeros += points == 0
    for first, second in enemies:
        row = YONI_GROUPS.index(first)
        assert YONI_POINTS[row][YONI_GROUPS.index(second)] == 0
    assert zeros == 14
    # Every animal has two stars, only the mongoose has one.
    counts = {animal: YONI_OF_STAR.count(animal) for animal in YONI_GROUPS}
    assert counts.pop("Mongoose") == 1
    assert set(counts.values()) == {2}


def test_groups_of_the_stars_and_signs():
    for gana in ("Deva", "Manushya", "Rakshasa"):
        assert GANA_OF_STAR.count(gana) == 9
    nadis = [place_of_pada(star, 1).nadi for star in range(27)]
    for nadi in ("Adi", "Madhya", "Antya"):
        assert nadis.count(nadi) == 9
    for row in range(4):
        for column in range(4):
            assert VASHYA_POINTS[row][column] == VASHYA_POINTS[column][row]


def test_place_of_pada_fits_the_zodiac():
    assert place("Krittika", 1).sign_name == "Aries"
    assert place("Krittika", 2).sign_name == "Taurus"
    assert place("Revati", 4).sign_name == "Pisces"
    assert place("Punarvasu", 4).sign_name == "Cancer"


def test_the_twenty_sign_pairs_that_are_set_aside():
    """With a clear Nadi: six 2/12, eight 5/9 and six 6/8 pairs."""
    found = {}
    for first in range(12):
        for second in range(first + 1, 12):
            # Two stars with different nadis, so that Nadi is clear.
            bride = MoonPlace(first, 0, 1)
            groom = MoonPlace(second, 1, 1)
            if count_houses(first, second) not in BHAKOOT_BAD:
                assert bhakoot_rule(bride, groom) is None
                continue
            rule = bhakoot_rule(bride, groom)
            if rule is not None:
                pair = f"{SIGNS[first]}-{SIGNS[second]}"
                found.setdefault(rule.id, []).append(pair)
    assert found["B1"] == [
        "Aries-Scorpio", "Taurus-Libra", "Capricorn-Aquarius",
    ]
    assert found["B3"] == [
        "Gemini-Capricorn", "Cancer-Sagittarius", "Virgo-Aquarius",
    ]
    assert len(found["B2"]) == 14
    assert "Leo-Pisces" in found["B2"] and "Cancer-Pisces" not in found["B2"]


def test_friendly_six_eight_works_from_both_sides():
    cancer, sagittarius = SIGNS.index("Cancer"), SIGNS.index("Sagittarius")
    assert is_friendly_six_eight(cancer, sagittarius)
    assert is_friendly_six_eight(sagittarius, cancer)
    assert not is_friendly_six_eight(SIGNS.index("Aries"), SIGNS.index("Virgo"))


def test_bhakoot_stays_when_nadi_is_not_clear():
    """Aries and Leo have friendly lords, but Ashwini and Uttara Phalguni are
    both Adi, in different signs and stars."""
    match = match_moons(place("Ashwini", 1), place("Uttara Phalguni", 1))
    assert match.find("nadi").points == match.find("bhakoot").points == 0
    assert match.set_aside == ()


def test_one_star_in_one_pada_has_no_rule():
    match = match_moons(place("Rohini", 2), place("Rohini", 2))
    assert match.total == 28 and match.set_aside == ()


# --- One Moon with all stars ------------------------------------------------

def test_star_parts():
    parts = star_parts()
    assert len(parts) == 36
    assert sum(len(padas) for _, _, padas in parts) == 108
    assert {star for star, _, _ in parts} == set(range(27))


def test_star_fits_for_one_side():
    own = place("Vishakha", 2)
    fits = star_fits(own, "groom")
    assert len(fits) == 36
    totals = [fit.total for fit in fits]
    assert totals == sorted(totals, reverse=True)
    for fit in fits:
        assert fit.match == match_for(own, fit.place, "groom")
        assert fit.total == fit.match.total
        assert fit.other_total == match_for(own, fit.place, "bride").total
        for pada in fit.padas:
            same = match_for(own, place_of_pada(fit.place.star, pada), "groom")
            assert same.total == fit.total
    assert [(fit.place.star_name, fit.total) for fit in fits[:3]] == [
        ("Chitra", 34.5), ("Dhanishta", 29), ("Vishakha", 28),
    ]
    assert fits[0].reason == (
        "lord Venus for both, same sign, Tiger for both, both strong-willed, "
        "different nadi"
    )
    assert fits[1].place.sign_name == "Capricorn" and fits[1].padas == (1, 2)
    assert fits[1].reason == (
        "Venus with Saturn, 4th sign, Tiger with Lion, both strong-willed, "
        "different nadi"
    )


def test_star_fits_without_a_side_take_the_lower_total():
    own = place("Anuradha", 2)
    both = {}
    for side in ("bride", "groom"):
        both[side] = {
            (fit.place.star, fit.place.sign): fit.total
            for fit in star_fits(own, side)
        }
    differs = 0
    for fit in star_fits(own):
        key = (fit.place.star, fit.place.sign)
        lower = min(both["bride"][key], both["groom"][key])
        higher = max(both["bride"][key], both["groom"][key])
        assert (fit.total, fit.other_total) == (lower, higher)
        differs += lower != higher
    assert differs > 5


def test_the_own_star_gets_another_pada_if_there_is_one():
    own = place("Rohini", 1)
    for fit in star_fits(own, "bride"):
        if fit.place.star == own.star:
            assert fit.place.pada == 2
            assert rule_ids(fit.match) == ["N3"]
    own = place("Krittika", 1)  # alone in Aries
    ids = {}
    for fit in star_fits(own, "bride"):
        if fit.place.star == own.star:
            ids[fit.place.sign_name] = rule_ids(fit.match)
    assert ids == {"Aries": [], "Taurus": ["N2"]}


# --- PyJHora ---------------------------------------------------------------

@pytest.fixture(scope="module")
def pyjhora():
    """Gives the saved answers of PyJHora 5.0.6."""
    return json.loads(PYJHORA_FILE.read_text(encoding="utf-8"))


def saved_points(table: list[str], match) -> float:
    """Takes a saved table and a match. Gives PyJHora's points for the pair."""
    bride = match.bride.star * 4 + match.bride.pada - 1
    groom = match.groom.star * 4 + match.groom.pada - 1
    letter = table[bride][groom]
    return LETTERS[letter] if letter in LETTERS else float(letter)


def test_the_moons_of_the_made_up_people(pyjhora):
    """The first one is our main chart."""
    own = moon_place(main_chart())
    first = pyjhora["moons"][0]
    assert (first["star"], first["pada"]) == (own.star, own.pada)
    for pair in pyjhora["pairs"]:
        moons = {moon["name"]: moon for moon in pyjhora["moons"]}
        bride, groom = moons[pair["bride"]], moons[pair["groom"]]
        match = match_moons(place_of_pada(bride["star"], bride["pada"]),
                            place_of_pada(groom["star"], groom["pada"]))
        ours = dict(zip(ORDER, points_of(match)))
        theirs = dict(zip(pyjhora["order"], pair["points"]))
        for name in ("yoni", "maitri", "bhakoot", "nadi"):
            assert ours[name] == theirs[name], pair
        assert ours["tara"] == 3 - theirs["tara"], pair


def test_graha_maitri_and_nadi_are_the_same(all_pairs, pyjhora):
    for name in ("maitri", "nadi"):
        table = pyjhora["tables"][name]
        for match in all_pairs:
            assert match.find(name).points == saved_points(table, match)


def test_pyjhora_counts_the_bad_taras(all_pairs, pyjhora):
    """It gives points for the taras 3, 5 and 7. MC 6.24 says the opposite."""
    table = pyjhora["tables"]["tara"]
    assert TARA_BAD == (3, 5, 7)
    for match in all_pairs:
        assert match.find("tara").points == 3 - saved_points(table, match)


def differences(all_pairs, pyjhora, name: str) -> dict:
    """Gives {(bride's group, groom's group): (ours, PyJHora)} if they differ.

    The group is the animal, the gana, the sign or the sign group.
    """
    groups = {
        "yoni": lambda moon: moon.yoni, "gana": lambda moon: moon.gana,
        "bhakoot": lambda moon: moon.sign_name,
        "varna": lambda moon: moon.varna,
    }
    group = groups[name]
    table = pyjhora["tables"][name]
    found = {}
    for match in all_pairs:
        ours = match.find(name).points
        theirs = saved_points(table, match)
        if ours != theirs:
            key = (group(match.bride), group(match.groom))
            found.setdefault(key, set()).add((ours, theirs))
    return found


def test_yoni_differs_only_for_horse_and_deer(all_pairs, pyjhora):
    """The printed charts have 2 or 3 there. No chart we read has 1."""
    assert differences(all_pairs, pyjhora, "yoni") == {
        ("Horse", "Deer"): {(3, 1)}, ("Deer", "Horse"): {(3, 1)},
    }


def test_bhakoot_differs_in_one_cell(all_pairs, pyjhora):
    """Aquarius and Cancer are 6/8. PyJHora's own mirror cell has 0 too."""
    assert differences(all_pairs, pyjhora, "bhakoot") == {
        ("Aquarius", "Cancer"): {(0, 7)},
    }


def test_gana_has_another_chart(all_pairs, pyjhora):
    """Ours is Daivajna Manohara. PyJHora has Joshi's chart, sides swapped."""
    assert differences(all_pairs, pyjhora, "gana") == {
        ("Deva", "Manushya"): {(4, 6)}, ("Deva", "Rakshasa"): {(2, 0)},
        ("Manushya", "Rakshasa"): {(1, 0)}, ("Rakshasa", "Deva"): {(0, 1)},
    }


def test_varna_swaps_two_sign_groups(all_pairs, pyjhora):
    """PyJHora swaps the earth and the air signs. Ours follow MC 6.22."""
    assert differences(all_pairs, pyjhora, "varna") == {
        (4, 3): {(1, 0)}, (3, 4): {(0, 1)},
    }


def test_number_of_pairs_that_differ(all_pairs, pyjhora):
    """As counted in the research. Vashya has five groups in PyJHora."""
    counts = {}
    for name in ORDER:
        table = pyjhora["tables"][name]
        counts[name] = 0
        for match in all_pairs:
            if match.find(name).points != saved_points(table, match):
                counts[name] += 1
    assert counts == {
        "varna": 1458, "vashya": 7941, "tara": 3888, "yoni": 128,
        "maitri": 0, "gana": 5184, "bhakoot": 81, "nadi": 0,
    }


def test_taras_come_in_nine_pairs():
    """Our report has a text for each of them."""
    pairs = set()
    for star in range(27):
        for other in range(27):
            first = place_of_pada(star, 1)
            second = place_of_pada(other, 1)
            pairs.add((tara_of(first, second), tara_of(second, first)))
    assert pairs == {
        (1, 1), (2, 9), (3, 8), (4, 7), (5, 6), (6, 5), (7, 4), (8, 3), (9, 2),
    }
