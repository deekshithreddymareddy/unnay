"""Draws the shapes of a drawing (vama/drawing.py) in a PDF.

The website does the same in vama_web/scenes.py.
"""

import math

from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import Flowable
from reportlab.platypus.doctemplate import NullActionFlowable

from vama.drawing import SMALLEST_TEXT

from ..scenes import land_outlines, map_point
from .blocks import Picture, text
from .flow import Figure, spaces_and_heights
from .look import (
    BODY, BOLD, GREY, INK, LINE, MARIGOLD, MUTED, ON_DEEP, PALE, PAPER, RED,
    SEA, WHITE, colour, printable, printed_planet, printed_sign,
)

# The filling and the edge of each look. On paper, white has a thin light
# edge, so that an "empty" box can be seen on the white page.
FILL_COLOURS = {
    "ink": (INK, None), "field": (GREY, None), "red": (RED, None),
    "marigold": (MARIGOLD, None), "pale": (PALE, None),
    "paper": (PAPER, None), "white": (WHITE, LINE), "night": (SEA, None),
    "open": (WHITE, INK), "soft": (None, LINE),
}
LINE_COLOURS = {
    "line-ink": INK, "line-red": RED, "line-marigold": MARIGOLD,
    "line-soft": LINE, "line-light": ON_DEEP, "line-dots": GREY,
}
WORD_COLOURS = {
    "text": INK, "muted": MUTED, "light": WHITE, "accent": MARIGOLD,
    "alert": RED,
}
# How large a unit is on paper, in points. A drawing is at most this high.
LARGEST_SCALE = 1.1
MOST_HEIGHT = 310
# A drawing that may shrink to fit the rest of a page is never made smaller
# than this share of its size, and never so small that its smallest words
# (SMALLEST_TEXT units) are smaller than this, in points: the size of the
# note above the drawing.
SMALLEST_SHARE = 0.65
SMALLEST_WORDS = 9
# The legend below the note: the size of its words (that of a note), of its
# lines, and of the small sample of each look.
LEGEND_SIZE = 9
LEGEND_LEADING = 13
SWATCH = 9
LINE_SWATCH = 16
# A drawing with text next to it, on a page at least WIDE points wide.
BESIDE_WIDTHS = (236, 224, 248, 262)
COLUMN_SPACE = 20
WIDE = 420


class Painter:
    """Draws shapes on a PDF page, with y counted from the top."""

    def __init__(self, canvas, height: float, scale: float):
        """Takes the page, the height on paper and the size of one unit."""
        self.canvas = canvas
        self.height = height
        self.scale = scale

    def x(self, value: float) -> float:
        """Takes x in units. Gives it on paper."""
        return value * self.scale

    def y(self, value: float) -> float:
        """Takes y in units from the top. Gives it on paper from the bottom."""
        return self.height - value * self.scale

    def use(self, shape: dict) -> dict:
        """Sets the colours of a shape. Gives what is filled and drawn."""
        look = shape["look"]
        canvas = self.canvas
        canvas.setDash()
        if look in LINE_COLOURS:
            canvas.setStrokeColor(colour(LINE_COLOURS[look]))
            canvas.setLineWidth(shape.get("wide", 1.5) * self.scale)
            canvas.setLineCap(1)
            canvas.setLineJoin(1)
            if look == "line-dots":
                canvas.setDash([0.1, 4 * self.scale])
            return {"fill": 0, "stroke": 1}
        fill, edge = FILL_COLOURS[look]
        if fill:
            canvas.setFillColor(colour(fill))
        if edge:
            canvas.setStrokeColor(colour(edge))
            canvas.setLineWidth(1.2 * self.scale)
        return {"fill": 1 if fill else 0, "stroke": 1 if edge else 0}

    def outline(self, points: list, closed: bool, how: dict) -> None:
        """Takes points in units. Draws the line or the area they enclose."""
        path = self.canvas.beginPath()
        first = True
        for x, y in points:
            if first:
                path.moveTo(self.x(x), self.y(y))
                first = False
            else:
                path.lineTo(self.x(x), self.y(y))
        if closed:
            path.close()
        self.canvas.drawPath(path, **how)

    def paint(self, shape: dict) -> None:
        """Takes one shape and draws it."""
        painters = {
            "line": self.paint_line, "path": self.paint_path,
            "circle": self.paint_circle, "box": self.paint_box,
            "ring": self.paint_ring, "words": self.paint_words,
            "planet": self.paint_planet, "sign": self.paint_sign,
            "land": self.paint_land,
        }
        painters[shape["shape"]](shape)

    def paint_line(self, shape: dict) -> None:
        """Draws a straight line."""
        self.use(shape)
        self.canvas.line(
            self.x(shape["x1"]), self.y(shape["y1"]),
            self.x(shape["x2"]), self.y(shape["y2"]),
        )

    def paint_path(self, shape: dict) -> None:
        """Draws a line through many points, or a filled area."""
        self.outline(shape["points"], shape["closed"], self.use(shape))

    def paint_circle(self, shape: dict) -> None:
        """Draws a circle."""
        self.canvas.circle(
            self.x(shape["x"]), self.y(shape["y"]),
            shape["radius"] * self.scale, **self.use(shape),
        )

    def paint_box(self, shape: dict) -> None:
        """Draws a rectangle, with round corners if it has any."""
        width = shape["width"] * self.scale
        height = shape["height"] * self.scale
        left = self.x(shape["x"])
        bottom = self.y(shape["y"]) - height
        how = self.use(shape)
        corner = min(shape["corner"] * self.scale, width / 2, height / 2)
        if corner > 0.5:
            self.canvas.roundRect(left, bottom, width, height, corner, **how)
        else:
            self.canvas.rect(left, bottom, width, height, **how)

    def paint_ring(self, shape: dict) -> None:
        """Draws a piece of a ring.

        reportlab counts angles against the clock and from the right.
        """
        how = self.use(shape)
        x, y = self.x(shape["x"]), self.y(shape["y"])
        sweep = min(shape["end"] - shape["start"], 359.99)
        first = 90 - shape["start"]
        path = self.canvas.beginPath()
        outer = shape["outer"] * self.scale
        inner = shape["inner"] * self.scale
        turned = math.radians(first)
        path.moveTo(x + outer * math.cos(turned), y + outer * math.sin(turned))
        path.arcTo(x - outer, y - outer, x + outer, y + outer, first, -sweep)
        if inner > 0:
            path.arcTo(
                x - inner, y - inner, x + inner, y + inner, first - sweep,
                sweep,
            )
        else:
            path.lineTo(x, y)
        path.close()
        self.canvas.drawPath(path, **how)

    def paint_words(self, shape: dict) -> None:
        """Writes one line of text."""
        font = BOLD if shape["bold"] else BODY
        words = printable(shape["words"])
        size = shape["size"] * self.scale
        x = self.x(shape["x"])
        width = stringWidth(words, font, size)
        if shape["side"] == "middle":
            x -= width / 2
        elif shape["side"] == "end":
            x -= width
        self.canvas.setFillColor(colour(WORD_COLOURS[shape["look"]]))
        self.canvas.setFont(font, size)
        self.canvas.drawString(x, self.y(shape["y"]), words)

    def picture(self, image, shape: dict) -> None:
        """Puts a picture where the shape is."""
        size = shape["size"] * self.scale
        self.canvas.drawImage(
            image, self.x(shape["x"]) - size / 2,
            self.y(shape["y"]) - size / 2, size, size, mask="auto",
        )

    def paint_planet(self, shape: dict) -> None:
        """Draws a planet."""
        self.picture(printed_planet(shape["name"]), shape)

    def paint_sign(self, shape: dict) -> None:
        """Draws the sign of the zodiac in the colour of its look."""
        code = LINE_COLOURS[shape["look"]]
        self.picture(printed_sign(shape["number"], code), shape)

    def paint_land(self, shape: dict) -> None:
        """Draws the continents."""
        how = self.use(shape)
        for outline in land_outlines():
            points = []
            for longitude, latitude in outline:
                points.append(map_point(shape, longitude, latitude))
            self.outline(points, True, how)


def scale_for(graphic: dict, width: float) -> float:
    """Takes a drawing and the room on the page. Gives the size of one unit."""
    readable = SMALLEST_WORDS / SMALLEST_TEXT
    return min(
        LARGEST_SCALE, width / graphic["width"],
        max(MOST_HEIGHT / graphic["height"], readable),
    )


def paint_swatch(canvas, x: float, base: float, look: str) -> float:
    """Draws the small sample of one look, standing on a line of text.

    Gives its width. A line look is drawn as a short line, a filled look as
    a small square.
    """
    middle = base + LEGEND_SIZE * 0.32
    if look in LINE_COLOURS:
        canvas.setStrokeColor(colour(LINE_COLOURS[look]))
        canvas.setLineWidth(2)
        canvas.setLineCap(1)
        canvas.setDash()
        if look == "line-dots":
            canvas.setDash([0.1, 4])
        canvas.line(x + 1, middle, x + LINE_SWATCH - 1, middle)
        canvas.setDash()
        return LINE_SWATCH
    fill, edge = FILL_COLOURS.get(look, (None, LINE))
    if fill:
        canvas.setFillColor(colour(fill))
    if edge:
        canvas.setStrokeColor(colour(edge))
        canvas.setLineWidth(1)
    # The edge stays inside the square, so that every sample has one size.
    canvas.roundRect(
        x + 0.5, middle - SWATCH / 2 + 0.5, SWATCH - 1, SWATCH - 1, 1.5,
        fill=1 if fill else 0, stroke=1 if edge else 0,
    )
    return SWATCH


def swatch_width(look: str) -> float:
    """Takes a look. Gives the width of its sample in the legend."""
    if look in LINE_COLOURS:
        return LINE_SWATCH
    return SWATCH


def legend_block(items: list[dict], width: float) -> Picture | None:
    """Takes the legend of a drawing, [{"look", "label"}], and the width.

    Gives the samples and their words in as many lines as needed, or None
    for a drawing without a legend (every report saved before it had one).
    """
    places = []
    x = 0.0
    line = 0
    for item in items or []:
        look = item.get("look", "")
        words = printable(item.get("label", ""))
        if not words:
            continue
        needed = swatch_width(look) + 6 + stringWidth(words, BODY, LEGEND_SIZE)
        if x > 0 and x + needed > width:
            x = 0.0
            line += 1
        places.append((x, line, look, words))
        x += needed + 16
    if not places:
        return None
    lines = line + 1

    def paint(canvas, _width, height):
        """Draws each sample with its words."""
        for left, row, look, words in places:
            base = height - LEGEND_LEADING * row - 10.5
            drawn = paint_swatch(canvas, left, base, look)
            canvas.setFillColor(colour(MUTED))
            canvas.setFont(BODY, LEGEND_SIZE)
            canvas.drawString(left + drawn + 6, base, words)

    return Picture(LEGEND_LEADING * lines, paint)


def scene_painter(graphic: dict, width: float, scale: float):
    """Takes a drawing, the room and the size of a unit. Gives the function
    that draws all shapes from back to front, in the middle of the page."""

    def paint(canvas, _width, height):
        """Draws the shapes."""
        canvas.saveState()
        canvas.translate((width - graphic["width"] * scale) / 2, 0)
        painter = Painter(canvas, height, scale)
        for shape in graphic["shapes"]:
            painter.paint(shape)
        canvas.restoreState()

    return paint


def words_above(graphic: dict, width: float) -> list[Flowable]:
    """Takes a drawing. Gives its title, its note and its legend, if any."""
    blocks = [
        text(graphic["title"], "small heading"), text(graphic["note"], "note"),
    ]
    legend = legend_block(graphic.get("legend", []), width)
    if legend is not None:
        legend.spaceBefore = 4
        blocks.append(legend)
    return blocks


class FittingScene(Figure):
    """A drawing with its title, note and legend, as one block.

    When the page has a little less room than the drawing needs, the drawing
    is made up to about a third smaller (SMALLEST_SHARE), so that it still
    fits there and the page above is not left half empty. Otherwise it waits
    for the next page, and the text goes on.
    """

    def __init__(self, graphic: dict, width: float):
        """Takes the drawing and the width of the text column."""
        super().__init__()
        self.graphic = graphic
        self.room_width = width
        self.full_scale = scale_for(graphic, width)
        self.scale = self.full_scale
        self.above = words_above(graphic, width)
        self.heights: list[float] = []
        self.spaceBefore = 6
        self.spaceAfter = 11

    def smallest_scale(self) -> float:
        """Gives the smallest size of a unit that the drawing may have."""
        return min(self.full_scale, max(
            self.full_scale * SMALLEST_SHARE, SMALLEST_WORDS / SMALLEST_TEXT,
        ))

    def wrap(self, width, height):
        """Takes the free space. Gives the size, smaller if that fits."""
        self.width = width
        self.heights = []
        for block in self.above:
            self.heights.append(
                block.wrap(width, height)[1] + block.getSpaceAfter()
                + block.getSpaceBefore()
            )
        words = sum(self.heights) + 6
        self.scale = self.full_scale
        drawing = self.graphic["height"] * self.scale
        if words + drawing > height:
            smaller = (height - words) / self.graphic["height"]
            if smaller >= self.smallest_scale():
                self.scale = smaller
                drawing = self.graphic["height"] * smaller
        self.height = words + drawing
        return width, self.height

    def split(self, width, height):
        """It is never split: it goes to the next page whole."""
        return []

    def draw(self):
        """Draws the words, then the drawing below them."""
        top = self.height
        for block, height in zip(self.above, self.heights):
            top -= block.getSpaceBefore()
            own = block.wrap(self.width, self.height)[1]
            block.drawOn(self.canv, 0, top - own)
            top -= height - block.getSpaceBefore()
        drawing = self.graphic["height"] * self.scale
        paint = scene_painter(self.graphic, self.width, self.scale)
        self.canv.saveState()
        self.canv.translate(0, top - 6 - drawing)
        paint(self.canv, self.width, drawing)
        self.canv.restoreState()


class SceneRow(Figure):
    """Two drawings next to each other."""

    def __init__(self, left: dict, right: dict, width: float):
        """Takes the two drawings and the width of the text column."""
        super().__init__()
        self.half = (width - COLUMN_SPACE) / 2
        self.scenes = (
            FittingScene(left, self.half), FittingScene(right, self.half),
        )
        self.spaceBefore = 6
        self.spaceAfter = 11

    def wrap(self, width, height):
        """Takes the free space. Gives the size of the row."""
        self.width = width
        self.height = max(
            scene.wrap(self.half, height)[1] for scene in self.scenes
        )
        return width, self.height

    def split(self, width, height):
        """It is never split."""
        return []

    def draw(self):
        """Draws both, with their titles on one line."""
        for number, scene in enumerate(self.scenes):
            scene.drawOn(
                self.canv, number * (self.half + COLUMN_SPACE),
                self.height - scene.height,
            )


class SceneBeside(Flowable):
    """A drawing at the right, with the text of its section at the left.

    Where a page has no room for the row, the text runs over the full width
    and the drawing waits for the next page.
    """

    def __init__(
        self, left: list[Flowable], graphic: dict, width: float,
        scene_width: float,
    ):
        """Takes the blocks for the left column, the drawing, the width of
        the text column and that of the drawing."""
        super().__init__()
        self.left = left
        self.graphic = graphic
        self.room_width = width
        self.scene_width = scene_width
        self.scene = FittingScene(graphic, scene_width)
        self.left_width = width - scene_width - COLUMN_SPACE
        self.spaceBefore = 4
        self.spaceAfter = 9

    def wrap(self, width, height):
        """Takes the free space. Gives the size of the row."""
        self.width = width
        self.left_height = spaces_and_heights(self.left, self.left_width)
        tall = self.scene.wrap(self.scene_width, 100000)[1]
        self.height = max(tall, self.left_height)
        return width, self.height

    def split(self, width, height):
        """Takes the free space. Gives the text and the drawing one by one,
        or [] at the end of a page."""
        if height < 70:
            return []
        return [NullActionFlowable(), *self.left,
                FittingScene(self.graphic, self.room_width)]

    def draw(self):
        """Draws the text and then the drawing."""
        top = self.height
        before = 0.0
        for number, block in enumerate(self.left):
            if number:
                top -= max(before, block.getSpaceBefore())
            tall = block.wrap(self.left_width, 100000)[1]
            block.drawOn(self.canv, 0, top - tall)
            top -= tall
            before = block.getSpaceAfter()
        self.scene.drawOn(
            self.canv, self.left_width + COLUMN_SPACE,
            self.height - self.scene.height,
        )


def beside_blocks(
    graphic: dict, paragraphs: list[Flowable], boxes: list[Flowable],
    width: float,
) -> tuple[list[Flowable], list[Flowable]]:
    """Takes a drawing, the paragraphs and boxes of its section and the
    width of the text column.

    Gives the blocks with the paragraphs and the drawing next to them, and
    the boxes that are left. If there is too little text for the height of
    the drawing, the drawing stands below the text, in the middle.
    """
    best = None
    for scene_width in BESIDE_WIDTHS:
        left_width = width - scene_width - COLUMN_SPACE
        tall = FittingScene(graphic, scene_width).wrap(
            scene_width, 100000
        )[1]
        waiting = list(paragraphs)
        rest = list(boxes)
        left: list[Flowable] = []
        for queue in (waiting, rest):
            while queue:
                room = spaces_and_heights(left + [queue[0]], left_width)
                if room > tall + 24:
                    break
                left.append(queue.pop(0))
            if waiting:
                break
        if not left:
            continue
        # How much one column is longer than the other.
        gap = abs(tall - spaces_and_heights(left, left_width))
        if gap < tall * 0.34 and (best is None or gap < best[0]):
            best = (gap, scene_width, left, waiting, rest)
    if best is None:
        return [*paragraphs, FittingScene(graphic, width)], list(boxes)
    _, scene_width, left, waiting, rest = best
    return [SceneBeside(left, graphic, width, scene_width), *waiting], rest


def scenes_blocks(graphics: list[dict], width: float) -> list[Flowable]:
    """Takes the drawings of a section and the width of the text column.
    Gives them two in a row, or below each other on a narrow page."""
    blocks: list[Flowable] = []
    number = 0
    while number < len(graphics):
        pair = graphics[number:number + 2]
        if len(pair) == 2 and width >= WIDE:
            blocks.append(SceneRow(pair[0], pair[1], width))
            number += 2
            continue
        blocks.append(FittingScene(pair[0], width))
        number += 1
    return blocks
