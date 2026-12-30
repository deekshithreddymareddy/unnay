"""Free question 3: do I have Manglik dosha?

Mars is counted from the lagna, the Moon and Venus. Then three commonly used
cancellations are checked. Traditions differ, and the page says so. No AI.
"""

from .chart import Chart
from .planet_rules import count_houses
from .spouse_timing import ASPECTS, ordinal

MANGLIK_HOUSES = (1, 2, 4, 7, 8, 12)
OWN_OR_EXALTED_SIGNS = {
    "Aries": "its own sign",
    "Scorpio": "its own sign",
    "Capricorn": "its sign of exaltation",
}
LEO_AQUARIUS_HOUSES = (1, 4, 7, 8, 12)

NOT_MANGLIK = "Not Manglik"
# The full text names the reference point: "Mild (from lagna only)".
MILD = "Mild"
MILD_CANCELLED = "Mild, cancelled"
PRESENT = "Present"
CANCELLED = "Present but cancelled"

LEVEL_MEANINGS = {
    NOT_MANGLIK: "Mars is not in a Manglik house from any of the three "
                 "reference points.",
    MILD: "Only one of the three reference points shows it, and none of the "
          "three cancellations we check applies. Many astrologers give this "
          "little weight.",
    MILD_CANCELLED: "Only one of the three reference points shows it, and a "
                    "commonly used cancellation applies, so many astrologers "
                    "would not count it.",
    PRESENT: "More than one reference point shows it, and none of the three "
             "cancellations we check applies. It is a common placement, and "
             "it is usually read as a wish for directness and independence in "
             "close relationships.",
    CANCELLED: "More than one reference point shows it, but a commonly used "
               "cancellation applies, so many astrologers would not count it.",
}

# How each reference point is written inside a sentence.
POINT_WORDS = {"Lagna": "lagna", "Moon": "Moon", "Venus": "Venus"}


def check_positions(chart: Chart) -> list[dict]:
    """Takes a chart. Gives one row each for the lagna, the Moon and Venus."""
    mars_sign = chart.planets["Mars"].point.sign_index
    points = (
        ("Lagna", chart.lagna.point),
        ("Moon", chart.planets["Moon"].point),
        ("Venus", chart.planets["Venus"].point),
    )
    rows = []
    for name, point in points:
        house = count_houses(point.sign_index, mars_sign)
        rows.append({
            "from": name,
            "from_sign": point.sign,
            "house": ordinal(house),
            "manglik": house in MANGLIK_HOUSES,
        })
    return rows


def own_sign_rule(chart: Chart) -> dict:
    """Checks the first cancellation: Mars in its own or exaltation sign."""
    sign = chart.planets["Mars"].point.sign
    applies = sign in OWN_OR_EXALTED_SIGNS
    reason = f"Mars is in {sign}"
    if applies:
        reason = f"{reason}, {OWN_OR_EXALTED_SIGNS[sign]}"
    return {
        "rule": "Mars in its own sign (Aries, Scorpio) or exalted (Capricorn)",
        "applies": applies,
        "reason": reason,
    }


def jupiter_rule(chart: Chart) -> dict:
    """Checks the second cancellation: Jupiter with Mars or aspecting it."""
    mars = chart.planets["Mars"].point
    jupiter = chart.planets["Jupiter"].point
    distance = count_houses(jupiter.sign_index, mars.sign_index)

    if distance == 1:
        applies = True
        reason = f"Jupiter is with Mars in {mars.sign}"
    elif distance in ASPECTS["Jupiter"]:
        applies = True
        reason = (
            f"Jupiter in {jupiter.sign} aspects Mars in {mars.sign}, the "
            f"{ordinal(distance)} sign from it"
        )
    else:
        applies = False
        reason = (
            f"Mars is in the {ordinal(distance)} sign from Jupiter, and "
            "Jupiter aspects the 5th, 7th and 9th"
        )
    return {
        "rule": "Jupiter aspects Mars or is with it",
        "applies": applies,
        "reason": reason,
    }


def leo_aquarius_rule(chart: Chart) -> dict:
    """Checks the third cancellation: Mars in Leo or Aquarius in some houses.

    The house is counted from the lagna.
    """
    mars = chart.planets["Mars"]
    right_sign = mars.point.sign in ("Leo", "Aquarius")
    right_house = mars.house in LEO_AQUARIUS_HOUSES
    return {
        "rule": "Mars in Leo or Aquarius, in the 1st, 4th, 7th, 8th or 12th "
                "house from the lagna",
        "applies": right_sign and right_house,
        "reason": f"Mars is in {mars.point.sign}, in your "
                  f"{ordinal(mars.house)} house",
    }


def manglik_level(yes_count: int, cancelled: bool) -> str:
    """Takes how many reference points say yes, and if a cancellation applies.

    Gives one of the five result levels.
    """
    if yes_count == 0:
        return NOT_MANGLIK
    if yes_count == 1:
        if cancelled:
            return MILD_CANCELLED
        return MILD
    if cancelled:
        return CANCELLED
    return PRESENT


def answer_manglik(chart: Chart) -> dict:
    """Takes a chart. Gives the level, the table and the cancellations."""
    rows = check_positions(chart)
    yes_points = []
    for row in rows:
        if row["manglik"]:
            yes_points.append(POINT_WORDS[row["from"]])
    yes_count = len(yes_points)

    cancellations = [
        own_sign_rule(chart), jupiter_rule(chart), leo_aquarius_rule(chart),
    ]
    cancelled = False
    for cancellation in cancellations:
        if cancellation["applies"]:
            cancelled = True

    level = manglik_level(yes_count, cancelled)
    result = level
    if level == MILD:
        result = f"Mild (from {yes_points[0]} only)"
    return {
        "level": level,
        "result": result,
        "meaning": LEVEL_MEANINGS[level],
        "mars_sign": chart.planets["Mars"].point.sign,
        "rows": rows,
        "yes_count": yes_count,
        "cancellations": cancellations,
    }
