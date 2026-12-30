"""The parts of a PDF that only the long reports have: the head of a chapter,
the boxes "What we found", "When it matters" and "What helps", and the cards.
"""

from reportlab.platypus import Flowable

from .blocks import (
    Box, BoxRow, Heading, Picture, bold, facts_box, height_of,
    planet_picture, plain, rich_text, side_by_side, text,
)
from .flow import spaces_and_heights
from .look import (
    DEEP, HEADING, LINE, MARIGOLD, PALE, PAPER, TITLE, WHITE, colour,
    printable, printed_planet,
)
from .ornaments import halo, mantra_picture, petal_row
from .pages import TEXT_WIDTH, balanced_lines, fitting_size

# The planet in the head of a chapter, in points.
CHAPTER_PLANET = 50

# One planet looks into the head of each chapter, as on the website.
CHAPTER_PLANETS = (
    "Jupiter", "Saturn", "Moon", "Venus", "Mars", "Mercury", "Rahu", "Sun",
    "Ketu",
)
TOP_HEIGHT = 84
PETALS = 15  # the width of one petal in the border of the band
# A text column narrower than this is a narrow one.
NARROW = 420
# Cards up to this height stand two in a row.
SHORT_CARD = 175
# The share of the left one of two boxes in a row.
BOX_SHARES = (0.5, 0.6, 0.4, 0.68, 0.32)
LIST_SPACE = 16  # between two lists next to each other
MANTRA_HEIGHT = 25  # of its line in Devanagari, with the signs above and below
GREEN_PALE = "#e8f2dc"
# The fill and the outline of a card, by its look.
CARD_LOOKS = {
    "good": (PALE, None), "steady": (PAPER, None),
    "careful": (WHITE, LINE), "plain": (PAPER, None),
}


class ChapterTop(Heading):
    """The maroon band with the number and the title of a chapter.

    It is as wide as the text. A chapter may begin in the middle of a page,
    so that the page before it is not left half empty.
    """

    def __init__(self, number: int, title: str, key: str, level: int):
        """Takes the chapter's number and title, its link name and depth."""
        super().__init__(title, "title", key, level)
        self.number = number
        self.size = 21
        self.lines: list[str] = []

    def getKeepWithNext(self):
        """The band stays with the first heading below it."""
        return 1

    def wrap(self, width, height):
        """Gives the size. A title of three lines makes the band higher."""
        self.width = width
        room = width - CHAPTER_PLANET - 60
        self.size = fitting_size(self.words, TITLE, 21, room, smallest=16)
        self.lines = balanced_lines(self.words, TITLE, self.size, room)
        more = max(len(self.lines) - 2, 0)
        self.height = TOP_HEIGHT + more * (self.size - 1)
        return width, self.height

    def split(self, width, height):
        """It is never split."""
        return []

    def getSpaceBefore(self):
        """Gives the free space above."""
        return 20

    def getSpaceAfter(self):
        """Gives the free space below."""
        return 12

    def draw(self):
        """Draws the band, the planet and the title, and keeps the page."""
        canvas = self.canv
        canvas.bookmarkHorizontal(self.key, 0, self.height + 14)
        canvas.addOutlineEntry(self.words, self.key, self.level, closed=True)
        canvas.heading_pages[self.key] = canvas.getPageNumber()
        if getattr(canvas, "is_trial", False):
            return
        canvas.saveState()
        path = canvas.beginPath()
        path.roundRect(0, 0, self.width, self.height, 10)
        canvas.clipPath(path, stroke=0, fill=0)
        canvas.setFillColor(colour(DEEP))
        canvas.rect(0, 0, self.width, self.height, fill=1, stroke=0)
        planet = CHAPTER_PLANETS[(self.number - 1) % len(CHAPTER_PLANETS)]
        middle = self.width - CHAPTER_PLANET / 2 - 14
        height = (self.height + PETALS * 0.8) / 2  # above the border
        petal_row(canvas, 0, self.width, 2.5, PETALS, MARIGOLD)
        halo(canvas, middle, height, CHAPTER_PLANET / 2 - 1, MARIGOLD)
        size = CHAPTER_PLANET - 13
        canvas.drawImage(
            printed_planet(planet), middle - size / 2, height - size / 2,
            size, size, mask="auto",
        )
        canvas.setFillColor(colour(MARIGOLD))
        canvas.setFont(HEADING, 11)
        y = self.height - 22
        if len(self.lines) > 1:
            y += 5
        canvas.drawString(18, y, f"Chapter {self.number}")
        canvas.setFillColor(colour(WHITE))
        canvas.setFont(TITLE, self.size)
        y -= 6
        for line in self.lines:
            y -= self.size - 1
            canvas.drawString(18, y, line)
        canvas.restoreState()


def found_box(item: dict) -> list[Flowable]:
    """Takes a section. Gives the box with what was found, if it has one."""
    if not item.get("found"):
        return []
    blocks = [text("What we found", "small heading")]
    for line in item["found"]:
        blocks.append(text(line, "boxed"))
    box = Box(blocks, PALE, MARIGOLD, padding=10)
    # It stays with the first lines of the text below it.
    box.keepWithNext = 1
    box.may_end_page = True
    return [box]


def when_box(item: dict) -> list[Flowable]:
    """Takes a section. Gives the box with its dates, if it has any."""
    if not item.get("when"):
        return []
    blocks = [text("When it matters", "small heading")]
    for line in item["when"]:
        blocks.append(text(line, "fact", "•"))
    return [Box(blocks, WHITE, LINE, padding=10)]


def helps_box(item: dict) -> list[Flowable]:
    """Takes a section. Gives the box with ideas, if it has any."""
    if not item.get("helps"):
        return []
    blocks = [text("What helps", "small heading")]
    for line in item["helps"]:
        blocks.append(text(line, "fact", "•"))
    return [Box(blocks, GREEN_PALE, padding=10)]


class Card(Box):
    """A box with one card. Its colour follows the look of the card."""

    def __init__(self, blocks, look):
        """Takes the blocks inside and the look, a name from CARD_LOOKS."""
        fill, line = CARD_LOOKS[look]
        super().__init__(blocks, fill, line, padding=11, after=9)
        self.look = look

    def part(self, blocks):
        """Takes some of the blocks. Gives a card of the same look."""
        return Card(blocks, self.look)


def card_head(card: dict, width: float = TEXT_WIDTH) -> Flowable:
    """Takes a card and the width of the text column. Gives its title, with
    the planet and the tag if any."""
    words = rich_text(bold(card["title"]), "result")
    if card["tag"]:
        words = rich_text(
            f"{bold(card['title'])} <font size=10>"
            f"&nbsp;&nbsp;{printable(card['tag'])}</font>", "result",
        )
    if not card["planet"]:
        words.spaceAfter = 5
        return words
    row = side_by_side(
        [planet_picture(card["planet"], 24)], [words], 24, width - 26,
        space=8, align="MIDDLE",
    )
    row.spaceAfter = 6
    return row


def list_blocks(named_list: dict) -> list[Flowable]:
    """Takes a list of a card. Gives its name and its lines."""
    blocks = [rich_text(bold(named_list["name"]), "how")]
    for line in named_list["items"]:
        blocks.append(text(line, "fact", "•"))
    return blocks


def lists_side_by_side(
    lists: list[dict], width: float
) -> list[Flowable]:
    """Takes the lists of a card and the width inside it. Gives them in the
    least room: two short lists next to each other, and a long list of short
    lines in two columns."""
    half = (width - LIST_SPACE) / 2
    blocks: list[Flowable] = []
    number = 0
    while number < len(lists):
        first = list_blocks(lists[number])
        following = None
        if number + 1 < len(lists):
            following = list_blocks(lists[number + 1])
        if following and abs(len(first) - len(following)) <= 2:
            stacked = spaces_and_heights(first + following, width)
            beside = max(
                spaces_and_heights(first, half),
                spaces_and_heights(following, half),
            )
            if beside < stacked - 15:
                row = side_by_side(first, following, half, width, LIST_SPACE)
                row.spaceAfter = 4
                blocks.append(row)
                number += 2
                continue
        items = first[1:]
        middle = (len(items) + 1) // 2
        if len(items) >= 4 and (
            max(height_of(item, half) for item in items) < 14
        ):
            row = side_by_side(
                items[:middle], items[middle:], half, width, LIST_SPACE
            )
            row.spaceAfter = 3
            blocks.extend([first[0], row])
        else:
            blocks.extend(first)
        number += 1
    return blocks


def mantra_blocks(mantra: dict, width: float) -> list[Flowable]:
    """Takes the mantra of a card, as {"latin", "script", "meaning"}, and the
    width inside the card. Gives it in Devanagari, with the English letters
    and the meaning next to it or, in a narrow card, below it.
    """
    words = rich_text(
        f"{bold(mantra['latin'])}<br/>{plain(mantra['meaning'])}", "boxed"
    )
    found = mantra_picture(mantra["latin"])
    if found is None:
        return [words]
    picture, wide = found

    def paint(canvas, room, height):
        """Draws the line in Devanagari."""
        canvas.drawImage(picture, 0, 0, room, height, mask="auto")

    script = Picture(MANTRA_HEIGHT, paint, width=wide * MANTRA_HEIGHT)
    if width < NARROW - 22:
        script.spaceAfter = 3
        words.spaceAfter = 6
        return [script, words]
    row = side_by_side(
        [script], [words], 5.3 * MANTRA_HEIGHT, width, space=10,
        align="MIDDLE",
    )
    row.spaceAfter = 6
    return [row]


def one_card(card: dict, width: float) -> Card:
    """Takes a card of a section and its width. Gives the box."""
    inside = width - 22
    blocks = [card_head(card, inside)]
    blocks[0].keepWithNext = 1
    for paragraph in card["paragraphs"]:
        blocks.append(text(paragraph, "boxed"))
    if card.get("mantra"):
        blocks.extend(mantra_blocks(card["mantra"], inside))
    if width < NARROW:
        for named_list in card["lists"]:
            blocks.extend(list_blocks(named_list))
    else:
        blocks.extend(lists_side_by_side(card["lists"], inside))
    return Card(blocks, card["look"])


def cards_blocks(
    cards: list[dict], width: float = TEXT_WIDTH
) -> list[Flowable]:
    """Takes the cards of a section and the width of the text column.

    Short cards stand two in a row, long ones below each other.
    """
    half = (width - 12) / 2
    whole = [one_card(card, width) for card in cards]
    if width < NARROW or len(cards) < 2:
        return whole
    halves = [one_card(card, half) for card in cards]
    if max(height_of(card, half) for card in halves) > SHORT_CARD:
        return whole
    blocks: list[Flowable] = []
    for number in range(0, len(cards) - 1, 2):
        blocks.append(BoxRow(halves[number], halves[number + 1]))
    if len(cards) % 2:
        blocks.append(whole[-1])
    return blocks


def boxes_in_least_room(
    boxes: list[Box], width: float
) -> list[Flowable]:
    """Takes the boxes at the end of a section. Puts two of them next to
    each other where that takes less room."""
    if width < NARROW or len(boxes) < 2:
        return list(boxes)
    tall = [height_of(box, width) + box.after for box in boxes]
    best = sum(tall) - 8
    choice = None
    for number in range(len(boxes) - 1):
        left, right = boxes[number], boxes[number + 1]
        others = sum(tall) - tall[number] - tall[number + 1]
        for share in BOX_SHARES:
            first = height_of(left, (width - 12) * share)
            second = height_of(right, (width - 12) * (1 - share))
            # Not a full box next to one that is mostly empty.
            if min(first, second) < 0.5 * max(first, second):
                continue
            room = others + max(first, second) + left.after
            if room < best:
                best = room
                choice = (number, share)
    if choice is None:
        return list(boxes)
    number, share = choice
    row = BoxRow(boxes[number], boxes[number + 1], share)
    return boxes[:number] + [row] + boxes[number + 2:]


def section_boxes(item: dict) -> list[Box]:
    """Takes a section. Gives the boxes that stand below its text."""
    blocks = []
    blocks.extend(when_box(item))
    blocks.extend(helps_box(item))
    if item["facts"]:
        # Reports from before Phase 6 have no title of their own here.
        title = item.get("proof") or "From your chart"
        blocks.append(facts_box(title, item["facts"]))
    return blocks

