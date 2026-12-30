"""Text blocks that remember how their words fall into lines.

reportlab breaks a paragraph into lines each time somebody asks for its
height. A report asks about four times for each paragraph, and the whole file
is laid out at least twice (see make_file in pages.py), so the same work was
done ten times and more. The words, the style and the width decide the
lines, so the first answer is right for all of them.
"""

from collections.abc import Iterator
from contextlib import contextmanager

from reportlab.platypus import Paragraph

from .look import pdf_lock

# The lines of the file that is being made now: {(words, style, mark, width):
# (lines, height)}. None between two files. Only used inside pdf_lock.
_known: dict | None = None


@contextmanager
def remembered_lines() -> Iterator[None]:
    """Keeps the lines of all text blocks until the file is finished."""
    global _known
    with pdf_lock:
        before = _known
        _known = {} if before is None else before
        try:
            yield
        finally:
            _known = before


class TextBlock(Paragraph):
    """A paragraph that is broken into lines only once for each width."""

    def __init__(self, words, style=None, bulletText=None, frags=None,
                 **more):
        """Takes what reportlab's Paragraph takes. A part of a divided block
        comes with frags instead of words, and is not remembered."""
        super().__init__(words, style, bulletText, frags, **more)
        self._key = None
        if frags is None:
            self._key = (words, style, bulletText)
        self._wrapped = None  # the width of the lines it has now

    def wrap(self, width, height):
        """Takes the free space. Gives the size of the text."""
        if self._wrapped == width and hasattr(self, "blPara"):
            self.width, self.height = self._size
            return self._size
        key = None
        if _known is not None and self._key:
            key = (*self._key, width)
        if key and key in _known:
            self.blPara, self._wrapWidths, self._size = _known[key]
            self.width, self.height = self._size
        else:
            self._size = super().wrap(width, height)
            if key and hasattr(self, "blPara"):
                _known[key] = (self.blPara, self._wrapWidths, self._size)
        self._wrapped = width
        return self._size

    def draw(self):
        """Draws the text, but not in a layout that nobody will see."""
        if not getattr(self.canv, "is_trial", False):
            super().draw()
