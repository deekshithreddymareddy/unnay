"""The building blocks of a PDF page: texts, boxes, tables and headings.

reportlab puts blocks under each other and starts a new page when one does not
fit. A block knows its height (wrap), and how to draw itself (draw).
"""

from xml.sax.saxutils import escape

from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import Flowable, Table, TableStyle

from .flow import splits_anywhere
from .lines import TextBlock
from .look import (
    BODY, BOLD, DEEP, FIELD, INK, LINE, NOW, PALE, PAPER, WHITE, colour,
    printable, printed_planet, styles,
)
from .ornaments import ribbon
from .pages import TEXT_HEIGHT

CELL_SPACE = 12  # between two columns of a table
# A column made for its longest text is wider by this much, in points. With the
# exact width, a rounding error could put the last letter on a second line.
HAIR = 0.05
# A column with long texts gets at least this much room.
LEAST_WIDTH = 130
# A phone page takes a table with many columns up to this share of its width:
# a little over 1, so that one long cell may take a second line.
ONE_LINE_ROOM = 1.06
# On the narrow phone page a very long table with short cells becomes one
# slim card of two lines for each row (slim_cards). Full cards, with the name
# of the column before every cell, would fill dozens of pages: 36 for the 254
# cities and 11 for the 60 months. A table of up to three dozen rows keeps the
# full cards, which need no key.
SLIM_FROM_ROWS = 40
SLIM_LONGEST_CELL = 60
# The line that names the columns comes again after this many slim cards,
# about once on every page.
SLIM_LEGEND_EVERY = 12
DOT = " \u00b7 "
# A table up to this height is never split over two pages.
WHOLE_TABLE = 110
# When a box goes on on the next page, each part is at least this high.
LEAST_PART = 84
# The free space on the ribbon of a heading: before the words, after them,
# and above and below them.
RIBBON_START = 14
RIBBON_END = 24
RIBBON_SPACE = 3.5


def tie_last_words(words: str) -> str:
    """Takes a text. Keeps a short last word together with the one before it.

    Otherwise a single "3." can stand alone in the last line.
    """
    parts = words.rsplit(" ", 1)
    if len(parts) == 2 and len(words) > 24 and len(parts[1]) < 9:
        return "\u00a0".join(parts)
    return words


def text(words: str, style: str = "text", bullet: str = "") -> TextBlock:
    """Takes plain words and the name of a style. Gives a text block."""
    words = escape(tie_last_words(printable(words)))
    if bullet:
        return TextBlock(words, styles()[style], bulletText=bullet)
    return TextBlock(words, styles()[style])


def bold(words: str) -> str:
    """Takes plain words. Gives them in bold, for rich_text."""
    return f"<b>{escape(printable(words))}</b>"


def plain(words: str) -> str:
    """Takes plain words. Gives them ready for rich_text."""
    return escape(printable(words))


def rich_text(
    parts: str, style: str = "text", changed: ParagraphStyle | None = None
) -> TextBlock:
    """Takes a text made with bold() and plain(). Gives a text block."""
    return TextBlock(parts, changed or styles()[style])


def keep_together(blocks: list[Flowable]) -> list[Flowable]:
    """Takes blocks. Marks them, so that they all land on the same page.

    A heading right before them stays with them too. That would not work with
    reportlab's own KeepTogether.
    """
    for block in blocks[:-1]:
        block.keepWithNext = 1
    return blocks


def height_of(block: Flowable, width: float) -> float:
    """Takes a block and the width it may use. Gives its height."""
    return block.wrap(width, 100000)[1]


class Picture(Flowable):
    """A drawing made by a plain function."""

    def __init__(self, height, paint, *details, width=None):
        """Takes the height and a function such as draw_timeline.

        The function is called with the canvas, the width, the height and the
        details.
        """
        super().__init__()
        self.asked_width = width
        self.height = height
        self.paint = paint
        self.details = details

    def wrap(self, width, height):
        """Takes the free space. Gives the size of the drawing."""
        self.width = self.asked_width or width
        return self.width, self.height

    def draw(self):
        """Draws it, but not in a layout that nobody will see."""
        if getattr(self.canv, "is_trial", False):
            return
        self.canv.saveState()
        self.paint(self.canv, self.width, self.height, *self.details)
        self.canv.restoreState()


class Box(Flowable):
    """A coloured box with rounded corners around other blocks.

    A high box may go on on the next page. A low one is moved there whole.
    """

    def __init__(self, blocks, fill, line=None, padding=12, after=10):
        """Takes the blocks inside, the colours and the space around them."""
        super().__init__()
        self.blocks = blocks
        self.fill = fill
        self.line = line
        self.padding = padding
        self.after = after

    def getSpaceAfter(self):
        """Gives the free space below the box."""
        return self.after

    def inner_heights(self, width) -> list[float]:
        """Takes the width of the box. Gives the height of each block in it."""
        inside = width - 2 * self.padding
        heights = []
        for number, block in enumerate(self.blocks):
            height = height_of(block, inside)
            if number < len(self.blocks) - 1:
                height += block.getSpaceAfter()
            heights.append(height)
        return heights

    def wrap(self, width, height):
        """Takes the free space. Gives the size of the box."""
        self.width = width
        self.heights = self.inner_heights(width)
        self.height = sum(self.heights) + 2 * self.padding
        return self.width, self.height

    def part(self, blocks: list[Flowable]) -> "Box":
        """Takes some of the blocks. Gives a box of the same look with them."""
        return Box(blocks, self.fill, self.line, self.padding, self.after)

    def split(self, width, height):
        """Takes the free space. Gives two boxes, or [] for the next page.

        A box is divided only between two blocks, with at least LEAST_PART
        on each page, and never below a title or the name of a list.
        """
        self.wrap(width, height)
        if len(self.blocks) < 4 or height < LEAST_PART:
            return []
        used = 2 * self.padding
        best = 0
        for number, block_height in enumerate(self.heights[:-1], start=1):
            used += block_height
            if used > height:
                break
            rest = self.height - used + 2 * self.padding
            if number < 2 or used < LEAST_PART or rest < LEAST_PART:
                continue
            if not self.blocks[number - 1].getKeepWithNext():
                best = number
        if not best:
            return []
        return [self.part(self.blocks[:best]), self.part(self.blocks[best:])]

    def draw(self):
        """Draws the box and everything in it."""
        canvas = self.canv
        canvas.saveState()
        canvas.setFillColor(colour(self.fill))
        stroke = 0
        if self.line:
            canvas.setStrokeColor(colour(self.line))
            canvas.setLineWidth(1)
            stroke = 1
        canvas.roundRect(
            0, 0, self.width, self.height, 9, fill=1, stroke=stroke
        )
        canvas.restoreState()
        top = self.height - self.padding
        for block, height in zip(self.blocks, self.heights):
            own_height = height_of(block, self.width - 2 * self.padding)
            block.drawOn(canvas, self.padding, top - own_height)
            top -= height


class BoxRow(Flowable):
    """Two boxes next to each other, both as high as the higher one."""

    def __init__(
        self, left: Box, right: Box, share: float = 0.5, space: float = 12
    ):
        """Takes the two boxes, the share of the width that the left one
        gets, and the space between them."""
        super().__init__()
        self.boxes = (left, right)
        self.share = share
        self.space = space

    def getSpaceAfter(self):
        """Gives the free space below."""
        return self.boxes[0].after

    def wrap(self, width, height):
        """Takes the free space. Gives the size of the row."""
        self.width = width
        left = (width - self.space) * self.share
        self.widths = (left, width - self.space - left)
        self.height = max(
            box.wrap(wide, height)[1]
            for box, wide in zip(self.boxes, self.widths)
        )
        for box in self.boxes:
            box.height = self.height
        return width, self.height

    def draw(self):
        """Draws both boxes."""
        self.boxes[0].drawOn(self.canv, 0, 0)
        self.boxes[1].drawOn(self.canv, self.widths[0] + self.space, 0)


class Heading(TextBlock):
    """A heading that is also in the table of contents and the bookmarks."""

    def __init__(self, words, style, key, level):
        """Takes the words, a style, the link's name and its depth, 0 or 1."""
        shown = escape(tie_last_words(printable(words)))
        super().__init__(shown, styles()[style])
        self.words = printable(words)
        self.key = key
        self.level = level
        # The heading of a section stands on a ribbon, others on the page.
        self.on_ribbon = style == "heading"

    def wrap(self, width, height):
        """Takes the free space. Gives the size, with that of the ribbon."""
        if not self.on_ribbon:
            return super().wrap(width, height)
        room = width - RIBBON_START - RIBBON_END
        self.words_height = super().wrap(room, height)[1]
        self.words_width = max(self.getActualLineWidths0())
        self.width = width
        self.height = self.words_height + 2 * RIBBON_SPACE
        return width, self.height

    def split(self, width, height):
        """A heading on a ribbon is never split."""
        if self.on_ribbon:
            return []
        return super().split(width, height)

    def draw(self):
        """Draws the heading and remembers its page."""
        canvas = self.canv
        canvas.bookmarkHorizontal(self.key, 0, self.height + 14)
        canvas.addOutlineEntry(self.words, self.key, self.level, closed=False)
        canvas.heading_pages[self.key] = canvas.getPageNumber()
        if not self.on_ribbon:
            super().draw()
            return
        whole = self.height
        canvas.saveState()
        ribbon(
            canvas, 0, 0, self.words_width + RIBBON_START + RIBBON_END, whole
        )
        canvas.translate(RIBBON_START, RIBBON_SPACE)
        self.height = self.words_height
        super().draw()
        self.height = whole
        canvas.restoreState()


class ContentsLine(Flowable):
    """One line of the table of contents: words, dots and the page number."""

    def __init__(self, words, page, key, is_group=False, small=False):
        """Takes the words, the page number or None, and the link's name."""
        super().__init__()
        style = "contents line"
        if small:
            style = "small contents line"
        if is_group:
            style = "contents group"
        self.block = TextBlock(escape(printable(words)), styles()[style])
        self.words = printable(words)
        self.page = page
        self.key = key
        self.is_group = is_group

    def getSpaceBefore(self):
        """Gives the free space above. Groups stand apart."""
        if self.is_group:
            return 11
        return 0

    def getSpaceAfter(self):
        """Gives the free space below."""
        return 2.5

    def getKeepWithNext(self):
        """A group's title must not stand alone at the end of a page."""
        return self.is_group

    def wrap(self, width, height):
        """Takes the free space. Gives the size of the line."""
        self.width = width
        self.height = height_of(self.block, width - 40)
        return self.width, self.height

    def draw(self):
        """Draws the line. A click anywhere on it goes to the page."""
        canvas = self.canv
        self.block.drawOn(canvas, 0, 0)
        style = self.block.style
        last_width = self.block.getActualLineWidths0()[-1]
        base = self.height - style.leading * len(self.block.blPara.lines)
        base += style.leading - style.fontSize
        canvas.saveState()
        number = ""
        if self.page:
            number = str(self.page)
        size = min(style.fontSize, 11)
        canvas.setFont(BOLD, size)
        canvas.setFillColor(colour(INK))
        canvas.drawRightString(self.width, base, number)
        canvas.setStrokeColor(colour(FIELD))
        canvas.setLineWidth(1)
        canvas.setLineCap(1)
        canvas.setDash([0.1, 4])
        end = self.width - stringWidth(number, BOLD, size) - 6
        canvas.line(last_width + 7, base + 1.5, end, base + 1.5)
        canvas.restoreState()
        canvas.linkRect(
            "", self.key, (0, 0, self.width, self.height), relative=1
        )


def facts_box(title: str, facts: list[str]) -> Box:
    """Takes a title and facts. Gives the pale box with a list of them."""
    blocks = [text(title, "small heading")]
    for fact in facts:
        blocks.append(text(fact, "fact", "•"))
    return Box(blocks, PAPER, padding=10)


def tag(words: str) -> Picture:
    """Takes a few words. Gives them in a small pale label."""
    words = printable(words)
    width = stringWidth(words, BOLD, 9.5) + 18

    def paint(canvas, width, height):
        """Draws the label."""
        canvas.setFillColor(colour(PALE))
        canvas.roundRect(0, 0, width, 16, 8, fill=1, stroke=0)
        canvas.setFillColor(colour(INK))
        canvas.setFont(BOLD, 9.5)
        canvas.drawString(9, 4.6, words)

    label = Picture(16, paint, width=width)
    label.spaceAfter = 6
    label.keepWithNext = 1
    return label


def planet_picture(name: str, size: float) -> Picture:
    """Takes a planet and a size in points. Gives its picture."""

    def paint(canvas, width, height):
        """Draws the planet."""
        canvas.drawImage(
            printed_planet(name), 0, 0, width, height, mask="auto"
        )

    return Picture(size, paint, width=size)


# --- Tables ----------------------------------------------------------------

def is_number(cell: str) -> bool:
    """Takes the text of a cell. Gives True for "4", "+9", "65%" or "1.5"."""
    cleaned = cell.strip().lstrip("+-").rstrip("%").replace(".", "", 1)
    return cleaned.isdigit()


def number_columns(rows: list[list[str]]) -> list[bool]:
    """Takes the rows. Says for each column if it holds only numbers."""
    answer = []
    for column in range(len(rows[0])):
        only_numbers = True
        for row in rows:
            if not is_number(row[column]):
                only_numbers = False
        answer.append(only_numbers)
    return answer


def wanted_widths(head: list[str], rows: list[list[str]]) -> list[float]:
    """Takes the texts of a table. Gives the width with which each column
    needs no second line."""
    wanted = []
    for column in range(len(head)):
        longest = stringWidth(head[column], BOLD, 9)
        for row in rows:
            font = BODY
            if column == 0:
                font = BOLD
            longest = max(longest, stringWidth(row[column], font, 10))
        # The first and last cells also have 6 points towards the edge.
        wanted.append(longest + CELL_SPACE + 7 + HAIR)
    return wanted


def fits_the_phone(
    head: list[str], rows: list[list[str]], width: float
) -> bool:
    """True if a table with many columns can stay a table on the narrow phone
    page: with short cells, hardly any of them needs a second line."""
    return sum(wanted_widths(head, rows)) <= width * ONE_LINE_ROOM


def column_widths(
    head: list[str], rows: list[list[str]], width: float
) -> list[float]:
    """Takes the texts of a table and its width. Gives each column's width.

    Short columns get the room they need. The long ones share the rest, in
    proportion to their texts.
    """
    wanted = wanted_widths(head, rows)

    # No column is narrower than its longest word, so no word is broken.
    least = []
    for column in range(len(head)):
        longest = 0.0
        for number, words in enumerate([head] + rows):
            font, size = (BOLD, 9) if number == 0 else (BODY, 10)
            if number and column == 0:
                font = BOLD
            for word in tie_last_words(words[column]).split(" "):
                longest = max(longest, stringWidth(word, font, size))
        least.append(min(longest + CELL_SPACE + 7 + HAIR, width / 2))

    given = [0.0] * len(head)
    # The shortest column first.
    waiting = sorted(range(len(head)), key=lambda column: wanted[column])
    room = width
    while waiting:
        column = waiting[0]
        for_others = 0
        for other in waiting[1:]:
            for_others += min(wanted[other], LEAST_WIDTH)
        if wanted[column] + for_others > room:
            break
        given[column] = wanted[column]
        room -= wanted[column]
        waiting.remove(column)
    if waiting:
        # A column whose share is too small for its longest word gets that.
        for column in list(waiting):
            total = sum(wanted[other] for other in waiting)
            if room * wanted[column] / total < least[column] and (
                len(waiting) > 1
            ):
                given[column] = least[column]
                room -= least[column]
                waiting.remove(column)
        total = sum(wanted[column] for column in waiting)
        for column in waiting:
            given[column] = room * wanted[column] / total
    else:
        # Everything fits on one line, so spread the columns over the page.
        total = sum(given)
        for column in range(len(given)):
            given[column] += room * given[column] / total
    return given


def table_look(
    rows: int, strong_rows: list[int] | None = None, heads: int = 1
) -> list:
    """Takes the number of rows with the head, the numbers of the rows that
    count now, 0 = the first one below the head, and the number of rows of
    the head. Gives the look of a table: a maroon head, and rows of two
    colours in turn."""
    look = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("LEFTPADDING", (0, 0), (0, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
        ("BACKGROUND", (0, 0), (-1, heads - 1), colour(DEEP)),
        ("BOX", (0, 0), (-1, -1), 0.8, colour(LINE)),
    ]
    for number in range(heads, rows):
        fill = PAPER if (number - heads) % 2 else WHITE
        if number - heads in (strong_rows or []):
            fill = NOW
        look.append(("BACKGROUND", (0, number), (-1, number), colour(fill)))
    return look


def table_blocks(
    head: list[str], rows: list[list[str]], width: float,
    strong_rows: list[int] | None = None, whole: bool = False,
    page_height: float = TEXT_HEIGHT,
) -> list[Flowable]:
    """Takes the texts of a table. Gives the blocks that show it.

    The head is repeated on every page. strong_rows are the numbers of rows
    with a coloured background, such as the period that runs now. whole keeps
    the table on one page, unless it is longer than page_height, the height
    of the text on a page.
    """
    head = [printable(cell) for cell in head]
    cleaned = []
    for row in rows:
        cleaned.append([printable(cell) for cell in row])
    if not cleaned:
        return []
    widths = column_widths(head, cleaned, width)
    numbers = number_columns(cleaned)

    lines = []
    cells = []
    for column, words in enumerate(head):
        style = "head cell"
        # The first column is always on the left, so its heading is too.
        if numbers[column] and column > 0:
            style = "right head cell"
        cells.append(text(words, style))
    lines.append(cells)
    for row in cleaned:
        cells = []
        for column, words in enumerate(row):
            style = "cell"
            if column == 0:
                style = "strong cell"
            elif numbers[column]:
                style = "right cell"
            cells.append(text(words, style))
        lines.append(cells)

    look = table_look(len(lines), strong_rows)
    look.extend([
        ("RIGHTPADDING", (0, 0), (-1, -1), CELL_SPACE),
        ("RIGHTPADDING", (-1, 0), (-1, -1), 6),
    ])
    table = Table(lines, colWidths=widths, repeatRows=1)
    table.setStyle(TableStyle(look))
    table.spaceAfter = 11
    longest = WHOLE_TABLE
    if whole:
        # A heading must fit above it.
        longest = page_height - 60
    if height_of(table, width) <= longest:
        table.splitByRow = 0
        return [table]
    # Never only the head and one row at the end of a page.
    splits_anywhere(table, len(lines))
    return [table]


def row_cards(head: list[str], rows: list[list[str]]) -> list[Flowable]:
    """Takes the texts of a table. Gives one small card for each row.

    The narrow phone page uses it for tables with many columns. The first
    cell is the title of the card. Each other cell gets the name of its
    column in front, such as "Dates: June 2030 to November 2030". An empty
    cell is left out.
    """
    cards: list[Flowable] = []
    for row in rows:
        blocks = [rich_text(bold(row[0]), "strong cell")]
        for name, cell in zip(head[1:], row[1:]):
            if not str(cell).strip():
                continue
            blocks.append(rich_text(f"{bold(name)}: {plain(cell)}", "cell"))
        card = Box(blocks, PAPER, padding=9, after=6)
        cards.append(card)
    if cards:
        cards[-1].after = 14
    return cards


def reads_slim(rows: list[list[str]]) -> bool:
    """Takes the rows of a table. Tells whether slim cards suit it: many
    rows, every cell short, and no cell empty before the last column, so
    that the cells of a card always stand in the order of the columns."""
    if len(rows) < SLIM_FROM_ROWS:
        return False
    for row in rows:
        if any(len(str(cell)) > SLIM_LONGEST_CELL for cell in row):
            return False
        if not all(str(cell).strip() for cell in row[:-1]):
            return False
    return True


def slim_legend(head: list[str]) -> TextBlock:
    """Takes the head of a table. Gives the line that says what a slim card
    holds, such as "Each card: Month, then Support, Score and Hours."."""
    rest = DOT.join(plain(name) for name in head[1:])
    return rich_text(
        f"Each card: {bold(head[0])}, then {rest}.", "card legend"
    )


def slim_cards(head: list[str], rows: list[list[str]]) -> list[Flowable]:
    """Takes the texts of a long table with short cells. Gives one slim card
    for each row.

    The first cell is the title of the card. The other cells follow in one
    line, in the order of the columns and without their names. A line before
    the first card names the columns, and comes again every
    SLIM_LEGEND_EVERY cards. An empty last cell is left out.
    """
    blocks: list[Flowable] = []
    for number, row in enumerate(rows):
        if number % SLIM_LEGEND_EVERY == 0:
            blocks.append(slim_legend(head))
        lines = [rich_text(bold(row[0]), "strong cell")]
        rest = [plain(cell) for cell in row[1:] if str(cell).strip()]
        if rest:
            lines.append(rich_text(DOT.join(rest), "cell"))
        blocks.append(Box(lines, PAPER, padding=6, after=4))
    if rows:
        blocks[-1].after = 14
    return blocks


def side_by_side(
    left: list[Flowable], right: list[Flowable], left_width: float,
    width: float, space: float = 20, align: str = "TOP",
) -> Table:
    """Takes two lists of blocks. Gives them next to each other."""
    table = Table(
        [[left, right]], colWidths=[left_width + space,
                                    width - left_width - space],
    )
    table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), align),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (0, 0), space),
        ("RIGHTPADDING", (1, 0), (1, 0), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    return table


def note_box(title: str, notes: list[str], fill: str = PALE) -> Box:
    """Takes a title and texts. Gives a box with them."""
    blocks = [text(title, "small heading")]
    for note in notes:
        blocks.append(text(note, "boxed"))
    return Box(blocks, fill)


def line_box(title: str, notes: list[str]) -> Box:
    """Takes a title and texts. Gives a white box with a thin line."""
    blocks = [rich_text(bold(title), "boxed")]
    for note in notes:
        blocks.append(text(note, "boxed"))
    return Box(blocks, WHITE, LINE)
