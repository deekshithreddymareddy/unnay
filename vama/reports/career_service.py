"""Government service: a section of the Career Report, and the signs for the
free page /government-job (vama_web/government_job.py).

No old book speaks of an exam or an office of today. Brihat Parashara Hora
Shastra has a chapter on people who come close to a king (chapter 40), and
astrologers read it for the state. OLD holds three of its signs. NOW holds
four that astrologers of our time name most often. The texts keep the two
apart and promise nothing: seats, marks and age limits are not in a chart.

Each sign says how many charts in a hundred have it. That was counted in
16,000 random birth times in India from 1950 to 2007, and it says nothing
about who got a post. None of the signs adds points to the months.
"""

from ..chart import Chart
from ..chart_rules import (
    aspects_house, lord_of_house, name_at_start, planets_in_house,
    relation_words, sign_of_planet,
)
from ..karakas import find_atmakaraka
from ..planet_rules import count_houses, dignity
from ..spouse_timing import ordinal
from .base import section, start_with_the, with_the

FROM_THE_FIRST = (1, 4, 5, 7, 9, 10)  # the angles and the trines
OWN_PLACES = ("exalted", "moolatrikona", "own")
NUMBERS = ("none", "one", "two", "three", "four", "five", "six", "seven")

# Each sign: its name, and how many charts in 100 have it.
OLD = {
    "minister": (
        "The Amatyakaraka in an angle or a trine from the Atmakaraka", 48,
    ),
    "minister_strong": (
        "The Amatyakaraka exalted or in its own sign", 22,
    ),
    "friend": (
        "The lagna lord with the 5th lord in an angle or a trine", 6,
    ),
}
NOW = {
    "sun_tenth": ("The Sun tied to the 10th house or its lord", 44),
    "sun_strong": ("The Sun exalted or in its own sign", 17),
    "service": (
        "The lords of the 6th and the 10th house tied together", 32,
    ),
    "saturn": ("Saturn in the 10th house or aspecting it", 34),
}
SIGNS_IN_ALL = len(OLD) + len(NOW)
# Charts in 100 with at least so many of the seven signs.
AT_LEAST = {1: 91, 2: 65, 3: 33, 4: 11, 5: 2}

MEANS = {
    "minister": "The old book promises such a person the favour of the king.",
    "minister_strong": "The old book sees a minister of the king here.",
    "friend": "The old book calls such a person a friend of the king.",
    "sun_tenth": "The Sun stands for the state and for people in charge, and "
                 "the 10th house for your work.",
    "sun_strong": "A strong Sun is read as someone who can carry an office.",
    "service": "The 6th house is read for service and for competition, so it "
               "is the house of exams as well.",
    "saturn": "Saturn stands for long service, rules and steady duty.",
}

# The branch of the state that each planet may speak for: our own reading of
# its old family of work (FIELDS in career.py).
BRANCHES = {
    "Sun": "general administration and public offices",
    "Moon": "food, water and welfare departments",
    "Mars": "police, defence, fire services and technical posts",
    "Mercury": "accounts, audit, records and the post office",
    "Jupiter": "teaching, courts and public banks",
    "Venus": "culture, tourism and public broadcasting",
    "Saturn": "railways, public works and city services",
}

OLD_AND_NEW = (
    "Three of the seven signs come from an old book, Brihat Parashara Hora "
    "Shastra, which speaks of people close to a king. The other four are a "
    "modern practice. No old book knows an exam or an office of today."
)
WHAT_DECIDES = (
    "Seats, marks, age limits and your preparation decide about a post, and a "
    "birth chart shows none of them."
)


# From this age on, most public exams are closed, so the text speaks of other
# ways to work with the state.
PAST_EXAMS_AGE = 45
EXAM_DATES = (
    "Your plans, dated at the start of this book, help with the timing. The "
    "dates for a new job look at the 10th and the 6th house, so they suit an "
    "exam and an interview. The dates for study suit the months of "
    "preparation."
)
NO_EXAM = (
    "Most public exams have an upper age limit, so read the rules of a post "
    "first. Without an exam, this side of a chart can also show in advisory "
    "work, in contracts with public bodies or in a seat on a board or "
    "committee. The dates for a new job, at the start of this book, suit an "
    "application of this kind too."
)


def ministers(chart: Chart) -> tuple[str, str]:
    """Gives the Atmakaraka and the Amatyakaraka, the planets that have gone
    furthest and second furthest through their signs."""
    ranking = find_atmakaraka(chart).ranking
    return ranking[0].planet, ranking[1].planet


def is_strong(chart: Chart, planet: str) -> bool:
    """True for a planet that is exalted or in its own sign."""
    point = chart.planets[planet].point
    return dignity(
        planet, point.sign_index, point.longitude % 30
    ) in OWN_PLACES


def sun_words(chart: Chart) -> str:
    """Says how the Sun is tied to the 10th house, or gives ""."""
    lord = lord_of_house(chart, 10)
    if "Sun" in planets_in_house(chart, 10):
        return "The Sun sits in your 10th house"
    if lord == "Sun":
        return "The Sun rules your 10th house"
    words = relation_words(chart, "Sun", lord)
    if words:
        return f"The Sun and your 10th lord, {with_the(lord)}, {words}"
    if aspects_house(chart, "Sun", 10):
        return "The Sun aspects your 10th house"
    return ""


def service_words(chart: Chart) -> str:
    """Says how the lords of the 6th and the 10th house are tied, or gives
    ""."""
    sixth, tenth = lord_of_house(chart, 6), lord_of_house(chart, 10)
    if chart.planets[sixth].house == 10:
        return (
            f"{start_with_the(sixth)}, lord of your 6th house, sits in your "
            "10th house"
        )
    if chart.planets[tenth].house == 6:
        return (
            f"{start_with_the(tenth)}, lord of your 10th house, sits in your "
            "6th house"
        )
    words = relation_words(chart, sixth, tenth)
    if words:
        return (
            f"The lords of your 6th and 10th house, {with_the(sixth)} and "
            f"{with_the(tenth)}, {words}"
        )
    return ""


def friend_words(chart: Chart) -> str:
    """Says that the lagna lord and the 5th lord share an angle or a trine,
    or gives ""."""
    first, fifth = lord_of_house(chart, 1), lord_of_house(chart, 5)
    house = chart.planets[first].house
    if first == fifth or house not in FROM_THE_FIRST:
        return ""
    if sign_of_planet(chart, first) != sign_of_planet(chart, fifth):
        return ""
    return (
        f"Your lagna lord, {with_the(first)}, and your 5th lord, "
        f"{with_the(fifth)}, sit together in your {ordinal(house)} house"
    )


def minister_words(chart: Chart) -> str:
    """Says that the Amatyakaraka stands well from the Atmakaraka, or
    gives ""."""
    first, second = ministers(chart)
    place = count_houses(
        sign_of_planet(chart, first), sign_of_planet(chart, second)
    )
    if place not in FROM_THE_FIRST:
        return ""
    where = f"in the {ordinal(place)} sign from"
    if place == 1:
        where = "in the same sign as"
    return (
        f"Your Amatyakaraka, {with_the(second)}, stands {where} your "
        f"Atmakaraka, {with_the(first)}"
    )


def strong_words(chart: Chart, planet: str, name: str) -> str:
    """Says that a planet is exalted or in its own sign, or gives ""."""
    if not is_strong(chart, planet):
        return ""
    point = chart.planets[planet].point
    level = dignity(planet, point.sign_index, point.longitude % 30)
    place = "is exalted" if level == "exalted" else "is in its own sign"
    return f"{name} {place}"


def saturn_words(chart: Chart) -> str:
    """Says that Saturn sits in the 10th house or aspects it, or gives ""."""
    if "Saturn" in planets_in_house(chart, 10):
        return "Saturn sits in your 10th house"
    if aspects_house(chart, "Saturn", 10):
        return "Saturn aspects your 10th house"
    return ""


def service_facts(chart: Chart) -> dict:
    """Takes a chart. Gives the signs of government service in it, and all
    seven with "is it here" for the table."""
    second = ministers(chart)[1]
    words = {
        "minister": minister_words(chart),
        "minister_strong": strong_words(
            chart, second, f"Your Amatyakaraka, {with_the(second)},"
        ),
        "friend": friend_words(chart),
        "sun_tenth": sun_words(chart),
        "sun_strong": strong_words(chart, "Sun", name_at_start("Sun")),
        "service": service_words(chart),
        "saturn": saturn_words(chart),
    }
    found, rows = [], []
    for signs, kind in ((OLD, "Old book"), (NOW, "Modern")):
        for key, (name, common) in signs.items():
            here = words[key] != ""
            rows.append((name, kind, here, common))
            if here:
                found.append({
                    "key": key, "text": words[key], "means": MEANS[key],
                    "common": common,
                })
    return {"found": found, "rows": rows}


def common_text(count: int) -> str:
    """Takes how many of the seven signs are found. Says how usual that
    is."""
    if count == 0:
        return (
            f"Out of 100 charts, {100 - AT_LEAST[1]} have none of the seven. "
            "That closes no door, because a post is given for marks and not "
            "for planets."
        )
    most = min(count, max(AT_LEAST))
    if most == 1:
        return (
            f"Out of 100 charts, {AT_LEAST[1]} have at least one of the "
            "seven, so one sign alone says little."
        )
    if most == 2:
        return (
            f"Out of 100 charts, {AT_LEAST[2]} have two or more of the seven, "
            "so this is a common result."
        )
    return (
        f"Out of 100 charts, {AT_LEAST[most]} have {NUMBERS[most]} or more of "
        "the seven."
    )


def branch_text(planets: list[str], past_exams: bool = False) -> str:
    """Takes the planets that lead the fields of work, the first one first.
    Gives the branches of the state to look at."""
    first = planets[0]
    aim = "try for a public post"
    if past_exams:
        aim = "would like to work with the state"
    text = (
        f"If you {aim}, look at {BRANCHES[first]} first. "
        f"{start_with_the(first)} leads your fields of work and may speak "
        "for them."
    )
    if len(planets) > 1:
        text += (
            f" {start_with_the(planets[1])} adds {BRANCHES[planets[1]]}."
        )
    return f"{text} This link is our own reading."


def service_section(facts: dict, planets: list[str], dates: str,
                    past_exams: bool = False) -> dict:
    """Takes the facts of service_facts, the planets that lead the fields of
    work and the best window for a new job, or "". Gives the section.

    past_exams is True from PAST_EXAMS_AGE on.
    """
    found = facts["found"]
    count = NUMBERS[len(found)]
    paragraphs = [
        "Is a government job in the chart? We look for seven signs of it. "
        f"Yours has {count} of them.",
    ]
    for sign in found:
        paragraphs.append(f"{sign['text']}. {sign['means']}")
    paragraphs.extend([
        common_text(len(found)), OLD_AND_NEW,
        branch_text(planets, past_exams),
        NO_EXAM if past_exams else EXAM_DATES, WHAT_DECIDES,
    ])
    rows = []
    for name, kind, here, common in facts["rows"]:
        rows.append([
            name, kind, "Yes" if here else "No", f"{common} of 100",
        ])
    when = []
    aim = "an exam or an interview"
    helps = (
        "Apply for two kinds of post in the same season, and keep a second "
        "plan for the months in which you wait for a result."
    )
    if past_exams:
        aim = "an application to a public body"
        helps = (
            "Write down two public bodies that use outside advice in your "
            "field, and find out how they choose people."
        )
    if dates:
        when.append(f"Most support for {aim}: {dates}.")
    return section(
        "government", "Government service", paragraphs,
        ["Counted in 16,000 random birth times in India, 1950 to 2007"],
        rewrite=False,
        table={
            "head": ["Sign", "From", "In your chart", "Charts with it"],
            "rows": rows,
        },
        found=[
            f"Your chart has {count} of the seven signs of government "
            "service that we look for.",
        ],
        when=when,
        helps=[helps],
    )
