"""Work out where planets go in the two chart styles. Pure geometry."""

from dataclasses import dataclass
from functools import lru_cache

SIZE = 400  # both charts are drawn in a 400 x 400 box

# Text in both charts. A phone 360 pixels wide draws the chart 299 pixels wide,
# so 16.5 units are 12 pixels there.
FONT = 16.5
# A planet cell is a round picture with its name below.
LARGEST_PICTURE, SMALLEST_PICTURE = 40, 11
SMALLEST_FONT = 9  # only for seven or more planets in one house
EDGE = 3.0  # space kept clear along the lines
# Space between a name and the picture below it. Without it, four planets in a
# side house look like one pile.
ROW_SPACE = 3.0

Point = tuple[float, float]


@dataclass(frozen=True)
class Region:
    polygon: tuple[Point, ...]  # convex
    clip: tuple[float, float, float, float]  # left, top, right, bottom
    label: Point  # centre of the sign number


@dataclass(frozen=True)
class Cell:
    x: float  # centre
    y: float  # top
    width: float
    height: float
    picture: float  # width of the round picture at the top of the cell
    font: float


def _north() -> dict[int, Region]:
    full = (0, 0, 400, 400)

    def clip(left=None, top=None, right=None, bottom=None):
        given = (left, top, right, bottom)
        return tuple(f if g is None else g for g, f in zip(given, full))

    return {
        1: Region(((200, 0), (300, 100), (200, 200), (100, 100)),
                  clip(bottom=168), (200, 180)),
        2: Region(((0, 0), (200, 0), (100, 100)), clip(bottom=71), (100, 81)),
        3: Region(((0, 0), (100, 100), (0, 200)), clip(right=71), (82, 100)),
        4: Region(((100, 100), (200, 200), (100, 300), (0, 200)),
                  clip(right=168), (180, 200)),
        5: Region(((0, 200), (100, 300), (0, 400)), clip(right=71), (82, 300)),
        6: Region(((0, 400), (100, 300), (200, 400)), clip(top=329),
                  (100, 319)),
        7: Region(((200, 200), (300, 300), (200, 400), (100, 300)),
                  clip(top=232), (200, 220)),
        8: Region(((200, 400), (300, 300), (400, 400)), clip(top=329),
                  (300, 319)),
        9: Region(((400, 200), (400, 400), (300, 300)), clip(left=329),
                  (318, 300)),
        10: Region(((300, 100), (400, 200), (300, 300), (200, 200)),
                   clip(left=232), (220, 200)),
        11: Region(((400, 0), (400, 200), (300, 100)), clip(left=329),
                   (318, 100)),
        12: Region(((200, 0), (400, 0), (300, 100)), clip(bottom=71),
                   (300, 81)),
    }


# House number -> region. House 1 is always the top diamond.
NORTH = _north()

# Sign index (0 = Aries) -> column and row. Signs never move in this style.
SOUTH_GRID = (
    (1, 0), (2, 0), (3, 0), (3, 1), (3, 2), (3, 3),
    (2, 3), (1, 3), (0, 3), (0, 2), (0, 1), (0, 0),
)


def _south_region(column: int, row: int) -> Region:
    x, y = column * 100, row * 100
    return Region(
        ((x, y), (x + 100, y), (x + 100, y + 100), (x, y + 100)),
        (x, y + 21, x + 100, y + 100), (x + 5, y + 16),
    )


SOUTH = {sign: _south_region(*spot) for sign, spot in enumerate(SOUTH_GRID)}


def _span(polygon: tuple[Point, ...], y: float) -> tuple[float, float] | None:
    """Left and right edge of a convex polygon at height y."""
    crossings = []
    for (x1, y1), (x2, y2) in zip(polygon, polygon[1:] + polygon[:1]):
        if y1 == y2:
            if y == y1:
                crossings += [x1, x2]
        elif min(y1, y2) <= y <= max(y1, y2):
            crossings.append(x1 + (x2 - x1) * (y - y1) / (y2 - y1))
    return (min(crossings), max(crossings)) if crossings else None


def _row(region: Region, top: float, height: float):
    """The widest box from top to top + height that stays inside."""
    left, clip_top, right, clip_bottom = region.clip
    if top < clip_top or top + height > clip_bottom:
        return None
    upper = _span(region.polygon, top)
    lower = _span(region.polygon, top + height)
    if upper is None or lower is None:
        return None
    left = max(left, upper[0] + EDGE, lower[0] + EDGE)
    right = min(right, upper[1] - EDGE, lower[1] - EDGE)
    return (left, right) if right > left else None


def _try_size(
    region: Region, count: int, picture: float, font: float, space: float
) -> list[Cell] | None:
    """Takes a house, how many planets it holds, and the sizes to try. space
    is kept clear between two rows.

    Gives the cells, or None if they do not fit.
    """
    # Wide enough for "Me" with the R for retrograde, the widest name.
    size = max(picture + 3, font * 1.88)
    height = picture + font * 0.85
    step = height + space
    ys = [y for _, y in region.polygon]
    middle = sum(ys) / len(ys)
    for rows in range(1, count + 1):
        best = None
        top = min(ys) + EDGE
        whole = rows * step - space
        while top + whole <= max(ys) - EDGE:
            spans = [_row(region, top + i * step, height)
                     for i in range(rows)]
            if all(spans):
                room = [int((right - left) / size) for left, right in spans]
                if sum(room) >= count and all(room):
                    distance = abs(top + whole / 2 - middle)
                    if best is None or distance < best[0]:
                        best = (distance, top, spans, room)
            top += 1
        if best is None:
            continue
        _, top, spans, room = best
        used = [0] * rows
        for _ in range(count):
            # Fill the emptiest row first, for an even look.
            row = min(
                (i for i in range(rows) if used[i] < room[i]),
                key=lambda i: (used[i] / room[i], i),
            )
            used[row] += 1
        cells = []
        for i, (left, right) in enumerate(spans):
            start = (left + right) / 2 - used[i] * size / 2
            cells += [
                Cell(round(start + (j + 0.5) * size, 2),
                     round(top + i * step, 2),
                     size, height, picture, font)
                for j in range(used[i])
            ]
        return cells
    return None


@lru_cache(maxsize=None)  # only 24 houses with 0 to 9 planets each
def arrange(region: Region, count: int) -> list[Cell]:
    """Takes a house and how many planets it holds. Gives a cell for each.

    The pictures shrink first, then the space between the rows goes. The names
    only shrink if that is not enough.
    The answer is remembered, so it must not be changed.
    """
    if count == 0:
        return []
    for space in (ROW_SPACE, 0):
        for picture in range(LARGEST_PICTURE, SMALLEST_PICTURE - 1, -1):
            cells = _try_size(region, count, picture, FONT, space)
            if cells:
                return cells
    for font in range(int(FONT), SMALLEST_FONT - 1, -1):
        cells = _try_size(region, count, SMALLEST_PICTURE, font, 0)
        if cells:
            return cells
    raise ValueError(f"{count} planets do not fit")


# Where the sign of each house is drawn on the border around the North Indian
# chart: next to that house, starting with house 1 at the top.
BORDER_MIDDLE = 20  # half the width of the border
BORDER_POINTS = (
    (200, -BORDER_MIDDLE), (100, -BORDER_MIDDLE), (-BORDER_MIDDLE, 100),
    (-BORDER_MIDDLE, 200), (-BORDER_MIDDLE, 300), (100, SIZE + BORDER_MIDDLE),
    (200, SIZE + BORDER_MIDDLE), (300, SIZE + BORDER_MIDDLE),
    (SIZE + BORDER_MIDDLE, 300), (SIZE + BORDER_MIDDLE, 200),
    (SIZE + BORDER_MIDDLE, 100), (300, -BORDER_MIDDLE),
)


def border_signs(lagna_sign: int) -> list[dict]:
    """Takes the lagna sign, 0 = Aries. Gives the sign beside each house."""
    signs = []
    for step, (x, y) in enumerate(BORDER_POINTS):
        signs.append({"sign": (lagna_sign + step) % 12, "x": x, "y": y})
    return signs
