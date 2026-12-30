"""The Upapada lagna, the image of the marriage, as a section of the Marriage
Timing Report and for the free page /upapada-lagna.

The rule is in vama/upapada.py. What is read from it here:

- a friendly planet with the Upapada, or a good sign: a good sign for marriage
  (Brihat Parashara Hora Shastra 30.3);
- the next sign, the 2nd from the Upapada: helped if a friendly planet sits in
  it or aspects it (30.7 and 30.15);
- the lord of the Upapada exalted: a partner from a well-regarded family
  (30.14).

That the Upapada shows how a marriage looks, and that its next sign shows what
keeps it going, are readings of teachers of our time, and the texts say so.
The same chapter has hard sentences about loss and about the body. No chart
can show such things, so nothing of them is here. The numbers of charts in a
hundred were counted in 16,000 random birth times in India from 1950 to 2007.

It adds no points to the months of the report.
"""

from ..chart import Chart
from ..chart_rules import LIFE_AREAS
from ..constants import RASHIS, SIGNS
from ..planet_rules import dignity, join_words
from ..spouse_timing import ordinal
from ..upapada import SignReading, find_upapada, read_sign
from .base import section, start_with_the, with_the

OWN_PLACES = ("exalted", "moolatrikona", "own")

# How a marriage may look from outside, by the sign of the Upapada, and a
# habit that suits it. Our own words after the nature of the sign. Never
# looks, income, religion or gender.
MARRIAGE_TONES = (
    ("lively and direct, with plans that start fast",
     "Let one of you start a plan and the other one finish it."),
    ("calm and comfortable, with a table at which people like to stay",
     "Keep one meal a week for the two of you, without a screen."),
    ("talkative and light, with many messages, jokes and visitors",
     "Tell each other one thing a day that nobody else has heard."),
    ("close to the family, with a door that is open to relatives",
     "Agree on which evenings are for the family and which are yours."),
    ("warm and proud, a couple that people notice at a gathering",
     "Praise each other in front of others, and settle a quarrel alone."),
    ("tidy and helpful, a couple that quietly gets things done",
     "Divide the small tasks, and leave the other one's way as it is."),
    ("polite and balanced, a couple that others like to invite",
     "Decide the large things together, even when it takes a day longer."),
    ("private and deep, with more going on than others can see",
     "Say what hurts while it is still small."),
    ("open and cheerful, with journeys, teachers and beliefs in it",
     "Plan one journey a year, however short it is."),
    ("serious and solid, with work and duties planned together",
     "Put free time into the calendar as firmly as work."),
    ("friendly and a little unusual, with a wide circle of friends",
     "Share your friends, and keep one evening without them."),
    ("gentle and dreamy, with music, faith or kindness at its centre",
     "Keep a small habit of your own, such as a walk after dinner."),
)

# Charts in 100, counted as the text at the top says.
SHARES = {"friend": 52, "next": 51, "lord": 24, "harsh": 36}

MODERN = (
    "That the Upapada shows how a marriage looks from outside, and that the "
    "sign after it shows what keeps it going, are readings of teachers of our "
    "time."
)
SIX_HOUSES = (
    "By this rule the Upapada can only fall in the 2nd, 3rd, 4th, 8th, 9th or "
    "10th house from the lagna."
)


def sign_name(sign: int) -> str:
    """Takes a sign, 0 to 11. Gives "Kanya (Virgo)"."""
    return f"{RASHIS[sign]} ({SIGNS[sign]})"


def count_text(facts: dict) -> str:
    """Says how the Upapada was counted in this chart."""
    lord = with_the(facts["twelfth_lord"])
    count = facts["count"]
    if count == 1:
        text = (
            f"Your 12th house is {sign_name(facts['twelfth'])}, and its lord, "
            f"{lord}, sits in it."
        )
    else:
        text = (
            f"Your 12th house is {sign_name(facts['twelfth'])}. Its lord, "
            f"{lord}, sits in {sign_name(facts['lord_sign'])}, the "
            f"{ordinal(count)} sign from there. The {ordinal(count)} sign from "
            f"{lord} is {sign_name(facts['first_end'])}."
        )
    if facts["moved"]:
        reason = "the 12th house itself"
        if count != 1 and facts["first_end"] != facts["twelfth"]:
            reason = "the 7th sign from the 12th house"
        text += (
            f" That is {reason}, where the rule allows no Upapada, so the "
            f"10th sign from there is taken: {sign_name(facts['sign'])}."
        )
    return text


def planets_text(reading: SignReading, place: str) -> str:
    """Takes the reading of a sign and its name in a sentence. Says which
    friendly planets sit in it or aspect it, or gives ""."""
    parts = []
    if reading.good_inside:
        names = [with_the(name) for name in reading.good_inside]
        verb = "sits" if len(names) == 1 else "sit"
        parts.append(f"{join_words(names)} {verb} in {place}")
    if reading.good_looks:
        names = [with_the(name) for name in reading.good_looks]
        verb = "aspects" if len(names) == 1 else "aspect"
        end = "it" if parts else place
        parts.append(f"{join_words(names)} {verb} {end}")
    text = " and ".join(parts)
    return text[:1].upper() + text[1:]


def friend_text(reading: SignReading) -> str:
    """Says if a friendly planet or a good sign supports the Upapada."""
    share = SHARES["friend"]
    words = planets_text(reading, "the sign of your Upapada")
    if words:
        return (
            f"{words}. The old book counts this as a good sign for marriage. "
            f"{share} of 100 charts have it."
        )
    if reading.good_sign:
        return (
            f"The sign belongs to {with_the(reading.lord)}, a friendly "
            "planet, which the old book counts as good for marriage. No "
            f"friendly planet adds to it, as in {100 - share} of 100 charts."
        )
    return (
        "No friendly planet sits in the sign of your Upapada or aspects it. "
        f"That is so in {100 - share} of 100 charts, and it only means that "
        "this voice says less."
    )


def next_text(reading: SignReading) -> str:
    """Says what the sign after the Upapada holds."""
    start = f"The sign after it is {sign_name(reading.sign)}."
    words = planets_text(reading, "that sign")
    if words:
        text = (
            f"{start} {words}, which the old book calls helpful. "
            f"{SHARES['next']} of 100 charts have such help."
        )
        if reading.harsh_inside:
            text += (
                f" {harsh_words(reading)} there too, so the help comes with "
                "work."
            )
        return text
    if reading.harsh_inside:
        return (
            f"{start} {harsh_words(reading)} there. We read it as a marriage "
            "that wants daily care, no more than that: "
            f"{SHARES['harsh']} of 100 charts have a harsh planet in this "
            "place."
        )
    return (
        f"{start} No planet sits in it, and no friendly planet aspects it. "
        "Then its lord speaks for it."
    )


def harsh_words(reading: SignReading) -> str:
    """Gives "Saturn and Ketu sit", without a full stop."""
    names = [with_the(name) for name in reading.harsh_inside]
    verb = "sits" if len(names) == 1 else "sit"
    text = join_words(names)
    return f"{text[0].upper()}{text[1:]} {verb}"


def lord_text(facts: dict) -> str:
    """Says how the lord of the Upapada stands."""
    lord = start_with_the(facts["lord"])
    house = facts["lord_house"]
    where = (
        f"{lord} rules your Upapada and sits in your {ordinal(house)} house, "
        f"the house of {LIFE_AREAS[house]}. Teachers of our time look there "
        "for the world your partner may come from."
    )
    if facts["lord_level"] == "exalted":
        return (
            f"{where} It is exalted, and for that the old book promises a "
            "partner from a well-regarded family."
        )
    if facts["lord_level"] in OWN_PLACES:
        return (
            f"{where} It is in its own sign, which makes it steady. "
            f"{SHARES['lord']} of 100 charts have this lord exalted or in "
            "its own sign."
        )
    return where


def two_lords_text(facts: dict) -> str:
    """Says that the Jaimini school knows a second lord here, or gives ""."""
    if not facts["two_lords"]:
        return ""
    other = "Ketu" if facts["twelfth_lord"] == "Mars" else "Rahu"
    return (
        f"Some schools give {SIGNS[facts['twelfth']]} a second lord, {other}. "
        "They may count to another sign."
    )


def upapada_facts(chart: Chart) -> dict:
    """Takes a chart. Gives its Upapada, how it was counted, and what stands
    in its sign and in the next one."""
    found = find_upapada(chart)
    own = read_sign(chart, found.sign)
    after = read_sign(chart, (found.sign + 1) % 12)
    lord = chart.planets[own.lord]
    tone, habit = MARRIAGE_TONES[found.sign]
    facts = {
        "sign": found.sign, "house": found.house, "twelfth": found.twelfth,
        "twelfth_lord": found.twelfth_lord, "lord_sign": found.lord_sign,
        "count": found.count, "first_end": found.first_end,
        "moved": found.moved, "two_lords": found.two_lords,
        "lord": own.lord, "lord_house": lord.house,
        "lord_level": dignity(
            own.lord, lord.point.sign_index, lord.point.longitude % 30
        ),
        "tone": tone, "habit": habit,
    }
    rows = []
    for name, reading in (("Upapada", own), ("The sign after it", after)):
        rows.append([
            name, sign_name(reading.sign), planet_list(reading.inside),
            planet_list(reading.looks),
        ])
    return {
        **facts, "rows": rows, "count_text": count_text(facts),
        "friend_text": friend_text(own), "next_text": next_text(after),
        "lord_text": lord_text(facts), "two_lords_text": two_lords_text(facts),
        "is_helped": own.is_helped, "next_is_helped": after.is_helped,
    }


def planet_list(names: tuple[str, ...]) -> str:
    """Takes planets. Gives "Mars, Jupiter", or "No planet"."""
    return ", ".join(names) if names else "No planet"


def upapada_section(facts: dict, dashas: list[dict]) -> dict:
    """Takes the facts of upapada_facts and the dasha rows of the report.
    Gives the section on the Upapada."""
    lord = facts["lord"]
    paragraphs = [
        "The 7th house describes the partner. The Upapada is read for the "
        "marriage itself: it is the image, the arudha, of the 12th house.",
        f"{facts['count_text']} {facts['two_lords_text']}".strip(),
        "From outside, your marriage may look "
        f"{facts['tone']}. These words are ours, after the nature of the "
        "sign.",
        facts["friend_text"], facts["next_text"], facts["lord_text"],
        f"{MODERN} It adds no points to your months.",
    ]
    when = []
    for row in dashas:
        if row["lords"][1] == lord:
            when.append(
                f"{start_with_the(lord)}, lord of your Upapada, runs its "
                f"antardasha: {row['dates']}."
            )
    return section(
        "upapada", f"Your Upapada: {SIGNS[facts['sign']]}", paragraphs,
        ["Rule: Brihat Parashara Hora Shastra 29.2-5 and 30.1-15",
         "Counted in 16,000 random birth times in India, 1950 to 2007"],
        rewrite=False,
        table={
            "head": ["Place", "Sign", "Planets in it", "Aspected by"],
            "rows": facts["rows"],
        },
        found=[
            f"Your Upapada is {sign_name(facts['sign'])}, your "
            f"{ordinal(facts['house'])} house.",
        ],
        when=when, helps=[facts["habit"]],
    )
