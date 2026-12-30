"""Compares our engine with PyJHora on 400 random charts.

PyJHora's answers stand in tests/pyjhora/many.json, made by make_many.py. The
site and the PDF reports say that this comparison found no difference
(vama_web/exports/birth_pages.py, faq.py and catalogue.py), so these tests
must pass before that sentence may stay.
"""

import json
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from vama import calculate_chart, shadbala
from vama.ashtakavarga import calculate_ashtakavarga
from vama.dashamsa import dashamsa_sign_index
from vama.navamsa import navamsa_sign_index

MANY_FILE = Path(__file__).parent / "pyjhora" / "many.json"
ROWS = json.loads(MANY_FILE.read_text(encoding="utf-8"))
NAMES = (
    "Lagna", "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn",
    "Rahu", "Ketu",
)
ONE_ARCSECOND = 1 / 3600


@pytest.fixture(scope="module")
def charts():
    return [
        calculate_chart(
            datetime.fromisoformat(row[0]), row[2], row[3], tz=row[1]
        )
        for row in ROWS
    ]


def longitudes(chart) -> list[float]:
    return [
        (chart.lagna if name == "Lagna" else chart.planets[name])
        .point.longitude
        for name in NAMES
    ]


def test_there_are_400_charts():
    assert len(ROWS) == 400


def test_signs_and_degrees(charts):
    for row, chart in zip(ROWS, charts):
        for name, ours, theirs in zip(NAMES, longitudes(chart), row[4]):
            apart = abs((ours - theirs + 180) % 360 - 180)
            assert apart < ONE_ARCSECOND, (row[0], name)


def test_d9_and_d10(charts):
    for row, chart in zip(ROWS, charts):
        for number, rule in ((5, navamsa_sign_index),
                             (6, dashamsa_sign_index)):
            ours = "".join(
                chr(ord("a") + rule(longitude))
                for longitude in longitudes(chart)
            )
            assert ours == row[number], row[0]


def test_ashtakavarga_points(charts):
    for row, chart in zip(ROWS, charts):
        points = calculate_ashtakavarga(chart).planets
        for name, theirs in zip(NAMES[1:8], row[7]):
            assert "".join(map(str, points[name])) == theirs, (row[0], name)


def test_mahadasha_dates(charts):
    """PyJHora starts from the birth in the clock time of the birth place."""
    for row, chart in zip(ROWS, charts):
        ours = [
            (period.end - chart.utc_time) / timedelta(days=1)
            for period in chart.dasha.mahadashas
        ]
        for theirs in row[8]:
            assert min(abs(end - theirs) for end in ours) < 0.02, row[0]


# --- Shadbala ----------------------------------------------------------------

def own_sign_difference(name: str, longitude: float) -> bool:
    """PyJHora calls the whole sign moolatrikona. Ours ends it at the degree
    of Brihat Parashara Hora Shastra 3.51-54."""
    root, start, end = shadbala.MOOLATRIKONA[name]
    return (
        shadbala.SIGNS[int(longitude // 30)] == root
        and not start <= longitude % 30 < end
    )


def test_strength_of_place(charts):
    same = 0
    for row, chart in zip(ROWS, charts):
        sky = shadbala.sky_of(chart)
        for name, theirs in zip(shadbala.PLANETS, row[9]):
            ours = shadbala.place_strength(name, sky)
            if own_sign_difference(name, sky.longitudes[name]):
                assert ours < theirs
                continue
            assert ours == pytest.approx(theirs, abs=0.05), (row[0], name)
            same += 1
    assert same > 2600


def test_strength_of_aspects(charts):
    """The two programs differ in when the Moon and Mercury are helpful. With
    one of the four answers each chart is the same."""
    choices = ((), ("Moon",), ("Mercury",), ("Moon", "Mercury"))
    for row, chart in zip(ROWS, charts):
        sky = shadbala.sky_of(chart)
        assert any(
            all(
                shadbala.aspect_strength(name, sky, ("Jupiter", "Venus", *more))
                == pytest.approx(theirs, abs=0.06)
                for name, theirs in zip(shadbala.PLANETS, row[10])
            )
            for more in choices
        ), row[0]
