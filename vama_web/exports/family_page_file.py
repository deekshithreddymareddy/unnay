"""The PDF of one page about a match, for both families: A4.

A dark band at the top has the points out of 36. Below it stand the two Moons,
the eight kootas with a bar each, the old checks and the good months. The foot
says how to read a score, with a square code to the free Guna Milan page.
"""

from io import BytesIO

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Frame, Spacer

from .blocks import (
    Picture, bold, rich_text, side_by_side, table_blocks, text,
)
from .look import (
    BAND as STRIP, BODY, BOLD, CREAM, HEADING, INK, LINE, MARIGOLD, MUTED,
    ON_DEEP, TITLE, WHITE, colour, load_fonts, pdf_lock, printable,
    printed_planet,
)
from .pages import (
    A4_LAYOUT, BRAND, balanced_lines, fitting_size, paint_wall,
    short_address,
)

PAGE_WIDTH = A4_LAYOUT.page_width
PAGE_HEIGHT = A4_LAYOUT.page_height
BAND = 162  # height of the maroon band
SIDE = 46
WIDE = PAGE_WIDTH - 2 * SIDE
FOOT = 104  # the part below the text: how to read it, and the square code
CODE_SIZE = 58
POINTS_WIDE = 244  # width of the list of the eight kootas
KOOTA_HEIGHT = 40
BAR_WIDE = 90
FREE_PAGE = "/guna-milan"
HOW_TO_READ = (
    "The score is a traditional summary, not a test of a relationship. "
    "Nobody should be pressed or turned down because of a score or a dosha. "
    "Marriage needs the free consent of both adults."
)


def paint_band(canvas: Canvas, facts: dict, names: tuple[str, str]) -> None:
    """Draws the maroon band: what the page is, for whom, and the points."""
    paint_wall(canvas, 0, PAGE_HEIGHT - BAND, PAGE_WIDTH, BAND)
    canvas.drawImage(printed_planet("Venus"), PAGE_WIDTH - 118,
                     PAGE_HEIGHT - 102, 62, 62, mask="auto")
    canvas.drawImage(printed_planet("Moon"), PAGE_WIDTH - 52,
                     PAGE_HEIGHT - 124, 30, 30, mask="auto")
    canvas.setFillColor(colour(MARIGOLD))
    canvas.setFont(TITLE, 13)
    canvas.drawString(SIDE, PAGE_HEIGHT - 44, "Kundli matching on one page")
    known = [printable(name) for name in names if name]
    if known:
        canvas.setFillColor(colour(WHITE))
        words = " and ".join(known)
        canvas.setFont(HEADING, fitting_size(words, HEADING, 16, 380))
        canvas.drawString(SIDE, PAGE_HEIGHT - 65, words)
    canvas.setFillColor(colour(WHITE))
    canvas.setFont(TITLE, 36)
    canvas.drawString(SIDE, PAGE_HEIGHT - 106, f"{facts['total']} gunas")
    canvas.setFillColor(colour(ON_DEEP))
    words = printable(facts["line"])
    canvas.setFont(BODY, fitting_size(words, BODY, 12, WIDE))
    canvas.drawString(SIDE, PAGE_HEIGHT - 130, words)


def paint_koota(canvas: Canvas, width: float, height: float,
                row: list[str]) -> None:
    """Draws one koota: its name, what it is read for, a bar, the points."""
    name, measures, points = row
    have, _of, most = points.split(" ")
    canvas.setFillColor(colour(INK))
    canvas.setFont(BOLD, 12.5)
    canvas.drawString(0, height - 13, name)
    canvas.setFillColor(colour(MUTED))
    canvas.setFont(BODY, fitting_size(measures, BODY, 9.5, width))
    canvas.drawString(0, height - 26, measures)
    left = width - BAR_WIDE - 50
    canvas.setFillColor(colour(LINE))
    canvas.roundRect(left, height - 13, BAR_WIDE, 8, 4, fill=1, stroke=0)
    share = float(have) / float(most)
    if share > 0:
        canvas.setFillColor(colour(MARIGOLD))
        canvas.roundRect(left, height - 13, max(8, BAR_WIDE * share), 8, 4,
                         fill=1, stroke=0)
    canvas.setFillColor(colour(INK))
    canvas.setFont(BOLD, 11.5)
    canvas.drawRightString(width, height - 13, points)


def koota_blocks(rows: list[list[str]]) -> list:
    """Takes the eight kootas. Gives the heading and one drawing for each."""
    blocks = [text("The eight kootas", "small heading")]
    for row in rows:
        blocks.append(Picture(KOOTA_HEIGHT, paint_koota, row))
    return blocks


def check_blocks(facts: dict) -> list:
    """Gives the old checks and the good months, each under its name."""
    blocks = [text("What families ask about", "small heading")]
    answers = [(name, [result]) for name, result in facts["checks"]]
    if facts["months"]:
        answers.append(("Good months for both charts", facts["months"]))
    for name, lines in answers:
        blocks.append(rich_text(bold(name), "boxed"))
        for line in lines:
            blocks.append(text(line, "boxed"))
        blocks.append(Spacer(1, 5))
    return blocks


def moon_table(facts: dict, names: tuple[str, str]) -> list:
    """Gives the table with the two Moons, or [] without them."""
    head = [""]
    for side, name in zip(("Groom", "Bride"), names):
        head.append(f"{side}: {name}" if name else side)
    return table_blocks(head, facts["moons"], WIDE)


def paint_foot(canvas: Canvas, facts: dict, site: str) -> None:
    """Draws how to read a score, who made the page and the square code."""
    canvas.setFillColor(colour(STRIP))
    canvas.rect(0, 0, PAGE_WIDTH, FOOT, fill=1, stroke=0)
    room = WIDE
    if site:
        room = WIDE - CODE_SIZE - 24
        square = QrCodeWidget(site + FREE_PAGE, barLevel="M", barBorder=0,
                              barWidth=CODE_SIZE, barHeight=CODE_SIZE)
        drawing = Drawing(CODE_SIZE, CODE_SIZE)
        drawing.add(square)
        renderPDF.draw(drawing, canvas, PAGE_WIDTH - SIDE - CODE_SIZE,
                       (FOOT - CODE_SIZE) / 2)
    y = FOOT - 24
    canvas.setFillColor(colour(INK))
    canvas.setFont(BODY, 9.5)
    for line in balanced_lines(HOW_TO_READ, BODY, 9.5, room):
        canvas.drawString(SIDE, y, line)
        y -= 13.5
    made = f"From a Kundli Matching Report by {BRAND}"
    if facts["made_in"]:
        made += f", {facts['made_in']}"
    lines = [f"{made}."]
    if site:
        address = printable(short_address(site)) + FREE_PAGE
        lines.append(f"Free Guna Milan for any two people: {address}")
    canvas.setFillColor(colour(MUTED))
    y -= 3
    for line in lines:
        canvas.setFont(BODY, fitting_size(line, BODY, 9, room, 6))
        canvas.drawString(SIDE, y, line)
        y -= 12


def family_page_pdf(facts: dict, names: tuple[str, str], site: str) -> bytes:
    """Takes the texts of the page (family_page.py), the names of groom and
    bride, each may be "", and the address of the site. Gives the PDF."""
    load_fonts()
    file = BytesIO()
    with pdf_lock:
        canvas = Canvas(file, pagesize=(PAGE_WIDTH, PAGE_HEIGHT))
        canvas.setTitle("Kundli matching on one page")
        canvas.setAuthor(BRAND)
        canvas.setCreator(BRAND)
        canvas.setFillColor(colour(CREAM))
        canvas.rect(0, 0, PAGE_WIDTH, PAGE_HEIGHT, fill=1, stroke=0)
        paint_band(canvas, facts, names)
        paint_foot(canvas, facts, site)
        blocks = moon_table(facts, names)
        blocks.append(side_by_side(
            koota_blocks(facts["kootas"]), check_blocks(facts), POINTS_WIDE,
            WIDE, space=24,
        ))
        frame = Frame(
            SIDE, FOOT, WIDE, PAGE_HEIGHT - BAND - FOOT - 18, leftPadding=0,
            rightPadding=0, topPadding=0, bottomPadding=6,
        )
        frame.addFromList(blocks, canvas)
        if blocks:
            raise ValueError("The page for the families is too full")
        canvas.showPage()
        canvas.save()
    return file.getvalue()
