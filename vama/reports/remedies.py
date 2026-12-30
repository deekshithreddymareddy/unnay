"""The chapter "Traditional remedies", the last one before the method.

Every paid report has it. It picks up to four planets from the facts of the
report and gives for each what tradition offers for free: the name of the
planet to say, a small gift of food, a temple and a kind act. The words and
their sources stand in vama/remedies.py.

Limits set by the owner of this site: no stones, no paid pujas, no promises
and no fasting. No AI changes this chapter.
"""

from ..chart import Chart
from ..chart_rules import lord_of_house
from ..planet_rules import join_words
from ..remedies import (
    ENOUGH, GANESHA, REMEDIES, SHADBALA_ADDS, TIMES, least_words, mantra_of,
)
from ..spouse_timing import NODES, ordinal
from .base import (
    book_area, card, chapter, section, start_with_the, with_the,
)

REMEDIES_CHAPTER = "Traditional remedies"
MOST_PLANETS = 3  # for one person
OWN_WORDS = ("remedy", "remedies", "mantras", "puja")
COUNT_WORDS = {1: "One", 2: "Two", 3: "Three", 4: "Four"}

QUESTION = "Your question"
TIME = "Your time now"
SHORT_TIME = "Your shorter period"
LEAST = "Least strength"

# One more act for the question of the report, as (title, text). The houses
# are the usual ones; the acts are our own.
TOPIC_ACTS = {
    "spouse": (
        "For marriage",
        "The 7th house stands for the other person. Once a week, do one job "
        "at home that somebody else usually does, without being asked.",
    ),
    "love": (
        "For love",
        "The 5th house stands for affection, play and children. Give an "
        "afternoon to a child in your family, and teach something you enjoy "
        "yourself.",
    ),
    "harmony": (
        "For the two of you",
        "The 7th house is about give and take. Each of you takes over one "
        "small job of the other for a week, and nobody keeps the score.",
    ),
    "milan": (
        "For both families",
        "The 2nd house stands for family and food. Both families cook one "
        "meal together and give a part of it away.",
    ),
    "career": (
        "For work",
        "The 10th house stands for work that others can see. Give one hour "
        "a month to someone who is just starting out: a form, a CV or a mock "
        "interview.",
    ),
    "business": (
        "For business",
        "The 11th house stands for gains and for the people behind them. "
        "Share a meal with those who work or deliver for you.",
    ),
    "wealth": (
        "For money and savings",
        "The 2nd house stands for savings and for food. In many homes the "
        "first portion of a meal is set aside for a person or a bird. It "
        "costs a handful.",
    ),
    "places": (
        "For a life far from home",
        "The 12th house stands for far places and for giving. Help one "
        "person who has just moved to your town, the way you would like to "
        "be met yourself.",
    ),
    "karmic": (
        "For Rahu and Ketu together",
        "Rahu reaches for more and Ketu lets go. Once a month, give away one "
        "thing that is still good and that you no longer use.",
    ),
    "yogas": (
        "For your gifts",
        "A yoga is a gift, and a gift grows when it is shared. Teach one "
        "person the thing that comes easily to you.",
    ),
    "numerology": (
        "For your numbers",
        "Pick one of the days of your birth number in a month and make it "
        "your day for a small gift. A fixed day is easy to remember.",
    ),
}


# --- Which planets ---------------------------------------------------------

def reason(planet: str, tag: str, text: str) -> dict:
    """One reason for a planet, with a short tag for the head of its card.
    "who" is set for reports about two people."""
    return {"planet": planet, "tag": tag, "text": text, "who": ""}


def question_reason(facts: dict) -> dict:
    """The lord of the main house of the report."""
    house = facts["topic"].main_house
    lord = next(
        row["lord"] for row in facts["houses"] if row["house"] == house
    )
    return reason(
        lord, QUESTION,
        f"{start_with_the(lord)} rules your {ordinal(house)} house of "
        f"{book_area(facts, house)}, the main house of this report.",
    )


def time_reasons(facts: dict) -> list[dict]:
    """The lords of the mahadasha and the antardasha that run now."""
    reasons = []
    for row, tag, name in zip(
        facts["running"], (TIME, SHORT_TIME), ("mahadasha", "antardasha")
    ):
        reasons.append(reason(
            row["lord"], tag,
            f"Your {name} of {with_the(row['lord'])} runs until "
            f"{row['end']}.",
        ))
    return reasons


def least_reason(
    facts: dict, listed: bool = True, strength_table: bool = True
) -> list[dict]:
    """The planet with the least of the Shadbala it needs, among the planets
    behind the topic of the report.

    The report shows Shadbala for all seven planets, and in one report of
    three another planet has less there. The text then names that planet, so
    the card and the table agree. In one report of twelve the strength table
    calls the planet of this card strong, and the text says why the two
    counts differ.

    listed says whether the report has the chapter "The planets behind your
    ...". Without it the text names the planets it chose from.
    strength_table says whether the report calls planets strong, medium or
    weak by the strength table. Without it the text leaves that table out.
    """
    names = [planet["name"] for planet in facts["planets"]]
    rows = [row for row in facts["shadbala"] if row["name"] in names]
    if not rows:
        return []
    least = min(rows, key=lambda row: row["percent"])
    lowest = min(facts["shadbala"], key=lambda row: row["percent"])
    name, percent = least["name"], least["percent"]
    outside = lowest["percent"] < percent
    if not outside:
        text = least_words(name, percent)
    else:
        group = f"the planets behind your {facts['topic'].name}"
        if not listed:
            chosen = join_words([with_the(row["name"]) for row in rows])
            group = (
                f"the planets that count most for your "
                f"{facts['topic'].name} ({chosen})"
            )
        text = (
            f"Of {group}, {with_the(name)} has the least strength: "
            f"{percent}% of what the classical count (Shadbala) asks for."
        )
        if percent >= 100:
            text += ENOUGH
    condition = facts["all_planets"][name]["condition"]
    if strength_table and percent < 100 and condition == "strong":
        text += (
            f" The strength table calls {with_the(name)} strong."
            f"{SHADBALA_ADDS}"
        )
    if outside:
        text += (
            f" Of all seven, {with_the(lowest['name'])} has the least, "
            f"{lowest['percent']}%, but it is not one of them."
        )
    return [reason(name, LEAST, text)]


def picks_for(
    facts: dict, first: list[dict] | None = None, listed: bool = True,
    strength_table: bool = True,
) -> list[dict]:
    """Takes the facts of a report. Gives up to three planets, each with all
    reasons that name it: {"planet", "tags", "texts"}.

    first are the reasons a report brings itself. Without them the lord of
    the main house opens the list. Then come the lord of the mahadasha and
    the planet with the least strength, and last the lord of the antardasha,
    if there is still room.
    """
    if first is None:
        first = [question_reason(facts)]
    times = time_reasons(facts)
    least = least_reason(facts, listed, strength_table)
    picks = join_reasons([*first, *times[:1], *least])
    if len(picks) < MOST_PLANETS:
        picks = join_reasons([*first, *times[:1], *least, *times[1:]])
    return picks[:MOST_PLANETS]


def join_reasons(reasons: list[dict]) -> list[dict]:
    """Puts the reasons for the same planet together, in their order."""
    picks: dict[str, dict] = {}
    for one in reasons:
        pick = picks.setdefault(
            one["planet"], {"planet": one["planet"], "tags": [], "texts": [],
                            "who": []},
        )
        if one["tag"] not in pick["tags"]:
            pick["tags"].append(one["tag"])
        if one["who"] and one["who"] not in pick["who"]:
            pick["who"].append(one["who"])
        pick["texts"].append(one["text"])
    return list(picks.values())


def person_reasons(
    chart: Chart, running: list[dict], who: str, whose: str
) -> list[dict]:
    """Two reasons for one of two people: the lord of the 7th house and the
    lord of the mahadasha. who is "you" or "your partner", whose "your" or
    "your partner's", and running comes from running_periods()."""
    lord = lord_of_house(chart, 7)
    start = whose[0].upper() + whose[1:]
    reasons = [reason(
        lord, "7th house",
        f"{start_with_the(lord)} rules {whose} 7th house, the house of "
        "marriage.",
    )]
    if running:
        row = running[0]
        reasons.append(reason(
            row["lord"], "Time now",
            f"{start} mahadasha of {with_the(row['lord'])} runs until "
            f"{row['end']}.",
        ))
    for one in reasons:
        one["who"] = who
    return reasons


# --- The text --------------------------------------------------------------

def planet_card(pick: dict) -> dict:
    """Takes one of the picks. Gives its card."""
    planet = pick["planet"]
    remedy = REMEDIES[planet]
    title = planet
    if pick["who"]:
        title = f"{planet}, for {join_words(pick['who'])}"
    made = card(
        title, [" ".join(pick["texts"])],
        tag=" and ".join(
            [pick["tags"][0], *[tag[0].lower() + tag[1:]
                                for tag in pick["tags"][1:]]]
        ),
        planet=planet,
        lists=[
            ("Say", [
                f"The line above, {TIMES}, {remedy.when}.",
                f"For a longer text: {remedy.hymn}.",
            ]),
            ("Give", [remedy.gift]),
            ("Visit", [remedy.temple]),
            ("Do", [remedy.act]),
        ],
    )
    made["mantra"] = mantra_of(planet)
    return made


def day_line(picks: list[dict]) -> str:
    """Says which weekday belongs to each planet of the list."""
    days = []
    for pick in picks:
        day = REMEDIES[pick["planet"]].day
        if day:
            days.append(f"{day} belongs to {with_the(pick['planet'])}")
    nodes = [pick["planet"] for pick in picks if pick["planet"] in NODES]
    text = f"{join_words(days)}." if days else ""
    if nodes:
        verb = "has" if len(nodes) == 1 else "have"
        text += (
            f" {join_words(nodes)} {verb} no weekday in the old books, so "
            "any day will do."
        )
    return text.strip()


def remedies_section(
    picks: list[dict], acts: list[dict], whose: str = "your chart"
) -> dict:
    """Takes the planets and the cards for the question of the report. Gives
    the section."""
    names = join_words([with_the(pick["planet"]) for pick in picks])
    cards = [planet_card(pick) for pick in picks]
    cards.extend(acts)
    cards.append(card(
        "The one that suits everybody",
        ["Phaladeepika closes its chapter on the moving planets with a "
         "remedy that needs no money and no faith: the planets are kind to "
         "people who do not hurt others, keep themselves in check and live "
         "by good rules."],
        look="good",
    ))
    word = "planet was" if len(picks) == 1 else "planets were"
    return section(
        "remedies", f"Simple remedies from {whose}",
        [
            "Old astrology books answer a difficult time with simple acts. "
            "Brihat Parashara Hora Shastra says that a planet which troubles "
            "a person can be honoured with its name, with food given away and "
            "with prayer. Phaladeepika adds good deeds. The cards below keep "
            "to that.",
            "This is tradition, and nobody can promise a result from it. "
            "The answer and the dates of this report are the same with it or "
            "without it. Nothing here is for sale, neither a stone nor a "
            "puja.",
            "The remedy chapter of Parashara names no stone to wear and no "
            "day without food. It does describe large fire offerings, and "
            "gifts such as a cow or gold. We keep to its small acts, which "
            "anybody can do at home.",
            "Take only what fits the home and the faith. Where mantras and "
            "temples are not part of daily life, leave those lines out. "
            "Giving and helping are open to everybody.",
        ],
        found=[
            f"{COUNT_WORDS[len(picks)]} {word} chosen from {whose}: {names}.",
        ],
        when=[day_line(picks)],
        helps=[
            "Begin with one line of one card. Keep it for a month before "
            "adding another.",
            "Give what is easy to spare, to somebody who will use it, and "
            "leave nothing in a river or lake.",
        ],
        facts=[
            "Which planet to honour: Brihat Parashara Hora Shastra 84.26-27 "
            "and Phaladeepika 26.49-50",
            "Food: Phaladeepika 2.28 and Parashara 84.23-24. The numbers 28 "
            "and 108: Parashara 84.21-22",
            "Temples and longer texts: Phaladeepika 2.15-16, Parashara 33 "
            "and 52 to 59. The kind acts are our own, after the people each "
            "planet stands for (Phaladeepika 2.1-7)",
        ],
        proof="Where this comes from",
        rewrite=False, cards=cards, own_words=OWN_WORDS,
    )


def remedies_chapter(
    report_id: str, facts: dict, first: list[dict] | None = None,
    acts: list[dict] | None = None, whose: str = "your chart",
    listed: bool = True, strength_table: bool = True,
) -> list[dict]:
    """Takes the id of a report about one person and the facts of
    book_facts.py. Gives the chapter.

    first are the reasons of the report itself (picks_for), and acts are the
    cards for its question, if it has more to say than TOPIC_ACTS. listed is
    False for a report without the chapter "The planets behind your ...",
    and strength_table for one that never names the strength table
    (least_reason).
    """
    return chapter(REMEDIES_CHAPTER, [remedies_section(
        picks_for(facts, first, listed, strength_table),
        acts or [topic_card(report_id)], whose,
    )])


def couple_chapter(report_id: str, reasons: list[dict]) -> list[dict]:
    """The same for a report about two people. reasons are the
    person_reasons() of both."""
    return chapter(REMEDIES_CHAPTER, [remedies_section(
        join_reasons(reasons), [topic_card(report_id)], "the two charts",
    )])


def topic_card(report_id: str) -> dict:
    """Gives the card for the question of a report."""
    title, text = TOPIC_ACTS[report_id]
    return card(title, [text], look="good")


def ganesha_card() -> dict:
    """The words that many families say before they begin something."""
    made = card(
        "Before you begin",
        ["Many families say the name of Ganesha first. Others ask the oldest "
         "person at home for a blessing. Both take a minute."],
        look="good",
    )
    made["mantra"] = dict(GANESHA)
    return made
