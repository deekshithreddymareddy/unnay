"""Half-years in words, for the free answers that say when something is
favourable without naming a month. The months are in the paid reports.
"""

from collections import Counter

from vama.planet_rules import join_words
from vama.reports.timing_words import NEXT_MONTHS, best_months_of_year
from vama.spouse_timing import Month


def half_year(month: Month) -> str:
    """Takes a month. Gives "first half of 2027" or "second half of 2027"."""
    name = "first" if month.month <= 6 else "second"
    return f"{name} half of {month.year}"


def halves_text(stronger: list[Month]) -> str:
    """Takes the stronger months of a side. Says how many of them lie in
    which half-year, without naming a month."""
    halves = {}
    for month in stronger:
        name = f"the {half_year(month)}"
        halves[name] = halves.get(name, 0) + 1
    if len(halves) == 1:
        name = next(iter(halves))
        if len(stronger) == 1:
            return f"It lies in {name}."
        return f"{'Both' if len(stronger) == 2 else 'All'} lie in {name}."
    parts = [f"{count} in {name}" for name, count in halves.items()]
    return f"You find {join_words(parts)}."


def nearest(line: list) -> dict:
    """Takes the months of a line. Gives how many of the next twelve have more
    support than the rest, in which half-year they lie, and the half-year with
    most of them, or all that share the first place."""
    found = [item.month for item in best_months_of_year(line[:NEXT_MONTHS])]
    if not found:
        return {
            "count": 0, "best": "",
            "text": "The next twelve months are alike for it, so any of them "
                    "is as good as the others.",
        }
    verb = "has" if len(found) == 1 else "have"
    halves = Counter(f"the {half_year(month)}" for month in found)
    most = max(halves.values())
    return {
        "count": len(found),
        "best": join_words(
            [name for name, count in halves.items() if count == most]
        ),
        "text": f"Of the next twelve months, {len(found)} {verb} more "
                f"support than the rest. {halves_text(found)}",
    }
