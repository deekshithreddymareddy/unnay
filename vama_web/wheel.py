"""Positions for the zodiac wheel on the first page. Pure geometry."""

import math


def wheel_points(centre: float, radius: float) -> list[dict]:
    """Takes the middle of a square drawing and a radius.

    Gives 12 dicts with the sign number (0 = Aries) and where to draw it. Aries
    is at the top and the signs run anticlockwise.
    """
    points = []
    for step in range(12):
        angle = math.radians(90 + 30 * step)
        points.append({
            "sign": step,
            "x": round(centre + radius * math.cos(angle), 2),
            "y": round(centre - radius * math.sin(angle), 2),
        })
    return points
