"""Paid report: will I settle abroad?

It answers that question first: the five signs for life abroad in the birth
chart, and the dasha periods of the next five years that are linked with
distant places. Then come the cities on the world map for work, love and calm,
and the dates for journeys.

Two traditions stand side by side in it, and the text always says which one is
speaking.

1. The map is a modern Western method, known since the 1970s as
   astrocartography. vama/astro_map.py calculates the lines of the planets and
   the distance from each city to them. It has no dates.
2. The signs for life abroad and the dates are Vedic: the lords of the houses,
   and the dashas and transits for journeys and a change of place, as in all
   our reports (vama/topic_timing.py).

The lists: a city earns points for each helpful line within 1,100 km, and it is
left out if a line of Saturn, Mars, Rahu or Ketu on the same angle runs within
500 km. There is one list for India, one for places near India and one for
places further away.

No text with the name of a city is ever sent to an AI service.
"""

import math
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from ..astro_map import (
    CLOSE, HOME_COUNTRY, REACH, THEME_LINES, City, GroundPoint, LineNear,
    RankedCity, all_cities, birth_points, city_by_id, daily_round, direction,
    helpful_lines, is_near_india, km_between, km_to_line, line_longitude,
    line_path, lines_near, pick_cities, rank_cities, score_city,
    slower_lines, theme_of_line,
)
from ..brand import SITE_NAME
from ..chart import Chart
from ..chart_rules import aspects_house, lord_of_house, sign_of_planet
from ..constants import PLANET_NAMES, SIGNS
from ..dasha import Period
from ..drawing import Scene, point_at
from ..planet_rules import join_words
from ..spouse_timing import NODES, ordinal
from ..topic_timing import topic_timing
from .base import (
    MAIN_PRICE, ReportType, card, chapter, pick_focus, section,
    start_with_the, with_the,
)
from .book import (
    FITS, NO_POINTS, capital, date_line, shared_chapters, sign_name,
)
from .book_facts import book_facts, day_text
from .remedies import remedies_chapter
from .scenes import bars_scene
from .support import Again
from .timing_words import (
    HOW_NAMED, age_text, edge_line, full_name, low_support_line,
    maha_change_points, months_text, next_year_line, strongest_is_soon,
    window_roles,
)
from .topics.places import (
    ABROAD_MISSING, ABROAD_READINGS, ABROAD_SHORT, ABROAD_SIGNS, ANGLE_NAMES,
    ANGLE_WORDS,
    BIG_CITY, CAPITALS, HOUSE_HELPS, HUBS, LINE_TEXTS, PLANET_STEPS,
    PLANET_WORDS, SETTLE_HELPS, SETTLE_LAGNA, SETTLE_MOON, SHORT_REASONS,
    SLOW_PACE, SMALLEST_CAPITAL, TOPIC, TRAVEL_AREAS, VISITS,
)

THEMES = ("career", "love", "calm")
THEME_NAMES = {"career": "work", "love": "love", "calm": "calm"}

MOST_IN_INDIA = 3
MOST_NEAR = 3
MOST_FAR = 5
MOST_PROFILES = 6
MOST_LEFT_OUT = 6
MOST_ALSO = 4  # small places in the "Also close" line of a theme
# Points within which two cities count as a near tie, broken by size. 0.15
# points are about 55 km on a line with full points of 3.
NEAR_TIE = 0.15
TOO_FAR = 3000  # km; a line this far away is not worth naming
CLOCK_MINUTES = 10  # how far the birth time is moved in the test
# A dasha period that ends within this many days does not count on its own
# for life abroad; the next antardasha is read with it (dasha_sign).
SOON_DAYS = 182
# How far ahead the periods linked with distant places are listed.
PERIOD_YEARS = 5
MOST_POINTS = 6  # key points on the first page
# The name of the chapter with the windows, in this report.
TRAVEL_DATES = "Travel: your dates"
DAY_START, DAY_END = 9, 18  # an ordinary working day, in hours

# The part of the world on the map, as in vama_web/scenes.py.
MAP_NORTH, MAP_SOUTH = 78, -58
MAP_WIDTH = 320
# Distances are true at 45 degrees north and south. This projection keeps
# Europe and India in good shape.
MAP_HEIGHT = 171
ICON_STRIP = 34  # the room for planets above or below the map
# The names of the planets stand beyond their icons, in up to two rows.
NAME_ROWS = 2
NAME_STEP = 14
NAME_ROOM = NAME_ROWS * NAME_STEP + 2
WIDTH_FACTOR = 0.68  # see text_width
# The legend of the world map: one row for each theme. The theme word stands
# on the left, the numbered cities start at LEGEND_INDENT.
LEGEND_STEP = 21
LEGEND_INDENT = 58
LEGEND_SIZE = 13  # SMALLEST_TEXT of vama/drawing.py

# The map of India and its neighbours. Coastlines only, without any borders.
# The points come from land.json (Natural Earth, public domain).
ASIA_WEST, ASIA_EAST = 64, 100
ASIA_SOUTH, ASIA_NORTH = 4, 38
ASIA_SCALE_X = 300 / (ASIA_EAST - ASIA_WEST)
ASIA_SCALE_Y = ASIA_SCALE_X * 1.07  # true at 21 degrees north
ASIA_LAND = (
    (
        (100, 38), (100, 12.9), (99.2, 9.2), (99.9, 9.2), (100, 8.9),
        (100, 6.6), (98.5, 8.4), (98.3, 7.8), (98.8, 11.4), (97.2, 16.9),
        (95.4, 15.7), (94.2, 16), (94.3, 18.2), (93.7, 19.7), (92.4, 20.7),
        (91.4, 22.8), (90.5, 22.8), (90.3, 21.8), (89, 22.1), (88.9, 21.7),
        (87, 21.5), (87, 20.7), (86.5, 20.2), (85.1, 19.5), (82.2, 17),
        (82.2, 16.6), (80.3, 15.9), (79.9, 10.4), (79.3, 10.3), (78.9, 9.5),
        (79.2, 9.2), (78.3, 8.9), (77.5, 8), (76.6, 8.9), (73.5, 16),
        (72.6, 21.4), (70.5, 20.9), (69.2, 22.1), (69.6, 22.5), (69.3, 22.8),
        (67.4, 23.9), (66.4, 25.4), (64, 25.3), (64, 38),
    ),
    ((96.4, 4), (95.4, 5), (95.3, 5.5), (97.5, 5.2), (98.7, 4)),
    (
        (81.2, 6.2), (80.3, 6), (79.9, 6.8), (79.7, 8.2), (80.1, 9.8),
        (80.8, 9.3), (81.8, 7.5), (81.6, 6.5),
    ),
)
# A line label on the map of India: the planet's name over the line's word.
LABEL_WIDTH = 58
# The red birth point is named after the city of our list within this many
# km of it.
BIRTH_NAME_KM = 50
# Four names help the reader to find the way. The side says where they stand.
ASIA_NAMES = {
    "Delhi": "start", "Mumbai": "end", "Kolkata": "end", "Chennai": "start",
}

# Small counts in a key point: "Dubai, London and two more".
COUNT_NAMES = {
    1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six",
    7: "seven", 8: "eight", 9: "nine", 10: "ten", 11: "eleven", 12: "twelve",
}
# Short forms for the city names of our list that are longer than 30
# letters, for the tables. Each keeps a country or an island.
TABLE_NAMES = {
    "Abu Dhabi, United Arab Emirates": "Abu Dhabi, UAE",
    "Santo Domingo, Dominican Republic": "Santo Domingo, Dominican Rep.",
    "Port of Spain, Trinidad and Tobago": "Port of Spain, Trinidad",
    "Las Palmas de Gran Canaria, Spain": "Las Palmas, Spain",
}
# The elements of the signs, in their usual order from Aries.
ELEMENTS = ("fire", "earth", "air", "water")
# The count of the signs for life abroad, at the start of a sentence.
SIGN_COUNTS = {2: "Two", 3: "Three", 4: "Four"}
# The same count where the five signs were not named yet, from none to five.
OF_FIVE_SIGNS = (
    "Not one of the five signs", "One of the five signs",
    "Two of the five signs", "Three of the five signs",
    "Four of the five signs", "All five signs",
)

COMPASS_WORDS = (
    "north", "north-east", "east", "south-east", "south", "south-west", "west",
    "north-west",
)


# --- Facts -----------------------------------------------------------------

def closest_cities(
    point: GroundPoint, angle: str, cities: list[City]
) -> list[tuple[City, float]]:
    """Takes a line and cities. Gives them with their distance in km.

    The closest one comes first.
    """
    found = []
    for city in cities:
        km = km_to_line(point, angle, city.latitude, city.longitude)
        found.append((city, km))
    found.sort(key=lambda item: item[1])
    return found


def indian_cities() -> list[City]:
    """Gives the Indian cities of our list."""
    cities = []
    for city in all_cities():
        if city.country == HOME_COUNTRY:
            cities.append(city)
    return cities


def theme_line_facts(
    points: dict[str, GroundPoint], planet: str, angle: str
) -> dict:
    """Takes one helpful line. Gives the cities it passes."""
    everywhere = closest_cities(points[planet], angle, list(all_cities()))
    in_reach = 0
    for _, km in everywhere:
        if km <= REACH:
            in_reach += 1
    return {
        "planet": planet, "angle": angle, "in_reach": in_reach,
        "closest": everywhere[:3],
        "india": closest_cities(points[planet], angle, indian_cities())[0],
    }


def closest_pair(points: dict[str, GroundPoint], theme: str) -> dict:
    """Takes a theme. Gives the two lines that run closest to each other.

    They are compared on 20 degrees north, the latitude of central India.
    """
    places = []
    for planet, angle in THEME_LINES[theme]:
        longitude = line_longitude(points[planet], angle, 20)
        places.append((planet, angle, longitude))
    best = None
    for number, first in enumerate(places):
        for second in places[number + 1:]:
            km = km_between(20, first[2], 20, second[2])
            if best is None or km < best["km"]:
                best = {"first": first[:2], "second": second[:2], "km": km}
    return best


def is_big(city: City) -> bool:
    """True for a city of BIG_CITY people or more, or a national capital of
    SMALLEST_CAPITAL or more. Only such a city leads a list or stands in the
    key points.
    """
    if city.population >= BIG_CITY:
        return True
    return city.id in CAPITALS and city.population >= SMALLEST_CAPITAL


def by_size_in_ties(rows: list[RankedCity]) -> list[RankedCity]:
    """Takes ranked cities, the most points first. Gives them with near ties
    broken by size: a larger city moves up past smaller ones whose points
    are within NEAR_TIE of its own.
    """
    ordered = []
    for row in rows:
        place = len(ordered)
        while place > 0:
            before = ordered[place - 1]
            if before.score - row.score > NEAR_TIE:
                break
            if before.city.population >= row.city.population:
                break
            place -= 1
        ordered.insert(place, row)
    return ordered


def first_big(rows: list[RankedCity]) -> RankedCity | None:
    """Takes a list of a theme. Gives its first big city, or else its first
    city, or None for an empty list.
    """
    for row in rows:
        if is_big(row.city):
            return row
    if rows:
        return rows[0]
    return None


def theme_facts(points: dict[str, GroundPoint], theme: str) -> dict:
    """Takes a theme. Gives its lines and its lists of cities.

    Near ties are broken by size. The list further away holds big cities
    only; small places that would have stood on it go to "also_close".
    """
    ranked = by_size_in_ties(rank_cities(points, theme))
    in_india = []
    near = []
    far = []
    small = []
    left_out = []
    for row in ranked:
        if row.blocked_by:
            left_out.append(row)
        if row.city.country == HOME_COUNTRY:
            in_india.append(row)
        elif is_near_india(row.city):
            near.append(row)
        elif is_big(row.city):
            far.append(row)
        else:
            small.append(row)

    lines = []
    for planet, angle in THEME_LINES[theme]:
        lines.append(theme_line_facts(points, planet, angle))
    far_list = pick_cities(far, MOST_FAR)
    also = []
    for row in pick_cities(small, MOST_ALSO):
        if len(far_list) < MOST_FAR or row.score > far_list[-1].score:
            also.append(row)
    return {
        "lines": lines,
        "in_reach": len(ranked),
        "pair": closest_pair(points, theme),
        "in_india": pick_cities(in_india, MOST_IN_INDIA, MOST_IN_INDIA),
        "near": pick_cities(near, MOST_NEAR),
        "far": far_list,
        "also_close": also,
        # The place of each city in the whole ranking, near ties broken.
        "order": {row.city.id: number for number, row in enumerate(ranked)},
        # True if a line reaches India or its neighbours at all, even if a
        # slower planet takes those cities off the list.
        "reaches_home": bool(in_india or near),
        "left_out": left_out,
        "closest_indian": min(lines, key=lambda line: line["india"][1]),
    }


def clock_gap(
    city: City, chart: Chart, now: datetime, zone=None
) -> int:
    """Takes a city. Gives how many minutes its clock is ahead.

    It is compared with the clock of zone (where the buyer lives now), or
    else with the one at the birth place, on the day of the report.
    """
    there = now.astimezone(ZoneInfo(city.zone)).utcoffset()
    here = now.astimezone(zone or chart.local_time.tzinfo).utcoffset()
    return round((there - here) / timedelta(minutes=1))


def shared_minutes(gap: int) -> int:
    """Takes a clock gap in minutes. Gives how long two working days overlap.

    Both days go from 9 AM to 6 PM on the clock of their own place.
    """
    length = (DAY_END - DAY_START) * 60
    # A day can also meet the next or the last day of the other place.
    apart = min(gap % 1440, 1440 - gap % 1440)
    return max(length - apart, 0)


def base_place(chart: Chart, lives_in: dict | None) -> dict:
    """Takes the chart and the optional answer "where you live now". Gives
    the place from which distances and clocks are measured.

    The lines always come from the birth place. Only the distances, the
    directions and the clocks follow the town where the buyer lives now.
    """
    if lives_in:
        return {
            "latitude": lives_in["latitude"],
            "longitude": lives_in["longitude"],
            "zone": ZoneInfo(lives_in["zone"]),
            "label": lives_in.get("label", ""),
            "own": True,
            "words": "the place where you live now",
            "at": "where you live now",
        }
    return {
        "latitude": chart.latitude, "longitude": chart.longitude,
        "zone": chart.local_time.tzinfo, "label": "", "own": False,
        "words": "your birth place", "at": "at your birth place",
    }


def place_facts(
    chart: Chart, now: datetime, points: dict[str, GroundPoint], city: City,
    base: dict | None = None,
) -> dict:
    """Takes a city. Gives its distance, direction, clock and lines.

    Distance, direction and clock are measured from base (base_place), or
    from the birth place.
    """
    base = base or base_place(chart, None)
    gap = clock_gap(city, chart, now, base["zone"])
    here = (base["latitude"], base["longitude"])
    there = (city.latitude, city.longitude)
    return {
        "city": city,
        "km": km_between(*here, *there),
        "degrees": direction(*here, *there),
        "clock": gap,
        "shared": shared_minutes(gap),
        "lines": lines_near(points, *there),
        "at": base["at"],
    }


def home_rows(theme: dict) -> list[RankedCity]:
    """Takes a theme. Gives its cities in and near India, the best first,
    in the order of the whole ranking, so that near ties are broken by size
    just as in the lists themselves.
    """
    rows = theme["in_india"] + theme["near"]
    order = theme.get("order", {})
    rows.sort(
        key=lambda row: (order.get(row.city.id, len(order)), -row.score)
    )
    return rows


def far_rows(theme: dict) -> list[RankedCity]:
    """Takes a theme. Gives its cities further away, the best first."""
    return theme["far"]


def has_home_rows(facts: dict) -> bool:
    """True if at least one theme has a city in or near India."""
    for theme in THEMES:
        if home_rows(facts["themes"][theme]):
            return True
    return False


def choose_profiles(themes: dict) -> list[dict]:
    """Takes the themes. Gives up to six cities for a closer look.

    The first big city near home and the first one further away come from
    each theme. A city with two themes is described once.
    """
    chosen = []
    for pick in (home_rows, far_rows):
        for name in THEMES:
            first = first_big(pick(themes[name]))
            if first is None:
                continue
            known = None
            for item in chosen:
                if item["city"].id == first.city.id:
                    known = item
            if known:
                known["themes"].append(name)
            else:
                chosen.append({"city": first.city, "themes": [name]})
    return chosen[:MOST_PROFILES]


def lines_over_india(points: dict[str, GroundPoint]) -> list[dict]:
    """Gives the lines that run within 500 km of an Indian city.

    Each has the closest city. Ketu is left out, because its lines are those of
    Rahu under another name.
    """
    found = []
    for planet in PLANET_NAMES:
        if planet == "Ketu":
            continue
        for angle in ANGLE_NAMES:
            city, km = closest_cities(
                points[planet], angle, indian_cities()
            )[0]
            if km <= CLOSE:
                found.append({
                    "line": LineNear(planet, angle, km), "city": city,
                })
    found.sort(key=lambda item: item["line"].km)
    return found


def clock_test(chart: Chart, themes: dict) -> list[dict]:
    """Moves the birth time by ten minutes. Gives the new distances.

    It looks at the first city of each theme.
    """
    earlier = birth_points(chart, -CLOCK_MINUTES)
    later = birth_points(chart, CLOCK_MINUTES)
    rows = []
    for name in THEMES:
        first = first_big(home_rows(themes[name]) + far_rows(themes[name]))
        if first is None:
            continue
        line = first.lines[0]
        place = (first.city.latitude, first.city.longitude)
        rows.append({
            "theme": name, "city": first.city, "line": line,
            "earlier": km_to_line(earlier[line.planet], line.angle, *place),
            "later": km_to_line(later[line.planet], line.angle, *place),
        })
    return rows


def hub_facts(
    chart: Chart, now: datetime, points: dict[str, GroundPoint], base: dict
) -> list[dict]:
    """Gives the hubs of HUBS, each with its closest helpful line, the
    slower lines within 1,100 km and the shared office hours.
    """
    rows = []
    for region, ids in HUBS:
        for city_id in ids:
            city = city_by_id(city_id)
            place = place_facts(chart, now, points, city, base)
            helpful = helpful_lines(points, city.latitude, city.longitude)[0]
            place.update({
                "region": region,
                "helpful": helpful,
                "theme": theme_of_line(helpful.planet, helpful.angle),
                "slow": without_ketu(slower_lines(
                    points, city.latitude, city.longitude, REACH
                )),
                "blocked": blocked_themes(points, city),
            })
            rows.append(place)
    return rows


def blocked_themes(points: dict[str, GroundPoint], city: City) -> dict:
    """Takes a city. Gives {theme: line} for each theme whose list a slower
    line takes it off (a Saturn, Mars, Rahu or Ketu line on the theme's
    angle within 500 km, as in astro_map.score_city). A Ketu line is given
    as the Rahu line on the other angle, because the two are one line.
    """
    found = {}
    for theme in THEMES:
        line = score_city(points, city, theme).blocked_by
        if line is None:
            continue
        if line.planet == "Ketu":
            line = LineNear("Rahu", opposite(line.angle), line.km)
        found[theme] = line
    return found


def asked_facts(
    chart: Chart, now: datetime, points: dict[str, GroundPoint], base: dict,
    ids: list,
) -> list[dict]:
    """Takes the ids of the cities the buyer asked about. Gives their facts,
    like those of the closer look. Unknown ids and repeats are left out.
    """
    rows = []
    seen = []
    for city_id in ids or []:
        city = city_by_id(str(city_id))
        if city is None or city.id in seen:
            continue
        seen.append(city.id)
        place = place_facts(chart, now, points, city, base)
        helpful = helpful_lines(points, city.latitude, city.longitude)[0]
        place["helpful"] = helpful
        place["theme"] = theme_of_line(helpful.planet, helpful.angle)
        place["themes"] = []
        if helpful.km <= REACH:
            place["themes"] = [place["theme"]]
        place["blocked"] = blocked_themes(points, city)
        place["slow"] = without_ketu(slower_lines(
            points, city.latitude, city.longitude, REACH
        ))
        rows.append(place)
    return rows


def is_linked(chart: Chart, planet: str, house: int) -> str:
    """Takes a dasha lord and the 9th or 12th house. Says how they are
    linked, or gives "".

    Linked means: the planet rules the house, sits in it, sits in one sign
    with its lord, or aspects it. Rahu and Ketu rule no sign and cast no
    aspect here, so they count only by sitting in the house or with its
    lord.
    """
    lord = lord_of_house(chart, house)
    name = f"your {ordinal(house)} house"
    if planet == lord:
        return f"rules {name}"
    if chart.planets[planet].house == house:
        return f"sits in {name}"
    if sign_of_planet(chart, planet) == sign_of_planet(chart, lord):
        return f"sits with {with_the(lord)}, the lord of {name}"
    if planet not in NODES and aspects_house(chart, planet, house):
        return f"aspects {name}"
    return ""


def abroad_facts(chart: Chart, now: datetime) -> dict:
    """Counts the five signs that Vedic astrology reads today for life in
    distant places (modern practice, PLAN 1.6). Gives {"signs": {key:
    sentence or ""}, "count"}.

    1. twelfth: the 12th lord sits in the 1st, 9th or 12th house.
    2. ninth: the 9th lord sits in the 1st, 9th or 12th house.
    3. lagna: the lagna lord sits in the 9th or 12th house.
    4. rahu: Rahu sits in the 9th or 12th house, or in one sign with the 9th
       or the 12th lord. Rahu rules no sign, so it never counts as a lord.
    5. dasha: the running mahadasha or antardasha lord is linked with the
       9th or 12th house (is_linked).
    """
    signs = {}
    for key, house, places in (
        ("twelfth", 12, (1, 9, 12)), ("ninth", 9, (1, 9, 12)),
        ("lagna", 1, (9, 12)),
    ):
        lord = lord_of_house(chart, house)
        sits = chart.planets[lord].house
        signs[key] = ""
        if sits in places:
            signs[key] = ABROAD_SIGNS[key].format(
                lord=with_the(lord), house=ordinal(sits)
            )

    rahu = chart.planets["Rahu"].house
    where = ""
    if rahu in (9, 12):
        where = f"sits in your {ordinal(rahu)} house"
    else:
        for house in (9, 12):
            lord = lord_of_house(chart, house)
            if sign_of_planet(chart, "Rahu") == sign_of_planet(chart, lord):
                where = (
                    f"sits with {with_the(lord)}, the lord of your "
                    f"{ordinal(house)} house"
                )
                break
    signs["rahu"] = ABROAD_SIGNS["rahu"].format(where=where) if where else ""

    signs["dasha"], notes = dasha_sign(chart, now, bool(signs["rahu"]))
    count = 0
    for sentence in signs.values():
        if sentence:
            count += 1
    return {"signs": signs, "count": count, "notes": notes}


def travel_link(chart: Chart, planet: str) -> str:
    """Takes a dasha lord. Says how it is linked with the 12th or the 9th
    house (is_linked, the 12th first), or gives "".
    """
    for house in (12, 9):
        how = is_linked(chart, planet, house)
        if how:
            return how
    return ""


def next_antardasha(chart: Chart, antar: Period) -> Period | None:
    """Takes an antardasha. Gives the one after it, also when that one
    opens the next mahadasha, or None at the end of the 120-year cycle.
    """
    found = False
    for maha in chart.dasha.mahadashas:
        for part in maha.antardashas:
            if found:
                return part
            if part.start == antar.start and part.lord == antar.lord:
                found = True
    return None


def dasha_sign(chart: Chart, now: datetime, rahu_counted: bool) -> tuple:
    """Gives the fifth sign of life abroad, a dasha lord linked with the
    9th or the 12th house, as (sentence or "", notes).

    The order: the mahadasha, then the antardasha of today, then the next
    antardasha if it starts within SOON_DAYS. A period that ends within
    SOON_DAYS does not count on its own, so that no count rests on a fact
    of a few days (review, Rohan: Ketu until five days after the report).
    Rahu as a dasha lord is the same fact as the Rahu sign (it links only
    by place), so when that sign counts Rahu is not counted again; a note
    says that it also runs a period now. The notes stand in the "What we
    found" box without a point.
    """
    running = chart.dasha.at(now)
    if running is None:
        return "", []
    maha, antar = running
    soon = now + timedelta(days=SOON_DAYS)
    notes = []
    checked = []
    for name, period in (("mahadasha", maha), ("antardasha", antar)):
        if period.lord in checked:
            continue
        checked.append(period.lord)
        if period.lord == "Rahu" and rahu_counted:
            notes.append(
                f"Rahu also runs your {name} now; it is counted once, as the "
                "Rahu sign above."
            )
            continue
        how = travel_link(chart, period.lord)
        if not how:
            continue
        until = day_text(chart, period.end)
        sentence = ABROAD_SIGNS["dasha"].format(
            lord=start_with_the(period.lord), period=name, end=until, how=how,
        )
        if period.end >= soon:
            return sentence, notes
        coming = next_antardasha(chart, antar)
        if coming is None:
            notes.append(f"{sentence}. It ends soon, so it is not counted.")
            return "", notes
        coming_how = ""
        if not (coming.lord == "Rahu" and rahu_counted):
            coming_how = travel_link(chart, coming.lord)
        if coming_how:
            return (
                f"{sentence}, and the next one, {with_the(coming.lord)}, "
                f"from {day_text(chart, coming.start)}, {coming_how}"
            ), notes
        notes.append(
            f"{sentence}; the next one, {with_the(coming.lord)}, has no "
            "such link, so this sign is not counted."
        )
        return "", notes
    coming = next_antardasha(chart, antar)
    if coming is None or coming.start >= soon or coming.lord in checked:
        return "", notes
    if coming.lord == "Rahu" and rahu_counted:
        return "", notes
    how = travel_link(chart, coming.lord)
    if how:
        return ABROAD_SIGNS["dasha_next"].format(
            lord=start_with_the(coming.lord),
            start=day_text(chart, coming.start), how=how,
        ), notes
    return "", notes


def abroad_periods(chart: Chart, now: datetime) -> list[dict]:
    """Takes a chart and the time. Gives the antardashas of the next
    PERIOD_YEARS years in which a dasha lord is linked with the 9th or the
    12th house (travel_link), in date order.

    "maha_how" and "antar_how" are the two links, or "". "both" is true if
    both lords have one.
    """
    limit = now + timedelta(days=PERIOD_YEARS * 365.25)
    rows = []
    for maha in chart.dasha.mahadashas:
        if maha.end <= now or maha.start >= limit:
            continue
        maha_how = travel_link(chart, maha.lord)
        for antar in maha.antardashas:
            if antar.end <= now or antar.start >= limit:
                continue
            antar_how = travel_link(chart, antar.lord)
            if not maha_how and not antar_how:
                continue
            rows.append({
                "maha": maha.lord, "antar": antar.lord,
                "maha_how": maha_how, "antar_how": antar_how,
                "both": bool(maha_how and antar_how),
                "open": antar.start <= now,
                "ends_soon": antar.end < now + timedelta(days=SOON_DAYS),
                "start": day_text(chart, antar.start),
                "end": day_text(chart, antar.end),
            })
    return rows


def running_links(chart: Chart, now: datetime) -> dict:
    """Gives {lord: link} for the mahadasha and antardasha lords of today:
    how each is linked with the 12th or 9th house (travel_link), or "".
    The windows chapter uses it, so that it says what the section "The
    five signs, one by one" says.
    """
    running = chart.dasha.at(now)
    links = {}
    for period in running or ():
        links[period.lord] = travel_link(chart, period.lord)
    return links


def atlas_facts(points: dict[str, GroundPoint]) -> dict:
    """Gives {"rows", "reached"}: one row for each city of our list (the
    city, its closest helpful line with its theme, and the distance),
    sorted by city name, and how many have that line within reach.
    """
    rows = []
    reached = 0
    for city in sorted(all_cities(), key=lambda city: city.full_name):
        line = helpful_lines(points, city.latitude, city.longitude)[0]
        theme = THEME_NAMES[theme_of_line(line.planet, line.angle)]
        # The country has a column of its own, so that a long name such as
        # "Abu Dhabi, United Arab Emirates" is not repeated from the hubs.
        rows.append([
            city.name, city.country, f"{line_name(line.planet, line.angle)}, "
            f"for {theme}", short_km(line.km),
        ])
        if line.km <= REACH:
            reached += 1
    return {"rows": rows, "reached": reached}


def calculate(
    chart: Chart, now: datetime, details: dict | None = None
) -> dict:
    """Takes a chart, the time and the optional details with the answers.
    Gives all facts of the report.

    The answers are "cities" (up to three city ids) and "lives_in" (the
    town where the buyer lives now). They only choose fixed wording, and no
    part of this report goes to an AI service.
    """
    answers = (details or {}).get("answers") or {}
    base = base_place(chart, answers.get("lives_in"))
    points = birth_points(chart)
    themes = {}
    for name in THEMES:
        themes[name] = theme_facts(points, name)
    profiles = []
    for item in choose_profiles(themes):
        place = place_facts(chart, now, points, item["city"], base)
        place["themes"] = item["themes"]
        profiles.append(place)

    birth_place = (chart.latitude, chart.longitude)
    rounds = {}
    for planet in PLANET_NAMES:
        rounds[planet] = daily_round(points[planet], *birth_place)
    return {
        "points": points,
        "themes": themes,
        "profiles": profiles,
        "base": base,
        "asked": asked_facts(
            chart, now, points, base, answers.get("cities", [])
        ),
        "hubs": hub_facts(chart, now, points, base),
        "abroad": abroad_facts(chart, now),
        "abroad_periods": abroad_periods(chart, now),
        "travel_links": running_links(chart, now),
        "atlas": atlas_facts(points),
        "birth_place": birth_place,
        # With this limit all 36 lines are in the list.
        "birth_lines": lines_near(points, *birth_place, limit=99999),
        "rounds": rounds,
        "india_lines": lines_over_india(points),
        "clock_test": clock_test(chart, themes),
        "ninth_lord": lord_of_house(chart, 9),
        "twelfth_lord": lord_of_house(chart, 12),
        "book": book_facts(
            chart, now, TOPIC, topic_timing(chart, now, TOPIC.rules),
            again=Again(lambda other: topic_timing(other, now, TOPIC.rules)),
        ),
    }


# --- Words for numbers and lines -------------------------------------------

def rounded_km(km: float) -> int:
    """Takes a distance. Gives it rounded to 10 km."""
    return round(km / 10) * 10


def km_text(km: float) -> str:
    """Takes a distance. Gives "1,020 km" or "less than 10 km"."""
    if rounded_km(km) == 0:
        return "less than 10 km"
    return f"{rounded_km(km):,} km"


def short_km(km: float) -> str:
    """Takes a distance. Gives it for a drawing or a table: "under 10 km"."""
    if rounded_km(km) == 0:
        return "under 10 km"
    return km_text(km)


def closeness(km: float) -> str:
    """Takes a distance. Gives "close" or "within reach"."""
    if rounded_km(km) <= CLOSE:
        return "close"
    return "within reach"


def line_name(planet: str, angle: str) -> str:
    """Takes a planet and an angle. Gives "Sun peak line"."""
    return f"{planet} {ANGLE_NAMES[angle]}"


def opposite(angle: str) -> str:
    """Takes an angle. Gives the one on the other side of the sky."""
    return {"ASC": "DSC", "DSC": "ASC", "MC": "IC", "IC": "MC"}[angle]


def full_line_name(line: LineNear) -> str:
    """Takes a line. Gives its name. A line of Rahu is also one of Ketu."""
    name = line_name(line.planet, line.angle)
    if line.planet == "Rahu":
        return f"{name} (also {line_name('Ketu', opposite(line.angle))})"
    return name


def table_line(planet: str, angle: str) -> str:
    """Takes a line. Gives its name for a table."""
    if planet == "Rahu":
        first = ANGLE_NAMES[angle].split()[0]
        second = ANGLE_NAMES[opposite(angle)].split()[0]
        return f"Rahu {first}, Ketu {second}"
    return line_name(planet, angle)


def table_city(city: City) -> str:
    """Takes a city. Gives its name for a table, always with the country
    (review: "Abu Dhabi" stood without one). The four names of our list
    longer than 30 letters use their usual short form (TABLE_NAMES).
    """
    return TABLE_NAMES.get(city.full_name, city.full_name)


def without_ketu(lines: list[LineNear]) -> list[LineNear]:
    """Takes lines. Leaves out those of Ketu, which Rahu's lines stand for."""
    kept = []
    for line in lines:
        if line.planet != "Ketu":
            kept.append(line)
    return kept


def lines_in_reach(lines: list[LineNear]) -> list[LineNear]:
    """Takes lines. Gives those within 1,100 km, without Ketu."""
    kept = []
    for line in without_ketu(lines):
        if line.km <= REACH:
            kept.append(line)
    return kept


def city_and_line(row: RankedCity) -> str:
    """Takes a ranked city. Gives "Kochi, India, 40 km from your Sun ..."."""
    line = row.lines[0]
    return (
        f"{row.city.full_name}, {km_text(line.km)} from your "
        f"{line_name(line.planet, line.angle)}"
    )


def compass_word(degrees: float) -> str:
    """Takes a direction in degrees. Gives "north-east"."""
    return COMPASS_WORDS[round(degrees / 45) % 8]


def hours_text(minutes: int) -> str:
    """Takes minutes. Gives "3 hours" or "5 hours 30 minutes"."""
    hours, rest = divmod(abs(minutes), 60)
    parts = []
    if hours == 1:
        parts.append("1 hour")
    elif hours:
        parts.append(f"{hours} hours")
    if rest:
        parts.append(f"{rest} minutes")
    return " ".join(parts)


def clock_text(gap: int) -> str:
    """Takes a clock gap in minutes. Gives "3 hours ahead" or "same time"."""
    if gap == 0:
        return "same time"
    if gap > 0:
        return f"{hours_text(gap)} ahead"
    return f"{hours_text(gap)} behind"


def time_of_day(minutes: int) -> str:
    """Takes minutes after midnight. Gives "1:30 PM"."""
    hours, rest = divmod(minutes % 1440, 60)
    half = "AM" if hours < 12 else "PM"
    return f"{(hours - 1) % 12 + 1}:{rest:02} {half}"


def theme_list(names: list[str]) -> str:
    """Takes themes. Gives "work and calm"."""
    words = []
    for name in names:
        words.append(THEME_NAMES[name])
    return join_words(words)


def vedic_dates(facts: dict, planet: str) -> list[str]:
    """Takes a planet. Gives when its own next dasha period runs (an
    antardasha or a short pratyantardasha), with the tradition, or nothing.

    The strongest stretch is not repeated here: it stands in the answer,
    the cities asked about and the windows chapter (review: the same dates
    under 17 labels read as filler). date_once gives a chapter the window
    when none of its sections has a date of its own.
    """
    times = facts["book"]["all_planets"][planet]["times"]
    if not times or times[0].startswith("No dasha period"):
        return []
    first = times[0]
    if first.startswith("The "):
        first = f"t{first[1:]}"
    return [f"From the Vedic calendar: {first}"]


def date_once(group: list[dict], facts: dict, words: str) -> None:
    """Takes the sections of a chapter. If none of them has a date, the
    last one gets the strongest stretch, so that every chapter says when it
    matters (book_checks.check_report).
    """
    for item in group:
        if item["when"]:
            return
    group[-1]["when"] = window_dates(facts, words)


def later_window(facts: dict) -> list[str]:
    """Gives the next strongest window for a journey to any city of the
    atlas, so that the appendix does not repeat the strongest stretch.
    Without such a window, the strongest one is given.
    """
    for role in roles_of(facts):
        if role["role"] == "another":
            return [
                f"Another Vedic window for any of these journeys: "
                f"{role['stretch'].dates} ({role['name'].lower()})."
            ]
    return window_dates(facts, "Vedic dates for any of these journeys:")


def window_dates(facts: dict, words: str) -> list[str]:
    """Takes the start of a sentence. Adds the dates of the best window."""
    return [f"{words} {facts['book']['timing'].best.dates}."]


# --- Drawing on the world map ----------------------------------------------

def map_spot(top: float, longitude: float, latitude: float) -> tuple:
    """Takes a place on the Earth. Gives its point in a drawing of the world.

    top is the upper edge of the map.
    """
    x = (longitude + 180) / 360 * MAP_WIDTH
    y = top + (MAP_NORTH - latitude) / (MAP_NORTH - MAP_SOUTH) * MAP_HEIGHT
    return x, y


def draw_world(scene: Scene, top: float) -> None:
    """Draws the sea and the land."""
    scene.box(0, top, MAP_WIDTH, MAP_HEIGHT, "night")
    scene.land(0, top, MAP_WIDTH, MAP_HEIGHT)


def draw_line(
    scene: Scene, top: float, point: GroundPoint, angle: str, look: str,
    step: int,
) -> None:
    """Draws one line of a planet.

    It has a dark edge, so that it shows on the land as well.
    """
    for part in line_path(point, angle, MAP_SOUTH, MAP_NORTH):
        spots = []
        for longitude, latitude in part:
            spots.append(map_spot(top, longitude, latitude))
        scene.path(spots, "line-ink", 4.5, move="trace", step=step)
        # A dotted line cannot draw itself, so it appears.
        move = "fade" if look == "line-dots" else "trace"
        scene.path(spots, look, 2, move=move, step=step)


def spread(places: list[float], gap: float, low: float, high: float) -> list:
    """Takes places in a row. Moves them apart until none is too close.

    Gives the new places in the order in which the old ones came.
    """
    order = sorted(range(len(places)), key=lambda number: places[number])
    moved = []
    for number in order:
        place = min(max(places[number], low), high)
        if moved:
            place = max(place, moved[-1] + gap)
        moved.append(place)
    # What was pushed over the edge goes back, from the last one to the first.
    limit = high
    for position in range(len(moved) - 1, -1, -1):
        moved[position] = min(moved[position], limit)
        limit = moved[position] - gap
    result = [0.0] * len(places)
    for position, number in enumerate(order):
        result[number] = moved[position]
    return result


def text_width(words: str, size: float = 13) -> float:
    """Takes a text. Gives a safe guess of its width in a drawing.

    The letters of our fonts are at most about 0.68 of their size wide on
    average (measured on all city names), so the guess is never too small.
    """
    return len(words) * size * WIDTH_FACTOR


def name_spots(places: list[float], names: list[str]) -> list:
    """Takes the middles of planets in a row and their names. Gives (x, row)
    for each name, or None when no row has room.

    A name goes into the first of NAME_ROWS rows where it touches no other
    name, and it never leaves the drawing.
    """
    rows = [[] for _ in range(NAME_ROWS)]
    spots = [None] * len(places)
    for number in sorted(range(len(places)), key=lambda n: places[n]):
        width = text_width(names[number])
        x = min(max(places[number], width / 2 + 2),
                MAP_WIDTH - width / 2 - 2)
        for row, taken in enumerate(rows):
            free = True
            for other_x, other_width in taken:
                if abs(x - other_x) < (width + other_width) / 2 + 4:
                    free = False
            if free:
                taken.append((x, width))
                spots[number] = (x, row)
                break
    return spots


def draw_icons(
    scene: Scene, top: float, points: dict, lines: list[tuple[str, str]],
    above: bool,
) -> None:
    """Puts the planets at the end of their lines, above or below the map,
    with their names beyond them.
    """
    edge = MAP_SOUTH
    y = top + MAP_HEIGHT
    icon_y = y + ICON_STRIP - 12
    if above:
        edge = MAP_NORTH
        y = top
        icon_y = y - ICON_STRIP + 12
    ends = []
    for planet, angle in lines:
        longitude = line_longitude(points[planet], angle, edge)
        ends.append(map_spot(top, longitude, edge)[0])
    moved = spread(ends, 25, 13, MAP_WIDTH - 13)
    for number in range(len(lines)):
        scene.line(ends[number], y, moved[number], icon_y, "line-ink", 1.2)
    for number, (planet, _) in enumerate(lines):
        scene.planet(planet, moved[number], icon_y, 22, "pop", number + 3)
    names = [planet for planet, _ in lines]
    for number, spot in enumerate(name_spots(moved, names)):
        if spot is None:
            continue
        x, row = spot
        if above:
            name_y = icon_y - 15 - row * NAME_STEP
        else:
            name_y = icon_y + 25 + row * NAME_STEP
        scene.words(x, name_y, names[number], look="muted", move="fade",
                    step=number + 3)


def place_numbers(
    dots: list[tuple], other_dots: list[tuple], limits: tuple
) -> list[tuple]:
    """Takes points. Gives a free spot near each one for its number.

    limits are the left, top, right and bottom edge for the middle of a
    number. The search goes around each point in growing circles.
    """
    spots = []
    left, top, right, bottom = limits
    for x, y in dots:
        chosen = None
        for distance in range(14, 150, 8):
            for turned in range(45, 405, 30):
                spot = point_at(x, y, distance, turned)
                if not left <= spot[0] <= right:
                    continue
                if not top <= spot[1] <= bottom:
                    continue
                free = True
                for other in spots:
                    if math.dist(spot, other) < 19:
                        free = False
                for other in dots + other_dots:
                    if math.dist(spot, other) < 12:
                        free = False
                if free:
                    chosen = spot
                    break
            if chosen:
                break
        spots.append(chosen or (x, y))
    return spots


def label_box(spot: tuple, width: float, side: str) -> tuple:
    """Takes the middle of a number and the width of the name beside it.
    Gives the box (left, top, right, bottom) of both. side is "end" for a
    name on the right of the number, "start" for one on its left.
    """
    x, y = spot
    if side == "end":
        return x - 9, y - 9, x + 11 + width, y + 9
    return x - 11 - width, y - 9, x + 9, y + 9


def boxes_meet(first: tuple, second: tuple, gap: float = 2) -> bool:
    """True if two boxes (left, top, right, bottom) touch or overlap."""
    return not (
        first[2] + gap <= second[0] or second[2] + gap <= first[0]
        or first[3] + gap <= second[1] or second[3] + gap <= first[1]
    )


def place_names(
    dots: list[tuple], names: list[str], other_dots: list[tuple],
    limits: tuple, numbers: list[tuple],
) -> list:
    """Takes points with their names and the spots of their numbers. Gives
    for each point the side on which its name fits next to its number, or
    None when there is no room. The name then stands only in the list
    under the map.
    """
    left, top, right, bottom = limits
    boxes = []
    for spot in numbers:
        boxes.append((spot[0] - 9, spot[1] - 9, spot[0] + 9, spot[1] + 9))
    sides = [None] * len(dots)
    for number, spot in enumerate(numbers):
        width = text_width(names[number])
        for side in ("end", "start"):
            box = label_box(spot, width, side)
            if box[0] < left - 8 or box[2] > right + 8:
                continue
            if box[1] < top - 8 or box[3] > bottom + 8:
                continue
            others = boxes[:number] + boxes[number + 1:]
            if any(boxes_meet(box, other) for other in others):
                continue
            covers = False
            for dot in dots + other_dots:
                if box[0] - 3 < dot[0] < box[2] + 3 and \
                        box[1] - 3 < dot[1] < box[3] + 3:
                    covers = True
            if covers:
                continue
            sides[number] = side
            boxes[number] = box
            break
    return sides


def draw_numbers(
    scene: Scene, dots: list[tuple], other_dots: list[tuple], limits: tuple,
    line_look: str = "line-ink", names: list[str] | None = None,
) -> None:
    """Marks points with the numbers 1, 2, 3 and so on, and with their names
    beside the numbers where there is room.
    """
    spots = place_numbers(dots, other_dots, limits)
    sides = [None] * len(dots)
    if names:
        sides = place_names(dots, names, other_dots, limits, spots)
    for dot, spot in zip(dots, spots):
        scene.line(*dot, *spot, line_look, 1.2)
    for number, dot in enumerate(dots):
        scene.circle(*dot, 3, "open", 1, "pop", number + 4)
    for number, spot in enumerate(spots):
        scene.circle(*spot, 8.5, "pale", 1, "pop", number + 4)
        scene.words(spot[0], spot[1] + 4.7, str(number + 1), bold=True,
                    move="fade", step=number + 4)
        if sides[number] is None:
            continue
        # A small box of the sea's colour behind the name keeps it readable
        # over land and lines.
        width = text_width(names[number])
        x = spot[0] + 11
        if sides[number] == "start":
            x = spot[0] - 11 - width
        scene.box(x - 2, spot[1] - 7, width + 4, 15, "night", 3, "fade",
                  number + 4)
        scene.words(x, spot[1] + 4.7, names[number], look="light",
                    side="start", move="fade", step=number + 4)


def draw_legend(scene: Scene, top: float, rows: list[tuple[str, str]]) -> None:
    """Writes what each number means, one row for each."""
    for number, (name, words) in enumerate(rows):
        y = top + number * 21
        scene.circle(18, y - 4.7, 8.5, "pale")
        scene.words(18, y, str(number + 1), bold=True)
        scene.words(33, y, name, 14, side="start")
        scene.words(310, y, words, look="muted", side="end")


def theme_legend_rows(profiles: list[dict]) -> list[tuple[str, list]]:
    """Takes the cities of the world map. Gives the rows of its legend, one
    for each theme: (theme word, [(number, city name)]). A city with two
    themes stands in both rows, with its one number.

    A row wider than the map goes on in the next row, without the theme
    word. Widths come from text_width, a safe guess, so names never meet.
    """
    rows = []
    for theme in THEMES:
        entries = []
        for number, item in enumerate(profiles):
            if theme in item["themes"]:
                entries.append((number + 1, item["city"].name))
        if not entries:
            continue
        label = capital(THEME_NAMES[theme])
        current = []
        x = LEGEND_INDENT
        for number, name in entries:
            width = legend_entry_width(name)
            if current and x + width > MAP_WIDTH - 6:
                rows.append((label, current))
                label = ""
                current = []
                x = LEGEND_INDENT
            current.append((number, name))
            x += width
        rows.append((label, current))
    return rows


def legend_entry_width(name: str) -> float:
    """Takes a city name. Gives the room of its number and name in the
    legend of the world map, with the gap after it.
    """
    return 20 + text_width(name, LEGEND_SIZE) + 12


def draw_theme_legend(
    scene: Scene, top: float, rows: list[tuple[str, list]]
) -> None:
    """Writes the legend of the world map: one row for each theme, with
    the numbers and names of its cities (theme_legend_rows).
    """
    for place, (label, entries) in enumerate(rows):
        y = top + place * LEGEND_STEP
        if label:
            scene.words(10, y, label, look="muted", side="start")
        x = LEGEND_INDENT
        for number, name in entries:
            scene.circle(x + 8.5, y - 4.7, 8.5, "pale")
            scene.words(x + 8.5, y, str(number), bold=True)
            scene.words(x + 21, y, name, LEGEND_SIZE, side="start")
            x += legend_entry_width(name)


def city_dots(top: float, cities: list[City]) -> list[tuple]:
    """Takes cities. Gives their points on the world map."""
    dots = []
    for city in cities:
        dots.append(map_spot(top, city.longitude, city.latitude))
    return dots


def draw_birth_place(scene: Scene, top: float, facts: dict) -> tuple:
    """Marks the birth place with a red point. Gives that point."""
    latitude, longitude = facts["birth_place"]
    x, y = map_spot(top, longitude, latitude)
    # A birth place in the far north would lie above the map.
    y = min(max(y, top + 4), top + MAP_HEIGHT - 4)
    scene.circle(x, y, 4, "red", 1, "pop", 2)
    return x, y


def number_limits(top: float) -> tuple:
    """Takes the top of the world map. Gives where a number may stand."""
    return 10, top + 10, MAP_WIDTH - 10, top + MAP_HEIGHT - 10


def main_scene(facts: dict) -> dict:
    """Draws the world with the ten helpful lines and the first cities.

    Each planet's name stands at the end of its line, and the swatches
    under the note say which line is which theme. The legend has one row
    for each theme, so that the map fits under the key points on their page
    (review: that page stood two-thirds empty).
    """
    top = ICON_STRIP + NAME_ROOM
    profiles = facts["profiles"]
    legend_top = top + MAP_HEIGHT + ICON_STRIP + NAME_ROOM + 12
    legend_rows = theme_legend_rows(profiles)
    scene = Scene(legend_top + len(legend_rows) * LEGEND_STEP - 6)
    draw_world(scene, top)
    looks = {
        "career": "line-marigold", "love": "line-light", "calm": "line-dots",
    }
    above = []
    below = []
    step = 0
    for theme in THEMES:
        for planet, angle in THEME_LINES[theme]:
            draw_line(
                scene, top, facts["points"][planet], angle, looks[theme], step
            )
            step += 1
            if angle == "MC":
                above.append((planet, angle))
            else:
                below.append((planet, angle))
    draw_icons(scene, top, facts["points"], above, True)
    draw_icons(scene, top, facts["points"], below, False)
    birth_dot = draw_birth_place(scene, top, facts)
    cities = []
    texts = []
    for item in profiles:
        names = theme_list(item["themes"])
        cities.append(item["city"])
        texts.append(f"{item['city'].full_name} for {names}")
    draw_numbers(
        scene, city_dots(top, cities), [birth_dot], number_limits(top),
        names=[city.name for city in cities],
    )
    draw_theme_legend(scene, legend_top, legend_rows)
    return scene.finish(
        "", "Your lines around the world",
        "The ten helpful lines at the minute of your birth. The name at the "
        "end of a line is the planet it belongs to.",
        f"World map with your lines. Marked cities: {'; '.join(texts)}.",
        legend=[
            ("line-marigold", "Lines for work"),
            ("line-light", "Lines for love"),
            ("line-dots", "Lines for calm"),
            ("red", "Your birth place"),
        ],
    )


def theme_scene(facts: dict, theme: str) -> dict:
    """Draws the lines of one theme and the cities of its lists."""
    lines = list(THEME_LINES[theme])
    is_above = lines[0][1] == "MC"
    top = ICON_STRIP + NAME_ROOM if is_above else 2
    rows = home_rows(facts["themes"][theme])[:4]
    rows += far_rows(facts["themes"][theme])[:4]
    legend_top = top + MAP_HEIGHT + 24
    if not is_above:
        legend_top += ICON_STRIP + NAME_ROOM
    scene = Scene(legend_top + len(rows) * 21 - 10)
    draw_world(scene, top)
    for step, (planet, angle) in enumerate(lines):
        # Only the theme of love has two lines of one planet.
        look = "line-light" if angle == "ASC" else "line-marigold"
        draw_line(scene, top, facts["points"][planet], angle, look, step * 2)
    draw_icons(scene, top, facts["points"], lines, is_above)
    birth_dot = draw_birth_place(scene, top, facts)
    cities = []
    legend = []
    texts = []
    for row in rows:
        line = row.lines[0]
        cities.append(row.city)
        legend.append((row.city.name, f"{line.planet}, {short_km(line.km)}"))
        texts.append(
            f"{row.city.full_name}: {short_km(line.km)} from the "
            f"{line_name(line.planet, line.angle)}"
        )
    draw_numbers(
        scene, city_dots(top, cities), [birth_dot], number_limits(top),
        names=[city.name for city in cities],
    )
    draw_legend(scene, legend_top, legend)
    note = (
        f"The numbers are your cities for {THEME_NAMES[theme]}, first those "
        "in or near India, then those further away."
    )
    swatches = [("line-marigold", THEME_LEGENDS[theme])]
    if theme == "love":
        swatches = [
            ("line-light", "Your Venus rising line"),
            ("line-marigold", THEME_LEGENDS[theme]),
        ]
    swatches.append(("red", "Your birth place"))
    return scene.finish(
        f"places-{theme}", f"Your map for {THEME_NAMES[theme]}", note,
        f"World map. {'; '.join(texts) or 'No city in reach'}.",
        legend=swatches,
    )


# The swatch words of the theme maps.
THEME_LEGENDS = {
    "career": "Your peak lines", "love": "Your setting lines",
    "calm": "Your root lines",
}


def slow_scene(facts: dict, planet: str, after: str) -> dict:
    """Draws the four lines of one of the slower planets."""
    top = 22
    scene = Scene(top + MAP_HEIGHT + 24)
    draw_world(scene, top)
    point = facts["points"][planet]
    texts = []
    for number, angle in enumerate(("MC", "IC", "ASC", "DSC")):
        step = number * 2
        draw_line(scene, top, point, angle, "line-light", step)
        word = ANGLE_NAMES[angle].split()[0]
        edge = MAP_SOUTH
        y = top + MAP_HEIGHT + 16
        if angle in ("MC", "IC"):
            edge = MAP_NORTH
            y = 15
        longitude = line_longitude(point, angle, edge)
        x = min(max(map_spot(top, longitude, 0)[0], 25), MAP_WIDTH - 25)
        scene.words(x, y, word, 14, bold=True, move="fade", step=step)
        at_equator = line_longitude(point, angle, 0)
        side = "east" if at_equator >= 0 else "west"
        texts.append(
            f"the {word} line crosses the equator at "
            f"{abs(at_equator):.0f} degrees {side}"
        )
    draw_birth_place(scene, top, facts)
    title = f"The four lines of {planet}"
    note = (
        "Peak and root lines run straight from north to south. Rising and "
        "setting lines are curved."
    )
    if planet == "Rahu":
        title = "The four lines of Rahu and Ketu"
        note = (
            "The words are those for Rahu. For Ketu, change peak with root and "
            "rising with setting."
        )
    return scene.finish(
        after, title, note, f"World map: {'; '.join(texts)}.",
        legend=[("red", "Your birth place")],
    )


# --- Drawing India, the sky, the compass and the clock ---------------------

def asia_spot(longitude: float, latitude: float) -> tuple:
    """Takes a place. Gives its point on the map of India."""
    return (
        10 + (longitude - ASIA_WEST) * ASIA_SCALE_X,
        4 + (ASIA_NORTH - latitude) * ASIA_SCALE_Y,
    )


def asia_path(point: GroundPoint, angle: str) -> list[tuple]:
    """Takes a line. Gives its part on the map of India, as points."""
    inside = []
    for half_degrees in range(ASIA_SOUTH * 2, ASIA_NORTH * 2 + 1):
        latitude = half_degrees / 2
        longitude = line_longitude(point, angle, latitude)
        if ASIA_WEST <= longitude <= ASIA_EAST:
            inside.append(asia_spot(longitude, latitude))
    return inside


def label_box_at(spot: tuple) -> tuple:
    """Takes the middle of a line label on the map of India. Gives its box
    (left, top, right, bottom).
    """
    x, y = spot
    return (x - LABEL_WIDTH / 2, y - 18, x + LABEL_WIDTH / 2, y + 19)


def label_spot(
    path: list[tuple], boxes: list[tuple], dots: list[tuple] = ()
) -> tuple:
    """Takes a line on the map of India, the boxes already taken and the
    points of the cities. Gives a spot for its label that covers neither.

    Spots on the line, or moved across from it, are tried first. If none is
    free, every spot of the map is tried, the closest to the line first; a
    tie line joins the label to its line. If there is still none, a spot that
    touches no other box comes first, then one that covers the fewest city
    points, then the one with the most room.
    """
    candidates = []
    for shift in (0, 30, -30, 60, -60, 90, -90, 120, -120):
        for x, y in path:
            candidates.append((x + shift, y))
    grid = []
    for x in range(40, 281, 10):
        for y in range(24, 285, 10):
            away = min(abs(x - px) + abs(y - py) for px, py in path)
            grid.append((away, x, y))
    for _, x, y in sorted(grid):
        candidates.append((x, y))
    best = path[0]
    best_key = None
    for spot in candidates:
        if not 40 <= spot[0] <= 280 or not 24 <= spot[1] <= 284:
            continue
        box = label_box_at(spot)
        room = box_room(box, boxes)
        covered = 0
        for dot in dots:
            if box[0] - 3 < dot[0] < box[2] + 3 and \
                    box[1] - 3 < dot[1] < box[3] + 3:
                covered += 1
        if room >= 1 and covered == 0:
            return spot
        key = (min(room, 1.0), -covered, room)
        if best_key is None or key > best_key:
            best_key = key
            best = spot
    return best


def box_room(box: tuple, others: list[tuple]) -> float:
    """Takes a box and other boxes. Gives how far apart it stays from the
    closest one: 1 or more means that they do not touch.
    """
    room = 9.0
    for other in others:
        across = abs((box[0] + box[2]) - (other[0] + other[2])) / 2
        down = abs((box[1] + box[3]) - (other[1] + other[3])) / 2
        need_across = (box[2] - box[0] + other[2] - other[0]) / 2 + 3
        need_down = (box[3] - box[1] + other[3] - other[1]) / 2 + 3
        room = min(room, max(across / need_across, down / need_down))
    return room


def crossing_lines(facts: dict) -> list[tuple]:
    """Gives the lines on the map of India: (planet, angle, points)."""
    crossing = []
    for planet in PLANET_NAMES:
        if planet == "Ketu":
            continue
        for angle in ANGLE_NAMES:
            path = asia_path(facts["points"][planet], angle)
            # A line that only touches a corner is left out.
            if len(path) > 8:
                crossing.append((planet, angle, path))
    return crossing


def birth_spot(facts: dict) -> tuple | None:
    """Gives the birth place on the map of India, if it lies on that map."""
    latitude, longitude = facts["birth_place"]
    if not ASIA_WEST < longitude < ASIA_EAST:
        return None
    if not ASIA_SOUTH < latitude < ASIA_NORTH:
        return None
    return asia_spot(longitude, latitude)


def india_dots(scene: Scene) -> list[tuple]:
    """Marks all Indian cities with a small point. Gives the points."""
    dots = []
    for city in indian_cities():
        spot = asia_spot(city.longitude, city.latitude)
        scene.circle(*spot, 2.6, "open")
        dots.append(spot)
    return dots


def birth_city(facts: dict) -> City | None:
    """Gives the Indian city of our list within BIRTH_NAME_KM of the birth
    place, the closest one, or None. It names the red point on the map.
    """
    latitude, longitude = facts["birth_place"]
    best = None
    for city in indian_cities():
        km = km_between(latitude, longitude, city.latitude, city.longitude)
        if km <= BIRTH_NAME_KM and (best is None or km < best[0]):
            best = (km, city)
    return best[1] if best else None


def named_cities(facts: dict) -> list[City]:
    """Gives the Indian cities to name on the map: first the city of the
    birth place, then those of the table of lines over India, then the four
    that help to find the way.
    """
    chosen = []
    born = birth_city(facts)
    if born:
        chosen.append(born)
    for item in facts["india_lines"]:
        if item["city"] not in chosen:
            chosen.append(item["city"])
    for city in indian_cities():
        if city.name in ASIA_NAMES and city not in chosen:
            chosen.append(city)
    return chosen


def draw_indian_names(
    scene: Scene, cities: list[City], boxes: list[tuple], dots: list[tuple],
    born: tuple | None = None,
) -> None:
    """Names cities on the map of India, each beside its point, where the
    name covers no label, no other name and no other point. A name with no
    room is left out. Adds the boxes of the names to boxes.

    A name on the left of its point ends right beside the point, so that it
    never seems to belong to another place (review: "Port Blair" stood far
    from its point). A city at the red birth point keeps clear of it.
    """
    for city in cities:
        x, y = asia_spot(city.longitude, city.latitude)
        width = text_width(city.name, 14)
        gap = 6
        if born and math.dist((x, y), born) < 10:
            gap = 12
        sides = ("start", "end")
        if ASIA_NAMES.get(city.name) == "end":
            sides = ("end", "start")
        for side in sides:
            if side == "start":
                left = x + gap
            else:
                left = x - gap - width
            box = (left - 3, y - 8, left + width + 3, y + 8)
            if box[0] < 12 or box[2] > 308 or box[1] < 6:
                continue
            if any(boxes_meet(box, other) for other in boxes):
                continue
            covers = False
            for dot in dots:
                if dot != (x, y) and box[0] - 2 < dot[0] < box[2] + 2 and \
                        box[1] - 2 < dot[1] < box[3] + 2:
                    covers = True
            if covers:
                continue
            # The box behind a name hides the lines under it.
            scene.box(box[0], box[1], box[2] - box[0], 16, "night", 4)
            if side == "start":
                scene.words(left, y + 4.5, city.name, 14, "light", True,
                            "start")
            else:
                scene.words(x - gap, y + 4.5, city.name, 14, "light", True,
                            "end")
            boxes.append(box)
            break


def india_scene(facts: dict) -> dict:
    """Draws the lines that cross India and its neighbours."""
    bottom = asia_spot(ASIA_WEST, ASIA_SOUTH)[1]
    scene = Scene(bottom + 4)
    scene.box(10, 4, 300, bottom - 4, "night")
    for outline in ASIA_LAND:
        spots = []
        for longitude, latitude in outline:
            spots.append(asia_spot(longitude, latitude))
        scene.path(spots, "field", 1, closed=True)

    helpful = []
    for lines in THEME_LINES.values():
        helpful.extend(lines)
    crossing = crossing_lines(facts)
    for step, (planet, angle, path) in enumerate(crossing):
        look = "line-light"
        if (planet, angle) in helpful:
            look = "line-marigold"
        scene.path(path, "line-ink", 5, move="trace", step=step)
        scene.path(path, look, 2.5, move="trace", step=step)

    dots = india_dots(scene)
    born = birth_spot(facts)
    boxes = []
    if born:
        scene.circle(*born, 5, "red", 1, "pop", 3)
        boxes.append((born[0] - 6, born[1] - 6, born[0] + 6, born[1] + 6))

    # A label beside its line is tied to it. The ties come first, so that none
    # of them runs across a label. Labels come before the city names, so that
    # every line keeps its name.
    labels = []
    for _, _, path in crossing:
        x, y = label_spot(path, boxes, dots)
        boxes.append(label_box_at((x, y)))
        labels.append((x, y))
        tied = min(
            path, key=lambda spot: (spot[0] - x) ** 2 + (spot[1] - y) ** 2
        )
        scene.line(x, y, *tied, "line-light", 2)
    names = []
    for step, (planet, angle, _) in enumerate(crossing):
        x, y = labels[step]
        scene.box(x - LABEL_WIDTH / 2, y - 18, LABEL_WIDTH, 37, "pale", 8,
                  "fade", step + 2)
        scene.words(x, y - 3, planet, bold=True, move="fade", step=step + 2)
        scene.words(x, y + 13, ANGLE_NAMES[angle].split()[0], move="fade",
                    step=step + 2)
        names.append(line_name(planet, angle))
    draw_indian_names(scene, named_cities(facts), boxes, dots, born)
    on_the_map = "No line crosses this part of the map"
    if names:
        on_the_map = f"Lines on it: {', '.join(names)}"
    # The legend names the birth city too, also when the map has no room
    # for its name beside the red point.
    born_label = "Your birth place"
    city = birth_city(facts)
    if city:
        born_label = f"Your birth place, {city.name}"
    return scene.finish(
        "india", "Your lines over India and its neighbours",
        "Each label names the planet and its line. Small points are Indian "
        "cities. The map shows coasts, no borders.",
        f"{on_the_map}.",
        legend=[
            ("line-marigold", "Lines that count for work, love or calm"),
            ("line-light", "Your other lines"),
            ("red", born_label),
        ],
    )


# Turns tried, in degrees, when the true angle of a planet has no room. Small
# steps first, so a planet moves as little as it can. In 3,000 random charts
# two planets then come closer than their size (25) only twice, by 2 points.
SKY_TURNS = (
    0, 6, -6, 12, -12, 18, -18, 24, -24, 30, -30, 36, -36, 45, -45,
)
SKY_CIRCLES = (92, 66, 40, 79, 53)
SKY_ROOM = 25


def free_spot(x: float, y: float, angle: float, placed: list) -> tuple:
    """Finds a place for a planet in the sky drawing.

    Takes the middle, the angle of the planet and the places already taken.
    Tries every circle at the true angle first, then a little turned, but
    never across the horizon. Gives the first place with room, or else the
    place with the most room.
    """
    above = abs(angle) < 90
    best = None
    best_room = -1.0
    for turn in SKY_TURNS:
        turned = (angle + turn + 180) % 360 - 180
        if (abs(turned) < 90) != above:
            continue
        for radius in SKY_CIRCLES:
            candidate = point_at(x, y, radius, turned)
            room = 1000.0
            for other in placed:
                room = min(room, math.dist(candidate, other))
            if room >= SKY_ROOM:
                return candidate
            if room > best_room:
                best_room = room
                best = candidate
    return best


def sky_scene(facts: dict) -> dict:
    """Draws where each planet stood above or below the birth place."""
    x, y = 160, 148
    scene = Scene(296)
    scene.ring(x, y, 0, 112, -90, 90, "pale")
    scene.ring(x, y, 0, 112, 90, 270, "night")
    scene.circle(x, y, 92, "line-soft", 1.5, "trace")
    scene.line(44, y, 276, y, "line-ink", 2, "trace")
    scene.circle(x, y, 6, "red", 1, "pop")
    scene.words(x, 24, "highest", 14, bold=True)
    scene.words(x, 281, "lowest", 14, bold=True)
    scene.words(0, y + 5, "rising", bold=True, side="start")
    scene.words(320, y + 5, "setting", bold=True, side="end")

    placed = []
    texts = []
    order = sorted(PLANET_NAMES, key=lambda name: facts["rounds"][name])
    for number, name in enumerate(order):
        angle = facts["rounds"][name]
        spot = free_spot(x, y, angle, placed)
        placed.append(spot)
        scene.planet(name, spot[0], spot[1], 25, "pop", number)
        where = "above" if abs(angle) < 90 else "below"
        texts.append(f"{name} {where} the horizon")
    return scene.finish(
        "home", "The sky around your birth place",
        "You are the red point. The line is the horizon, with the east on the "
        "left. The upper half was above you, the lower half under the Earth.",
        f"{', '.join(texts)}.",
        legend=[
            ("pale", "Above the horizon"), ("night", "Under the Earth"),
            ("red", "You, at your birth place"),
        ],
    )


def compass_scene(facts: dict) -> dict:
    """Draws the way from the birth place, or from where the buyer lives
    now, to the cities of the closer look.
    """
    x, y = 160, 142
    most = 110
    profiles = facts["profiles"]
    scene = Scene(294 + len(profiles) * 21)
    other_side = math.pi * 6371  # km to the other side of the Earth
    for km in (2500, 10000, other_side):
        # The root of the distance gives near places more room.
        scene.circle(x, y, most * math.sqrt(km / other_side), "line-soft", 1.5,
                     "trace")
    for number, word in enumerate(("N", "E", "S", "W")):
        spot = point_at(x, y, most + 16, number * 90)
        scene.words(spot[0], spot[1] + 5, word, 15, bold=True)
    dots = []
    legend = []
    texts = []
    for item in profiles:
        away = most * math.sqrt(item["km"] / other_side)
        dot = point_at(x, y, away, item["degrees"])
        dots.append(dot)
        scene.line(x, y, *dot, "line-marigold", 2.5, "trace", len(dots))
        legend.append((item["city"].name, short_km(item["km"])))
        texts.append(
            f"{item['city'].name} {short_km(item['km'])}, "
            f"{compass_word(item['degrees'])}"
        )
    scene.circle(x, y, 5, "red", 1, "pop")
    limits = (x - most, y - most, x + most, y + most)
    draw_numbers(scene, dots, [(x, y)], limits, "line-ink")
    draw_legend(scene, 296, legend)
    return scene.finish(
        "remote-travel", f"The way from {facts['base']['words']}",
        "The rings stand for 2,500 km, 10,000 km and the other side of the "
        "Earth. Each line starts in the direction of the shortest way.",
        f"{'; '.join(texts)}.",
        legend=[("red", capital(facts["base"]["words"]))],
    )


def clock_scene(facts: dict) -> dict:
    """Draws the working day of each city on the clock of the birth place,
    or of the town where the buyer lives now.
    """
    profiles = facts["profiles"]
    room = 300
    tall = 42
    bottom = len(profiles) * tall + 4
    scene = Scene(bottom + 26)
    start = 10 + DAY_START / 24 * room
    scene.box(start, 0, (DAY_END - DAY_START) / 24 * room, bottom, "pale", 4)
    texts = []
    for number, item in enumerate(profiles):
        top = number * tall
        shared = "no shared hours"
        if item["shared"]:
            shared = f"{item['shared'] / 60:g} h shared"
        scene.words(10, top + 16, item["city"].name, 14, bold=True,
                    side="start")
        scene.words(310, top + 16, shared, side="end")
        # 9 AM there, on the clock of the birth place.
        begin = (DAY_START * 60 - item["clock"]) % 1440
        end = begin + (DAY_END - DAY_START) * 60
        # A bar that passes midnight goes on at the left side.
        for first, last in ((begin, min(end, 1440)), (0, end - 1440)):
            if last > first:
                scene.box(
                    10 + first / 1440 * room, top + 23,
                    (last - first) / 1440 * room, 11, "ink", 4, "stretch",
                    number,
                )
        texts.append(f"{item['city'].name}: {shared}")
    for hour, word, side in (
        (0, "midnight", "start"), (9, "9 AM", "middle"), (18, "6 PM", "middle"),
        (24, "24", "end"),
    ):
        x = 10 + hour / 24 * room
        scene.line(x, bottom, x, bottom + 6, "line-ink", 1.5)
        scene.words(x, bottom + 20, word, look="muted", side=side)
    base = facts["base"]["words"]
    return scene.finish(
        "remote-clock", "Their working day on your clock",
        f"Each filled bar is 9 AM to 6 PM in that city, shown on the clock "
        f"of {base}. The pale gold band is the same working day at {base}.",
        f"{', '.join(texts)}.",
        legend=[
            ("ink", "Working day in that city"),
            ("pale", f"Working day at {base}"),
        ],
    )


def fits_scene(facts: dict) -> dict:
    """Draws how close the first cities are to their lines."""
    note = (
        "Cities in or near India. The longer the bar, the closer the line."
    )
    pick = home_rows
    if not has_home_rows(facts):
        # Very rare: no theme has a place in or near India.
        pick = far_rows
        note = "The longer the bar, the closer the line."
    rows = []
    for theme in THEMES:
        for row in pick(facts["themes"][theme])[:3]:
            line = row.lines[0]
            look = "field"
            if closeness(line.km) == "close":
                look = "marigold"
            rows.append({
                "name": row.city.name, "look": look, "planet": line.planet,
                "value": REACH - line.km,
                "text": f"{THEME_NAMES[theme]}, {short_km(line.km)}",
            })
    drawing = bars_scene("fits", "How close the line is", note, rows, REACH)
    drawing["legend"] = [
        {"look": "marigold", "label": "Close: up to 500 km"},
        {"look": "field", "label": "Within reach: up to 1,100 km"},
    ]
    return drawing


# --- Your answer -----------------------------------------------------------

def clearest_place(facts: dict) -> tuple[str, RankedCity]:
    """Gives the place with the most points among the first cities of the
    lists, and its theme. Only a big city (is_big) may be the clearest place,
    unless no list has one. Of equal points the larger city comes first.

    It looked at every city until 30 December 2026 and went over near ties one
    after the other. So it could name a city that its own list puts third.
    """
    firsts = []
    for theme in THEMES:
        found = facts["themes"][theme]
        for group in ("in_india", "near", "far"):
            row = first_big(found[group])
            if row:
                firsts.append((theme, row))
    if not firsts:
        raise ValueError("No city in our list is near a helpful line")
    big = [entry for entry in firsts if is_big(entry[1].city)]
    return max(big or firsts, key=lambda entry: (
        round(entry[1].score, 4), entry[1].city.population
    ))


def is_home(city: City) -> bool:
    """True for a city in India or near it."""
    return city.country == HOME_COUNTRY or is_near_india(city)


def home_paragraph(facts: dict) -> str:
    """Says which themes have a place in or near India."""
    with_home = []
    without = []
    for theme in THEMES:
        if home_rows(facts["themes"][theme]):
            with_home.append(theme)
        else:
            without.append(theme)
    if not without:
        return (
            "All three themes have at least one place in India or within about "
            "4,000 km of it. So each of them has a version that does not need "
            "a long flight."
        )
    if not with_home:
        return (
            "No theme has a place in or near India on your map. That is "
            "rare, and it is no judgement about home. It only means that this "
            "method has nothing special to say about this part of the map."
        )
    return (
        f"For {theme_list(with_home)} there are places in India or within "
        f"about 4,000 km of it. For {theme_list(without)} there is none, so "
        "that search starts further away. This is common: the lines circle "
        "the whole Earth, and India is a small part of it."
    )


def answer_found(facts: dict) -> list[str]:
    """Gives the first big city near home and further away for each
    theme.
    """
    lines = []
    for theme in THEMES:
        name = capital(THEME_NAMES[theme])
        home = first_big(home_rows(facts["themes"][theme]))
        far = first_big(far_rows(facts["themes"][theme]))
        if home:
            lines.append(f"{name}, in or near India: {city_and_line(home)}.")
        if far:
            lines.append(f"{name}, further away: {city_and_line(far)}.")
    return lines


def roles_of(facts: dict) -> list[dict]:
    """Gives the named windows of the travel dates, in date order."""
    return window_roles(facts["book"]["timing"], TOPIC.names)


def role_line(facts: dict, role: dict) -> str:
    """Takes a window role. Gives "Strongest stretch: May 2027 to October
    2027, from age 31." for the "When it matters" box.
    """
    stretch = role["stretch"]
    age = age_text(facts["book"], stretch.start)
    if age:
        return f"{full_name(role)}: {stretch.dates}, from {age}."
    return f"{full_name(role)}: {stretch.dates}."


def dates_paragraph(facts: dict) -> str:
    """Names the strongest stretch for journeys, with a plain line when no six
    months reach the supportive mark or when support may go on after the
    report.
    """
    timing = facts["book"]["timing"]
    text = (
        "For journeys, to visit a city or to look around before a bigger "
        f"step, your strongest stretch is {timing.best.dates}: of all your "
        "months in these years, these six have the most support."
    )
    for line in (low_support_line(timing, TOPIC.names), edge_line(timing)):
        if line:
            text += f" {line}"
    return text


def period_name(row: dict) -> str:
    """Takes a row of abroad_periods. Gives "Saturn-Venus"."""
    return f"{row['maha']}-{row['antar']}"


def period_dates(row: dict) -> str:
    """Takes a row of abroad_periods. Gives its dates, from today on if it
    runs already."""
    if row["open"]:
        return f"now until {row['end']}"
    return f"{row['start']} to {row['end']}"


def first_lasting(rows: list[dict]) -> dict:
    """Takes periods in date order. Gives the first that does not end within
    SOON_DAYS, or the first one if all of them do."""
    for row in rows:
        if not row["ends_soon"]:
            return row
    return rows[0]


def periods_answer(facts: dict) -> str:
    """Says when life abroad comes up most in the next five years: the first
    period with both lords linked, or else the first with one."""
    rows = facts["abroad_periods"]
    if not rows:
        return (
            "No dasha period of yours in the next five years is linked "
            "with the houses of distant places. A move in these years would "
            "rest on your own plans, and the chart says nothing against it."
        )
    both = [row for row in rows if row["both"]]
    first = first_lasting(both or rows)
    how = "one of its two planets is" if not both else "both its planets are"
    return (
        "The question \"when?\" is read from the dasha periods. "
        f"The one to look at first is {period_name(first)}, "
        f"{period_dates(first)}, because {how} linked with your houses of "
        "distant places. The section \"Your periods for life abroad\" gives "
        "the reasons."
    )


def cities_answer(facts: dict) -> str:
    """Says which of the cities Indians often move to have a helpful line."""
    hubs = facts["hubs"]
    reached = in_reach_names(hubs)
    if not reached:
        return (
            f"Of {len(hubs)} cities where many Indians live, none has "
            "a helpful line of yours within 1,100 km. Your lists for work, "
            "love and calm name other places."
        )
    # A city that the report's own rule takes off its list is not named
    # beside the others: the first page said "Vancouver has a helpful line"
    # and the section on the hubs took it off the love list (56 of 120
    # random charts, 30 December 2026).
    clear, off = reach_groups(hubs)
    start = f"Of {len(hubs)} cities where many Indians live, "
    source = (
        " This part comes from the world map, a modern Western method, and "
        "the rest of this answer is Vedic."
    )
    if not clear:
        verb = "has" if len(off) == 1 else "have"
        return (
            f"{start}{some_names(off, 4)} {verb} a helpful line of yours "
            f"within 1,100 km, the closest first. {SLOWER_TOO[len(off) > 1]}"
            f"{source}"
        )
    verb = "has" if len(clear) == 1 else "have"
    text = (
        f"{start}{some_names(clear, 4)} {verb} a helpful line of yours "
        "within 1,100 km, the closest first."
    )
    if off:
        verb = "has" if len(off) == 1 else "have"
        text += (
            f" {some_names(off, 3)} {verb} one too. "
            f"{SLOWER_TOO[len(off) > 1]}"
        )
    return text + source


def answer_section(facts: dict) -> dict:
    """Answers the question of the title in the first lines: the signs, the
    periods, the cities and the dates for journeys."""
    count = facts["abroad"]["count"]
    verb = "is" if count < 2 else "are"
    found = [
        f"{OF_FIVE_SIGNS[count]} for a life abroad {verb} present in your "
        "chart.",
    ]
    rows = facts["abroad_periods"]
    if rows:
        both = sum(row["both"] for row in rows)
        found.append(
            "Periods linked with distant places in the next five years: "
            f"{len(rows)}. With both planets linked: {both or 'none'}."
        )
    when = []
    for role in roles_of(facts):
        when.append(role_line(facts, role))
    return section(
        "answer", "Will you settle abroad?",
        [
            f"{OF_FIVE_SIGNS[count]} that are read today for a life abroad "
            f"{verb} present in your chart. {abroad_reading(count)}",
            periods_answer(facts),
            cities_answer(facts),
            dates_paragraph(facts),
            "No chart can promise a visa, a job or a date of departure, and "
            "none can rule them out. Read this as a tendency, next to your "
            "papers, your work, your family and the cost.",
        ],
        facts=[
            "The five signs and all dates: Vedic, from your birth chart",
            "The cities: a modern Western map of your planet lines",
        ],
        rewrite=False, found=found, when=when,
        helps=[
            "Read the five signs first, then your periods, and then the "
            "cities you have in mind.",
        ],
    )


def map_section(facts: dict) -> dict:
    """Names the clearest city of the map and says what the map is."""
    theme, row = clearest_place(facts)
    line = row.lines[0]
    where = "further away from India"
    if is_home(row.city):
        where = "in or near India"
    clearest = (
        f"Your clearest match {where} is {row.city.full_name}, for "
        f"{THEME_NAMES[theme]}. Your {line_name(line.planet, line.angle)} "
        f"passes {km_text(line.km)} away. That counts as "
        f"{closeness(line.km)}: in this report, close means up to 500 km and "
        "within reach means up to 1,100 km."
    )
    if len(row.lines) > 1:
        second = row.lines[1]
        clearest += (
            f" A second helpful line, your "
            f"{line_name(second.planet, second.angle)}, is "
            f"{km_text(second.km)} away."
        )
    clearest += (
        " It leads by points, which count how near a line is and what kind of "
        "line it is."
    )
    return section(
        "map-answer", "Where your planets rise and peak",
        [
            clearest,
            "The map does not say that one city is good and another is bad. It "
            "shows where on Earth each planet stood on the horizon, or at its "
            "highest or lowest point, in the minute you were born. Modern "
            "Western astrology reads those places as the ones where the theme "
            "of that planet is louder for you. The map itself has no dates.",
            home_paragraph(facts),
            "You do not have to move for any of this. A place can also enter "
            "your life through a contact, an online project or one good visit, "
            "and a chapter of this report is about exactly that.",
        ],
        facts=[
            f"{len(all_cities())} cities compared with your ten helpful lines",
            "Distances over the ground, rounded to 10 km",
            "Lists, key points and ideas name cities of 500,000 people or "
            "more, or national capitals",
        ],
        rewrite=False, found=answer_found(facts),
        helps=[
            "Start with one theme and one city. Read about it for a week "
            "before you plan anything.",
        ],
    )


# --- The cities you asked about, hubs and life abroad ----------------------

def helpful_sentence(item: dict) -> str:
    """Takes a hub or an asked city. Says how close its nearest helpful
    line is, and what that line is read as.
    """
    name = item["city"].name
    helpful = item["helpful"]
    line = line_name(helpful.planet, helpful.angle)
    close = [slow for slow in item.get("slow", []) if slow.km <= CLOSE]
    if helpful.km > REACH:
        text = (
            f"{name}: no helpful line runs within 1,100 km; the closest, "
            f"your {line}, is {km_text(helpful.km)} away."
        )
        if not close:
            return f"{text} So the map stays quiet about {name}."
        slow = close[0]
        return (
            f"{text} Your {full_line_name(slow)} runs {km_text(slow.km)} "
            f"away, read as {PLANET_WORDS[slow.planet]} "
            f"{ANGLE_WORDS[slow.angle]}."
        )
    theme = THEME_NAMES[item["theme"]]
    text = (
        f"{name}: your {line} passes {km_text(helpful.km)} away, "
        f"{closeness(helpful.km)} for {theme} and read "
        f"as {SHORT_REASONS[(helpful.planet, helpful.angle)]}."
    )
    # A slower line on the angle of this theme takes a city off its list
    # (astro_map.score_city); the text says so in the same words.
    blocked = item.get("blocked", {}).get(item["theme"])
    if blocked:
        text += (
            f" Your {full_line_name(blocked)} runs {km_text(blocked.km)} "
            "away too, so by the rule of this report it does not stand on "
            f"your {theme} list."
        )
    elif close:
        slow = close[0]
        text += (
            f" Your {full_line_name(slow)} runs {km_text(slow.km)} away too, "
            f"which may add {SLOW_PACE[slow.planet]}."
        )
    return text


def hub_row(item: dict) -> list[str]:
    """Takes a hub. Gives its row: city, closest helpful line, slower line
    within 500 km and shared office hours.
    """
    helpful = item["helpful"]
    if helpful.km <= REACH:
        theme = THEME_NAMES[item["theme"]]
        reach = (
            f"{line_name(helpful.planet, helpful.angle)}, "
            f"{short_km(helpful.km)} ({theme})"
        )
    else:
        reach = "none within 1,100 km"
    slower = "none"
    for line in item["slow"]:
        if line.km <= CLOSE:
            slower = (
                f"{table_line(line.planet, line.angle)}, "
                f"{short_km(line.km)}"
            )
            break
    shared = "none"
    if item["shared"]:
        shared = hours_text(item["shared"])
    return [table_city(item["city"]), reach, slower, shared]


# After a sentence that names cities with a helpful line: for one city,
# for several.
SLOWER_TOO = {
    False: (
        "But a slower line runs close to it on the same angle, so by the "
        "rule of this report that line does not put it on a list."
    ),
    True: (
        "But a slower line runs close to each on the same angle, so by the "
        "rule of this report that line does not put them on a list."
    ),
}


def taken_off(item: dict) -> bool:
    """Takes a hub or a city asked about. Says whether a slower line takes
    it off the list of its closest helpful line."""
    return bool(item.get("blocked", {}).get(item["theme"]))


def reach_groups(items: list[dict]) -> tuple[list[str], list[str]]:
    """Takes hubs. Gives the names of those with a helpful line within
    1,100 km, the closest line first, in two groups: those that keep their
    place on the list of that line, and those a slower line takes off it.
    """
    found = [item for item in items if item["helpful"].km <= REACH]
    found.sort(key=lambda item: item["helpful"].km)
    clear = [item["city"].name for item in found if not taken_off(item)]
    off = [item["city"].name for item in found if taken_off(item)]
    return clear, off


def some_names(names: list[str], most: int) -> str:
    """Takes names. Gives the first ones and "two more" for the rest. A
    single name beyond the first ones is written out."""
    if len(names) <= most + 1:
        return join_words(names)
    named = names[:most]
    named.append(f"{COUNT_NAMES[len(names) - most]} more")
    return join_words(named)


def in_reach_names(items: list[dict]) -> list[str]:
    """Takes hubs or asked cities. Gives the names of those with a helpful
    line within 1,100 km, the closest line first.
    """
    found = [item for item in items if item["helpful"].km <= REACH]
    found.sort(key=lambda item: item["helpful"].km)
    return [item["city"].name for item in found]


def hubs_section(facts: dict) -> dict:
    """Shows the cities many Indians move to, one row each, and says in one
    sentence what each one's closest helpful line is read as.
    """
    hubs = facts["hubs"]
    rows = []
    paragraphs = [
        "Many people in India weigh the same few cities for a job or a "
        f"degree. Here are {len(hubs)} of them, whether or not they made it "
        "onto your lists, so that you can see where each one stands on your "
        "map.",
    ]
    asked = [item["city"].id for item in facts["asked"]]
    # One city per paragraph, so that the list is easy to scan on a phone.
    # A city the buyer asked about has its card in the section before.
    for region, _ in HUBS:
        for item in hubs:
            if item["region"] != region:
                continue
            rows.append(hub_row(item))
            if item["city"].id in asked:
                paragraphs.append(
                    f"{item['city'].name}: you asked about it, so it has its "
                    "own card in the section before this one."
                )
            else:
                paragraphs.append(helpful_sentence(item))
    paragraphs.append(
        "The table and these lines are about the map and nothing else. "
        "Nothing in them says that you would do better or worse in a certain "
        "country; jobs, visas, family and cost weigh more than any line."
    )
    reached = in_reach_names(hubs)
    found = (
        f"{len(reached)} of these {len(hubs)} cities have a helpful line "
        f"within 1,100 km: {join_words(reached)}."
    )
    if len(reached) == 1:
        found = (
            f"One of these {len(hubs)} cities has a helpful line within "
            f"1,100 km: {reached[0]}."
        )
    elif not reached:
        found = (
            f"Not one of these {len(hubs)} cities has a helpful line within "
            "1,100 km, so the map stays quiet about all of them."
        )
    found = [found]
    off = reach_groups(hubs)[1]
    if off:
        found.append(
            f"A slower line on the same angle takes {join_words(off)} off "
            "the list of that line."
        )
    base = facts["base"]["words"]
    return section(
        "hubs", "Cities Indians often move to",
        paragraphs,
        table={
            "head": ["City", "Closest helpful line", "Slower line within "
                     "500 km", "Office hours shared"],
            "rows": rows,
        },
        facts=[
            f"Office hours: 9 AM to 6 PM in each city and at {base}",
            "Slower lines: Saturn, Mars, Rahu and Ketu, on any angle",
        ],
        rewrite=False, found=found,
        helps=[
            "If you are weighing two of these cities, read about both side by "
            "side and ask which theme you want more: work, love or calm.",
        ],
    )


def asked_section(facts: dict) -> dict:
    """Takes a closer look at the cities the buyer asked about."""
    asked = facts["asked"]
    cards = []
    found = []
    for item in asked:
        cards.append(asked_card(facts, item))
        row = hub_row(item)
        found.append(
            f"{row[0]}: {row[1]}; office hours shared: {row[3]}"
        )
    names = join_words([item["city"].name for item in asked])
    return section(
        "asked", "The cities you asked about",
        [
            f"You asked about {names}. Each card names every line within "
            "1,100 km of the city, the closest first, the way to it and how "
            "its clock and working day compare with those "
            f"{facts['base']['at']}.",
            *asked_theme_lines(facts),
            "A city does not need a helpful line to be a good choice for you. "
            "Nothing here says that you would do better or worse in any of "
            "them; the cards only show what this map can add to the reasons "
            "you already have.",
        ],
        rewrite=False, cards=cards, found=found,
        when=window_dates(facts, "Vedic dates for a visit to one of them:"),
        helps=[
            "Write down why each of these cities is on your list. Then read "
            "its card and see which of your reasons it speaks to.",
        ],
    )


def abroad_reading(count: int, readings: tuple = ABROAD_READINGS) -> str:
    """Takes the count of the five signs. Gives what it tends to mean, from
    ABROAD_READINGS or, for the box at the top, from ABROAD_SHORT."""
    for most, words in readings:
        if count <= most:
            return words
    return readings[-1][1]


def abroad_section(facts: dict) -> dict:
    """Counts the five signs that Vedic astrology reads today for life in
    distant places. Modern practice, in "tends to" words, with no advice on
    immigration.
    """
    abroad = facts["abroad"]
    count = abroad["count"]
    present = []
    proof = []
    for key, sentence in abroad["signs"].items():
        if sentence:
            present.append(f"{sentence}.")
            proof.append(f"{sentence}: yes")
        else:
            proof.append(ABROAD_MISSING[key])
    counted = "Your chart has none of these five signs."
    if count == 1:
        counted = "One of these five signs is present in your chart."
    elif count == 5:
        counted = "All five of these signs are present in your chart."
    elif count:
        counted = (
            f"{SIGN_COUNTS[count]} of these five signs are present in your "
            "chart."
        )
    paragraphs = [
        "Vedic astrology today looks at five things for a life abroad: the "
        "lords of the 9th house of long journeys and the 12th house of "
        "distant places, the lord of the lagna, Rahu, and the dasha periods "
        "you are in. A period that ends within six months counts only "
        "together with the one that follows it.",
        f"{counted} Each of them is listed here with the place of its "
        "planet." if count > 1 else counted,
        "Counting these signs is modern practice, not a verse. The old text "
        "names visits to holy places under the 9th house and expenses under "
        "the 12th (Brihat Parashara Hora Shastra 11.10 and 11.13), and Rahu "
        "is read today as the planet of foreign places. Rahu and Ketu rule "
        "no sign, so they count here only by the house they sit in and by "
        "the lord they sit with, never as lords or by an aspect.",
        "This reading gives no advice on visas, jobs or a move. It describes "
        "a tendency in the chart, not an event.",
    ]
    if not present:
        present = ["Your chart has none of the five signs."]
    # Periods that run now but add no point, and why (dasha_sign).
    present.extend(abroad.get("notes", []))
    running = facts["book"]["running"]
    when = []
    if running:
        maha = running[0]
        when.append(
            f"Your {maha['lord']} mahadasha runs until {maha['end']}."
        )
    return section(
        "abroad", "The five signs, one by one", paragraphs,
        facts=proof, rewrite=False, found=present, when=when,
        helps=[
            "Talk with two people who have made such a move before you plan "
            "one. Their experience counts for more than any count of signs.",
        ],
    )


def periods_section(facts: dict) -> dict:
    """Lists the dasha periods of the next five years that are linked with
    the 9th or the 12th house. Modern practice, in "tends to" words."""
    rows = facts["abroad_periods"]
    table = None
    links = {}  # each linked planet once, with its link
    if rows:
        table = {"head": ["Period", "Dates", "Linked planets"], "rows": []}
    for row in rows:
        linked = []
        for lord, how in (
            (row["maha"], row["maha_how"]), (row["antar"], row["antar_how"]),
        ):
            if how and lord not in linked:
                linked.append(lord)
                links[lord] = how
        table["rows"].append([
            period_name(row), capital(period_dates(row)), join_words(linked),
        ])
    reasons = [
        f"Linked planet: {lord}, because it {how}"
        for lord, how in links.items()
    ]
    both = [
        f"{period_name(row)}: {period_dates(row)}."
        for row in rows if row["both"]
    ]
    counted = (
        "In the next five years none of your periods has such a link. That is "
        "no bar to a move. It only means that this method points at no "
        "period of its own."
    )
    if len(rows) == 1:
        counted = "In your next five years there is one such period."
    elif len(both) == len(rows) and rows:
        counted = (
            "In all of these periods both planets are linked, so they carry "
            "the same weight."
        )
    elif both:
        counted = (
            "The periods in which both planets are linked are the first ones "
            "to look at. Those with one linked planet come after them."
        )
    elif rows:
        counted = (
            "In your next five years no period has both planets linked, so "
            "all of these carry the same weight."
        )
    return section(
        "abroad-periods", "Your periods for life abroad",
        [
            "Each dasha period has two planets: the lord of the long "
            "mahadasha and the lord of the shorter antardasha in it. A period "
            "stands here if at least one of them rules, joins or aspects "
            "your 9th house of long journeys or your 12th house of distant "
            "places, or sits with the lord of one.",
            counted,
            "In such a period, plans, offers and people that have to do with "
            "distant places tend to come up more often. Whether something "
            "comes of them is decided by work, papers and people.",
            "The travel dates further on also weigh your 3rd and 4th house, "
            "and Jupiter and Saturn in the sky. They look for good months for "
            "a journey, so the two lists can differ.",
        ],
        table=table,
        facts=[*reasons, "Vimshottari dasha, from your Moon star at birth",
               "Reading these links for life abroad is modern practice"],
        rewrite=False, found=both[:4],
        helps=[
            "Use a linked period for the slow steps: papers, a language "
            "course, applications and talks with people who live there.",
        ],
    )


def atlas_section(facts: dict) -> dict:
    """Lists every city of our list with its closest helpful line."""
    rows = facts["atlas"]["rows"]
    reached = facts["atlas"]["reached"]
    total = len(rows)
    return section(
        "atlas", f"All {total} cities and their closest helpful line",
        [
            "Here every city of our list stands from A to Z, with the "
            "helpful line that runs closest to it and the theme of that line. "
            "Beyond 1,100 km a line does not count in this report, and the "
            "distance only shows how far away it is.",
            "The lists in this report also leave out cities that a slower "
            "line takes off, or that lie too close to a better place. This "
            "table does not: look up any city that matters to you.",
        ],
        table={
            "head": ["City", "Country", "Closest helpful line", "Distance"],
            "rows": rows,
        },
        facts=["Distances over the ground, rounded to 10 km"],
        rewrite=False,
        found=[
            f"{reached} of the {total} cities have a helpful line within "
            "1,100 km.",
        ],
        when=later_window(facts),
        helps=[
            "Look up the city you were born in, the one you live in and the "
            "one you dream of. Compare their lines.",
        ],
    )


def read_map_section() -> dict:
    """Explains the four lines of a planet."""
    return section(
        "read-map", "How to read your map",
        [
            "At every moment the Sun is rising somewhere on Earth and setting "
            "somewhere else. The same is true for each planet. If you join all "
            "the places where Venus was just rising in the minute of your "
            "birth, you get a line across the map: your Venus rising line.",
            "Each planet has four such lines. The rising line is read for how "
            "you come across. The peak line, where the planet stood highest, "
            "is read for work and public life. The setting line is read for "
            "partners and other people. The root line, where the planet stood "
            "lowest, is read for home and private life.",
            "In books these lines have the short names ASC, MC, DSC and IC. We "
            "use plain words, because they say what happened in the sky.",
            "The closer a place is to a line, the more weight the line tends "
            "to get. Authors do not agree where it ends. Some stop at 250 km, "
            "others go beyond 1,000 km. Nobody has proved that the lines work, "
            "so they may serve you best as ideas for places to get to know.",
        ],
        facts=["Four lines for each of the nine planets: 36 lines"],
        found=[
            "Your map has 36 lines. Ten of them count for work, love or calm. "
            "Twelve belong to Saturn, Mars and Rahu, and the four of Ketu lie "
            "on those of Rahu.",
        ],
        helps=[
            "Look for the red point first, your birth place. Then follow one "
            "line at a time with your finger.",
        ],
    )


# --- Your lines across the world -------------------------------------------

THEME_HEADINGS = {
    "career": "Work: the peak lines",
    "love": "Love: the setting lines and one rising line",
    "calm": "Calm: the root lines",
}
THEME_INTROS = {
    "career": (
        "For work, the map looks at the top of the sky. What stands there can "
        "be seen by everybody, just like a role, a title or a finished piece "
        "of work. Three planets count on this angle: the Sun for being seen, "
        "Jupiter for growth, and Venus for goodwill.",
        "A peak line says nothing about salaries or vacancies. It may describe "
        "the part of your work that people notice first when they meet you "
        "there.",
    ),
    "love": (
        "For love, the map looks at the western horizon, where planets set. "
        "That is the side of the other person. Venus, the Moon and Jupiter "
        "count there. Venus also counts in the east, where it was rising, "
        "because charm is half of a first meeting.",
        "These lines describe an atmosphere between people. They cannot name a "
        "person, and a good relationship can begin in any street of the world.",
    ),
    "calm": (
        "For calm, the map looks at the lowest point of the sky, under your "
        "feet. It stands for the private side: the kitchen, the pillow, the "
        "people who may see you tired. The Moon, Venus and Jupiter count here, "
        "each with the same weight.",
        "A root line may suit a slow holiday, a retreat or a long visit better "
        "than a busy project. Nobody has to live on one to enjoy its idea.",
    ),
}
THEME_HELPS = {
    "career": "Think of one task you are proud of, and ask which of the three "
              "planets it sounds like. That line is a good one to explore "
              "first.",
    "love": "Write down three places where you felt at ease with new people. "
            "Compare them with the curved lines on your map.",
    "calm": "Remember the best sleep you ever had away from home. Look up how "
            "far that place is from your root lines.",
}
PLACES_INTROS = {
    "career": "Below you see which cities each peak line comes closest to. "
              "These are the raw facts. Your lists, with the reasons, are in "
              f"the chapter \"{FITS}\".",
    "love": "Rising and setting lines bend, because a planet does not rise at "
            "the same time in the north and in the south, just like the Sun in "
            "summer. So one line can touch cities that seem to have nothing in "
            "common.",
    "calm": "Root lines run straight from the far north to the far south. Much "
            "of each one lies under the sea or in empty land, so the closest "
            "cities may sit to its left and right.",
}


def pair_paragraph(theme: dict, word: str) -> str:
    """Takes a theme and its name. Says how close its two nearest lines are."""
    pair = theme["pair"]
    first = line_name(*pair["first"])
    second = line_name(*pair["second"])
    apart = km_text(pair["km"])
    if pair["km"] <= REACH:
        return (
            f"On your map the {first} and the {second} run close together. At "
            f"the latitude of central India these two lines for {word} are "
            f"{apart} apart. A place "
            "near both of them may carry two planets at once, which lifts it "
            f"in your list for {word}."
        )
    return (
        f"Your lines for {word} keep their distance. Even the two closest, the "
        f"{first} and the {second}, are {apart} apart at the latitude of "
        f"central India. So {word} tends to have one clear planet in each "
        "region there, and not a mixture."
    )


def reach_paragraph(theme: dict, word: str) -> str:
    """Takes a theme and its name. Says how many cities its lines reach."""
    most = 0
    for line in theme["lines"]:
        most = max(most, line["in_reach"])
    leading = []
    for line in theme["lines"]:
        if line["in_reach"] == most:
            leading.append(line_name(line["planet"], line["angle"]))
    text = (
        f"Of the {len(all_cities())} cities in our list, {theme['in_reach']} "
        "are within 1,100 km of at least one of these lines."
    )
    if theme["in_reach"] == 1:
        text = (
            f"Of the {len(all_cities())} cities in our list, one is within "
            "1,100 km of at least one of these lines."
        )
    if len(leading) == 1:
        return (
            f"{text} The {leading[0]} reaches the most of them, {most}, so it "
            f"gives you the widest choice for {word}."
        )
    return (
        f"{text} The {join_words(leading)} share the first place, with {most} "
        "each."
    )


def first_planet(theme: dict) -> str:
    """Takes a theme. Gives the planet whose line leads its first city."""
    rows = home_rows(theme) + far_rows(theme)
    if rows:
        return rows[0].lines[0].planet
    return theme["lines"][0]["planet"]


def theme_section(facts: dict, name: str) -> dict:
    """Takes a theme. Says how its lines are read and how yours lie.

    It names no city, so an AI service may rewrite it.
    """
    theme = facts["themes"][name]
    proof = []
    for line in theme["lines"]:
        proof.append(
            f"{line_name(line['planet'], line['angle'])}: cities in reach "
            f"{line['in_reach']}"
        )
    names = []
    for line in theme["lines"]:
        names.append(line_name(line["planet"], line["angle"]))
    return section(
        f"theme-{name}", THEME_HEADINGS[name],
        [
            *THEME_INTROS[name], pair_paragraph(theme, THEME_NAMES[name]),
            reach_paragraph(theme, THEME_NAMES[name]),
        ],
        facts=proof,
        found=[
            f"Lines that count for {THEME_NAMES[name]}: {join_words(names)}.",
        ],
        when=vedic_dates(facts, first_planet(theme)),
        helps=[THEME_HELPS[name]],
    )


def line_card(line: dict) -> dict:
    """Takes a helpful line. Gives its card with the cities it passes."""
    closest = []
    for city, km in line["closest"]:
        closest.append(f"{city.full_name}: {short_km(km)}")
    indian, km = line["india"]
    words = "no city within 1,100 km"
    if km <= REACH:
        words = f"{indian.name}: {short_km(km)}"
    reached = f"{line['in_reach']} cities in reach"
    if line["in_reach"] == 1:
        reached = "1 city in reach"
    return card(
        f"Your {line_name(line['planet'], line['angle'])}",
        [LINE_TEXTS[(line["planet"], line["angle"])]],
        tag=reached, planet=line["planet"],
        lists=[("Closest in our list", closest), ("Closest in India", [words])],
    )


def line_cities_section(facts: dict, name: str) -> dict:
    """Takes a theme. Shows its lines one by one, with the cities."""
    theme = facts["themes"][name]
    cards = []
    for line in theme["lines"]:
        cards.append(line_card(line))
    leader = min(theme["lines"], key=lambda line: line["closest"][0][1])
    city, km = leader["closest"][0]
    return section(
        f"places-{name}", f"Cities along your lines for {THEME_NAMES[name]}",
        [PLACES_INTROS[name]],
        rewrite=False, cards=cards,
        found=[
            f"The shortest distance in this group is {km_text(km)}, between "
            f"your {line_name(leader['planet'], leader['angle'])} and "
            f"{city.full_name}.",
        ],
    )


def home_section(facts: dict) -> dict:
    """Writes about the lines near the birth place."""
    lines = without_ketu(facts["birth_lines"])
    closest = lines[0]
    near = lines_in_reach(facts["birth_lines"])[:4]
    above = 0
    for angle in facts["rounds"].values():
        if abs(angle) < 90:
            above += 1
    cards = []
    for line in near:
        cards.append(card(
            full_line_name(line), [LINE_TEXTS[(line.planet, line.angle)]],
            tag=short_km(line.km), planet=line.planet,
        ))
    paragraphs = [
        "Before you look at far places, look down. The place where you were "
        "born has its own distance to each line. A line runs near it when that "
        "planet was close to the horizon, or close to its highest or lowest "
        "point, as you arrived.",
    ]
    if near:
        paragraphs.append(
            "The cards show what those lines are read for. You may know their "
            "themes well, because they belong to the place where your life "
            "began."
        )
    else:
        paragraphs.append(
            "No line passes within 1,100 km of your birth place. This is "
            "neither good nor bad. It means that no single planet stood out "
            "there, and that a line elsewhere may feel newer to you."
        )
    return section(
        "home", "The lines close to your birth place", paragraphs,
        facts=[
            f"Planets above the horizon at your birth: {above} of 9",
            f"Lines within 1,100 km of your birth place: "
            f"{len(lines_in_reach(facts['birth_lines']))}, with those of Rahu "
            "and Ketu counted once",
        ],
        rewrite=False, cards=cards,
        found=[
            f"The line closest to your birth place is your "
            f"{full_line_name(closest)}, {km_text(closest.km)} away.",
        ],
        helps=[
            "Ask an older relative what the sky or the weather was like on the "
            "day you were born. It makes the drawing come alive.",
        ],
    )


def india_section(facts: dict) -> dict:
    """Lists the lines that pass close to an Indian city."""
    rows = []
    for item in facts["india_lines"]:
        line = item["line"]
        rows.append([
            table_line(line.planet, line.angle), item["city"].name,
            short_km(line.km),
            f"{PLANET_WORDS[line.planet]} {ANGLE_WORDS[line.angle]}",
        ])
    count = len(rows)
    if not rows:
        return section(
            "india", "Your lines over India",
            ["No line of yours passes within 500 km of an Indian city in our "
             "list. That happens now and then. Your map speaks about other "
             "parts of the world, and India stays neutral ground: no planet is "
             "louder there than another."],
            facts=["Indian cities in our list: 34"],
            rewrite=False,
            found=["No line runs within 500 km of one of the 34 Indian "
                   "cities."],
        )
    word = "lines pass"
    if count == 1:
        word = "line passes"
    first = facts["india_lines"][0]
    return section(
        "india", "Your lines over India",
        [
            "India is large enough to hold more than one mood. On the map you "
            "can see where each line enters and leaves. Two cities that are a "
            "night train apart may stand under different planets.",
            "The table shows all lines that come within 500 km of an Indian "
            "city from our list, also those that earn no points for work, love "
            "or calm. \"Read as\" joins the planet with the meaning of the "
            "line.",
        ],
        table={
            "head": ["Line", "Closest Indian city", "Distance", "Read as"],
            "rows": rows,
        },
        facts=["Indian cities in our list: 34"],
        rewrite=False,
        found=[
            f"{count} {word} within 500 km of an Indian city. The closest "
            f"meeting is {first['city'].name} with your "
            f"{full_line_name(first['line'])}: {km_text(first['line'].km)}.",
        ],
        helps=[
            "Choose two cities from the table that you know already. Compare "
            "how you felt there with what stands under \"Read as\", and be "
            "honest if it does not match.",
        ],
    )


# --- Lines to take more slowly ---------------------------------------------

SLOW_TEXTS = {
    "Saturn": (
        "A Saturn line is read as slower and more serious. Things may take "
        "more time there, and little is given for free. In return, what you "
        "learn along it tends to stay.",
        "It can suit patient work more than a holiday: a thesis, a difficult "
        "course, a project that others gave up. Simple comfort, a warm jacket "
        "and one good friend make a stay easier.",
    ),
    "Mars": (
        "A Mars line is read as busy and competitive. Energy is high, traffic "
        "seems louder and people may speak more directly than you are used to.",
        "It can suit active goals more than rest: training, building, a sprint "
        "before a deadline. Many people enjoy such a place for a week and are "
        "glad to come home after it.",
    ),
    "Rahu": (
        "A Rahu line is read as unfamiliar and changeable, and a Ketu line as "
        "quiet and inward. The two always share their lines: where Rahu was "
        "rising, Ketu was setting.",
        "So each of these lines has two faces. One asks for new experiences, "
        "the other for reflection. They can suit a traveller with open plans "
        "more than someone who needs a fixed routine.",
    ),
}
SLOW_HELPS = {
    "Saturn": "If life takes you to a Saturn line, plan fewer things and give "
              "each one more time.",
    "Mars": "If you visit a Mars line, put movement on the first day and "
            "silence on the last one.",
    "Rahu": "On a line of Rahu and Ketu, keep one habit from home, such as "
            "your morning tea, and let the rest be new.",
}


def slow_section(facts: dict) -> dict:
    """Explains why some lines are taken more slowly. It names no city."""
    blocked = 0
    for theme in THEMES:
        blocked += len(facts["themes"][theme]["left_out"])
    found = (
        f"On your map {blocked} places lost their spot on a list because a "
        "slower line was too close."
    )
    if blocked == 1:
        found = (
            "On your map one place lost its spot on a list because a slower "
            "line was too close."
        )
    elif blocked == 0:
        found = "On your map no place lost its spot because of a slower line."
    return section(
        "slow", "No line is a bad line",
        [
            "Saturn, Mars, Rahu and Ketu have lines too. Modern authors do not "
            "call them bad. They call them demanding, lively or strange, and "
            "they suggest another kind of visit.",
            "In this report such a line has one clear effect. If it runs "
            "within 500 km of a city on the same angle as a theme, the city is "
            "left off that list. A city for calm may lose its place, for "
            "instance, if the Mars root line runs through it, because a "
            "restless home and a quiet one hardly go together.",
            "Millions of people live happily along these lines, and you may be "
            "one of them. If you already love a place that stands under "
            "Saturn or Mars, your own experience counts for more than any "
            "line.",
        ],
        facts=[
            f"Places taken off the lists for work, love and calm: {blocked}",
        ],
        found=[found],
    )


def slow_row(facts: dict, planet: str, angle: str) -> list[str]:
    """Takes one line of a slower planet. Gives its row for the table."""
    city, km = closest_cities(
        facts["points"][planet], angle, list(all_cities())
    )[0]
    name = capital(ANGLE_NAMES[angle])
    words = LINE_TEXTS[(planet, angle)]
    if planet == "Rahu":
        other = opposite(angle)
        name = (
            f"Rahu {ANGLE_NAMES[angle]}, Ketu {ANGLE_NAMES[other]}"
        )
        words = f"Rahu: {words} Ketu: {LINE_TEXTS[('Ketu', other)]}"
    return [name, words, f"{table_city(city)}, {short_km(km)}"]


def slow_planet_section(facts: dict, planet: str) -> dict:
    """Takes Saturn, Mars or Rahu. Writes about its four lines."""
    rows = []
    for angle in ANGLE_NAMES:
        rows.append(slow_row(facts, planet, angle))
    closest = None
    for line in facts["birth_lines"]:
        if line.planet == planet and closest is None:
            closest = line
    angle_names = full_line_name(closest)
    heading = f"Your {planet} lines"
    when = vedic_dates(facts, planet)
    if planet == "Rahu":
        heading = "Your Rahu and Ketu lines"
        when += vedic_dates(facts, "Ketu")
    distance = km_text(closest.km)
    if closest.km <= REACH:
        place = (
            f"{distance} from your birth place, which counts as "
            f"{closeness(closest.km)}"
        )
    else:
        place = f"{distance} from your birth place, too far away to count"
    return section(
        f"slow-{planet.lower()}", heading, list(SLOW_TEXTS[planet]),
        table={
            "head": ["Line", "How it is read", "Closest in our list"],
            "rows": rows,
        },
        rewrite=False,
        found=[f"The closest one to home, your {angle_names}, runs {place}."],
        when=when, helps=[SLOW_HELPS[planet]],
    )


def left_out_rows(facts: dict) -> list[list[str]]:
    """Gives the places with the most points that were left off a list."""
    found = []
    for theme in THEMES:
        for row in facts["themes"][theme]["left_out"]:
            found.append((row.score, theme, row))
    found.sort(key=lambda item: -item[0])
    rows = []
    shown = []
    for _, theme, row in found:
        if row.city.id in shown or len(rows) == MOST_LEFT_OUT:
            continue
        shown.append(row.city.id)
        helpful = row.lines[0]
        slower = row.blocked_by
        rows.append([
            table_city(row.city), THEME_NAMES[theme],
            f"{line_name(helpful.planet, helpful.angle)}, "
            f"{short_km(helpful.km)}",
            f"{line_name(slower.planet, slower.angle)}, {short_km(slower.km)}",
        ])
    return rows


def left_out_section(facts: dict) -> dict:
    """Shows which cities are missing on the lists, and why."""
    rows = left_out_rows(facts)
    if not rows:
        return section(
            "slow-out", "Cities that stayed off your lists",
            ["No city had to be left out on your map. The helpful lines and "
             "the slower lines on the same angle keep apart from each other."],
            rewrite=False,
        )
    table_words = (
        "The table names the line that spoke for the city and the slower line "
        "that took it off."
    )
    if len(rows) == MOST_LEFT_OUT:
        table_words += (
            f" It shows up to {MOST_LEFT_OUT} cities, those with the most "
            "points first."
        )
    return section(
        "slow-out", "Cities that stayed off your lists",
        [
            "You may miss a city that lies right next to one of your helpful "
            f"lines. This is the place to look for it. {table_words}",
            "Somebody else could weigh this in another way. If one of these "
            "cities means something to you, read both lines and decide for "
            "yourself which one you recognise.",
        ],
        table={
            "head": ["City", "Theme", "Helpful line", "Slower line"],
            "rows": rows,
        },
        rewrite=False,
        helps=[
            "A mixed city can be fine for a short stay. Two or three days are "
            "often enough to know which of the two lines you feel.",
        ],
    )


# --- Using a place without moving there ------------------------------------

def remote_section(facts: dict) -> dict:
    """Says how a place can be used from home. It names no city."""
    return section(
        "remote", "Three ways to use a line from home",
        [
            "Most people never move to one of their lines, and they do not "
            "have to. The idea of this method is that a place brings out one "
            "side of you. Part of that can come to you instead.",
            "The first way is through people. A friend, a colleague or a "
            "customer who comes from such a region may carry some of its "
            "flavour. One regular conversation often does more than ten "
            "bookmarks.",
            "The second way is through online work and learning. A course, a "
            "project or a community that is based in the region gives you "
            "deadlines, voices and jokes from there. It may show within weeks "
            "whether the theme of the line means anything to you.",
            "The third way is a visit. A few days with an open plan tend to "
            "tell more than a map. Go with a small question, such as how you "
            "sleep there or how people speak to you, and write the answer down "
            "before you travel home.",
            "This report does not speak about visas, property or money. Those "
            "questions belong to people who know the rules and your situation, "
            "and they matter more than any line.",
        ],
        facts=["Cities in the closer look: " + str(len(facts["profiles"]))],
        helps=[
            "Choose one way for one month. People, online or a visit: the "
            "order does not matter, but three at once is too much.",
        ],
    )


def theme_ideas(name: str, home: str, far: str) -> list[tuple]:
    """Takes a theme and two cities. Gives ideas in three short lists."""
    if name == "career":
        return [
            ("Online", [
                f"Follow two firms or makers from {far} for a month, and note "
                "what they do differently",
            ]),
            ("With people", [
                f"Ask in your network who has worked in {home}, and have one "
                "short call",
            ]),
            ("As a visit", [
                f"Look for a fair, a course or a meeting in {home} before you "
                "think about anything larger",
            ]),
        ]
    if name == "love":
        return [
            ("Online", [
                f"Learn ten friendly words of a language spoken in {far}",
            ]),
            ("With people", [
                f"Say yes when a friend wants you to meet somebody from {home}",
            ]),
            ("As a visit", [
                f"Spend a few slow days in {home}, with someone dear or with "
                "time to talk to strangers",
            ]),
        ]
    return [
        ("Online", [
            f"Play music or street sounds from {far} while you cook in the "
            "evening",
        ]),
        ("With people", [
            f"Ask somebody who grew up in {home} what a quiet Sunday looks "
            "like there",
        ]),
        ("As a visit", [
            f"Keep the plan for {home} almost empty: one walk and one good "
            "meal a day",
        ]),
    ]


def ideas_section(facts: dict) -> dict:
    """Gives ideas for each theme with the first big cities of its lists.

    A small place is hard to act on from home, so the ideas use only cities
    of BIG_CITY people or more, or national capitals (is_big).
    """
    cards = []
    found = []
    for name in THEMES:
        theme = facts["themes"][name]
        rows = []
        for pick in (home_rows, far_rows):
            for row in pick(theme):
                if is_big(row.city):
                    rows.append(row)
                    break
        if not rows:
            continue
        home = rows[0].city.name
        far = rows[-1].city.name
        title = f"{capital(THEME_NAMES[name])}: {home}"
        if far != home:
            title += f" and {far}"
        cards.append(card(
            title, [], planet=rows[0].lines[0].planet,
            lists=theme_ideas(name, home, far),
        ))
        found.append(
            f"{capital(THEME_NAMES[name])} can begin with {home}, the first "
            "large city of that list."
        )
    return section(
        "remote-ideas", "Small steps with your own cities",
        ["These ideas use the first large cities of your lists. Each one "
         "fits into an ordinary week and costs little more than time. If a "
         "city does not speak to you, take the next one from the same list."],
        rewrite=False, cards=cards, found=found,
        helps=["Pick the step that makes you curious, not the one that sounds "
               "useful."],
    )


def clock_section(facts: dict) -> dict:
    """Compares the working days of the cities with the one at home."""
    rows = []
    for item in facts["profiles"]:
        shared = "none"
        if item["shared"]:
            shared = hours_text(item["shared"])
        rows.append([
            table_city(item["city"]), clock_text(item["clock"]), shared,
            time_of_day(DAY_START * 60 - item["clock"]),
        ])
    best = max(facts["profiles"], key=lambda item: item["shared"])
    equal = []
    for item in facts["profiles"]:
        if item["shared"] == best["shared"]:
            equal.append(item["city"].name)
    base = facts["base"]
    if best["shared"] == 0:
        found = f"These cities share no office hours with {base['words']}."
    else:
        found = (
            f"Most shared office hours with {base['words']}: "
            f"{join_words(equal)}, with {hours_text(best['shared'])} a day."
        )
    where = (
        "The clocks are counted from your birth place. If you live somewhere "
        "else now, count from your own clock."
    )
    if base["own"]:
        named = f", {base['label']}" if base["label"] else ""
        where = (
            f"The clocks are counted from where you live now{named}. The "
            "lines on the map still come from your birth place."
        )
    return section(
        "remote-clock", "When you can talk to each other",
        [
            "Distance on a map is one thing, distance on the clock is another. "
            "For calls, lessons and shared projects, the second one counts. A "
            "working day here means 9 AM to 6 PM on the clock of each place.",
            f"The clocks are those of {facts['book']['today_text']}. Some "
            "countries change to summer time, which can move a time by one "
            f"hour. {where}",
        ],
        table={
            "head": ["City", "Clock there", "Shared hours",
                     f"9 AM there, on the clock of {base['words']}"],
            "rows": rows,
        },
        facts=["Clock times from the official time zone of each city"],
        rewrite=False, found=[found],
        helps=[
            "With few shared hours, voice messages work better than calls. "
            "Nobody has to get up at night for a friendly word.",
        ],
    )


def travel_windows(facts: dict) -> list[str]:
    """Gives the windows for the chapter on journeys from home: the next
    strongest and the quietest stretch. The strongest one stands in the
    answer, the cities asked about and the windows chapter, so it is named
    here only when no other window exists (review: the same dates under 17
    labels read as filler).
    """
    when = []
    for role in roles_of(facts):
        dates = role["stretch"].dates
        if role["role"] == "strongest":
            continue
        if role["role"] in ("quiet", "least"):
            when.append(f"{role['name']}, better for planning: {dates}.")
        else:
            when.append(f"{role['name']} for a journey: {dates}.")
    if not when:
        when = window_dates(facts, "Strongest stretch for a journey:")
    return when


def travel_section(facts: dict) -> dict:
    """Shows how far the cities are from the birth place, and in which way."""
    rows = []
    for item in facts["profiles"]:
        rows.append([
            table_city(item["city"]), theme_list(item["themes"]),
            short_km(item["km"]), compass_word(item["degrees"]),
        ])
    nearest = min(facts["profiles"], key=lambda item: item["km"])
    furthest = max(facts["profiles"], key=lambda item: item["km"])
    base = facts["base"]["words"]
    when = travel_windows(facts)
    return section(
        "remote-travel", "How far your places are",
        [
            "These are the distances over the ground, measured from "
            f"{base}. The direction is the one in which the shortest way "
            "begins. "
            "On a round Earth it can surprise you: the way to a city in the "
            "west may start towards the north.",
            "A near city is easier to test. You can go for a weekend, come "
            "back, and go again in another season. A far one asks for more "
            "thought, and it may first become part of your life through a "
            "screen.",
        ],
        table={
            "head": ["City", "Theme", "Distance", "Direction"], "rows": rows,
        },
        rewrite=False,
        found=[
            f"The nearest is {nearest['city'].full_name}, "
            f"{km_text(nearest['km'])} from {base}. The furthest is "
            f"{furthest['city'].full_name}, {km_text(furthest['km'])} away.",
        ],
        when=when,
        helps=[
            "Before a long trip, spend one evening with people from that city "
            "who live near you. It is the shortest version of the journey.",
        ],
    )


# --- FITS BEST WITH --------------------------------------------------------

def list_rows(facts: dict, pick) -> list[list[str]]:
    """Takes home_rows or far_rows. Gives the table for all three themes."""
    rows = []
    for theme in THEMES:
        for row in pick(facts["themes"][theme]):
            line = row.lines[0]
            rows.append([
                table_city(row.city), THEME_NAMES[theme],
                f"{line_name(line.planet, line.angle)}, {short_km(line.km)}",
                SHORT_REASONS[(line.planet, line.angle)],
            ])
    return rows


def missing_paragraph(facts: dict, name: str) -> str:
    """Takes a theme without a city near home. Says why there is none."""
    theme = facts["themes"][name]
    word = THEME_NAMES[name]
    if theme["reaches_home"]:
        return (
            f"For {word}, a helpful line does reach this region, but a slower "
            "line on the same angle runs too close to it. So no city in or "
            f"near India stays on the list for {word}."
        )
    line = theme["closest_indian"]
    city, km = line["india"]
    text = f"For {word}, none of the lines passes near India or its neighbours."
    if km > TOO_FAR:
        return (
            f"{text} They all run on other sides of the Earth, so your places "
            f"for {word} are further away."
        )
    return (
        f"{text} The Indian city that comes closest is {city.name}, "
        f"{km_text(km)} from your {line_name(line['planet'], line['angle'])}. "
        f"That is too far to count for {word}, and we do not stretch the limit."
    )


def fits_section(facts: dict) -> dict:
    """Lists the cities in and near India, with line, distance and reason."""
    rows = list_rows(facts, home_rows)
    in_india = 0
    near = 0
    paragraphs = [
        "A city gets onto a list when one of the helpful lines passes within "
        "1,100 km. The closer the line, the more points, and some lines give "
        "more than others. If two lines reach the same city, their points "
        "are added. The order within a theme "
        "follows those points, and the table shows the line that gave the "
        "most. When two cities are almost level, the larger one comes first.",
        "Near India means within 4,000 km of Nagpur, in the middle of the "
        "country. That reaches from the Gulf to Singapore.",
    ]
    for name in THEMES:
        in_india += len(facts["themes"][name]["in_india"])
        near += len(facts["themes"][name]["near"])
        if not home_rows(facts["themes"][name]):
            paragraphs.append(missing_paragraph(facts, name))
    heading = "Your places in and near India"
    if not rows:
        # Very rare. The other table is then left out.
        heading = "Your places, all of them further away"
        rows = list_rows(facts, far_rows)
    theme, best = clearest_place(facts)
    found = [
        f"Clearest place of all your lists, for {THEME_NAMES[theme]}: "
        f"{city_and_line(best)}.",
    ]
    # The clearest place may stand in the other table; then the first city
    # of this one is named too, so that the box matches the table below it.
    if rows and not rows[0][0].startswith(best.city.name):
        found.append(f"First in this table: {rows[0][0]}, for {rows[0][1]}.")
    year = facts["book"]["year"]
    most = max(row["score"] for row in year)
    tops = [row["month"] for row in year if row["score"] == most]
    verb = "has" if len(tops) == 1 else "share"
    in_year = (
        f"Within the twelve months from {year[0]['month']}, "
        f"{months_text(tops)} {verb} the most support for a trip."
    )
    if len(tops) == len(year):
        in_year = (
            f"The twelve months from {year[0]['month']} have equal support "
            "for a trip."
        )
    return section(
        "fits", heading, paragraphs,
        table={
            "head": ["City", "For", "Line and distance", "Read as"],
            "rows": rows,
        },
        facts=[
            f"Places on your lists in India: {in_india}",
            f"Places on your lists near India: {near}",
        ],
        rewrite=False,
        found=found,
        # The strongest stretch is not repeated here (see travel_windows);
        # the twelve months are this chapter's own dates.
        when=[in_year],
        helps=[
            "Circle the one city in this table that you could reach by train "
            "or a short flight. It is the easiest one to test.",
        ],
    )


def indian_line_groups(facts: dict) -> list[dict]:
    """Puts each Indian city with the line that is closest to it.

    Gives {"line", "cities": [(name, km)]}, the largest group first. Cities
    without a line within 1,100 km are in no group.
    """
    groups = {}
    for city in indian_cities():
        lines = lines_in_reach(
            lines_near(facts["points"], city.latitude, city.longitude)
        )
        if not lines:
            continue
        key = (lines[0].planet, lines[0].angle)
        if key not in groups:
            groups[key] = {"line": lines[0], "cities": []}
        groups[key]["cities"].append((city.name, lines[0].km))
    rows = list(groups.values())
    for group in rows:
        group["cities"].sort(key=lambda item: item[1])
    rows.sort(key=lambda group: (-len(group["cities"]), group["cities"][0][1]))
    return rows


def indian_cities_section(facts: dict) -> dict:
    """Says for all Indian cities which line speaks for them."""
    groups = indian_line_groups(facts)
    rows = []
    covered = 0
    for group in groups:
        line = group["line"]
        names = []
        for name, _ in group["cities"]:
            names.append(name)
        covered += len(names)
        rows.append([
            join_words(names), table_line(line.planet, line.angle),
            VISITS[line.planet],
        ])
    rest = len(indian_cities()) - covered
    if not rows:
        return section(
            "fits-india", "What each Indian city fits",
            ["No line reaches an Indian city in our list. So you can choose a "
             "city in India for any reason you like, and the map stays out of "
             "it."],
            rewrite=False,
        )
    ending = "Each of the 34 Indian cities in our list has a line in reach."
    if rest == 1:
        ending = "One Indian city in our list has no line in reach."
    elif rest:
        ending = f"{rest} Indian cities in our list have no line in reach."
    group = groups[0]
    found = "Every line over India has only one city closest to it."
    if len(group["cities"]) > 1:
        found = (
            f"The largest group: {len(group['cities'])} of the 34 Indian "
            f"cities stand closest to your {full_line_name(group['line'])}."
        )
    return section(
        "fits-india", "What each Indian city fits",
        [
            "The first table only has cities for work, love and calm. But you "
            "may travel within India for many other reasons. Here every Indian "
            "city of our list stands next to the line that is closest to it, "
            "whichever planet that is.",
            "Where several cities share a line, the one closest to it comes "
            "first. \"A visit that fits\" says what kind of visit goes well "
            "with that planet. "
            f"{ending}",
        ],
        table={
            "head": ["Cities", "Closest line", "A visit that fits"],
            "rows": rows,
        },
        rewrite=False,
        found=[found],
        helps=[
            "Find the city where you live or studied. If the visit that fits "
            "sounds familiar, try another city of the same line next.",
        ],
    )


def also_close_names(facts: dict) -> list[str]:
    """Gives the small places further away that would have stood on a list
    without the size rule, each named once.
    """
    names = []
    for theme in THEMES:
        for row in facts["themes"][theme]["also_close"]:
            if row.city.full_name not in names:
                names.append(row.city.full_name)
    return names


def far_section(facts: dict) -> dict:
    """Lists the cities further away."""
    rows = list_rows(facts, far_rows)
    if not rows:
        return section(
            "fits-far", "Your places further away",
            ["No helpful line of yours passes near a city further away from "
             "India in our list. Your places are the ones in the table above."],
            rewrite=False,
        )
    countries = []
    cities = []
    for theme in THEMES:
        for row in far_rows(facts["themes"][theme]):
            if row.city.name not in cities:
                cities.append(row.city.name)
            if row.city.country not in countries:
                countries.append(row.city.country)
    found = f"{len(cities)} places in {len(countries)} countries."
    if len(cities) == 1:
        found = f"one place, {cities[0]}."
    elif len(countries) == 1:
        found = f"{len(cities)} places, all in {countries[0]}."
    paragraphs = [
        "This table follows the same rules for the rest of the world. No "
        "country appears more than twice in a theme, and two cities of one "
        "theme are at least 300 km apart, so that you see different corners "
        "of the map. It names cities of 500,000 people or more, and national "
        "capitals.",
        "The list is about lines and nothing else. It does not know the "
        "climate, the language, the cost or the entry rules of a place.",
    ]
    also = also_close_names(facts)
    if also:
        paragraphs.append(
            f"Also close to your lines, but smaller: {join_words(also)}."
        )
    return section(
        "fits-far", "Your places further away",
        paragraphs,
        table={
            "head": ["City", "For", "Line and distance", "Read as"],
            "rows": rows,
        },
        facts=[f"Countries in this table: {len(countries)}"],
        rewrite=False,
        found=[f"The table for the rest of the world: {found}"],
    )


# How a slower planet colours a visit.
SLOW_NOTES = {
    "Saturn": "A more serious", "Mars": "A livelier", "Rahu": "An unfamiliar",
}


def theme_mark(line: LineNear) -> str:
    """Takes a line. Gives " (counts for love)" for a helpful line, or ""."""
    theme = theme_of_line(line.planet, line.angle)
    if theme:
        return f" (counts for {THEME_NAMES[theme]})"
    return ""


def profile_card(item: dict, most: int = 4, marks: bool = False) -> dict:
    """Takes a city. Gives its card for the closer look, with up to most
    lines in reach; with marks, each helpful line names its theme.
    """
    city = item["city"]
    at = item["at"]
    clock = f"its clock shows the same time as {at}"
    if item["clock"] > 0:
        clock = f"its clock is {clock_text(item['clock'])} of the one {at}"
    elif item["clock"] < 0:
        clock = f"its clock is {clock_text(item['clock'])} the one {at}"
    lines = lines_in_reach(item["lines"])
    texts = []
    for line in lines[:most]:
        # The city is named, because cities on one meridian can share a
        # line at the same distance, and the line would repeat word for word.
        mark = theme_mark(line) if marks else ""
        texts.append(
            f"{full_line_name(line)}, {short_km(line.km)} from {city.name}: "
            f"{PLANET_WORDS[line.planet]} {ANGLE_WORDS[line.angle]}{mark}"
        )
    count = f"{len(lines)} lines are in reach of {city.name}"
    if len(lines) == 1:
        count = f"Only one line is in reach of {city.name}"
    elif not lines:
        count = f"No line of any planet runs within 1,100 km of {city.name}"
    opening = f"{count}, and {clock}."
    slower = []
    farther = []
    for line in lines:
        if line.planet not in SLOW_NOTES:
            continue
        if line.km <= CLOSE and line.planet not in slower:
            slower.append(line.planet)
        elif line.km > CLOSE and not farther:
            farther.append(line)
    paragraphs = [opening]
    if len(slower) == 1:
        paragraphs.append(
            f"{SLOW_NOTES[slower[0]]} note may be there too, because "
            f"{slower[0]} has a line within 500 km of {city.name} on another "
            "side of life."
        )
    elif slower:
        paragraphs.append(
            f"{join_words(slower)} also have lines within 500 km of "
            f"{city.name}, on other sides of life, so the mood of a visit may "
            "be mixed."
        )
    else:
        no_line = (
            f"No Saturn, Mars, Rahu or Ketu line runs within 500 km of "
            f"{city.name}, so its main theme may come through clearly."
        )
        if farther:
            line = farther[0]
            no_line += (
                f" The {full_line_name(line)} at {km_text(line.km)} is in "
                f"reach but not close; it may add {SLOW_PACE[line.planet]}."
            )
        paragraphs.append(no_line)
    planet = lines[0].planet if lines else ""
    return card(
        city.full_name, paragraphs, tag=theme_list(item["themes"]),
        look="steady" if slower else "good", planet=planet,
        lists=[("Lines in reach", texts)],
    )


def asked_card(facts: dict, item: dict) -> dict:
    """Takes a city the buyer asked about. Gives its card: every line in
    reach with its theme, the slower lines, the way from the town of today
    and the office hours both places share.
    """
    city = item["city"]
    made = profile_card(item, most=len(item["lines"]), marks=True)
    base = facts["base"]["words"]
    # The direction is the one in which the shortest way over the globe
    # sets off, as on the compass drawing.
    made["paragraphs"].append(
        f"{city.name} is {km_text(item['km'])} from {base}; the shortest way "
        f"there sets off to the {compass_word(item['degrees'])}."
    )
    if item["shared"]:
        made["paragraphs"].append(
            f"A working day there, 9 AM to 6 PM, shares "
            f"{hours_text(item['shared'])} with one {item['at']}."
        )
    else:
        made["paragraphs"].append(
            f"A working day there, 9 AM to 6 PM, does not overlap with one "
            f"{item['at']}, so calls fall early or late for one side."
        )
    for theme, line in item["blocked"].items():
        made["paragraphs"].append(
            f"Your {full_line_name(line)} runs {km_text(line.km)} from "
            f"{city.name}, so by the rule of this report it does not stand "
            f"on your {THEME_NAMES[theme]} list."
        )
    return made


def theme_count_words(count: int) -> str:
    """Takes how many cities were asked about. Gives "your three"."""
    return f"your {COUNT_NAMES[count]}"


def asked_theme_lines(facts: dict) -> list[str]:
    """Says, for work, love and calm, which of the cities asked about has a
    line of that theme in reach, and names a close line of no theme (such as
    a Sun rising line, read as being seen). It never says that a city is
    better or worse.
    """
    asked = facts["asked"]
    texts = []
    for theme in THEMES:
        word = THEME_NAMES[theme]
        found = []
        for item in asked:
            for line in lines_in_reach(item["lines"]):
                if theme_of_line(line.planet, line.angle) == theme:
                    found.append((item["city"].name, line))
                    break
        if len(asked) == 1:
            name = asked[0]["city"].name
            if not found:
                texts.append(
                    f"For {word}, {name} has no {word} line within 1,100 km."
                )
                continue
            line = found[0][1]
            texts.append(
                f"For {word}, {name} has your "
                f"{line_name(line.planet, line.angle)} at {km_text(line.km)}, "
                f"{reach_words(line.km)}."
            )
            continue
        yours = theme_count_words(len(asked))
        if not found:
            texts.append(
                f"For {word}, none of {yours} has a {word} line within "
                "1,100 km."
            )
        elif len(found) == 1:
            name, line = found[0]
            texts.append(
                f"For {word}, {name} is the only one of {yours} with a {word} "
                f"line: your {line_name(line.planet, line.angle)} at "
                f"{km_text(line.km)}, {reach_words(line.km)}."
            )
        else:
            parts = []
            for name, line in found:
                parts.append(
                    f"{name} ({line_name(line.planet, line.angle)}, "
                    f"{km_text(line.km)})"
                )
            texts.append(
                f"For {word}, {join_words(parts)} have a {word} line."
            )
    for item in asked:
        for line in lines_in_reach(item["lines"]):
            if line.km > CLOSE:
                break
            if theme_of_line(line.planet, line.angle) or \
                    line.planet in SLOW_NOTES:
                continue
            texts.append(
                f"{item['city'].name} also has your "
                f"{line_name(line.planet, line.angle)} at {km_text(line.km)}, "
                f"read as {PLANET_WORDS[line.planet]} "
                f"{ANGLE_WORDS[line.angle]}; it counts for none of the three "
                "themes."
            )
            break
    return texts


def reach_words(km: float) -> str:
    """Takes a distance. Gives "close" or "in reach but not close"."""
    if rounded_km(km) <= CLOSE:
        return "close"
    return "in reach but not close"


def profiles_section(facts: dict) -> dict:
    """Takes a closer look at the first cities of the lists. A city the
    buyer asked about has its card in the first chapter already.
    """
    cards = []
    most = None
    asked = [item["city"].id for item in facts["asked"]]
    for item in facts["profiles"]:
        if item["city"].id in asked:
            continue
        cards.append(profile_card(item))
        count = len(lines_in_reach(item["lines"]))
        if most is None or count > most[0]:
            most = (count, [item["city"].name])
        elif count == most[0]:
            most[1].append(item["city"].name)
    found = [
        "Your first places are all cities you asked about; their cards "
        "stand in the first chapter.",
    ]
    if most:
        verb = "has" if len(most[1]) == 1 else "have"
        found = [
            f"{join_words(most[1])} {verb} the most lines in reach: {most[0]}."
        ]
    return section(
        "fits-closer", "A closer look at your first places",
        [
            "A city never stands under one line alone. Here you see all lines "
            "that reach the first cities of your lists, also those that gave "
            "no points. Up to four are named, the closest one first.",
            "Read a card like the description of a guest. The first line is "
            "what you notice at the door, and the others show during dinner.",
        ],
        rewrite=False, cards=cards, found=found,
        helps=[
            "Before a visit, choose one line from the card and one thing that "
            "would fit it. Afterwards, check whether it felt that way.",
        ],
    )


# --- How we worked this out ------------------------------------------------

HOW_TRAVEL = (
    "This chapter comes from another tradition than the map. The map is a "
    "modern Western method and has no dates. The dates here are Vedic. They "
    "are read from the houses of journeys, home and distant places, the "
    "running dashas and the slow planets.",
    "Each month gets a score from 0 to 10: up to five points for the links "
    "of the two dasha planets with these houses, up to two for their "
    "strength, and the rest for Jupiter and Saturn in the sky.",
    HOW_NAMED,
)


def name_section() -> dict:
    """Says where the method comes from."""
    return section(
        "method", "Where this method comes from",
        [
            "This modern technique is often called astrocartography. Jim Lewis "
            "from the United States made it popular in the 1970s, when he "
            "began to offer such maps. Others had tried similar ideas before "
            f"him. {SITE_NAME} is not connected with him, his trust or their "
            "products.",
            "It is not part of classical Jyotish. No old Sanskrit text that we "
            "know draws planet lines on a world map, and we do not claim one. "
            "That is why this report carries the label of a modern Western "
            "method.",
            "The meanings follow what several modern authors write about the "
            "ten helpful lines and about Saturn, Mars, Rahu and Ketu. The "
            "other readings join the planet with the line. All sentences are "
            "our own. For Rahu and Ketu we found only one author, so their "
            "lines are the least settled part.",
        ],
        rewrite=False,
    )


def map_method_section() -> dict:
    """Explains the calculation of the lines and the lists."""
    weights = []
    for theme in THEMES:
        for (planet, angle), weight in THEME_LINES[theme].items():
            weights.append([
                line_name(planet, angle), THEME_NAMES[theme], str(weight),
            ])
    return section(
        "method-map", "How the map is calculated",
        [
            "Swiss Ephemeris, the program behind all our charts, gives the "
            "place of each planet in the sky at your birth minute and the turn "
            "of the Earth at that moment. From these two follow the lines. We "
            "use the planet itself, not its degree in the zodiac, and a flat "
            "horizon without air. Our lines were compared with data of NASA's "
            "Jet Propulsion Laboratory.",
            "The zodiac plays no part in this. The lines are the same for the "
            "Vedic and for the Western zodiac, because a planet rises when it "
            "rises, whatever sign we give it.",
            "Each city is measured against each helpful line. A line on top of "
            "the city gives its full points, a line 1,100 km away gives none, "
            "and in between the points fall evenly. The table shows the full "
            "points. They are our own choice, and so is the rule that a slower "
            "line within 500 km takes a city off the list.",
            "The list has 254 cities, 34 of them in India. It covers places to "
            "which people from India often travel, capitals and regions with "
            "few large cities. We left out 25 countries where a journey may be "
            "difficult at present. That is our own cautious choice and no "
            "judgement about their people.",
        ],
        table={"head": ["Line", "Theme", "Full points"], "rows": weights},
        rewrite=False,
    )


def clock_test_section(facts: dict) -> dict:
    """Shows how much the map depends on the birth time."""
    rows = []
    stable = 0
    for item in facts["clock_test"]:
        rows.append([
            f"{item['city'].name} ({THEME_NAMES[item['theme']]})",
            short_km(item["earlier"]), short_km(item["line"].km),
            short_km(item["later"]),
        ])
        if item["earlier"] <= REACH and item["later"] <= REACH:
            stable += 1
    if stable == len(rows):
        words = (
            "All of these first cities stay in reach of their line in both "
            "cases. The main picture of your map would hold."
        )
    else:
        words = (
            f"In both cases {stable} of these {len(rows)} first cities would "
            "stay in reach of their line. So it is worth knowing how exact "
            "your birth time is."
        )
    return section(
        "method-clock", "How much the birth time matters",
        [
            "The Earth turns fast. A birth time that is ten minutes later "
            "moves every line about 280 km to the west at the equator, and "
            "less in the north and south. An earlier time moves it to the "
            "east.",
            "The table shows the first city of each theme, with the distance "
            "to its line if you had been born ten minutes earlier or later "
            f"than the time you gave. {words}",
        ],
        table={
            "head": ["City", "10 minutes earlier", "Your time",
                     "10 minutes later"],
            "rows": rows,
        },
        rewrite=False,
    )


def vedic_method_section() -> dict:
    """Names the sources of the Vedic part."""
    return section(
        "method-vedic", "Where the dates come from",
        [
            "The dates use the 3rd, 4th, 9th and 12th houses. Brihat Parashara "
            "Hora Shastra names journeys under the 3rd house (11.4), land, "
            "buildings and vehicles under the 4th (11.5), visits to holy "
            "places under the 9th (11.10) and expenses under the 12th (11.13).",
            "Reading the 9th house for all long journeys and the 12th for "
            "distant places is common practice today, not a verse. The same "
            "text also links travel with the 7th house and life abroad with "
            "the 10th (11.8 and 11.11). We kept to the four houses that are "
            "used most for this question now.",
            "The Moon as the planet of movement and Rahu as the planet of "
            "foreign places are modern habits too. Jupiter and Saturn are "
            "counted from the Moon as in Phaladeepika 26.2 and 26.22-23. The "
            "points for each rule are our own weighting.",
            "Putting the Vedic dates of a planet next to its line on the map, "
            "as some boxes in this report do, is our own modern idea. Neither "
            "tradition has a rule for it.",
            "The five signs for life abroad are counted in our own modern "
            "way. A dasha lord is linked with the 9th or 12th house when it "
            "rules that house, sits in it, sits in one sign with its lord or "
            "aspects it. Rahu and Ketu rule no sign and cast no aspect in "
            "this count. Naming each house of the year ahead as a side of "
            "travel is our own wording too.",
        ],
        rewrite=False,
    )


def limits_section() -> dict:
    """Says what the report cannot do."""
    return section(
        "method-limits", "What this report cannot tell you",
        [
            "Use this as one idea among many. Work, visas, family and cost "
            "matter more than any line on a map. This report gives no advice "
            "on immigration, property or money, and nothing in it says that "
            "you would do better or worse in a certain country.",
            "It also says nothing about the safety of a place. Please read the "
            "current travel information of your government before a journey.",
            "The map shows coasts from Natural Earth, which is in the public "
            "domain, and no borders. Names and positions of the cities come "
            "from GeoNames. Small islands are missing on the drawing, so a "
            "point may seem to lie in the sea.",
        ],
        rewrite=False,
    )


# --- The whole report ------------------------------------------------------

def hubs_point(facts: dict) -> str:
    """Gives the key point about the cities the buyer asked about, or else
    about the hubs. It stays one sentence of at most 120 characters.
    """
    asked = facts["asked"]
    if asked:
        with_line = in_reach_names(asked)
        without = [
            item["city"].name for item in asked
            if item["city"].name not in with_line
        ]
        if not with_line:
            return (
                f"Of the cities you asked about, none has a helpful line "
                f"within 1,100 km: {join_words(without)}."
            )
        # The theme of each city first: it answers "which one for work?".
        parts = []
        for item in asked:
            helpful = item["helpful"]
            if helpful.km <= REACH:
                parts.append(
                    f"{item['city'].name} for {THEME_NAMES[item['theme']]} "
                    f"({short_km(helpful.km)})"
                )
        text = f"Your cities with a helpful line: {join_words(parts)}"
        if without:
            text += f"; none for {join_words(without)}"
        if len(text) < 119:
            return f"{text}."
        verb = "has" if len(with_line) == 1 else "have"
        text = (
            f"Of the cities you asked about, {join_words(with_line)} {verb} "
            "a helpful line within reach"
        )
        if without:
            other = "has" if len(without) == 1 else "have"
            text += f", and {join_words(without)} {other} none"
        if len(text) < 119:
            return f"{text}."
        return (
            "Your cities with a helpful line within reach: "
            f"{join_words(with_line)}."
        )
    reached = in_reach_names(facts["hubs"])
    if not reached:
        return (
            f"Not one of the {len(facts['hubs'])} hubs in this report, such as "
            "Dubai or London, has a helpful line within 1,100 km."
        )
    # Those that keep their place on a list are named first.
    clear, off = reach_groups(facts["hubs"])
    verb = "has" if len(reached) == 1 else "have"
    return (
        f"Of the hubs you may be weighing, {some_names(clear + off, 3)} "
        f"{verb} a helpful line within reach."
    )


def key_points(facts: dict) -> list[str]:
    """Takes the facts. Gives the report in four to six short lines: the signs
    for life abroad, the hubs or the asked cities, the first big city of each
    theme, the strongest stretch, and, if there is room, a new mahadasha or
    the coming twelve months.
    """
    count = facts["abroad"]["count"]
    verb = "is" if count < 2 else "are"
    points = [
        f"{OF_FIVE_SIGNS[count]} for a life abroad {verb} present in your "
        "chart.",
        hubs_point(facts),
    ]
    for theme in THEMES:
        home = first_big(home_rows(facts["themes"][theme]))
        far = first_big(far_rows(facts["themes"][theme]))
        parts = []
        if home:
            parts.append(f"{home.city.name} (in or near India)")
        if far:
            parts.append(f"{far.city.name} (further away)")
        if parts:
            points.append(
                f"{capital(THEME_NAMES[theme])}: {join_words(parts)}."
            )
    book = facts["book"]
    timing = book["timing"]
    best = timing.best
    line = f"Strongest stretch for travel, from the Vedic part: {best.dates}"
    age = age_text(book, best.start)
    if age:
        line += f", from {age}"
    # An open stretch is said here, in the same line. The line of the coming
    # year would only say it again (review: two key points with the same
    # dates), and the page of the key points keeps room for the world map.
    is_open = best.start - book["today"] <= 0
    if is_open:
        line += "; it is open now"
    points.append(f"{line}.")
    if len(points) >= MOST_POINTS:
        return points
    changes = maha_change_points(book)
    if changes:
        points.append(changes[0])
    elif not strongest_is_soon(timing, book["today"]) or len(points) < 4:
        coming = next_year_line(
            timing, book["today"], book, TOPIC.names, short=True
        )
        # A key point is one line of at most 120 characters; a longer line
        # of the coming year is left to the windows chapter.
        if best.dates not in coming and len(coming) <= 120:
            points.append(coming)
    return points


def focus_planets(facts: dict) -> list[dict]:
    """Takes the facts. Gives the planets to mark in the birth chart."""
    candidates = []
    for theme in THEMES:
        candidates.append((
            first_planet(facts["themes"][theme]),
            f"leads your list for {THEME_NAMES[theme]}",
        ))
    candidates.append((
        facts["ninth_lord"], "rules your 9th house of long journeys",
    ))
    # When one planet leads every list and rules the 9th, these two keep
    # the chart from marking it alone.
    candidates.append((
        facts["twelfth_lord"], "rules your 12th house of distant places",
    ))
    running = facts["book"]["running"]
    if running:
        candidates.append((running[0]["lord"], "runs your mahadasha now"))
    return pick_focus(candidates)


# --- The shared chapters, made shorter for travel --------------------------

def travel_date_line(facts: dict, item: dict) -> str:
    """Takes a day of the year ahead. Gives it as one line in the words of
    travel: the house it falls in, named as a side of travel.

    The short dasha periods keep the line of the shared chapter, which
    already uses the travel roles.
    """
    if item["kind"] == "dasha":
        return date_line(facts["book"], item)
    date = item["date"]
    house = item["house"]
    place = f"{sign_name(item['sign'])}, your {ordinal(house)} house"
    travel = TRAVEL_AREAS[house]
    if item["kind"] == "moon":
        if item["moon"] == "new moon":
            return (
                f"{date}, new moon in {place}: a quiet point to begin "
                f"something small for {travel}."
            )
        return (
            f"{date}, full moon in {place}: plans for {travel} tend to show "
            "results."
        )
    subject = with_the(item["planet"])
    if item["kind"] == "turns":
        if item["backwards"]:
            return (
                f"{date}, {subject} turns retrograde in {place}: check plans "
                f"for {travel} twice."
            )
        return (
            f"{date}, {subject} moves forward again in {place}: held-up "
            f"plans for {travel} may start to move."
        )
    step = PLANET_STEPS.get(item["planet"], "slow work on")
    return (
        f"{date}, {subject} {item['words']} {place}: {step} {travel}."
    )


def travel_dates(facts: dict, sections: list[dict]) -> None:
    """Writes the days of the year ahead in the words of travel, in the
    month cards of the shared year chapter.
    """
    rows = facts["book"]["year"]
    for item in sections:
        if item["id"] != "year-months":
            continue
        for one_card, row in zip(item["cards"], rows):
            if not row["dates"]:
                continue
            for named in one_card["lists"]:
                if named["name"] == "Dates that matter":
                    named["items"] = [
                        travel_date_line(facts, day) for day in row["dates"]
                    ]


def travel_proof(facts: dict, sections: list[dict]) -> None:
    """Rewrites the "From your chart" lines of the windows chapter about the
    dasha lords of today with the test of "The five signs, one by one"
    (travel_link) where the shared line finds no link, so that the two
    chapters never disagree. The new line names the end of the period.
    """
    links = facts["travel_links"]
    for item in sections:
        if item["id"] != "when":
            continue
        for row in facts["book"]["running"][:2]:
            lord = row["lord"]
            start = f"{lord}, {row['name'].lower()} lord now, "
            how = links.get(lord, "")
            for place, line in enumerate(item["facts"]):
                if not line.startswith(start) or not how:
                    continue
                if "no direct link" not in line and NO_POINTS not in line:
                    continue
                item["facts"][place] = (
                    f"{lord}, {row['name'].lower()} lord until {row['end']}, "
                    f"{how}"
                )


def travel_foundations(facts: dict, sections: list[dict]) -> list[dict]:
    """Takes the lagna and Moon sections of the shared chapter. Gives them
    short and about travel: the rising sign keeps its first line, how it
    tends to settle into a new place and where its lord sits; the Moon star
    keeps how it tends to meet a new city and why the dates count from it.
    The general personality texts, which the career book shares, are left
    out (review: lagna and Moon read like the career report).
    """
    book = facts["book"]
    for item in sections:
        if item["id"] == "lagna":
            element = SIGNS.index(book["lagna_sign"]) % 4
            lord = book["lagna_lord"]
            house = book["lagna_lord_house"]
            item["paragraphs"] = [
                f"{sign_name(book['lagna_sign'])} is one of the "
                f"{ELEMENTS[element]} signs. {SETTLE_LAGNA[element]}",
                f"The lord of your lagna, {with_the(lord)}, sits in your "
                f"{ordinal(house)} house, which this book reads for "
                f"{TRAVEL_AREAS[house]}.",
            ]
            item["helps"] = [SETTLE_HELPS["lagna"]]
        elif item["id"] == "moon":
            element = SIGNS.index(book["moon"]["sign"]) % 4
            counted = [
                text for text in item["paragraphs"]
                if "counted from your Moon star" in text
            ]
            item["paragraphs"] = [
                f"{sign_name(book['moon']['sign'])} is one of the "
                f"{ELEMENTS[element]} signs. {SETTLE_MOON[element]}",
                *counted,
            ]
            item["helps"] = [SETTLE_HELPS["moon"]]
    return sections


def travel_only(sections: list[dict]) -> list[dict]:
    """Takes the planet and house chapters. Gives them made short for this
    book: each planet keeps why it counts for travel and its dates, each
    house its travel sentence and its points. The general readings of the
    shared tables, and the D9 section, are left out (PLAN, R-places 9).
    """
    kept = []
    for item in sections:
        if item["id"] == "d9":
            continue
        if item["id"].startswith("planet-"):
            name = item["id"].split("-", 1)[1].capitalize()
            why = item["found"][-1]
            if why.startswith("It "):
                why = f"{start_with_the(name)} {why[3:]}"
            item["paragraphs"] = [why]
            item["found"] = item["found"][:1]
            item["helps"] = [
                f"Note the dates of {with_the(name)} below, and plan one "
                "journey or visit around them.",
            ]
        elif item["id"].startswith("house-"):
            number = int(item["id"].split("-", 1)[1])
            item["paragraphs"] = [item["paragraphs"][0],
                                  item["paragraphs"][-1]]
            item["helps"] = [HOUSE_HELPS[number]]
        kept.append(item)
    return kept


def build_text(facts: dict) -> dict:
    """Takes the facts. Gives the top box, key points, drawings and sections."""
    shared, drawings = shared_chapters(facts["book"], HOW_TRAVEL)
    # The D9 drawing goes with its section, which this book leaves out.
    drawings = [item for item in drawings if item["after"] != "d9"]
    answer = [
        answer_section(facts), abroad_section(facts), periods_section(facts),
    ]
    if facts["asked"]:
        answer.append(asked_section(facts))
    answer.append(hubs_section(facts))
    across = [map_section(facts), read_map_section()]
    for theme in THEMES:
        across.append(theme_section(facts, theme))
        across.append(line_cities_section(facts, theme))
        drawings.append(theme_scene(facts, theme))
    across += [home_section(facts), india_section(facts)]
    date_once(across, facts, "Vedic dates for a longer trip:")
    drawings += [sky_scene(facts), india_scene(facts)]

    slower = [slow_section(facts)]
    for planet in ("Saturn", "Mars", "Rahu"):
        slower.append(slow_planet_section(facts, planet))
        drawings.append(slow_scene(facts, planet, f"slow-{planet.lower()}"))
    slower.append(left_out_section(facts))
    date_once(slower, facts, "Vedic dates for a slower kind of journey:")

    remote = [
        remote_section(facts), ideas_section(facts), clock_section(facts),
        travel_section(facts),
    ]
    drawings += [clock_scene(facts), compass_scene(facts), fits_scene(facts)]
    fits = [fits_section(facts), indian_cities_section(facts)]
    if has_home_rows(facts):
        fits.append(far_section(facts))
    fits.append(profiles_section(facts))
    method = [
        name_section(), map_method_section(), clock_test_section(facts),
        vedic_method_section(), limits_section(),
    ]

    sections = [
        *chapter("Your answer", answer),
        *travel_foundations(facts, shared["foundations"]),
        *chapter("Your lines across the world", across),
        *chapter("Lines to take more slowly", slower),
        *chapter("Using a place without moving there", remote),
        *chapter(TRAVEL_DATES, shared["when"]), *chapter(FITS, fits),
        *travel_only(shared["planets"]), *travel_only(shared["houses"]),
        *shared["year"], *shared["questions"],
        *remedies_chapter("places", facts["book"]),
        *chapter(f"All {len(facts['atlas']['rows'])} cities",
                 [atlas_section(facts)]),
        *chapter("How we worked this out", method),
    ]
    travel_dates(facts, sections)
    travel_proof(facts, sections)
    # The lines come from the exact birth time and place, so no section goes
    # to an AI service. The whole report keeps its standard wording.
    for item in sections:
        item["rewrite"] = False
    count = facts["abroad"]["count"]
    return {
        "highlight": {
            "small": "Your signs for a life abroad",
            "big": OF_FIVE_SIGNS[count],
            "note": abroad_reading(count, ABROAD_SHORT),
        },
        "key_points": key_points(facts),
        "focus": focus_planets(facts),
        "graphic": main_scene(facts),
        "more_graphics": drawings,
        "sections": sections,
    }


REPORT = ReportType(
    id="places",
    icon="globe",
    title="Will I Settle Abroad? Report",
    subtitle="Your chart on life abroad, the cities that suit you and your "
             "travel dates",
    group="Self & Destiny",
    promise="Your signs for a life abroad, your cities and your travel dates.",
    details="The five signs for a life abroad, one by one, and the dasha "
            "periods of the next five years that are linked with distant "
            "places. Then a world map of your birth minute, known as "
            "astrocartography, with cities in India, near it and far away "
            "for work, love and calm. Many charts have no line close to "
            "India for one theme or more: the report then names places "
            "further away. A chapter on travel shows your windows for "
            "journeys.",
    calculated="the signs and periods for a life abroad, the lines of the "
               "planets on the world map, the distance from "
               "each city to them, the order of the cities, and the dasha "
               "periods and transits behind the travel dates",
    calculate=calculate,
    build_text=build_text,
    full_price=MAIN_PRICE,
    method_label="Partly a modern Western method",
    method_note="The signs for a life abroad and all dates are Vedic; "
                "counting the signs is modern practice. The map is "
                "astrocartography, a modern Western method that Jim Lewis "
                "made popular in the 1970s. It is not classical Jyotish. "
                f"{SITE_NAME} is not connected with Jim Lewis or his trust.",
    charts=("d1",),
    pages=66,  # the median of 9 random charts; the sample has 67
    graphics=20,
    inside=(
        "The five signs for a life abroad, each with its reason",
        "Your dasha periods linked with distant places, with dates",
        "Dubai, London, Toronto and 12 more cities Indians often move to, "
        "and the cities you ask about",
        "Travel windows for five years, from Vedic dashas",
        "An animated world map with cities for work, love and calm",
    ),
    # Both answers choose fixed wording only and never reach the AI service.
    asks=("cities", "lives_in"),
)
