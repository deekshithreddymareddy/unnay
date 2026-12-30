"""Colours, fonts and planet pictures shared by the PDF files and the picture.

The fonts and pictures are loaded once, the first time somebody needs them.
"""

import threading
import unicodedata
from functools import lru_cache
from pathlib import Path

from PIL import Image
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

from vama.constants import PLANET_NAMES

FOLDER = Path(__file__).resolve().parent
FONT_FOLDER = FOLDER / "fonts"
ART_FOLDER = FOLDER / "art"

# The colours of paper: saffron, maroon and cream, as in a printed kundli.
# The pictures for the web have those of the website (picture_colours.py).
DEEP = "#7b1230"  # maroon, for bands, titles and the heads of tables
INK = "#3a1a20"
MUTED = "#75564c"
ON_DEEP = "#f8e3c4"  # small words on maroon
RED = "#a11d3b"
SAFFRON = "#f4a63a"
MARIGOLD = "#f3b93f"
PALE = "#fff0c9"
NOW = "#ffdf9b"  # the row of a table that counts now
PAPER = "#f9efdf"
CREAM = "#fffaf0"  # the page itself
BAND = "#fdeccb"  # the strips at the head and the foot of a page
LINE = "#e6d1ae"
FIELD = "#cda97c"  # dots and thin lines
SEA = "#23415e"  # the sea and the night sky in drawings
GREY = "#b5adaa"  # what the texts of the drawings call grey
WHITE = "#ffffff"

# The name of each font and its file.
TITLE = "Eczar-Bold"
HEADING = "Eczar-SemiBold"
BODY = "Mukta-Regular"
BOLD = "Mukta-SemiBold"
FONTS = (TITLE, HEADING, BODY, BOLD)

# The small raised R of a retrograde planet, as in templates/_macros.html: its
# size and height compared with the name, and the space before it.
RETRO_SIZE = 0.75
RETRO_UP = 0.3
RETRO_SPACE = 1.5

# Large enough for the biggest planet in a printed chart, at 300 dots an inch.
PRINT_PLANET = 150

# Held while a PDF is drawn. reportlab keeps the used letters of each font in
# one shared place. Python runs one thread at a time anyway, so two people who
# download together do not wait longer because of it.
pdf_lock = threading.RLock()


def colour(code: str) -> HexColor:
    """Takes a code such as "#c81e33". Gives the colour for a PDF."""
    return HexColor(code)


@lru_cache(maxsize=None)
def load_fonts() -> frozenset[str]:
    """Tells reportlab about our fonts. Gives the letters that all can draw."""
    with pdf_lock:
        letters = None
        for name in FONTS:
            font = TTFont(name, str(FONT_FOLDER / f"{name}.ttf"))
            pdfmetrics.registerFont(font)
            in_font = set(font.face.charToGlyph)
            if letters is None:
                letters = in_font
            else:
                letters = letters & in_font
        pdfmetrics.registerFontFamily(
            BODY, normal=BODY, bold=BOLD, italic=BODY, boldItalic=BOLD
        )
        return frozenset(chr(code) for code in letters)


def can_print(text: str) -> bool:
    """Takes a text. Gives True if our fonts have all its letters."""
    letters = load_fonts()
    for letter in text:
        if letter not in letters:
            return False
    return True


def printable(text: str) -> str:
    """Takes any text. Gives one that our fonts can draw.

    A letter with an unknown accent loses the accent. Anything else that the
    fonts do not have becomes a question mark, never an empty box.
    """
    text = " ".join(str(text).split())
    if can_print(text):
        return text
    letters = load_fonts()
    result = []
    for letter in text:
        if letter in letters:
            result.append(letter)
            continue
        plain = unicodedata.normalize("NFKD", letter)[0]
        if plain in letters:
            result.append(plain)
        else:
            result.append("?")
    return "".join(result)


@lru_cache(maxsize=None)
def planet_art(name: str) -> Image.Image:
    """Takes a planet. Gives its picture, 256 pixels wide."""
    picture = Image.open(ART_FOLDER / f"{name}.png").convert("RGBA")
    picture.load()
    return picture


@lru_cache(maxsize=None)
def sign_art(number: int, code: str) -> Image.Image:
    """Takes a sign, 0 = Aries, and a colour. Gives the sign's line drawing."""
    drawn = Image.open(ART_FOLDER / f"sign-{number}.png").convert("RGBA")
    picture = Image.new("RGBA", drawn.size, code)
    picture.putalpha(drawn.getchannel("A"))
    return picture


@lru_cache(maxsize=None)
def printed_planet(name: str) -> ImageReader:
    """Takes a planet. Gives its picture for a PDF."""
    small = planet_art(name).resize(
        (PRINT_PLANET, PRINT_PLANET), Image.Resampling.LANCZOS
    )
    return ImageReader(small)


@lru_cache(maxsize=None)
def printed_sign(number: int, code: str) -> ImageReader:
    """Takes a sign and a colour. Gives its drawing for a PDF."""
    return ImageReader(sign_art(number, code))


@lru_cache(maxsize=None)
def styles() -> dict[str, ParagraphStyle]:
    """Gives the text styles of the PDF files by name."""
    load_fonts()

    def style(name, font, size, leading, code=INK, **more):
        """Gives one text style. Single lines never stand alone on a page."""
        return ParagraphStyle(
            name, fontName=font, fontSize=size, leading=leading,
            textColor=colour(code), allowWidows=0, allowOrphans=0, **more,
        )

    made = (
        style("title", TITLE, 24, 27, DEEP, spaceAfter=8),
        style("heading", HEADING, 15, 18, DEEP, spaceBefore=15, spaceAfter=8,
              keepWithNext=1),
        style("small heading", HEADING, 12, 14.5, DEEP, spaceAfter=3,
              keepWithNext=1),
        style("text", BODY, 11, 15.8, spaceAfter=7),
        style("boxed", BODY, 10.3, 14.2, spaceAfter=3.5),
        style("point", BODY, 11, 15.4, spaceAfter=4, leftIndent=17,
              bulletIndent=2, bulletFontName=TITLE, bulletFontSize=12,
              bulletColor=colour(RED)),
        style("fact", BODY, 10, 13.4, spaceAfter=2, leftIndent=12,
              bulletIndent=1, bulletFontName=BOLD, bulletFontSize=10,
              bulletColor=colour(RED)),
        style("cell", BODY, 10, 13.5),
        style("strong cell", BOLD, 10, 13.5),
        style("right cell", BODY, 10, 13.5, alignment=2),
        style("head cell", BOLD, 9, 12, WHITE),
        style("right head cell", BOLD, 9, 12, WHITE, alignment=2),
        style("note", BODY, 9, 12.4, MUTED),
        style("card legend", BODY, 9, 12.4, MUTED, spaceBefore=4,
              spaceAfter=4, keepWithNext=1),
        style("closing note", BODY, 9, 12.4, MUTED, spaceBefore=8),
        style("right note", BODY, 9.5, 13.5, MUTED, alignment=2),
        style("tiny cell", BODY, 9, 12.5),
        style("right tiny cell", BODY, 8.8, 12.5, alignment=2),
        style("column heading", HEADING, 11.5, 14, DEEP, spaceAfter=3),
        style("small note", BODY, 9, 12, MUTED),
        style("small value", HEADING, 13.5, 16, DEEP),
        style("result", HEADING, 13.5, 16.5, DEEP),
        style("how", BODY, 10, 14, spaceAfter=1, keepWithNext=1),
        style("big", TITLE, 27, 30, DEEP, spaceAfter=8),
        style("contents group", HEADING, 12, 14.5, DEEP),
        style("contents line", BODY, 11, 15),
        style("small contents line", BODY, 9.8, 12.6),
    )
    by_name = {}
    for item in made:
        by_name[item.name] = item
    return by_name


def load_everything() -> None:
    """Loads all fonts and pictures now, for example in a test."""
    styles()
    for name in PLANET_NAMES:
        printed_planet(name)
