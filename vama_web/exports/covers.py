"""The first page of a paid report: an arched doorway with the title, the
buyer's name and birth details, and the buyer's own chart.
"""

from dataclasses import dataclass

from reportlab.pdfbase.pdfmetrics import stringWidth

from .chart_art import draw_chart
from .look import (
    BODY, BOLD, CREAM, DEEP, HEADING, INK, MARIGOLD, MUTED, ON_DEEP, RED,
    SAFFRON, TITLE, WHITE, can_print, colour, printable,
)
from .ornaments import (
    arch_path, curl, draw_invocation, flower, lotus, lotus_line, petal_row,
)
from .pages import (
    BRAND, PAGE_WIDTH, balanced_lines, fitting_size, paint_brand_mark,
    paint_sample_mark,
)

STRIP = 26  # the band of petals at the top and at the bottom
SIDE = 40  # from the edge of the page to the doorway


@dataclass(frozen=True)
class CoverSizes:
    """The sizes on a cover, in points on a page as wide as A4. The cover for
    phones is made smaller to fit its page, so its letters start larger."""
    foot: float  # the height of the floor of the doorway
    arch: float  # the height of its arch
    tip: float  # from the top edge of the page to the tip of the arch
    words: float  # of the invocation
    title: float
    small_title: float  # for a title of three lines
    lead: float  # the line under the title
    name: float
    born: float
    chart: float
    chart_of_many: float  # in a file with several reports
    made: float
    brand: float
    label: float
    note: float


A4_COVER = CoverSizes(
    foot=108, arch=190, tip=50, words=19, title=42, small_title=35, lead=12.5,
    name=21, born=12, chart=312, chart_of_many=262, made=11.5, brand=25,
    label=10.5, note=9.5,
)
PHONE_COVER = CoverSizes(
    foot=158, arch=214, tip=56, words=27, title=54, small_title=47, lead=20,
    name=34, born=20, chart=412, chart_of_many=350, made=18, brand=38,
    label=18, note=15.5,
)


def centred(canvas, y, words, font, size, code, width) -> None:
    """Writes one line in the middle of the page, smaller if it is long."""
    words = printable(words)
    canvas.setFont(font, fitting_size(words, font, size, width))
    canvas.setFillColor(colour(code))
    canvas.drawCentredString(PAGE_WIDTH / 2, y, words)


def paint_brand(canvas, y, size) -> None:
    """Writes the name of the website with its small mark."""
    mark = size * 0.86
    width = stringWidth(BRAND, TITLE, size)
    left = (PAGE_WIDTH - width - mark - size * 0.4) / 2
    paint_brand_mark(canvas, left, y - size * 0.1, mark, MARIGOLD)
    canvas.setFillColor(colour(MARIGOLD))
    canvas.setFont(TITLE, size)
    canvas.drawString(left + mark + size * 0.4, y, BRAND)


def paint_doorway(canvas, height, sizes: CoverSizes) -> None:
    """Draws the maroon wall, the two rows of petals and the doorway."""
    canvas.setFillColor(colour(DEEP))
    canvas.rect(0, 0, PAGE_WIDTH, height, fill=1, stroke=0)
    canvas.setFillColor(colour(SAFFRON))
    canvas.rect(0, height - STRIP, PAGE_WIDTH, STRIP, fill=1, stroke=0)
    canvas.rect(0, 0, PAGE_WIDTH, STRIP * 0.55, fill=1, stroke=0)
    petal_row(canvas, 0, PAGE_WIDTH, height - STRIP + 3, 24, DEEP)
    petal_row(canvas, 0, PAGE_WIDTH, height - STRIP - 3, 24, MARIGOLD, False)

    left = SIDE
    right = PAGE_WIDTH - SIDE
    top = height - STRIP - sizes.tip
    spring = top - sizes.arch
    # Flowers and tendrils beside the arch.
    corner = height - STRIP - 26
    for side in (-1, 1):
        x = PAGE_WIDTH / 2 + side * (PAGE_WIDTH / 2 - 52)
        flower(canvas, x, corner - 32, 50, 8, MARIGOLD, DEEP, DEEP)
        turn = 270 if side < 0 else 180
        curl(canvas, x - side * 22, corner - 10, 66, turn, MARIGOLD)
        curl(canvas, x + side * 24, corner - 58, 50, turn, MARIGOLD)

    for grow, fill in ((10, MARIGOLD), (7.5, DEEP), (5, SAFFRON),
                       (0, CREAM)):
        path = arch_path(
            canvas, left - grow, right + grow, sizes.foot - grow, spring,
            top + grow * 1.5,
        )
        canvas.setFillColor(colour(fill))
        canvas.drawPath(path, fill=1, stroke=0)
    # The step below the doorway.
    petal_row(canvas, left, right, sizes.foot + 2.5, 26, SAFFRON)


def paint_cover(
    canvas, height, sizes: CoverSizes, title: str, subtitle: str,
    titles: list[str], name: str, birth: list[str], made: str, label: str,
    note: str, sample: bool, view: dict, style: str,
) -> None:
    """Draws the whole cover.

    height is that of the page, which is as wide as A4. titles are the
    reports in a file with several, or []. birth holds the lines with the
    time and the place of birth. view is the birth chart.
    """
    centre = PAGE_WIDTH / 2
    room = PAGE_WIDTH - 2 * SIDE - 46
    paint_doorway(canvas, height, sizes)
    top = height - STRIP - sizes.tip
    y = top - sizes.arch * 0.42
    lotus(canvas, centre, y + sizes.words * 1.35, sizes.words * 1.15)
    draw_invocation(canvas, centre, y, sizes.words, DEEP)

    size = sizes.title
    # Not up to the edges of the arch, where the doorway is narrower.
    lines = balanced_lines(title, TITLE, size, room - 60)
    if len(lines) > 2:
        size = sizes.small_title
        lines = balanced_lines(title, TITLE, size, room - 60)
    y -= size * 1.42
    for line in lines:
        centred(canvas, y, line, TITLE, size, DEEP, room)
        y -= size * 1.06
    y += size * 1.06
    if subtitle:
        y -= sizes.lead * 1.75
        for line in balanced_lines(subtitle, BODY, sizes.lead, room - 40):
            centred(canvas, y, line, BODY, sizes.lead, INK, room)
            y -= sizes.lead * 1.3
        y += sizes.lead * 1.3
    for number, words in enumerate(titles):
        y -= sizes.lead * (1.7 if not number else 1.3)
        centred(canvas, y, words, BODY, sizes.lead, INK, room)
    y -= sizes.lead * 1.5
    lotus_line(canvas, centre, y, 230, DEEP, size=sizes.lead * 1.1)

    y -= sizes.lead * 0.4
    if name and can_print(name):
        y -= sizes.name * 1.1
        centred(canvas, y, f"For {name}", HEADING, sizes.name, RED, room)
    y -= sizes.born * 0.3
    for line in birth:
        y -= sizes.born * 1.35
        centred(canvas, y, line, BODY, sizes.born, INK, room)

    # The chart stands in the middle of the room that is left.
    chart = sizes.chart_of_many if titles else sizes.chart
    floor = sizes.foot + 26
    line = sizes.made * 1.9
    chart = min(chart, y - floor - line - sizes.born)
    bottom = floor + line + (y - floor - line - sizes.born * 0.4 - chart) / 2
    draw_chart(
        canvas, centre - chart / 2, bottom, chart, view["drawing"], style,
        middle=view["middle"],
    )
    centred(canvas, floor + sizes.made * 0.35, made, BOLD, sizes.made, MUTED,
            room)

    y = sizes.foot - 10 - sizes.brand * 1.35
    paint_brand(canvas, y, sizes.brand)
    y -= sizes.label * 1.75
    centred(canvas, y, label, BODY, sizes.label, WHITE, room)
    y -= sizes.note * 1.4
    centred(canvas, y, note, BODY, sizes.note, ON_DEEP, room)
    if sample:
        canvas.saveState()
        scale = sizes.lead / 12.5
        canvas.translate(PAGE_WIDTH - 24, height - STRIP - 40)
        canvas.scale(scale, scale)
        paint_sample_mark(canvas, 0, 0)
        canvas.restoreState()
