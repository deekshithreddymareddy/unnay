"""Mangal dosha in the Marriage Timing Report: am I Manglik?

The three countings and the three exceptions are those of the free kundli
(vama/question_manglik.py), so both always give the same result. Here each
result is told in plain words, with how common it is and with one sentence
for a family that asks. It adds no points to any month.

The shares were counted in 16,000 random birth times in India from 1950 to
2007.
"""

from ..chart import Chart
from ..planet_rules import join_words
from ..question_manglik import (
    CANCELLED, MILD, MILD_CANCELLED, NOT_MANGLIK, PRESENT, answer_manglik,
)
from .base import section, sign_name

# Of 100 charts.
FROM_LAGNA = 50
FROM_ANY = 89
AFTER_EXCEPTIONS = 42

FROM_WORDS = {
    "Lagna": "from the lagna", "Moon": "from the Moon",
    "Venus": "from Venus",
}
SHORT_ANSWERS = {
    NOT_MANGLIK: "No. Mars stands in none of the six places, from whichever "
                 "point it is counted.",
    MILD: "A little: only one of the three countings says yes, and no common "
          "exception applies.",
    MILD_CANCELLED: "Hardly: only one of the three countings says yes, and a "
                    "common exception applies.",
    PRESENT: "Yes: more than one of the three countings says yes, and no "
             "common exception applies.",
    CANCELLED: "Yes by the plain count, but a common exception applies, so "
               "many would not count it.",
}
MEANINGS = {
    NOT_MANGLIK: "For this old question there is nothing to weigh in your "
                 "chart. Mars still gives you energy, as in every chart.",
    MILD: "A single counting is often given little weight. If it shows at "
          "all, it tends to show as a wish for plain words at home.",
    MILD_CANCELLED: "Most who read charts would put this aside. What may stay "
                    "is a liking for quick, direct answers.",
    PRESENT: "Calmly read, such a Mars is a wish for directness, movement "
             "and some independence inside a close bond. It says nothing "
             "about how a marriage will go.",
    CANCELLED: "Schools differ here: some look at the count, others at the "
               "exception. In daily life it may show as a wish "
               "for directness and some time of your own.",
}


def mars_facts(chart: Chart) -> dict:
    """Takes a chart. Gives the result of the free check."""
    return answer_manglik(chart)


def family_words(facts: dict) -> str:
    """Gives one sentence that a family can pass on."""
    yes, no = [], []
    for row in facts["rows"]:
        (yes if row["manglik"] else no).append(FROM_WORDS[row["from"]])
    if not yes:
        words = "no from the lagna, from the Moon and from Venus"
    elif not no:
        words = "yes from the lagna, from the Moon and from Venus"
    else:
        words = f"yes {join_words(yes)}, no {join_words(no)}"
    applies = [
        rule["reason"] for rule in facts["cancellations"] if rule["applies"]
    ]
    if yes and applies:
        reason = applies[0].replace("in your", "in the")
        words += f"; and as an exception, {reason}"
    return f"If a family asks, you can answer in one line: {words}."


def mars_section(facts: dict, times: list[str]) -> dict:
    """Takes the result and the dated lines of Mars. Gives the section."""
    rows = []
    for row in facts["rows"]:
        rows.append([
            f"{row['from']} ({sign_name(row['from_sign'])})",
            f"{row['house']} house", "Yes" if row["manglik"] else "No",
        ])
    exceptions = [
        f"{rule['rule']}: {'yes' if rule['applies'] else 'no'}. "
        f"{rule['reason']}."
        for rule in facts["cancellations"]
    ]
    return section(
        "mars", "Mangal dosha: are you Manglik?",
        [
            "Mangal is Mars. When it stands in the 1st, 2nd, 4th, 7th, 8th or "
            "12th house, custom calls the person Manglik. Some count from the "
            "lagna only, others from the Moon and from Venus as well. That is "
            "why two websites can give you two answers. Here you see all "
            "three.",
            MEANINGS[facts["level"]],
            f"Six of twelve houses count, so {FROM_LAGNA} of 100 charts have "
            f"it from the lagna alone, and {FROM_ANY} of 100 from at least "
            f"one of the three points. After the exceptions {AFTER_EXCEPTIONS} "
            "of 100 are left. It is an ordinary placement.",
            family_words(facts),
            "It adds no points to your months and moves no date. When two "
            "people are compared, both charts are looked at together.",
        ],
        table={
            "head": ["Counted from", "Your Mars", "Counts?"], "rows": rows,
        },
        rewrite=False, found=[SHORT_ANSWERS[facts["level"]]], when=times[:1],
        facts=exceptions, proof="The three common exceptions",
        helps=[
            "Put the three answers side by side when somebody names only one "
            "of them.",
        ],
        own_words=("dosha", "Manglik"),
    )
