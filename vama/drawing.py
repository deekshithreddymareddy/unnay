"""Describes a drawing as a list of simple shapes.

A report builds its drawings here, once. The website then turns the shapes into
an SVG that can move (vama_web/scenes.py), and the PDF draws the same shapes on
paper (vama_web/exports/scene_art.py). A saved report keeps the shapes, so an
old report always looks as it did when it was made.

All sizes are in units. A drawing is 320 units wide, which is about the width of
a phone. Angles are in degrees, clockwise, and 0 is at the top.
"""

import math

WIDTH = 320
# On a phone this is about 12 pixels, the smallest size that is easy to read.
SMALLEST_TEXT = 13

# What a shape can look like. Both the website and the PDF know these names.
FILLS = (
    "ink", "field", "red", "marigold", "pale", "paper", "white", "night",
    "open",  # white with a dark edge
    "soft",  # a light line as edge, no filling
)
LINES = ("line-ink", "line-red", "line-marigold", "line-soft", "line-light",
         "line-dots")
WORDS = ("text", "muted", "light", "accent", "alert")

# How a shape may appear on the website. The PDF never moves.
MOVES = (
    "",
    "trace",  # a line draws itself
    "rise",  # a bar grows from its foot
    "stretch",  # a bar grows from its left end
    "pop",  # a point or planet appears and grows
    "fade",  # something appears slowly
    "swing",  # a needle turns to its value
)
MOST_STEPS = 12  # later shapes start later, in this many steps


def point_at(x: float, y: float, radius: float, angle: float) -> tuple:
    """Takes a centre, a distance and an angle. Gives the point there."""
    turned = math.radians(angle)
    return (
        round(x + radius * math.sin(turned), 2),
        round(y - radius * math.cos(turned), 2),
    )


class Scene:
    """Collects the shapes of one drawing, from back to front."""

    def __init__(self, height: float, width: float = WIDTH):
        """Takes the size of the drawing in units."""
        self.width = width
        self.height = height
        self.shapes: list[dict] = []

    def _add(self, shape: str, look: str, move: str, step: int, **values):
        """Checks the names and keeps the shape."""
        if look not in FILLS + LINES + WORDS + ("",):
            raise ValueError(f"Unknown look: {look}")
        if move not in MOVES:
            raise ValueError(f"Unknown move: {move}")
        entry = {"shape": shape, "look": look}
        if move:
            entry["move"] = move
            entry["step"] = min(max(step, 0), MOST_STEPS)
        for name, value in values.items():
            if isinstance(value, float):
                value = round(value, 2)
            entry[name] = value
        self.shapes.append(entry)

    def line(
        self, x1: float, y1: float, x2: float, y2: float,
        look: str = "line-ink", wide: float = 1.5, move: str = "",
        step: int = 0,
    ) -> None:
        """Adds a straight line between two points."""
        self._add("line", look, move, step, x1=x1, y1=y1, x2=x2, y2=y2,
                  wide=wide)

    def path(
        self, points: list[tuple], look: str = "line-ink", wide: float = 1.5,
        closed: bool = False, move: str = "", step: int = 0,
    ) -> None:
        """Adds a line through many points. A closed one can be filled."""
        flat = []
        for x, y in points:
            flat.append([round(x, 1), round(y, 1)])
        self._add("path", look, move, step, points=flat, wide=wide,
                  closed=closed)

    def circle(
        self, x: float, y: float, radius: float, look: str = "ink",
        wide: float = 1.5, move: str = "", step: int = 0,
    ) -> None:
        """Adds a circle. With the look of a line it is only a ring."""
        self._add("circle", look, move, step, x=x, y=y, radius=radius,
                  wide=wide)

    def box(
        self, x: float, y: float, width: float, height: float,
        look: str = "ink", corner: float = 0, move: str = "", step: int = 0,
    ) -> None:
        """Adds a rectangle. x and y are its top left corner."""
        self._add("box", look, move, step, x=x, y=y, width=max(width, 0.1),
                  height=max(height, 0.1), corner=corner)

    def ring(
        self, x: float, y: float, inner: float, outer: float, start: float,
        end: float, look: str = "ink", move: str = "", step: int = 0,
    ) -> None:
        """Adds a piece of a ring between two angles, such as a pie slice."""
        self._add("ring", look, move, step, x=x, y=y, inner=inner,
                  outer=outer, start=start, end=end)

    def words(
        self, x: float, y: float, words: str, size: float = SMALLEST_TEXT,
        look: str = "text", bold: bool = False, side: str = "middle",
        move: str = "", step: int = 0,
    ) -> None:
        """Adds one line of text. y is the line on which the letters stand.

        side says which part of the text is at x: "start", "middle" or "end".
        """
        if size < SMALLEST_TEXT:
            raise ValueError(f"Text is too small to read: {words}")
        self._add("words", look, move, step, x=x, y=y, words=words, size=size,
                  bold=bold, side=side)

    def planet(
        self, name: str, x: float, y: float, size: float, move: str = "pop",
        step: int = 0,
    ) -> None:
        """Adds the picture of a planet. x and y are its middle."""
        self._add("planet", "", move, step, name=name, x=x, y=y, size=size)

    def sign(
        self, number: int, x: float, y: float, size: float,
        look: str = "line-ink", move: str = "", step: int = 0,
    ) -> None:
        """Adds the line drawing of a sign. 0 is Aries. x and y: its middle."""
        self._add("sign", look, move, step, number=number, x=x, y=y, size=size)

    def land(self, x: float, y: float, width: float, height: float) -> None:
        """Adds the outline of all continents. The points are in land.json."""
        self._add("land", "field", "", 0, x=x, y=y, width=width, height=height)

    def finish(
        self, after: str, title: str, note: str, alt: str,
        legend: list[tuple[str, str]] | None = None,
    ) -> dict:
        """Gives the drawing as the report keeps it.

        after is the id of the section it stands in. note is the line below
        the title. alt says the same as the drawing, for people who cannot see
        it. legend is a list of (look, label), such as ("ink", "Your stronger
        months"): the website and the PDF draw it under the note, as small
        swatches with words, so the drawing itself needs no key. Without a
        legend the drawing has no "legend" field, as saved reports have none.
        """
        graphic = {
            "kind": "scene", "after": after, "title": title, "note": note,
            "alt": alt, "width": self.width, "height": self.height,
            "shapes": self.shapes,
        }
        if legend is not None:
            entries = []
            for look, label in legend:
                if look not in FILLS + LINES:
                    raise ValueError(f"Unknown legend look: {look}")
                entries.append({"look": look, "label": label})
            graphic["legend"] = entries
        return graphic
