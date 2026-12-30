"""Ashtakavarga: the tables against three old books, and the points.

The book tables were copied from published translations, never from our own
table or from PyJHora. tests/test_against_pyjhora.py compares the results for
six charts with PyJHora.
"""

import pytest

from made_up_charts import main_chart, simple_chart
from vama.ashtakavarga import (
    GIVERS, GOOD_PLACES, GRAND_TOTAL, SEVEN_PLANETS, TOTALS,
    answer_ashtakavarga, calculate_ashtakavarga, points_level,
)
from vama.constants import SIGNS

ALL = " ".join(GIVERS)
ALL_BUT_SUN = ALL.replace("Sun ", "")
ALL_BUT_SATURN = ALL.replace("Saturn ", "")

# Brihat Parashara Hora Shastra 66.43-60, in the order of the book: which
# planets give a point in the 1st to the 12th place from themselves.
# https://archive.org/stream/ParasharaHoraSastra/BrihatParasharaHoraSastraVedicAstrologyEbook_djvu.txt
# Verses 16-42 give the opposite list, who gives none. With it two mistakes
# could be corrected: "Saturn" for "Sun" in Mercury's 5th place (at least one
# other book that follows Parashara has it too), and Jupiter left out in its
# own 1st and 4th place.
PARASHARA = {
    "Sun": (
        "Saturn Mars Sun", "Saturn Mars Sun", "Mercury Moon Lagna",
        "Lagna Sun Saturn Mars", "Jupiter Mercury",
        "Lagna Venus Mercury Jupiter Moon", "Sun Mars Saturn Venus",
        "Saturn Mars Sun", "Sun Mars Saturn Mercury Jupiter",
        "Lagna Sun Saturn Mars Mercury Moon",
        "Sun Moon Mars Mercury Jupiter Saturn Lagna", "Lagna Venus Mercury",
    ),
    "Moon": (
        "Mercury Moon Jupiter", "Jupiter Mars",
        "Mercury Sun Moon Mars Saturn Venus Lagna", "Jupiter Venus Mercury",
        "Mars Mercury Venus Saturn", "Sun Moon Mars Saturn Lagna",
        "Sun Moon Jupiter Mercury Venus", "Sun Mercury Jupiter", "Venus Moon",
        "Sun Mercury Jupiter Venus Moon Lagna Mars", ALL, "",
    ),
    "Mars": (
        "Lagna Saturn Mars", "Mars", "Lagna Mercury Moon Sun", "Saturn Mars",
        "Mercury Sun", "Mercury Moon Jupiter Sun Lagna Venus", "Saturn Mars",
        "Saturn Mars Venus", "Saturn", "Mars Sun Jupiter Saturn Lagna", ALL,
        "Jupiter Venus",
    ),
    "Mercury": (
        "Lagna Saturn Mars Venus Mercury", "Lagna Mars Moon Venus Saturn",
        "Venus Mercury", "Lagna Moon Saturn Venus Mars", "Mercury Sun Venus",
        "Jupiter Mercury Sun Moon Lagna", "Mars Saturn",
        "Mars Saturn Lagna Moon Venus Jupiter",
        "Saturn Mars Sun Mercury Venus", "Lagna Saturn Mars Mercury Moon", ALL,
        "Jupiter Mercury Sun",
    ),
    "Jupiter": (
        "Lagna Mars Sun Mercury Jupiter",
        "Jupiter Lagna Mars Sun Mercury Moon Venus", "Saturn Jupiter Sun",
        "Lagna Mars Sun Mercury Jupiter", "Venus Moon Lagna Mercury Saturn",
        "Venus Lagna Mercury Saturn", "Lagna Mars Jupiter Sun Moon",
        "Jupiter Sun Mars", "Venus Sun Lagna Moon Mercury",
        "Jupiter Mercury Mars Sun Venus Lagna", ALL_BUT_SATURN, "Saturn",
    ),
    "Venus": (
        "Lagna Venus Moon", "Lagna Venus Moon",
        "Lagna Venus Moon Mercury Saturn Mars", "Lagna Venus Moon Saturn Mars",
        "Lagna Mercury Moon Jupiter Saturn Venus", "Mercury Mars", "",
        "Venus Sun Moon Jupiter Lagna Saturn", ALL_BUT_SUN,
        "Venus Jupiter Saturn", ALL, "Mars Moon Sun",
    ),
    "Saturn": (
        "Sun Lagna", "Sun", "Lagna Moon Mars Saturn", "Lagna Sun",
        "Jupiter Saturn Mars", ALL_BUT_SUN, "Sun", "Sun Mercury", "Mercury",
        "Sun Mars Lagna Mercury", ALL, "Mars Mercury Jupiter Venus",
    ),
}

# The good places from the Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn and
# the lagna. Phaladeepika 23.3-9, V. Subrahmanya Sastri, 2nd edition 1950:
# https://archive.org/details/Phaladeepika2ndEd.1950ByVSubrahmanyaSastri
PHALADEEPIKA = {
    "Sun": (
        "1 2 4 7 8 9 10 11", "3 6 10 11", "1 2 4 7 8 9 10 11",
        "3 5 6 9 10 11 12", "5 6 9 11", "6 7 12", "1 2 4 7 8 9 10 11",
        "3 4 6 10 11 12",
    ),
    "Moon": (
        "3 6 7 8 10 11", "1 3 6 7 10 11", "2 3 5 6 9 10 11",
        "1 3 4 5 7 8 10 11", "1 2 4 7 8 10 11", "3 4 5 7 9 10 11", "3 5 6 11",
        "3 6 10 11",
    ),
    "Mars": (
        "3 5 6 10 11", "3 6 11", "1 2 4 7 8 10 11", "3 5 6 11", "6 10 11 12",
        "6 8 11 12", "1 4 7 8 9 10 11", "1 3 6 10 11",
    ),
    "Mercury": (
        "5 6 9 11 12", "2 4 6 8 10 11", "1 2 4 7 8 9 10 11",
        "1 3 5 6 9 10 11 12", "6 8 11 12", "1 2 3 4 5 8 9 11",
        "1 2 4 7 8 9 10 11", "1 2 4 6 8 10 11",
    ),
    "Jupiter": (
        "1 2 3 4 7 8 9 10 11", "2 5 7 9 11", "1 2 4 7 8 10 11",
        "1 2 4 5 6 9 10 11", "1 2 3 4 7 8 10 11", "2 5 6 9 10 11", "3 5 6 12",
        "1 2 4 5 6 7 9 10 11",
    ),
    "Venus": (
        "8 11 12", "1 2 3 4 5 8 9 11 12", "3 5 6 9 11 12", "3 5 6 9 11",
        "5 8 9 10 11", "1 2 3 4 5 8 9 10 11", "3 4 5 8 9 10 11",
        "1 2 3 4 5 8 9 11",
    ),
    "Saturn": (
        "1 2 4 7 8 10 11", "3 6 11", "3 5 6 10 11 12", "6 8 9 10 11 12",
        "5 6 11 12", "6 11 12", "3 5 6 11", "1 3 4 6 10 11",
    ),
}

# Narada Purana, part 1, 55.151-164, has the same table as Phaladeepika. In
# two places the web page lost a 1 when the book was scanned:
# https://www.wisdomlib.org/hinduism/book/narada-purana-english/d/doc1547566.html
NARADA_PURANA_DIFFERS = {
    ("Mars", "Mars"): "2 4 7 8 10 11",
    ("Venus", "Venus"): "2 3 4 5 8 9 10 11",
}

# table, giver: (ours, Phaladeepika's, why ours stays)
PARASHARA_STAYS = (
    "Ours is Brihat Parashara Hora Shastra, as the page says. Phaladeepika "
    "follows Varahamihira (Brihat Jataka 9) here"
)
# Not only these two differ. Patel and Aiyar (1957) follow Parashara and still
# have Phaladeepika's two Moon rows. Brihat Jataka 9.2 has a fourth difference:
# the Moon's table counted from Jupiter has 12 instead of 2.
KNOWN_TABLE_DIFFERENCES = {
    ("Moon", "Moon"): ("1 3 6 7 9 10 11", "1 3 6 7 10 11", PARASHARA_STAYS),
    ("Moon", "Mars"): ("2 3 5 6 10 11", "2 3 5 6 9 10 11", PARASHARA_STAYS),
    ("Venus", "Mars"): ("3 4 6 9 11 12", "3 5 6 9 11 12", PARASHARA_STAYS),
}


def places_text(places):
    """Takes (1, 2, 4). Gives "1 2 4"."""
    return " ".join(str(place) for place in places)


# --- The tables ------------------------------------------------------------

@pytest.mark.parametrize("planet", SEVEN_PLANETS)
def test_table_of_brihat_parashara_hora_shastra(planet):
    assert len(PARASHARA[planet]) == 12
    for place, names in enumerate(PARASHARA[planet], start=1):
        ours = set()
        for giver in GIVERS:
            if place in GOOD_PLACES[planet][giver]:
                ours.add(giver)
        assert ours == set(names.split()), f"{planet}, place {place}"


def test_table_of_phaladeepika():
    """Only the known differences, and every one of those."""
    differences = {}
    for planet in SEVEN_PLANETS:
        assert len(PHALADEEPIKA[planet]) == len(GIVERS)
        for giver, theirs in zip(GIVERS, PHALADEEPIKA[planet]):
            ours = places_text(GOOD_PLACES[planet][giver])
            if ours != theirs:
                differences[(planet, giver)] = (ours, theirs)
    expected = {}
    for key, (ours, theirs, _) in KNOWN_TABLE_DIFFERENCES.items():
        expected[key] = (ours, theirs)
    assert differences == expected


def test_table_of_narada_purana():
    """The two places that differ from Phaladeepika each miss a 1."""
    for (planet, giver), theirs in NARADA_PURANA_DIFFERS.items():
        assert places_text(GOOD_PLACES[planet][giver]) == f"1 {theirs}"


def test_totals_of_the_tables():
    """48, 49, 39, 54, 56, 52 and 39 make 337, by both traditions."""
    for planet in SEVEN_PLANETS:
        ours = 0
        for giver in GIVERS:
            ours += len(GOOD_PLACES[planet][giver])
        theirs = 0
        for places in PHALADEEPIKA[planet]:
            theirs += len(places.split())
        assert ours == theirs == TOTALS[planet]
    assert list(TOTALS.values()) == [48, 49, 39, 54, 56, 52, 39]
    assert sum(TOTALS.values()) == GRAND_TOTAL == 337


# --- The points of a chart -------------------------------------------------

def test_points_are_counted_from_each_giver():
    """With everything in Aries, a place number is the sign number."""
    places = {name: "Aries" for name in SEVEN_PLANETS}
    result = calculate_ashtakavarga(simple_chart("Aries", **places))
    for planet in SEVEN_PLANETS:
        expected = [len(names.split()) for names in PARASHARA[planet]]
        assert list(result.planets[planet]) == expected


def test_one_giver_moved():
    """Saturn's points in the Sun's table move with Saturn."""
    places = {name: "Aries" for name in SEVEN_PLANETS}
    before = calculate_ashtakavarga(simple_chart("Aries", **places))
    places["Saturn"] = "Pisces"
    after = calculate_ashtakavarga(simple_chart("Aries", **places))
    change = []
    for sign in range(12):
        change.append(
            after.planets["Sun"][sign] - before.planets["Sun"][sign]
        )
    # From Aries it gave 1 2 4 7 8 9 10 11, from Pisces 12 1 3 6 7 8 9 10.
    assert change == [0, -1, 1, -1, 0, 1, 0, 0, 0, 0, -1, 1]


def test_totals_of_a_chart_and_the_houses():
    chart = main_chart()
    result = calculate_ashtakavarga(chart)
    for planet in SEVEN_PLANETS:
        assert sum(result.planets[planet]) == TOTALS[planet]
        assert max(result.planets[planet]) <= 8
    assert sum(result.total) == GRAND_TOTAL

    assert [item.house for item in result.signs] == list(range(1, 13))
    assert result.signs[0].sign_index == chart.lagna.point.sign_index
    for item in result.signs:
        assert item.points == result.total[item.sign_index]
        assert item.level == points_level(item.points)


def test_levels():
    """Phaladeepika 24.37: 30 or more, 25 to 30, and lower than 25."""
    assert points_level(45) == points_level(30) == "strong"
    assert points_level(29) == points_level(25) == "average"
    assert points_level(24) == points_level(10) == "needs more effort"


def test_answer_for_the_page():
    chart = main_chart()
    answer = answer_ashtakavarga(chart)
    result = calculate_ashtakavarga(chart)
    assert len(answer["rows"]) == 12
    assert answer["rows"][0]["sign"] == chart.lagna.point.sign
    for row in answer["rows"]:
        assert sum(row["by_planet"].values()) == row["points"]
        assert row["points"] == result.total[SIGNS.index(row["sign"])]
    assert "Phaladeepika" in answer["levels_note"]
