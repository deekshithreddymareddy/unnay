"""The PDF of a gift card: one A5 page, wider than high.

The left side has the greeting on the night sky. The right side has the names,
the giver's own line, what the gift is and how to open it, with a square code
that a phone camera reads. A home printer puts it on half a sheet of A4.
"""

from io import BytesIO

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.pagesizes import A5, landscape
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

from vama.reports.base import MINIMUM_AGE

from .biodata_file import wrapped
from .look import (
    BODY, BOLD, CREAM, FIELD, HEADING, INK, MARIGOLD, MUTED, ON_DEEP, TITLE,
    WHITE, colour, load_fonts, pdf_lock, planet_art,
)
from .pages import (
    BRAND, balanced_lines, fitting_size, paint_wall, short_address,
)

WIDTH, HEIGHT = landscape(A5)
DARK_WIDTH = 226  # the dark side with the greeting
EDGE = 30  # free space around the words
LEFT = DARK_WIDTH + EDGE
WIDE = WIDTH - LEFT - EDGE
CODE_SIZE = 104  # the square code
# Planets on the dark side: name, middle from the left, from the top, size.
AROUND = (("Jupiter", 178, 66, 92), ("Venus", 50, 104, 34),
          ("Moon", 44, 352, 50))


def paint_greeting(canvas: Canvas, greeting: str) -> None:
    """Draws the dark side with the greeting in its middle."""
    paint_wall(canvas, 0, 0, DARK_WIDTH, HEIGHT)
    for name, across, down, size in AROUND:
        canvas.drawImage(
            ImageReader(planet_art(name)), across - size / 2,
            HEIGHT - down - size / 2, size, size, mask="auto",
        )
    lines = balanced_lines(greeting, TITLE, 32, DARK_WIDTH - 2 * EDGE)
    y = HEIGHT / 2 + (len(lines) - 1) * 18 - 14
    canvas.setFillColor(colour(WHITE))
    for line in lines:
        canvas.setFont(TITLE, fitting_size(line, TITLE, 32,
                                           DARK_WIDTH - 2 * EDGE))
        canvas.drawString(EDGE, y, line)
        y -= 36
    canvas.setFillColor(colour(MARIGOLD))
    canvas.rect(EDGE, y + 14, 44, 3, fill=1, stroke=0)
    canvas.setFillColor(colour(ON_DEEP))
    canvas.setFont(BOLD, 10)
    canvas.drawRightString(DARK_WIDTH - 20, 26, BRAND)


def paint_words(canvas: Canvas, words: str, font: str, size: float,
                y: float, ink: str = INK) -> float:
    """Draws a text in lines from the height y down. Gives the next height."""
    canvas.setFillColor(colour(ink))
    canvas.setFont(font, size)
    for line in wrapped(words, font, size, WIDE):
        canvas.drawString(LEFT, y, line)
        y -= size * 1.35
    return y


def paint_names(canvas: Canvas, card: dict) -> None:
    """Draws who the card is for, the giver's own line and who it is from.

    A card without any of them gets two lines to write on by hand.
    """
    y = HEIGHT - EDGE - 16
    if not (card["to"] or card["line"] or card["from"]):
        canvas.setStrokeColor(colour(FIELD))
        canvas.setLineWidth(0.6)
        for words in ("For", "From"):
            y -= 14
            paint_words(canvas, words, BOLD, 13, y)
            canvas.line(LEFT + 40, y - 2, WIDTH - EDGE, y - 2)
            y -= 30
        return
    if card["to"]:
        words = f"For {card['to']}"
        size = fitting_size(words, HEADING, 21, WIDE)
        y = paint_words(canvas, words, HEADING, size, y) - 2
    if card["line"]:
        y = paint_words(canvas, card["line"], BODY, 13, y) - 3
    if card["from"]:
        words = f"From {card['from']}"
        size = fitting_size(words, BOLD, 13, WIDE)
        paint_words(canvas, words, BOLD, size, y)


def paint_gift(canvas: Canvas, title: str, count: int) -> None:
    """Draws what the gift is, above the way to open it."""
    canvas.setStrokeColor(colour(MARIGOLD))
    canvas.setLineWidth(1.2)
    canvas.line(LEFT, 246, WIDTH - EDGE, 246)
    size = fitting_size(title, HEADING, 18, WIDE)
    y = paint_words(canvas, title, HEADING, size, 222)
    words = "A personal report, written for your own birth chart."
    if count > 1:
        words = f"{count} personal reports, written for your own birth chart."
    paint_words(canvas, words, BODY, 11, y + 2, MUTED)


def paint_way_to_open(canvas: Canvas, link: str, code: str,
                      site: str) -> None:
    """Draws the square code and the same way in words beside it."""
    square = QrCodeWidget(link, barLevel="M", barBorder=0,
                          barWidth=CODE_SIZE, barHeight=CODE_SIZE)
    drawing = Drawing(CODE_SIZE, CODE_SIZE)
    drawing.add(square)
    renderPDF.draw(drawing, canvas, LEFT, EDGE + 28)
    left = LEFT + CODE_SIZE + 16
    y = EDGE + 28 + CODE_SIZE - 9
    canvas.setFillColor(colour(INK))
    canvas.setFont(BOLD, 11)
    canvas.drawString(left, y, "Open it with your phone")
    canvas.setFont(BODY, 10)
    room = WIDTH - EDGE - left
    for words in ("Point the camera at the square,",
                  "or type this address and code:"):
        y -= 15
        canvas.drawString(left, y, words)
    address = f"{short_address(site)}/gift"
    for words in (address, code):
        y -= 18
        canvas.setFont(BOLD, fitting_size(words, BOLD, 12, room))
        canvas.drawString(left, y, words)
    canvas.setFillColor(colour(MUTED))
    canvas.setFont(BODY, 8.5)
    canvas.drawString(
        LEFT, EDGE,
        "The giver never sees your birth details. Opens once. For ages "
        f"{MINIMUM_AGE} and over.",
    )


def gift_card_pdf(card: dict, greeting: str, title: str, count: int,
                  link: str, code: str, site: str) -> bytes:
    """Takes the texts of the card (see gift_card.py), the greeting, the
    name of the gift with its number of reports, the gift link, the gift code
    and the address of the site. Gives the PDF."""
    load_fonts()
    file = BytesIO()
    with pdf_lock:
        canvas = Canvas(file, pagesize=(WIDTH, HEIGHT))
        canvas.setTitle("Gift card")
        canvas.setCreator(BRAND)
        canvas.setFillColor(colour(CREAM))
        canvas.rect(0, 0, WIDTH, HEIGHT, fill=1, stroke=0)
        paint_greeting(canvas, greeting)
        paint_names(canvas, card)
        paint_gift(canvas, title, count)
        paint_way_to_open(canvas, link, code, site)
        canvas.showPage()
        canvas.save()
    return file.getvalue()
