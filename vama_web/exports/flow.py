"""How the blocks of a PDF run over its pages, so that no page is left half empty.

reportlab moves a block that does not fit to the next page and leaves the rest
of the page empty. Here a drawing without room waits for the top of the next
page, as in a printed book, and the text goes on in its place. A heading stays
with the start of what follows it, not with all of it.
"""

from reportlab.platypus import (
    BaseDocTemplate, Flowable, KeepTogether, Paragraph, Table,
)
from reportlab.platypus.doctemplate import NullActionFlowable

# A heading needs at least this much of the block below it on its page.
LEAST_START = 60


class Figure(Flowable):
    """A block that may wait for the next page while the text goes on."""

    forced = False  # True once it has waited, so that it is placed

    def fits(self, width: float, height: float) -> bool:
        """Takes the free space. Gives True if the figure has room there."""
        return self.wrap(width, height)[1] <= height


class FiguresHere(NullActionFlowable):
    """Marks a place that no waiting figure may pass, such as the end of a
    chapter."""


def spaces_and_heights(blocks: list[Flowable], width: float) -> float:
    """Takes blocks and a width. Gives the height of all of them together."""
    total = 0.0
    before = 0.0
    for number, block in enumerate(blocks):
        if number:
            total += max(before, block.getSpaceBefore())
        total += block.wrap(width, 100000)[1]
        before = block.getSpaceAfter()
    return total


def can_start(block: Flowable, width: float, room: float, canvas) -> bool:
    """Takes a block and the free space. True if a part of it fits there."""
    if isinstance(block, Figure):
        return True  # it can wait, and the text after it goes on
    if block.wrap(width, room)[1] <= room:
        return True
    if room < LEAST_START and not isinstance(block, Paragraph):
        return False
    block.canv = canvas
    try:
        return len(block.split(width, room)) > 1
    finally:
        del block.canv


class Kept(KeepTogether):
    """Blocks that belong together, such as a heading and its first text.

    All but the last stay whole on one page. The last one may go on on the
    next page, if a part of it fits below the others.
    """

    def split(self, width, height):
        """Takes the free space. Gives the blocks, or a new page first."""
        blocks = self._content
        if len(blocks) < 2:  # such as a contents group with one line
            return super().split(width, height)
        used = spaces_and_heights(blocks[:-1], width)
        last = blocks[-1]
        used += max(blocks[-2].getSpaceAfter(), last.getSpaceBefore())
        room = height - used
        if room > 0 and can_start(last, width, room, self.canv):
            return list(blocks)
        # A box below a heading may end the page, and its text begins the
        # next one. A heading or a label may not.
        above = blocks[-2]
        if len(blocks) > 2 and getattr(above, "may_end_page", False):
            if spaces_and_heights(blocks[:-1], width) <= height:
                return list(blocks)
            # A high box may also begin here and go on on the next page.
            room = height - spaces_and_heights(blocks[:-2], width)
            room -= max(blocks[-3].getSpaceAfter(), above.getSpaceBefore())
            if room > 0 and can_start(above, width, room, self.canv):
                return list(blocks)
        return super().split(width, height)


class FlowingDocument(BaseDocTemplate):
    """A document in which figures may move to the top of the next page."""

    keepTogetherClass = Kept

    def __init__(self, *args, **kwargs):
        """Takes what reportlab gives. Starts without waiting figures."""
        super().__init__(*args, **kwargs)
        self.keepTogetherClass = Kept
        self.waiting: list[Figure] = []
        self.waiting_since = 0
        self.goes_on = None  # the rest of a block that began a page earlier

    def has_place(self, figure: Figure) -> bool:
        """Takes a figure. True if it fits in the rest of this page, or if
        nothing stands on the page yet."""
        frame = self.frame
        if frame._atTop:
            return True
        # The space below the block above is already taken off.
        room = frame._y - frame._y1p
        room -= max(figure.getSpaceBefore() - frame._prevASpace, 0)
        return figure.fits(frame._aW, room)

    def handle_flowable(self, flowables):
        """Takes the blocks that are left. Places the first one."""
        if flowables is self._hanging:
            super().handle_flowable(flowables)  # the steps of a page change
            return
        first = flowables[0]
        if self.waiting and first is not self.goes_on:
            if isinstance(first, FiguresHere) or (
                self.page > self.waiting_since
            ):
                figure = self.waiting[0]
                if isinstance(first, FiguresHere) or self.has_place(figure):
                    del self.waiting[0]
                    figure.forced = True
                    flowables.insert(0, figure)
                    first = figure
                else:
                    # Another one took the top of this page. The text goes on.
                    self.waiting_since = self.page
        if isinstance(first, Figure) and not first.forced:
            if self.waiting or not self.has_place(first):
                self.waiting.append(first)
                self.waiting_since = self.page
                del flowables[0]
                return
        if not self.frame._atTop:
            # A figure took the top of this page after the block was moved
            # here, so it may move once more.
            first.__dict__.pop("_postponed", None)
        following = flowables[1] if len(flowables) > 1 else None
        super().handle_flowable(flowables)
        self.goes_on = None
        if flowables and flowables[0] not in (first, following):
            self.goes_on = flowables[0]


def splits_anywhere(table: Table, rows: int) -> None:
    """Takes a table and its number of rows with the head. Lets it go on on
    the next page, but never with one row alone on either page."""
    table.splitByRow = 1
    if rows > 3:
        table.setStyle([
            ("NOSPLIT", (0, 0), (-1, 2)), ("NOSPLIT", (0, rows - 2), (-1, -1)),
        ])
