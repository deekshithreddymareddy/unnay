"""The drawings of a report as PDF blocks: the same ones as on the web page.

The website draws them in templates/_graphics.html.
"""

from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import Flowable, Spacer, Table

from .blocks import (
    Picture, bold, height_of, keep_together, plain, rich_text, text,
)
from .look import (
    BODY, BOLD, GREY, INK, LINE, MARIGOLD, MUTED, PALE, PAPER, RED, TITLE,
    WHITE, colour, printable,
)

MONTH_NAMES = (
    "January", "February", "March", "April", "May", "June", "July", "August",
    "September", "October", "November", "December",
)

# Fill and outline of everything that has a legend.
LOOKS = {
    "span-main": (RED, None),
    "span-second": (INK, None),
    "span-quietest": (WHITE, INK),
    "month-supportive": (INK, None),
    "month-steady": (GREY, None),
    "month-patient": (WHITE, INK),
    "power": (INK, None),
    "extra": (MARIGOLD, None),
    "row-main": (INK, None),
    "row-plain": (GREY, None),
    "row-below": (RED, None),
    "points-strong": (MARIGOLD, None),
    "points-average": (PALE, INK),
    "points-low": (WHITE, INK),
}


def filled_rect(canvas, x, y, width, height, look, radius=0) -> None:
    """Draws one bar. look is a name from LOOKS."""
    fill, line = LOOKS[look]
    canvas.setFillColor(colour(fill))
    if line:
        # The outline stays inside the bar, so that its size is right.
        canvas.setStrokeColor(colour(line))
        canvas.setLineWidth(1)
        x += 0.5
        y += 0.5
        width = max(width - 1, 0.1)
        height = max(height - 1, 0.1)
    stroke = 0
    if line:
        stroke = 1
    if radius and width > 2 * radius:
        canvas.roundRect(x, y, width, height, radius, fill=1, stroke=stroke)
    else:
        canvas.rect(x, y, width, height, fill=1, stroke=stroke)


# --- Legends ---------------------------------------------------------------

def legend(items: list[tuple[str, str]], width: float) -> Picture:
    """Takes pairs of a look and a text. Gives them in one or more lines."""
    places = []
    x = 0
    line = 0
    for look, words in items:
        words = printable(words)
        needed = 15 + stringWidth(words, BODY, 10)
        if x > 0 and x + needed > width:
            x = 0
            line += 1
        places.append((x, line, look, words))
        x += needed + 18
    lines = line + 1

    def paint(canvas, width, height):
        """Draws the small squares and their texts."""
        for x, line, look, words in places:
            base = height - 16 * line - 12
            filled_rect(canvas, x, base - 0.5, 9.5, 9.5, look)
            canvas.setFillColor(colour(INK))
            canvas.setFont(BODY, 10)
            canvas.drawString(x + 15, base, words)

    block = Picture(16 * lines, paint)
    block.spaceAfter = 6
    return block


def two_ends(left: str, right: str) -> Picture:
    """Takes two short texts. Gives them at both ends of one line."""
    left = printable(left)
    right = printable(right)

    def paint(canvas, width, height):
        """Draws both texts."""
        canvas.setFillColor(colour(INK))
        canvas.setFont(BODY, 10)
        canvas.drawString(0, 3, left)
        canvas.drawRightString(width, 3, right)

    block = Picture(14, paint)
    block.spaceAfter = 5
    return block


# --- Timeline --------------------------------------------------------------

def paint_timeline(canvas, width, height, graphic) -> None:
    """Draws a bar for some years, with the marked periods on it."""
    one_month = width / graphic["months"]
    canvas.setFillColor(colour(LINE))
    canvas.rect(0, height * 0.2, width, height * 0.6, fill=1, stroke=0)
    for span in reversed(graphic["spans"]):
        x = span["start"] * one_month
        length = span["length"] * one_month
        look = f"span-{span['look']}"
        if span["look"] == "main":
            filled_rect(canvas, x, 0, length, height, look)
        else:
            filled_rect(canvas, x, height * 0.2, length, height * 0.6, look)


def year_marks(graphic: dict) -> list[dict]:
    """Takes a timeline. Gives its years, worked out from its first month.

    "start" is where the year begins on the bar, in months. "has_line" is True
    if that is a January. "has_name" is False if fewer than 9 months of the year
    are on the bar, because its number would touch the next one. The website
    does the same in the macro timeline in _graphics.html.
    """
    month_name, year = graphic["first"].split()
    first_month = MONTH_NAMES.index(month_name)
    marks = []
    january = -first_month
    number = int(year)
    while january < graphic["months"]:
        start = max(january, 0)
        end = min(january + 12, graphic["months"])
        marks.append({
            "year": number,
            "start": start,
            "has_line": january >= 0,
            "has_name": end - start >= 9,
        })
        january += 12
        number += 1
    return marks


def paint_years(canvas, width, height, graphic) -> None:
    """Draws a thin line at each January, with the year next to it."""
    one_month = width / graphic["months"]
    canvas.setStrokeColor(colour(INK))
    canvas.setLineWidth(0.75)
    canvas.setFillColor(colour(INK))
    canvas.setFont(BODY, 9)
    for mark in year_marks(graphic):
        x = mark["start"] * one_month
        if mark["has_line"]:
            canvas.line(x, 0, x, height)
        if mark["has_name"]:
            canvas.drawString(x + 3, 2, str(mark["year"]))


def timeline_blocks(graphic: dict, width: float) -> list[Flowable]:
    """Takes a timeline. Gives the bar, its years and ends, and the legend."""
    items = []
    for span in graphic["spans"]:
        items.append((
            f"span-{span['look']}", f"{span['name']}: {span['dates']}"
        ))
    bar = Picture(28, paint_timeline, graphic)
    years = Picture(14, paint_years, graphic)
    years.spaceAfter = 4
    return [bar, years, two_ends(graphic["first"], graphic["last"]),
            legend(items, width)]


# --- Scale -----------------------------------------------------------------

def paint_scale(canvas, width, height, graphic) -> None:
    """Draws a meter between two sides, with a red dot for this chart."""
    one = width / 100
    middle = height / 2
    canvas.setFillColor(colour(LINE))
    canvas.roundRect(0, middle - 7, width, 14, 7, fill=1, stroke=0)
    canvas.setFillColor(colour(WHITE))
    canvas.rect(
        graphic["middle_from"] * one, middle - 11,
        (graphic["middle_to"] - graphic["middle_from"]) * one, 22,
        fill=1, stroke=0,
    )
    canvas.setStrokeColor(colour(INK))
    canvas.setLineWidth(1.2)
    canvas.line(width / 2, middle - 15, width / 2, middle + 15)
    place = min(max(graphic["right"]["percent"] * one, 11), width - 11)
    canvas.setFillColor(colour(RED))
    canvas.setStrokeColor(colour(WHITE))
    canvas.setLineWidth(2.5)
    canvas.circle(place, middle, 11, fill=1, stroke=1)


def paint_sides(canvas, width, height, graphic) -> None:
    """Writes the name, percent and points of both sides."""
    canvas.setFillColor(colour(INK))
    for side, write, x in (
        (graphic["left"], canvas.drawString, 0),
        (graphic["right"], canvas.drawRightString, width),
    ):
        canvas.setFont(BOLD, 11)
        write(x, height - 11, printable(side["name"]))
        canvas.setFont(TITLE, 24)
        write(x, height - 34, f"{side['percent']}%")
        canvas.setFont(BODY, 10)
        write(x, height - 48, printable(side["points"]))


def scale_blocks(graphic: dict) -> list[Flowable]:
    """Takes a scale. Gives the meter, both sides and its explanation."""
    note = (
        f"The red dot shows your chart. Inside the middle band, from "
        f"{graphic['middle_from']}% to {graphic['middle_to']}%, the result "
        f"counts as {graphic['middle_name']}."
    )
    sides = Picture(52, paint_sides, graphic)
    sides.spaceAfter = 6
    return [Picture(34, paint_scale, graphic), sides, text(note, "boxed")]


# --- Months ----------------------------------------------------------------

# Five years then fit on one page with the main result and the key points.
YEAR_HEIGHT = 52


def paint_year(canvas, width, height, year) -> None:
    """Draws the twelve bars of one year with the first letters below."""
    floor = 13
    tall = height - floor
    step = width / 12
    canvas.setStrokeColor(colour(LINE))
    canvas.setLineWidth(0.7)
    # The two lines stand for the scores 5.5 and 2.5 out of 10.
    for score in (5.5, 2.5):
        level = floor + tall * score / 10
        canvas.line(0, level, width, level)
    for number, bar in enumerate(year["bars"]):
        filled_rect(
            canvas, number * step + step * 0.12, floor, step * 0.76,
            max(tall * bar["score"] / 10, 0.5), f"month-{bar['look']}",
        )
        canvas.setFillColor(colour(MUTED))
        canvas.setFont(BODY, 8.5)
        canvas.drawCentredString(
            number * step + step / 2, 2.5, bar["title"][0]
        )
    canvas.setStrokeColor(colour(INK))
    canvas.setLineWidth(0.9)
    canvas.line(0, floor, width, floor)


def paint_average(canvas, width, height, year) -> None:
    """Writes a year's average score and what we call it."""
    canvas.setFillColor(colour(INK))
    canvas.setFont(TITLE, 18)
    canvas.drawString(0, height - 25, printable(str(year["average"])))
    canvas.setFillColor(colour(MUTED))
    canvas.setFont(BODY, 10)
    canvas.drawString(0, height - 38, printable(year["level"]))


def months_blocks(graphic: dict, width: float) -> list[Flowable]:
    """Takes five years of scores. Gives a legend and one row for each year.

    The legend stays with the first two years. The others may go on to the
    next page, so that the page with the key points is not left half empty.
    """
    # A report saved since 9 December 2026 colours its bars by the person's
    # own bands and brings its legend; older reports keep the old words.
    items = [
        (item["look"], item["label"]) for item in graphic.get("legend") or []
    ] or [
        ("month-supportive", "Supportive, 5.5 or more"),
        ("month-steady", "Steady"),
        ("month-patient", "Go patiently, below 2.5"),
    ]
    blocks = [legend(items, width)]
    for year in graphic["years"]:
        names = [rich_text(bold(year["name"]), "boxed"),
                 text(year["dates"], "note")]
        row = Table(
            [[names, Picture(YEAR_HEIGHT, paint_year, year),
              Picture(YEAR_HEIGHT, paint_average, year)]],
            colWidths=[104, width - 104 - 70, 70],
        )
        row.setStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (1, 0), 14),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ])
        blocks.append(row)
    keep_together(blocks[:3])
    return blocks


# --- Yoga bars -------------------------------------------------------------

def paint_power(canvas, width, height, row) -> None:
    """Draws the bar of one yoga, from 0 to 100."""
    one = width / 100
    canvas.setFillColor(colour(PAPER))
    canvas.rect(0, 0, width, height, fill=1, stroke=0)
    filled_rect(canvas, 0, 0, row["power"] * one, height, "power")
    if row["extra"]:
        filled_rect(
            canvas, row["power"] * one, 0, row["extra"] * one, height, "extra"
        )


def yoga_row(row: dict, width: float) -> Table:
    """Takes one yoga. Gives its name, share, bar and number."""
    title = f"{bold(row['name'])} {plain(row['planets'])}"
    number = str(row["power"])
    parts = plain(number)
    if row["extra"]:
        parts = f"{plain(number)} + {row['extra']} = {bold(str(row['now']))}"
    table = Table(
        [[rich_text(title, "boxed"), text(row["share"], "right note")],
         [Picture(12, paint_power, row), rich_text(parts, "right cell")]],
        colWidths=[width - 140, 140],
    )
    table.setStyle([
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 3),
        ("BOTTOMPADDING", (0, 1), (-1, 1), 11),
        ("VALIGN", (0, 0), (-1, 0), "BOTTOM"),
        ("VALIGN", (0, 1), (-1, 1), "MIDDLE"),
        ("NOSPLIT", (0, 0), (-1, -1)),
    ])
    return table


def yoga_blocks(graphic: dict, width: float) -> list[Flowable]:
    """Takes the yogas with their power. Gives one row for each."""
    blocks = [legend([
        ("power", "Power from birth"),
        ("extra", "Added because it is active now"),
    ], width)]
    for row in graphic["rows"]:
        blocks.append(yoga_row(row, width))
    # The legend never stands at the end of a page without two bars.
    keep_together(blocks[:3])
    return blocks


# --- Rows: bars that can go to both sides ----------------------------------

def bar_place(graphic: dict, value: float) -> tuple[float, float]:
    """Takes a value. Gives the start and end of its bar, from 0 to 1."""
    low = graphic["low"]
    wide = max(graphic["high"] - low, 0.001)
    start = low
    if graphic.get("middle") is not None:
        start = graphic["middle"]
    ends = []
    for number in (start, value):
        ends.append(min(max((number - low) / wide, 0), 1))
    return min(ends), max(ends)


def paint_row(canvas, width, height, graphic, row) -> None:
    """Draws one bar, and the line where all bars start."""
    canvas.setFillColor(colour(PAPER))
    canvas.rect(0, height / 2 - 6, width, 12, fill=1, stroke=0)
    left, right = bar_place(graphic, row["value"])
    look = f"row-{row.get('look', 'plain')}"
    if look not in LOOKS:
        look = "row-plain"
    filled_rect(
        canvas, left * width, height / 2 - 6,
        max((right - left) * width, 1), 12, look,
    )
    if graphic.get("middle") is not None:
        zero, _ = bar_place(graphic, graphic["middle"])
        canvas.setStrokeColor(colour(INK))
        canvas.setLineWidth(1)
        canvas.line(zero * width, 0, zero * width, height)


def rows_blocks(graphic: dict, width: float) -> list[Flowable]:
    """Takes a "rows" drawing. Gives its title, its note and the bars."""
    blocks = [
        text(graphic["title"], "small heading"), text(graphic["note"], "note"),
        Spacer(1, 6),
    ]

    # Names get one line. Longer notes may use two.
    name_width = 60.0
    text_width = 30.0
    for row in graphic["rows"]:
        for_name = stringWidth(row["name"], BOLD, 10)
        for_note = stringWidth(row.get("note", ""), BODY, 9.5)
        name_width = max(name_width, for_name + 15, min(for_note + 15, 160))
        text_width = max(text_width, stringWidth(row["text"], BOLD, 10) + 10)
    name_width = min(name_width, width * 0.36)
    text_width = min(text_width, width * 0.25)

    for row in graphic["rows"]:
        names = [text(row["name"], "strong cell")]
        if row.get("note"):
            names.append(text(row["note"], "note"))
        tall = max(20, sum(height_of(b, name_width - 14) for b in names))
        line = Table(
            [[names, Picture(20, paint_row, graphic, row),
              rich_text(bold(row["text"]), "right cell")]],
            colWidths=[name_width, width - name_width - text_width,
                       text_width],
            rowHeights=[tall + 4],
        )
        line.setStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (0, 0), 14),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
        ])
        blocks.append(line)
    # The title stays with two bars, and the last bar with the two before it.
    keep_together(blocks[:5])
    keep_together(blocks[-3:])
    blocks.append(Spacer(1, 14))
    return blocks
