"""A square picture for a post on Instagram, WhatsApp or Facebook.

It has a small label, a title and some lines on the night sky. posts.py
decides what they say. The sizes shrink until every line fits.
"""

from io import BytesIO

from PIL import Image

from .look import BODY, BOLD, HEADING, TITLE, load_fonts, planet_art
from .pages import BRAND
from .picture_colours import MARIGOLD, ON_NIGHT, PALE, WHITE
from .share_file import ORBITS, PICTURE, STARS, Sheet

EDGE = 84  # free space at the left and right
WIDE = PICTURE - 2 * EDGE
TOP, BOTTOM = 210, 960  # the words stay between these heights
MIDDLE = PICTURE / 2
PLANET = (940, 132, 210)  # the large one: middle from the left, top, size
# Small ones in the corners below: name, middle from the left, top, size.
AROUND = (("Moon", 66, 1010, 120), ("Venus", 1034, 990, 110))
# The sizes of the title, a strong line and a small line, largest first.
SIZES = ((98, 54, 44), (88, 50, 40), (78, 46, 38), (68, 42, 35),
         (60, 37, 31), (52, 32, 27))


def fill(sheet: Sheet, words: str, name: str, size: float, width: float
         ) -> list[str]:
    """Takes a text, a font, its size and a width. Gives the text in lines,
    each as full as it can be."""
    lines, line = [], ""
    for word in words.split():
        longer = f"{line} {word}".strip()
        if line and sheet.width(longer, name, size) > width:
            lines.append(line)
            line = word
        else:
            line = longer
    return [*lines, line] if line else lines


def fold(sheet: Sheet, words: str, name: str, size: float) -> list[str]:
    """Takes a text, a font and its size. Gives as few lines as possible, of
    about the same length, so that no word stands alone at the end."""
    lines = fill(sheet, words, name, size, WIDE)
    if len(lines) < 2:
        return lines
    for width in range(WIDE - 40, WIDE // 2, -40):
        shorter = fill(sheet, words, name, size, width)
        if len(shorter) > len(lines):
            break
        lines = shorter
    return lines


def in_one_line(sheet: Sheet, rows: list[tuple[str, str]], strong: float,
                small: float) -> bool:
    """Takes rows with two texts each. Gives True if both fit side by side
    in every row."""
    return all(
        heading and text and sheet.width(heading, BOLD, strong)
        + sheet.width(text, BODY, small) < WIDE - strong
        for heading, text in rows
    )


def layout(sheet: Sheet, title: str, rows: list[tuple[str, str]],
           sizes: tuple) -> list[tuple]:
    """Takes the texts and three sizes. Gives (words, font, size, colour,
    space above) for each line of the picture. A list of dates has the hours
    at the right end of the same line, with no space above them."""
    big, strong, small = sizes
    lines = [
        (words, TITLE, big, MARIGOLD, big * 1.12)
        for words in fold(sheet, title, TITLE, big)
    ]
    if len(rows) > 2 and in_one_line(sheet, rows, strong, small):
        for heading, text in rows:
            lines.append((heading, BOLD, strong, WHITE, strong * 1.75))
            lines.append((text, BODY, small, ON_NIGHT, 0))
        return lines
    for heading, text in rows:
        gap = strong * 0.75
        for font, size, colour, words in (
            (BOLD, strong, WHITE, heading), (BODY, small, ON_NIGHT, text),
        ):
            for line in fold(sheet, words, font, size):
                lines.append((line, font, size, colour, size * 1.3 + gap))
                gap = 0
    return lines


def draw_night(sheet: Sheet, planet: str) -> None:
    """Draws the circles, the stars, the planet of the post and two small
    ones."""
    for radius in (470, 560, 650, 740):
        sheet.circle(MIDDLE, 620, radius, line=ORBITS, width=2)
    for x, y, size in STARS:
        sheet.circle(x, y, size / 1.6, fill=PALE if size > 2 else WHITE)
    for name, x, y, size in ((planet, *PLANET), *AROUND):
        sheet.paste(planet_art(name), x, y, size)


def post_image(label: str, title: str, rows: list[tuple[str, str]],
               foot: str, planet: str = "Saturn") -> bytes:
    """Takes the label, the title, the lines, each (strong, small) where one
    can be "", the site's address or "", and the planet to show. Gives a PNG
    of 1080 pixels."""
    load_fonts()
    sheet = Sheet()
    draw_night(sheet, planet)
    for sizes in SIZES:
        lines = layout(sheet, title, rows, sizes)
        height = sum(line[4] for line in lines)
        if height <= BOTTOM - TOP:
            break
    sheet.text(EDGE, 128, label, HEADING, 38, ON_NIGHT, "ls")
    y = TOP + (BOTTOM - TOP - height) / 2
    for words, font, size, colour, above in lines:
        y += above
        left, anchor = (EDGE, "ls") if above else (PICTURE - EDGE, "rs")
        sheet.text(left, y - size * 0.25, words, font, size, colour, anchor)
    sheet.text(MIDDLE, 1034, foot or BRAND, HEADING, 40, MARIGOLD)

    finished = sheet.image.resize(
        (PICTURE, PICTURE), Image.Resampling.LANCZOS
    )
    output = BytesIO()
    finished.save(output, "PNG", compress_level=7)
    return output.getvalue()
