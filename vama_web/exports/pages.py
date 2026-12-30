"""Turn blocks into a finished PDF file with cover, header and page numbers.

The file is laid out twice. The first time finds out on which page each
heading lands and how many pages there are. The second time these numbers are
known and can be printed.
"""

from dataclasses import dataclass, field
from io import BytesIO
from typing import Callable

from reportlab import rl_config
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import (
    Flowable, Frame, NextPageTemplate, PageBreak,
    PageTemplate,
)

from vama.brand import SITE_NAME

from .flow import FiguresHere, FlowingDocument
from .lines import remembered_lines
from .look import (
    BAND, BODY, BOLD, CREAM, DEEP, INK, MARIGOLD, MUTED, RED, SAFFRON, TITLE,
    WHITE, colour, printable,
)
from .ornaments import petal_row

# Pictures go into the file as they are, not written out as letters (ASCII85),
# which made each file a fifth larger and took time.
rl_config.useA85 = 0

BRAND = SITE_NAME
LANGUAGE = "en-IN"
PAGE_WIDTH, PAGE_HEIGHT = A4
SIDE = 48  # free space at the left and right, in points
TOP = 60
BOTTOM = 52
TEXT_WIDTH = PAGE_WIDTH - 2 * SIDE
TEXT_HEIGHT = PAGE_HEIGHT - TOP - BOTTOM
# Below the text of each page is a strip with the guidance line, and under it
# a row with the way to the contents, the site's address and the page number.
FOOTER_LEADING = 1.18  # of the guidance line, for a size of 1
SITE_SIZE = 0.93  # of the address, compared with the page number
# In a file of at least LONG_FILE pages, this share of the last page is
# filled. If not, these changes of the height of the text are tried in turn.
LONG_FILE = 12
LAST_PAGE_FILLED = 0.35
PAGE_CHANGES = (7, 4, -5, -10, -15, -20, -26, -32, -38)


@dataclass(frozen=True)
class Layout:
    """The size of a page and of the part the text may use, in points.

    "a4" is the file to keep or print. "phone" has one narrow column on a page
    of about the shape of a phone, so that one page fills the screen and the
    text is as large as on the website.
    """
    name: str
    page_width: float
    page_height: float
    side: float  # free space at the left and right
    top: float  # free space above the text, with the header in it
    bottom: float  # free space below the text, with the footer in it
    header: float  # the height of the strip at the top
    header_size: float  # of the letters in it
    footer: float  # the height of the strip at the foot
    footer_size: float  # of the guidance line in it
    number_size: float  # of the page number
    number_base: float  # from the bottom edge to the page number

    @property
    def text_width(self) -> float:
        """Gives the width of the text column."""
        return self.page_width - 2 * self.side

    @property
    def text_height(self) -> float:
        """Gives the height of the text on one page."""
        return self.page_height - self.top - self.bottom

    @property
    def cover_scale(self) -> float:
        """Gives how much smaller the cover is drawn than on A4."""
        return self.page_width / PAGE_WIDTH

    @property
    def cover_height(self) -> float:
        """Gives the height of the cover before it is made smaller. The page
        for phones is taller than A4 for its width."""
        return self.page_height / self.cover_scale

    @property
    def is_narrow(self) -> bool:
        """True for a column too narrow for a chart and notes side by side."""
        return self.text_width < 420


A4_LAYOUT = Layout(
    "a4", PAGE_WIDTH, PAGE_HEIGHT, side=SIDE, top=TOP, bottom=BOTTOM,
    header=40, header_size=10, footer=43, footer_size=8, number_size=9,
    number_base=11,
)
# On a phone 390 pixels wide, text of 11 points is 13 pixels high.
PHONE_LAYOUT = Layout(
    "phone", 330, 630, side=21, top=43, bottom=45, header=31, header_size=9,
    footer=37, footer_size=7, number_size=8, number_base=7,
)
LAYOUTS = {"a4": A4_LAYOUT, "phone": PHONE_LAYOUT}


@dataclass
class FileDetails:
    """What is printed around the text, and what the file says about itself."""
    title: str
    subject: str
    site: str = ""  # the address of the website, if there is one
    sample: bool = False  # True writes "Sample" on every page
    # Headings that start a new part, {link name: titles}. The first of its
    # titles that fits is shown at the top of the pages that follow.
    parts: dict[str, tuple[str, ...]] = field(default_factory=dict)
    # The link name of the table of contents, or "" in a file without one.
    contents: str = ""
    # The honest line at the foot of every page after the cover, or "".
    footer: str = ""
    layout: Layout = A4_LAYOUT


class HeadingCanvas(Canvas):
    """A PDF that remembers on which page each heading was drawn."""

    def __init__(self, *args, **kwargs):
        """Takes what reportlab gives. Starts with an empty list."""
        super().__init__(*args, **kwargs)
        self.heading_pages: dict[str, int] = {}


class TrialCanvas(HeadingCanvas):
    """A canvas for a layout that nobody will see: it only finds out where
    everything lands. Pictures are left out, and no file is written."""

    is_trial = True  # text blocks and drawings ask for it before they draw

    def drawImage(self, *_args, **_kwargs):
        """Leaves the picture out. Its place is known without it."""
        return 0, 0

    def save(self):
        """Writes nothing."""


def short_address(site: str) -> str:
    """Takes "https://example.com/". Gives "example.com"."""
    return site.split("://")[-1].strip("/")


def part_titles(
    details: FileDetails, pages: dict, page: int
) -> tuple[str, ...]:
    """Takes a page number. Gives the titles of the part it belongs to, the
    longest first."""
    titles = (details.title,)
    for key, part in details.parts.items():
        if key in pages and pages[key] <= page:
            titles = part
    return titles


def paint_sample_mark(canvas, right: float, base: float) -> None:
    """Draws the red "Sample" label. right is where it ends."""
    width = stringWidth("Sample", BOLD, 9) + 14
    canvas.setFillColor(colour(RED))
    canvas.roundRect(right - width, base - 4, width, 14, 7, fill=1, stroke=0)
    canvas.setFillColor(colour(WHITE))
    canvas.setFont(BOLD, 9)
    canvas.drawString(right - width + 7, base, "Sample")


def footer_lines(words: str, width: float, size: float) -> list[str]:
    """Takes the guidance line, the width for it and the size of its
    letters. Gives it in lines.

    On A4 it fits in one line. The narrow phone page needs two.
    """
    if not words:
        return []
    words = printable(words)
    if stringWidth(words, BODY, size) <= width:
        return [words]
    return balanced_lines(words, BODY, size, width)


def paint_brand_mark(canvas, left, bottom, size, code) -> None:
    """Draws the small mark beside the name of the website: a birth chart."""
    canvas.setStrokeColor(colour(code))
    canvas.setLineWidth(size * 0.065)
    canvas.rect(left, bottom, size, size, fill=0, stroke=1)
    canvas.line(left, bottom, left + size, bottom + size)
    canvas.line(left, bottom + size, left + size, bottom)
    half = size / 2
    corners = ((0, half), (half, size), (size, half), (half, 0), (0, half))
    for (x, up), (to_x, to_up) in zip(corners, corners[1:]):
        canvas.line(left + x, bottom + up, left + to_x, bottom + to_up)


def paint_header(canvas, details: FileDetails, pages: dict) -> None:
    """Draws the strip at the top: the chapter at the left and the name of
    the website at the right."""
    layout = details.layout
    left = layout.side
    right = layout.page_width - layout.side
    bottom = layout.page_height - layout.header
    canvas.setFillColor(colour(BAND))
    canvas.rect(0, bottom, layout.page_width, layout.header, fill=1, stroke=0)
    canvas.setFillColor(colour(DEEP))
    canvas.rect(0, bottom, layout.page_width, 1.6, fill=1, stroke=0)
    canvas.setFillColor(colour(SAFFRON))
    canvas.rect(0, bottom - 1.4, layout.page_width, 1.4, fill=1, stroke=0)

    size = layout.header_size
    base = bottom + layout.header * 0.36
    brand = size + 3
    start = right - stringWidth(BRAND, TITLE, brand)
    canvas.setFont(TITLE, brand)
    canvas.setFillColor(colour(DEEP))
    canvas.drawString(start, base, BRAND)
    mark = brand * 0.78
    start -= mark + 4
    paint_brand_mark(canvas, start, base - brand * 0.06, mark, DEEP)
    if details.sample:
        paint_sample_mark(canvas, start - 7, base)
        start -= stringWidth("Sample", BOLD, 9) + 21
    titles = part_titles(details, pages, canvas.getPageNumber())
    room = start - 10 - left
    for title in titles:
        title = printable(title)
        fitting = fitting_size(title, BOLD, size, room, smallest=size - 1.5)
        if stringWidth(title, BOLD, fitting) <= room:
            break
    canvas.setFont(BOLD, fitting_size(title, BOLD, fitting, room, 6))
    canvas.setFillColor(colour(INK))
    canvas.drawString(left, base, title)


def paint_footer(canvas, details: FileDetails, total: int) -> None:
    """Draws the strip at the foot: the guidance line, and below it the way
    to the contents, the address of the website and the page number."""
    layout = details.layout
    left = layout.side
    right = layout.page_width - layout.side
    canvas.setFillColor(colour(BAND))
    canvas.rect(0, 0, layout.page_width, layout.footer, fill=1, stroke=0)
    canvas.setFillColor(colour(DEEP))
    canvas.rect(0, layout.footer - 1, layout.page_width, 1, fill=1, stroke=0)

    size = layout.number_size
    base = layout.number_base
    lines = footer_lines(
        details.footer, layout.text_width, layout.footer_size
    )
    leading = layout.footer_size * FOOTER_LEADING
    room = layout.footer - 1 - base - size
    y = base + size + (room - leading * len(lines)) / 2
    y += leading * (len(lines) - 1) + layout.footer_size * 0.2
    canvas.setFont(BODY, layout.footer_size)
    canvas.setFillColor(colour(MUTED))
    for line in lines:
        canvas.drawCentredString(layout.page_width / 2, y, line)
        y -= leading

    number = f"Page {canvas.getPageNumber()} of {total}"
    canvas.setFillColor(colour(DEEP))
    canvas.setFont(BOLD, size)
    canvas.drawRightString(right, base, number)
    if details.contents:
        paint_way_back(canvas, details.contents, left, base, size)
    if details.site:
        address = printable(short_address(details.site))
        canvas.setFillColor(colour(MUTED))
        canvas.setFont(BODY, fitting_size(
            address, BODY, size * SITE_SIZE, layout.text_width - 2 * 64, 5
        ))
        canvas.drawCentredString(layout.page_width / 2, base, address)


def paint_way_back(canvas, key: str, left, base, size) -> None:
    """Draws the link to the table of contents, with a small arrow."""
    canvas.setFillColor(colour(DEEP))
    path = canvas.beginPath()
    path.moveTo(left, base + size * 0.05)
    path.lineTo(left + size * 0.8, base + size * 0.05)
    path.lineTo(left + size * 0.4, base + size * 0.65)
    path.close()
    canvas.drawPath(path, fill=1, stroke=0)
    canvas.setFont(BOLD, size)
    canvas.drawString(left + size * 1.15, base, "Contents")
    end = left + size * 1.15 + stringWidth("Contents", BOLD, size)
    # Larger than the word, so that a thumb finds it.
    canvas.linkRect("", key, (left - 6, 0, end + 10, base + size + 6))


def paint_edges(canvas, details, pages, total) -> None:
    """Draws the page itself with the strips at its top and its foot."""
    layout = details.layout
    canvas.saveState()
    canvas.setFillColor(colour(CREAM))
    canvas.rect(0, 0, layout.page_width, layout.page_height, fill=1, stroke=0)
    paint_header(canvas, details, pages)
    paint_footer(canvas, details, total or canvas.getPageNumber())
    canvas.restoreState()


def paint_wall(canvas, left, bottom, width, height) -> None:
    """Fills a part of the page with maroon, with a border of petals at its
    top and at its foot."""
    canvas.setFillColor(colour(DEEP))
    canvas.rect(left, bottom, width, height, fill=1, stroke=0)
    canvas.setFillColor(colour(SAFFRON))
    top = bottom + height
    canvas.rect(left, top - 9, width, 9, fill=1, stroke=0)
    canvas.rect(left, bottom, width, 3, fill=1, stroke=0)
    petal_row(canvas, left, left + width, top - 11, 16, MARIGOLD, up=False)
    petal_row(canvas, left, left + width, bottom + 5, 16, MARIGOLD)


def balanced_lines(
    words: str, font: str, size: float, width: float
) -> list[str]:
    """Takes a title. Gives it in lines of about the same length.

    It uses as few lines as possible, and of all ways to break them the one
    with the shortest longest line.
    """
    parts = words.split()
    if not parts:
        return []
    # best[n] holds the longest line and the lines for the first n words.
    best: list[tuple[int, float, list[str]]] = [(0, 0.0, [])]
    for end in range(1, len(parts) + 1):
        choice = None
        for start in range(end):
            line = " ".join(parts[start:end])
            length = stringWidth(line, font, size)
            if length > width and end - start > 1:
                continue
            count, longest, lines = best[start]
            found = (count + 1, max(longest, length), lines + [line])
            if choice is None or found[:2] < choice[:2]:
                choice = found
        best.append(choice)
    return best[-1][2]


def fitting_size(
    words: str, font: str, size: float, width: float, smallest: float = 8
) -> float:
    """Takes one line of text. Gives the largest size at which it fits."""
    while size > smallest and stringWidth(words, font, size) > width:
        size -= 0.5
    return size


def make_file(
    details: FileDetails,
    paint_first: Callable,
    make_blocks: Callable[[dict], list[Flowable]],
) -> bytes:
    """Gives the finished PDF.

    paint_first draws the whole first page. make_blocks takes the page number
    of each heading ({} in the first round) and gives everything after it.
    """
    def is_good(total: int, filled: float) -> bool:
        """True for a short file, and if the last page holds enough."""
        return total < LONG_FILE or filled >= LAST_PAGE_FILLED

    def build(change: float, total: int, pages: dict, trial: bool) -> tuple:
        """Gives what build_file gives."""
        return build_file(
            details, paint_first, make_blocks, change, total, pages, trial
        )

    with remembered_lines():
        _, total, filled, pages = build(0, 0, {}, True)
        # The page numbers do not move the text, so the first round nearly
        # always knows if the second one can be the finished file.
        trial = not is_good(total, filled)
        known = total, pages
        result, total, filled, pages = build(0, *known, trial)
        if is_good(total, filled):
            return build(0, *known, False)[0] if trial else result
        # A long file whose last page holds only some lines is laid out
        # again, with pages a few points higher or lower.
        for change in PAGE_CHANGES:
            _, total, filled, moved = build(change, total, pages, True)
            if filled >= LAST_PAGE_FILLED:
                return build(change, total, moved, False)[0]
        return build(0, *known, False)[0] if trial else result


def build_file(
    details: FileDetails, paint_first: Callable,
    make_blocks: Callable[[dict], list[Flowable]], change: float,
    total: int, pages: dict[str, int], trial: bool = False,
) -> tuple[bytes, int, float, dict[str, int]]:
    """Takes the same as make_file, how much higher the text of each page may
    be, in points, and what is known from the round before: the number of
    pages and the page of each heading. A trial has no pictures and gives an
    empty PDF.

    Gives the PDF, its number of pages, how much of the last page is filled,
    from 0 to 1, and the page of each heading."""
    layout = details.layout
    output = BytesIO()
    document = FlowingDocument(
        output, pagesize=(layout.page_width, layout.page_height),
        title=details.title, author=BRAND,
        subject=details.subject, creator=BRAND, lang=LANGUAGE,
        displayDocTitle=1, pageCompression=1,
    )

    def first_page(canvas, _document):
        """Draws the first page before its text."""
        if trial:
            return
        canvas.saveState()
        paint_first(canvas, total)
        canvas.restoreState()

    def other_page(canvas, _document):
        """Draws the header and footer of the other pages."""
        if trial:
            return
        paint_edges(canvas, details, pages, total)

    document.addPageTemplates([
        PageTemplate(
            "first", [text_frame(layout, change)], onPage=first_page
        ),
        PageTemplate(
            "text", [text_frame(layout, change)], onPage=other_page
        ),
    ])
    blocks: list[Flowable] = [NextPageTemplate("text"), PageBreak()]
    blocks.extend(make_blocks(pages))
    blocks.append(FiguresHere())
    document.build(
        blocks, canvasmaker=TrialCanvas if trial else HeadingCanvas
    )
    frame = document.frame
    filled = 1 - (frame._y - frame._y1p) / (frame._y2 - frame._y1p)
    return (output.getvalue(), document.page, filled,
            document.canv.heading_pages)


def text_frame(layout: Layout = A4_LAYOUT, change: float = 0) -> Frame:
    """Takes the layout, and how many points higher the text may be. Gives
    the part of a page that the text may use."""
    return Frame(
        layout.side, layout.bottom - change, layout.text_width,
        layout.text_height + change,
        leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0,
    )
