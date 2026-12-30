"""A square picture of the birth chart for Instagram, WhatsApp and so on.

It shows no name and no birth date, time or place. The file holds nothing but
the picture itself.
"""

from functools import lru_cache
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont

from ..chart_layout import NORTH, SIZE
from .look import (
    BODY, BOLD, FONT_FOLDER, HEADING, RETRO_SIZE, RETRO_SPACE, RETRO_UP,
    TITLE, planet_art, sign_art,
)
from .pages import BRAND
from .picture_colours import (
    INK, MARIGOLD, NIGHT, ON_NIGHT, PALE, RED, WHITE,
)

PICTURE = 1080  # the finished width and height in pixels
# Everything is drawn twice as large and then made smaller, because Pillow
# draws lines and circles with hard edges.
DETAIL = 2

CHART = 756  # width of the chart with its border
CHART_TOP = 146
BORDER = 42  # width of the band with the signs, in chart units

ORBITS = "#24275a"  # thin circles, a little lighter than the night
STARS = (
    (64, 92, 3), (148, 40, 2), (232, 108, 2), (330, 50, 2), (742, 44, 2),
    (842, 104, 3), (934, 48, 2), (1020, 120, 3), (40, 260, 2), (96, 396, 3),
    (30, 560, 2), (112, 700, 2), (52, 846, 3), (1050, 300, 2), (980, 430, 2),
    (1042, 590, 3), (990, 742, 2), (1048, 880, 2), (130, 1030, 2),
    (950, 1040, 2), (540, 1060, 2),
)
# Planets beside the chart: left, top and size.
AROUND = (
    ("Saturn", 886, 40, 150), ("Moon", 58, 130, 66),
    ("Jupiter", -46, 470, 132), ("Venus", 1006, 640, 92),
    ("Mars", 48, 770, 58),
)


@lru_cache(maxsize=None)
def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    """Takes a font and its size in the large drawing. Gives it ready to use.

    The simple layout gives the same picture on every computer.
    """
    return ImageFont.truetype(
        str(FONT_FOLDER / f"{name}.ttf"), size,
        layout_engine=ImageFont.Layout.BASIC,
    )


class Sheet:
    """The large drawing. Places are in pixels of the finished picture."""

    def __init__(self):
        """Starts with an empty night sky."""
        size = (PICTURE * DETAIL, PICTURE * DETAIL)
        self.image = Image.new("RGB", size, NIGHT)
        self.pen = ImageDraw.Draw(self.image)

    def circle(self, x, y, radius, fill=None, line=None, width=0) -> None:
        """Draws a circle around a point."""
        box = [(x - radius) * DETAIL, (y - radius) * DETAIL,
               (x + radius) * DETAIL, (y + radius) * DETAIL]
        self.pen.ellipse(
            box, fill=fill, outline=line, width=round(width * DETAIL)
        )

    def paste(self, picture, x, y, size) -> None:
        """Takes a picture and its middle. Draws it."""
        pixels = max(round(size * DETAIL), 1)
        small = picture.resize((pixels, pixels), Image.Resampling.LANCZOS)
        left = round((x - size / 2) * DETAIL)
        top = round((y - size / 2) * DETAIL)
        self.image.paste(small, (left, top), small)

    def text(self, x, y, words, name, size, fill, anchor="ms") -> None:
        """Writes words. With anchor "ms", x is the middle of the line."""
        self.pen.text(
            (x * DETAIL, y * DETAIL), words, fill=fill, anchor=anchor,
            font=font(name, round(size * DETAIL)),
        )

    def width(self, words, name, size) -> float:
        """Gives how wide the words are."""
        pixels = font(name, round(size * DETAIL)).getlength(words)
        return pixels / DETAIL

    def line(self, points, fill, width) -> None:
        """Draws a closed line through the points, with round corners."""
        scaled = []
        for x, y in points:
            scaled.append((x * DETAIL, y * DETAIL))
        scaled.append(scaled[0])
        scaled.append(scaled[1])
        self.pen.line(
            scaled, fill=fill, width=round(width * DETAIL), joint="curve"
        )

    def shape(self, points, fill) -> None:
        """Fills the shape between the points."""
        scaled = []
        for x, y in points:
            scaled.append((x * DETAIL, y * DETAIL))
        self.pen.polygon(scaled, fill=fill)

    def rectangle(self, left, top, right, bottom, fill, line, width) -> None:
        """Draws a filled rectangle with an outline."""
        self.pen.rectangle(
            [left * DETAIL, top * DETAIL, right * DETAIL, bottom * DETAIL],
            fill=fill, outline=line, width=round(width * DETAIL),
        )


class Place:
    """Turns the 400 x 400 units of a chart into pixels."""

    def __init__(self, left: float, top: float, width: float, edge: float):
        """Takes the square in pixels and the units left free around it."""
        self.left = left
        self.top = top
        self.edge = edge
        self.scale = width / (SIZE + 2 * edge)

    def point(self, x: float, y: float) -> tuple[float, float]:
        """Takes a point in chart units. Gives it in pixels."""
        return (self.left + (x + self.edge) * self.scale,
                self.top + (y + self.edge) * self.scale)

    def points(self, corners) -> list[tuple[float, float]]:
        """Takes several points in chart units. Gives them in pixels."""
        return [self.point(x, y) for x, y in corners]


def draw_planets(sheet: Sheet, place: Place, planets: list[dict]) -> None:
    """Draws the planets of one house with their short names."""
    scale = place.scale
    for planet in planets:
        x, y = place.point(planet["x"], planet["y"])
        sheet.paste(planet_art(planet["name"]), x, y, planet["size"] * scale)
        size = planet["font"] * scale
        name = planet["short"]
        x, base = place.point(planet["x"], planet["text_y"])
        if not planet["retrograde"]:
            sheet.text(x, base, name, BOLD, size, INK)
            continue
        small = size * RETRO_SIZE
        space = RETRO_SPACE * scale
        name_width = sheet.width(name, BOLD, size)
        left = x - (name_width + space + sheet.width("R", BOLD, small)) / 2
        sheet.text(left, base, name, BOLD, size, INK, "ls")
        sheet.text(left + name_width + space, base - size * RETRO_UP, "R",
                   BOLD, small, RED, "ls")


def draw_north(sheet: Sheet, place: Place, drawing: dict) -> None:
    """Draws the North Indian chart with the signs around it."""
    scale = place.scale
    left, top = place.point(-BORDER + 2, -BORDER + 2)
    right, bottom = place.point(SIZE + BORDER - 2, SIZE + BORDER - 2)
    sheet.rectangle(left, top, right, bottom, NIGHT, MARIGOLD, 2 * scale)
    for number, sign in enumerate(drawing["border"]):
        x, y = place.point(sign["x"], sign["y"])
        code = MARIGOLD
        if number == 0:
            code = WHITE
            sheet.circle(x, y, 17 * scale, fill=RED)
        sheet.paste(sign_art(sign["sign"], code), x, y, 24 * scale)

    for number, house in enumerate(drawing["north"], start=1):
        fill = WHITE
        if house["is_lagna"]:
            fill = PALE
        sheet.shape(place.points(NORTH[number].polygon), fill)
    for region in NORTH.values():
        sheet.line(place.points(region.polygon), RED, 2 * scale)
    for house in drawing["north"]:
        x, y = place.point(house["label"][0], house["label"][1] + 5.5)
        sheet.text(x, y, str(house["sign_number"]), BOLD, 16.5 * scale, RED)
        draw_planets(sheet, place, house["planets"])


def draw_south(
    sheet: Sheet, place: Place, drawing: dict, middle: list[str]
) -> None:
    """Draws the South Indian chart with texts in its middle."""
    scale = place.scale
    whole = ((0, 0), (SIZE, 0), (SIZE, SIZE), (0, SIZE))
    sheet.shape(place.points(whole), WHITE)
    squares = []
    for square in drawing["south"]:
        x = square["x"]
        y = square["y"]
        corners = place.points(
            ((x, y), (x + 100, y), (x + 100, y + 100), (x, y + 100))
        )
        squares.append(corners)
        if square["is_lagna"]:
            sheet.shape(corners, PALE)
            sheet.shape(place.points(
                ((x + 82, y), (x + 100, y), (x + 100, y + 18))
            ), RED)
    for corners in squares:
        sheet.line(corners, RED, 2 * scale)
    for square in drawing["south"]:
        x, y = place.point(*square["label"])
        sheet.text(x, y, square["sign"], BODY, 16.5 * scale, INK, "ls")
        draw_planets(sheet, place, square["planets"])
    for number, words in enumerate(middle):
        x, y = place.point(200, 218 - 12 * len(middle) + 24 * number)
        if number == 0:
            sheet.text(x, y, words, HEADING, 21 * scale, INK)
        else:
            sheet.text(x, y, words, BODY, 16.5 * scale, INK)


def draw_sky(sheet: Sheet) -> None:
    """Draws the circles, the stars and the planets beside the chart."""
    middle = CHART_TOP + CHART / 2
    for radius in (470, 560, 650, 740):
        sheet.circle(PICTURE / 2, middle, radius, line=ORBITS, width=2)
    for x, y, size in STARS:
        fill = WHITE
        if size > 2:
            fill = PALE
        sheet.circle(x, y, size / 1.6, fill=fill)
    for name, left, top, size in AROUND:
        sheet.paste(planet_art(name), left + size / 2, top + size / 2, size)


def draw_facts(sheet: Sheet, view: dict) -> None:
    """Writes rashi, nakshatra and lagna in three columns at the bottom."""
    facts = (
        ("Rashi", view["moon"]["rashi"]),
        ("Nakshatra", view["moon"]["nakshatra"]),
        ("Lagna", view["lagna"]["rashi"]),
    )
    column = 330
    size = 46.0
    for _, value in facts:
        while sheet.width(value, TITLE, size) > column - 24:
            size -= 1
    for number, (name, value) in enumerate(facts):
        x = PICTURE / 2 + (number - 1) * column
        sheet.text(x, 958, name, BODY, 29, ON_NIGHT)
        sheet.text(x, 1010, value, TITLE, size, MARIGOLD)


def share_image(view: dict, style: str = "north") -> bytes:
    """Takes the dict from kundli_view. Gives a PNG of 1080 x 1080 pixels.

    style is "north" or "south".
    """
    sheet = Sheet()
    draw_sky(sheet)
    sheet.text(PICTURE / 2, 100, BRAND, TITLE, 76, MARIGOLD)
    left = (PICTURE - CHART) / 2
    if style == "south":
        place = Place(left, CHART_TOP, CHART, 2)
        middle = ["Birth chart", f"{view['lagna']['rashi']} lagna"]
        draw_south(sheet, place, view["d1"], middle)
    else:
        place = Place(left, CHART_TOP, CHART, BORDER)
        draw_north(sheet, place, view["d1"])
    draw_facts(sheet, view)

    finished = sheet.image.resize(
        (PICTURE, PICTURE), Image.Resampling.LANCZOS
    )
    output = BytesIO()
    finished.save(output, "PNG", compress_level=7)
    return output.getvalue()
