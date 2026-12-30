"""Ornaments of the PDF files: the arch of the cover, borders, a lotus and
the ribbon behind a heading.

They follow old Indian forms (the arch of a doorway, a row of petals, a lotus)
and are drawn here from lines and curves, so none of them is a picture made by
somebody else.
"""

import math
from functools import lru_cache

from PIL import Image
from reportlab.lib.utils import ImageReader

from .look import ART_FOLDER, CREAM, DEEP, MARIGOLD, SAFFRON, colour

# How far a lobe of the arch bulges out, as a share of its length.
LOBE = 0.42
LOBES = 6  # on each side of the arch


def _curve(start, first, second, end, share):
    """Takes the four points of a curve. Gives the point at share (0 to 1)."""
    rest = 1 - share
    return tuple(
        rest ** 3 * start[axis] + 3 * rest ** 2 * share * first[axis]
        + 3 * rest * share ** 2 * second[axis] + share ** 3 * end[axis]
        for axis in (0, 1)
    )


def _arch_points(left, right, spring, top):
    """Takes the sides of a doorway, the height where its arch begins and the
    height of its tip. Gives the points between the lobes, left to right."""
    middle = (left + right) / 2
    half = right - middle
    rise = top - spring
    start = (left, spring)
    ends = (
        start, (left + half * 0.02, spring + rise * 0.62),
        (middle - half * 0.42, spring + rise * 0.80), (middle, top),
    )
    points = [_curve(*ends, number / LOBES) for number in range(LOBES + 1)]
    others = [(2 * middle - x, y) for x, y in reversed(points[:-1])]
    return points + others


def arch_path(canvas, left, right, bottom, spring, top):
    """Gives the outline of a doorway with a pointed arch of lobes."""
    points = _arch_points(left, right, spring, top)
    path = canvas.beginPath()
    path.moveTo(left, bottom)
    path.lineTo(left, spring)
    for (x, y), (to_x, to_y) in zip(points, points[1:]):
        across = to_x - x
        up = to_y - y
        # Outwards is to the left of the way from left to right.
        out_x = -up * LOBE
        out_y = across * LOBE
        path.curveTo(
            x + across * 0.12 + out_x, y + up * 0.12 + out_y,
            to_x - across * 0.12 + out_x, to_y - up * 0.12 + out_y,
            to_x, to_y,
        )
    path.lineTo(right, bottom)
    path.close()
    return path


def petal(canvas, x, y, length, width, angle, fill, line=None, thick=0.8):
    """Draws a pointed petal that begins at a point and leans by an angle,
    in degrees, 90 = straight up."""
    canvas.saveState()
    canvas.translate(x, y)
    canvas.rotate(angle - 90)
    path = canvas.beginPath()
    path.moveTo(0, 0)
    path.curveTo(-width * 0.75, length * 0.32, -width * 0.42, length * 0.74,
                 0, length)
    path.curveTo(width * 0.42, length * 0.74, width * 0.75, length * 0.32,
                 0, 0)
    path.close()
    stroke = 0
    if line:
        canvas.setStrokeColor(colour(line))
        canvas.setLineWidth(thick)
        stroke = 1
    if fill:
        canvas.setFillColor(colour(fill))
    canvas.drawPath(path, fill=1 if fill else 0, stroke=stroke)
    canvas.restoreState()


def lotus(canvas, x, y, size, fill=SAFFRON, line=DEEP):
    """Draws a lotus of seven petals. x is its middle, y its foot."""
    thick = max(size * 0.022, 0.4)
    for lean, long, wide in ((68, 0.62, 0.27), (45, 0.80, 0.31),
                             (22, 0.94, 0.33)):
        for side in (-1, 1):
            petal(canvas, x, y, size * long, size * wide, 90 + side * lean,
                  fill, line, thick)
    petal(canvas, x, y, size, size * 0.36, 90, fill, line, thick)


def lotus_line(canvas, x, y, width, code, fill=SAFFRON, size=13):
    """Draws a thin line with a lotus in its middle. x is the middle."""
    canvas.setStrokeColor(colour(code))
    canvas.setFillColor(colour(code))
    canvas.setLineWidth(0.8)
    gap = size * 1.25
    for side in (-1, 1):
        canvas.line(x + side * gap, y, x + side * width / 2, y)
        canvas.circle(x + side * gap, y, size * 0.11, fill=1, stroke=0)
        canvas.circle(x + side * (gap + size * 0.4), y, size * 0.07, fill=1,
                      stroke=0)
    lotus(canvas, x, y - size * 0.4, size, fill, code)


def petal_row(canvas, left, right, base, unit, code, up=True):
    """Draws a row of small arches, each with a petal in it, along a line.

    unit is about how wide one arch is. up says on which side they stand.
    """
    count = max(round((right - left) / unit), 1)
    step = (right - left) / count
    way = 1 if up else -1
    canvas.saveState()
    canvas.setStrokeColor(colour(code))
    canvas.setFillColor(colour(code))
    canvas.setLineWidth(max(step * 0.05, 0.4))
    canvas.line(left, base, right, base)
    for number in range(count):
        x = left + (number + 0.5) * step
        path = canvas.beginPath()
        path.moveTo(x - step / 2, base)
        path.curveTo(x - step / 2, base + way * step * 0.42,
                     x - step * 0.2, base + way * step * 0.5,
                     x, base + way * step * 0.72)
        path.curveTo(x + step * 0.2, base + way * step * 0.5,
                     x + step / 2, base + way * step * 0.42,
                     x + step / 2, base)
        canvas.drawPath(path, fill=0, stroke=1)
        petal(canvas, x, base + way * step * 0.06, step * 0.42, step * 0.26,
              90 * way, code)
        if number < count - 1:
            canvas.circle(x + step / 2, base + way * step * 0.66,
                          step * 0.05, fill=1, stroke=0)
    canvas.restoreState()


def curl(canvas, x, y, size, turn, code):
    """Draws a small tendril with three leaves for a corner. turn is 0 for
    the lower left corner and goes round in steps of 90 degrees."""
    canvas.saveState()
    canvas.translate(x, y)
    canvas.rotate(turn)
    canvas.setStrokeColor(colour(code))
    canvas.setFillColor(colour(code))
    canvas.setLineWidth(max(size * 0.035, 0.5))
    canvas.setLineCap(1)
    for mirrored in (False, True):
        canvas.saveState()
        if mirrored:
            canvas.transform(0, 1, 1, 0, 0, 0)
        path = canvas.beginPath()
        path.moveTo(size * 0.08, size * 0.08)
        path.curveTo(size * 0.35, size * 0.02, size * 0.62, size * 0.05,
                     size * 0.78, size * 0.16)
        path.curveTo(size * 0.92, size * 0.27, size * 0.80, size * 0.42,
                     size * 0.68, size * 0.34)
        path.curveTo(size * 0.60, size * 0.28, size * 0.68, size * 0.20,
                     size * 0.74, size * 0.24)
        canvas.drawPath(path, fill=0, stroke=1)
        petal(canvas, size * 0.40, size * 0.06, size * 0.22, size * 0.11, 62,
              code)
        petal(canvas, size * 0.80, size * 0.17, size * 0.22, size * 0.09, 8,
              code)
        canvas.restoreState()
    petal(canvas, size * 0.10, size * 0.10, size * 0.42, size * 0.2, 45, code)
    canvas.circle(size * 0.44, size * 0.44, size * 0.035, fill=1, stroke=0)
    canvas.restoreState()


def curls(canvas, left, bottom, right, top, size, code, inset=0):
    """Draws a tendril in each corner of a box."""
    for x, y, turn in (
        (left + inset, bottom + inset, 0),
        (right - inset, bottom + inset, 90),
        (right - inset, top - inset, 180), (left + inset, top - inset, 270),
    ):
        curl(canvas, x, y, size, turn, code)


def flower(canvas, x, y, size, petals, fill, line=None, middle=CREAM):
    """Draws a round flower. size is its width."""
    for number in range(petals):
        petal(canvas, x, y, size / 2, size * 1.35 / petals,
              90 + number * 360 / petals, fill, line, size * 0.015)
    canvas.setFillColor(colour(middle))
    canvas.circle(x, y, size * 0.12, fill=1, stroke=0)


def halo(canvas, x, y, radius, code, count=24):
    """Draws a ring of small petals around a point, with a thin circle."""
    canvas.setStrokeColor(colour(code))
    canvas.setLineWidth(radius * 0.03)
    canvas.circle(x, y, radius, fill=0, stroke=1)
    for number in range(count):
        angle = 360 / count * number
        turn = math.radians(angle)
        petal(canvas, x + radius * 1.06 * math.cos(turn),
              y + radius * 1.06 * math.sin(turn), radius * 0.24,
              radius * 0.12, angle, code)


def ribbon(canvas, left, bottom, width, height, fill=SAFFRON, edge=DEEP):
    """Draws the band behind a heading. Its right end is a pointed arch that
    lies on its side, and its left end has a bar of the second colour."""
    tip = min(height * 0.55, 18)
    right = left + width
    path = canvas.beginPath()
    path.moveTo(left, bottom)
    path.lineTo(right - tip, bottom)
    path.curveTo(right - tip * 0.35, bottom + height * 0.06,
                 right - tip * 0.42, bottom + height * 0.40,
                 right, bottom + height / 2)
    path.curveTo(right - tip * 0.42, bottom + height * 0.60,
                 right - tip * 0.35, bottom + height * 0.94,
                 right - tip, bottom + height)
    path.lineTo(left, bottom + height)
    path.close()
    canvas.setFillColor(colour(fill))
    canvas.drawPath(path, fill=1, stroke=0)
    canvas.setFillColor(colour(edge))
    canvas.rect(left, bottom, 5, height, fill=1, stroke=0)


@lru_cache(maxsize=None)
def invocation(code: str) -> tuple[ImageReader, float]:
    """Takes a colour. Gives the line in honour of Ganesha that opens a
    traditional kundli, as a picture, and its width for a height of 1."""
    drawn = Image.open(ART_FOLDER / "ganesh-line.png").convert("RGBA")
    picture = Image.new("RGBA", drawn.size, code)
    picture.putalpha(drawn.getchannel("A"))
    return ImageReader(picture), drawn.width / drawn.height


@lru_cache(maxsize=None)
def mantra_picture(latin: str) -> tuple[ImageReader, float] | None:
    """Takes a mantra in English letters, such as "Om Budhaya Namah". Gives it
    in Devanagari as a maroon picture, and its width for a height of 1. None
    if there is no picture of it.
    """
    name = latin.lower().replace(" ", "-")
    file = ART_FOLDER / "mantras" / f"{name}.png"
    if not file.is_file():
        return None
    drawn = Image.open(file).convert("RGBA")
    picture = Image.new("RGBA", drawn.size, DEEP)
    picture.putalpha(drawn.getchannel("A"))
    return ImageReader(picture), drawn.width / drawn.height


def draw_invocation(canvas, x, y, height, code=MARIGOLD) -> None:
    """Draws that line. x is its middle and y its foot."""
    picture, wide = invocation(code)
    canvas.drawImage(
        picture, x - wide * height / 2, y, wide * height, height, mask="auto"
    )
