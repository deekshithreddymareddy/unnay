"""The drawings that all paid reports share.

Each function takes calculated facts and gives one drawing (see drawing.py).
"after" is always the id of the section in which the drawing stands. The same
numbers are in the text of that section too, so nobody needs the drawing.
"""

from ..constants import NAKSHATRAS, RASHIS, SIGNS
from ..drawing import Scene, point_at
from ..spouse_timing import Month, ordinal

LEFT = 10  # the free room at both sides of a drawing
ROOM = 300  # between them
# How a month with a certain support is filled, on the absolute scale.
LEVEL_LOOKS = {"good": "ink", "steady": "field", "careful": "open"}
LEVEL_WORDS = {"good": "supportive", "steady": "steady", "careful": "slower"}
# How a month of each band is filled: stronger, ordinary or quieter for this
# person (timing_words.py). Notes call them filled, grey and empty.
BAND_FILLS = {"stronger": "ink", "ordinary": "field", "quieter": "open"}
BAND_WORDS = {"stronger": "stronger", "ordinary": "ordinary",
              "quieter": "quieter"}
# How the box of each named window is filled on the timeline.
ROLE_FILLS = {"strongest": "marigold", "another": "pale", "quiet": "soft",
              "least": "soft"}
# Short planet names that fit next to a planet picture at size 13.
SHORT_PLANETS = {
    "Sun": "Su", "Moon": "Mo", "Mars": "Ma", "Mercury": "Me", "Jupiter": "Ju",
    "Venus": "Ve", "Saturn": "Sa", "Rahu": "Ra", "Ketu": "Ke",
}
# An antardasha cell at least this wide gets the short name of its planet.
NAME_CELL = 22
# The window labels over the timeline: a generous width of one bold letter
# of size 13, and the free room between two labels.
LABEL_LETTER = 8.2
LABEL_GAP = 6
SHORT_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep",
                "Oct", "Nov", "Dec")
# The strength drawing: the numbers on the petals are at least this far from
# the middle, so that two numbers side by side never touch.
NUMBER_RADIUS = 34
# The star drawing: planets stand on two circles outside the ring. Two planets
# next to each other are at least PLANET_SPACE degrees apart, and two that are
# closer than SAME_CIRCLE_SPACE stand on different circles.
PLANET_CIRCLES = (126, 144)
PLANET_SPACE = 6
SAME_CIRCLE_SPACE = 12
# The slope drawing: the middle of each side, the places of up to four
# planets on one line around it, and the room on that line for more.
SLOPE_MIDDLES = {"first": 146, "second": 272}
SLOPE_SHIFTS = (0, -21, 21, -42)
SLOPE_WIDTHS = {"first": (104, 188), "second": (230, 306)}
SLOPE_STEP = 21
SLOPE_PLANET = 22  # the size of a planet
SLOPE_ROW = 36  # between two lines, with room for the short names
SLOPE_NAME_ROOM = 20  # the least room for a short name


def step_for(place: float, places: float) -> int:
    """Takes a place in a row. Gives its step, so that a row fills in turn."""
    return round(place * 10 / max(places, 1))


# --- Dates -----------------------------------------------------------------

def band_legend(names=None) -> list[tuple[str, str]]:
    """Gives the legend of the bars that are coloured by band: stronger,
    ordinary and quieter months for this person. names is a WindowNames.
    """
    words = BAND_WORDS
    if names is not None:
        words = names.bands
    return [
        (BAND_FILLS["stronger"], f"Your {words['stronger']} months"),
        (BAND_FILLS["ordinary"], f"{words['ordinary'].capitalize()} months"),
        (BAND_FILLS["quieter"], f"{words['quieter'].capitalize()} months"),
    ]


def level_legend() -> list[tuple[str, str]]:
    """Gives the legend of bars coloured by the absolute levels."""
    return [
        (LEVEL_LOOKS["good"], "Supportive months"),
        (LEVEL_LOOKS["steady"], "Steady months"),
        (LEVEL_LOOKS["careful"], "Slower months"),
    ]


def spread_labels(wanted: list[tuple[float, float]]) -> list[float]:
    """Takes labels in one row as (wanted middle, width), left to right.

    Gives their middles, moved apart so that two labels keep LABEL_GAP
    between them, and all stay inside the drawing.
    """
    lowest = LEFT
    highest = LEFT + ROOM
    middles = []
    for number, (middle, width) in enumerate(wanted):
        least = lowest + width / 2
        if number:
            before = middles[-1] + wanted[number - 1][1] / 2
            least = max(least, before + LABEL_GAP + width / 2)
        middles.append(max(middle, least))
    for number in range(len(wanted) - 1, -1, -1):
        width = wanted[number][1]
        most = highest - width / 2
        if number < len(wanted) - 1:
            after = middles[number + 1] - wanted[number + 1][1] / 2
            most = min(most, after - LABEL_GAP - width / 2)
        middles[number] = min(middles[number], most)
    return middles


def label_width(words: str) -> float:
    """Gives a generous width of a bold label of size 13."""
    return len(words) * LABEL_LETTER


def plain_roles(timing) -> list[dict]:
    """Takes a timing. Gives its three windows as roles, for callers that
    do not pass the named windows of timing_words.
    """
    return [
        {"role": "strongest", "label": "Strongest",
         "name": "Strongest stretch", "note": "", "stretch": timing.best},
        {"role": "another", "label": "Next",
         "name": "Next strongest stretch", "note": "",
         "stretch": timing.second},
        {"role": "quiet", "label": "Quietest", "name": "Quietest stretch",
         "note": "", "stretch": timing.careful},
    ]


def role_text(role: dict) -> str:
    """Takes a window role. Gives its full name for a legend or alt text."""
    if role.get("note"):
        return f"{role['name']} ({role['note']})"
    return role["name"]


def timeline_scene(
    after: str, topic: str, timing, periods: list[dict], today: Month,
    roles: list[dict] | None = None, bands: list[str] | None = None,
    marks: list[dict] | None = None, names=None,
) -> dict:
    """Draws all months with their support, the windows and the antardashas.

    timing is a Timing. periods are the antardashas: {"lord", "first", "last"}
    with places in the list of months. roles are the named windows of
    timing_words.window_roles; bands colour each bar by the band of its month
    for this person. marks are new mahadashas: {"lord", "place"}. Without
    roles and bands, the three windows of the timing and the absolute levels
    are drawn.
    """
    count = len(timing.months)
    wide = ROOM / count
    floor = 142
    top = floor + 32
    marks = [mark for mark in marks or [] if 0 <= mark["place"] < count]
    named = []
    for period in periods:
        length = (period["last"] - period["first"] + 1) * wide
        if length >= NAME_CELL:
            named.append(period)
    height = top + 28 + (22 if named else 0) + 18 * len(marks) + 8
    scene = Scene(max(height, 236))
    if roles is None:
        roles = plain_roles(timing)
    labels = []
    for role in roles:
        stretch = role["stretch"]
        x = LEFT + stretch.first * wide
        step = 6 if role["role"] in ("quiet", "least") else 4
        scene.box(x, 30, stretch.length * wide, floor - 30,
                  ROLE_FILLS[role["role"]], 3, "fade", step)
        labels.append((x + stretch.length * wide / 2, role["label"]))
    labels.sort()
    middles = spread_labels(
        [(middle, label_width(words)) for middle, words in labels]
    )
    for middle, (_, words) in zip(middles, labels):
        scene.words(middle, 24, words, look="text", bold=True, move="fade",
                    step=4)
    for place, item in enumerate(timing.months):
        tall = max(item.score * 9.5, 2)
        look = LEVEL_LOOKS[item.level]
        if bands is not None:
            look = BAND_FILLS[bands[place]]
        scene.box(
            LEFT + place * wide + 0.5, floor - tall, wide - 1, tall,
            look, 0, "rise", step_for(place, count),
        )
    scene.line(LEFT, floor, LEFT + ROOM, floor, "line-ink", 1.5)

    for place, item in enumerate(timing.months):
        if item.month.month != 1:
            continue
        x = LEFT + place * wide
        scene.line(x, floor, x, floor + 8, "line-ink", 1)
        if count - place >= 8:
            scene.words(x + 3, floor + 15, str(item.month.year), look="muted",
                        side="start")

    for mark in marks:
        x = LEFT + mark["place"] * wide
        scene.line(x, 30, x, top + 28, "line-dots", 1.5, "trace", 2)

    place = today - timing.months[0].month
    x = LEFT + max(place, 0) * wide + 1
    scene.line(x, 12, x, floor + 26, "line-red", 2, "trace", 0)

    for period in periods:
        x = LEFT + period["first"] * wide
        length = (period["last"] - period["first"] + 1) * wide
        scene.box(x + 0.5, top, length - 1, 28, "pale", 4, "stretch",
                  step_for(period["first"], count))
        if length >= 22:
            scene.planet(period["lord"], x + length / 2, top + 14, 20,
                         "pop", step_for(period["first"], count) + 1)
        if period in named:
            scene.words(x + length / 2, top + 44, SHORT_PLANETS[period["lord"]],
                        look="muted")
    below = top + 28 + (22 if named else 0)
    for number, mark in enumerate(marks):
        x = LEFT + mark["place"] * wide
        first = timing.months[mark["place"]].month
        words = (
            f"{mark['lord']} mahadasha from "
            f"{SHORT_MONTHS[first.month - 1]} {first.year}"
        )
        side = "start" if x < LEFT + ROOM / 2 else "end"
        scene.words(x, below + 16 + number * 18, words, look="muted",
                    side=side)
    lords = []
    for period in periods:
        lords.append(period["lord"])
    legend = band_legend(names) if bands is not None else level_legend()
    texts = []
    for role in sorted(roles, key=lambda role: role["stretch"].first):
        legend.append((ROLE_FILLS[role["role"]], role_text(role)))
        texts.append(f"{role_text(role)} {role['stretch'].dates}")
    legend.append(("line-red", "Today"))
    if marks:
        legend.append(("line-dots", "A new mahadasha begins"))
    note = (
        f"Each bar is one month from {timing.months[0].month} to "
        f"{timing.months[-1].month}; its height is the score. Filled bars are "
        "your stronger months, grey bars ordinary and empty bars quieter. "
        "The pictures below are the antardashas."
    )
    if bands is None:
        note = (
            f"Each bar is one month from {timing.months[0].month} to "
            f"{timing.months[-1].month}. Filled bars are supportive, grey bars "
            "are steady and empty bars are slower. The pictures below are the "
            "antardashas."
        )
    return scene.finish(
        after, f"Your {topic} timeline", note,
        f"{'. '.join(texts)}. " + lords_text(lords), legend,
    )


def lords_text(lords: list) -> str:
    """Takes the lords of the antardashas. Gives the last line of the alt text."""
    if not lords:
        return ("No antardasha runs in these months, because the 120-year "
                "cycle of dashas is complete.")
    return f"Antardashas in order: {', '.join(lords)}."


def ladder_scene(after: str, periods: list[dict]) -> dict:
    """Draws the three running dashas as bars, filled up to today.

    periods: {"name": "Mahadasha", "lord", "start", "end", "share"}, where
    share says how much of it is over, from 0 to 1.
    """
    scene = Scene(len(periods) * 68 + 4)
    texts = []
    for number, period in enumerate(periods):
        top = number * 68
        scene.planet(period["lord"], 30, top + 34, 42, "pop", number * 3)
        scene.words(62, top + 20, f"{period['name']}: {period['lord']}",
                    15, bold=True, side="start")
        scene.box(62, top + 28, 248, 12, "field", 6)
        done = max(period["share"], 0.01) * 248
        scene.box(62, top + 28, done, 12, "ink", 6, "stretch", number * 3)
        scene.circle(62 + done, top + 34, 8, "red", 1, "pop", number * 3 + 3)
        scene.words(62, top + 57, period["start"], look="muted", side="start")
        scene.words(310, top + 57, period["end"], look="muted", side="end")
        texts.append(
            f"{period['name']} of {period['lord']} from {period['start']} to "
            f"{period['end']}, {round(period['share'] * 100)}% over"
        )
    return scene.finish(
        after, "Where you are now",
        "The long, the middle and the short period. The red point is today.",
        f"{'. '.join(texts)}.",
    )


def tracks_scene(after: str, months: int, first: Month, rows: list[dict]) -> dict:
    """Draws the paths of the slow planets through the signs.

    rows: {"planet", "stays": [{"from", "to", "sign", "effect", "words"}]},
    where from and to are months after the first one, with parts of a month,
    and effect is "helps", "slows" or "neutral".
    """
    looks = {"helps": "marigold", "neutral": "field", "slows": "pale"}
    start = 46
    room = 264
    scene = Scene(len(rows) * 46 + 26)
    texts = []
    for number, row in enumerate(rows):
        top = 6 + number * 46
        scene.planet(row["planet"], 22, top + 16, 32, "pop", number)
        for stay in row["stays"]:
            x = start + stay["from"] / months * room
            wide = (stay["to"] - stay["from"]) / months * room
            step = step_for(stay["from"], months)
            scene.box(x + 0.5, top, wide - 1, 32, looks[stay["effect"]], 4,
                      "stretch", step)
            if wide >= 20:
                scene.sign(stay["sign"], x + wide / 2, top + 16, 18,
                           "line-ink", "fade", step + 1)
            texts.append(stay["words"])
    bottom = len(rows) * 46 + 6
    for offset in range(months):
        month = first + offset
        if month.month != 1:
            continue
        x = start + offset / months * room
        scene.line(x, 4, x, bottom + 2, "line-dots", 1.5)
        if months - offset >= 8:
            scene.words(x + 3, bottom + 12, str(month.year), look="muted",
                        side="start")
    return scene.finish(
        after, "The slow planets in your sky",
        "Which sign each planet passes through, and for how long.",
        f"{'. '.join(texts)}.",
        [
            (looks["helps"], "A helpful place from your Moon"),
            (looks["neutral"], "A neutral place"),
            (looks["slows"], "A slower place"),
            ("line-dots", "The start of a year"),
        ],
    )


def year_scene(
    after: str, topic: str, rows: list[dict], names=None
) -> dict:
    """Draws the next twelve months: support, the Sun's sign and the dates.

    rows: {"month": Month, "score", "level", "sign", "days": [5, 17]}, and
    "band" to colour a bar by the band of its month for this person. names
    is the WindowNames of the book, for the legend.
    """
    scene = Scene(202)
    floor = 116
    wide = ROOM / 12
    texts = []
    by_band = all("band" in row for row in rows)
    for number, row in enumerate(rows):
        x = LEFT + number * wide
        tall = max(row["score"] * 10, 3)
        look = LEVEL_LOOKS[row["level"]]
        if by_band:
            look = BAND_FILLS[row["band"]]
        scene.box(x + 2, 12, wide - 4, floor - 12, "paper", 4)
        scene.box(x + 2, floor - tall, wide - 4, tall, look, 4, "rise",
                  number)
        name = SHORT_MONTHS[row["month"].month - 1]
        scene.words(x + wide / 2, floor + 16, name[0], bold=True)
        scene.sign(row["sign"], x + wide / 2, floor + 32, 17, "line-red",
                   "fade", number)
        scene.line(x + wide / 2, floor + 48, x + wide / 2, floor + 78,
                   "line-soft", 1.5)
        for day in row["days"]:
            scene.circle(x + wide / 2, floor + 48 + day, 3, "marigold", 1,
                         "pop", number)
        texts.append(f"{row['month']}: {row['score']} of 10")
    legend = band_legend(names) if by_band else level_legend()
    legend.append(("marigold", "Days that matter, from the 1st down"))
    return scene.finish(
        after, "Twelve months at a glance",
        f"The height shows the support for your {topic}. Below it is the sign "
        "that the Sun enters in that month.",
        f"{'. '.join(texts)}.", legend,
    )


# --- The birth chart -------------------------------------------------------

def strength_scene(after: str, scores: list[dict], marked: list[str]) -> dict:
    """Draws the seven planets as petals: the longer, the stronger.

    scores: {"name", "total", "total_text"}. marked are the planets that count
    most in this report. Each planet has its short name outside it.
    """
    scene = Scene(306)
    x, y = 160, 160
    lowest = -8
    highest = 14
    for radius in (48, 76, 104):
        scene.circle(x, y, radius, "line-soft", 1)
    texts = []
    for number, score in enumerate(scores):
        angle = number * 360 / len(scores)
        share = (score["total"] - lowest) / (highest - lowest)
        outer = 24 + 80 * min(max(share, 0.04), 1)
        look = "field"
        if score["name"] in marked:
            look = "marigold"
        scene.ring(x, y, 20, outer, angle - 21, angle + 21, look, "fade",
                   number)
        point = point_at(x, y, 122, angle)
        scene.planet(score["name"], point[0], point[1], 30, "pop", number)
        label = point_at(x, y, 148, angle)
        scene.words(label[0], label[1] + 5, SHORT_PLANETS[score["name"]],
                    look="muted", move="fade", step=number)
        # The number stands near the end of its petal. A very short petal
        # would put it close to the middle, on top of the number beside it,
        # so it never stands closer to the middle than NUMBER_RADIUS.
        inner = point_at(x, y, max(outer - 13, NUMBER_RADIUS), angle)
        scene.words(inner[0], inner[1] + 5, score["total_text"], bold=True)
        texts.append(f"{score['name']} {score['total_text']}")
    return scene.finish(
        after, "How strong your planets are",
        "The numbers come from sign, house, direction, D9 and closeness to the "
        "Sun. Yellow marks the planets behind this report.",
        f"Points: {', '.join(texts)}.",
        [("marigold", "A planet behind this report"),
         ("field", "Another planet")],
    )


def houses_scene(after: str, rows: list[dict], marked: list[int]) -> dict:
    """Draws the points of the twelve houses as a wheel.

    rows: {"house", "points", "sign"} in the order of the houses, from the
    sarvashtakavarga. marked are the houses of the topic.
    """
    scene = Scene(300)
    x, y = 160, 150
    texts = []
    for row in rows:
        start = (row["house"] - 1) * 30 - 15
        share = min(max((row["points"] - 14) / 30, 0.08), 1)
        outer = 44 + 72 * share
        look = "field"
        if row["house"] in marked:
            look = "marigold"
        scene.ring(x, y, 40, outer, start + 1, start + 29, look, "fade",
                   row["house"] - 1)
        point = point_at(x, y, 132, start + 15)
        scene.words(point[0], point[1] + 5, ordinal(row["house"]),
                    bold=row["house"] in marked,
                    look="text" if row["house"] in marked else "muted")
        inner = point_at(x, y, 56, start + 15)
        scene.words(inner[0], inner[1] + 5, str(row["points"]),
                    bold=row["house"] in marked)
        texts.append(f"{ordinal(row['house'])} house {row['points']}")
    scene.circle(x, y, 38, "line-ink", 1.5, "trace")
    scene.words(x, y - 2, "average", look="muted")
    scene.words(x, y + 15, "28", 16, bold=True)
    return scene.finish(
        after, "The points of your twelve houses",
        "Sarvashtakavarga points. Yellow marks the houses of this report.",
        f"{', '.join(texts)}.",
    )


def longitude_of(row: dict) -> float:
    """Takes a planet row. Gives its longitude, to sort the planets by it."""
    return row["longitude"]


def planets_from_widest_gap(rows: list[dict]) -> list[dict]:
    """Takes planet rows {"name", "longitude"}. Gives them around the ring.

    The list starts after the widest empty piece of the ring, so that a group
    of planets near 0 degrees is not cut in two.
    """
    order = sorted(rows, key=longitude_of)
    widest = -1
    start = 0
    for number in range(len(order)):
        before = order[number - 1]["longitude"]
        gap = (order[number]["longitude"] - before) % 360
        if gap > widest:
            widest = gap
            start = number
    return order[start:] + order[:start]


def spread_angles(order: list[dict]) -> list[float]:
    """Takes planet rows in their order around the ring. Gives their angles.

    The angles keep growing past 360 instead of starting again at 0. Planets
    that are closer than PLANET_SPACE degrees are pushed apart, half each way,
    until each one is at least that far from the one before it.
    """
    angles = []
    for row in order:
        angle = row["longitude"]
        if angles and angle < angles[-1]:
            angle = angle + 360
        angles.append(angle)
    for _ in range(60):
        for number in range(1, len(angles)):
            missing = PLANET_SPACE - (angles[number] - angles[number - 1])
            if missing > 0:
                angles[number - 1] = angles[number - 1] - missing / 2
                angles[number] = angles[number] + missing / 2
    return angles


def stars_scene(after: str, rows: list[dict], moon: dict) -> dict:
    """Draws the ring of 27 nakshatras with the planets in it.

    rows: {"name", "longitude"}. moon: {"star": 0 to 26, "pada", "lord"}.
    """
    # The outer circle of planets and half a planet fit between the middle
    # and each edge: 144 + 11.5 is less than 156.
    scene = Scene(312)
    x, y = 160, 156
    part = 360 / 27
    for number in range(27):
        look = "field" if number % 2 else "pale"
        if number == moon["star"]:
            look = "marigold"
        scene.ring(x, y, 84, 106, number * part, (number + 1) * part, look)
    scene.circle(x, y, 106, "line-ink", 1.5, "trace")
    scene.circle(x, y, 84, "line-ink", 1, "trace", 2)

    # Each planet has a line from its true place on the ring to its picture.
    # Planets that are close together are moved a little apart, and stand
    # on the two circles in turn, so that no two pictures touch.
    order = planets_from_widest_gap(rows)
    angles = spread_angles(order)
    circle = 0
    places = []
    for number, row in enumerate(order):
        if number == 0:
            circle = 0
        elif angles[number] - angles[number - 1] >= SAME_CIRCLE_SPACE:
            circle = 0
        elif circle == 0:
            circle = 1
        else:
            circle = 0
        edge = point_at(x, y, 106, row["longitude"])
        point = point_at(x, y, PLANET_CIRCLES[circle], angles[number])
        places.append((row["name"], edge, point))
    # All lines first, then all pictures, so no line runs over a planet.
    for name, edge, point in places:
        scene.line(edge[0], edge[1], point[0], point[1], "line-ink", 1)
    for number, (name, edge, point) in enumerate(places):
        scene.planet(name, point[0], point[1], 23, "pop", number)

    name = NAKSHATRAS[moon["star"]]
    size = 19
    if len(name) > 11:
        size = 15
    scene.words(x, y - 10, name, size, bold=True)
    scene.words(x, y + 10, f"pada {moon['pada']}", 14, "muted")
    scene.words(x, y + 28, f"lord {moon['lord']}", 14, "muted")
    texts = []
    for row in rows:
        star = int(row["longitude"] * 27 / 360) % 27
        texts.append(f"{row['name']} in {NAKSHATRAS[star]}")
    return scene.finish(
        after, "Your planets in the 27 stars",
        "The ring starts at the top with Ashwini and runs clockwise. Yellow is "
        "the star of your Moon.",
        f"{', '.join(texts)}.",
    )


def lords_scene(after: str, rows: list[dict]) -> dict:
    """Draws where the lords of the topic's houses went.

    rows: {"from": house, "to": house, "lord"}.
    """
    scene = Scene(296)
    x, y = 160, 148
    marked = []
    for row in rows:
        marked.append(row["from"])
    for house in range(1, 13):
        angle = (house - 1) * 30
        point = point_at(x, y, 126, angle)
        look = "field"
        if house in marked:
            look = "marigold"
        scene.circle(point[0], point[1], 15, look)
        scene.words(point[0], point[1] + 5, str(house), 14, bold=True)
    texts = []
    for number, row in enumerate(rows):
        step = number * 2
        start = point_at(x, y, 108, (row["from"] - 1) * 30)
        end = point_at(x, y, 92, (row["to"] - 1) * 30)
        if row["from"] == row["to"]:
            texts.append(
                f"{row['lord']} rules the {ordinal(row['from'])} house and "
                "sits in it"
            )
        else:
            # The line bends to the middle, so that two lines rarely cover
            # each other.
            points = []
            for part in range(13):
                share = part / 12
                middle_x = x + (start[0] + end[0] - 2 * x) * 0.12
                middle_y = y + (start[1] + end[1] - 2 * y) * 0.12
                points.append((
                    (1 - share) ** 2 * start[0]
                    + 2 * share * (1 - share) * middle_x + share ** 2 * end[0],
                    (1 - share) ** 2 * start[1]
                    + 2 * share * (1 - share) * middle_y + share ** 2 * end[1],
                ))
            scene.path(points, "line-red", 2, move="trace", step=step)
            texts.append(
                f"{row['lord']}, lord of the {ordinal(row['from'])} house, "
                f"sits in the {ordinal(row['to'])}"
            )
    # Two lords can sit in one house. They stand beside each other.
    in_house = {}
    for number, row in enumerate(rows):
        names = in_house.setdefault(row["to"], [])
        if row["lord"] in names:
            continue
        shift = len(names) * 26
        angle = (row["to"] - 1) * 30
        # The short name stands beside the planet, across the line from the
        # middle, on alternate sides when two lords share a house.
        side = 90 if len(names) % 2 == 0 else -90
        names.append(row["lord"])
        point = point_at(x, y, 92 - shift, angle)
        scene.planet(row["lord"], point[0], point[1], 26, "pop",
                     number * 2 + 2)
        label = point_at(point[0], point[1], 22, angle + side)
        scene.words(label[0], label[1] + 5, SHORT_PLANETS[row["lord"]],
                    look="muted", move="fade", step=number * 2 + 2)
    return scene.finish(
        after, "Where the house lords sit",
        "Each yellow circle is a house of this report. The line leads to the "
        "house in which its lord sits.",
        f"{'. '.join(texts)}.",
    )


DIGNITY_ROWS = (
    ("exalted", "exalted"), ("moolatrikona", "moolatrikona"), ("own", "own"),
    ("friend", "friend's"), ("neutral", "neutral"), ("enemy", "enemy's"),
    ("debilitated", "debilitated"),
)


def slope_spot(side: str, used: int, total: int) -> tuple[float, float]:
    """Takes a side ("first" or "second"), how many planets already stand on
    the same line there, and how many will in all.

    Gives the middle of the next planet across, and its size. Up to four
    planets stand around the middle of the side. More planets share the
    whole width of the side, and get smaller if they would touch.
    """
    middle = SLOPE_MIDDLES[side]
    if total <= len(SLOPE_SHIFTS):
        return middle + SLOPE_SHIFTS[used], SLOPE_PLANET
    lowest, highest = SLOPE_WIDTHS[side]
    step = min(SLOPE_STEP, (highest - lowest) / (total - 1))
    first = (lowest + highest) / 2 - step * (total - 1) / 2
    size = min(SLOPE_PLANET, step)
    return first + used * step, size


def slope_room(side: str, total: int) -> float:
    """Takes a side and how many planets stand on one line there. Gives the
    room between the middles of two of them.
    """
    if total <= len(SLOPE_SHIFTS):
        return SLOPE_STEP
    lowest, highest = SLOPE_WIDTHS[side]
    return min(SLOPE_STEP, (highest - lowest) / (total - 1))


def slope_scene(after: str, chart_name: str, rows: list[dict]) -> dict:
    """Draws how planets stand in the birth chart and in a divisional chart.

    chart_name is such as "D9". rows: {"name", "first", "second"}, where the
    last two are dignities, the keys of DIGNITY_ROWS. Each planet has its
    short name below it, where the planets on a line are not too crowded.
    """
    scene = Scene(288)
    scene.words(146, 16, "Birth", 14, bold=True)
    scene.words(272, 16, chart_name, 14, bold=True)
    heights = {}
    for number, (key, words) in enumerate(DIGNITY_ROWS):
        y = 42 + number * SLOPE_ROW
        heights[key] = y
        scene.line(122, y, 298, y, "line-soft", 1)
        scene.words(LEFT, y + 5, words, look="muted", side="start")
    # How many planets stand on each line of each side.
    totals = {}
    for row in rows:
        for side in ("first", "second"):
            key = (side, row[side])
            totals[key] = totals.get(key, 0) + 1
    counts = {}
    texts = []
    for number, row in enumerate(rows):
        spots = []
        sizes = []
        for side in ("first", "second"):
            key = (side, row[side])
            used = counts.get(key, 0)
            counts[key] = used + 1
            # Planets on one line stand next to each other.
            x, size = slope_spot(side, used, totals[key])
            spots.append((x, heights[row[side]]))
            sizes.append(size)
        scene.line(*spots[0], *spots[1], "line-marigold", 3, "trace", number)
        scene.planet(row["name"], *spots[0], sizes[0], "pop", number)
        scene.planet(row["name"], *spots[1], sizes[1], "pop", number + 2)
        for side, (spot_x, spot_y), size in zip(
            ("first", "second"), spots, sizes
        ):
            if slope_room(side, totals[(side, row[side])]) < SLOPE_NAME_ROOM:
                continue
            scene.words(spot_x, spot_y + size / 2 + 11,
                        SHORT_PLANETS[row["name"]], look="muted",
                        move="fade", step=number + 2)
        texts.append(f"{row['name']} {row['first']} at birth and "
                     f"{row['second']} in {chart_name}")
    return scene.finish(
        after, f"From the birth chart to {chart_name}",
        # The row names are drawn, not written, so the note names the one
        # uncommon word; that also brings it into the glossary of the PDF.
        "The higher a planet stands, the more at home it is in its sign. "
        "Moolatrikona, the second row, is a planet's favourite part of a "
        "sign, next only to exalted.",
        f"{', '.join(texts)}.",
    )


# --- Results ---------------------------------------------------------------

def gauge_scene(
    after: str, title: str, note: str, value: float, most: float,
    words: str, low: str, high: str,
) -> dict:
    """Draws a half circle with a needle that points to a value.

    low and high are the words at both ends, words is the result itself.
    """
    scene = Scene(206)
    x, y = 160, 148
    share = min(max(value / most, 0), 1)
    for number, look in enumerate(("pale", "field", "marigold")):
        scene.ring(x, y, 92, 124, -90 + number * 60 + 0.7,
                   -90 + (number + 1) * 60 - 0.7, look)
    angle = -90 + share * 180
    tip = point_at(x, y, 114, angle)
    scene.line(x, y, tip[0], tip[1], "line-red", 4, "swing")
    scene.circle(x, y, 9, "ink")
    scene.words(x, y + 34, words, 21, bold=True)
    scene.words(LEFT + 12, y + 18, low, look="muted", side="start")
    scene.words(310 - 12, y + 18, high, look="muted", side="end")
    return scene.finish(after, title, note, f"{title}: {words}.")


def bars_scene(
    after: str, title: str, note: str, rows: list[dict], most: float
) -> dict:
    """Draws one bar for each thing that is compared.

    rows: {"name", "value", "text", "look", "planet" or "sign"}. look is "ink",
    "field", "marigold" or "red". A planet or a sign stands before the name if
    the row has one.
    """
    tall = 44
    scene = Scene(len(rows) * tall + 4)
    texts = []
    for number, row in enumerate(rows):
        top = number * tall
        start = LEFT
        if row.get("planet"):
            scene.planet(row["planet"], 25, top + 22, 30, "pop", number)
            start = 48
        elif row.get("sign") is not None:
            scene.sign(row["sign"], 25, top + 22, 26, "line-red", "fade",
                       number)
            start = 48
        wide = 310 - start
        scene.words(start, top + 15, row["name"], 14, bold=True, side="start")
        scene.words(310, top + 15, row["text"], look="muted", side="end")
        scene.box(start, top + 22, wide, 10, "paper", 5)
        length = max(wide * min(row["value"] / most, 1), 4)
        scene.box(start, top + 22, length, 10, row["look"], 5, "stretch",
                  number)
        texts.append(f"{row['name']}: {row['text']}")
    return scene.finish(after, title, note, f"{', '.join(texts)}.")


# Where the words of each house stand in a North Indian chart, as shares of its
# side: the middle of the planets, the number of the sign, and how many names
# fit into each line of planets.
CHART_SPOTS = {
    1: ((0.5, 0.23), (0.5, 0.44), 3), 2: ((0.25, 0.09), (0.25, 0.225), 4),
    3: ((0.085, 0.25), (0.215, 0.27), 2), 4: ((0.25, 0.48), (0.44, 0.52), 3),
    5: ((0.085, 0.75), (0.215, 0.77), 2), 6: ((0.25, 0.93), (0.25, 0.815), 4),
    7: ((0.5, 0.77), (0.5, 0.6), 3), 8: ((0.75, 0.93), (0.75, 0.815), 4),
    9: ((0.915, 0.75), (0.785, 0.77), 2), 10: ((0.75, 0.48), (0.56, 0.52), 3),
    11: ((0.915, 0.25), (0.785, 0.27), 2),
    12: ((0.75, 0.09), (0.75, 0.225), 4),
}


def chart_scene(after: str, title: str, note: str, lagna_sign: int,
                houses: dict[str, int], marked: str) -> dict:
    """Draws a North Indian chart with the short names of the planets.

    lagna_sign: 0 for Aries. houses: the house of each planet, 1 to 12.
    marked: the planet whose name stands out.
    """
    side = 288
    left, top = 16, 8
    scene = Scene(side + 2 * top)

    def spot(across: float, down: float) -> tuple[float, float]:
        """Takes shares of the side. Gives the point in the drawing."""
        return left + across * side, top + down * side

    scene.path([spot(0, 0), spot(1, 0), spot(1, 1), spot(0, 1)], "line-ink",
               2, closed=True)
    for start, end in (((0, 0), (1, 1)), ((1, 0), (0, 1))):
        scene.line(*spot(*start), *spot(*end))
    scene.path([spot(0.5, 0), spot(1, 0.5), spot(0.5, 1), spot(0, 0.5)],
               closed=True)
    texts = []
    for house, (middle, number, most) in CHART_SPOTS.items():
        sign = (lagna_sign + house - 1) % 12
        x, y = spot(*number)
        scene.words(x, y, str(sign + 1), look="muted")
        names = [name for name, place in houses.items() if place == house]
        lines = [names[first:first + most]
                 for first in range(0, len(names), most)]
        x, y = spot(*middle)
        y += 5 - (len(lines) - 1) * 8
        for line in lines:
            begin = x - (len(line) - 1) * 11
            for place, name in enumerate(line):
                scene.words(begin + place * 22, y, SHORT_PLANETS[name],
                            look="alert" if name == marked else "text",
                            bold=name == marked)
            y += 16
        if names:
            texts.append(f"{ordinal(house)} house, {SIGNS[sign]}: "
                         f"{', '.join(names)}")
    return scene.finish(after, title, note, f"{'. '.join(texts)}.")


def signs_scene(after: str, title: str, note: str, rows: list[dict]) -> dict:
    """Draws the twelve signs as a wheel with a value for each.

    rows: {"value": 0 to 1, "text", "marked"} for Aries to Pisces.
    """
    scene = Scene(300)
    x, y = 160, 150
    texts = []
    for number, row in enumerate(rows):
        start = number * 30
        look = "marigold" if row["marked"] else "field"
        outer = 50 + 56 * min(max(row["value"], 0.05), 1)
        scene.ring(x, y, 44, outer, start + 1, start + 29, look, "fade",
                   number)
        point = point_at(x, y, 128, start + 15)
        scene.sign(number, point[0], point[1], 24,
                   "line-red" if row["marked"] else "line-ink", "fade", number)
        inner = point_at(x, y, 60, start + 15)
        scene.words(inner[0], inner[1] + 5, row["text"], bold=row["marked"])
        texts.append(f"{SIGNS[number]} ({RASHIS[number]}) {row['text']}")
    scene.circle(x, y, 42, "line-ink", 1.5, "trace")
    return scene.finish(after, title, note, f"{', '.join(texts)}.")
