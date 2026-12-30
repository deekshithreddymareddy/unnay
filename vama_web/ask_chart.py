"""The questions of "Ask your chart" on the kundli page.

Each answer is free and comes from the person's own chart: a rule, what it
tends to mean, and a number that the paid report has worked out. The months
and the full weighing of both sides stay in the report. All facts are those
of the report's own calculate function, so the two never disagree.
"""

from vama import Chart
from vama.constants import SIGN_LORDS
from vama.meanings.lord_in_house import LORD_IN_HOUSE
from vama.meanings.planet_in_house import PLANET_IN_HOUSE
from vama.meanings.sentence_tags import split_sentences

from .learn import house_slug, lord_slug, ordinal

SENTENCES_SHOWN = 2  # of a text from the tables of meanings
# The questions that the number answers. It stands above the text there.
NUMBER_FIRST = ("marriage", "love", "business")
SIDES = (("love", "love"), ("work", "work"), ("money", "money"))


def first_part(text: str) -> str:
    """Takes a text of the tables. Gives its first sentences."""
    return " ".join(split_sentences(text)[:SENTENCES_SHOWN])


def lord_place(chart: Chart, house: int) -> tuple[str, int]:
    """Takes a house. Gives its lord and the house where the lord sits."""
    sign = (chart.lagna.point.sign_index + house - 1) % 12
    lord = SIGN_LORDS[sign]
    return lord, chart.planets[lord].house


def named(planet: str) -> str:
    """Takes a planet. Gives "The Moon", "The Sun" or its own name."""
    return f"The {planet}" if planet in ("Sun", "Moon") else planet


def lord_answer(chart: Chart, ruled: int) -> dict:
    """Takes a house. Gives the text, the reason and the page of the rule."""
    lord, house = lord_place(chart, ruled)
    return {
        "text": first_part(LORD_IN_HOUSE[ruled][house].means),
        "why": f"{named(lord)} rules your {ordinal(ruled)} house and sits in "
               f"the {ordinal(house)}.",
        "learn": lord_slug(ruled, house),
        "learn_text": f"{ordinal(ruled)} lord in the {ordinal(house)} house",
    }


def clearest(rows: list[dict]) -> dict | None:
    """Takes the rows of one side that have points. Gives the one with the
    most, or None. A planet of medium or weak condition is no clear sign."""
    clear = [
        row for row in rows
        if "medium" not in row["reason"] and "weak" not in row["reason"]
    ]
    return max(clear, key=lambda row: row["points"], default=None)


def two_sides(first: str, first_rows: list[dict], second: str,
              second_rows: list[dict]) -> str:
    """Takes both sides with their rows. Gives the clearest reason of each."""
    parts = []
    for side, rows in ((first, first_rows), (second, second_rows)):
        rows = [row for row in rows if row["points"] > 0]
        best = clearest(rows)
        if best:
            parts.append(f"The clearest sign for {side}: {best['reason']}.")
        elif rows:
            parts.append(f"The signs for {side} are small ones.")
        else:
            parts.append(f"No rule we check speaks for {side}.")
    return " ".join(parts)


def year_text(facts: dict, line: str) -> str:
    """Takes the facts of the Year Ahead and its line. Gives the stronger
    months of each side as a sentence, or the line if there are none."""
    counts = []
    total = 0
    for name, words in SIDES:
        months = facts["sides"][name]["months"]
        stronger = sum(row["band"] == "stronger" for row in months)
        counts.append(f"{stronger} for {words}")
        total += stronger
    if not total:
        return line
    return (
        "Of the next twelve months, this many are stronger than usual for "
        f"you: {counts[0]}, {counts[1]} and {counts[2]}."
    )


def answers(chart: Chart, facts: dict, lines: dict[str, str]) -> list[dict]:
    """Takes a chart, the facts of its reports and the lines of found.py.

    Gives the questions in the order of the page, each with its answer, its
    reason, the page of the rule (or "") and the report that goes further.
    NUMBER_FIRST says where the number is the answer itself.
    """
    rahu_house = chart.planets["Rahu"].house
    love, business = facts["love"], facts["business"]
    found = [
        {"id": "marriage", "question": "When does marriage come my way?",
         **lord_answer(chart, 7), "number": lines["spouse"],
         "report": "spouse", "more": "the months, from and to"},
        {"id": "love", "question": "Love or arranged marriage?",
         "text": two_sides("your own choice", love["love_rows"],
                           "family involvement", love["family_rows"]),
         "why": "", "learn": "", "learn_text": "", "number": lines["love"],
         "report": "love", "more": "which side leads, and by how much"},
        {"id": "work", "question": "What kind of work suits me?",
         **lord_answer(chart, 10), "number": lines["career"],
         "report": "career", "more": "five years in months"},
        {"id": "business", "question": "A job or my own business?",
         "text": two_sides("your own business", business["business_rows"],
                           "a job", business["job_rows"]),
         "why": "", "learn": "", "learn_text": "",
         "number": lines["business"], "report": "business",
         "more": "which side leads, and when that could change"},
        {"id": "money", "question": "How does money come to me?",
         **lord_answer(chart, 11), "number": lines["wealth"],
         "report": "wealth", "more": "your ways to earn, with dates"},
        {"id": "year", "question": "What does my next year look like?",
         "text": year_text(facts["year"], lines["year"]),
         "why": "A month counts as stronger when it scores high among your "
                "own months of the coming years.",
         "learn": "", "learn_text": "", "number": "", "report": "year",
         "more": "which months they are, and what to use them for"},
        {"id": "learning", "question": "What am I here to learn?",
         "text": first_part(PLANET_IN_HOUSE["Rahu"][rahu_house].means),
         "why": f"Rahu sits in your {ordinal(rahu_house)} house.",
         "learn": house_slug("Rahu", rahu_house),
         "learn_text": f"Rahu in the {ordinal(rahu_house)} house",
         "number": lines.get("karmic", ""), "report": "karmic",
         "more": "what comes easily, and what you are learning"},
    ]
    for item in found:
        item["number_first"] = item["id"] in NUMBER_FIRST
    return found
