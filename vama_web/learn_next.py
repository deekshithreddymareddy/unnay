# SPDX-License-Identifier: AGPL-3.0-or-later
"""The free checks that fit a learning page (learn.py).

Somebody who reads "Mars in the 7th house" often wants to know about Mangal
dosha, and somebody who reads about Mesha looks for the rashifal of the year.
Each function here takes what a page is about and gives the free checks that
answer the next question. A page without one still leads to the free kundli.

Only what our own checks look at is named here: the Mangal dosha check counts
houses 1, 2, 4, 7, 8 and 12, and the Sade Sati pages follow Saturn through the
signs.
"""

from dataclasses import dataclass, field
from datetime import date

from flask import url_for

from vama.constants import NAKSHATRAS, RASHIS, SIGNS
from vama.matching import place_of_pada
from vama.question_manglik import MANGLIK_HOUSES
from vama.reports.spouse_pace import HARD_HOUSES
from vama.spouse_timing import NODES

from .star_tools import first_year

MARRIAGE_HOUSE = 7
LOVE_HOUSE = 5
CAREER_HOUSE = 10
SERVICE_HOUSE = 6
FATHER_HOUSE = 9
FAMILY_HOUSES = (2, 9)  # the family and its elders
STUDY_HOUSES = (4, 5)
STUDY_PLANETS = ("Mercury", "Jupiter")
MONEY_HOUSES = (2, 11)
DISTANT_HOUSES = (9, 12)
SLOW_PLANETS = ("Saturn", "Rahu", "Ketu")  # in the 7th house
WITH_YEAR = ("rashifal", "muhurat")  # pages that exist for each year


@dataclass(frozen=True)
class Step:
    """One free check: why it fits the page, the words of its link, and the
    page it leads to."""
    text: str
    label: str
    endpoint: str
    values: dict = field(default_factory=dict)


MARRIAGE_STEP = Step(
    "The 7th house is the house of marriage. The free check reads it "
    "together with your dasha, Jupiter and Saturn.",
    "When will I get married?", "marriage_age",
)
SPOUSE_STEP = Step(
    "Venus is the planet of love. The free check shows which planet stands "
    "for the spouse in your own chart, and what it says.",
    "What will my spouse be like?", "future_spouse",
)
DELAY_STEP = Step(
    "Many read this place as a marriage that takes its time. The free check "
    "shows the signs that ask for patience and the ones that help.",
    "Why is my marriage delayed?", "marriage_delay",
)
CAREER_STEP = Step(
    "The 10th house is the house of career. The free check reads it together "
    "with the planet behind your kind of work.",
    "Which career suits me?", "which_career",
)
JOB_TIME_STEP = Step(
    "A new job often comes in a dasha of the lord of the 10th or the 6th "
    "house. The free check shows the half-year of your next one.",
    "When will I get a job?", "job_timing",
)
STATE_STEP = Step(
    "The Sun stands for the state and the 10th house for work. The free "
    "check looks for seven signs of a government job.",
    "Will I get a government job?", "government_job",
)
EXAM_STEP = Step(
    "The 4th and 5th houses are read for study and the 6th for competition. "
    "The free check shows the half-years they favour.",
    "When should I sit my exam?", "exam_timing",
)
LOVE_STEP = Step(
    "The 5th house is read for romance and the 7th for marriage, so "
    "astrologers look at both together.",
    "Love or arranged marriage?", "love_or_arranged",
)
FIND_LOVE_STEP = Step(
    "The 5th house is read for romance, and Venus for affection. The free "
    "check shows when your chart favours meeting someone.",
    "When will I find love?", "find_love",
)
PARENTS_STEP = Step(
    "When the lord of the 5th house meets the 2nd or the 9th, love and family "
    "are tied. The free check looks for four such signs.",
    "Will my parents agree to my love marriage?", "parents_agree",
)
MARS_STEP = Step(
    "Mars in this house counts as Mangal dosha, or Manglik. The free check "
    "counts from your lagna, Moon and Venus and looks for exceptions.",
    "Mangal dosha check", "mangal_dosha",
)
MONEY_STEP = Step(
    "The 2nd house is read for savings and the 11th for income. The free "
    "check shows how your chart tends to earn.",
    "How will I earn best?", "money_style",
)
ABROAD_STEP = Step(
    "The 9th house stands for long journeys and the 12th for distant places. "
    "The free check looks for five signs of a life abroad.",
    "Will I settle abroad?", "life_abroad",
)
NODES_STEP = Step(
    "Many people have heard of Kaal Sarp, all planets on one side of Rahu "
    "and Ketu. The free check looks for it and says what it is worth.",
    "Kaal Sarp check", "kaal_sarp",
)
PITRA_STEP = Step(
    "Some call this place Pitra dosh, but there is no agreed list. The free "
    "check shows six signs and how common each of them is.",
    "Pitra dosh check", "pitra_dosh",
)
DASHA_STEP = Step(
    "Which dasha runs for you, and until when? The free check reads the "
    "planet of your mahadasha in your own chart.",
    "Which mahadasha am I in?", "mahadasha",
)
SATURN_STEP = Step(
    "Saturn stays about two and a half years in each sign. See for which "
    "Moon signs that is Sade Sati, with the dates.",
    "Sade Sati dates", "sade_sati",
)
SOUTH_CHECK_STEP = Step(
    "Both checks on one page: how each is counted, and where to get both "
    "for your own two charts.",
    "Papasamyam and Dasa Sandhi", "papasamyam",
)
MATCHING_SAMPLE_STEP = Step(
    "Both checks are sections of the Kundli Matching Report, which also "
    "gives the day of every change of mahadasha. They add nothing to its "
    "36 points.",
    "Free sample of the paid Kundli Matching Report", "sample_report",
    {"report_id": "milan"},
)


def house_steps(houses: set[int]) -> list[Step]:
    """Takes the houses that a page is about. Gives the checks on work, money
    and life abroad that fit."""
    steps = []
    if CAREER_HOUSE in houses:
        steps.append(CAREER_STEP)
    if houses & set(MONEY_HOUSES):
        steps.append(MONEY_STEP)
    if houses & set(DISTANT_HOUSES):
        steps.append(ABROAD_STEP)
    return steps


def place_steps(planet: str, house: int) -> tuple[Step, ...]:
    """Takes a planet and its house, such as "Mars" and 7. Gives the checks
    that fit."""
    steps = []
    if planet == "Mars" and house in MANGLIK_HOUSES:
        steps.append(MARS_STEP)
    if house == MARRIAGE_HOUSE:
        if planet in SLOW_PLANETS:
            steps.append(DELAY_STEP)
        steps.append(MARRIAGE_STEP)
    if planet == "Venus":
        if house == LOVE_HOUSE:
            steps.append(FIND_LOVE_STEP)
        steps.append(SPOUSE_STEP)
    if planet in NODES:
        steps.append(NODES_STEP)
        if house == FATHER_HOUSE:
            steps.append(PITRA_STEP)
    if planet == "Sun" and house == CAREER_HOUSE:
        steps.append(STATE_STEP)
    if house == SERVICE_HOUSE or (
        planet in STUDY_PLANETS and house in STUDY_HOUSES
    ):
        steps.append(EXAM_STEP)
    return (*steps, *house_steps({house}))


def lord_steps(ruled: int, house: int) -> tuple[Step, ...]:
    """Takes the house a lord rules and the house where it sits. Gives the
    checks that fit."""
    pair = {ruled, house}
    steps = []
    if pair == {LOVE_HOUSE, MARRIAGE_HOUSE}:
        steps.append(LOVE_STEP)
    if ruled == LOVE_HOUSE and house in FAMILY_HOUSES:
        steps.append(PARENTS_STEP)
    if ruled == MARRIAGE_HOUSE and house in HARD_HOUSES:
        steps.append(DELAY_STEP)
    if MARRIAGE_HOUSE in pair:
        steps.append(MARRIAGE_STEP)
    if pair == {SERVICE_HOUSE, CAREER_HOUSE}:
        steps.append(STATE_STEP)
    if ruled == FATHER_HOUSE and house in HARD_HOUSES:
        steps.append(PITRA_STEP)
    if ruled in (SERVICE_HOUSE, CAREER_HOUSE):
        steps.append(JOB_TIME_STEP)
    if ruled in STUDY_HOUSES:
        steps.append(EXAM_STEP)
    return (*steps, *house_steps(pair))


def rashi_steps(sign: str) -> tuple[Step, ...]:
    """Takes a Moon sign, such as "Aries". Gives its rashifal and its Sade
    Sati dates."""
    rashi = RASHIS[SIGNS.index(sign)]
    return (
        Step(
            f"With the Moon in {sign}, your rashi is {rashi}. Its year is "
            "worked out from the exact dates of Jupiter, Saturn, Rahu and "
            "Ketu.",
            f"{rashi} rashifal", "rashifal", {"rashi": rashi.lower()},
        ),
        Step(
            f"How many of the 36 gunas {rashi} gets with each other rashi, "
            "star by star.",
            f"Rashi match for {rashi}", "rashi_pair",
            {"pair": f"{rashi.lower()}-{rashi.lower()}"},
        ),
        Step(
            f"The past and coming years of Saturn near the Moon of {rashi}.",
            f"Sade Sati dates for {rashi}", "sade_sati_sign",
            {"rashi": rashi.lower()},
        ),
    )


def sign_steps(planet: str, sign: str) -> tuple[Step, ...]:
    """Takes a planet and its sign, such as "Moon" and "Aries". Gives the
    checks that fit."""
    if planet == "Moon":
        return rashi_steps(sign)
    if planet == "Saturn":
        return (SATURN_STEP,)
    if planet in NODES:
        return (NODES_STEP,)
    return ()


def nadi_of(star: str) -> str:
    """Takes a nakshatra. Gives its nadi, such as "Antya"."""
    return place_of_pada(NAKSHATRAS.index(star), 1).nadi


def star_steps(star: str) -> tuple[Step, ...]:
    """Takes a nakshatra, such as "Rohini". Gives the checks that fit."""
    return (
        Step(
            f"Which birth stars get the most of the 36 gunas with {star}?",
            f"{star} and marriage", "star_partners",
            {"star": star.lower().replace(" ", "-")},
        ),
        Step(
            f"Is {star} the birth star of one of two people? The 36 gunas "
            "need only the two birth stars with their padas.",
            "Match two birth stars", "star_match",
        ),
        Step(
            f"{star} belongs to {nadi_of(star)} nadi. See whether another "
            "birth star has the same one.",
            "Nadi dosha check", "nadi_dosha",
        ),
        Step(
            "The panchang of any day says how it suits a birth star.",
            "Panchang of today", "panchang_start",
        ),
    )


def dasha_steps(planet: str) -> tuple[Step, ...]:
    """Takes the planet of a mahadasha. Gives the checks that fit."""
    steps = [DASHA_STEP]
    if planet == "Saturn":
        steps.append(SATURN_STEP)
    if planet in NODES:
        steps.append(NODES_STEP)
    return tuple(steps)


def south_steps() -> tuple[Step, ...]:
    """Gives the page about Papasamyam and Dasa Sandhi, and the sample of the
    report that holds both."""
    return (SOUTH_CHECK_STEP, MATCHING_SAMPLE_STEP)


def step_links(steps: tuple[Step, ...], today: date) -> list[dict]:
    """Takes the checks of a page and today. Gives {text, label, href} for
    each. Some pages have a year, and it is the one most visitors look for."""
    links = []
    for step in steps:
        values = dict(step.values)
        label = step.label
        if step.endpoint in WITH_YEAR:
            values["year"] = first_year(today)
            label = f"{label} {values['year']}"
        links.append({
            "text": step.text, "label": label,
            "href": url_for(step.endpoint, **values),
        })
    return links
