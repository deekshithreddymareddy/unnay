"""Turns the shapes of a drawing (vama/drawing.py) into SVG for a web page.

The colours and the movement come from the classes in static/style.css, because
our security rules do not allow styles inside a page.
"""

import json
import math
from functools import lru_cache
from pathlib import Path

from markupsafe import Markup, escape

from vama.drawing import FILLS, point_at

LAND_FILE = Path(__file__).resolve().parent / "data" / "land.json"
# The part of the world that the map shows, in degrees.
WEST, EAST = -180, 180
NORTH, SOUTH = 78, -58


def number(value: float) -> str:
    """Takes a number. Gives it as short as possible: 12.50 becomes 12.5."""
    return f"{value:.2f}".rstrip("0").rstrip(".")


def classes(shape: dict, *more: str) -> str:
    """Takes a shape. Gives its class attribute, with a space before it."""
    names = list(more)
    if shape["look"]:
        names.append(f"k-{shape['look']}")
    if shape.get("move"):
        names.append(f"m-{shape['move']}")
        if shape["step"]:
            names.append(f"t-{shape['step']}")
    if not names:
        return ""
    return f' class="{" ".join(names)}"'


def wide(shape: dict) -> str:
    """Takes a shape. Gives the width of its line, if it is a line."""
    if not shape["look"].startswith("line-"):
        return ""
    return f' stroke-width="{number(shape["wide"])}"'


def length(shape: dict) -> str:
    """Takes a line. Gives what it needs to draw itself: a length of 1."""
    if shape.get("move") == "trace":
        return ' pathLength="1"'
    return ""


def ring_path(shape: dict) -> str:
    """Takes a piece of a ring. Gives its outline as an SVG path."""
    x, y = shape["x"], shape["y"]
    start, end = shape["start"], shape["end"]
    # A full circle has no start, so it stops just before its end.
    if end - start >= 360:
        end = start + 359.99
    large = 1 if end - start > 180 else 0
    outer, inner = shape["outer"], shape["inner"]
    x1, y1 = point_at(x, y, outer, start)
    x2, y2 = point_at(x, y, outer, end)
    if inner <= 0:
        return (
            f"M{number(x)} {number(y)}L{number(x1)} {number(y1)}"
            f"A{number(outer)} {number(outer)} 0 {large} 1 "
            f"{number(x2)} {number(y2)}Z"
        )
    x3, y3 = point_at(x, y, inner, end)
    x4, y4 = point_at(x, y, inner, start)
    return (
        f"M{number(x1)} {number(y1)}A{number(outer)} {number(outer)} 0 {large}"
        f" 1 {number(x2)} {number(y2)}L{number(x3)} {number(y3)}"
        f"A{number(inner)} {number(inner)} 0 {large} 0 "
        f"{number(x4)} {number(y4)}Z"
    )


@lru_cache(maxsize=1)
def land_outlines() -> tuple:
    """Gives the outlines of the continents as lists of (longitude, latitude)."""
    return tuple(json.loads(LAND_FILE.read_text("utf-8"))["polygons"])


def map_point(shape: dict, longitude: float, latitude: float) -> tuple:
    """Takes the map and a place on the Earth. Gives its point in the drawing."""
    x = shape["x"] + (longitude - WEST) / (EAST - WEST) * shape["width"]
    y = shape["y"] + (NORTH - latitude) / (NORTH - SOUTH) * shape["height"]
    return round(x, 1), round(y, 1)


@lru_cache(maxsize=8)
def land_path(x: float, y: float, width: float, height: float) -> str:
    """Takes the place of the map. Gives all continents as one SVG path."""
    shape = {"x": x, "y": y, "width": width, "height": height}
    parts = []
    for outline in land_outlines():
        points = []
        for longitude, latitude in outline:
            point_x, point_y = map_point(shape, longitude, latitude)
            points.append(f"{number(point_x)} {number(point_y)}")
        parts.append("M" + "L".join(points) + "Z")
    return "".join(parts)


def angle_of(x: float, y: float, to_x: float, to_y: float) -> float:
    """Takes a centre and a point. Gives the angle of the point, 0 at the top."""
    angle = math.degrees(math.atan2(to_x - x, y - to_y))
    if angle < 0:
        angle = angle + 360
    return angle


def inside_outline(points: list, x: float, y: float) -> bool:
    """Says if a point lies inside the outline through the given points."""
    inside = False
    count = len(points)
    for index in range(count):
        x1, y1 = points[index]
        x2, y2 = points[(index + 1) % count]
        if (y1 > y) == (y2 > y):
            continue
        crossing = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
        if crossing > x:
            inside = not inside
    return inside


def covers(shape: dict, x: float, y: float) -> bool:
    """Says if a filled shape covers a point of the drawing."""
    if shape["look"] not in FILLS or shape["look"] == "soft":
        return False
    kind = shape["shape"]
    if kind == "box":
        if x < shape["x"] or x > shape["x"] + shape["width"]:
            return False
        return shape["y"] <= y <= shape["y"] + shape["height"]
    if kind == "circle":
        return math.hypot(x - shape["x"], y - shape["y"]) <= shape["radius"]
    if kind == "ring":
        away = math.hypot(x - shape["x"], y - shape["y"])
        if away < shape["inner"] or away > shape["outer"]:
            return False
        if shape["end"] - shape["start"] >= 360:
            return True
        angle = angle_of(shape["x"], shape["y"], x, y)
        turned = (angle - shape["start"]) % 360
        return turned <= shape["end"] - shape["start"]
    if kind == "path":
        if not shape["closed"]:
            return False
        return inside_outline(shape["points"], x, y)
    return False


def middle_of_words(shape: dict) -> tuple:
    """Takes a line of text. Gives about the middle of its letters."""
    # A letter is about half as wide as it is high.
    width = len(shape["words"]) * shape["size"] * 0.5
    x = shape["x"]
    if shape["side"] == "start":
        x = x + width / 2
    if shape["side"] == "end":
        x = x - width / 2
    return x, shape["y"] - shape["size"] * 0.35


def look_at(x: float, y: float, below: list) -> str:
    """Gives the look of the filled shape seen at a point, or "".

    below are the shapes drawn before it. The last one that covers the point
    is the one seen there.
    """
    for shape in reversed(below):
        if covers(shape, x, y):
            return shape["look"]
    return ""


def look_below(words: dict, below: list) -> str:
    """Gives the look of the filled shape behind a line of text, or ""."""
    return look_at(*middle_of_words(words), below)


def on_yellow(words: dict, below: list) -> bool:
    """Says if a line of dark text lies on a yellow shape.

    On the website the usual text is light, so text on yellow needs the dark
    ink that it has on paper.
    """
    if words["look"] not in ("text", "muted"):
        return False
    return look_below(words, below) == "marigold"


def on_pale(words: dict, below: list) -> bool:
    """Says if a line of text lies on a pale gold shape.

    Pale gold is a light colour on the website too, so the light text of the
    site would be lost on it. Such text gets the dark ink it has on paper.
    """
    if words["look"] not in ("text", "muted"):
        return False
    return look_below(words, below) == "pale"


def place_of_words(words: dict, below: list) -> list:
    """Gives the classes of a line of text that say what lies behind it.

    "on-gold" for dark text on yellow, "on-pale" for dark text on pale gold,
    "on-field" for dark text on grey, and "clear" for text with no shape
    behind it: lines of the drawing then pass behind its letters.
    """
    look = look_below(words, below)
    names = []
    if on_yellow(words, below):
        names.append("on-gold")
    if on_pale(words, below):
        names.append("on-pale")
    if look == "field" and words["look"] in ("text", "muted"):
        names.append("on-field")
    if not look:
        names.append("clear")
    return names


# The ink of a sign drawn on a filled shape, so that it is not lost on it.
SIGN_ON = {
    "marigold": "on-gold", "pale": "on-pale", "field": "on-field",
    "ink": "on-solid", "red": "on-solid",
}


def place_of_sign(sign: dict, below: list) -> list:
    """Gives the class of a sign that lies on a filled shape, if needed."""
    look = look_at(sign["x"], sign["y"], below)
    if look in SIGN_ON:
        return [SIGN_ON[look]]
    return []


def place_of_line(line: dict, below: list) -> list:
    """Gives "on-gold" for a straight line that lies on a yellow shape.

    A light line would be lost there, so it gets a dark ink, as on paper.
    """
    if line["shape"] != "line" or line["look"] not in ("line-ink", "line-red"):
        return []
    for share in (0.25, 0.5, 0.75):
        x = line["x1"] + (line["x2"] - line["x1"]) * share
        y = line["y1"] + (line["y2"] - line["y1"]) * share
        if look_at(x, y, below) != "marigold":
            return []
    return ["on-gold"]


def is_edge(shape: dict, after: dict | None) -> bool:
    """Says if a line is the dark edge below the next line.

    The map draws each line of a planet twice: a wide edge, then the line
    itself on the same points. On paper and on screen the edge is dark.
    """
    if after is None or shape["shape"] != "path" or after["shape"] != "path":
        return False
    if shape["look"] != "line-ink" or after["look"] == "line-ink":
        return False
    return shape["points"] == after["points"]


def shape_svg(shape: dict, more: list | None = None) -> str:
    """Takes one shape. Gives its SVG element.

    more are classes that say what lies behind it, see place_of_words.
    """
    more = list(more or [])
    kind = shape["shape"]
    if kind == "line":
        # A path, because old browsers cannot give a line a length.
        return (
            f'<path{classes(shape, *more)}{wide(shape)}{length(shape)} '
            f'd="M{number(shape["x1"])} {number(shape["y1"])}'
            f'L{number(shape["x2"])} {number(shape["y2"])}"/>'
        )
    if kind == "path":
        points = "L".join(
            f"{number(x)} {number(y)}" for x, y in shape["points"]
        )
        end = "Z" if shape["closed"] else ""
        return (
            f'<path{classes(shape, *more)}{wide(shape)}{length(shape)} '
            f'd="M{points}{end}"/>'
        )
    if kind == "circle":
        return (
            f'<circle{classes(shape)}{wide(shape)}{length(shape)} '
            f'cx="{number(shape["x"])}" cy="{number(shape["y"])}" '
            f'r="{number(shape["radius"])}"/>'
        )
    if kind == "box":
        corner = ""
        if shape["corner"]:
            corner = f' rx="{number(shape["corner"])}"'
        return (
            f'<rect{classes(shape)} x="{number(shape["x"])}" '
            f'y="{number(shape["y"])}" width="{number(shape["width"])}" '
            f'height="{number(shape["height"])}"{corner}/>'
        )
    if kind == "ring":
        return f'<path{classes(shape)} d="{ring_path(shape)}"/>'
    if kind == "words":
        more = [f"a-{shape['side']}", *more]
        if shape["bold"]:
            more.append("bold")
        return (
            f'<text{classes(shape, *more)} x="{number(shape["x"])}" '
            f'y="{number(shape["y"])}" font-size="{number(shape["size"])}">'
            f'{escape(shape["words"])}</text>'
        )
    if kind in ("planet", "sign"):
        name = f"z-{shape.get('number')}"
        if kind == "planet":
            name = f"p-{shape['name']}"
        size = shape["size"]
        return (
            f'<use{classes(shape, *more)} href="#{name}" '
            f'x="{number(shape["x"] - size / 2)}" '
            f'y="{number(shape["y"] - size / 2)}" '
            f'width="{number(size)}" height="{number(size)}"/>'
        )
    if kind == "land":
        path = land_path(
            shape["x"], shape["y"], shape["width"], shape["height"]
        )
        return f'<path{classes(shape)} d="{path}"/>'
    raise ValueError(f"Unknown shape: {kind}")


def scene_svg(graphic: dict) -> Markup:
    """Takes a drawing. Gives it as one SVG picture for a page."""
    parts = [
        f'<svg class="scene" viewBox="0 0 {number(graphic["width"])} '
        f'{number(graphic["height"])}" role="img" '
        f'aria-label="{escape(graphic["alt"])}">'
    ]
    shapes = graphic["shapes"]
    for index, shape in enumerate(shapes):
        below = shapes[:index]
        after = shapes[index + 1] if index + 1 < len(shapes) else None
        more = []
        if shape["shape"] == "words":
            more = place_of_words(shape, below)
        elif shape["shape"] == "sign":
            more = place_of_sign(shape, below)
        else:
            more = place_of_line(shape, below)
        if is_edge(shape, after):
            more.append("edge")
        if shape["look"] == "line-dots" and shape.get("move") == "trace":
            # A dotted line cannot draw itself, so it appears.
            shape = {**shape, "move": "fade"}
        parts.append(shape_svg(shape, more))
    parts.append("</svg>")
    return Markup("".join(parts))
