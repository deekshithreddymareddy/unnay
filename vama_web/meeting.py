"""The first answer on the kundli page: when and where somebody may meet
their spouse.

The reel of our advertisement asks "When will you meet your spouse?". Whoever
made a kundli after it found the answer two screens down, in a closed line.
Now it stands above the chart. All of it comes from the Love or Arranged
Marriage Report and from Marriage Timing, so the page, the free check
/when-will-i-find-love and the reports agree. The months are in the report.
"""

from datetime import datetime

from vama import Chart
from vama.reports.base import age_on
from vama.reports.topics.love import SETTINGS

from .half_years import nearest

# The answer stands first up to this age. Older people rarely ask it first,
# and "Ask your chart" still has it for them.
OLDEST_TO_ASK_FIRST = 45


def places_to_meet(facts: dict) -> list[dict]:
    """Takes the facts of the report. Gives the ways to meet that share the
    first place."""
    settings = facts["meeting"]["settings"]
    found = []
    for setting in settings:
        if setting["points"] == settings[0]["points"]:
            words = SETTINGS[setting["house"]]
            found.append({
                "title": words.title, "means": words.means,
                "helps": words.helps,
            })
    return found


def is_asked_first(chart: Chart, now: datetime) -> bool:
    """Takes the chart of an adult and the time. True if the answer stands
    above the chart."""
    today = now.astimezone(chart.local_time.tzinfo).date()
    return age_on(chart.local_time.date(), today) <= OLDEST_TO_ASK_FIRST


def meeting_answer(facts: dict, ages: str) -> dict:
    """Takes the facts of the Love or Arranged Marriage Report and the age
    at the most favourable time of Marriage Timing (found.spouse_ages). Gives
    what the page shows."""
    first, *others = [place["title"] for place in places_to_meet(facts)]
    return {
        "own": nearest(facts["paths"]["own"])["best"],
        "family": nearest(facts["paths"]["family"])["best"],
        "where": ", or ".join(
            [first, *(title[0].lower() + title[1:] for title in others)]
        ),
        "ages": ages,
    }
