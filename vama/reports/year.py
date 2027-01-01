"""The Year Ahead Report: twelve months of love, work and money on one map.

1. The twelve months begin with the month after the order, so that each one is
   still complete.
2. Three sides of life have their months scored by the reports that are about
   them: love by the Marriage Timing Report, work by the Career Report and
   money by the Money and Wealth Report. So this report never disagrees with
   those three. A month is called stronger, ordinary or quieter against the
   person's own months of the next years, as everywhere.
3. The months of "your plans", for the shared chapters, use the rules of
   topics/year.py with the usual points of topic_timing.py.
4. The varshphal chapter follows the annual (Tajika) books: the moment when the
   Sun returns to its birth place in the zodiac, the Muntha, the chart of that
   moment, its ruler and its short periods (vama/varshphal.py and
   year_chart.py).
5. The plans table looks for the month in which the Sun passes a house that
   suits a plan and the side of life behind it has the highest score. That is
   a modern way of planning.
"""

from datetime import datetime

from .. import sky
from ..chart import Chart
from ..chart_rules import condition_text
from ..constants import SIGNS
from ..drawing import Scene, point_at
from ..planet_rules import count_houses, join_words
from ..spouse_timing import Month, ordinal
from ..topic_timing import (
    find_timing, local_month, one_decimal, score_months,
)
from ..varshphal import sun_return
from . import career, spouse
from .base import (
    MAIN_PRICE, ReportType, card, chapter, pick_focus, section,
    start_with_the, with_the,
)
from .book import FITS, area, shared_chapters, sign_name
from .book_facts import book_facts, day_text, month_limits
from .remedies import reason, remedies_chapter
from .scenes import BAND_FILLS, SHORT_MONTHS
from .support import Again
from .timing_words import (
    band_of, best_months_of_year, highest_months, main_run, months_text,
    number_text, run_is_quieter,
)
from .topics.career import ROLES as WORK_ROLES
from .topics.spouse import TOPIC as LOVE_TOPIC
from .topics.wealth import TOPIC as MONEY_TOPIC
from .topics.year import MUNTHA, PLANS, QUARTER_HELPS, TOPIC
from .year_chart import varshphal_scene, varshphal_sections, year_chart_facts
from .year_eclipses import eclipse_facts, eclipse_section
from .year_saturn import saturn_facts, saturn_section

YEAR_MONTHS = 12
# The three sides of life: how they are called, and what the shared words of
# their own reports are (the roles of the dasha lords).
SIDES = {
    "love": {"name": "Love and marriage", "short": "Love",
             "report": "Marriage Timing Report", "roles": LOVE_TOPIC.roles},
    "work": {"name": "Work and career", "short": "Work",
             "report": "Career Report (5 Years)", "roles": WORK_ROLES},
    "money": {"name": "Money and income", "short": "Money",
              "report": "Money and Wealth Report",
              "roles": MONEY_TOPIC.roles},
}
LEADS = {
    "love": "Here the best months are good for meetings, honest talks and "
            "decisions made by two people. The others are for knowing each "
            "other better.",
    "work": "The best months suit what others will see and judge. The others "
            "suit practice, order and the half-finished pieces on your desk.",
    "money": "The best months suit talks about pay and prices. The others "
             "suit counting, sorting and keeping what has come in.",
}
# Said when a side has no stronger month in the twelve.
NEXT_STRONG = {
    "love": "Stronger months for love begin in {month}, so nothing has to be "
            "decided in a hurry.",
    "work": "Your next stronger months for work begin in {month}, and what "
            "you prepare now can wait for them.",
    "money": "Stronger ones for money follow from {month} on.",
}
SIDE_HELPS = {
    "love": "Keep one free weekend in your best months for the people who "
            "matter to you both.",
    "work": "Work backwards from your best month and prepare one finished "
            "piece for it.",
    "money": "Write your figures down one month before you talk about them.",
}
# Whose score a plan uses, in words.
SIDE_WORDS = {"love": "love", "work": "work", "money": "money",
              "plans": "your plans"}
NUMBER_NAMES = ("first", "second", "third", "fourth")


# --- Calculation -----------------------------------------------------------

def year_timing(chart: Chart, now: datetime):
    """Takes a chart and the time. Gives the months of "your plans", from
    next month on, with their windows (topic_timing.py)."""
    local = now.astimezone(chart.local_time.tzinfo)
    return find_timing(score_months(chart, local, TOPIC.rules)[1:])


def side_timings(chart: Chart, now: datetime) -> dict:
    """Gives the months of the three sides, as their own reports score them."""
    work = career.score_months(chart, now)
    local = now.astimezone(chart.local_time.tzinfo)
    return {
        "love": spouse.book_timing(chart, now),
        "work": career.shared_timing(work),
        "money": find_timing(score_months(chart, local, MONEY_TOPIC.rules)),
    }


def side_facts(chart: Chart, timing, first: Month) -> dict:
    """Takes the timing of one side and the first month of the year.

    Gives the twelve months with score and band, the best of them ("run"),
    and the lords of the dashas in the middle of the highest of these.
    """
    months = []
    for offset in range(YEAR_MONTHS):
        scored = timing.find(first + offset)
        months.append({
            "month": scored.month, "score": scored.score,
            "band": band_of(timing, scored.score),
        })
    scored = [timing.find(row["month"]) for row in months]
    run = best_months_of_year(scored)
    inside = run or scored
    highest = main_run(highest_months(run)) or scored
    middle = highest[len(highest) // 2].month
    running = chart.dasha.at(middle.middle)
    lows = min(row["score"] for row in months)
    # A year without a stronger month: the first one after it.
    next_strong = None
    if all(row["band"] != "stronger" for row in months):
        for item in timing.months:
            is_later = item.month - first >= YEAR_MONTHS
            if is_later and band_of(timing, item.score) == "stronger":
                next_strong = item.month
                break
    return {
        "months": months, "next_strong": next_strong,
        "run": [month.month for month in run],
        "is_quiet": run_is_quieter(timing, run),
        "average": one_decimal(
            sum(row["score"] for row in months) / YEAR_MONTHS
        ),
        "run_average": one_decimal(
            sum(month.score for month in inside) / len(inside)
        ),
        "lows": [row["month"] for row in months if row["score"] == lows],
        "lords": [period.lord for period in running[:2]] if running else [],
    }


def birthday_facts(chart: Chart, start: datetime) -> dict:
    """Gives the birthday of the zodiac in the year ahead, and the house of
    the Muntha before and after it, counted from the birth lagna."""
    moment, years = sun_return(chart, start)
    lagna = chart.lagna.point.sign_index
    zone = chart.local_time.tzinfo
    local = moment.astimezone(zone)
    clock = f"{local:%I:%M %p}".lstrip("0")
    return {
        "date": day_text(chart, moment), "clock": clock, "years": years,
        "month": Month(local.year, local.month),
        "before": {"house": (years - 1) % 12 + 1,
                   "sign": SIGNS[(lagna + years - 1) % 12]},
        "after": {"house": years % 12 + 1,
                  "sign": SIGNS[(lagna + years) % 12]},
    }


def plan_facts(rows: list[dict], sides: dict, plans: list) -> list[dict]:
    """Takes the twelve months, the sides and the scores of "your plans".

    Gives the month for each of PLANS: the Sun is in one of its houses, and of
    those months it has the highest score; of equal ones, the earliest.
    """
    found = []
    for plan in PLANS:
        scores = plans
        if plan.side != "plans":
            scores = [row["score"] for row in sides[plan.side]["months"]]
        best = None
        for place, row in enumerate(rows):
            if row["house"] not in plan.houses:
                continue
            if best is None or scores[place] > scores[best]:
                best = place
        found.append({
            "name": plan.name, "month": rows[best]["month"],
            "house": rows[best]["house"], "why": plan.why,
            "score": scores[best], "side": plan.side, "place": best,
        })
    return found


def slow_changes(chart: Chart, first: Month) -> list[dict]:
    """Gives the days in the twelve months on which Jupiter, Saturn or Rahu
    enters a sign, or one of the two longer dashas changes. "house" is the
    house from the lagna that the planet comes to, and None for a dasha."""
    start = month_limits(chart, first)[0]
    end = month_limits(chart, first + YEAR_MONTHS)[0]
    lagna = chart.lagna.point.sign_index
    changes = []
    for planet in ("Jupiter", "Saturn", "Rahu"):
        for change in sky.sign_changes(planet, start, end):
            house = count_houses(lagna, change.sign_index)
            sign = sign_name(SIGNS[change.sign_index])
            words = sky.entry_words(planet, change.moment)
            changes.append({
                "moment": change.moment, "house": house,
                "date": day_text(chart, change.moment),
                "words": f"{planet} {words} {sign}, your {ordinal(house)} "
                         "house",
            })
    for maha in chart.dasha.mahadashas:
        for antar in maha.antardashas:
            if start <= antar.start < end:
                changes.append({
                    "moment": antar.start, "house": None,
                    "date": day_text(chart, antar.start),
                    "words": f"the antardasha of {with_the(antar.lord)} "
                             f"begins, in the {maha.lord} mahadasha",
                })
    changes.sort(key=lambda item: item["moment"])
    zone = chart.local_time.tzinfo
    for item in changes:
        local = item["moment"].astimezone(zone)
        item["place"] = Month(local.year, local.month) - first
    return changes


def calculate(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the time. Gives all facts of the report."""
    timing = year_timing(chart, now)
    first = local_month(chart, now) + 1
    book = book_facts(
        chart, now, TOPIC, timing,
        again=Again(lambda other: year_timing(other, now)),
    )
    sides = {}
    for name, months in side_timings(chart, now).items():
        sides[name] = side_facts(chart, months, first)
    rows = book["year"]
    return {
        "first": first, "last": first + (YEAR_MONTHS - 1),
        "book": book, "sides": sides,
        "plans": plan_facts(rows, sides, [row["score"] for row in rows]),
        "birthday": birthday_facts(chart, month_limits(chart, first)[0]),
        "year_chart": year_chart_facts(
            chart, month_limits(chart, first)[0],
            month_limits(chart, first + (YEAR_MONTHS - 1))[1],
        ),
        "changes": slow_changes(chart, first),
        "eclipses": eclipse_facts(
            chart, month_limits(chart, first)[0],
            month_limits(chart, first + YEAR_MONTHS)[0],
        ),
        "saturn": saturn_facts(
            chart, month_limits(chart, first)[0],
            month_limits(chart, first + YEAR_MONTHS)[0],
        ),
        "conditions": {
            name: condition_text(chart, name) for name in chart.planets
        },
    }


# --- Text ------------------------------------------------------------------

def dates_of(facts: dict) -> str:
    """Gives "January 2027 to December 2027"."""
    return f"{facts['first']} to {facts['last']}"


def run_line(facts: dict, name: str) -> str:
    """Gives the best months of one side as a short line."""
    side = facts["sides"][name]
    if not side["run"]:
        return f"{SIDES[name]['short']}: even support all year."
    words = "best month"
    if side["is_quiet"]:
        words = "least quiet month"
    if len(side["run"]) > 1:
        words += "s"
    return f"{SIDES[name]['short']}: {words} {months_text(side['run'])}."


def leader_of(facts: dict, places: range) -> list[str]:
    """Takes some of the twelve months. Gives the sides whose months stand
    highest there, compared with that side's own year."""
    gains = {}
    for name, side in facts["sides"].items():
        inside = [side["months"][place]["score"] for place in places]
        gains[name] = round(sum(inside) / len(inside) - side["average"], 1)
    most = max(gains.values())
    return [name for name, gain in gains.items() if gain == most]


def answer_section(facts: dict) -> dict:
    """Gives the first page: the best months of each side, and the table."""
    rows = []
    for place, row in enumerate(facts["book"]["year"]):
        line = [str(row["month"])]
        for side in facts["sides"].values():
            line.append(side["months"][place]["band"].capitalize())
        line.append(area(row["house"]).capitalize())
        rows.append(line)
    birthday = facts["birthday"]
    return section(
        "answer", "Your twelve months on one page",
        [
            f"This report covers {dates_of(facts)}. It puts love, work and "
            "money beside each other, because a year is rarely good or slow "
            "in all three at once.",
            "Stronger, ordinary and quieter compare a month with your own "
            "months of the coming years, never with other people. A quieter "
            "month is a time to prepare, and nothing in it is lost.",
        ],
        table={"head": ["Month", "Love", "Work", "Money", "Theme"],
               "rows": rows},
        rewrite=False,
        found=[run_line(facts, name) for name in SIDES],
        when=[
            f"The Sun comes back to its birth place on {birthday['date']}. "
            "From that day a new year of your own begins.",
        ],
        helps=[
            "Mark your best months in a calendar first, and only then add "
            "what others expect from you.",
        ],
        facts=[
            f"Average of the twelve months: love "
            f"{number_text(facts['sides']['love']['average'])}, work "
            f"{number_text(facts['sides']['work']['average'])}, money "
            f"{number_text(facts['sides']['money']['average'])}, each out of "
            "10",
        ],
    )


def side_section(facts: dict, name: str) -> dict:
    """Writes about one side of life in the twelve months."""
    side = facts["sides"][name]
    words = SIDES[name]
    paragraphs = []
    lords = side["lords"]
    if not side["run"]:
        paragraphs.append(
            f"For {words['name'].lower()}, support stays level through all "
            "twelve months. Choose your dates by what is practical."
        )
        when = [f"Level support: {dates_of(facts)}."]
    else:
        dates = months_text(side["run"])
        if side["is_quiet"]:
            paragraphs.append(
                f"For {words['name'].lower()} this is one of your quieter "
                f"years, and {dates} "
                f"{'stands' if len(side['run']) == 1 else 'stand'} out a "
                "little. It suits preparing for the stronger times after it."
            )
        else:
            paragraphs.append(
                f"For {words['name'].lower()}, {dates} "
                f"{'has' if len(side['run']) == 1 else 'have'} the most "
                "support of the year."
            )
        if side["next_strong"]:
            paragraphs[-1] += (
                " " + NEXT_STRONG[name].format(month=side["next_strong"])
            )
        when = [f"Most support in these twelve months: {dates}."]
    if len(side["lows"]) < YEAR_MONTHS:
        when.append(f"Least support here: {months_text(side['lows'])}.")
    paragraphs.append(LEADS[name])
    proof = []
    if lords:
        lord = lords[-1]
        paragraphs.append(words["roles"][lord].long)
        proof.append(
            f"Running then: {' mahadasha, '.join(lords)} antardasha"
        )
        proof.append(f"{lord}: {facts['conditions'][lord]}")
    proof.append(
        f"Scored with the rules of the {words['report']}: "
        f"{number_text(side['run_average'])} out of 10 in the best months, "
        f"{number_text(side['average'])} over the year"
    )
    return section(
        f"side-{name}", words["name"], paragraphs, facts=proof, rewrite=False,
        found=[
            f"{words['short']} has "
            f"{count_band(side, 'stronger') or 'no'} stronger, "
            f"{count_band(side, 'ordinary') or 'no'} ordinary and "
            f"{count_band(side, 'quieter') or 'no'} quieter "
            f"{'month' if count_band(side, 'quieter') == 1 else 'months'} in "
            "this year.",
        ],
        when=when, helps=[SIDE_HELPS[name]],
    )


def count_band(side: dict, band: str) -> int:
    """Gives how many of the twelve months of a side are in a band."""
    return sum(row["band"] == band for row in side["months"])


QUARTER_OPENS = (
    "The year opens with {names} in front.",
    "In the second quarter, {names} may ask for most of your attention.",
    "After the middle of the year, support leans towards {names}.",
    "The year closes with {names} better placed than the rest.",
)


def quarter_section(facts: dict, number: int) -> dict:
    """Writes about three months. number is 0 to 3."""
    places = range(number * 3, number * 3 + 3)
    rows = [facts["book"]["year"][place] for place in places]
    leaders = leader_of(facts, places)
    if len(leaders) == len(SIDES):
        opening = (
            f"In the {NUMBER_NAMES[number]} quarter, love, work and money "
            "stand equally well."
        )
    else:
        opening = QUARTER_OPENS[number].format(
            names=join_words([SIDES[name]["name"].lower() for name in leaders])
        )
    themes = []
    for row in rows:
        themes.append(f"{area(row['house'])} in {row['month']}")
    when = []
    for item in facts["changes"]:
        if item["place"] in places:
            when.append(f"{item['date']}: {item['words']}.")
    if not when:
        when.append(
            f"No antardasha and no slow planet changes from "
            f"{rows[0]['month']} to {rows[-1]['month']}."
        )
    averages = []
    for name, side in facts["sides"].items():
        inside = [side["months"][place]["score"] for place in places]
        averages.append(
            f"{SIDES[name]['short'].lower()} {number_text(sum(inside) / 3)}"
        )
    return section(
        f"quarter-{number + 1}",
        f"{rows[0]['month']} to {rows[-1]['month']}",
        [f"{opening} The Sun brings its own themes: {join_words(themes)}."],
        facts=[f"Average support in these months: {', '.join(averages)}"],
        rewrite=False,
        found=[
            f"Quarter {number + 1} is led by "
            f"{join_words([SIDES[name]['short'].lower() for name in leaders])}"
            ", compared with the average of your year.",
        ],
        when=when,
        helps=[QUARTER_HELPS[leaders[0]][number % 2]],
    )


def birthday_section(facts: dict) -> dict:
    """Writes about the return of the Sun and the Muntha."""
    birthday = facts["birthday"]
    before = birthday["before"]
    after = birthday["after"]
    old = MUNTHA[before["house"]]
    new = MUNTHA[after["house"]]
    return section(
        "birthday", f"From one birthday to the next: {birthday['date']}",
        [
            "India's annual charts begin a new year of life at the moment "
            "when the Sun returns to the exact place it had at your birth. It "
            "can fall a day or so beside the birthday in your papers.",
            "The same books move your lagna on by one sign for each year of "
            "life. The sign it reaches is called the Muntha, and its house "
            "names the theme of that year.",
            f"Until then you are in a year of {old.theme}. {old.long}",
            f"After it comes a year of {new.theme}. {new.long}",
        ],
        facts=[
            f"Sun returns to its birth place: {birthday['date']}, "
            f"{birthday['clock']} by the clock of your birth place",
            f"Muntha before it: {sign_name(before['sign'])}, your "
            f"{ordinal(before['house'])} house",
            f"Muntha after it: {sign_name(after['sign'])}, your "
            f"{ordinal(after['house'])} house",
        ],
        rewrite=False,
        found=[
            f"On this birthday the Muntha moves from your "
            f"{ordinal(before['house'])} to your {ordinal(after['house'])} "
            "house.",
        ],
        when=[f"Your personal new year: {birthday['date']}."],
        helps=[old.helps, new.helps],
    )


def fits_section(facts: dict) -> dict:
    """Gives the month for each everyday plan."""
    rows = []
    for plan in facts["plans"]:
        rows.append([
            plan["name"], str(plan["month"]),
            f"The Sun is in your {ordinal(plan['house'])} house, "
            f"{plan['why']}",
        ])
    first = min(facts["plans"], key=lambda plan: plan["place"])
    return section(
        "fits", "Which month fits which plan",
        [
            "Each plan below is matched with two things: the house that the "
            "Sun passes in a month, and how well the side of life behind the "
            "plan is supported then.",
            "Naming months in this way is a modern habit. If a date does not "
            "suit your life, the table of the year shows the next best one.",
        ],
        table={"head": ["Plan", "Its month", "Why"], "rows": rows},
        rewrite=False,
        found=[
            f"{len(rows)} everyday plans have a month of their own in your "
            "year.",
        ],
        when=[f"The first of them comes up in {first['month']}: "
              f"{first['name'].lower()}."],
        helps=["Pick two of these plans for the year and let the others go."],
        facts=[
            f"{plan['name']}: {number_text(plan['score'])} out of 10 for "
            f"{SIDE_WORDS[plan['side']]} in {plan['month']}"
            for plan in facts["plans"]
        ],
    )


# Begins the first sentence of a month card. Its band is the one of "your
# plans", and the first page gives three others for the same month.
PLANS_LEAD = "For your plans as a whole, "
# Added to the overview of the months, above the cards.
SIDES_NOTE = (
    "A card is called stronger, ordinary or quieter for your plans as a "
    "whole. Love, work and money have their own scores, so each card names "
    "them too, as the table on the first page does."
)


def side_line(facts: dict, place: int, band: str) -> str:
    """Takes the place of a month in the year and the band of its card. Says
    how love, work and money stand in that month, in the words of the first
    page, and that a stronger side need not wait in a quieter month.

    A card said "one of your quieter months: prepare this theme rather than
    launch it" for a month that the first page calls stronger for work, and
    the table of plans put "Begin something in your own name" there. The
    sentence names the month, so that no two cards share a line.
    """
    side = facts["sides"]["love"]["months"][place]
    month = str(side["month"]).split(" ")[0]
    by_band = {}
    for name in SIDES:
        side_band = facts["sides"][name]["months"][place]["band"]
        by_band.setdefault(side_band, []).append(SIDE_WORDS[name])
    if len(by_band) == 1:
        only = next(iter(by_band))
        return f"Love, work and money are {only} in {month} too."
    parts = []
    for side_band in ("stronger", "ordinary", "quieter"):
        if side_band in by_band:
            parts.append(f"{side_band} for {join_words(by_band[side_band])}")
    line = f"By side, {month} is {join_words(parts)}"
    if band == "quieter" and "stronger" in by_band:
        strong = " or ".join(by_band["stronger"])
        return f"{line}, so a step for {strong} need not wait."
    return f"{line}."


def side_cards(facts: dict, sections: list[dict]) -> None:
    """Takes the facts and the shared sections of the year. Changes the
    month cards in place: each says that its band is the one of "your plans
    as a whole" and names love, work and money beside it (side_line). The
    overview above them explains it. The cards are never sent to an AI
    service.
    """
    places = {}
    for place, row in enumerate(facts["sides"]["love"]["months"]):
        places[str(row["month"])] = place
    bands = facts["book"]["topic"].names.bands
    for item in sections:
        if item["id"] == "year":
            item["paragraphs"].append(SIDES_NOTE)
        if item["id"] != "year-months":
            continue
        for card_item in item["cards"]:
            place = places.get(card_item["title"])
            if place is None:
                continue
            band = "ordinary"
            for key, word in bands.items():
                if card_item["tag"].startswith(word):
                    band = key
            # "For your plans as a whole" says what the band is about.
            lead = card_item["paragraphs"][0].replace(" for this theme", "")
            card_item["paragraphs"][0] = (
                f"{PLANS_LEAD}{lead} {side_line(facts, place, band)}"
            )


METHOD = [
    "The report reads twelve months, beginning with the month after the one "
    "in which it was made, so that every month in it is still complete.",
    "Love, work and money are scored by the rules of three other reports: "
    "Marriage Timing, Career and Money and Wealth. Each month gets 0 to 10 "
    "points from the links and the condition of the running dasha lords, and "
    "from where Jupiter and Saturn pass.",
    "Because each side has its own rules, compare a side with itself and not "
    "with the other two. A quarter is led by the side that stands highest "
    "above its own average of the year.",
    "For your plans as a whole the 11th house counts most, then the 9th and "
    "10th, then the 5th (Brihat Parashara Hora Shastra 11). Jupiter and the "
    "Sun get one more point as natural planets.",
    "The return of the Sun and the Muntha come from the annual charts of the "
    "Tajika books, such as the Hayanaratna and the Tajika Neelakanthi. We "
    "count the house of the Muntha from the birth lagna.",
    "The words for each house of the Muntha are our own. Authors differ about "
    "several houses and agree most about the 9th, 10th and 11th.",
    "The varshphal chart is cast for the return of the Sun at your birth "
    "place; others use the town where you live now. The ruler of "
    "the year is chosen after the Hayanaratna, chapter 5, from five offices, "
    "and its strength has the five parts of chapter 2: sign, exaltation, "
    "hadda, decan and ninth part. For friends and enemies among the planets "
    "we take the natural list. Programs differ in these details, so another "
    "one may name another ruler.",
    "The Mudda dasha is the usual practice of today and not a rule of that "
    "book. The words for the ruler of a year, and reading the birth house "
    "that rises in the annual chart, are our own.",
    "The points for each rule are our own choice, and no study has shown that "
    "they predict events. Read them as a tradition put into order.",
]


# --- Drawings --------------------------------------------------------------

def map_scene(facts: dict) -> dict:
    """Draws twelve boxes for each side of life, filled by their band."""
    scene = Scene(196)
    texts = []
    left = 58
    step = 21
    for number, (name, side) in enumerate(facts["sides"].items()):
        top = 34 + number * 48
        scene.words(8, top + 24, SIDES[name]["short"], 13, bold=True,
                    side="start")
        for place, row in enumerate(side["months"]):
            tall = 8 + row["score"] * 2.8
            scene.box(left + place * step, top + 36 - tall, 17, tall,
                      BAND_FILLS[row["band"]], 3, "rise", place)
        texts.append(run_line(facts, name))
    for place in range(YEAR_MONTHS):
        month = facts["first"] + place
        scene.words(left + place * step + 8.5, 186,
                    SHORT_MONTHS[month.month - 1][0], look="muted")
    return scene.finish(
        "answer", "Love, work and money in one year",
        "One bar for each month. Filled bars are your stronger months, grey "
        "bars ordinary and empty bars quieter. A taller bar has more support.",
        f"{dates_of(facts)}. {' '.join(texts)}",
        legend=[
            (BAND_FILLS["stronger"], "Stronger"),
            (BAND_FILLS["ordinary"], "Ordinary"),
            (BAND_FILLS["quieter"], "Quieter"),
        ],
    )


def muntha_scene(facts: dict) -> dict:
    """Draws the twelve houses as a ring, with the Muntha of both years."""
    scene = Scene(252)
    before = facts["birthday"]["before"]["house"]
    after = facts["birthday"]["after"]["house"]
    for house in range(1, 13):
        look = "field"
        if house == after:
            look = "marigold"
        elif house == before:
            look = "pale"
        turn = (house - 1) * 30
        scene.ring(160, 126, 62, 112, turn - 14, turn + 14, look, "fade",
                   house)
        spot = point_at(160, 126, 87, turn)
        scene.words(spot[0], spot[1] + 5, str(house), 14, bold=True)
    scene.words(160, 122, "Muntha", 14, bold=True)
    scene.words(160, 140, f"{before} to {after}", look="muted")
    return scene.finish(
        "birthday", "Your year moves on by one house",
        "The twelve houses, counted from your lagna at the top and running "
        "clockwise. The Muntha takes one step at each birthday.",
        f"The Muntha moves from house {before} to house {after}.",
        legend=[("pale", "House of the Muntha until the birthday"),
                ("marigold", "House of the Muntha after it")],
    )


def plans_scene(facts: dict) -> dict:
    """Draws the plans as dots in a calendar of twelve columns."""
    rows = sorted(facts["plans"], key=lambda plan: plan["place"])
    scene = Scene(40 + len(rows) * 40)
    texts = []
    for number, plan in enumerate(rows):
        line = 16 + number * 40
        scene.words(12, line, plan["name"], side="start")
        scene.line(12, line + 14, 308, line + 14, "line-soft", 2)
        spot = 24 + plan["place"] * 24.7
        scene.circle(spot, line + 14, 7, "marigold", move="pop", step=number)
        texts.append(f"{plan['name']}: {plan['month']}")
    for place in range(YEAR_MONTHS):
        month = facts["first"] + place
        scene.words(24 + place * 24.7, 30 + len(rows) * 40,
                    SHORT_MONTHS[month.month - 1][0], look="muted")
    return scene.finish(
        "fits", "Your plans in the calendar",
        f"Each dot is the month for a plan, from {facts['first']} on the left "
        f"to {facts['last']} on the right.",
        f"{'. '.join(texts)}.",
    )


# --- The whole report ------------------------------------------------------

def key_points(facts: dict) -> list[str]:
    """Gives the lines at the top of the report."""
    birthday = facts["birthday"]
    house = birthday["after"]["house"]
    lines = [run_line(facts, name) for name in SIDES]
    years = facts["year_chart"]
    ruler = years["other" if years["main_first"] else "main"]["ruler"]
    lines.append(
        f"Your varshphal from {birthday['date']}: ruled by "
        f"{with_the(ruler)}, a year of {MUNTHA[house].theme}."
    )
    plan = facts["plans"][0]
    lines.append(f"{plan['name']}: {plan['month']} fits best.")
    if facts["changes"]:
        item = facts["changes"][0]
        lines.append(f"First larger change, {item['date']}: {item['words']}.")
    return lines


def focus_planets(facts: dict) -> list[dict]:
    """Gives the planets to mark in the birth chart."""
    candidates = []
    for name, side in facts["sides"].items():
        if side["lords"]:
            candidates.append((
                side["lords"][-1],
                f"runs in your best months for {SIDES[name]['short'].lower()}",
            ))
    candidates.append((facts["book"]["lagna_lord"], "rules your lagna"))
    return pick_focus(candidates)


def ruler_reasons(facts: dict) -> list[dict]:
    """Says why the ruler of the year opens the chapter on remedies."""
    year = facts["year_chart"]["main"]
    return [reason(
        year["ruler"], "Your year",
        f"{start_with_the(year['ruler'])} is the ruler of your year from "
        f"{year['start']} to {year['end']}.",
    )]


def birthday_card(facts: dict) -> dict:
    """Gives the card on the day on which the year of the chart begins."""
    return card(
        "For your new year",
        ["In many homes a birthday begins with food for somebody else, "
         "before anyone cuts a cake. The year of your chart begins on "
         f"{facts['birthday']['date']}."],
        look="good",
    )


def build_text(facts: dict) -> dict:
    """Takes the facts. Gives the top box, the points and the sections."""
    shared, drawings = shared_chapters(facts["book"])
    side_cards(facts, shared["year"])
    sides = [side_section(facts, name) for name in SIDES]
    quarters = [quarter_section(facts, number) for number in range(4)]
    drawings += [
        muntha_scene(facts), varshphal_scene(facts["year_chart"]),
        plans_scene(facts),
    ]
    birthday = facts["birthday"]
    return {
        "highlight": {
            "small": "Your year ahead",
            "big": dates_of(facts),
            "note": f"Your personal new year begins on {birthday['date']}: "
                    f"{MUNTHA[birthday['after']['house']].theme}",
        },
        "key_points": key_points(facts),
        "focus": focus_planets(facts),
        "graphic": map_scene(facts),
        "more_graphics": drawings,
        "sections": [
            *chapter("Your answer", [answer_section(facts)]),
            *chapter("Three sides of your year", sides),
            *chapter("The year in four quarters", quarters),
            *shared["year"],
            *chapter(shared["year"][0]["chapter"], [
                saturn_section(facts["saturn"]),
                eclipse_section(facts["eclipses"]),
            ]),
            *chapter(FITS, [fits_section(facts)]), *shared["questions"],
            *chapter("Your varshphal, the chart of your year", [
                birthday_section(facts),
                *varshphal_sections(facts["year_chart"]),
            ]),
            *shared["when"], *shared["foundations"], *shared["planets"],
            *shared["houses"],
            *remedies_chapter(
                "year", facts["book"], ruler_reasons(facts),
                [birthday_card(facts)],
            ),
            *chapter("How we worked this out", [section(
                "method", "How we worked this out", list(METHOD),
                rewrite=False,
            )]),
        ],
    }


REPORT = ReportType(
    id="year",
    icon="calendar",
    title="Year Ahead Report (Varshphal)",
    subtitle="Your next twelve months of love, work and money, with the chart "
             "of your year",
    group="Timing",
    promise="Which months to use, and for what.",
    details="Your next twelve months on one map: the best months for love, "
            "work and money, a month for each of seven plans, and the dates "
            "that matter. Your varshphal adds the chart of your year from "
            "birthday to birthday, its ruler and its short periods.",
    calculated="the score of each month for love, work and money, the dates "
               "on which the slow planets and your dasha periods change, the "
               "return of the Sun, the annual chart with its Muntha and "
               "ruler, and the Mudda dasha",
    calculate=calculate,
    build_text=build_text,
    full_price=MAIN_PRICE,
    method_label="Partly a modern method",
    method_note="Dashas, houses and the annual chart follow old books. The "
                "scores, the Mudda dasha, and naming a month by the Sun's "
                "house, are modern.",
    charts=("d1",),
    pages=48,  # the median of 9 random charts; the sample has 48
    graphics=14,
    inside=(
        "Love, work and money side by side for twelve months",
        "Your best months for each, with the reasons",
        "Seven everyday plans, each with its month",
        "Every month: what to try, what to watch, dates that matter",
        "Sade Sati, Dhaiya and the eclipses of your year, with their dates",
        "Your varshphal: the chart of your year, its ruler and its short "
        "periods, with dates",
        "A calendar file with your months and dates, for your phone",
    ),
)
