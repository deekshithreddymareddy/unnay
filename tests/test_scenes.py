"""The shared drawings stay inside their area and nothing in them overlaps.

Checked for the star ring and the strength petals of random charts, and for
crowded timelines and D9 slopes. Text is measured with the font of the PDF,
which is also the font of the website.
"""

from types import SimpleNamespace

import pytest
from book_checks import NOW, random_charts
from reportlab.pdfbase.pdfmetrics import stringWidth

from vama.constants import PLANET_NAMES
from vama.question_strength import SCORED_PLANETS, score_planet
from vama.reports.book_facts import planet_facts
from vama.reports.scenes import (
    DIGNITY_ROWS, slope_scene, stars_scene, strength_scene, timeline_scene,
)
from vama.spouse_timing import Month
from vama_web.exports.look import BODY, BOLD, load_fonts

CHARTS = 60
# A planet picture is a solid disc of about 3/4 of its box, in a soft glow.
DISC = 0.75


@pytest.fixture(scope="module")
def charts():
    """Gives the random charts, and loads the fonts to measure text with."""
    load_fonts()
    return random_charts(CHARTS)


def full_box(shape: dict) -> tuple:
    """Takes a text or a planet. Gives (left, top, right, bottom) of all of it.

    For text the box goes from the top of the letters to below the line.
    """
    if shape["shape"] == "words":
        font = BODY
        if shape["bold"]:
            font = BOLD
        wide = stringWidth(shape["words"], font, shape["size"])
        left = shape["x"]
        if shape["side"] == "middle":
            left = left - wide / 2
        elif shape["side"] == "end":
            left = left - wide
        return (left, shape["y"] - 0.72 * shape["size"], left + wide,
                shape["y"] + 0.22 * shape["size"])
    half = shape["size"] / 2
    return (shape["x"] - half, shape["y"] - half, shape["x"] + half,
            shape["y"] + half)


def solid_box(shape: dict) -> tuple:
    """Takes a text or a planet. Gives the box of the text or the disc."""
    if shape["shape"] == "words":
        return full_box(shape)
    half = shape["size"] * DISC / 2
    return (shape["x"] - half, shape["y"] - half, shape["x"] + half,
            shape["y"] + half)


def name_of(shape: dict) -> str:
    """Takes a text or a planet. Gives what it says or which planet it is."""
    if shape["shape"] == "words":
        return shape["words"]
    return shape["name"]


def problems_of(graphic: dict) -> list[str]:
    """Takes a drawing. Gives what leaves its area and what overlaps."""
    found = []
    labels = []
    for shape in graphic["shapes"]:
        if shape["shape"] in ("words", "planet"):
            labels.append(shape)
    for shape in labels:
        left, top, right, bottom = full_box(shape)
        if left < 0 or top < 0:
            found.append(f"{name_of(shape)} leaves the drawing")
        elif right > graphic["width"] or bottom > graphic["height"]:
            found.append(f"{name_of(shape)} leaves the drawing")
    for first in range(len(labels)):
        for second in range(first + 1, len(labels)):
            one = labels[first]
            two = labels[second]
            if one["shape"] == "planet" and two["shape"] == "planet":
                distance = ((one["x"] - two["x"]) ** 2
                            + (one["y"] - two["y"]) ** 2) ** 0.5
                touching = distance < DISC * (one["size"] + two["size"]) / 2
            else:
                a = solid_box(one)
                b = solid_box(two)
                touching = (a[0] < b[2] and b[0] < a[2] and a[1] < b[3]
                            and b[1] < a[3])
            if touching:
                found.append(f"{name_of(one)} overlaps {name_of(two)}")
    return found


def test_planets_in_the_27_stars(charts):
    for number, chart in enumerate(charts):
        rows = []
        for name in PLANET_NAMES:
            rows.append({
                "name": name, "longitude": chart.planets[name].point.longitude,
            })
        moon = chart.planets["Moon"].point
        graphic = stars_scene("moon", rows, {
            "star": moon.nakshatra_index, "pada": moon.pada,
            "lord": moon.nakshatra_lord,
        })
        assert problems_of(graphic) == [], f"chart {number}"


def test_strength_of_the_planets(charts):
    for number, chart in enumerate(charts):
        scores = []
        for name in SCORED_PLANETS:
            scores.append(score_planet(chart, name))
        graphic = strength_scene("planets", scores, ["Sun", "Venus"])
        assert problems_of(graphic) == [], f"chart {number}"


def test_close_low_scores_keep_apart():
    """Two neighbours with the lowest scores: their numbers must not touch."""
    load_fonts()
    scores = []
    for name in SCORED_PLANETS:
        scores.append({"name": name, "total": -10, "total_text": "-10"})
    graphic = strength_scene("planets", scores, [])
    assert problems_of(graphic) == []


def test_planets_in_one_crowded_place():
    """Five planets in the same degree, across 0, still do not touch."""
    rows = []
    longitudes = (358, 359, 0, 1, 2, 90, 150, 200, 270)
    for name, longitude in zip(PLANET_NAMES, longitudes):
        rows.append({"name": name, "longitude": longitude})
    load_fonts()
    graphic = stars_scene("moon", rows, {"star": 0, "pada": 1,
                                         "lord": "Ketu"})
    assert problems_of(graphic) == []


def made_up_timing(best_first: int, second_first: int, count: int = 84):
    """Takes where the best and second windows start. Gives a timing.

    Each window is six months long. The slower window is at the end.
    """
    months = []
    first = Month(2027, 1)
    for place in range(count):
        months.append(SimpleNamespace(
            month=first + place, score=5.0, level="steady",
        ))

    def window(start: int) -> SimpleNamespace:
        """Takes the first month of a window. Gives the window."""
        return SimpleNamespace(
            first=start, length=6,
            dates=f"{first + start} to {first + start + 5}",
        )

    return SimpleNamespace(
        months=months, best=window(best_first), second=window(second_first),
        careful=window(count - 6),
    )


@pytest.mark.parametrize("best, second", [
    (0, 7), (7, 0), (78, 71), (71, 78), (40, 47), (47, 40),
])
def test_best_and_second_never_touch(best, second):
    """Windows next to each other, also at both ends of the timeline."""
    load_fonts()
    timing = made_up_timing(best, second)
    graphic = timeline_scene("when", "marriage", timing, [], Month(2027, 1))
    assert problems_of(graphic) == []


def test_crowded_lines_of_the_slope():
    """All seven planets on the same line, on both sides, stay apart."""
    load_fonts()
    names = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")
    for key, _words in DIGNITY_ROWS:
        for count in range(1, 8):
            rows = []
            for name in names[:count]:
                rows.append({"name": name, "first": key, "second": key})
            graphic = slope_scene("d9", "D9", rows)
            assert problems_of(graphic) == [], (key, count)


def test_slope_of_random_charts(charts):
    """The D9 slope of real charts: no planet hides another."""
    for number, chart in enumerate(charts):
        rows = []
        for name in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus",
                     "Saturn"):
            planet = planet_facts(chart, name, NOW)
            rows.append({
                "name": name, "first": planet["dignity"],
                "second": planet["d9_dignity"],
            })
        graphic = slope_scene("d9", "D9", rows)
        assert problems_of(graphic) == [], f"chart {number}"
