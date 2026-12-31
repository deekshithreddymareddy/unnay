"""The chapters that every paid report has, in standard wording.

A report brings its own chapters and takes these from here:

foundations_chapter  the lagna, the Moon star and where you start from
planets_chapter      the planets behind the topic, one by one, and D9
houses_chapter       the houses of the topic and their lords
when_chapter         the windows, the running dashas and the slow planets
year_chapter         the next twelve months, with a plan in four steps

The questions people ask, the plan and what the planets add to each other come
from answers.py.

The meanings come from the tables in vama/meanings. No AI changes these
chapters, so each section has rewrite=False. Every function takes the facts
from book_facts.py and gives (sections, drawings).
"""

from datetime import date

from ..constants import SIGNS
from ..meanings.lord_in_house import LORD_IN_HOUSE
from ..meanings.nakshatras import NAKSHATRA_MEANINGS
from ..meanings.planet_in_house import PLANET_IN_HOUSE
from ..meanings.planet_in_sign import PLANET_IN_SIGN
from ..meanings.sentence_tags import (
    BACK_REFERENCES, fits, is_kept, pick,
)
from ..meanings.signs import SIGN_MEANINGS
from ..meanings.transits import (
    FROM_LAGNA, FROM_MOON, PASSING, SLOW_PASSING,
)
from ..planet_rules import DIGNITY_NAMES, join_words
from ..spouse_timing import NODES, ordinal
from .answers import (
    company_lines, house_company, plan_section, questions_chapter,
)
from .base import (
    NO_POINTS, area, book_area, card, chapter, no_link_words, section,
    sign_name, start_with_the, unscored_place, with_the,
)
from .scenes import (
    SHORT_MONTHS, houses_scene, ladder_scene, lords_scene, slope_scene,
    stars_scene, strength_scene, timeline_scene, tracks_scene, year_scene,
)
from .shadbala_part import shadbala_section
from .support import clock_section, support_section
from .timing_words import (
    HOW_NAMED, NEAR_MONTHS, age_text, as_high_line, average_of, band_of,
    bands, beats_best, edge_line, far_tip_text, from_to, full_name, inside_line,
    is_quiet_second, lead_is_clear,
    low_support_line, maha_change_lines, month_lead, months_text,
    nearest_is_listed,
    nearest_stretch, next_year_line, note_on, number_text, overlaps, rivals,
    score_range, span_is_wider, span_places, ties_in_span, window_roles,
)

Parts = tuple[list[dict], list[dict]]

FOUNDATIONS = "Where you start from"
WHEN = "When: your dates"
FITS = "Fits best with"
YEAR = "Your year ahead, month by month"
# The title of the year chapter when a report moves the twelve months
# around its window (book_facts(..., year_from=...)).
YEAR_AROUND = "The twelve months around your best window"

# What a planet's sign in D9 adds, after "In D9, Venus moves to Pisces, ".
D9_WORDS = {
    "exalted": "its sign of exaltation, so its side of life may grow stronger "
               "with the years",
    "own": "a sign of its own, which tends to make its results dependable "
           "over time",
    "friend": "a friend's sign, and friendly ground usually lets a planet keep "
              "its promises",
    "neutral": "a neutral sign, so it neither adds nor takes away, and the "
               "birth chart sets the tone",
    "enemy": "a sign where it has to adapt, which may ask for patience before "
             "things settle",
    "debilitated": "the sign where it is most modest, so practice tends to "
                   "matter more than talent here",
}
CONDITION_WORDS = {
    "strong": "It is strong in your chart, a planet you can lean on.",
    "medium": "Its strength is ordinary: it tends to give what you put in.",
    "weak": "It has less strength of its own, so its matters may need more "
            "time and more help from others.",
}
POINTS_WORDS = {
    "strong": "Things tend to come more easily",
    "average": "Effort and result tend to match",
    "needs more effort": "A little more patience than elsewhere may be needed",
}
# The heading of the D9 section and the title of its drawing in books that do
# not read D9 for marriage.
D9_STAYING = "for staying power"
# "What helps" lines for a section whose own lines are all about another
# topic, so that every section still ends with something to do. They carry
# no topic tag (tests/test_on_topic.py checks this).
GENERAL_HELPS = {
    "lagna": "Start new things in the way that comes naturally to your "
             "rising sign, and let the rest follow from there.",
    "moon": "Notice the moods your Moon star brings, and plan the important "
            "talks for the days you feel settled.",
    "planet": "Give the matters of {planet} steady, regular time rather "
              "than one big effort.",
    "house": "Small, regular steps in matters of {area} tend to add up.",
}
# How the support of a month is called on the absolute scale, for reports
# that still use the levels of topic_timing.py.
LEVEL_TAGS = {"good": "supportive", "steady": "steady", "careful": "slower"}
# How a card of each band looks: stronger, ordinary or quieter for you.
BAND_LOOKS = {"stronger": "good", "ordinary": "steady", "quieter": "careful"}
CONDITION_LOOKS = {"strong": "good", "medium": "steady", "weak": "careful"}
# Numbers at the start of a sentence.
NUMBER_WORDS = {
    1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six",
    7: "Seven",
}
# Numbers inside a sentence.
COUNT_WORDS = {
    1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six",
    7: "seven", 8: "eight", 9: "nine", 10: "ten", 11: "eleven", 12: "twelve",
}


def houses_text(houses: list[int]) -> str:
    """Takes [2, 11]. Gives "2nd and 11th houses"."""
    names = []
    for house in houses:
        names.append(ordinal(house))
    word = "house"
    if len(houses) > 1:
        word = "houses"
    return f"{join_words(names)} {word}"


def names_text(planets: list[str]) -> str:
    """Takes planets. Gives "the Sun, Mars and Venus"."""
    names = []
    for planet in planets:
        names.append(with_the(planet))
    return join_words(names)


def capital(words: str) -> str:
    """Takes words. Gives them with a capital first letter."""
    return words[0].upper() + words[1:]


def points_text(score: float) -> str:
    """Takes a month score such as 0.0, 1.0 or 5.5. Gives "0 points",
    "1 point" or "5.5 points": a whole number without ".0".
    """
    if score == int(score):
        whole = int(score)
        if whole == 1:
            return "1 point"
        return f"{whole} points"
    return f"{score} points"


def level_of_average(average: float) -> str:
    """Takes an average score. Gives "good", "steady" or "careful"."""
    if average >= 5.5:
        return "good"
    if average >= 2.5:
        return "steady"
    return "careful"


# --- The topic filter ------------------------------------------------------
# The meaning tables are written for every reader. A book keeps only the
# sentences whose topic tags it names in topic.keeps (sentence_tags.py), so a
# career book does not talk about the bride and a marriage book does not talk
# about clients.

# A text cut down to one sentence of fewer words than this is left out.
SHORT_LEFTOVER = 8


def keeps_of(facts: dict) -> frozenset:
    """Gives the sentence tags that this book keeps."""
    return frozenset(facts["topic"].keeps)


def kept_texts(facts: dict, texts: list[str]) -> list[str]:
    """Takes table texts. Gives the part of each that fits the book, and
    leaves out a text that has nothing left, or only one short sentence
    (under SHORT_LEFTOVER words) that cannot stand alone, such as "Your own
    turn matters too."
    """
    kept = []
    for text in texts:
        part = pick(text, keeps_of(facts))
        if not part:
            continue
        cut = part != text
        if cut and part.count(". ") == 0 and (
            len(part.split()) < SHORT_LEFTOVER
        ):
            continue
        kept.append(part)
    return kept


def kept_helps(facts: dict, lines: list[str], fallback: str) -> list[str]:
    """Takes "What helps" lines. Gives those that fit the book.

    If none fits, it gives the fallback line, so that a section always says
    what helps.
    """
    kept = []
    for line in lines:
        if fits(line, keeps_of(facts)) and line not in kept:
            kept.append(line)
    if not kept:
        kept.append(fallback)
    return kept


def leans_back(sentence: str) -> bool:
    """True if a sentence starts with a word that leans on the one before it,
    such as "This" or "They" (sentence_tags.BACK_REFERENCES).
    """
    for words in BACK_REFERENCES:
        if sentence == words or sentence.startswith(words + " ") or \
                sentence.startswith(words + ","):
            return True
    return False


# --- Where you start from --------------------------------------------------

def lagna_section(facts: dict) -> dict:
    """Writes about the rising sign and the planet that rules it."""
    lagna = facts["lagna_sign"]
    lord = facts["lagna_lord"]
    house = facts["lagna_lord_house"]
    meaning = LORD_IN_HOUSE[1][house]
    paragraphs = kept_texts(facts, [SIGN_MEANINGS[lagna].lagna])
    paragraphs.append(
        "The lord of the lagna shows where you put yourself to work. Yours "
        f"is {with_the(lord)}, in your {ordinal(house)} house of "
        f"{book_area(facts, house)}."
    )
    paragraphs += kept_texts(facts, [meaning.means])
    return section(
        "lagna", f"Your lagna: {sign_name(lagna)}",
        paragraphs,
        facts=[
            f"Lagna lord {lord} in {facts['all_planets'][lord]['sign']}",
            facts["all_planets"][lord]["condition_text"],
        ],
        rewrite=False,
        found=[
            f"{sign_name(lagna)} was rising in the east when you were born. "
            "All houses of this report are counted from it.",
        ],
        when=facts["lagna_visits"],
        helps=kept_helps(facts, [meaning.helps], GENERAL_HELPS["lagna"]),
    )


def moon_section(facts: dict) -> dict:
    """Writes about the nakshatra, the pada and the sign of the Moon."""
    moon = facts["moon"]
    star = NAKSHATRA_MEANINGS[moon["star"]]
    paragraphs = kept_texts(facts, [
        star.moon, star.padas[moon["pada"] - 1],
        SIGN_MEANINGS[moon["sign"]].moon,
    ])
    paragraphs.append(
        "Your dashas, and with them the dates in this report, are counted "
        "from your Moon star. That is why two people with the same question "
        "can have quite different good years."
    )
    return section(
        "moon", f"Your Moon star: {moon['star']}",
        paragraphs,
        facts=[
            f"Moon in {moon['sign']}, {ordinal(moon['house'])} house",
            f"{moon['star']}: lord {star.lord}, symbol {star.symbol}",
        ],
        rewrite=False,
        found=[
            f"The Moon stood in {moon['star']}, pada {moon['pada']}, in "
            f"{sign_name(moon['sign'])}. In the tradition the star belongs to "
            f"{star.deity}, and its lord is {with_the(star.lord)}.",
        ],
        when=facts["all_planets"][star.lord]["times"],
        helps=kept_helps(facts, [star.helps], GENERAL_HELPS["moon"]),
    )


def foundations_chapter(facts: dict) -> Parts:
    """Writes about the lagna, its lord and the star of the Moon."""
    moon = facts["moon"]
    drawing = stars_scene("moon", facts["stars"], {
        "star": moon["star_index"], "pada": moon["pada"],
        "lord": moon["lord"],
    })
    sections = [lagna_section(facts), moon_section(facts)]
    return chapter(FOUNDATIONS, sections), [drawing]


# --- The planets -----------------------------------------------------------

def best_links(facts: dict, planet: str) -> list[str]:
    """Takes a planet. Gives its links with the topic, the best one first.

    Each goes on after the name: "rules your 10th house of career".
    """
    links = sorted(facts["links"][planet], key=lambda link: -link.points)
    texts = []
    for link in links:
        texts.append(link.text)
    return texts


def why_it_counts(facts: dict, planet: dict) -> str:
    """Takes a planet. Says why it matters for the topic."""
    reasons = best_links(facts, planet["name"])
    if reasons:
        why = (
            f"{start_with_the(planet['name'])} counts for your "
            f"{facts['topic'].name} because it {reasons[0]}"
        )
        if len(reasons) > 1:
            why += f", and because it {reasons[1]}"
        return f"{why}."
    if planet["ruled"]:
        return f"It rules your {houses_text(planet['ruled'])}."
    return f"It rules no sign, so it is read through {planet['sign_lord']}."


def star_words(facts: dict, planet: dict) -> str:
    """Takes a planet. Gives the sentences on its star, or "".

    The star lord and the way of the star are two facts side by side, not
    cause and effect. The way is left out when it does not fit the book. In
    the Rahu and Ketu book ("life lesson") the nodes get their own chapters,
    so their star is not repeated here. When an earlier planet of the book
    stands in the same star, its way has been told there already.
    """
    name = planet["name"]
    if skips_star(facts, name):
        return ""
    star = NAKSHATRA_MEANINGS[planet["star"]]
    for earlier in facts["planets"]:
        if earlier["name"] == name:
            break
        if earlier["star"] == planet["star"] and \
                not skips_star(facts, earlier["name"]):
            return (
                f"{start_with_the(name)} stands in {planet['star']} too, "
                f"whose lord is {with_the(planet['star_lord'])}."
            )
    text = (
        f"{start_with_the(name)} stands in {planet['star']}, whose lord is "
        f"{with_the(planet['star_lord'])}."
    )
    if is_kept(star.way, keeps_of(facts)):
        text += f" The star itself tends to work {star.way}."
    return text


def skips_star(facts: dict, name: str) -> bool:
    """True for Rahu and Ketu in the Rahu and Ketu book ("life lesson"),
    whose own chapters speak about their stars.
    """
    return name in NODES and facts["topic"].name == "life lesson"


def star_and_d9(facts: dict, planet: dict) -> str:
    """Takes a planet. Says what its star and its place in D9 add."""
    name = planet["name"]
    d9_sign = sign_name(planet["d9_sign"])
    if planet["same_sign_in_d9"]:
        d9 = (
            f"In D9, {with_the(name)} keeps the same sign, which is called "
            "vargottama and counts as a quiet strength."
        )
    elif not planet["d9_dignity"]:
        d9 = f"In D9, {with_the(name)} stands in {d9_sign}."
    else:
        d9 = (
            f"In D9, {with_the(name)} moves to {d9_sign}, "
            f"{D9_WORDS[planet['d9_dignity']]}."
        )
    star = star_words(facts, planet)
    if star:
        return f"{star} {d9}"
    return d9


def planet_section(facts: dict, planet: dict) -> dict:
    """Takes one planet of the topic. Gives its section."""
    name = planet["name"]
    house = planet["house"]
    in_house = PLANET_IN_HOUSE[name][house]
    in_sign = PLANET_IN_SIGN[name][planet["sign"]]

    proof = [planet["condition_text"]]
    if planet["dignity_text"]:
        proof.append(f"{name} in {planet['sign']}: {planet['dignity_text']}")
    if planet["retrograde"]:
        proof.append(f"{name} was retrograde at your birth")
    if planet["combust"]:
        proof.append(f"{name} stood close to the Sun (combust)")
    if planet["ruled"]:
        proof.append(f"{name} rules your {houses_text(planet['ruled'])}")
    # pick() keeps every general sentence that stands alone, so on 30 random
    # charts each planet keeps at least one of these texts in every book.
    paragraphs = kept_texts(facts, [in_house.means, in_sign.means])
    paragraphs += company_lines(facts, planet)
    paragraphs.append(star_and_d9(facts, planet))
    helps = kept_helps(
        facts, [in_house.helps, in_sign.helps],
        GENERAL_HELPS["planet"].format(planet=with_the(name)),
    )
    return section(
        f"planet-{name.lower()}", f"{name} in your {ordinal(house)} house",
        paragraphs,
        facts=proof, rewrite=False,
        found=[
            f"{start_with_the(name)} sits in your {ordinal(house)} house of "
            f"{book_area(facts, house)}, in {sign_name(planet['sign'])}, star "
            f"{planet['star']}, pada {planet['pada']}.",
            why_it_counts(facts, planet),
        ],
        when=planet_times(facts, planet),
        helps=helps,
    )


def planet_times(facts: dict, planet: dict) -> list:
    """Gives the dated lines of a planet.

    When no dasha of the planet is left in the 120-year cycle, as for a birth
    before about 1907, it says so and names the best window of the sky.
    """
    if planet["times"]:
        return planet["times"]
    name = start_with_the(planet["name"])
    return [
        f"{name} has no dasha period left in your 120-year cycle. The best "
        f"window comes from the sky alone: {facts['timing'].best.dates}."
    ]


def why_first(facts: dict) -> str:
    """Says why the first planet of the report is the first."""
    topic = facts["topic"]
    if topic.by_points:
        return f"no planet carries more weight for your {topic.name}"
    house = topic.main_house
    return f"it rules your {ordinal(house)} house of {book_area(facts, house)}"


def strength_section(facts: dict) -> dict:
    """Compares the planets of the topic by their strength."""
    names = []
    groups = {"strong": [], "medium": [], "weak": []}
    through = []
    for planet in facts["planets"]:
        names.append(planet["name"])
        if planet["name"] in NODES:
            # Rahu and Ketu have no strength of their own: they are read
            # through the lord of their sign, so they are not called strong.
            lord = planet["sign_lord"]
            through.append(
                f"{start_with_the(planet['name'])} is read through "
                f"{with_the(lord)} "
                f"({facts['all_planets'][lord]['condition']})."
            )
            continue
        groups[planet["condition"]].append(planet["name"])
    parts = []
    for level, words in (
        ("strong", "strong"), ("medium", "in the middle"), ("weak", "weaker"),
    ):
        if groups[level]:
            verb = "is" if len(groups[level]) == 1 else "are"
            parts.append(f"{names_text(groups[level])} {verb} {words}")
    most = max(score["total"] for score in facts["scores"])
    bests = []
    best_texts = []
    for score in facts["scores"]:
        if score["total"] == most:
            bests.append(score["name"])
            best_texts.append(f"{score['name']} {score['total_text']}")
    if len(bests) == 1:
        strongest = f"{with_the(bests[0])} has the most points"
    else:
        strongest = f"{names_text(bests)} share the most points"
    count = len(names)
    carry_words = "planets carry" if count > 1 else "planet carries"
    levels = f"Of these, {join_words(parts)}."
    if count > 1 and len(parts) == 1 and not through:
        # One level for all: "All five are of middle strength", not a list of
        # the same names again.
        level = next(level for level in groups if groups[level])
        alike = {"strong": "strong", "medium": "of middle strength",
                 "weak": "weaker"}[level]
        all_text = "Both" if count == 2 else f"All {COUNT_WORDS[count]}"
        levels = f"{all_text} are {alike}."
    carry = (
        f"{NUMBER_WORDS[count]} {carry_words} most of the weight for your "
        f"{facts['topic'].name}: {names_text(names)}. {levels}"
    )
    if through:
        carry = f"{carry} {' '.join(through)}"
    first = facts["planets"][0]
    return section(
        "planets", "How strong these planets are",
        [
            carry,
            "A strong planet gives its results more easily. A weaker one is "
            "not a bad planet. It tends to work later, or through other "
            "people, and it often teaches a skill that others never learn.",
            f"Of all seven planets in your strength table, {strongest}.",
        ],
        facts=[f"Most strength points: {', '.join(best_texts)}"],
        rewrite=False,
        found=[
            f"{start_with_the(first['name'])} comes first in this report, "
            f"because {why_first(facts)}. "
            f"{CONDITION_WORDS[first['condition']]}",
        ],
        when=first["times"][:1],
        helps=[
            "Give the strong planets the difficult jobs, and give the weaker "
            "ones time and practice.",
        ],
    )


def d9_section(facts: dict) -> tuple[dict, dict]:
    """Writes about the navamsa. Gives the section and its drawing."""
    order = list(DIGNITY_NAMES)  # from exalted down to debilitated
    rows = []
    higher = []
    lower = []
    for planet in facts["planets"]:
        if planet["name"] in NODES:
            continue
        first = planet["dignity"]
        second = planet["d9_dignity"]
        rows.append({
            "name": planet["name"], "first": first, "second": second,
        })
        if first == "moolatrikona":
            first = "own"  # D9 has no moolatrikona, so the two are equal
        if order.index(second) < order.index(first):
            higher.append(planet["name"])
        elif order.index(second) > order.index(first):
            lower.append(planet["name"])

    marriage = facts["topic"].marriage
    paragraphs = []
    if marriage:
        # The D9 lagna is read for marriage. Other books leave it out.
        d9_lagna = SIGN_MEANINGS[facts["d9_lagna"]].d9_lagna
        paragraphs += kept_texts(facts, [d9_lagna])
    paragraphs.append(
        "The navamsa, or D9, divides each sign into nine parts. Tradition "
        "reads it as the fruit of the birth chart: what a planet can keep up "
        "over the years."
    )
    if higher:
        verb = "stands" if len(higher) == 1 else "stand"
        paragraphs.append(
            f"{capital(names_text(higher))} {verb} higher in D9 than at birth. "
            "What feels like work there today may come more easily later."
        )
    if lower:
        verb = "stands" if len(lower) == 1 else "stand"
        paragraphs.append(
            f"{capital(names_text(lower))} {verb} lower there than at birth. "
            "What starts easily in these matters grows deeper with care."
        )
    lagna = sign_name(facts["d9_lagna"])
    heading = f"Your D9 chart: {lagna} rising"
    if not marriage:
        heading = f"Your D9 chart, {D9_STAYING}: {lagna} rising"
    item = section(
        "d9", heading, paragraphs, rewrite=False,
        found=[f"{lagna} is the lagna of your D9 chart."],
        facts=["D9 calculated as in Brihat Parashara Hora Shastra, chapter 6"],
    )
    drawing = slope_scene("d9", "D9", rows)
    if not marriage:
        drawing["title"] = f"{drawing['title']}, {D9_STAYING}"
    return item, drawing


def planets_chapter(facts: dict) -> Parts:
    """Writes about the five planets behind the topic, and about D9."""
    sections = [strength_section(facts)]
    classical = shadbala_section(facts)
    if classical:
        sections.append(classical)
    marked = []
    for planet in facts["planets"]:
        sections.append(planet_section(facts, planet))
        marked.append(planet["name"])
    d9, slope = d9_section(facts)
    sections.append(d9)
    drawings = [strength_scene("planets", facts["scores"], marked), slope]
    title = f"The planets behind your {facts['topic'].name}"
    return chapter(title, sections), drawings


# --- The houses ------------------------------------------------------------

def house_section(facts: dict, house: dict, described: list[str]) -> dict:
    """Takes one house of the topic. Gives its section.

    described are the planets that have been explained already. A planet in
    this house that is new gets a paragraph here and is added to the list.
    """
    number = house["house"]
    name = f"{ordinal(number)} house"
    lord = house["lord"]
    meaning = LORD_IN_HOUSE[number][house["lord_house"]]
    sign = sign_name(house["sign"])

    place = f"in your {ordinal(house['lord_house'])} house"
    if house["lord_house"] == number:
        place = "in this house itself"
    found = [
        f"{sign} is the sign of this house. Its lord, {with_the(lord)}, sits "
        f"{place}.",
    ]
    if house["planets"]:
        verb = "sits" if len(house["planets"]) == 1 else "sit"
        found.append(f"{capital(names_text(house['planets']))} {verb} in it.")
    else:
        found.append(
            f"No planet sits in your {name}, so its lord speaks for it alone."
        )

    keeps = keeps_of(facts)
    paragraphs = [facts["topic"].houses[number]]
    paragraphs += kept_texts(facts, [meaning.means])
    style = SIGN_MEANINGS[house["sign"]].style
    if is_kept(style, keeps):
        paragraphs.append(
            f"With {sign} on your {name}, matters here tend to move in a way "
            f"that is {style}."
        )
    added = 0
    for planet in house["planets"]:
        if planet in described or added == 2:
            continue
        note = pick(PLANET_IN_HOUSE[planet][number].means, keeps)
        if not note:
            continue  # all of it is about another topic
        described.append(planet)
        added += 1
        paragraphs.append(
            f"{start_with_the(planet)} adds its own note to this house. {note}"
        )
    paragraphs += house_company(facts, house)
    words = POINTS_WORDS[house["level"]]
    paragraphs.append(
        "On the old count of helpful points (sarvashtakavarga) your "
        f"{name} has {house['points']}, where 28 is the average: "
        f"{words[0].lower()}{words[1:]} in matters of "
        f"{book_area(facts, number)}."
    )
    proof = [
        f"{ordinal(number)} lord {lord} in {house['lord_sign']}, "
        f"{ordinal(house['lord_house'])} house",
    ]
    if house["aspecting"]:
        proof.append(
            f"Planets that aspect your {name}: {join_words(house['aspecting'])}"
        )
    helps = kept_helps(
        facts, [meaning.helps],
        GENERAL_HELPS["house"].format(area=book_area(facts, number)),
    )
    return section(
        f"house-{number}", f"Your {name}: {book_area(facts, number)}",
        paragraphs, facts=proof, rewrite=False, found=found,
        when=house["visits"], helps=helps,
    )


def best_houses_text(facts: dict) -> str:
    """Names the house of the topic with the most points on the old count,
    or all that share them.
    """
    most = max(house["points"] for house in facts["houses"])
    best = [house["house"] for house in facts["houses"]
            if house["points"] == most]
    if len(best) == 1:
        lead = f"The {ordinal(best[0])} house has the most points among them"
        with_points = f"with {most}"
    else:
        numbers = join_words([ordinal(number) for number in best])
        lead = f"The {numbers} houses share the most points among them"
        with_points = f"with {most} each"
    areas = ", or of ".join(book_area(facts, number) for number in best)
    return (
        f"{lead}, {with_points}. A first step may come most easily there, in "
        f"matters of {areas}."
    )


def houses_chapter(facts: dict) -> Parts:
    """Writes about the houses of the topic."""
    topic = facts["topic"].name
    numbers = list(facts["topic"].houses)
    overview = section(
        "houses", f"The houses that speak about your {topic}",
        [
            "A house is a side of life. Three things colour it: the sign on "
            "it, the planets in it, and the place of its lord. The lord "
            "matters most, because it carries the affairs of its house to "
            "wherever it sits.",
            best_houses_text(facts),
        ],
        rewrite=False,
        found=[f"This report reads your {houses_text(sorted(numbers))}."],
    )
    described = []
    for planet in facts["planets"]:
        described.append(planet["name"])
    sections = [overview]
    rows = []
    for house in facts["houses"]:
        sections.append(house_section(facts, house, described))
        rows.append({
            "from": house["house"], "to": house["lord_house"],
            "lord": house["lord"],
        })
    drawings = [
        houses_scene("houses", facts["points"], numbers),
        lords_scene("houses", rows),
    ]
    return chapter(f"The houses of your {topic}", sections), drawings


# --- WHEN ------------------------------------------------------------------

# How the months are scored and named: the paragraphs that open the chapter.
# One paragraph for each step, so that the chapter does not begin with a block
# of 100 to 200 words. A report with rules of its own passes its own.
HOW_SCORED = (
    "Each month gets a score from 0 to 10. Up to five points come from how "
    "closely the two running dasha planets are linked with this topic, and up "
    "to two from their strength. Jupiter and Saturn in the sky add or take "
    "away the rest.",
    HOW_NAMED,
)
# A text and what follows it are one paragraph up to this many words. Past
# it, what follows begins a paragraph of its own. The book says there how
# far the strongest stretch leads, and names an earlier stretch that scores
# almost as high: a reader should not have to find that at the end of 150
# words.
LONGEST_JOINED = 70
# What follows stays with its text in any case if it is shorter than this.
SHORTEST_OWN = 20


def in_paragraphs(text: str, more: str) -> list[str]:
    """Takes a text and what follows it, or "". Gives them as one paragraph,
    or as two if one would be too long."""
    if not more:
        return [text]
    joined = f"{text} {more}"
    short = len(joined.split()) <= LONGEST_JOINED
    if short or len(more.split()) < SHORTEST_OWN:
        return [joined]
    return [text, more]


def window_lords(facts: dict, stretch) -> str:
    """Takes a window. Says whose antardashas run in it, such as "the
    antardasha of Venus within Saturn and then the start of your Rahu
    mahadasha (Rahu in Rahu)".

    The first antardasha of a mahadasha that begins inside the months is
    named as the start of that mahadasha. Gives "" if none runs, because
    the 120-year cycle of dashas is over.
    """
    last = stretch.first + stretch.length - 1
    names = []
    for row in facts["antardashas"]:
        if row["last"] < stretch.first or row["first"] > last:
            continue
        lord = row["lord"]
        if row["maha"] == lord and not row["runs_now"]:
            name = f"the start of your {lord} mahadasha ({lord} in {lord})"
        elif row["maha"] == lord:
            name = f"the antardasha of {with_the(lord)} in its own mahadasha"
        else:
            name = (
                f"the antardasha of {with_the(lord)} within "
                f"{with_the(row['maha'])}"
            )
        names.append(name)
    return " and then ".join(names)


# What each window paragraph says when no antardasha runs in it. The
# sentences differ, so that the report does not say one thing three times.
NO_LORDS = {
    "strongest": "no antardasha runs in it, because your 120-year cycle of "
                 "dashas is complete by then.",
    "another": "the 120-year cycle of dashas has ended by then, so no "
               "antardasha runs.",
    "quiet": "it falls after the end of your 120-year dasha cycle, so no "
             "antardasha runs.",
    "least": "it falls after the end of your 120-year dasha cycle, so no "
             "antardasha runs.",
}
# How the sky sentence of each window begins, so that no two are alike.
SKY_OPENERS = {
    "strongest": "In these months", "another": "In that stretch",
    "quiet": "During that time", "least": "During that time",
}
# Where a slow planet stands from the Moon (book_facts.HELPFUL_FROM_MOON).
PLACE_WORDS = {
    "helps": "a helpful place", "neutral": "a neutral place",
    "slows": "a slower place",
}


def window_dashas(facts: dict, role: dict) -> str:
    """Takes a window role. Gives the first sentence of its paragraph,
    which names its antardashas.
    """
    lords = window_lords(facts, role["stretch"])
    stretch = role["stretch"]
    named = f"{role['name']}, {from_to(stretch.start, stretch.end)}"
    if not lords:
        return f"{named}: {NO_LORDS[role['role']]}"
    return f"{named}: it falls in {lords}."


def stays_in(facts: dict, stretch, planet: str) -> list[dict]:
    """Takes a window and a slow planet. Gives its stays in that window.

    A stay of less than a week at the edge does not count.
    """
    end = stretch.first + stretch.length
    found = []
    for stay in facts["slow"][planet]:
        if stay["to"] <= stretch.first + 0.2 or stay["from"] >= end - 0.2:
            continue
        found.append(stay)
    return found


def place_words(stays: list[dict], seen_from: str = "") -> str:
    """Takes the stays of one planet in a window, and words such as " from
    your Moon". Gives "a helpful place from your Moon", with "for part of the
    time" after it if its place changes.
    """
    effects = []
    for stay in stays:
        if stay["effect"] not in effects:
            effects.append(stay["effect"])
    if not effects:
        return PLACE_WORDS["neutral"] + seen_from
    if len(effects) == 1:
        return PLACE_WORDS[effects[0]] + seen_from
    main = "helps" if "helps" in effects else "slows"
    return f"{PLACE_WORDS[main]}{seen_from} for part of the time"


def window_sky(facts: dict, role: dict) -> str:
    """Takes a window role. Says in plain words where Jupiter and Saturn
    stand from the Moon in it. It describes the sky only: it does not say
    where the score of the window comes from.
    """
    stretch = role["stretch"]
    jupiter = place_words(
        stays_in(facts, stretch, "Jupiter"), " from your Moon"
    )
    saturn = place_words(stays_in(facts, stretch, "Saturn"))
    return (
        f"{SKY_OPENERS[role['role']]} Jupiter is in {jupiter}, "
        f"and Saturn is in {saturn}."
    )


def window_sky_proof(facts: dict, role: dict) -> str:
    """Takes a window role. Gives the houses from the Moon behind the plain
    sky sentence, for the "From your chart" box.
    """
    parts = []
    for planet in ("Jupiter", "Saturn"):
        places = []
        for stay in stays_in(facts, role["stretch"], planet):
            place = f"the {ordinal(stay['from_moon'])}"
            if place not in places:
                places.append(place)
        if not places:
            continue
        parts.append(f"{planet} in {' and then '.join(places)}")
    return (
        f"{role['name']}: counted from your Moon, {join_words(parts)} house"
    )


def window_tips(facts: dict) -> list[str]:
    """Takes the facts. Gives two tips that fit today.

    A strongest stretch that began this month or before is open. One that
    begins next month is near. One more than NEAR_MONTHS away gets the far
    tip (timing_words.far_tip_text): "Nothing here asks you to wait" only
    when a good stretch opens within WAIT_FREE_MONTHS, else the nearest good
    stretch with the months to get ready, or the line about the next twelve
    months alone. The months are compared, not the place in the list,
    because some reports begin their list with next month.
    """
    timing = facts["timing"]
    names = facts["topic"].names
    best = timing.best
    months_away = best.start - facts["today"]
    if months_away <= 0:
        first_tip = names.open_tip
    elif months_away == 1:
        first_tip = names.near_tip.format(start=best.start)
    elif months_away <= NEAR_MONTHS:
        first_tip = names.middle_tip.format(start=best.start)
    else:
        line = next_year_line(timing, facts["today"], facts, names)
        first_tip = far_tip_text(timing, facts["today"], names, line)
    return [
        first_tip,
        "Use the quieter months to get ready. A stretch of support helps most "
        "with what is already prepared.",
    ]


def band_phrase(facts: dict, score: float) -> str:
    """Takes a month score. Gives "one of your stronger months", "an
    ordinary month for you" or "one of your quieter months".
    """
    timing = facts["timing"]
    words = facts["topic"].names.bands
    band = band_of(timing, score)
    if band == "ordinary":
        return f"an {words['ordinary']} month for you"
    return f"one of your {words[band]} months"


def today_line(facts: dict) -> str:
    """Takes the facts. Gives the sentence about today, in band words.

    Some reports begin their months with next month. Then this month has no
    score, and the sentence names the first month of the report instead.
    """
    timing = facts["timing"]
    this_month = timing.find(facts["today"])
    if this_month is None:
        first = timing.months[0]
        return (
            f"Today is {facts['today_text']}. The months of this report "
            f"begin with {first.month}, {band_phrase(facts, first.score)}."
        )
    return (
        f"Today is {facts['today_text']}. {this_month.month} is "
        f"{band_phrase(facts, this_month.score)}."
    )


def strongest_text(facts: dict, role: dict) -> str:
    """Takes the role of the strongest stretch. Gives what is said about its
    lead: the span in which support stays close to its highest, a separate
    stretch that comes close, or that nothing comes close.
    """
    timing = facts["timing"]
    best = timing.best
    low, high = span_places(timing)
    texts = []
    if span_is_wider(timing):
        lead = "scores highest, by a small margin."
        if ties_in_span(timing, low, high):
            # Of equal stretches the earliest is the strongest one.
            lead = (
                "is the first of the six-month stretches that share the "
                "highest score."
            )
        texts.append(
            f"From {timing.months[low].month} to {timing.months[high].month} "
            f"support stays close to its highest. Within it, {best.dates} "
            f"{lead}"
        )
    close = []
    higher = []
    for rival in rivals(timing):
        if overlaps(rival.first, rival.length, low, high):
            continue
        if beats_best(timing, rival):
            higher.append(rival.dates)
        else:
            close.append(rival)
    names = facts["topic"].names
    if len(higher) == 1:
        texts.append(names.higher_rival.format(dates=higher[0]))
    elif higher:
        # One sentence for all of them, not the same sentence three times.
        texts.append(names.higher_rivals.format(dates=join_words(higher)))
    if close:
        texts.append(as_high_line(
            timing, close, lambda one: from_to(one.start, one.end)
        ))
        # Of the stretches just named, the first that comes before the
        # strongest one (they are in date order).
        sooner = None
        if close[0].first < best.first:
            sooner = close[0]
        note = note_on(sooner, close, short=True)
        if note:
            texts.append(note)
    if lead_is_clear(timing) and span_is_wider(timing):
        # The span already says that nearby months come close.
        texts.append("No six months outside this span come close to it.")
    elif lead_is_clear(timing):
        texts.append("No other six months in these years come close to it.")
    return " ".join(texts)


def window_found(facts: dict, role: dict) -> str:
    """Takes a window role. Gives its line for the "What we found" box, with
    the age at its start and its average on our scale.
    """
    stretch = role["stretch"]
    age = age_text(facts, stretch.start)
    age_part = f", from {age}" if age else ""
    average = number_text(average_of(facts["timing"], stretch))
    part = ""
    if is_quiet_second(role):
        # The box says of what kind these months are, like the chapter.
        names = facts["topic"].names
        part = f", {names.quiet_part.format(band=names.bands['quieter'])}"
    return (
        f"{full_name(role)}: {stretch.dates}{age_part}; average {average} "
        f"of 10{part}."
    )


def windows_section(facts: dict, how: tuple[str, ...]) -> dict:
    """Names the windows in date order, the span near the top, the coming
    year and today, in the words of timing_words.py.
    """
    timing = facts["timing"]
    topic = facts["topic"]
    names = topic.names
    roles = window_roles(timing, names)
    proof = []
    for row in facts["running"][:2]:
        links = best_links(facts, row["lord"])
        link = links[0] if links else no_link_words(facts, row["lord"])
        proof.append(f"{row['lord']}, {row['name'].lower()} lord now, {link}")

    low, high = score_range(timing)
    paragraphs = list(how)
    found = [
        f"Your months run from {number_text(low)} to {number_text(high)} on "
        "our 0 to 10 scale.",
    ]
    when = []
    for role in roles:
        text = window_dashas(facts, role)
        # A topic whose score reads the slow planets its own way leaves out
        # where they stand from the Moon (Topic.moon_sky).
        if topic.moon_sky:
            text = f"{text} {window_sky(facts, role)}"
        lead = ""
        if role["role"] == "strongest":
            lead = strongest_text(facts, role)
        elif role["role"] == "quiet":
            text += " Such months suit preparing, repairing and finishing."
        elif role["role"] == "least":
            line = role.get("line")
            if not line:
                line = "Even these months are ordinary for you."
            text += f" {line}"
        # What the table of all months says of the months of this window.
        inside = inside_line(timing, role, names)
        if inside:
            text = f"{text} {inside}"
        paragraphs += in_paragraphs(text, lead)
        found.append(window_found(facts, role))
        when.append(f"{role['name']} from {role['stretch'].dates}.")
        if topic.moon_sky:
            proof.append(window_sky_proof(facts, role))
    if span_is_wider(timing):
        first, last = span_places(timing)
        when.append(
            f"Support stays close to its highest from "
            f"{timing.months[first].month} to {timing.months[last].month}."
        )
    for line in (low_support_line(timing, names), edge_line(timing)):
        if line:
            paragraphs.append(line)
    tips = window_tips(facts)
    year_line = next_year_line(timing, facts["today"], facts, names)
    if (year_line not in tips[0]
            and not nearest_is_listed(timing, facts["today"], roles)):
        when.append(year_line)
    when.extend(maha_change_lines(facts))
    found.append(today_line(facts))
    return section(
        "when",
        f"{names.heading.format(topic=topic.name)} until "
        f"{timing.months[-1].month}",
        paragraphs, facts=proof, rewrite=False, found=found, when=when,
        helps=tips,
    )


def now_section(facts: dict) -> dict:
    """Writes about the three dashas that run today."""
    topic = facts["topic"]
    if not facts["running"]:
        return section(
            "when-now", "The periods you are in now",
            ["The Vimshottari cycle covers 120 years. Yours is complete, so "
             "only the planets in the sky are read from here on."],
            rewrite=False,
        )
    cards = []
    described = []
    for row in facts["running"]:
        lord = row["lord"]
        paragraphs = [topic.roles[lord].long]
        if lord in described:
            paragraphs = [
                f"{start_with_the(lord)} rules the {row['name'].lower()} too, "
                "so its theme comes even closer to daily life."
            ]
        described.append(lord)
        condition = facts["all_planets"][lord]["condition"]
        cards.append(card(
            f"{row['name']} of {with_the(lord)}", paragraphs,
            tag=f"until {row['end']}", planet=lord,
            look=CONDITION_LOOKS[condition],
        ))
    rows = []
    for part in facts["pratyantars"]:
        rows.append([
            f"{part['start_text']} to {part['end_text']}", part["lord"],
            topic.roles[part["lord"]].short,
        ])
    first = facts["running"][0]
    last = facts["running"][-1]
    return section(
        "when-now", "The periods you are in now",
        [
            "Vimshottari time works like a clock with three hands. The "
            "mahadasha is the slow hand and sets the chapter of life. The "
            "antardasha is the theme of these months or years. The "
            "pratyantardasha shows what is close at hand.",
            "The table shows this short period and the ones that come next. "
            "They are handy for planning, because each has its own flavour.",
        ],
        table={"head": ["Dates", "Planet", f"For your {topic.name}"],
               "rows": rows},
        rewrite=False, cards=cards,
        found=[running_maha_text(first, facts["born"])],
        when=[
            f"The next change is on {last['end']}, when the "
            f"{last['name'].lower()} of {with_the(last['lord'])} ends.",
        ],
    )


def running_maha_text(maha: dict, born: date) -> str:
    """Says from when to when the mahadasha runs. The first one of a life was
    running before the birth, so it has no first day here.
    """
    lord = with_the(maha["lord"])
    if maha["start"] == f"{born.day} {born:%B %Y}":
        return (
            f"You were born in the mahadasha of {lord}, and it still runs. "
            f"It ends on {maha['end']}."
        )
    return (
        f"You are in the mahadasha of {lord}, which began on "
        f"{maha['start']} and ends on {maha['end']}."
    )


def next_section(facts: dict) -> dict:
    """Lists the antardashas of the coming years."""
    topic = facts["topic"]
    if not facts["antardashas"]:
        return section(
            "when-next", "The changes ahead",
            ["No further dasha changes fall into these years."], rewrite=False,
        )
    shown = []
    for row in facts["running"]:
        shown.append(row["lord"])
    rows = []
    cards = []
    when = []
    words = topic.names.bands
    for row in facts["antardashas"]:
        band = band_of(facts["timing"], row["mean"])
        rows.append([
            f"{row['start']} to {row['end']}",
            f"{row['lord']} in {row['maha']}", words[band],
            topic.roles[row["lord"]].short,
        ])
        if not row["runs_now"] and len(when) < 3:
            when.append(
                f"The antardasha of {with_the(row['lord'])} begins on "
                f"{row['start']}."
            )
        if row["lord"] in shown or len(cards) == 3:
            continue
        shown.append(row["lord"])
        cards.append(card(
            f"Antardasha of {with_the(row['lord'])}", [topic.roles[row["lord"]].long],
            tag=f"from {row['start']}", planet=row["lord"],
            look=BAND_LOOKS[band_of(facts["timing"], row["mean"])],
        ))
    return section(
        "when-next", "The changes ahead",
        [
            "When one antardasha ends and the next begins, the tone of life "
            "often changes within a few weeks. These are the changes ahead of "
            "you. \"Support\" compares the months of each period with "
            f"your other months: {words['stronger']}, {words['ordinary']} or "
            f"{words['quieter']} for you.",
        ],
        table={"head": ["Dates", "Planets", "Support",
                        f"For your {topic.name}"], "rows": rows},
        rewrite=False, cards=cards, when=when,
    )


EFFECT_TAGS = {
    "helps": ("helpful", "good"), "neutral": ("neutral", "steady"),
    "slows": ("patient", "careful"),
}
# A slow-planet card whose kept notes have fewer words than this gets a
# neutral note on the pace of its stay (books that keep general text). Each
# effect has four notes, used in turn, so that no sentence repeats often.
FEWEST_STAY_WORDS = 12
STAY_PACE = {
    "helps": (
        "A stay that tends to make outward steps easier. It suits showing "
        "what is ready.",
        "This stay tends to open doors a little wider. Plans that are ready "
        "can be shown now.",
        "A stay that tends to bring a kinder wind. First steps often meet "
        "less resistance in it.",
        "This stay tends to make contact with others easier. It is a fair "
        "time to step forward.",
    ),
    "neutral": (
        "A stay that sets the background more than the pace. Plans tend to "
        "carry on much as before.",
        "This stay neither speeds things up nor slows them down. Ordinary "
        "effort tends to carry them.",
        "A stay with a mild, even effect. The dasha periods set the tone "
        "more than this movement.",
        "This stay mostly keeps to the background. Steady habits tend to "
        "matter more than its timing.",
    ),
    "slows": (
        "A stay that rewards steady, well-prepared steps more than speed. "
        "What is done carefully now tends to last.",
        "This stay tends to ask for patience. Checking details twice "
        "usually saves time later.",
        "A stay in which things may move more slowly. A plan with some room "
        "in it tends to fit it best.",
        "This stay favours finishing over starting. Small, regular steps "
        "tend to carry further than big ones.",
    ),
}


def stay_dates(stay: dict) -> str:
    """Takes a stay of a slow planet. Gives its dates as a short sentence.

    Where it begins before the months of the report or ends after them, that
    date is not known here.
    """
    if stay["starts_before"] and stay["ends_after"]:
        return "It stays there through all the months of this report."
    if stay["starts_before"]:
        return f"It stays there until {stay['end']}."
    if stay["ends_after"]:
        return f"It is there from {stay['start']} on."
    return f"It is there from {stay['start']} to {stay['end']}."


def overlapping_stays(facts: dict, stretch) -> list[tuple[str, dict]]:
    """Takes a window. Gives (planet, stay) for each stay of the four slow
    planets in it that is not over, in the order Jupiter, Saturn, Rahu, Ketu.
    """
    found = []
    for planet in facts["slow"]:
        for stay in stays_in(facts, stretch, planet):
            if not stay["is_over"]:
                found.append((planet, stay))
    return found


def bridge_lines(facts: dict) -> list[str]:
    """Gives one sentence for each named window that the slow planets pass
    through: which stays overlap it, and what they say about the pace.

    It is written once here, not on every card, and it does not say where
    the score of a window comes from.
    """
    lines = []
    for role in window_roles(facts["timing"], facts["topic"].names):
        stays = overlapping_stays(facts, role["stretch"])
        if not stays or role["role"] == "another":
            continue
        named = stays_text(stays)
        stretch = role["stretch"]
        if role["role"] == "strongest":
            lines.append(
                f"Your {role['name'].lower()}, {stretch.dates}, overlaps "
                f"these stays: {named}. The stays describe the pace: start "
                "steadily, with paperwork done early."
            )
        else:
            lines.append(
                f"The {role['name'].lower()}, {stretch.dates}, falls in the "
                f"time of {named}: a time to finish what is open and to "
                "prepare."
            )
    return lines


def stays_text(stays: list[tuple[str, dict]]) -> str:
    """Takes (planet, stay) pairs. Gives them grouped by planet: "Jupiter in
    Leo and then Karka (Cancer), Saturn in Pisces and Rahu in Capricorn".
    """
    signs = {}
    for planet, stay in stays:
        name = sign_name(stay["name"])
        signs.setdefault(planet, [])
        if name not in signs[planet]:
            signs[planet].append(name)
    parts = []
    for planet, names in signs.items():
        parts.append(f"{planet} in {' and then '.join(names)}")
    return join_words(parts)


def shown_stays(facts: dict, planet: str, stays: list[dict]) -> list[dict]:
    """Takes a slow planet and its stays. Gives those that get a card.

    A stay that is over never gets one. The planet's place now gets one, and
    for Jupiter and Saturn their next sign too. Every stay that overlaps the
    strongest stretch is always shown.
    """
    waiting = []
    for stay in stays:
        if not stay["is_over"]:
            waiting.append(stay)
    most = 2 if planet in ("Jupiter", "Saturn") else 1
    best = facts["timing"].best
    in_best = []
    for stay in stays_in(facts, best, planet):
        if not stay["is_over"]:
            in_best.append(stay)
    shown = []
    seen = []
    for stay in waiting:
        if stay in in_best:
            shown.append(stay)
            if stay["sign"] not in seen:
                seen.append(stay["sign"])
            continue
        if stay["sign"] in seen or len(seen) >= most:
            continue
        seen.append(stay["sign"])
        shown.append(stay)
    return shown


def sky_section(facts: dict) -> dict:
    """Writes about Jupiter, Saturn, Rahu and Ketu in the sky."""
    cards = []
    found = []
    when = []
    paced = []  # the effects whose pace notes are used, in order
    for planet, stays in facts["slow"].items():
        waiting = []
        for stay in stays:
            if not stay["is_over"]:
                waiting.append(stay)
        now = waiting[0]
        found.append(
            f"{planet} is in {sign_name(now['name'])}: the "
            f"{ordinal(now['from_moon'])} house from your Moon and the "
            f"{ordinal(now['from_lagna'])} from your lagna."
        )
        carded = []
        for stay in shown_stays(facts, planet, stays):
            if stay["sign"] in carded:
                continue  # a return to the same sign shares its card
            carded.append(stay["sign"])
            meaning = FROM_MOON[planet][stay["from_moon"]]
            word, look = EFFECT_TAGS[stay["effect"]]
            texts = [stay_dates(stay)]
            meanings = kept_texts(facts, [
                meaning.means, FROM_LAGNA[planet][stay["from_lagna"]],
            ])
            if len(" ".join(meanings).split()) < FEWEST_STAY_WORDS:
                # Both notes are about another topic, or little is left of
                # them: a neutral note on the pace of the stay, from its
                # effect, so that the card never looks unfinished.
                notes = STAY_PACE[stay["effect"]]
                used = paced.count(stay["effect"])
                paced.append(stay["effect"])
                meanings.append(notes[used % len(notes)])
            texts += meanings
            helps = []
            if fits(meaning.helps, keeps_of(facts)):
                helps.append(meaning.helps)
            cards.append(card(
                f"{planet} in {sign_name(stay['name'])}", texts,
                tag=word, look=look, planet=planet,
                lists=[("What helps", helps)],
            ))
        for stay in waiting[1:3]:
            # Facts of a report made before 30 December 2026 lack the words.
            words = stay.get("words", "enters")
            when.append(
                f"{planet} {words} {sign_name(stay['name'])} on "
                f"{stay['start']}, the {ordinal(stay['from_moon'])} from your "
                "Moon."
            )
    return section(
        "when-sky", "Jupiter, Saturn, Rahu and Ketu in your sky",
        [
            "These four move slowly, so they colour whole seasons. Their place "
            "is counted twice: from your Moon, which shows how a time feels, "
            "and from your lagna, which shows the side of life it touches.",
            "A planet sometimes turns back into the sign it has just left. "
            "That is why one sign can appear with two dates.",
            *bridge_lines(facts),
        ],
        facts=[
            "Counted from the Moon as in Phaladeepika, chapter 26",
            "Dates calculated with Swiss Ephemeris for the time zone of your "
            "birth place",
        ],
        rewrite=False, cards=cards, found=found, when=when,
    )


def mahadasha_marks(facts: dict) -> list[dict]:
    """Gives the new mahadashas for the timeline drawing: {"lord", "place"},
    where place is the month in the list of months.
    """
    marks = []
    first = facts["timing"].months[0].month
    for change in facts.get("maha_changes", []):
        marks.append({"lord": change["lord"], "place": change["month"] - first})
    return marks


def when_chapter(facts: dict, how: tuple[str, ...] = HOW_SCORED) -> Parts:
    """Writes all about dates. how explains the score of the months, a
    paragraph for each step.

    A topic with sky=False has no section and no drawing about the slow
    planets, because its own scores count them already.
    """
    timing = facts["timing"]
    topic = facts["topic"]
    sections = [windows_section(facts, how)]
    for item in (support_section(facts), clock_section(facts)):
        if item is not None:
            sections.append(item)
    sections += [now_section(facts), next_section(facts)]
    if topic.sky:
        sections.append(sky_section(facts))
    drawings = [timeline_scene(
        "when", topic.name, timing, facts["antardashas"], facts["today"],
        roles=window_roles(timing, topic.names), bands=bands(timing),
        marks=mahadasha_marks(facts), names=topic.names,
    )]
    if facts["running"]:
        drawings.append(ladder_scene("when-now", facts["running"]))
    if topic.sky:
        rows = []
        for planet, stays in facts["slow"].items():
            track = []
            for stay in stays:
                track.append({
                    "from": stay["from"], "to": stay["to"],
                    "sign": stay["sign"], "effect": stay["effect"],
                    "words": f"{planet} in {sign_name(stay['name'])} from "
                             f"{stay['start']} to {stay['end']}",
                })
            rows.append({"planet": planet, "stays": track})
        drawings.append(tracks_scene(
            "when-sky", len(timing.months), timing.months[0].month, rows
        ))
    return chapter(WHEN, sections), drawings


# --- The year ahead --------------------------------------------------------

def passing_words(facts: dict, planet: str, house: int) -> str:
    """Takes a planet and the house it enters. Gives what that tends to
    bring, for a month card.

    The book's own words come first (topic.passing). The shared words of
    the Sun, Mercury, Venus and Mars may be about another topic ("a lighter
    time for romance"), so a book keeps them only when they fit it, and
    otherwise the line names the side of life. The same goes for the
    shared words of Jupiter and Saturn (SLOW_PASSING). Rahu and Ketu have
    no table, so their line names the side of life.
    """
    own = facts["topic"].passing.get(planet, {}).get(house)
    if own:
        return own
    slow = SLOW_PASSING.get(planet, {}).get(house)
    if slow and fits(slow, keeps_of(facts)):
        return slow
    if planet not in PASSING:
        return f"its slow work turns to {book_area(facts, house)}"
    if fits(PASSING[planet][house], keeps_of(facts)):
        return PASSING[planet][house]
    return f"its work turns to {book_area(facts, house)}"


def longer_period(item: dict) -> str:
    """Takes the day on which a pratyantardasha begins. Gives "mahadasha" or
    "antardasha" if that longer period begins on the same day, or "".

    An antardasha opens with the pratyantardasha of its own lord, and a
    mahadasha with the antardasha of its own lord. The month card said "a
    short period of the Sun begins" on the day the Sun's antardasha of six
    months began (30 December 2026).
    """
    planet = item["planet"]
    if item.get("antar") != planet:
        return ""
    if item.get("maha") == planet:
        return "mahadasha"
    return "antardasha"


def date_line(facts: dict, item: dict) -> str:
    """Takes a day that matters. Gives it as one line."""
    date = item["date"]
    if item["kind"] == "dasha":
        role = facts["topic"].roles[item["planet"]].short
        longer = longer_period(item)
        if longer:
            return (
                f"{date}, the {longer} of {with_the(item['planet'])} begins, "
                f"with a short period of its own first: {role}."
            )
        return (
            f"{date}, a short period of {with_the(item['planet'])} "
            f"(pratyantardasha) begins: {role}."
        )
    place = f"{sign_name(item['sign'])}, your {ordinal(item['house'])} house"
    if item["kind"] == "moon":
        words = "a day when results tend to show"
        if item["moon"] == "new moon":
            words = "a quiet point to begin something small"
        return (
            f"{date}, {item['moon']} in {place}: {words} in matters of "
            f"{book_area(facts, item['house'])}."
        )
    planet = item["planet"]
    subject = with_the(planet)
    words = passing_words(facts, planet, item["house"])
    if item["kind"] == "turns":
        if item["backwards"]:
            return (
                f"{date}, {subject} turns retrograde in {place}: a time to "
                "check and revise."
            )
        return (
            f"{date}, {subject} moves forward again in {place}: what was held "
            "up may start to move."
        )
    return f"{date}, {subject} {item['words']} {place}: {words}."


def stretch_part(facts: dict, month) -> str:
    """Takes a month. Gives "in your strongest stretch" or "in your nearest
    good stretch" (names.nearest) if it belongs to one, else "". It goes into the tag of the
    card, so that it is not one more repeated sentence.
    """
    timing = facts["timing"]
    names = facts["topic"].names
    best = timing.best
    if 0 <= month - best.start <= best.end - best.start:
        return f"in your {names.strongest.lower()}"
    near = nearest_stretch(timing, facts["today"])
    if near is not None and 0 <= month - near.start <= near.end - near.start:
        # The same name as in the key point and the tips (names.nearest).
        return f"in your {names.nearest}"
    return ""


def antardasha_words(row: dict) -> str:
    """Takes a month. Gives ", in the antardasha of Venus" or ""."""
    if not row["lords"]:
        return ""
    return f", in the antardasha of {with_the(row['lords'][1])}"


def card_before(facts: dict, row: dict) -> dict:
    """Takes a month. Gives what the card of the next one compares with."""
    return {
        "month": row["month"], "score": row["score"],
        "band": band_of(facts["timing"], row["score"]),
        "dasha": antardasha_words(row),
    }


def month_card(facts: dict, row: dict, before: dict | None = None) -> dict:
    """Takes one of the twelve months. Gives its card.

    The card opens with the band of the month for this person, then the
    Sun's house and the theme of that house. A quieter month uses the quiet
    theme and things to prepare, and a stronger month the strong theme, if
    the topic has them. A report's own
    dates (facts["extra_dates"]) come first under "Dates that matter".
    """
    topic = facts["topic"]
    names = topic.names
    month = row["month"]
    band = band_of(facts["timing"], row["score"])
    theme = topic.months[row["house"]]
    dasha = antardasha_words(row)
    paragraphs = [month_lead(names, row, band, dasha, before)]
    text = theme.theme
    tries = list(theme.move)
    if band == "quieter":
        text = theme.quiet or text
        tries = list(theme.quiet_try) or tries
    elif band == "stronger":
        text = theme.strong or text
    if not text.startswith("The Sun"):
        paragraphs.append(
            f"The Sun enters your {ordinal(row['house'])} house this month."
        )
    paragraphs.append(text)
    dates = list(facts.get("extra_dates", {}).get(month, []))
    for item in row["dates"]:
        dates.append(date_line(facts, item))
    if not dates:
        dates.append(
            f"The marked days of {month} fall before today, "
            f"{facts['today_text']}; the next ones are under {month + 1}."
        )
    tag = names.bands[band]
    part = stretch_part(facts, month)
    # A stretch can hold a quieter month at its edge. "Quieter, in your
    # strongest stretch" would only confuse there.
    if part and band != "quieter":
        tag = f"{tag}, {part}"
    return card(
        str(month), paragraphs, tag=tag, look=BAND_LOOKS[band],
        lists=[
            ("Try this", tries), ("Watch", list(theme.watch)),
            ("Dates that matter", dates),
        ],
    )


def month_names(rows: list[dict]) -> str:
    """Takes rows of the year. Gives their months as words."""
    return months_text([row["month"] for row in rows])


def year_compare(facts: dict, rows: list[dict]) -> tuple[str, list[str]]:
    """Takes the twelve months. Gives the sentence that compares them and
    the lines for "When it matters". Months of equal support are named
    together, never as if one of them stood alone.
    """
    topic = facts["topic"].name
    most = max(row["score"] for row in rows)
    least = min(row["score"] for row in rows)
    if most == least:
        return (
            f"All twelve months have the same support for your {topic}, so "
            "the themes below matter more than the numbers.",
            [f"Equal support from {rows[0]['month']} to {rows[-1]['month']}."],
        )
    tops = [row for row in rows if row["score"] == most]
    lows = [row for row in rows if row["score"] == least]
    verb = "has" if len(tops) == 1 else "share"
    compare = (
        f"Of these twelve months, {month_names(tops)} {verb} the most "
        f"support for your {topic}, and {month_names(lows)} the least."
    )
    if len(tops) == 1:
        when = [f"Most support: {month_names(tops)}."]
    else:
        when = [f"Most support, shared: {month_names(tops)}."]
    if len(lows) == 1:
        when.append(f"Least support: {month_names(lows)}.")
    else:
        when.append(f"Least support, shared: {month_names(lows)}.")
    return compare, when


def band_count_line(facts: dict, rows: list[dict]) -> str:
    """Says how many of the twelve months are stronger, ordinary and
    quieter, measured against all the months of the report.
    """
    timing = facts["timing"]
    words = facts["topic"].names.bands
    counts = {"stronger": 0, "ordinary": 0, "quieter": 0}
    for row in rows:
        counts[band_of(timing, row["score"])] += 1
    for band, count in counts.items():
        if count == len(rows):
            # One band for all: "all twelve are stronger", never "these
            # twelve are twelve stronger".
            return (
                "Measured against all the months of this report, all "
                f"{COUNT_WORDS[count]} of these months are {words[band]} for "
                "you."
            )
    parts = []
    for band in ("stronger", "ordinary", "quieter"):
        if counts[band]:
            parts.append(f"{COUNT_WORDS[counts[band]]} {words[band]}")
    return (
        "Measured against all the months of this report, these twelve are "
        f"{join_words(parts)} for you."
    )


def scores_line(rows: list[dict]) -> str:
    """Gives the twelve scores as one proof line, with "under 1" for a very
    quiet month as in the running text.
    """
    parts = []
    for row in rows:
        month = row["month"]
        parts.append(
            f"{SHORT_MONTHS[month.month - 1]} {month.year} "
            f"{number_text(row['score'])}"
        )
    return f"Scores on our 0 to 10 scale: {', '.join(parts)}"


def year_chapter(facts: dict) -> Parts:
    """Writes about twelve months, one card for each, from this month on.

    A report that moved the months around its window (year_from) gets the
    title YEAR_AROUND and one sentence that says so.
    """
    topic = facts["topic"].name
    names = facts["topic"].names
    timing = facts["timing"]
    rows = facts["year"]
    compare, when = year_compare(facts, rows)
    drawn = []
    cards = []
    before = None
    for row in rows:
        days = []
        for item in row["dates"]:
            days.append(item["day"])
        drawn.append({
            "month": row["month"], "score": row["score"],
            "level": row["level"], "band": band_of(timing, row["score"]),
            "sign": row["sign"], "days": days,
        })
        cards.append(month_card(facts, row, before))
        before = card_before(facts, row)
    first = rows[0]
    title = YEAR
    paragraphs = [compare, band_count_line(facts, rows)]
    if facts.get("year_from") is not None:
        title = YEAR_AROUND
        paragraphs.insert(0, (
            f"These twelve months are chosen around your "
            f"{names.strongest.lower()}, so they begin in {first['month']} "
            "rather than today."
        ))
    paragraphs.extend([
        "Your score changes when a dasha period or Jupiter or Saturn "
        "changes, so months in one period share a number.",
        "Each month takes its theme from the house that the Sun enters in "
        "it, counted from your lagna. The Sun enters a new sign around the "
        "middle of a month, so the theme grows in the second half and "
        "carries into the next month.",
        "Naming a month by the Sun's house is a modern way of planning. "
        "The days themselves are calculated: sign changes, turns, new and "
        "full moons, and the start of your own short dasha periods.",
    ])
    overview = section(
        "year", f"From {first['month']} to {rows[-1]['month']}", paragraphs,
        facts=[
            f"The Sun enters {SIGNS[first['sign']]} in {first['month']}, your "
            f"{ordinal(first['house'])} house",
            scores_line(rows),
        ],
        rewrite=False, when=when,
        found=[
            f"The Sun passes through all twelve of your houses between "
            f"{first['month']} and {rows[-1]['month']}.",
        ],
        helps=[
            "Choose one theme for each quarter. Twelve plans at once are no "
            "plan.",
        ],
    )
    months = section(
        "year-months", "Month by month", [], rewrite=False, cards=cards
    )
    drawing = year_scene("year", topic, drawn, names)
    plan = plan_section(facts)
    parts = [overview, months]
    if plan is not None:
        parts.insert(1, plan)
    return chapter(title, parts), [drawing]


def shared_chapters(
    facts: dict, how: tuple[str, ...] = HOW_SCORED
) -> tuple[dict[str, list[dict]], list[dict]]:
    """Takes the facts. Gives all chapters by name, and all their drawings.

    The names are "foundations", "planets", "houses", "when", "year" and
    "questions". how explains the score of the months, a paragraph for each
    step, if a report has its own rules for it.
    """
    chapters = {}
    drawings = []
    chapters["foundations"], more = foundations_chapter(facts)
    drawings += more
    chapters["planets"], more = planets_chapter(facts)
    drawings += more
    chapters["houses"], more = houses_chapter(facts)
    drawings += more
    chapters["when"], more = when_chapter(facts, how)
    drawings += more
    chapters["year"], more = year_chapter(facts)
    drawings += more
    chapters["questions"] = questions_chapter(facts)
    return chapters, drawings
