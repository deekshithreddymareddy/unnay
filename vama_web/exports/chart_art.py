"""Draw a birth chart into a PDF, with the same geometry as the website.

vama_web/kundli_view.py says where everything goes in a box of 400 x 400 units
that is counted from the top. A PDF is counted from the bottom, so a Board
turns one into the other.
"""

from reportlab.pdfbase.pdfmetrics import stringWidth

from vama.ashtakavarga import AVERAGE, MORE_EFFORT, STRONG

from ..chart_layout import NORTH, SIZE, SOUTH
from .look import (
    BODY, BOLD, HEADING, INK, MARIGOLD, DEEP, PALE, RED, RETRO_SIZE,
    RETRO_SPACE, RETRO_UP, TITLE, WHITE, colour, printed_planet, printed_sign,
)
from .ornaments import flower

LINE_WIDTH = 2  # of the houses, in chart units
BORDER = 42  # the band with the signs is this wide on each side
FRAME = 15  # the frame of a South Indian chart, on each side
# Signs with more ashtakavarga points are darker.
LEVEL_COLOURS = {STRONG: MARIGOLD, AVERAGE: PALE, MORE_EFFORT: WHITE}


class Board:
    """The square on the page where a chart is drawn."""

    def __init__(self, canvas, left, bottom, width, edge):
        """Takes the place on the page, and the units left free around it."""
        self.canvas = canvas
        self.left = left
        self.bottom = bottom
        self.edge = edge
        self.scale = width / (SIZE + 2 * edge)

    def x(self, units: float) -> float:
        """Takes a distance from the left in chart units. Gives points."""
        return self.left + (units + self.edge) * self.scale

    def y(self, units: float) -> float:
        """Takes a distance from the top in chart units. Gives points."""
        return self.bottom + (SIZE + self.edge - units) * self.scale

    def text(self, x, y, text, font, size, code, middle=True) -> None:
        """Writes text. x is its middle, or its left end."""
        self.canvas.setFont(font, size * self.scale)
        self.canvas.setFillColor(colour(code))
        if middle:
            self.canvas.drawCentredString(self.x(x), self.y(y), text)
        else:
            self.canvas.drawString(self.x(x), self.y(y), text)

    def shape(self, corners, fill, line=RED) -> None:
        """Takes corner points. Draws the filled shape with its outline."""
        path = self.canvas.beginPath()
        first, *others = corners
        path.moveTo(self.x(first[0]), self.y(first[1]))
        for x, y in others:
            path.lineTo(self.x(x), self.y(y))
        path.close()
        self.canvas.setFillColor(colour(fill))
        self.canvas.setStrokeColor(colour(line))
        self.canvas.setLineWidth(LINE_WIDTH * self.scale)
        self.canvas.setLineJoin(1)
        self.canvas.drawPath(path, fill=1, stroke=1)

    def picture(self, image, x, y, size) -> None:
        """Takes a picture and its middle. Draws it."""
        half = size / 2
        self.canvas.drawImage(
            image, self.x(x - half), self.y(y + half),
            size * self.scale, size * self.scale, mask="auto",
        )


def draw_planets(board: Board, planets: list[dict], marked: list[str]) -> None:
    """Takes the planets of one house. Draws pictures and short names.

    A marked planet gets a ring. All rings come first, so that none of them
    covers the name of the planet above.
    """
    canvas = board.canvas
    for planet in planets:
        if planet["name"] in marked:
            canvas.setFillColor(colour(WHITE))
            canvas.setStrokeColor(colour(RED))
            canvas.setLineWidth(1.5 * board.scale)
            canvas.circle(
                board.x(planet["x"]), board.y(planet["y"]),
                (planet["size"] / 2 - 1) * board.scale, fill=1, stroke=1,
            )
    for planet in planets:
        x = planet["x"]
        font = planet["font"]
        board.picture(
            printed_planet(planet["name"]), x, planet["y"], planet["size"]
        )

        name = planet["short"]
        base = planet["text_y"]
        name_width = stringWidth(name, BOLD, font)
        if not planet["retrograde"]:
            board.text(x, base, name, BOLD, font, INK)
            continue
        small = font * RETRO_SIZE
        r_width = RETRO_SPACE + stringWidth("R", BOLD, small)
        start = x - (name_width + r_width) / 2
        board.text(start, base, name, BOLD, font, INK, middle=False)
        board.text(
            start + name_width + RETRO_SPACE, base - font * RETRO_UP, "R",
            BOLD, small, RED, middle=False,
        )


def draw_border(board: Board, signs: list[dict]) -> None:
    """Draws the maroon band with the sign that belongs to each house, a
    flower in each corner and a thin line of gold on both sides."""
    canvas = board.canvas
    canvas.setFillColor(colour(DEEP))
    canvas.setStrokeColor(colour(MARIGOLD))
    canvas.setLineWidth(2 * board.scale)
    outside = SIZE + 2 * (BORDER - 2)
    canvas.rect(
        board.x(-BORDER + 2), board.y(SIZE + BORDER - 2),
        outside * board.scale, outside * board.scale, fill=1, stroke=1,
    )
    canvas.setLineWidth(1.2 * board.scale)
    canvas.rect(
        board.x(-5), board.y(SIZE + 5), (SIZE + 10) * board.scale,
        (SIZE + 10) * board.scale, fill=0, stroke=1,
    )
    near = -BORDER / 2 - 2
    for x in (near, SIZE - near):
        for y in (near, SIZE - near):
            flower(canvas, board.x(x), board.y(y), 27 * board.scale, 8,
                   MARIGOLD, DEEP, DEEP)
    for place, sign in enumerate(signs):
        code = MARIGOLD
        if place == 0:
            # The first one is the sign of the lagna.
            code = WHITE
            canvas.setFillColor(colour(RED))
            canvas.circle(
                board.x(sign["x"]), board.y(sign["y"]), 17 * board.scale,
                fill=1, stroke=0,
            )
        board.picture(printed_sign(sign["sign"], code), sign["x"], sign["y"],
                      24)


def draw_north(board: Board, drawing: dict, marked: list[str]) -> None:
    """Draws a chart in North Indian style, with the signs around it."""
    draw_border(board, drawing["border"])
    for number, house in enumerate(drawing["north"], start=1):
        fill = WHITE
        if house["is_lagna"]:
            fill = PALE
        board.shape(NORTH[number].polygon, fill)
    for house in drawing["north"]:
        x, y = house["label"]
        board.text(x, y + 5.5, str(house["sign_number"]), BOLD, 16.5, RED)
        draw_planets(board, house["planets"], marked)


def draw_middle(board: Board, texts: list[str]) -> None:
    """Writes the texts in the empty middle of a South Indian chart."""
    top = 218 - 12 * len(texts)
    for number, text in enumerate(texts):
        font = BODY
        size = 16.5
        if number == 0:
            font = HEADING
            size = 21
        board.text(200, top + 24 * number, text, font, size, INK)


def draw_corner(board: Board, x: float, y: float) -> None:
    """Draws the red corner that marks the lagna in a South Indian chart."""
    path = board.canvas.beginPath()
    path.moveTo(board.x(x + 82), board.y(y))
    path.lineTo(board.x(x + 100), board.y(y))
    path.lineTo(board.x(x + 100), board.y(y + 18))
    path.close()
    board.canvas.setFillColor(colour(RED))
    board.canvas.drawPath(path, fill=1, stroke=0)


def draw_south(
    board: Board, drawing: dict, marked: list[str], middle: list[str]
) -> None:
    """Draws a chart in South Indian style, in a maroon frame."""
    canvas = board.canvas
    canvas.setFillColor(colour(DEEP))
    canvas.setStrokeColor(colour(MARIGOLD))
    for edge, width in ((FRAME - 2, 2), (5, 1.2)):
        canvas.setLineWidth(width * board.scale)
        size = (SIZE + 2 * edge) * board.scale
        canvas.rect(board.x(-edge), board.y(SIZE + edge), size, size, fill=1,
                    stroke=1)
    board.shape(((0, 0), (SIZE, 0), (SIZE, SIZE), (0, SIZE)), WHITE)
    for square in drawing["south"]:
        x = square["x"]
        y = square["y"]
        fill = WHITE
        if square["is_lagna"]:
            fill = PALE
        board.shape(
            ((x, y), (x + 100, y), (x + 100, y + 100), (x, y + 100)), fill
        )
    for square in drawing["south"]:
        if square["is_lagna"]:
            draw_corner(board, square["x"], square["y"])
        x, y = square["label"]
        board.text(x, y, square["sign"], BODY, 16.5, INK, middle=False)
        draw_planets(board, square["planets"], marked)
    draw_middle(board, middle)


def draw_chart(
    canvas, left, bottom, width, drawing, style="north", marked=(), middle=()
) -> None:
    """Draws one birth chart as a square on the page.

    drawing comes from kundli_view, style is "north" or "south", marked lists
    planets that get a ring, and middle the texts in a South Indian chart.
    """
    canvas.saveState()
    if style == "south":
        board = Board(canvas, left, bottom, width, FRAME)
        draw_south(board, drawing, list(marked), list(middle))
    else:
        board = Board(canvas, left, bottom, width, BORDER)
        draw_north(board, drawing, list(marked))
    canvas.restoreState()


def middle_of(corners) -> tuple[float, float]:
    """Takes the corners of a house. Gives the point in its middle."""
    total_x = 0
    total_y = 0
    for x, y in corners:
        total_x += x
        total_y += y
    return total_x / len(corners), total_y / len(corners)


def draw_points(
    canvas, left, bottom, width, squares, total, style="north"
) -> None:
    """Draws the ashtakavarga points of the twelve signs in a chart.

    squares is a list with sign, sign_index, house, points, level and
    is_lagna.
    """
    canvas.saveState()
    board = Board(canvas, left, bottom, width, 2)
    for square in squares:
        fill = LEVEL_COLOURS[square["level"]]
        if style == "south":
            region = SOUTH[square["sign_index"]]
        else:
            region = NORTH[square["house"]]
        board.shape(region.polygon, fill)
    for square in squares:
        if style == "south":
            region = SOUTH[square["sign_index"]]
            x, y = region.polygon[0]
            if square["is_lagna"]:
                draw_corner(board, x, y)
            board.text(region.label[0], region.label[1], square["sign"], BODY,
                       16.5, INK, middle=False)
            board.text(x + 50, y + 68, str(square["points"]), TITLE, 27, INK)
        else:
            region = NORTH[square["house"]]
            x, y = region.label
            board.text(x, y + 5.5, str(square["sign_index"] + 1), BOLD, 16.5,
                       INK)
            x, y = middle_of(region.polygon)
            board.text(x, y + 9, str(square["points"]), TITLE, 27, INK)
    if style == "south":
        board.text(200, 206, f"{total} points", HEADING, 21, INK)
    canvas.restoreState()
