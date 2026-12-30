"""Two sections of the Marriage Timing Report: what slows and what helps a
marriage in the birth chart, and a look back at the last seven years.

"Why does it take so long?" is what many people ask who look for the time of
their marriage. The free page /marriage-delay (vama_web/marriage_delay.py)
shows the same signs, so the page and the report always agree.

An old book says when a house does well: when its lord or a good planet sits
in it or aspects it (Phaladeepika 15.1). It does less well when its lord is
weak or in the 6th, 8th or 12th house, unless a good planet aspects it (15.3
and 15.5). That "less well" means a later marriage is a reading of teachers
of our time, and so is what is said of Saturn, Rahu and Ketu. The texts say
that openly. SLOW and HELP also say how many charts in a hundred have each
sign, because a sign that every fourth person has is no reason to worry. The
numbers were counted in 16,000 random birth times in India from 1950 to 2007.
They say nothing about marriages.

None of this adds points to the months of the report. The look back uses the
months of marriage_months.py, only for the years that are over.
"""

from datetime import date, datetime

from ..chart import Chart
from ..chart_rules import (
    aspects_house, lord_of_house, planets_in_house, same_sign,
)
from ..planet_rules import dignity, is_combust, join_words
from ..spouse_timing import HORIZON_MONTHS, ordinal
from ..topic_timing import find_timing
from .base import (
    MINIMUM_AGE, age_on, local_month, section, with_the,
)
from .marriage_months import marriage_timing
from .timing_words import average_of, is_even, number_text

HARD_HOUSES = (6, 8, 12)
OPEN_HOUSES = (1, 4, 5, 7, 9, 10)
OWN_PLACES = ("exalted", "moolatrikona", "own")

# Each sign: its name, how many charts in 100 have it, what it may mean, and
# a tip. The first five ask for patience, the other five help.
SLOW = {
    "saturn": (
        "Saturn in the 7th house or aspecting it", 27,
        "Saturn is the planet of patience, so a promise may be weighed "
        "longer before it is made, and then it tends to be meant.",
        "Agree on the next meeting before you say goodbye. Small steps in a "
        "row suit Saturn better than one big leap.",
    ),
    "lord_house": (
        "The 7th lord in the 6th, 8th or 12th house", 25,
        "Marriage may then come by a longer road, such as extra effort, a "
        "change of plans or a person from farther away.",
        "Leave room for a proposal from another town, or for one that came "
        "to nothing the first time.",
    ),
    "lord_weak": (
        "The 7th lord weak by sign or too close to the Sun", 21,
        "Such a planet needs more time and more help from others to do its "
        "work.",
        "Ask two people you trust to look out for you. This is a planet "
        "that likes help.",
    ),
    "venus": (
        "Venus weak, or in one sign with Saturn, Rahu or Ketu", 37,
        "Warm feelings may then show late, or come with doubts that want an "
        "answer first.",
        "Say it when you like someone, even if it feels early to you.",
    ),
    "nodes": (
        "Rahu or Ketu in the 7th house", 17,
        "The picture of the right partner may change on the way, and the "
        "usual path may not be yours.",
        "Write down what you want in a partner, and read it again after half "
        "a year.",
    ),
}
HELP = {
    "jupiter": (
        "Jupiter in the 7th house or aspecting it", 27,
        "A good planet that looks at a house is the best help it can have.",
    ),
    "lord_looks": (
        "The 7th lord in the 7th house or aspecting it", 25,
        "A house that its own lord looks at is well guarded.",
    ),
    "lord_strong": (
        "The 7th lord exalted or in its own sign", 23,
        "A lord at home in its sign keeps its promises more easily.",
    ),
    "lord_open": (
        "The 7th lord in the 1st, 4th, 5th, 7th, 9th or 10th house", 50,
        "From such a house a planet can act in the open.",
    ),
    "venus_strong": (
        "Venus exalted or in its own sign", 23,
        "Affection then comes easily and is easy for others to see.",
    ),
}
# Charts in 100 with at least so many of the five signs that ask for patience.
AT_LEAST = {1: 77, 2: 38, 3: 10, 4: 1}
OLD_AND_NEW = (
    "An old book, the Phaladeepika, says only that a house does better or "
    "less well with such signs. That this means an earlier or a later "
    "marriage is a modern reading."
)
NUMBERS = ("none", "one", "two", "three", "four", "five")
FEWEST_MONTHS = 36  # of past years, for a look back


def lord_strength(chart: Chart, planet: str) -> str:
    """Takes a planet, Sun to Saturn. Gives its sign dignity (DIGNITY_NAMES
    in vama/planet_rules.py)."""
    point = chart.planets[planet].point
    return dignity(planet, point.sign_index, point.longitude % 30)


def is_weak(chart: Chart, planet: str) -> bool:
    """True for a planet in its sign of fall or too close to the Sun."""
    if lord_strength(chart, planet) == "debilitated":
        return True
    return is_combust(chart.planets[planet], chart.planets["Sun"])


def looks_at_seventh(chart: Chart, planet: str) -> bool:
    """True if the planet sits in the 7th house or aspects it."""
    if planet in planets_in_house(chart, 7):
        return True
    return aspects_house(chart, planet, 7)


def slow_signs(chart: Chart) -> list[str]:
    """Takes a chart. Gives the keys of the signs in it that slow marriage
    down, out of the five in SLOW.

    Saturn as the lord of the 7th house guards its own house, so it is not
    counted against it. When Venus is that lord, its own weakness counts once.
    """
    lord = lord_of_house(chart, 7)
    found = []
    if lord != "Saturn" and looks_at_seventh(chart, "Saturn"):
        found.append("saturn")
    if chart.planets[lord].house in HARD_HOUSES:
        found.append("lord_house")
    if is_weak(chart, lord):
        found.append("lord_weak")
    heavy = [name for name in ("Saturn", "Rahu", "Ketu")
             if same_sign(chart, "Venus", name)]
    if heavy or (lord != "Venus" and is_weak(chart, "Venus")):
        found.append("venus")
    if chart.planets["Rahu"].house in (1, 7):
        found.append("nodes")
    return found


def help_signs(chart: Chart) -> list[str]:
    """Takes a chart. Gives the keys of the signs in it that help marriage
    along, out of the five in HELP. No planet counts twice for one thing.
    """
    lord = lord_of_house(chart, 7)
    found = []
    if lord != "Jupiter" and looks_at_seventh(chart, "Jupiter"):
        found.append("jupiter")
    if looks_at_seventh(chart, lord):
        found.append("lord_looks")
    if lord_strength(chart, lord) in OWN_PLACES:
        found.append("lord_strong")
    if chart.planets[lord].house in OPEN_HOUSES:
        found.append("lord_open")
    if lord != "Venus" and lord_strength(chart, "Venus") in OWN_PLACES:
        found.append("venus_strong")
    return found


def slow_words(chart: Chart, key: str) -> str:
    """Takes a key of SLOW. Gives the sign as it stands in this chart:
    "Saturn aspects your 7th house"."""
    lord = lord_of_house(chart, 7)
    if key == "saturn":
        return seventh_words(chart, "Saturn")
    if key == "lord_house":
        return (
            f"Your 7th lord, {with_the(lord)}, sits in your "
            f"{ordinal(chart.planets[lord].house)} house"
        )
    if key == "lord_weak":
        return f"Your 7th lord, {with_the(lord)}, {weak_words(chart, lord)}"
    if key == "nodes":
        node = "Rahu" if chart.planets["Rahu"].house == 7 else "Ketu"
        return f"{node} sits in your 7th house"
    company = [name for name in ("Saturn", "Rahu", "Ketu")
               if same_sign(chart, "Venus", name)]
    if company:
        return f"Venus shares its sign with {join_words(company)}"
    return f"Venus {weak_words(chart, 'Venus')}"


def seventh_words(chart: Chart, planet: str) -> str:
    """Gives "Jupiter sits in your 7th house" or "... aspects ..."."""
    verb = "aspects"
    if planet in planets_in_house(chart, 7):
        verb = "sits in"
    return f"{planet} {verb} your 7th house"


def weak_words(chart: Chart, planet: str) -> str:
    """Says why is_weak is true for this planet."""
    if lord_strength(chart, planet) == "debilitated":
        return "is in its sign of fall"
    return "is too close to the Sun"


def help_words(chart: Chart, key: str) -> str:
    """Takes a key of HELP. Gives the sign as it stands in this chart."""
    lord = lord_of_house(chart, 7)
    name = f"Your 7th lord, {with_the(lord)},"
    if key == "jupiter":
        return seventh_words(chart, "Jupiter")
    if key == "lord_looks":
        if lord in planets_in_house(chart, 7):
            return f"{name} sits in the 7th house itself"
        return f"{name} aspects its own house"
    if key == "lord_open":
        house = ordinal(chart.planets[lord].house)
        return f"{name} sits in your {house} house"
    planet = lord if key == "lord_strong" else "Venus"
    place = "is in its own sign"
    if lord_strength(chart, planet) == "exalted":
        place = "is exalted"
    return f"{name if key == 'lord_strong' else 'Venus'} {place}"


def pace_facts(chart: Chart) -> dict:
    """Takes a chart. Gives the signs in it that slow and that help marriage,
    each with its words, and all ten with "is it here" for the table."""
    slow, helps = slow_signs(chart), help_signs(chart)
    return {
        "slow": [
            {"key": key, "text": slow_words(chart, key),
             "means": SLOW[key][2], "tip": SLOW[key][3],
             "common": SLOW[key][1]}
            for key in slow
        ],
        "helps": [
            {"key": key, "text": help_words(chart, key),
             "means": HELP[key][2], "common": HELP[key][1]}
            for key in helps
        ],
        "rows": [
            *[(SLOW[key][0], "patience", key in slow, SLOW[key][1])
              for key in SLOW],
            *[(HELP[key][0], "help", key in helps, HELP[key][1])
              for key in HELP],
        ],
    }


def common_text(count: int) -> str:
    """Takes how many of the five signs that ask for patience are found. Says
    how usual that is."""
    if count == 0:
        return (
            f"Out of 100 charts, only {100 - AT_LEAST[1]} have none of the "
            "signs that ask for patience."
        )
    most = min(count, max(AT_LEAST))
    if most == 1:
        return (
            f"Out of 100 charts, {AT_LEAST[1]} have at least one sign that "
            "asks for patience, so this is nothing unusual."
        )
    return (
        f"Out of 100 charts, {AT_LEAST[1]} have at least one sign that asks "
        f"for patience, and {AT_LEAST[most]} have {NUMBERS[most]} or more."
    )


def balance_text(facts: dict) -> str:
    """Says how the two groups go together, or "" when one is empty."""
    if not facts["slow"] or not facts["helps"]:
        return ""
    if "jupiter" in [sign["key"] for sign in facts["helps"]]:
        return (
            "The same book says that a house in difficulty still does well "
            "when a good planet looks at it. In your chart Jupiter does that."
        )
    return (
        "Both kinds in one chart are the rule and not the exception. One "
        "does not cancel the other."
    )


def pace_section(facts: dict) -> dict:
    """Takes the facts of pace_facts. Gives the section on what slows and
    what helps marriage in this chart."""
    slow, helps = facts["slow"], facts["helps"]
    paragraphs = [
        "If marriage seems to take its time, people ask what in the chart "
        "may slow it down. We look for five signs that ask for patience and "
        "for five that help.",
    ]
    for sign in slow:
        paragraphs.append(f"{sign['text']}. {sign['means']}")
    if not slow:
        paragraphs.append(
            "Your chart has none of the five signs that ask for patience. "
            "If it still takes time, look at the months: the dashas and the "
            "slow planets decide more than these signs do."
        )
    for sign in helps:
        paragraphs.append(f"{sign['text']}. {sign['means']}")
    if not helps:
        paragraphs.append(
            "Your chart has none of the five helping signs, which is so in "
            "about one chart in five. The months of this report do not need "
            "them."
        )
    paragraphs.extend([
        common_text(len(slow)),
        OLD_AND_NEW,
        balance_text(facts),
        "So these signs name no age, and they add no points to your months. "
        "Your dates come from the dashas, Jupiter and Saturn.",
    ])
    rows = []
    for name, kind, found, common in facts["rows"]:
        rows.append([
            name, "Patience" if kind == "patience" else "Help",
            "Yes" if found else "No", f"{common} of 100",
        ])
    tip = (
        "Look at the table once and then put it away. The dates are what you "
        "can plan with."
    )
    return section(
        "pace", "What slows and what helps",
        [text for text in paragraphs if text],
        ["Counted in 16,000 random birth times in India, 1950 to 2007"],
        rewrite=False,
        table={
            "head": ["Sign", "Kind", "In your chart", "Charts with it"],
            "rows": rows,
        },
        found=[
            f"Your chart has {NUMBERS[len(slow)]} of the five signs that ask "
            f"for patience and {NUMBERS[len(helps)]} of the five that help.",
        ],
        helps=[slow[0]["tip"] if slow else tip],
    )


# --- The look back ---------------------------------------------------------

def past_months(chart: Chart, now: datetime) -> list:
    """Takes a chart and the time. Gives the scored months of the last seven
    years up to this month, but none from before the age of 18."""
    this = local_month(chart, now)
    zone = chart.local_time.tzinfo
    before = datetime(this.year, this.month, 15, tzinfo=zone).replace(
        year=this.year - HORIZON_MONTHS // 12
    )
    born = chart.local_time.date()
    found = []
    for month in marriage_timing(chart, before).months:
        first_day = date(month.month.year, month.month.month, 1)
        if age_on(born, first_day) >= MINIMUM_AGE:
            found.append(month)
    return found


def look_back_facts(chart: Chart, now: datetime) -> dict | None:
    """Takes a chart and the time. Gives the best, the next best and the
    quietest six months of the past years, or None when there are too few
    months or when they are all alike."""
    months = past_months(chart, now)
    if len(months) < FEWEST_MONTHS:
        return None
    timing = find_timing(months)
    if is_even(timing):
        return None
    born = chart.local_time.date()
    rows = []
    for role, stretch in (("Most support", timing.best),
                          ("Next best", timing.second),
                          ("Least support", timing.careful)):
        start = date(stretch.start.year, stretch.start.month, 15)
        rows.append({
            "role": role, "dates": stretch.dates, "age": age_on(born, start),
            "average": average_of(timing, stretch), "first": stretch.first,
        })
    return {"first": str(months[0].month), "last": str(months[-1].month),
            "rows": rows}


def no_look_back(chart: Chart, now: datetime) -> str:
    """Takes a chart and the time. Says why the report has no look back:
    "young" when fewer than 36 months have passed since the 18th birthday,
    "even" when the past months are all alike, and "" when it has one.

    The sales page promises "A test on your own past years". A buyer under
    21 got none, and no word on it (7 of 150 random charts, 30 December
    2026).
    """
    months = past_months(chart, now)
    if len(months) < FEWEST_MONTHS:
        return "young"
    if is_even(find_timing(months)):
        return "even"
    return ""


NO_LOOK_BACK = {
    "young": (
        "Look back: too early to test",
        "It needs at least three years after the 18th birthday, and yours "
        "are fewer. So this report has no such test for you.",
    ),
    "even": (
        "Look back: your past years are too even to test",
        "Your past months all lie within one point of each other. No six "
        "months stand out among them, so there is nothing to compare.",
    ),
}


def no_look_back_section(reason: str) -> dict | None:
    """Takes the reason of no_look_back. Gives the short section that says
    why the test on the past is missing, or None when it is not missing."""
    if reason not in NO_LOOK_BACK:
        return None
    heading, why = NO_LOOK_BACK[reason]
    return section(
        "look_back_none", heading,
        [
            "Most readers find a test in this place: the rules of this "
            f"report, used on the years behind them. {why}",
            "You can begin your own test today. Note what happens in love "
            "and at home around the dates of this report, and compare after "
            "a year. A month with support is a chance and not an event, so "
            "one hit or one miss proves nothing.",
        ],
        rewrite=False,
        helps=[
            "Keep the note short: the month, what happened, and who was "
            "part of it.",
        ],
    )


def ahead_text(best: float, ahead: float, dates: str) -> str:
    """Takes the best average of the past, the best one ahead and its dates.
    Compares them, without a word of a missed chance."""
    if ahead > best + 0.25:
        return (
            f"Your strongest stretch ahead, {dates}, averages "
            f"{number_text(ahead)}. That is more than any six months in the "
            "years behind you."
        )
    if ahead > best - 0.25:
        return (
            f"Your strongest stretch ahead, {dates}, averages "
            f"{number_text(ahead)}, about as much as the best one behind you."
        )
    return (
        f"Your strongest stretch ahead, {dates}, averages "
        f"{number_text(ahead)}, less than the best one behind you. Nothing is "
        "used up by that. Many marriages begin in ordinary months, and the "
        "scale only says when more signals come together."
    )


def look_back_section(facts: dict | None, main: dict) -> dict | None:
    """Takes the facts of look_back_facts and the strongest stretch ahead.
    Gives the section that lets the reader test the rules on the past."""
    if facts is None:
        return None
    best, second, least = facts["rows"]
    rows = []
    for row in sorted(facts["rows"], key=lambda one: one["first"]):
        rows.append([row["dates"], f"{row['age']}", row["role"],
                     f"{number_text(row['average'])} of 10"])
    return section(
        "look_back", "Look back: test it on your own past",
        [
            "Nobody can check a date that lies ahead. The years behind you "
            "can be checked, so we scored them with the same rules.",
            f"From {facts['first']} to {facts['last']}, the most support fell "
            f"in {best['dates']}. {second['dates']} came next, and "
            f"{least['dates']} had the least.",
            "What happened around those times? It may have been a new person, "
            "a serious talk or an introduction at home. If the first two "
            "brought more of that than the last one, the rules may suit your "
            "life. If not, trust the dates ahead a little less.",
            "Be fair in both directions. A month with support is a chance and "
            "not an event, and one hit or one miss proves nothing.",
            ahead_text(best["average"], main["average"], main["dates"]),
        ],
        [f"Months scored: {facts['first']} to {facts['last']}"],
        rewrite=False, proof="How we got this",
        table={
            "head": ["Six months", "Your age", "What we count", "Average"],
            "rows": rows,
        },
        found=[
            f"Of the years behind you, {best['dates']} had the most support, "
            f"with {number_text(best['average'])} of 10 on average.",
        ],
        helps=[
            "Write down what you remember before you read the table again. A "
            "match is easy to find afterwards.",
        ],
    )
