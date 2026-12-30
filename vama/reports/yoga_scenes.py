"""The drawings that only the yogas report has.

Each function takes calculated facts and gives one drawing (see drawing.py).
Red marks today or the reader, as everywhere on this site.
"""

import math

from ..drawing import Scene, point_at
from ..planet_rules import join_words
from ..question_strength import SCORED_PLANETS
from ..yogas import in_order
from .scenes import LEFT, ROOM
from .yoga_facts import (
    MOST_COUNTED, SHARE_BY_NUMBER, YEARS_AFTER, YEARS_BEFORE,
)

MOST_ROWS = 9  # on the wake-up timeline, so that it fits on one page
MOST_DOTS = 8  # for the yogas of one mahadasha


def yogas_word(number: int) -> str:
    """Takes a count. Gives "yoga" for 1, and "yogas" for any other count."""
    if number == 1:
        return "yoga"
    return "yogas"


def number_scene(after: str, number: int) -> dict:
    """Draws how many yogas charts usually have, and where the reader is."""
    scene = Scene(196)
    floor = 140
    wide = ROOM / len(SHARE_BY_NUMBER)
    reader = min(number, MOST_COUNTED)
    highest = max(SHARE_BY_NUMBER.values())
    texts = []
    for place, share in SHARE_BY_NUMBER.items():
        x = LEFT + place * wide
        tall = max(share / highest * 92, 2)
        look = "field"
        if place == reader:
            look = "red"
        scene.box(x + 2, floor - tall, wide - 4, tall, look, 3, "rise", place)
        # Three letters fit above a bar, so small shares have no decimals.
        words = f"{share:.0f}"
        if share < 1:
            words = "<1"
        scene.words(x + wide / 2, floor - tall - 6, words, look="muted")
        name = str(place)
        if place == MOST_COUNTED:
            name = f"{place}+"
        # The reader's number is red too, because a bar for a share below 1
        # is too low to be seen.
        number_look = "text"
        if place == reader:
            number_look = "alert"
        scene.words(x + wide / 2, floor + 18, name, 14, look=number_look,
                    bold=place == reader)
        texts.append(f"{name} {yogas_word(place)}: {words}%")
    scene.line(LEFT, floor, LEFT + ROOM, floor, "line-ink", 1.5)
    scene.words(LEFT + ROOM, floor + 46, "number of yogas", look="muted",
                side="end")
    return scene.finish(
        after, "How many yogas a chart has",
        "Out of 100 charts, this many have 0, 1, 2 and more yogas. Our own "
        "count in 1,500 random births.",
        f"Your chart has {number} {yogas_word(number)}. Charts with "
        f"{', '.join(texts)}.",
        legend=[("red", "Your chart"), ("field", "Other numbers of yogas")],
    )


def rare_scene(after: str, name: str, share: int) -> dict:
    """Draws 100 charts as points, and marks those that have the rarest yoga.

    share is the number of charts out of 100 that have it.
    """
    scene = Scene(206)
    texts = f"{share} of 100 charts have the {name}, and yours is one of them."
    for place in range(100):
        x = LEFT + 10 + (place % 10) * 19
        y = 14 + (place // 10) * 19
        look = "field"
        if place < share:
            look = "marigold"
        if place == 0:
            look = "red"
        scene.circle(x, y, 7, look, 1, "pop", place // 10)
    middle = 264
    scene.words(middle, 66, str(share), 44, bold=True)
    scene.words(middle, 90, "of 100", 16)
    scene.words(middle, 108, "charts", 16)
    legend = [("red", "Your chart")]
    if share > 1:
        legend.append(("marigold", "Other charts that have it"))
    legend.append(("field", "Charts without it"))
    return scene.finish(
        after, f"How rare is your {name}?",
        "Each point is one chart out of a hundred.", texts, legend=legend,
    )


def raja_scene(after: str, share: int, has_raja: bool) -> dict:
    """Draws 100 charts, and marks those with a Raja yoga and the reader.

    share is the number of charts out of 100 that have at least one. The red
    point stands in the group to which the reader's chart belongs.
    """
    scene = Scene(206)
    you = 0
    if not has_raja:
        you = share
    for place in range(100):
        x = LEFT + 10 + (place % 10) * 19
        y = 14 + (place // 10) * 19
        look = "field"
        if place < share:
            look = "marigold"
        if place == you:
            look = "red"
        scene.circle(x, y, 7, look, 1, "pop", place // 10)
    middle = 264
    scene.words(middle, 66, str(share), 44, bold=True)
    scene.words(middle, 90, "of 100", 16)
    scene.words(middle, 108, "have one", 16)
    if has_raja:
        group = f"the {share} with one"
    else:
        group = f"the other {100 - share}"
    return scene.finish(
        after, "How many charts have a Raja yoga",
        "Each point is one chart out of a hundred. A Raja yoga counts in "
        "the full or the weaker form.",
        f"{share} of 100 charts have a Raja yoga. Yours is among {group}.",
        legend=[("marigold", "At least one Raja yoga"),
                ("field", "No Raja yoga"), ("red", "Your chart")],
    )


def great_scene(after: str, rows: list[dict]) -> dict:
    """Draws the two conditions of each of the five great-person yogas.

    rows come from great_rows: {"planet", "id", "sign", "angle"}. A filled
    bar is a condition that is met, an empty one a condition that is open.
    """
    tall = 48
    scene = Scene(len(rows) * tall + 30)
    texts = []
    wide = (ROOM - 44) / 2
    for number, row in enumerate(rows):
        top = number * tall
        name = row["id"].capitalize()
        scene.planet(row["planet"], LEFT + 13, top + 28, 24, "pop", number)
        scene.words(LEFT + 34, top + 16, name, 14, bold=True, side="start")
        met = int(row["sign"]) + int(row["angle"])
        scene.words(LEFT + ROOM, top + 16, f"{met} of 2", look="muted",
                    side="end")
        for place, is_met in enumerate((row["sign"], row["angle"])):
            look = "ink" if is_met else "open"
            scene.box(LEFT + 34 + place * (wide + 10), top + 23, wide, 13,
                      look, 6, "stretch", number + place)
        texts.append(f"{name} yoga of {row['planet']}: {met} of 2")
    bottom = len(rows) * tall + 14
    scene.words(LEFT + 34, bottom, "sign", look="muted", side="start")
    scene.words(LEFT + 44 + wide, bottom, "house", look="muted",
                side="start")
    return scene.finish(
        after, "The five great-person yogas",
        "Each needs its planet in its own or exaltation sign, and in house 1, "
        "4, 7 or 10.",
        f"{'. '.join(texts)}.",
        legend=[("ink", "Condition met"), ("open", "Condition still open")],
    )


def web_scene(after: str, yogas: list[dict], nearly: list[dict]) -> dict:
    """Draws the planets and lines between those that form a yoga together.

    A planet that forms a yoga by itself has a yellow ring. Dotted lines show
    what is nearly complete. The key stands under the note (legend).
    """
    scene = Scene(262)
    x, y = 160, 128
    places = {}
    for number, name in enumerate(SCORED_PLANETS):
        places[name] = point_at(x, y, 78, number * 360 / len(SCORED_PLANETS))

    lines = {}  # how many yogas each pair of planets forms
    counts = {}
    alone = {}
    for name in SCORED_PLANETS:
        counts[name] = 0
        alone[name] = 0
    for yoga in yogas:
        # Always in the order Sun to Saturn, so that two yogas of the same
        # pair share one line, whatever order the yoga lists them in.
        planets = in_order(yoga["planets"])
        for name in planets:
            counts[name] += 1
        if len(planets) == 1:
            alone[planets[0]] += 1
        for number in range(len(planets) - 1):
            pair = (planets[number], planets[number + 1])
            lines[pair] = lines.get(pair, 0) + 1

    for entry in nearly:
        planets = in_order(entry["planets"])
        for number in range(len(planets) - 1):
            pair = (planets[number], planets[number + 1])
            if pair not in lines:
                scene.line(*places[pair[0]], *places[pair[1]], "line-dots", 2)
    texts = []
    for step, (pair, number) in enumerate(lines.items()):
        scene.line(*places[pair[0]], *places[pair[1]], "line-ink",
                   1.5 + number * 1.5, "trace", step)
        texts.append(f"{pair[0]} and {pair[1]} join in {number}")

    for step, name in enumerate(SCORED_PLANETS):
        size = 24 + min(counts[name], 4) * 3
        if alone[name]:
            scene.circle(*places[name], size / 2 + 4, "marigold", 1, "pop",
                         step)
            texts.append(f"{name} forms {alone[name]} by itself")
        else:
            scene.circle(*places[name], size / 2 + 3, "white", 1)
        scene.planet(name, *places[name], size, "pop", step)
        # Names on the left end before the planet, and those on the right
        # begin after it, so that no name touches a large planet.
        label_x, label_y = places[name]
        side = "middle"
        if label_x > x + 60:
            side = "start"
            label_x += size / 2 + 8
        elif label_x < x - 60:
            side = "end"
            label_x -= size / 2 + 8
        elif label_y < y:
            label_y -= size / 2 + 14
        else:
            label_y += size / 2 + 16
        look = "muted"
        if counts[name]:
            look = "text"
        words = name
        if yogas:
            words = f"{name} {counts[name]}"
        scene.words(label_x, label_y + 5, words, look=look,
                    bold=counts[name] > 0, side=side)
    title = "The web of your yogas"
    note = (
        "The thicker a line, the more yogas the two planets form together. "
        "The number after a name says in how many yogas the planet is."
    )
    legend = [("line-ink", "They form a yoga together"),
              ("marigold", "It forms a yoga by itself")]
    if not texts:
        texts.append("No planet forms one of the yogas")
        title = "Your seven planets"
        note = "No two of them form a yoga together."
        legend = []
    if nearly:
        legend.append(("line-dots", "Nearly complete"))
    return scene.finish(
        after, title, note,
        f"{'. '.join(texts)}.", legend=legend or None,
    )


def wake_scene(after: str, rows: list[dict], first_year: float) -> dict:
    """Draws when each yoga is awake, from two years ago to ten years ahead.

    rows: {"name", "planets", "spans"}, see awake_spans. first_year is the date
    on which the drawing begins, as a year with a part of a year.
    """
    shown = rows[:MOST_ROWS]
    tall = 44
    bottom = len(shown) * tall + 22
    scene = Scene(bottom + 24)
    years = YEARS_BEFORE + YEARS_AFTER
    last_year = math.floor(first_year + years)
    for year in range(math.ceil(first_year), last_year + 1):
        x = LEFT + (year - first_year) / years * ROOM
        if x > LEFT + ROOM - 1:
            continue
        # Only behind the bars, so that no line runs through a name.
        for number in range(len(shown)):
            top = 22 + number * tall
            scene.line(x, top + 20, x, top + 37, "line-soft", 1)
        if year % 2 == 0 and LEFT + 14 < x < LEFT + ROOM - 14:
            scene.words(x, bottom + 16, str(year), look="muted")

    texts = []
    for number, row in enumerate(shown):
        top = 22 + number * tall
        scene.words(LEFT, top + 15, row["name"], 14, bold=True, side="start")
        for place, planet in enumerate(reversed(row["planets"])):
            scene.planet(planet, LEFT + ROOM - 9 - place * 20, top + 10, 18,
                         "pop", number)
        scene.box(LEFT, top + 22, ROOM, 13, "paper", 4)
        awake = 0
        for span in row["spans"]:
            look = "marigold"
            if span["both"]:
                look = "ink"
            length = (span["to"] - span["from"]) * ROOM
            awake += span["to"] - span["from"]
            scene.box(LEFT + span["from"] * ROOM, top + 22, length, 13, look, 3,
                      "stretch", number)
        label = f"{row['name']} of {join_words(row['planets'])}"
        if row["planets"] == [row["name"]]:
            label = row["name"]  # a row of a planet, in a chart without yogas
        texts.append(
            f"{label}: awake for about {round(awake * years)} of {years} years"
        )
    today = LEFT + YEARS_BEFORE / years * ROOM
    for number in range(len(shown)):
        top = 22 + number * tall
        scene.line(today, top + 18, today, top + 39, "line-red", 2.5, "trace",
                   number)
    scene.line(LEFT + 1, 1, LEFT + 1, 14, "line-red", 2.5)
    scene.words(LEFT + 9, 13, "today", look="alert", bold=True, side="start")
    note = (
        "A bar is filled while a dasha period wakes the yoga. Where both "
        "periods wake it, it is wide awake."
    )
    if len(rows) > len(shown):
        note += f" The {len(shown)} with the most power now are shown."
    return scene.finish(
        after, "When each one is awake", note, f"{'. '.join(texts)}.",
        legend=[("marigold", "The mahadasha or the antardasha wakes it"),
                ("ink", "Both of them wake it"), ("line-red", "Today")],
    )


def chapters_scene(after: str, rows: list[dict], has_yogas: bool) -> dict:
    """Draws the mahadashas one below the other, with a point for each yoga.

    rows come from mahadasha_rows. A large point is a strong yoga.
    """
    tall = 36
    scene = Scene(len(rows) * tall + 2)
    texts = []
    for number, row in enumerate(rows):
        middle = number * tall + 18
        if row["time"] == "now":
            scene.box(2, middle - 17, 316, 34, "pale", 8)
            scene.circle(9, middle, 5, "red", 1, "pop", number)
        scene.planet(row["lord"], 32, middle, 26, "pop", number)
        look = "text"
        if row["time"] == "past":
            look = "muted"
        scene.words(52, middle + 5, row["lord"], 14, look, True, "start")
        scene.words(114, middle + 5, f"{row['first_year']} to "
                    f"{row['last_year']}", look=look, side="start")
        for place, yoga in enumerate(row["woken"][:MOST_DOTS]):
            radius = 4
            if yoga["power"] >= 50:
                radius = 6
            scene.circle(218 + place * 13, middle, radius, "marigold", 1, "pop",
                         number)
        if has_yogas and not row["woken"]:
            scene.words(214, middle + 5, "quiet", look="muted", side="start")
        texts.append(
            f"{row['lord']} {row['first_year']} to {row['last_year']}: "
            f"{len(row['woken'])}"
        )
    title = "Your mahadashas and their yogas"
    note = (
        "Each point is a yoga that this mahadasha wakes. A large point is a "
        "strong yoga, a small one a medium or mild yoga. Past periods are "
        "grey."
    )
    legend = [("marigold", "A yoga it wakes"),
              ("red", "The mahadasha you are in now")]
    if not has_yogas:
        title = "Your mahadashas"
        note = (
            "The long periods of your life, one below the other. Past ones "
            "are grey."
        )
        legend = [("red", "The mahadasha you are in now")]
    return scene.finish(
        after, title, note,
        f"Yogas woken in each mahadasha. {'. '.join(texts)}.", legend=legend,
    )


def near_scene(after: str, rows: list[dict]) -> dict:
    """Draws what is nearly complete as chains with one open link.

    rows come from near_yogas.
    """
    tall = 48
    scene = Scene(len(rows) * tall - 6)
    texts = []
    for number, row in enumerate(rows):
        top = number * tall
        scene.words(LEFT, top + 16, row["name"], 14, bold=True, side="start")
        met = len(row["have"])
        pieces = met + 1
        scene.words(LEFT + ROOM, top + 16, f"{met} of {pieces}", look="muted",
                    side="end")
        wide = ROOM / pieces
        for place in range(pieces):
            look = "ink"
            if place == met:
                look = "open"
            scene.box(LEFT + place * wide + 1, top + 23, wide - 3, 13, look, 6,
                      "stretch", number + place)
        texts.append(f"{row['name']}: {met} of {pieces} conditions are met")
    return scene.finish(
        after, "One link short",
        "Each bar is a combination, cut into its conditions.",
        f"{'. '.join(texts)}.",
        legend=[("ink", "Condition met"), ("open", "Condition still open")],
    )
