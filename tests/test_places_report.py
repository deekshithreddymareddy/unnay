"""Tests for the places report: the planet lines, the cities and the text.

The known values come from outside: JPL Horizons (another program with other
data), an article and a patent that describe such maps, and PyJHora for the
lines of Rahu.
"""

import json
import math
import re
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

import pytest
from pypdf import PdfReader
from reportlab.pdfbase.pdfmetrics import stringWidth

from book_checks import (
    NOW, all_lines, check_banned_phrases, check_drawing_notes,
    check_no_age_for_ai, check_on_topic, check_report, check_words,
    find_section, make_report, random_charts,
)
from vama import astro_map, calculate_chart, ephemeris
from vama.constants import PLANET_NAMES, SIGN_LORDS
from vama.reports import places
from vama.reports.base import create_report, section_texts
from vama.reports.book import FITS
from vama_web.exports import report_pdf
from vama_web.exports.look import BODY, BOLD, load_everything
from vama.writer import SampleWriter
from vama_web.scenes import map_point

PYJHORA_FILE = Path(__file__).parent / "pyjhora" / "places.json"

# Three made-up moments, as Julian days in UT.
MOMENTS = {
    "A": 2448329.4930555555,  # 13 March 1991, 23:50
    "B": 2443815.2395833335,  # 2 November 1978, 17:45
    "C": 2453209.8805555557,  # 23 July 2004, 9:08
}

# How high JPL Horizons sees a planet from places on our lines, in degrees:
# (moment, planet, angle, latitude, longitude, height seen from the ground, how
# much lower it looks from the ground than from the centre of the Earth).
JPL_HEIGHTS = (
    ("A", "Sun", "ASC", -34.6, 92.9228, -0.0009, 0.0025),
    ("A", "Moon", "ASC", 51.5, 81.6633, -0.9312, 0.9343),
    ("A", "Jupiter", "ASC", 51.5, -159.3787, 0.0004, 0.0005),
    ("A", "Saturn", "ASC", -34.6, 33.2760, 0.0012, 0.0002),
    ("B", "Moon", "DSC", -34.6, 37.2429, -0.9803, 0.9822),
    ("B", "Mars", "ASC", 51.5, -131.2645, -0.0016, 0.0010),
    ("B", "Venus", "DSC", 17.4, -1.4571, -0.0081, 0.0089),
    ("C", "Sun", "ASC", 17.4, -51.9194, -0.0041, 0.0024),
    ("C", "Moon", "DSC", 51.5, -161.0096, -0.9469, 0.9502),
    ("C", "Venus", "ASC", -34.6, -77.4686, -0.0062, 0.0048),
    ("C", "Saturn", "ASC", 17.4, -65.4306, -0.0019, 0.0002),
)


@pytest.fixture(scope="module")
def mysuru():
    """The made-up person of the golden tests."""
    return calculate_chart(
        datetime(1989, 9, 6, 8, 40), 12.2958, 76.6394, tz="Asia/Kolkata"
    )


@pytest.fixture(scope="module")
def mysuru_facts(mysuru):
    """All facts of that person's report."""
    return places.calculate(mysuru, NOW)


def apart(first, second):
    """Takes two longitudes. Gives the difference without its sign."""
    return abs(astro_map.wrap(first - second))


def points_at(*moment):
    """Takes a date and time in UT. Gives the ground points."""
    return astro_map.ground_points(
        ephemeris.julian_day(datetime(*moment, tzinfo=timezone.utc))
    )


# --- The lines -------------------------------------------------------------

def test_lines_agree_with_jpl_horizons():
    """Our lines meet the horizon where JPL Horizons sees the planets."""
    for name, planet, angle, latitude, longitude, height, lower in JPL_HEIGHTS:
        point = astro_map.ground_points(MOMENTS[name])[planet]
        ours = astro_map.line_longitude(point, angle, latitude)
        assert apart(ours, longitude) < 0.0002, (name, planet)
        # Seen from the centre of the Earth the planet is on the horizon.
        assert abs(height + lower) < 0.004, (name, planet)
        there = astro_map.height_in_sky(point, latitude, ours)
        assert abs(there) < 1e-9


@pytest.mark.parametrize("name, planet, peak, latitude, rising, setting", [
    ("A", "Sun", -175.1303, -2.81932, 95.8967, -86.1573),
    ("A", "Venus", -146.2730, 9.11761, 120.3782, -52.9243),
    ("B", "Sun", -90.3475, -14.79918, -174.8294, -5.8655),
    ("B", "Venus", -83.9133, -22.73035, -165.1427, -2.6839),
    ("C", "Sun", 44.6193, 19.96986, -52.9807, 142.2194),
    ("C", "Venus", -0.6857, 18.33698, -97.6143, 96.2429),
])
def test_lines_at_20_north(name, planet, peak, latitude, rising, setting):
    """These values were checked with separate code and JPL data."""
    point = astro_map.ground_points(MOMENTS[name])[planet]
    assert apart(point.longitude, peak) < 0.0001
    assert point.latitude == pytest.approx(latitude, abs=0.00001)
    assert apart(astro_map.line_longitude(point, "MC", 20), peak) < 0.0001
    assert apart(astro_map.line_longitude(point, "IC", 20), peak + 180) < 0.0001
    assert apart(astro_map.line_longitude(point, "ASC", 20), rising) < 0.0001
    assert apart(astro_map.line_longitude(point, "DSC", 20), setting) < 0.0001


def test_lines_agree_with_published_maps():
    """What M. Hillis-Dineen and the patent US 4304554 read off their maps."""
    points = points_at(1917, 5, 29, 20, 0)
    paris = (48.857, 2.352)
    sun = astro_map.line_longitude(points["Sun"], "DSC", paris[0])
    venus = astro_map.line_longitude(points["Venus"], "DSC", paris[0])
    # The two setting lines lie west and east of Paris, the middle in it.
    assert sun < paris[1] < venus
    assert abs((sun + venus) / 2 - paris[1]) < 0.5
    assert astro_map.km_to_line(points["Venus"], "DSC", 52.52, 13.41) < 60
    assert astro_map.km_to_line(points["Mars"], "IC", 55.75, 37.62) < 150
    # The Sun at its highest point runs through Iceland.
    points = points_at(1924, 10, 1, 13, 0)
    assert -24 < points["Sun"].longitude < -13.5


def test_lines_of_rahu_agree_with_pyjhora():
    """PyJHora finds the places from its own lagna, not from our lines."""
    compared = 0
    for birth in json.loads(PYJHORA_FILE.read_text("utf-8")):
        points = astro_map.ground_points(birth["julian_day"])
        for latitude, rising, setting in birth["latitude_rising_setting"]:
            for planet, angle, expected in (
                ("Rahu", "ASC", rising), ("Rahu", "DSC", setting),
                ("Ketu", "DSC", rising), ("Ketu", "ASC", setting),
            ):
                ours = astro_map.line_longitude(
                    points[planet], angle, latitude
                )
                assert apart(ours, expected) < 0.0001, birth["name"]
                compared += 1
    assert compared == 168


def test_zodiac_does_not_matter_and_later_birth_moves_west():
    """The ayanamsa changes nothing; ten minutes later the lines move west."""
    day = MOMENTS["B"]
    before = astro_map.ground_points(day)
    ephemeris.sidereal_longitude(day, "Sun")  # sets the Lahiri ayanamsa
    assert astro_map.ground_points(day) == before
    later = astro_map.ground_points(day + 10 / 1440)
    for planet, point in before.items():
        moved = astro_map.wrap(later[planet].longitude - point.longitude)
        assert -2.6 < moved < -2.3, planet


def test_planet_that_never_rises_has_no_line_there():
    """Far north and south a planet may never rise, so it has no line there."""
    point = astro_map.GroundPoint(10, 20)
    assert astro_map.line_longitude(point, "ASC", 71) is None
    assert astro_map.line_longitude(point, "DSC", -71) is None
    assert astro_map.line_longitude(point, "ASC", 69) is not None
    # Far north it stays up all day, far south it stays down.
    for longitude in range(-180, 180, 15):
        assert abs(astro_map.daily_round(point, 80, longitude)) <= 90
        assert abs(astro_map.daily_round(point, -80, longitude)) >= 90


def test_place_in_the_daily_round():
    """On each line the planet stands at the right place of its daily round."""
    point = astro_map.ground_points(MOMENTS["C"])["Venus"]
    for angle, expected in (("ASC", -90), ("MC", 0), ("DSC", 90)):
        longitude = astro_map.line_longitude(point, angle, 25)
        turned = astro_map.daily_round(point, 25, longitude)
        assert turned == pytest.approx(expected, abs=1e-6)
    longitude = astro_map.line_longitude(point, "IC", 25)
    turned = astro_map.daily_round(point, 25, longitude)
    assert abs(turned) == pytest.approx(180)


# --- Distances -------------------------------------------------------------

def test_distance_to_a_line_agrees_with_a_search():
    """Measures the way to many points of a line and takes the shortest."""
    cities = [(12.3, 76.6), (51.5, -0.1), (-54.8, -68.3), (64.1, -21.9)]
    for planet in ("Moon", "Venus", "Rahu"):
        point = astro_map.ground_points(MOMENTS["A"])[planet]
        for angle in astro_map.ANGLES:
            spots = []
            if angle in ("MC", "IC"):
                longitude = astro_map.line_longitude(point, angle, 0)
                for tenths in range(-900, 901):
                    spots.append((longitude, tenths / 10))
            else:
                for part in astro_map.line_path(point, angle, -90, 90, 1):
                    spots.extend(part)
            for city in cities:
                shortest = min(
                    astro_map.km_between(*city, latitude, longitude)
                    for longitude, latitude in spots
                )
                ours = astro_map.km_to_line(point, angle, *city)
                assert ours <= shortest + 0.01
                # The points of the line are up to 111 km apart.
                assert shortest**2 - ours**2 < 60**2 + ours * 2


def test_paths_stay_on_the_map_and_never_jump():
    """Line paths stay inside the map and never jump across it."""
    for day in MOMENTS.values():
        for planet, point in astro_map.ground_points(day).items():
            for angle in astro_map.ANGLES:
                for part in astro_map.line_path(point, angle, -58, 78):
                    for (first, _), (second, _) in zip(part, part[1:]):
                        assert abs(first - second) < 90, (planet, angle)
                    for longitude, latitude in part:
                        assert -180 <= longitude <= 180
                        assert -58.0001 <= latitude <= 78.0001


def test_direction():
    """Directions and their compass words."""
    assert astro_map.direction(0, 0, 10, 0) == pytest.approx(0)
    assert astro_map.direction(0, 0, 0, 10) == pytest.approx(90)
    assert places.compass_word(359) == "north"
    assert places.compass_word(225) == "south-west"


# --- The cities ------------------------------------------------------------

def test_city_list():
    """Our list has 254 cities, 34 of them in India."""
    cities = astro_map.all_cities()
    assert len(cities) == 254
    assert len({city.id for city in cities}) == 254
    assert len(places.indian_cities()) == 34
    near = [city.name for city in cities if astro_map.is_near_india(city)]
    assert "Kathmandu" in near and "Dubai" in near and "Singapore" in near
    assert "London" not in near and "Mumbai" not in near


def test_lists_agree_with_the_research():
    """Moment C, worked out before this code was written."""
    points = astro_map.ground_points(MOMENTS["C"])
    expected = {
        "career": (
            ["Yerevan", "Thimphu", "Dhaka", "Urumqi", "Riyadh"],
            ["Kolkata", "Guwahati", "Port Blair"],
        ),
        "love": (
            ["Ulaanbaatar", "Chengdu", "Chiang Mai", "Wellington",
             "Monterrey"],
            ["Port Blair", "Shillong", "Kolkata"],
        ),
        "calm": (
            ["New Orleans", "Guatemala City", "Santo Domingo", "Ushuaia",
             "Suva"],
            [],
        ),
    }
    for theme, (abroad, india) in expected.items():
        rows = astro_map.rank_cities(points, theme)
        outside = [row for row in rows if row.city.country != "India"]
        inside = [row for row in rows if row.city.country == "India"]
        chosen = astro_map.pick_cities(outside, 5)
        assert [row.city.name for row in chosen] == abroad
        chosen = astro_map.pick_cities(inside, 3, 3)
        assert [row.city.name for row in chosen] == india
    best = astro_map.rank_cities(points, "career")[0]
    assert best.score == pytest.approx(2.9753, abs=0.0001)


def test_golden_person(mysuru_facts):
    """The lists, scores and dates of the made-up person of Mysuru."""
    facts = mysuru_facts
    assert facts["points"]["Sun"].longitude == pytest.approx(132.1143, abs=1e-3)
    assert facts["points"]["Moon"].latitude == pytest.approx(-22.2440, abs=1e-3)
    expected = {
        # Further away only big cities lead; small places go to also_close.
        # Near ties (0.15 points) are broken by size: Chennai before Raipur.
        "career": (["Ahmedabad", "Mumbai", "Srinagar"],
                   ["Tashkent", "Astana", "Muscat"],
                   ["Fukuoka", "Harbin", "Seoul", "Davao", "Auckland"],
                   ["Darwin", "Alice Springs", "Noumea", "Christchurch"]),
        "love": (["Chennai", "Varanasi", "Raipur"],
                 ["Urumqi", "Colombo", "Kathmandu"],
                 ["Calgary", "Denver", "Guadalajara", "Quito", "Phoenix"],
                 ["Salt Lake City"]),
        "calm": ([], [], ["Munich", "Copenhagen", "Oslo", "Las Vegas",
                          "Berlin"], []),
    }
    for theme, lists in expected.items():
        found = facts["themes"][theme]
        parts = ("in_india", "near", "far", "also_close")
        for part, names in zip(parts, lists):
            assert [row.city.name for row in found[part]] == names, theme
    calgary = facts["themes"]["love"]["far"][0]
    # 3 x (1 - 55.5 / 1100) + 2 x (1 - 279.8 / 1100)
    assert calgary.score == pytest.approx(4.34, abs=0.001)
    assert [(line.planet, line.angle) for line in calgary.lines] == [
        ("Venus", "DSC"), ("Moon", "DSC"),
    ]
    closest = facts["birth_lines"][0]
    assert (closest.planet, closest.angle) == ("Venus", "ASC")
    assert closest.km == pytest.approx(363, abs=1)
    assert facts["book"]["timing"].best.dates == "November 2027 to April 2028"


def test_a_slower_line_takes_a_city_off_the_list(mysuru_facts):
    """No listed city has a slower line within 500 km on its theme's angles."""
    for theme, angles in astro_map.THEME_ANGLES.items():
        found = mysuru_facts["themes"][theme]
        for row in found["in_india"] + found["near"] + found["far"]:
            for planet in astro_map.SLOWER_PLANETS:
                for angle in angles:
                    km = astro_map.km_to_line(
                        mysuru_facts["points"][planet], angle,
                        row.city.latitude, row.city.longitude,
                    )
                    assert km > astro_map.CLOSE, (theme, row.city.name)
        for row in found["left_out"]:
            assert row.blocked_by.km <= astro_map.CLOSE
            assert row.blocked_by.angle in angles


def test_clocks_and_shared_hours(mysuru):
    """Clock gaps and shared office hours."""
    cities = {city.name: city for city in astro_map.all_cities()}
    assert places.clock_gap(cities["Delhi"], mysuru, NOW) == 0
    assert places.clock_gap(cities["London"], mysuru, NOW) == -330
    assert places.clock_gap(cities["Kathmandu"], mysuru, NOW) == 15
    assert places.shared_minutes(0) == 540
    assert places.shared_minutes(-330) == 210
    assert places.shared_minutes(-690) == 0
    assert places.shared_minutes(-1080) == 180  # it meets the next day
    assert places.hours_text(330) == "5 hours 30 minutes"
    assert places.time_of_day(540 + 330) == "2:30 PM"
    assert places.time_of_day(0) == "12:00 AM"


def test_words_for_distances():
    """Distances are rounded to 10 km and named close or within reach."""
    assert places.km_text(3) == "less than 10 km"
    assert places.km_text(1023) == "1,020 km"
    assert places.closeness(503) == "close"  # shown as 500 km
    assert places.closeness(506) == "within reach"


# --- The report ------------------------------------------------------------

def test_many_charts():
    """The standard checks of a book on 40 random charts."""
    for number, chart in enumerate(random_charts(40)):
        check_report(make_report(places.REPORT, chart, number))


def special_charts():
    """Gives births that are unusual for this report."""
    return [
        # No theme has a place in or near India.
        calculate_chart(datetime(1992, 6, 24, 9, 2), 20, 80, tz="Asia/Kolkata"),
        # Far north, where some planets never set. The Moon was one of them.
        calculate_chart(datetime(1987, 9, 15, 12, 0), 65.9, -18.1,
                        tz="Atlantic/Reykjavik"),
        # South of the equator, close to the edge of the map.
        calculate_chart(datetime(1970, 3, 1, 23, 30), -17.7, 178.1,
                        tz="Pacific/Fiji"),
        # More than 120 years old: no dasha runs any more.
        calculate_chart(datetime(1890, 5, 5, 5, 5), 22.5, 88.3,
                        tz="Asia/Kolkata"),
    ]


def test_unusual_births():
    """Births far north, far south, very old, and with nothing near India."""
    for number, chart in enumerate(special_charts()):
        report = make_report(places.REPORT, chart)
        check_words(report)
        assert report.words > 5000
        assert find_section(report, "fits")["table"]["rows"]
        if number < 3:
            check_report(report)
    report = make_report(places.REPORT, special_charts()[0])
    found = find_section(report, "map-answer")
    assert "further away" in found["paragraphs"][0]
    assert "further away" in find_section(report, "fits")["heading"]


def test_map_answer_and_lists_agree(mysuru, mysuru_facts):
    """The clearest place of all lists leads: Calgary, 4.34 points, beats
    every place in or near India."""
    report = make_report(places.REPORT, mysuru)
    answer = find_section(report, "map-answer")
    fits = find_section(report, "fits")
    assert "Calgary, Canada, for love" in answer["paragraphs"][0]
    assert "Calgary, Canada" in fits["found"][0]
    # The raw score is never shown to the reader.
    for item in report.sections:
        for words in section_texts(item):
            assert not re.search(r"\b\d\.\d\d points\b", words), words
    best = mysuru_facts["book"]["timing"].best.dates
    for section_id in ("answer", "when"):
        when = " ".join(find_section(report, section_id)["when"])
        assert best in when, section_id
    # The lists name the strongest months of the coming year instead of
    # repeating the strongest stretch (review: the same dates 17 times).
    assert best not in " ".join(fits["when"])
    assert "twelve months from December 2026" in " ".join(fits["when"])
    # Every city has its line, its distance and its reason.
    for row in fits["table"]["rows"]:
        assert re.search(r" line, (under 10|[\d,]+) km$", row[2]), row
        assert row[3] in places.SHORT_REASONS.values()
    # There is no place for calm in or near India, and the text says so.
    assert "calm" not in [row[1] for row in fits["table"]["rows"]]
    assert "For calm, none of the lines" in " ".join(fits["paragraphs"])


def test_the_two_traditions_are_named(mysuru):
    """The modern Western map and the Vedic dates are named as such."""
    report = make_report(places.REPORT, mysuru)
    assert report.method_label == "Partly a modern Western method"
    assert "Jim Lewis" in report.method_note
    assert "not classical Jyotish" in report.method_note
    assert "another tradition" in find_section(report, "when")["paragraphs"][0]
    texts = " ".join(all_lines(report))
    assert "is not connected with him" in texts
    # The protected spelling with stars is never used.
    assert "*" not in texts and "A*C*G" not in report.method_note


def test_no_frightening_words_and_no_advice_to_move():
    """No fear words and no advice to move anywhere."""
    pattern = re.compile(
        r"\b(avoid|bad line for|conflict|unsafe|emigrat\w+|move to|relocat\w+|"
        r"buy|sell|settle (?:in|down))\b", re.I
    )
    own = ("answer", "abroad", "map-answer", "read-map", "theme-", "places-", "home", "india", "slow",
           "remote", "fits", "method")
    for chart in random_charts(6, seed=5):
        for item in make_report(places.REPORT, chart).sections:
            if not item["id"].startswith(own):
                continue
            for words in section_texts(item):
                match = pattern.search(words)
                if match and "never move to" not in words:
                    raise AssertionError(words)


def test_no_section_goes_to_the_ai():
    """The lines come from the exact birth time and place, so the whole report
    keeps its standard wording and nothing of it is sent to an AI service.
    """
    for chart in random_charts(8, seed=3):
        sections = make_report(places.REPORT, chart).sections
        rewritten = [item["id"] for item in sections if item["rewrite"]]
        assert rewritten == []


# --- The drawings ----------------------------------------------------------

def test_map_uses_the_projection_of_the_website():
    """The report map uses the projection of the website map."""
    shape = {
        "x": 0, "y": 34, "width": places.MAP_WIDTH, "height": places.MAP_HEIGHT,
    }
    for longitude, latitude in ((77.2, 28.6), (-180, 78), (180, -58)):
        ours = places.map_spot(34, longitude, latitude)
        theirs = map_point(shape, longitude, latitude)
        assert ours == pytest.approx(theirs, abs=0.06)


# Where the drawings of this report stand, as against the shared chapters.
OWN_DRAWINGS = ("places-", "home", "india", "slow-", "remote-", "fits")


def word_boxes(scene):
    """Takes a drawing. Gives the room that each text takes."""
    boxes = []
    for shape in scene["shapes"]:
        if shape["shape"] != "words":
            continue
        font = BOLD if shape["bold"] else BODY
        width = stringWidth(shape["words"], font, shape["size"])
        left = shape["x"]
        if shape["side"] == "middle":
            left -= width / 2
        elif shape["side"] == "end":
            left -= width
        top = shape["y"] - shape["size"] * 0.72
        boxes.append((left, top, left + width, shape["y"], shape["words"]))
    return boxes


def test_text_in_drawings_never_overlaps():
    """No two words of a drawing overlap, and none leaves the drawing."""
    load_everything()
    for chart in random_charts(30, seed=8) + special_charts():
        text = places.build_text(places.calculate(chart, NOW))
        own = [text["graphic"]]
        for scene in text["more_graphics"]:
            if scene["after"].startswith(OWN_DRAWINGS):
                own.append(scene)
        assert len(own) == 12
        for scene in own:
            boxes = word_boxes(scene)
            for number, box in enumerate(boxes):
                where = (scene["title"], box[4], chart.local_time)
                assert box[0] >= -1 and box[2] <= scene["width"] + 1, where
                assert box[1] >= 0 and box[3] <= scene["height"], where
                for other in boxes[number + 1:]:
                    is_beside = box[2] <= other[0] or other[2] <= box[0]
                    is_above = box[3] <= other[1] or other[3] <= box[1]
                    assert is_beside or is_above, (where, other[4])


def test_every_map_has_a_legend(mysuru):
    """The colours are named in a legend under each drawing, not in the
    notes, and only with the words of check_drawing_notes."""
    report = make_report(places.REPORT, mysuru)
    check_drawing_notes(report)
    own = [report.graphic]
    for graphic in report.more_graphics:
        # The drawings of the shared chapters are tested with the book.
        if graphic["after"].startswith(OWN_DRAWINGS):
            own.append(graphic)
    assert len(own) == 12
    for graphic in own:
        assert graphic.get("legend"), graphic["title"]
        assert "Red:" not in graphic["note"], graphic["title"]
    labels = [
        entry["label"] for graphic in own for entry in graphic["legend"]
    ]
    assert "Your birth place" in labels


def test_the_planets_in_the_sky_drawing_keep_apart():
    """Each planet stays on its side of the horizon and hardly touches another.

    The planets are drawn 25 points wide. A crowded sky may push two of them
    a little closer, but never more than 3 points into each other.
    """
    for chart in random_charts(300, seed=21):
        # The same angles as places.calculate gives, without the cities.
        points = astro_map.birth_points(chart)
        rounds = {}
        for name in PLANET_NAMES:
            rounds[name] = astro_map.daily_round(
                points[name], chart.latitude, chart.longitude
            )
        placed = []
        for name in sorted(PLANET_NAMES, key=lambda n: rounds[n]):
            angle = rounds[name]
            spot = places.free_spot(160, 148, angle, placed)
            # Up in the sky means higher on the drawing than the horizon.
            assert (abs(angle) < 90) == (spot[1] < 148), (name, angle)
            for other in placed:
                assert math.dist(spot, other) >= 22, (name, chart.local_time)
            placed.append(spot)


# --- Big cities, hubs, the cities asked about ------------------------------

DUBAI, LONDON = "292223", "2643743"
TORONTO_HOME = {
    "latitude": 43.70011, "longitude": -79.4163, "zone": "America/Toronto",
    "label": "Toronto, Canada",
}


def test_only_big_cities_lead_further_away(mysuru, mysuru_facts):
    """Further away a list holds cities of 500,000 people or national
    capitals; a smaller place that beats the last of them is named apart."""
    for theme in places.THEMES:
        found = mysuru_facts["themes"][theme]
        for row in found["far"]:
            assert places.is_big(row.city), row.city.name
        for row in found["also_close"]:
            assert not places.is_big(row.city), row.city.name
            if len(found["far"]) == places.MOST_FAR:
                assert row.score > found["far"][-1].score
    far = find_section(make_report(places.REPORT, mysuru), "fits-far")
    assert (
        "Also close to your lines, but smaller: Darwin, Australia"
        in " ".join(far["paragraphs"])
    )


def test_capitals_are_small_cities_of_our_list():
    """The capitals under 500,000 people are cities of our list."""
    for city_id in places.CAPITALS:
        city = astro_map.city_by_id(city_id)
        assert city is not None, city_id
        assert city.population < places.BIG_CITY, city.name
        assert places.is_big(city) == (
            city.population >= places.SMALLEST_CAPITAL
        )
    darwin = [c for c in astro_map.all_cities() if c.name == "Darwin"][0]
    assert not places.is_big(darwin)


def test_near_ties_are_broken_by_size():
    """A larger city moves up past smaller ones within 0.15 points."""
    def row(name, score, population):
        """Gives a stand-in for a ranked city."""
        return SimpleNamespace(
            score=score, city=SimpleNamespace(name=name, population=population)
        )
    rows = [row("a", 3.0, 100), row("b", 2.9, 5000), row("c", 2.8, 9000),
            row("d", 2.5, 99999)]
    ordered = [item.city.name for item in places.by_size_in_ties(rows)]
    # b is 0.1 below a and larger, so it moves up. c is 0.2 below a, which
    # now stands right before it, so it stays. d is too far behind.
    assert ordered == ["b", "a", "c", "d"]


def test_hubs_table(mysuru, mysuru_facts):
    """The fifteen hubs, their lines and the key point about them."""
    report = make_report(places.REPORT, mysuru)
    hubs = find_section(report, "hubs")
    rows = hubs["table"]["rows"]
    assert len(rows) == 15 == len(mysuru_facts["hubs"])
    names = [row[0].split(",")[0] for row in rows]
    assert names[:3] == ["Dubai", "Abu Dhabi", "Doha"]
    assert {"London", "Singapore", "Toronto", "Sydney"} <= set(names)
    for row in rows:
        assert re.search(r" line, ([\d,]+|under 10) km \(\w+\)$", row[1]) or \
            row[1] == "none within 1,100 km", row
    assert hubs["rewrite"] is False
    # Calgary has the closest helpful line of all hubs here.
    assert places.in_reach_names(mysuru_facts["hubs"])[0] == "Calgary"
    assert places.hubs_point(mysuru_facts) == (
        "Of the hubs you may be weighing, Calgary, Berlin, Vancouver and six "
        "more have a helpful line within reach."
    )
    chapter = [part for part in report.chapters
               if part["title"] == "Your answer"][0]
    assert "hubs" in [item["id"] for item in chapter["sections"]]


def test_the_first_page_sets_apart_a_hub_that_a_slower_line_takes_off():
    """The first page said "Singapore, Vancouver, Melbourne ... have a
    helpful line" and the section on the hubs said of Vancouver "by the
    rule of this report it does not stand on your love list" (56 of 120
    random charts, 30 December 2026). Such a hub is now named apart, with
    the reason, on the first page and in the box of its section."""
    seen = set()
    for chart in random_charts(40, seed=21):
        facts = places.calculate(chart, NOW)
        clear, off = places.reach_groups(facts["hubs"])
        assert clear + off == sorted(
            clear + off, key=places.in_reach_names(facts["hubs"]).index
        ) or off
        assert set(clear + off) == set(places.in_reach_names(facts["hubs"]))
        answer = places.cities_answer(facts)
        box = places.hubs_section(facts)["found"]
        first, _, rest = answer.partition(" within 1,100 km, the closest ")
        for name in off:
            item = [hub for hub in facts["hubs"]
                    if hub["city"].name == name][0]
            assert places.taken_off(item)
            assert "does not stand on your" in places.helpful_sentence(item)
            if clear:
                # Never in the list of those that count without a "but".
                assert name not in first
            assert name in box[1]
        for name in clear:
            item = [hub for hub in facts["hubs"]
                    if hub["city"].name == name][0]
            assert "does not stand on" not in places.helpful_sentence(item)
        if off:
            assert "a slower line runs close to" in answer
            assert len(box) == 2
        else:
            assert "slower line" not in answer
            assert len(box) == 1
        if clear:
            assert clear[0] in first
        point = places.hubs_point(facts)
        assert len(point) <= 120, point
        if clear:
            assert clear[0] in point
        seen.add((bool(clear), bool(off)))
    assert {(True, True), (True, False)} <= seen


def test_cities_asked_about_and_the_town_of_today(mysuru, mysuru_facts):
    """The cities asked about get cards; clocks follow the town of today."""
    answers = {
        "cities": [DUBAI, LONDON, "999999999", DUBAI],
        "lives_in": TORONTO_HOME,
    }
    facts = places.calculate(mysuru, NOW, {"answers": answers})
    # Unknown ids and repeats are left out.
    assert [item["city"].name for item in facts["asked"]] == [
        "Dubai", "London",
    ]
    # The clocks follow Toronto now, the lines still the birth minute.
    london = facts["asked"][1]
    assert london["clock"] == 300
    assert mysuru_facts["profiles"][0]["clock"] != facts["profiles"][0][
        "clock"
    ]
    assert facts["points"] == mysuru_facts["points"]
    assert facts["themes"]["love"]["far"] == mysuru_facts["themes"]["love"][
        "far"
    ]
    text = places.build_text(facts)
    sections = {item["id"]: item for item in text["sections"]}
    asked = sections["asked"]
    assert len(asked["cards"]) == 2
    assert "where you live now" in " ".join(asked["paragraphs"])
    assert "where you live now" in asked["cards"][1]["paragraphs"][0]
    titles = [scene["title"] for scene in text["more_graphics"]]
    assert "The way from the place where you live now" in titles
    assert any(
        point.startswith("Of the cities you asked about")
        for point in text["key_points"]
    ) or any(
        point.startswith("Your cities with a helpful line")
        for point in text["key_points"]
    )
    # Without answers there is no such section.
    plain = places.build_text(mysuru_facts)
    assert "asked" not in [item["id"] for item in plain["sections"]]


def test_the_ai_never_sees_the_answers(mysuru):
    """Nothing of the report goes to an AI service, with or without the
    cities and the town, and the report asks for both questions."""
    assert places.REPORT.asks == ("cities", "lives_in")
    answers = {"cities": [DUBAI, LONDON], "lives_in": TORONTO_HOME}
    facts = places.calculate(mysuru, NOW, {"answers": answers})
    for item in places.build_text(facts)["sections"]:
        assert item["rewrite"] is False, item["id"]
    report = create_report(
        places.REPORT, mysuru, NOW, SampleWriter(), None, answers
    )
    assert find_section(report, "asked")["cards"]


# --- Life abroad -----------------------------------------------------------

def own_abroad_count(chart, now):
    """Counts the five signs of life abroad without the code of the report:
    whole-sign houses, the usual full aspects, and Rahu and Ketu that rule
    no sign and cast no aspect here."""
    first = chart.lagna.point.sign_index

    def lord(house):
        """Gives the lord of a house."""
        return SIGN_LORDS[(first + house - 1) % 12]

    def house_of(planet):
        """Gives the house a planet sits in."""
        return chart.planets[planet].house

    def sign_of(planet):
        """Gives the sign a planet sits in."""
        return chart.planets[planet].point.sign_index

    seventh = {"Mars": (4, 7, 8), "Jupiter": (5, 7, 9), "Saturn": (3, 7, 10)}

    def linked(planet, house):
        """True if a dasha lord is linked with a house."""
        if planet == lord(house) or house_of(planet) == house:
            return True
        if sign_of(planet) == sign_of(lord(house)):
            return True
        if planet in ("Rahu", "Ketu"):
            return False
        reach = (house - house_of(planet)) % 12 + 1
        return reach in seventh.get(planet, (7,))

    count = int(house_of(lord(12)) in (1, 9, 12))
    count += house_of(lord(9)) in (1, 9, 12)
    count += house_of(lord(1)) in (9, 12)
    rahu_sign = house_of("Rahu") in (9, 12) or sign_of("Rahu") in (
        sign_of(lord(9)), sign_of(lord(12)),
    )
    count += rahu_sign

    def counts(period):
        """True if a dasha lord adds the dasha sign: linked, and not Rahu
        when the Rahu sign holds already."""
        if period.lord == "Rahu" and rahu_sign:
            return False
        return linked(period.lord, 9) or linked(period.lord, 12)

    running = chart.dasha.at(now)
    if running:
        maha, antar = running
        soon = now + timedelta(days=182)
        every = [part for big in chart.dasha.mahadashas
                 for part in big.antardashas]
        place = every.index(antar)
        after = every[place + 1] if place + 1 < len(every) else None
        lasting = [period for period in running if period.end >= soon]
        count += any(counts(period) for period in lasting) or bool(
            after and after.start < soon and counts(after)
        )
    return count


def test_life_abroad_golden(mysuru, mysuru_facts):
    """The five signs of life abroad for the made-up person of Mysuru."""
    abroad = mysuru_facts["abroad"]
    assert abroad["count"] == 3
    signs = abroad["signs"]
    assert signs["twelfth"] == "Your 12th lord, the Sun, sits in your 12th house"
    assert signs["ninth"] == "Your 9th lord, Venus, sits in your 1st house"
    assert signs["lagna"] == signs["rahu"] == ""
    assert signs["dasha"] == (
        "Mercury, lord of your mahadasha until 27 April 2036, sits with "
        "Venus, the lord of your 9th house"
    )
    section = find_section(make_report(places.REPORT, mysuru), "abroad")
    assert section["paragraphs"][1].startswith(
        "Three of these five signs are present in your chart."
    )
    assert "11.10 and 11.13" in " ".join(section["paragraphs"])
    assert section["rewrite"] is False


def test_the_question_of_the_title_is_answered_first(mysuru, mysuru_facts):
    """The first box, key point and section say how many signs there are;
    then come the signs, the periods and the cities."""
    report = make_report(places.REPORT, mysuru)
    assert report.highlight["big"] == "Three of the five signs"
    assert report.key_points[0] == (
        "Three of the five signs for a life abroad are present in your chart."
    )
    order = [item["id"] for item in report.sections]
    assert order[:4] == ["answer", "abroad", "abroad-periods", "hubs"]
    first = find_section(report, "answer")
    assert first["heading"] == "Will you settle abroad?"
    assert first["paragraphs"][0].startswith("Three of the five signs")
    titles = [part["title"] for part in report.chapters]
    assert places.TRAVEL_DATES in titles


def test_periods_for_life_abroad():
    """Each period of the next five years stands in the list exactly when one
    of its two lords is linked with house 9 or 12."""
    none = both = 0
    for chart in random_charts(60, seed=43):
        limit = NOW + timedelta(days=5 * 365.25)
        expected = []
        for maha in chart.dasha.mahadashas:
            for antar in maha.antardashas:
                if antar.end <= NOW or antar.start >= limit:
                    continue
                links = [
                    any(places.is_linked(chart, lord, house)
                        for house in (9, 12))
                    for lord in (maha.lord, antar.lord)
                ]
                if any(links):
                    expected.append((maha.lord, antar.lord, all(links)))
        rows = places.abroad_periods(chart, NOW)
        assert [(row["maha"], row["antar"], row["both"])
                for row in rows] == expected
        none += not rows
        both += any(row["both"] for row in rows)
        text = places.build_text(places.calculate(chart, NOW))
        part = find_section_in(text, "abroad-periods")
        if rows:
            assert len(part["table"]["rows"]) == len(rows)
        else:
            assert part["table"] is None
            assert "no bar to a move" in " ".join(part["paragraphs"])
    assert both >= 5


def test_life_abroad_agrees_with_a_count_of_our_own():
    """The count agrees with one written apart from the report code."""
    for chart in random_charts(60, seed=41):
        facts = places.abroad_facts(chart, NOW)
        assert facts["count"] == own_abroad_count(chart, NOW), chart.local_time


def test_rahu_is_linked_by_place_only():
    """Rahu in the 3rd house would see the 9th by a 7th aspect, but it casts
    no aspect here. Jupiter in the 3rd does see the 9th."""
    checked = 0
    for chart in random_charts(300, seed=7):
        ninth_lord = places.lord_of_house(chart, 9)
        rahu = chart.planets["Rahu"]
        lord_sign = chart.planets[ninth_lord].point.sign_index
        if rahu.house == 3 and rahu.point.sign_index != lord_sign:
            assert places.is_linked(chart, "Rahu", 9) == ""
            checked += 1
        jupiter = chart.planets["Jupiter"]
        if jupiter.house == 3 and ninth_lord != "Jupiter" and \
                jupiter.point.sign_index != lord_sign:
            assert places.is_linked(chart, "Jupiter", 9) == (
                "aspects your 9th house"
            )
    assert checked >= 5


# Rohan (a reviewer's made-up buyer): 14 March 1998, 08:20, Ahmedabad. He asks
# about Toronto, Dubai and Singapore and lives in Ahmedabad.
TORONTO, SINGAPORE = "6167865", "1880252"
AHMEDABAD_HOME = {
    "latitude": 23.0225, "longitude": 72.5714, "zone": "Asia/Kolkata",
    "label": "Ahmedabad, Gujarat, India",
}


@pytest.fixture(scope="module")
def rohan():
    """Rohan's chart."""
    return calculate_chart(
        datetime(1998, 3, 14, 8, 20), 23.0225, 72.5714, tz="Asia/Kolkata"
    )


@pytest.fixture(scope="module")
def rohan_text(rohan):
    """Rohan's report text, with his three cities and his town of today."""
    answers = {
        "cities": [TORONTO, DUBAI, SINGAPORE], "lives_in": AHMEDABAD_HOME,
    }
    facts = places.calculate(rohan, NOW, {"answers": answers})
    return facts, places.build_text(facts)


def test_a_dasha_that_ends_soon_does_not_count_alone(rohan, rohan_text):
    """Golden test, as of 8 December 2026: Rohan's Ketu antardasha (Ketu in
    the 12th) ends on 13 December 2026 and the next one, Venus, has no link,
    so the dasha sign is not counted and the count is 3, not 4. The windows
    chapter says the same about Ketu as this chapter."""
    facts, text = rohan_text
    abroad = facts["abroad"]
    assert abroad["count"] == 3
    assert abroad["signs"]["dasha"] == ""
    assert abroad["notes"] == [
        "Ketu, lord of your antardasha until 13 December 2026, sits in your "
        "12th house; the next one, Venus, has no such link, so this sign is "
        "not counted."
    ]
    sections = {item["id"]: item for item in text["sections"]}
    assert sections["abroad"]["paragraphs"][1].startswith(
        "Three of these five signs are present in your chart."
    )
    when = sections["when"]["facts"]
    assert "Ketu, antardasha lord until 13 December 2026, sits in your 12th " \
        "house" in when
    assert not any("Ketu" in line and "no direct link" in line
                   for line in when)
    # A month later the Venus antardasha runs, and it adds nothing either.
    later = places.abroad_facts(rohan, NOW + timedelta(days=30))
    assert later["count"] == 3 and later["notes"] == []


def test_rahu_is_counted_once():
    """A chart with Rahu in the 9th house during a Rahu antardasha: Rahu
    counts as the Rahu sign, and a note says that it also runs the
    antardasha, without a second point."""
    chart = random_charts(3, seed=7)[0]
    assert chart.planets["Rahu"].house == 9
    assert chart.dasha.at(NOW)[1].lord == "Rahu"
    facts = places.abroad_facts(chart, NOW)
    assert facts["signs"]["rahu"]
    assert facts["signs"]["dasha"] == ""
    assert facts["count"] == 1
    assert facts["notes"] == [
        "Rahu also runs your antardasha now; it is counted once, as the Rahu "
        "sign above."
    ]
    found = find_section(make_report(places.REPORT, chart), "abroad")["found"]
    assert sum("sits in your 9th house" in line for line in found) == 1


def test_cities_asked_about_answer_the_question(rohan_text):
    """Each asked city has a full card; one line per theme says which of the
    three has a line of that theme; the hubs and the closer look do not
    repeat them."""
    facts, text = rohan_text
    sections = {item["id"]: item for item in text["sections"]}
    asked = sections["asked"]
    body = " ".join(asked["paragraphs"])
    assert (
        "For work, Singapore is the only one of your three with a work line: "
        "your Venus peak line at 960 km, in reach but not close." in body
    )
    assert "Dubai also has your Sun rising line at 420 km" in body
    assert "better or worse" in body
    toronto = asked["cards"][0]
    words = " ".join(toronto["paragraphs"])
    assert "Toronto is 12,070 km from the place where you live now; the " \
        "shortest way there sets off to the north." in words
    assert "does not overlap" in words
    dubai = " ".join(asked["cards"][1]["paragraphs"])
    assert "shares 7 hours 30 minutes" in dubai
    lines = asked["cards"][1]["lists"][0]["items"]
    assert any(line.endswith("(counts for love)") for line in lines)
    # The hubs point to the cards and do not repeat them.
    hubs = " ".join(sections["hubs"]["paragraphs"])
    assert "Dubai: you asked about it" in hubs
    assert "Dubai: your Moon setting line" not in hubs
    closer = [card["title"] for card in sections["fits-closer"]["cards"]]
    assert "Dubai, United Arab Emirates" not in closer
    assert text["key_points"][1] == (
        "Your cities with a helpful line: Toronto for calm (440 km), Dubai "
        "for love (490 km) and Singapore for work (960 km)."
    )


def test_hub_lines_name_slower_lines_and_the_list_rule(rohan_text):
    """One hub per paragraph; a slower line within 500 km is named also
    when no helpful line is in reach, and a slower line on the angle of the
    theme says that it takes the city off that list."""
    facts, text = rohan_text
    calgary = [item for item in facts["hubs"]
               if item["city"].name == "Calgary"][0]
    assert places.helpful_sentence(calgary).endswith(
        "Your Mars setting line runs 10 km away, read as drive and a fast "
        "pace with partners and other people."
    )
    item = dict(calgary)
    item["helpful"] = astro_map.LineNear("Venus", "IC", 300)
    item["theme"] = "calm"
    item["blocked"] = {"calm": astro_map.LineNear("Mars", "IC", 40)}
    assert places.helpful_sentence(item).endswith(
        "Your Mars root line runs 40 km away too, so by the rule of this "
        "report it does not stand on your calm list."
    )
    hubs = find_section_in(text, "hubs")["paragraphs"]
    assert len(hubs) == 15 + 2
    # Every row of a table names the country.
    for row in find_section_in(text, "hubs")["table"]["rows"]:
        assert "," in row[0] or row[0] == "Singapore", row[0]


def test_travel_only_foundations_and_fewer_repeated_dates(rohan_text):
    """The lagna and Moon sections speak about settling in a new place, the
    strongest stretch is not repeated in every box, and the red point of the
    map of India is named."""
    facts, text = rohan_text
    lagna = find_section_in(text, "lagna")["paragraphs"]
    assert lagna[0].startswith("Pisces is one of the water signs.")
    moon = " ".join(find_section_in(text, "moon")["paragraphs"])
    assert "In a group of friends" not in moon
    assert "missing home" in moon
    best = facts["book"]["timing"].best.dates
    boxes = [line for item in text["sections"] for line in item["when"]
             if best in line]
    assert len(boxes) <= 6, boxes
    assert not any("place where you were born" in line for line in boxes)
    india = [scene for scene in text["more_graphics"]
             if scene["after"] == "india"][0]
    labels = [row["label"] for row in india["legend"]]
    assert "Your birth place, Ahmedabad" in labels


def test_strongest_stretch_only_where_it_belongs():
    """Over 30 random charts the strongest stretch stands in the answer, the
    cities asked about, the windows chapter with the check by seven methods,
    and one key point, nowhere else
    (review: the same dates 17 times). The key points stay 4 to 6 lines and
    never say the stretch twice."""
    allowed = {"answer", "asked", "when", "when-support"}
    for chart in random_charts(30, seed=31):
        answers = {"answers": {"cities": [DUBAI]}}
        facts = places.calculate(chart, NOW, answers)
        text = places.build_text(facts)
        best = facts["book"]["timing"].best.dates
        for item in text["sections"]:
            lines = item["when"] + item["found"] + item["paragraphs"]
            if any(best in line for line in lines):
                assert item["id"] in allowed, (item["id"], chart.local_time)
        points = text["key_points"]
        assert 4 <= len(points) <= 6, points
        assert sum(best in point for point in points) == 1, points
        assert not any(
            point.startswith("Your strongest stretch is") for point in points
        ), points


def test_open_stretch_is_one_key_point(rohan_text):
    """Rohan's strongest stretch is open on the day of the report: one key
    point says the dates and that it is open now."""
    facts, text = rohan_text
    assert text["key_points"][5] == (
        "Strongest stretch for travel, from the Vedic part: December 2026 to "
        "May 2027, from age 28; it is open now."
    )
    assert len(text["key_points"]) == 6


def test_world_map_fits_under_the_key_points(rohan):
    """The legend of the world map has one row for each theme, so the map
    stays short enough to share the page with the key points (review: that
    page stood two-thirds empty). Checked on 30 random charts in the
    drawing, and in the PDF for Rohan."""
    for chart in random_charts(30, seed=23):
        facts = places.calculate(chart, NOW)
        rows = places.theme_legend_rows(facts["profiles"])
        assert len(rows) <= 3, rows
        numbers = sorted(
            number for _, entries in rows for number, _ in entries
        )
        # Every city has its number in the legend; one with two themes
        # stands in two rows.
        assert set(numbers) == set(range(1, len(facts["profiles"]) + 1))
        graphic = places.build_text(facts)["graphic"]
        assert graphic["height"] <= 368, chart.local_time
    answers = {
        "cities": [TORONTO, DUBAI, SINGAPORE], "lives_in": AHMEDABAD_HOME,
    }
    report = create_report(
        places.REPORT, rohan, NOW, SampleWriter(), None, answers
    )
    data = report_pdf([report], rohan, "", NOW.date())
    pages = [page.extract_text() for page in PdfReader(BytesIO(data)).pages]
    # Also with three cities of the buyer's own, when the key points are long.
    assert "Key points" in pages[1]
    assert "Your lines around the world" in pages[1]


def city_cell(cell):
    """Takes a table cell such as "Muscat, Oman, 350 km". Gives the city
    part without the distance."""
    return re.sub(r", (under )?[\d,]+ km$", "", cell)


def has_country(name):
    """True if a city name of a table names its country. Hong Kong and
    Singapore are their own country in our list."""
    return "," in name or name in ("Hong Kong", "Singapore")


def test_tables_name_the_country():
    """Every city in the tables of the slower lines, the clocks, the
    distances, the hubs and the cities left off names its country (review:
    "Abu Dhabi" and "Las Palmas de Gran Canaria" stood without one)."""
    for chart in random_charts(30, seed=43):
        text = places.build_text(places.calculate(chart, NOW))
        sections = {item["id"]: item for item in text["sections"]}
        for key in ("slow-saturn", "slow-mars", "slow-rahu"):
            for row in sections[key]["table"]["rows"]:
                assert has_country(city_cell(row[2])), row[2]
        for key in ("remote-clock", "remote-travel", "hubs", "slow-out",
                    "fits", "fits-far"):
            table = sections[key].get("table")
            for row in (table or {}).get("rows", []):
                assert has_country(row[0]), (key, row[0])


def find_section_in(text, section_id):
    """Takes the text of build_text. Gives one section by its id."""
    return [item for item in text["sections"] if item["id"] == section_id][0]


# --- The atlas, the chapters and the drawings ------------------------------

def test_atlas_of_all_cities(mysuru, mysuru_facts):
    """All 254 cities stand in their own chapter."""
    atlas = mysuru_facts["atlas"]
    assert len(atlas["rows"]) == 254
    assert atlas["reached"] == 170
    report = make_report(places.REPORT, mysuru)
    titles = [part["title"] for part in report.chapters]
    assert "All 254 cities" in titles
    assert FITS in titles
    texts = " ".join(all_lines(report))
    assert f'the chapter "{FITS}"' in texts


def test_maps_name_planets_and_cities(mysuru):
    """The main map names the planet of each line, and each number on it
    has the name of its city beside it."""
    text = places.build_text(places.calculate(mysuru, NOW))
    words = [box[4] for box in word_boxes(text["graphic"])]
    for planet in ("Sun", "Moon", "Venus", "Jupiter"):
        assert planet in words, planet
    for name in ("Tashkent", "Chennai", "Fukuoka", "Calgary", "Munich"):
        assert name in words, name
    india = [scene for scene in text["more_graphics"]
             if scene["after"] == "india"][0]
    india_words = [box[4] for box in word_boxes(india)]
    assert "Venus" in india_words and "rising" in india_words


def test_checks_on_random_charts():
    """Every check of the book on 20 random charts."""
    for number, chart in enumerate(random_charts(20, seed=19)):
        report = make_report(places.REPORT, chart, number)
        check_report(report)
        check_banned_phrases(report)
        check_drawing_notes(report)
        check_on_topic(report, places.TOPIC.keeps)
        check_no_age_for_ai(report)
        assert report.words >= 5000


def test_the_clearest_place_leads_its_own_list():
    """A report called Seoul the clearest place, 90 km from the line, while
    its own list and the key points began with Harbin, 50 km from the same
    line (30 December 2026)."""
    for chart in random_charts(25, seed=5):
        facts = places.calculate(chart, NOW)
        theme, best = places.clearest_place(facts)
        found = facts["themes"][theme]
        firsts = [
            places.first_big(found[group])
            for group in ("in_india", "near", "far")
        ]
        assert best in firsts
        for other in places.THEMES:
            for group in ("in_india", "near", "far"):
                first = places.first_big(facts["themes"][other][group])
                if first and places.is_big(first.city):
                    assert first.score <= best.score + 0.0001
