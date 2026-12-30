"""The PDF of a marriage biodata: one A4 page on white paper.

The texts are those the person typed. They are shrunk a little when there are
many of them, so that everything stays on one page. Only if every field is
full of long texts does a second page follow.
"""

from io import BytesIO

from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

from .look import (
    BODY, BOLD, HEADING, INK, MUTED, TITLE, colour, load_fonts, pdf_lock,
)
from .pages import (
    BRAND, PAGE_HEIGHT, PAGE_WIDTH, fitting_size, short_address,
)

# The colours a person can choose from, by the name used in the form.
COLOURS = {"maroon": "#8a1538", "blue": "#1f3c88", "green": "#1d6144"}

EDGE = 24  # from the page to the outer line of the border
SIDE = 54  # from the page to the text
FOOT = 46  # the text stays above this height
LABEL_WIDTH = 138
PHOTO_WIDTH, PHOTO_HEIGHT = 118, 150
SIZES = (11.5, 11, 10.5, 10, 9.5, 9, 8.5, 8)


def wrapped(words: str, font: str, size: float, width: float) -> list[str]:
    """Takes a text. Gives its lines, also when one word is very long."""
    lines = []
    for line in simpleSplit(words, font, size, width):
        while line:
            count = len(line)
            while count > 1 and _width(line[:count], font, size) > width:
                count -= 1
            lines.append(line[:count])
            line = line[count:]
    return lines


def _width(words: str, font: str, size: float) -> float:
    """Gives how wide a text is."""
    return stringWidth(words, font, size)


def paint_border(canvas: Canvas, accent: str) -> None:
    """Draws a double line around the page, with a small diamond in each
    corner."""
    canvas.setStrokeColor(colour(accent))
    canvas.setFillColor(colour(accent))
    for gap, thick in ((0, 2), (5, 0.6)):
        canvas.setLineWidth(thick)
        canvas.rect(
            EDGE + gap, EDGE + gap, PAGE_WIDTH - 2 * (EDGE + gap),
            PAGE_HEIGHT - 2 * (EDGE + gap),
        )
    for x in (EDGE + 14, PAGE_WIDTH - EDGE - 14):
        for y in (EDGE + 14, PAGE_HEIGHT - EDGE - 14):
            path = canvas.beginPath()
            path.moveTo(x, y + 4)
            path.lineTo(x + 4, y)
            path.lineTo(x, y - 4)
            path.lineTo(x - 4, y)
            path.close()
            canvas.drawPath(path, stroke=0, fill=1)


def paint_top(canvas: Canvas, top_line: str, name: str, accent: str) -> float:
    """Draws the line at the top and the name. Gives the height below them."""
    middle = PAGE_WIDTH / 2
    wide = PAGE_WIDTH - 2 * SIDE
    y = PAGE_HEIGHT - 62
    canvas.setFillColor(colour(accent))
    if top_line:
        canvas.setFont(BOLD, fitting_size(top_line, BOLD, 12, wide))
        canvas.drawCentredString(middle, y, top_line)
        y -= 30
    else:
        y -= 8
    canvas.setFont(TITLE, fitting_size(name, TITLE, 26, wide))
    canvas.drawCentredString(middle, y, name)
    y -= 11
    canvas.setLineWidth(1)
    canvas.line(middle - 60, y, middle + 60, y)
    return y - 14


def paint_parts(canvas: Canvas | None, parts: list[tuple[str, list]],
                top: float, size: float, accent: str, photo: bool) -> float:
    """Draws the parts below top. Gives the height where they end.

    Without a canvas nothing is drawn, only the end is worked out.
    """
    leading = size * 1.42
    y = top
    for title, rows in parts:
        y -= size * 1.9
        if canvas:
            canvas.setFillColor(colour(accent))
            canvas.setFont(HEADING, size + 2.5)
            canvas.drawString(SIDE, y, title)
        y -= leading * 1.15
        for label, value in rows:
            right = PAGE_WIDTH - SIDE
            # Beside the empty photo frame the lines are shorter.
            if photo and y > top - PHOTO_HEIGHT - 14:
                right -= PHOTO_WIDTH + 16
            left = SIDE + LABEL_WIDTH
            if canvas:
                canvas.setFillColor(colour(MUTED))
                canvas.setFont(BODY, size)
                canvas.drawString(SIDE, y, label)
                canvas.setFillColor(colour(INK))
                canvas.setFont(BOLD, size)
            for line in wrapped(value, BOLD, size, right - left):
                if canvas:
                    canvas.drawString(left, y, line)
                y -= leading
            y -= size * 0.12
    return y


def split_pages(parts: list[tuple[str, list]], top: float, size: float,
                photo: bool) -> tuple[list, list]:
    """Takes the parts and where they begin. Gives those that fit on the
    first page and those for the second one."""
    for count in range(len(parts), 1, -1):
        if paint_parts(None, parts[:count], top, size, INK, photo) >= FOOT:
            return parts[:count], parts[count:]
    return parts[:1], parts[1:]


def paint_foot(canvas: Canvas, site: str) -> None:
    """Draws the small line that says where the page was made."""
    canvas.setFillColor(colour(MUTED))
    canvas.setFont(BODY, 7.5)
    made = f"Made with {BRAND}"
    if site:
        made = f"{made}, {short_address(site)}"
    canvas.drawCentredString(PAGE_WIDTH / 2, EDGE + 11, made)


def paint_photo_frame(canvas: Canvas, top: float, accent: str) -> None:
    """Draws an empty frame to glue a photo into."""
    left = PAGE_WIDTH - SIDE - PHOTO_WIDTH
    canvas.setStrokeColor(colour(accent))
    canvas.setLineWidth(1)
    canvas.rect(left, top - PHOTO_HEIGHT, PHOTO_WIDTH, PHOTO_HEIGHT)
    canvas.setFillColor(colour(MUTED))
    canvas.setFont(BODY, 10)
    canvas.drawCentredString(
        left + PHOTO_WIDTH / 2, top - PHOTO_HEIGHT / 2, "Photo"
    )


def biodata_pdf(name: str, parts: list[tuple[str, list]], top_line: str = "",
                accent: str = "maroon", photo: bool = False,
                site: str = "") -> bytes:
    """Takes the name and the parts, each a title and its (label, value)
    rows. Gives the PDF. accent is a key of COLOURS."""
    load_fonts()
    code = COLOURS[accent]
    file = BytesIO()
    with pdf_lock:
        canvas = Canvas(file, pagesize=(PAGE_WIDTH, PAGE_HEIGHT))
        canvas.setTitle("Marriage biodata")
        canvas.setCreator(BRAND)
        paint_border(canvas, code)
        top = paint_top(canvas, top_line, name, code)
        for size in SIZES:
            if paint_parts(None, parts, top, size, code, photo) >= FOOT:
                break
        first, second = split_pages(parts, top, size, photo)
        paint_parts(canvas, first, top, size, code, photo)
        if photo:
            paint_photo_frame(canvas, top, code)
        paint_foot(canvas, site)
        canvas.showPage()
        if second:
            paint_border(canvas, code)
            paint_parts(canvas, second, PAGE_HEIGHT - 50, size, code, False)
            paint_foot(canvas, site)
            canvas.showPage()
        canvas.save()
    return file.getvalue()
