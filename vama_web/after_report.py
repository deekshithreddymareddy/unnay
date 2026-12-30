# SPDX-License-Identifier: AGPL-3.0-or-later
"""The free checks that a reader of a finished report may want next.

A report answers one question and often leaves the reader with the next one:
after "when will I marry" comes "do we match", and after a match comes "on
which day". Each of these has a free check, so the order page names it. No
price stands here, and nothing is said about what the report has found.
"""

from .learn_next import Step
from .muhurat_pages import FIRST_CITY

MOST_STEPS = 2

MATCH = Step(
    "Is there a proposal? See the 36 gunas of the two charts, with the "
    "reason for each point.",
    "Free Guna Milan", "guna_milan",
)
COMPARE = Step(
    "More than one proposal? Put them side by side.",
    "Compare proposals", "compare_matches",
)
WEDDING = Step(
    "Looking for the day? See the good wedding dates of the year for your "
    "city, and check them against both birth stars.",
    "Wedding dates", "wedding_dates_start",
)
WHEN = Step(
    "Which age does the chart favour for marriage? The free check reads the "
    "7th house, your dasha, Jupiter and Saturn.",
    "When will I get married?", "marriage_age",
)
CAREER = Step(
    "What kind of work does the chart speak for? The free check reads the "
    "10th house, its lord and the planet behind your work.",
    "Which career suits me?", "which_career",
)
JOB_OR_BUSINESS = Step(
    "Thinking of something of your own? The free check shows which way the "
    "chart leans, with the reasons.",
    "Job or business?", "job_or_business",
)
ABROAD = Step(
    "Many families ask whether a chart speaks of a life in another country. "
    "The free check looks for five signs.",
    "Will I settle abroad?", "life_abroad",
)
SHOP_DATES = Step(
    "Starting something? See the good dates of the year to open a shop or "
    "an office in your city.",
    "Shop opening dates", "muhurat",
    {"name": "shop-opening", "city": FIRST_CITY},
)
HOME_DATES = Step(
    "Planning to buy or to move? See the good dates of the year for a home, "
    "a vehicle or property.",
    "Good dates (muhurat)", "muhurat_index",
)
YEAR_OF_SIGNS = Step(
    "How do Jupiter, Saturn, Rahu and Ketu move for each rashi this year?",
    "Yearly rashifal", "rashifal_start",
)
RULER_OF_YEAR = Step(
    "Which planet rules your year from birthday to birthday? The free "
    "varshphal shows it for this year and the next.",
    "Free varshphal", "varshphal",
)
PANCHANG = Step(
    "Which hours of a day are the good ones? The panchang has them for your "
    "city.",
    "Daily panchang", "panchang_start",
)
NAME_STAR = Step(
    "In many families a name begins with a sound of the birth star. See "
    "which rashi and star belong to a name.",
    "Rashi by name", "name_rashi",
)
SOMEONE_ELSE = Step(
    "Does somebody in your family want to see their chart too? It is free, "
    "without a sign-up.",
    "Make another kundli", "home", {"_anchor": "birth"},
)

AFTER = {
    "spouse": (MATCH, WEDDING),
    "milan": (WEDDING, COMPARE),
    "love": (WHEN, MATCH),
    "harmony": (HOME_DATES, SOMEONE_ELSE),
    "career": (JOB_OR_BUSINESS, ABROAD),
    "business": (SHOP_DATES, CAREER),
    "wealth": (JOB_OR_BUSINESS, HOME_DATES),
    "muhurta": (PANCHANG, SOMEONE_ELSE),
    "yogas": (CAREER, SOMEONE_ELSE),
    "places": (HOME_DATES, SOMEONE_ELSE),
    "karmic": (ABROAD, SOMEONE_ELSE),
    "numerology": (NAME_STAR, SOMEONE_ELSE),
    "year": (YEAR_OF_SIGNS, SOMEONE_ELSE),
}


def after_steps(report_ids: list[str]) -> tuple[Step, ...]:
    """Takes the reports of a finished order, such as ["spouse"]. Gives at
    most two free checks that fit them, those of the first report first.

    Whoever has the Kundli Matching Report needs no free match any more.
    """
    steps = []
    for report_id in report_ids:
        for step in AFTER[report_id]:
            is_known = step is MATCH and "milan" in report_ids
            if step not in steps and not is_known:
                steps.append(step)
    return tuple(steps[:MOST_STEPS])
