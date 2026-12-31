"""Two shared parts that every report builds from the person's own facts.

company_lines      what other planets add to a planet of the topic
house_company      what aspects and the strength of its lord add to a house
plan_section       the twelve months in four steps
questions_chapter  the questions people ask, answered from the chart

The words that belong to one report stand in topics/questions.py, and the
meanings of the links between planets in vama/meanings/company.py. No AI
changes these parts. Every function takes the facts of book_facts.py.
"""

from ..meanings.company import (
    COMBUST, LORD_STRENGTH, ON_HOUSE, ON_PLANET, PAIRS, RETROGRADE, pair,
)
from ..planet_rules import join_words
from ..spouse_timing import NODES, ordinal
from .base import (
    book_area, card, chapter, section, sign_name, start_with_the, with_the,
)
from .support import answer_sure
from .timing_words import (
    band_of, bands, months_text, place_of, runs_of, window_roles,
)

QUESTIONS_CHAPTER = "Questions people ask"
BAND_LOOKS = {"stronger": "good", "ordinary": "steady", "quieter": "careful"}
MOST_LINKS = 3  # aspects told in one section, so that it stays readable
QUARTER = 3  # months in one step of the plan
# Jupiter comes first, because its look counts as the kindest one, then the
# slow planets, whose looks are felt longest.
LOOK_ORDER = (
    "Jupiter", "Saturn", "Mars", "Venus", "Mercury", "Moon", "Sun", "Rahu",
    "Ketu",
)


def start(words: str) -> str:
    """Takes words. Gives them with a capital first letter."""
    return words[0].upper() + words[1:]


def role_words(facts: dict, planet: str) -> str:
    """Takes a planet. Gives what it does for the topic, for running text: a
    list after a colon goes into brackets.
    """
    words = facts["topic"].roles[planet].short
    if ": " in words:
        first, rest = words.split(": ", 1)
        return f"{first} ({rest})"
    return words


def turn_of(words: tuple[str, ...], number: int) -> str:
    """Takes three wordings and a number. Gives one of them in turn."""
    return words[number % len(words)]


# --- Planets and houses ----------------------------------------------------

def company_lines(facts: dict, planet: dict) -> list[str]:
    """Takes a planet of the topic. Gives up to three paragraphs: how it
    moved at birth, who shares its sign, and who aspects it.

    A pair is explained once, under the planet that comes first in the book.
    """
    name = planet["name"]
    texts = []
    if planet["retrograde"] and name in RETROGRADE:
        texts.append(RETROGRADE[name])
    if planet["combust"] and name in COMBUST:
        texts.append(COMBUST[name])

    order = [row["name"] for row in facts["planets"]]
    earlier = order[:order.index(name)]
    shared = []
    told = []
    for other in planet["companions"]:
        if other in earlier:
            told.append(with_the(other))
        elif len(shared) < 2:
            shared.append(
                f"{start(with_the(other))} shares the sign of {with_the(name)}. "
                f"{PAIRS[pair(name, other)]}"
            )
    if shared:
        texts.append(" ".join(shared))
    if told:
        word = "that pair is" if len(told) == 1 else "those pairs are"
        texts.append(
            f"{start_with_the(name)} shares its sign with {join_words(told)}; "
            f"{word} described above."
        )

    looks = []
    lookers = [one for one in LOOK_ORDER if one in planet["aspected_by"]]
    for other in lookers[:MOST_LINKS]:
        house = facts["all_planets"][other]["house"]
        looks.append(
            f"{with_the(other)} from your {ordinal(house)} house, "
            f"{turn_of(ON_PLANET[other], order.index(name))}"
        )
    if looks:
        texts.append(
            f"{start_with_the(name)} is also seen (aspected) by "
            f"{'; by '.join(looks)}."
        )
    return texts


def lord_time(facts: dict, house: dict) -> str:
    """Takes a house. Says when its lord next runs an antardasha in the
    months of the report, or "".
    """
    for row in facts["antardashas"]:
        if row["lord"] != house["lord"]:
            continue
        name = f"your {ordinal(house['house'])} house"
        if row["runs_now"]:
            return (
                f"Its lord runs an antardasha now, until {row['end']}, so "
                f"{name} is awake already."
            )
        return (
            f"Matters of {name} may come forward from {row['start']} to "
            f"{row['end']}, when its lord runs an antardasha."
        )
    return ""


def house_company(facts: dict, house: dict) -> list[str]:
    """Takes a house of the topic. Gives a paragraph on its lord's strength
    and time, and one on the planets that aspect it.
    """
    numbers = list(facts["topic"].houses)
    turn = numbers.index(house["house"])
    lord = house["lord"]
    level = facts["all_planets"][lord]["condition"]
    text = (
        f"The lord, {with_the(lord)}, "
        f"{turn_of(LORD_STRENGTH[level], turn)}."
    )
    time = lord_time(facts, house)
    if time:
        text = f"{text} {time}"
    texts = [text]
    looks = []
    lookers = [one for one in LOOK_ORDER if one in house["aspecting"]]
    for other in lookers[:MOST_LINKS]:
        looks.append(
            f"The look (aspect) of {with_the(other)} on your "
            f"{ordinal(house['house'])} house "
            f"{turn_of(ON_HOUSE[other], turn)}."
        )
    if looks:
        texts.append(" ".join(looks))
    return texts


# --- The plan for twelve months --------------------------------------------

def dasha_lines(facts: dict, rows: list[dict]) -> list[str]:
    """Takes three months of the year. Says which antardasha the year begins
    with, and which ones begin in these months. A period that only goes on
    is not named again.
    """
    year = facts["year"]
    texts = []
    for row in rows:
        if not row["lords"]:
            continue
        lord = row["lords"][1]
        place = year.index(row)
        if place == 0:
            texts.append(
                f"The year opens in your antardasha of {with_the(lord)}: "
                f"{role_words(facts, lord)}."
            )
        elif year[place - 1]["lords"] != row["lords"]:
            texts.append(
                f"From {row['month']} your antardasha of {with_the(lord)} "
                f"sets the tone: {role_words(facts, lord)}."
            )
    return texts


def quarters(facts: dict) -> list[list[dict]]:
    """Gives the twelve months of the year in four parts of three."""
    rows = facts["year"]
    return [
        rows[first:first + QUARTER] for first in range(0, len(rows), QUARTER)
    ]


def quarter_band(facts: dict, rows: list[dict]) -> str:
    """Takes three months of the year. Gives "stronger", "ordinary" or
    "quieter" for their average support."""
    average = sum(row["score"] for row in rows) / len(rows)
    return band_of(facts["timing"], average)


def plan_card(facts: dict, rows: list[dict], used: dict) -> dict:
    """Takes three months of the year. Gives their card.

    used counts the steps taken from each band, so that no step comes twice.
    A report with a plan of its own for these months (facts["plan_steps"],
    see book_facts) gives the step, and may add lines above it.
    """
    topic = facts["topic"]
    band = quarter_band(facts, rows)
    most = max(row["score"] for row in rows)
    best = [row["month"] for row in rows if row["score"] == most]
    if len(best) == len(rows):
        text = f"{months_text(best)} share one level of support."
    else:
        verb = "has" if len(best) == 1 else "have"
        text = f"{months_text(best)} {verb} the most support of the three."
    themes = []
    for row in rows:
        themes.append(
            f"{book_area(facts, row['house'])} ({ordinal(row['house'])})"
        )
    texts = [text, "The Sun passes through three of your houses: "
             f"{join_words(themes)}."]
    texts += dasha_lines(facts, rows)
    own = facts.get("plan_steps", {}).get(rows[0]["month"])
    if own is None:
        step = topic.talk.steps[band][used[band]]
        used[band] += 1
    else:
        texts += own["texts"]
        step = own["step"]
    return card(
        months_text([row["month"] for row in rows]), texts,
        tag=topic.names.bands[band], look=BAND_LOOKS[band],
        lists=[("Your step", [step])],
    )


def plan_section(facts: dict) -> dict | None:
    """Puts the twelve months into four steps, one for three months each.

    None for a report that has quarters of its own (the Year Ahead).
    """
    topic = facts["topic"]
    if topic.talk is None or not topic.talk.steps:
        return None
    used = {"stronger": 0, "ordinary": 0, "quieter": 0}
    cards = [plan_card(facts, rows, used) for rows in quarters(facts)]
    fits = "fits their support"
    if facts.get("plan_steps"):
        fits = "goes by the dates of this report"
    paragraphs = [
        f"Here are the twelve months for your {topic.name} at a glance: "
        f"three months at a time, with one step that {fits}. "
        "The single months follow.",
    ]
    if facts.get("plan_note"):
        paragraphs.append(facts["plan_note"])
    return section(
        "year-plan", "Your plan in four steps", paragraphs,
        rewrite=False, cards=cards,
    )


# --- The questions ---------------------------------------------------------

def single_month(timing, all_bands: list[str], here: int, end: int):
    """Gives the first stronger month after this one and before the place
    end, or None. Such a month stands by itself, because a run has two
    months or more (runs_of).

    The month cards call a single month stronger too. "The next stronger
    time is July 2029" then read as if the card of July 2027 were wrong.
    """
    for place in range(here + 1, end):
        if all_bands[place] == "stronger":
            return timing.months[place].month
    return None


def answer_begin(facts: dict) -> str:
    """Says how this month stands, and when the next stronger months are."""
    timing = facts["timing"]
    words = facts["topic"].names.bands
    all_bands = bands(timing)
    here = max(place_of(timing, facts["today"]), 0)
    month = timing.months[here].month
    band = all_bands[here]
    strong = words["stronger"]
    for first, last in runs_of(all_bands, "stronger"):
        if last < here:
            continue
        span = months_text(
            [row.month for row in timing.months[max(first, here):last + 1]]
        )
        if first <= here:
            return (
                f"{month} counts as {strong}, and this run covers {span}."
            )
        single = single_month(timing, all_bands, here, first)
        if single is None:
            return (
                f"{month} counts as {words[band]}. The next {strong} time "
                f"is {span}."
            )
        return (
            f"{month} counts as {words[band]}. {single} is your next "
            f"{strong} month, by itself. The next run of them is {span}."
        )
    start = f"{month} counts as {words[band]}."
    single = single_month(timing, all_bands, here, len(all_bands))
    if single is not None:
        start += f" {single} is your next {strong} month, by itself."
    return (
        f"{start} No longer run of {strong} months follows in this report, "
        "so small steps count as much as dates."
    )


def points_of(facts: dict) -> list[dict]:
    """Gives the planets of the topic that have a strength of their own, with
    their points, the strongest first.
    """
    points = {row["name"]: row for row in facts["scores"]}
    rows = []
    for planet in facts["planets"]:
        if planet["name"] not in NODES:
            rows.append({**points[planet["name"]], "facts": planet})
    rows.sort(key=lambda row: -row["total"])
    return rows


def where_text(facts: dict, planet: dict) -> str:
    """Takes a planet. Gives "in your 4th house of home and property"."""
    house = planet["house"]
    return f"in your {ordinal(house)} house of {book_area(facts, house)}"


def equal_names(rows: list[dict], row: dict) -> str:
    """Gives the other planets with as many points as the one in row."""
    return join_words([
        with_the(other["name"]) for other in rows
        if other["total"] == row["total"] and other["name"] != row["name"]
    ])


def answer_lean(facts: dict) -> str:
    """Names the strongest planet of the topic and what it tends to bring.
    Of planets with equal points, all are named and the first is told of.
    """
    rows = points_of(facts)
    row = rows[0]
    name = row["name"]
    others = equal_names(rows, row)
    found = (
        f"{start_with_the(name)} has the most strength points among the "
        "planets of this topic. You find it"
    )
    if others:
        found = (
            f"{start_with_the(name)} has the most strength points among the "
            f"planets of this topic, as many as {others}. You find "
            f"{with_the(name)}"
        )
    return (
        f"{found} {where_text(facts, row['facts'])}, "
        f"and here it speaks for {role_words(facts, name)}."
    )


def answer_care(facts: dict) -> str:
    """Names the weakest planet of the topic, or the house with the fewest
    points when only one planet has points.
    """
    rows = points_of(facts)
    if len(rows) > 1 and rows[-1]["total"] < rows[0]["total"]:
        row = rows[-1]
        name = row["name"]
        others = equal_names(rows, row)
        found = f"{start_with_the(name)} has the fewest strength points here. It"
        if others:
            found = (
                f"{start_with_the(name)} has the fewest strength points here, "
                f"as many as {others}. {start_with_the(name)}"
            )
        return (
            f"{found} stands {where_text(facts, row['facts'])}, so "
            f"{role_words(facts, name)} may ask for more time or "
            "more help."
        )
    low = min(facts["houses"], key=lambda house: house["points"])
    # True as well when a second house has as few.
    return (
        "No house in this report has fewer points than your "
        f"{ordinal(low['house'])} house of {book_area(facts, low['house'])} "
        f"({low['points']}), so it may ask for more time."
    )


def answer_help(facts: dict) -> str:
    """Names the house of Jupiter and the three houses it aspects."""
    house = facts["all_planets"]["Jupiter"]["house"]
    looks = []
    for step in (5, 7, 9):
        seen = (house + step - 2) % 12 + 1
        looks.append(f"{book_area(facts, seen)} ({ordinal(seen)})")
    return (
        "Tradition looks to Jupiter for help. Yours stands in your "
        f"{ordinal(house)} house of {book_area(facts, house)} and looks at "
        f"three more: {looks[0]}, {looks[1]}, and {looks[2]}."
    )


def next_antardasha(facts: dict) -> dict | None:
    """Gives the first antardasha that has not begun, or None."""
    for row in facts["antardashas"]:
        if not row["runs_now"]:
            return row
    return None


def answer_change(facts: dict) -> str:
    """Names the next antardasha and what it tends to bring forward."""
    row = next_antardasha(facts)
    if row is None:
        return (
            "No new antardasha begins in the months of this report, so the "
            "present tone tends to stay."
        )
    lord = row["lord"]
    period = f"the antardasha of {with_the(lord)}"
    if row["maha"] == lord:
        period = f"your mahadasha of {with_the(lord)}"
    return (
        f"On {row['start']}, when {period} begins. "
        f"It tends to bring forward {role_words(facts, lord)}."
    )


def named_dates(facts: dict) -> list[str]:
    """Gives the dates of the strongest and the next strongest stretch as
    the report names them, in date order: one or two.

    A report with windows of its own gives them in the book fact
    "own_windows". The others name those of window_roles.
    """
    own = facts.get("own_windows")
    if own is not None:
        return own
    found = []
    for role in window_roles(facts["timing"], facts["topic"].names):
        if role["role"] in ("strongest", "another"):
            found.append(role["stretch"].dates)
    return found


def answer_missed(facts: dict) -> str:
    """Names the windows of the report, and the month up to which it looks.

    Only stretches that the report names elsewhere. The second stretch of
    the timing is replaced when it lies in the close span (window_roles),
    and it stood here although no other page had it: 28 to 38 of 200
    reports (30 December 2026).
    """
    return (
        f"This report names {' and also '.join(named_dates(facts))}, and "
        f"it looks only as far as {facts['timing'].months[-1].month}. The "
        "dashas go on after that."
    )


ANSWERS = {
    "begin": answer_begin, "lean": answer_lean, "care": answer_care,
    "help": answer_help, "change": answer_change, "missed": answer_missed,
}
COUNT_NAMES = {3: "Three", 4: "Four", 6: "Six", 7: "Seven"}
# Asked in every report whose dates went through the checks of support.py.
SURE = (
    "How sure are these dates?",
    "Use them like a weather forecast for a season: good for planning, and no "
    "reason to say no to a good chance.",
)


def questions_chapter(facts: dict) -> list[dict]:
    """Answers the questions of the report from the person's own chart.

    Empty for a report without questions (Topic.talk).
    """
    talk = facts["topic"].talk
    if talk is None or not talk.questions:
        return []
    cards = []
    for name, (question, closing) in talk.questions.items():
        texts = [ANSWERS[name](facts), closing]
        if name == "missed":
            # Here the closing line is the answer, and the dates back it.
            texts.reverse()
        if name == "missed" and facts["support"]:
            cards.append(card(SURE[0], [answer_sure(facts), SURE[1]]))
        cards.append(card(question, texts))
    # The best window is not named here again: it has its own chapter.
    change = next_antardasha(facts)
    when = [f"The answers look as far as {facts['timing'].months[-1].month}."]
    if change is not None:
        when.insert(0, f"Next change of antardasha: {change['start']}.")
    proof = []
    for row in points_of(facts):
        proof.append(f"{row['name']} {row['total_text']}")
    lagna = sign_name(facts["lagna_sign"])
    return chapter(QUESTIONS_CHAPTER, [section(
        "questions",
        f"{COUNT_NAMES[len(cards)]} questions, answered from your chart",
        [
            "These are the questions that people bring to this subject most "
            "often. Each answer uses your own planets and dates, and each "
            "ends with something you can do.",
        ],
        facts=[f"Strength points behind these answers: {', '.join(proof)}"],
        rewrite=False, cards=cards, when=when,
        found=[
            f"The answers are read from a chart with {lagna} rising and the "
            f"Moon in {facts['moon']['star']}.",
        ],
        helps=[
            "Pick the one question that is really yours, and leave the "
            "others for another day.",
        ],
    )])
