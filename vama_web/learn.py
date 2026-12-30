# SPDX-License-Identifier: AGPL-3.0-or-later
"""Learning pages for search: one page for each entry of the meaning tables.

/learn                          the index of the seven groups
/learn/planets-in-houses        one group, with links to all its pages
/learn/jupiter-in-7th-house     one page

Every page is built from the tables in vama/meanings, which the paid reports
use as well, but for the dashas. Six tables make pages:

planet_in_house   108 pages, such as "Jupiter in the 7th house"
planet_in_sign    108 pages, such as "Jupiter in Taurus (Vrishabha)"
lord_in_house     144 pages, such as "7th lord in the 10th house"
nakshatras         27 pages, such as "Ashwini nakshatra"
signs              12 pages, such as "Aries (Mesha) as lagna and Moon sign"
dashas              9 pages, such as "Rahu mahadasha"

The transit table (transits.py) makes no pages: its texts speak about the sky
of today and only make sense next to a date.

Two more pages come from no table: Papasamyam and Dasa Sandhi, two checks
before a marriage. Their rules are in vama/south_checks.py and their texts in
vama/reports/milan_south.py. No old verse was found for either, and the pages
say so.

Each page has its own text from the table, the rule behind it, the old book it
follows, the free checks that fit it (learn_next.py) and a link to the free
kundli. No page holds birth details, and nothing
here is written by an AI service: the texts are fixed.
"""

from dataclasses import dataclass, field

from flask import Flask, abort, render_template, url_for

from vama.chart_rules import LIFE_AREAS
from vama.constants import (
    DASHA_SEQUENCE, NAKSHATRAS, RASHIS, SIGN_LORDS, SIGNS,
)
from vama.meanings.dashas import DASHA_MEANINGS
from vama.meanings.lord_in_house import LORD_IN_HOUSE
from vama.meanings.nakshatras import NAKSHATRA_MEANINGS
from vama.meanings.planet_in_house import PLANET_IN_HOUSE
from vama.meanings.planet_in_sign import PLANET_IN_SIGN
from vama.meanings.signs import SIGN_MEANINGS
from vama.name_letters import sounds_of_star
from vama.planet_rules import (
    EXALTED_IN, EXALTED_UNTIL, MOOLATRIKONA, friendship, is_debilitated,
    is_exalted,
)
from vama.reports.base import start_with_the, with_the
from vama.reports.milan_south import (
    BALANCED_SHARE, NEAR_SHARE, PAPA_PARAGRAPHS, SANDHI_PARAGRAPH,
)
from vama.south_checks import (
    MOST_PAPA, NEAR_DAYS, PAPA_HOUSES, PAPA_PLANETS, PAPA_STARTS,
    SANDHI_YEARS,
)
from vama.spouse_timing import ordinal

from .file_cache import day_in_india
from .info_pages import site_address
from .learn_next import (
    Step, dasha_steps, lord_steps, place_steps, rashi_steps, sign_steps,
    south_steps, star_steps, step_links,
)
from .structured_data import BRAND, CONTEXT

PLANETS = tuple(PLANET_IN_HOUSE)  # the nine, from the Sun to Ketu
NODES = ("Rahu", "Ketu")

# Directional strength (dig bala): the house where each planet is strongest.
# Rahu and Ketu have none in the classical list.
DIRECTIONAL_HOUSE = {
    "Jupiter": 1, "Mercury": 1, "Moon": 4, "Venus": 4, "Saturn": 7,
    "Sun": 10, "Mars": 10,
}

# These planets tend to do well in the 3rd, 6th and 11th houses.
GROWING_PLANETS = ("Sun", "Mars", "Saturn", "Rahu", "Ketu")
GROWING_HOUSES = (3, 6, 11)

# The chapters of Saravali on each planet in the signs.
SARAVALI_CHAPTER = {
    "Sun": 22, "Moon": 23, "Mars": 25, "Mercury": 26, "Jupiter": 27,
    "Venus": 28, "Saturn": 29,
}

# What tradition says about Rahu and Ketu in any sign (planet_in_sign.py).
NODE_WAY = {
    "Rahu": "Rahu makes the themes of a sign stronger and more unusual",
    "Ketu": "Ketu makes the themes of a sign familiar and a little distant",
}

DASHA_YEARS = dict(DASHA_SEQUENCE)

# A nakshatra is 13°20′ long, a pada 3°20′ and a sign 30°, in arc minutes.
STAR_MINUTES = 800
PADA_MINUTES = 200
SIGN_MINUTES = 1800


@dataclass(frozen=True)
class Link:
    """A link to another learning page."""
    label: str
    slug: str


@dataclass(frozen=True)
class LinkGroup:
    """A heading with a row of links under it."""
    heading: str
    links: tuple[Link, ...]


@dataclass(frozen=True)
class Part:
    """One part of the text of a page.

    "entries" are small headed paragraphs, such as the four padas.
    """
    heading: str
    paragraphs: tuple[str, ...] = ()
    entries: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class Cell:
    """One cell of a table. With a slug, the text links to that page."""
    text: str
    slug: str = ""


@dataclass(frozen=True)
class Table:
    """A small table, such as who the house lord is for each lagna."""
    caption: str
    head: tuple[str, ...]
    rows: tuple[tuple[Cell, ...], ...]


@dataclass(frozen=True)
class Group:
    """One of the seven groups of pages, with a page of its own.

    "hint" is the small line under its list, for a group whose pages do not
    come from the tables of meanings.
    """
    slug: str
    name: str
    title: str
    description: str
    intro: str
    hint: str = ""


@dataclass(frozen=True)
class LearnPage:
    """Everything one learning page shows."""
    slug: str
    group: str  # the slug of its Group
    heading: str  # the h1
    title: str  # the <title>, without the brand
    description: str  # the meta description
    lead: str  # one sentence under the heading
    main_text: str  # the text from the table that no other page has
    parts: tuple[Part, ...]
    helps: str = ""
    steps: tuple[Step, ...] = ()  # the free checks that fit the page
    facts: tuple[tuple[str, str], ...] = ()
    table: Table | None = None
    rules: tuple[str, ...] = ()
    source: str = ""
    related: tuple[LinkGroup, ...] = field(default=())


GROUPS = (
    Group(
        "planets-in-houses", "Planets in the houses",
        "Planets in the 12 houses: meanings in Vedic astrology",
        "What each of the nine planets tends to mean in each of the twelve "
        "houses of a Vedic birth chart, 108 short pages with the rule behind "
        "each.",
        "A house is an area of life, counted from the lagna. Choose a planet "
        "and a house to read what that place tends to mean.",
    ),
    Group(
        "planets-in-signs", "Planets in the signs",
        "Planets in the 12 signs: meanings in Vedic astrology",
        "What each of the nine planets tends to mean in each sidereal sign, "
        "with exaltation, own sign and friendship explained on every page.",
        "A sign colours how a planet works. Choose a planet and a sign to "
        "read what that place tends to mean, and how strong the planet is "
        "there.",
    ),
    Group(
        "house-lords", "House lords in the houses",
        "House lords in the 12 houses: 1st to 12th lord meanings",
        "What the lord of each house tends to bring to the house where it "
        "sits, 144 pages after Brihat Parashara Hora Shastra, chapter 24.",
        "The lord of a house is the planet that rules the sign on it. It "
        "carries the matters of its own house into the house where it sits. "
        "Choose the house it rules and the house where it sits.",
    ),
    Group(
        "nakshatras", "The 27 nakshatras",
        "The 27 nakshatras: lords, deities, symbols and padas",
        "All 27 nakshatras with their lord, deity, symbol and place in the "
        "zodiac, what the Moon in each tends to mean, and the four padas.",
        "The nakshatras are 27 equal parts of the zodiac along the path of "
        "the Moon. The one that holds your Moon is your birth star.",
    ),
    Group(
        "signs", "The twelve signs",
        "The 12 rashis: lagna, Moon sign, D9 and D10 meanings",
        "The twelve signs from Mesha to Meena as lagna, as Moon sign, as "
        "navamsa and dashamsa lagna, with their lords and stars.",
        "A sign can be your lagna, your Moon sign or the sign on any house. "
        "Each page reads one sign in all these places.",
    ),
    Group(
        "mahadashas", "The nine mahadashas",
        "The 9 mahadashas: years, order, effects and antardashas",
        "What the mahadasha of each planet tends to bring, how long it "
        "lasts, and its nine antardashas with their lengths, after Brihat "
        "Parashara Hora Shastra.",
        "In the Vimshottari dasha the nine planets take turns over 120 "
        "years. Each page reads the turn of one planet: when it tends to go "
        "well, and when it asks for care.",
    ),
    Group(
        "marriage-checks", "Checks before a marriage",
        "Papasamyam and Dasa Sandhi: two checks before a marriage",
        "Two checks that families in Kerala and Tamil Nadu ask for besides "
        "the ten poruthams: how each is counted, and what it does not tell.",
        "Families in Kerala and Tamil Nadu ask for these two checks besides "
        "the ten poruthams. Each page says how the check is counted today, "
        "and what it does not tell.",
        "Every page here is standard wording from the texts that our Kundli "
        "Matching Report uses. Both checks are customs as practised today, "
        "and we know no old verse for either. Astrology is a tradition, not "
        "a science.",
    ),
)

GROUP_OF_SLUG = {group.slug: group for group in GROUPS}


# --- Names and small facts ----------------------------------------------

def sign_label(sign: str) -> str:
    """Takes a sign such as "Aries". Gives "Aries (Mesha)".

    Cancer is written "Karka (Cancer)", as in the reports, so that nobody
    reads it as an illness.
    """
    rashi = RASHIS[SIGNS.index(sign)]
    if sign == "Cancer":
        return f"{rashi} ({sign})"
    return f"{sign} ({rashi})"


def capital(text: str) -> str:
    """Takes a text. Gives it with a capital first letter."""
    return text[:1].upper() + text[1:]


def owner(planet: str) -> str:
    """Takes a planet. Gives it as an owner: "the Sun's", "Mars's"."""
    return f"{with_the(planet)}'s"


def area(house: int) -> str:
    """Takes a house number. Gives its area of life, such as "career"."""
    return LIFE_AREAS[house]


def degrees_text(minutes: int, at_end: bool = False) -> str:
    """Takes a place in the zodiac in arc minutes from 0° Aries.

    Gives it as "13°20′ Aries". At the end of a span, a place on the edge of
    a sign is written as 30°00′ of the sign before it.
    """
    sign_index = minutes // SIGN_MINUTES
    inside = minutes % SIGN_MINUTES
    if at_end and inside == 0:
        sign_index -= 1
        inside = SIGN_MINUTES
    whole, part = divmod(inside, 60)
    return f"{whole}°{part:02d}′ {SIGNS[sign_index % 12]}"


def span_text(start: int, end: int) -> str:
    """Takes a start and an end in arc minutes. Gives "0°00′ Aries to ..."."""
    return f"{degrees_text(start)} to {degrees_text(end, at_end=True)}"


def pada_sign(star_index: int, pada: int) -> str:
    """Takes a nakshatra (0 = Ashwini) and a pada, 1 to 4. Gives its sign."""
    return SIGNS[(star_index * 4 + pada - 1) * PADA_MINUTES // SIGN_MINUTES]


def navamsa_of_pada(star_index: int, pada: int) -> str:
    """Takes a nakshatra and a pada. Gives the sign of its navamsa (D9).

    The 108 padas go through the twelve signs nine times, from Aries.
    """
    return SIGNS[(star_index * 4 + pada - 1) % 12]


# --- Slugs -----------------------------------------------------------------

def house_slug(planet: str, house: int) -> str:
    """Gives the slug of a planet in a house: "jupiter-in-7th-house"."""
    return f"{planet.lower()}-in-{ordinal(house)}-house"


def sign_slug(planet: str, sign: str) -> str:
    """Gives the slug of a planet in a sign: "jupiter-in-taurus"."""
    return f"{planet.lower()}-in-{sign.lower()}"


def lord_slug(ruled: int, house: int) -> str:
    """Gives the slug of a house lord in a house: "7th-lord-in-10th-house"."""
    return f"{ordinal(ruled)}-lord-in-{ordinal(house)}-house"


def star_slug(star: str) -> str:
    """Gives the slug of a nakshatra: "purva-phalguni-nakshatra"."""
    return star.lower().replace(" ", "-") + "-nakshatra"


def dasha_slug(planet: str) -> str:
    """Gives the slug of a mahadasha: "rahu-mahadasha"."""
    return f"{planet.lower()}-mahadasha"


def rashi_slug(sign: str) -> str:
    """Gives the slug of a sign: "aries-mesha-rashi"."""
    rashi = RASHIS[SIGNS.index(sign)]
    return f"{sign.lower()}-{rashi.lower()}-rashi"


# --- The rules -------------------------------------------------------------

def house_rules(planet: str, house: int) -> tuple[str, ...]:
    """Takes a planet and a house. Gives the rules that the page explains."""
    name = start_with_the(planet)
    rules = [
        f"Houses are counted by whole signs from the lagna, so the "
        f"{ordinal(house)} house is the {ordinal(house)} sign from the "
        f"rising sign. It stands for {area(house)}.",
    ]
    strong_in = DIRECTIONAL_HOUSE.get(planet)
    if strong_in == house:
        rules.append(
            f"{name} has its directional strength (dig bala) in the "
            f"{ordinal(house)} house, so it counts as strong here."
        )
    elif strong_in:
        rules.append(
            f"{name} has its directional strength (dig bala) in the "
            f"{ordinal(strong_in)} house, not in this one."
        )
    if planet in GROWING_PLANETS:
        if house in GROWING_HOUSES:
            rules.append(
                "The Sun, Mars, Saturn, Rahu and Ketu tend to do well in the "
                "3rd, 6th and 11th houses, and this is one of them."
            )
        else:
            rules.append(
                f"{name} is one of the planets that tend to do best in the "
                "3rd, 6th and 11th houses. This house is not one of them, so "
                "its effort shows in other ways."
            )
    return tuple(rules)


def dignity_rules(planet: str, sign: str) -> tuple[str, ...]:
    """Takes a planet and a sign. Gives how strong the planet is there.

    The whole sign is read, as in the paid reports, with the degrees of the
    moolatrikona part named where they matter.
    """
    index = SIGNS.index(sign)
    lord = SIGN_LORDS[index]
    name = start_with_the(planet)
    place = sign_label(sign)
    if planet in NODES:
        return (
            f"{name} rules no sign, and the old texts do not agree on where "
            "it is exalted.",
            f"So this page rests on general tradition: {NODE_WAY[planet]}.",
            f"{name} in {place} is read through {with_the(lord)}, the lord "
            "of the sign.",
        )

    mt_sign, mt_start, mt_end = MOOLATRIKONA[planet]
    if is_exalted(planet, index):
        if planet in EXALTED_UNTIL:
            until = EXALTED_UNTIL[planet]
            text = (
                f"{name} is exalted in {place} up to {until} degrees. From "
                f"{mt_start} to {mt_end} degrees the sign is its moolatrikona"
            )
            if mt_end < 30:
                text += ", and after that its own sign"
            return (text + " (Brihat Parashara Hora Shastra 3.51-54).",)
        return (
            f"{name} is exalted in {place}, its strongest sign. Results of "
            "an "
            "exalted planet tend to come more easily.",
        )
    if is_debilitated(planet, index):
        return (
            f"{name} is debilitated in {place}, the sign opposite its "
            f"exaltation in {sign_label(EXALTED_IN[planet])}. It has to work "
            "harder "
            "here, which is not the same as bad.",
        )
    if sign == mt_sign:
        return (
            f"{place} is {owner(planet)} moolatrikona sign from {mt_start} "
            "to "
            f"{mt_end} degrees, and its own sign after that (Brihat Parashara "
            "Hora Shastra 3.51-54). A planet is comfortable here.",
        )
    if lord == planet:
        return (
            f"{place} is {owner(planet)} own sign, so it is at home here and "
            "can act on its own terms.",
        )
    friend = friendship(planet, lord)
    words = {
        "friend": ("counts", "as a friend", "a friend's sign"),
        "neutral": ("treats", "as neutral", "a neutral sign"),
        "enemy": ("counts", "as an enemy", "an enemy's sign"),
    }[friend]
    return (
        f"{place} is ruled by {with_the(lord)}. In the natural friendship "
        f"table {with_the(planet)} {words[0]} {with_the(lord)} {words[1]}, "
        f"so this is {words[2]} for it.",
    )


def dignity_word(planet: str, sign: str) -> str:
    """Takes a planet and a sign. Gives a short word for the description.

    "exalted", "debilitated", "own sign" or "" for the other places.
    """
    if planet in NODES:
        return ""
    index = SIGNS.index(sign)
    if is_exalted(planet, index):
        return "exalted"
    if is_debilitated(planet, index):
        return "debilitated"
    if SIGN_LORDS[index] == planet:
        return "own sign"
    return ""


# --- The pages -------------------------------------------------------------

STANDARD_RULE = (
    "One placement is never read alone. The sign, the lord of the sign, the "
    "planets nearby and the running dasha all change how it shows in a real "
    "chart."
)


def planet_in_house_page(planet: str, house: int) -> LearnPage:
    """Takes a planet and a house. Gives its learning page."""
    meaning = PLANET_IN_HOUSE[planet][house]
    place = f"{planet} in the {ordinal(house)} house"
    others = tuple(
        Link(f"{ordinal(number)} house", house_slug(planet, number))
        for number in range(1, 13) if number != house
    )
    neighbours = tuple(
        Link(other, house_slug(other, house))
        for other in PLANETS if other != planet
    )
    signs = tuple(
        Link(sign_label(sign), sign_slug(planet, sign)) for sign in SIGNS
    )
    return LearnPage(
        slug=house_slug(planet, house),
        group="planets-in-houses",
        heading=place,
        title=f"{place}: meaning in Vedic astrology",
        description=(
            f"{place} ({area(house)}) in a Vedic kundli: what it tends to "
            "mean, what helps, and the rule and old book behind it."
        ),
        lead=(
            f"The {ordinal(house)} house of a birth chart stands for "
            f"{area(house)}. This is what {with_the(planet)} tends to bring "
            "to it."
        ),
        main_text=meaning.means,
        parts=(Part("What it tends to mean", (meaning.means,)),),
        helps=meaning.helps,
        steps=place_steps(planet, house),
        rules=house_rules(planet, house) + (STANDARD_RULE,),
        source=(
            "Phaladeepika, chapter 8, which goes through every planet house "
            "by house, and Brihat Parashara Hora Shastra, chapter "
            f"{11 + house}, on the {ordinal(house)} house. The old verses "
            "are put in calm words of our own, and the modern examples are "
            "ours."
        ),
        related=(
            LinkGroup(f"{planet} in the other houses", others),
            LinkGroup(f"Other planets in the {ordinal(house)} house",
                      neighbours),
            LinkGroup(f"{planet} in the twelve signs", signs),
            LinkGroup("Its dasha", (dasha_link(planet),)),
        ),
    )


def planet_in_sign_page(planet: str, sign: str) -> LearnPage:
    """Takes a planet and a sign. Gives its learning page."""
    meaning = PLANET_IN_SIGN[planet][sign]
    label = sign_label(sign)
    lord = SIGN_LORDS[SIGNS.index(sign)]
    place = f"{planet} in {label}"
    word = dignity_word(planet, sign)
    where = ""
    if word == "own sign":
        where = ", its own sign,"
    elif word:
        where = f", where it is {word},"
    if planet in NODES:
        source = (
            "Brihat Jataka and Saravali, the books behind the other planets "
            "in the signs, have no verses on Rahu and Ketu. This entry rests "
            "on general tradition, in calm words of our own."
        )
    else:
        source = (
            f"Brihat Jataka, chapter {17 if planet == 'Moon' else 18}, and "
            f"Saravali, chapter {SARAVALI_CHAPTER[planet]}, on "
            f"{with_the(planet)} in the signs, with Phaladeepika 9.14-18 on "
            "exalted, own, friendly, unfriendly and debilitated signs. The "
            "old verses are put in calm words of our own."
        )
    others = tuple(
        Link(sign_label(other), sign_slug(planet, other))
        for other in SIGNS if other != sign
    )
    neighbours = tuple(
        Link(other, sign_slug(other, sign))
        for other in PLANETS if other != planet
    )
    return LearnPage(
        slug=sign_slug(planet, sign),
        group="planets-in-signs",
        heading=place,
        title=f"{place}: meaning in Vedic astrology",
        description=(
            f"{place}{where} in a Vedic kundli: what it tends to "
            "mean, what helps, and the rule and old books behind it."
        ),
        lead=(
            f"{label} is ruled by {with_the(lord)}. This is how "
            f"{with_the(planet)} tends to work in it."
        ),
        main_text=meaning.means,
        parts=(Part("What it tends to mean", (meaning.means,)),),
        helps=meaning.helps,
        steps=sign_steps(planet, sign),
        rules=dignity_rules(planet, sign) + (
            "The signs here are sidereal, with the Lahiri ayanamsa, so a "
            "planet is often one sign earlier than in a Western horoscope.",
            STANDARD_RULE,
        ),
        source=source,
        related=(
            LinkGroup(f"{planet} in the other signs", others),
            LinkGroup(f"Other planets in {label}", neighbours),
            LinkGroup("The sign itself",
                      (Link(label, rashi_slug(sign)),)),
        ),
    )


def lord_table(ruled: int, house: int) -> Table:
    """Takes the house a lord rules and the house where it sits.

    Gives, for each of the twelve lagnas, which planet that lord is and in
    which sign it then stands. Only the seven planets rule signs.
    """
    rows = []
    for lagna in range(12):
        ruled_sign = (lagna + ruled - 1) % 12
        lord = SIGN_LORDS[ruled_sign]
        sits_in = SIGNS[(lagna + house - 1) % 12]
        rows.append((
            Cell(sign_label(SIGNS[lagna]), rashi_slug(SIGNS[lagna])),
            Cell(lord, house_slug(lord, house)),
            Cell(sign_label(sits_in), sign_slug(lord, sits_in)),
        ))
    return Table(
        caption=f"Who the {ordinal(ruled)} lord is, for each lagna",
        head=("Lagna", "The lord", "It stands in"),
        rows=tuple(rows),
    )


def lord_in_house_page(ruled: int, house: int) -> LearnPage:
    """Takes the house a lord rules and the house where it sits.

    Gives its learning page. The verses of Brihat Parashara Hora Shastra
    24.1 to 24.144 go through the pairs in this order.
    """
    meaning = LORD_IN_HOUSE[ruled][house]
    verse = (ruled - 1) * 12 + house
    heading = f"{ordinal(ruled)} lord in the {ordinal(house)} house"
    if ruled == house:
        carries = (
            f"The lord of the {ordinal(ruled)} house stands in its own "
            f"house, which stands for {area(house)}."
        )
        description = (
            f"The {ordinal(ruled)} lord in its own house ({area(house)}): "
            "what it tends to mean in a kundli, what helps, and the verse "
            "behind it."
        )
    else:
        carries = (
            f"The lord of the {ordinal(ruled)} house ({area(ruled)}) "
            f"carries these matters into the {ordinal(house)} house "
            f"({area(house)})."
        )
        description = (
            f"The {ordinal(ruled)} lord ({area(ruled)}) in the "
            f"{ordinal(house)} house ({area(house)}): what it tends to mean "
            "in a kundli, and what helps."
        )
    others = tuple(
        Link(f"in the {ordinal(number)}", lord_slug(ruled, number))
        for number in range(1, 13) if number != house
    )
    visitors = tuple(
        Link(f"{ordinal(number)} lord", lord_slug(number, house))
        for number in range(1, 13) if number != ruled
    )
    return LearnPage(
        slug=lord_slug(ruled, house),
        group="house-lords",
        heading=heading,
        title=f"{ordinal(ruled)} house lord in the {ordinal(house)} house: "
              "meaning",
        description=description,
        lead=carries,
        main_text=meaning.means,
        parts=(Part("What it tends to mean", (meaning.means,)),),
        helps=meaning.helps,
        steps=lord_steps(ruled, house),
        table=lord_table(ruled, house),
        rules=(
            "The lord of a house is the planet that rules the sign on it, so "
            "which planet it is depends on the lagna. The table shows it for "
            "all twelve lagnas. Rahu and Ketu rule no sign, so they are "
            "never a house lord here.",
            "Most planets rule two signs, so two of these pages can fit one "
            "planet. Brihat Parashara Hora Shastra 24.145-148 says to read "
            "both together: opposite results soften each other, and the "
            "strength of the planet decides how clearly they show.",
        ),
        source=(
            f"Brihat Parashara Hora Shastra, chapter 24, verse {verse}, "
            "numbered as in R. Santhanam's edition. Where the verse is "
            "harsh, the text describes an everyday tension and its useful "
            "side instead. The examples and the line on what helps are our "
            "own."
        ),
        related=(
            LinkGroup(f"The {ordinal(ruled)} lord in the other houses",
                      others),
            LinkGroup(f"Other lords in the {ordinal(house)} house", visitors),
        ),
    )


def star_page(index: int) -> LearnPage:
    """Takes a nakshatra number, 0 = Ashwini. Gives its learning page."""
    name = NAKSHATRAS[index]
    star = NAKSHATRA_MEANINGS[name]
    start = index * STAR_MINUTES
    end = start + STAR_MINUTES
    entries = []
    for pada in range(1, 5):
        pada_start = start + (pada - 1) * PADA_MINUTES
        entries.append((
            f"Pada {pada}: {span_text(pada_start, pada_start + PADA_MINUTES)}"
            f", navamsa {navamsa_of_pada(index, pada)}",
            star.padas[pada - 1],
        ))
    lord = star.lord
    years = DASHA_YEARS[lord]
    same_lord = tuple(
        Link(other, star_slug(other))
        for other in NAKSHATRAS
        if NAKSHATRA_MEANINGS[other].lord == lord and other != name
    )
    nearby = (
        Link(f"Before: {NAKSHATRAS[index - 1]}",
             star_slug(NAKSHATRAS[index - 1])),
        Link(f"After: {NAKSHATRAS[(index + 1) % 27]}",
             star_slug(NAKSHATRAS[(index + 1) % 27])),
    )
    signs = []
    for pada in range(1, 5):
        sign = pada_sign(index, pada)
        if sign not in signs:
            signs.append(sign)
    in_signs = tuple(
        Link(sign_label(sign), rashi_slug(sign)) for sign in signs
    )
    return LearnPage(
        slug=star_slug(name),
        group="nakshatras",
        heading=f"{name} nakshatra",
        title=f"{name} nakshatra: lord, deity, symbol and padas",
        description=(
            f"{name} nakshatra in "
            f"{' and '.join(sign_label(sign) for sign in signs)}, ruled by "
            f"{with_the(lord)}: its deity, symbol and padas, and what the "
            "Moon there tends to mean."
        ),
        lead=(
            f"{name} is the {ordinal(index + 1)} of the 27 nakshatras. This "
            "is what it tends to mean when it holds your Moon."
        ),
        main_text=star.moon,
        facts=(
            ("Place", span_text(start, end)),
            ("Lord", f"{start_with_the(lord)}, whose Vimshottari dasha "
                     f"lasts {years} years"),
            ("Deity", capital(star.deity)),
            ("Symbol", capital(star.symbol)),
            ("Sounds for names", ", ".join(
                f"{sound.text} ({sound.letter})"
                for sound in sounds_of_star(index)
            )),
        ),
        parts=(
            Part(f"The Moon in {name}", (star.moon,)),
            Part("The four padas", entries=tuple(entries)),
            Part(
                "Other planets in this star",
                (f"For other planets in {name}, its themes tend to work "
                 f"{star.way}.",),
            ),
        ),
        helps=star.helps,
        steps=star_steps(name),
        rules=(
            "The 27 nakshatras divide the zodiac into equal parts of 13°20′, "
            "and each has four padas of 3°20′. The pada decides the sign of "
            "the navamsa (D9).",
            f"The Vimshottari dasha starts from the lord of the Moon's "
            f"nakshatra at birth. Born with the Moon in {name}, you start in "
            f"the dasha of {with_the(lord)}, with the part that was left of "
            "it.",
        ),
        source=(
            "The character of the Moon in each star follows Brihat Jataka, "
            "chapter 16, which is the same text as Brihat Samhita, chapter "
            "101. The deities follow Brihat Samhita 98.4-5, and the symbols "
            "are the ones most used today. The lords are those of the "
            "Vimshottari dasha. The pada texts are our own reading, each "
            "coloured by the sign of its navamsa. The sounds for names, one "
            "for each pada, are the Avakahada chakra of the panchangs."
        ),
        related=(
            LinkGroup("Next to it", nearby),
            LinkGroup(f"The other stars of {with_the(lord)}", same_lord),
            LinkGroup("Its signs", in_signs),
            LinkGroup("The dasha it begins with", (dasha_link(lord),)),
        ),
    )


def stars_in_sign(sign_index: int) -> str:
    """Takes a sign. Gives its nakshatras and padas, such as

    "Ashwini (all four padas), Bharani (all four padas) and Krittika (pada 1)".
    """
    parts = []
    for index, name in enumerate(NAKSHATRAS):
        padas = [
            pada for pada in range(1, 5)
            if SIGNS.index(pada_sign(index, pada)) == sign_index
        ]
        if len(padas) == 4:
            parts.append(f"{name} (all four padas)")
        elif len(padas) == 1:
            parts.append(f"{name} (pada {padas[0]})")
        elif len(padas) == 2:
            parts.append(f"{name} (padas {padas[0]} and {padas[1]})")
        elif padas:
            parts.append(f"{name} (padas {padas[0]} to {padas[-1]})")
    return ", ".join(parts[:-1]) + " and " + parts[-1]


def planets_placed(sign: str, table: dict) -> str:
    """Takes a sign and {planet: sign}. Gives the planets for it, or "none"."""
    found = [with_the(planet) for planet, its in table.items() if its == sign]
    if not found:
        return "None"
    return capital(" and ".join(found))


def sign_page(sign_index: int) -> LearnPage:
    """Takes a sign, 0 = Aries. Gives its learning page."""
    sign = SIGNS[sign_index]
    label = sign_label(sign)
    meaning = SIGN_MEANINGS[sign]
    lord = SIGN_LORDS[sign_index]
    debilitated = {
        planet: SIGNS[(SIGNS.index(exalted) + 6) % 12]
        for planet, exalted in EXALTED_IN.items()
    }
    moolatrikona = {
        planet: mt_sign for planet, (mt_sign, _, _) in MOOLATRIKONA.items()
    }
    planets = tuple(
        Link(planet, sign_slug(planet, sign)) for planet in PLANETS
    )
    stars = tuple(
        Link(name, star_slug(name))
        for index, name in enumerate(NAKSHATRAS)
        if any(SIGNS.index(pada_sign(index, pada)) == sign_index
               for pada in range(1, 5))
    )
    start = sign_index * SIGN_MINUTES
    return LearnPage(
        slug=rashi_slug(sign),
        group="signs",
        heading=f"{label} as lagna and Moon sign",
        title=f"{RASHIS[sign_index]} rashi ({sign}): lagna, Moon sign, D9 "
              "and D10",
        description=(
            f"{label} in Vedic astrology: what it tends "
            "to mean as your lagna, as your Moon sign, in D9 and D10, with "
            "its lord and stars."
        ),
        lead=(
            f"{label} is the {ordinal(sign_index + 1)} sign of the zodiac, "
            f"ruled by {with_the(lord)}. It reads a little differently in "
            "each place of a chart."
        ),
        main_text=meaning.lagna,
        steps=rashi_steps(sign),
        facts=(
            ("Place", span_text(start, start + SIGN_MINUTES)),
            ("Lord", start_with_the(lord)),
            ("Exalted here", planets_placed(sign, EXALTED_IN)),
            ("Debilitated here", planets_placed(sign, debilitated)),
            ("Moolatrikona here", planets_placed(sign, moolatrikona)),
            ("Nakshatras", stars_in_sign(sign_index)),
        ),
        parts=(
            Part("As your lagna (rising sign)", (meaning.lagna,)),
            Part("As your Moon sign (rashi)", (meaning.moon,)),
            Part("As the lagna of the navamsa (D9)", (meaning.d9_lagna,)),
            Part("As the lagna of the dashamsa (D10)", (meaning.d10_lagna,)),
            Part(
                "On any house",
                (f"Where {label} is on a house, the matters of that house "
                 f"tend to move in a way that is {meaning.style}.",),
            ),
        ),
        rules=(
            "Your lagna is the sign that was rising in the east at birth. "
            "Your rashi is the sign of your Moon. Both are sidereal here, "
            "with the Lahiri ayanamsa.",
            f"The lord of {label} is {with_the(lord)}. Where "
            f"{with_the(lord)} sits in a chart shows where the matters of a "
            "house with this sign on it are worked out.",
        ),
        source=(
            "The lagna texts follow Phaladeepika 9.1-12 and Saravali, chapter "
            "48. The Moon texts follow Saravali, chapter 23. The old books "
            "have no such list for the navamsa and dashamsa lagnas, so those "
            "lines carry the nature of the sign over to partnership and to "
            "work, as astrologers commonly do today."
        ),
        related=(
            LinkGroup(f"The planets in {label}", planets),
            LinkGroup(f"The nakshatras in {label}", stars),
        ),
    )


def dasha_link(planet: str) -> Link:
    """Takes a planet. Gives the link to the page of its mahadasha."""
    return Link(f"{planet} mahadasha", dasha_slug(planet))


def length_text(units: int) -> str:
    """Takes a length in units of 1/120 year, which are three days in the old
    count of 360 days. Gives it as "2 years 8 months 12 days"."""
    years, rest = divmod(units, 120)
    months, rest = divmod(rest, 10)
    parts = []
    for number, unit in ((years, "year"), (months, "month"),
                         (rest * 3, "day")):
        if number:
            parts.append(f"{number} {unit}" + ("" if number == 1 else "s"))
    return " ".join(parts) or "the first day"


def antardasha_table(planet: str) -> Table:
    """Takes a planet. Gives the nine antardashas of its mahadasha, in order,
    with their lengths and when they begin."""
    lords = [lord for lord, _ in DASHA_SEQUENCE]
    first = lords.index(planet)
    rows = []
    begins = 0
    for step in range(9):
        lord = lords[(first + step) % 9]
        length = DASHA_YEARS[planet] * DASHA_YEARS[lord]
        rows.append((
            Cell(f"{planet} and {lord}", dasha_slug(lord)),
            Cell(length_text(length)),
            Cell("at once" if begins == 0 else length_text(begins)),
        ))
        begins += length
    return Table(
        f"The antardashas of the {planet} mahadasha",
        ("Antardasha", "It lasts", "It begins after"), tuple(rows),
    )


def dasha_page(planet: str) -> LearnPage:
    """Takes a planet. Gives the learning page of its mahadasha."""
    meaning = DASHA_MEANINGS[planet]
    years = DASHA_YEARS[planet]
    lords = [lord for lord, _ in DASHA_SEQUENCE]
    place = lords.index(planet)
    before, after = lords[place - 1], lords[(place + 1) % 9]
    stars = [name for name in NAKSHATRAS
             if NAKSHATRA_MEANINGS[name].lord == planet]
    parts = [
        Part("What it is about", (meaning.themes,)),
        Part("When it goes well", (meaning.helped,)),
        Part("When it asks for care", (meaning.care,)),
    ]
    if meaning.course:
        parts.append(Part("Beginning, middle and end", (meaning.course,)))
    text = " ".join(
        paragraph for part in parts for paragraph in part.paragraphs
    )
    return LearnPage(
        slug=dasha_slug(planet),
        group="mahadashas",
        heading=f"{planet} mahadasha",
        title=f"{planet} mahadasha: {years} years, effects and antardashas",
        description=(
            f"The {planet} mahadasha lasts {years} years. When it tends to "
            "go well, when it asks for care, and its nine antardashas with "
            "their lengths."
        ),
        lead=(
            f"In the {planet} mahadasha, {with_the(planet)} sets the tone "
            f"for {years} years. How it goes depends on the place of "
            f"{with_the(planet)} in your own chart."
        ),
        main_text=text,
        facts=(
            ("Length", f"{years} of the 120 years"),
            ("Comes after", f"{before} mahadasha"),
            ("Followed by", f"{after} mahadasha"),
            ("First dasha for", f"Moon in {', '.join(stars[:-1])} or "
                                f"{stars[-1]}"),
        ),
        parts=tuple(parts),
        helps=meaning.helps,
        steps=dasha_steps(planet),
        table=antardasha_table(planet),
        rules=(
            "The nine mahadashas always come in the same order: Ketu, "
            "Venus, the Sun, the Moon, Mars, Rahu, Jupiter, Saturn, Mercury. "
            "The birth star decides where a life begins in it.",
            "The length of an antardasha is the years of both planets "
            "multiplied and divided by 120. The table counts 12 months of "
            "30 days, as the old books do.",
            "The planet of the antardasha colours its own part, so one "
            "mahadasha never feels the same from beginning to end.",
        ),
        source=(
            "Brihat Parashara Hora Shastra, chapter 47, verses "
            f"{meaning.verses}, and verses 5 to 7 for the general rule, "
            "numbered as in R. Santhanam's edition. We say the old verses in "
            "calm words of today and leave out the harshest lines and the "
            "rituals. The line on what helps is our own."
        ),
        related=(
            LinkGroup("Before and after", (
                dasha_link(before), dasha_link(after),
            )),
            LinkGroup(f"{planet} in the twelve houses", tuple(
                Link(f"{ordinal(house)} house", house_slug(planet, house))
                for house in range(1, 13)
            )),
            LinkGroup("Birth stars that begin with it", tuple(
                Link(name, star_slug(name)) for name in stars
            )),
        ),
    )


# --- The two checks before a marriage ---------------------------------------

CONSENT = (
    "Never pressure or reject a person because of one check. A marriage "
    "needs the free consent of both adults."
)


def and_list(names: list[str]) -> str:
    """Takes names. Gives them as "a, b and c"."""
    return f"{', '.join(names[:-1])} and {names[-1]}"


def papa_table() -> Table:
    """Gives the points of Papasamyam: one row for each place the houses are
    counted from, and the sum."""
    rows = []
    for start, points in PAPA_STARTS:
        name = "The lagna" if start == "Lagna" else start_with_the(start)
        rows.append((
            Cell(name), Cell(f"{points:g}"),
            Cell(f"{points * len(PAPA_PLANETS):g}"),
        ))
    rows.append((Cell("Sum"), Cell(""), Cell(f"{MOST_PAPA:g}")))
    return Table(
        "The points of one chart",
        ("Houses counted from", "Points of each planet", "At most"),
        tuple(rows),
    )


def papasamyam_page() -> LearnPage:
    """Gives the learning page of Papasamyam. Every rule and number on it is
    the one of vama/south_checks.py and of the Kundli Matching Report."""
    planets = and_list([with_the(name) for name in PAPA_PLANETS])
    houses = and_list([ordinal(house) for house in PAPA_HOUSES])
    parts = (
        Part("What it is", (PAPA_PARAGRAPHS[0],)),
        Part("How it is counted", (
            PAPA_PARAGRAPHS[1],
            "The sum is counted for each chart alone, and then the two sums "
            "are compared. An equal sum meets the custom exactly.",
        )),
        Part("What families do with the result", (
            "Families ask for Papasamyam besides the ten poruthams, and "
            "compare the sum of the groom with the sum of the bride. The "
            "sum adds nothing to the 36 points of Guna Milan. In our count "
            f"of random couples the custom was met for {BALANCED_SHARE} of "
            f"100 and not met for {100 - BALANCED_SHARE}. The decision stays "
            "with the family.",
        )),
        Part("What it does not tell", (
            "Papasamyam predicts nothing about anybody's life, and nothing "
            "about how long a marriage lasts. It says where four planets "
            "stand, and not who is easier to live with.",
        )),
    )
    return LearnPage(
        slug="papasamyam",
        group="marriage-checks",
        heading="Papasamyam",
        title="Papasamyam: what it means and how it is counted",
        description=(
            "Papasamyam in plain words: four planets, six houses and three "
            "counts for two charts, what families do with the two sums, and "
            "what it does not tell."
        ),
        lead=(
            "Papasamyam compares how many of four planets stand in six "
            "houses of two birth charts. It is a custom of Kerala and Tamil "
            "Nadu as practised today, and we found no old verse for it."
        ),
        main_text=" ".join(
            paragraph for part in parts for paragraph in part.paragraphs
        ),
        facts=(
            ("Planets counted", capital(planets)),
            ("Houses counted", houses),
            ("Counted from", "The lagna, the Moon and Venus"),
            ("Highest sum", f"{MOST_PAPA:g}"),
            ("Old verse", "None that we found"),
        ),
        parts=parts,
        helps=(
            "If a relative asks for Papasamyam, show the table of both "
            "charts, and say which count it uses. Look at it together with "
            f"the other checks, never at this one line. {CONSENT}"
        ),
        steps=south_steps(),
        table=papa_table(),
        rules=(
            f"Four planets count: {planets}. Six houses count: the "
            f"{houses}.",
            "The houses are counted three times: from the lagna, from the "
            "Moon and from Venus. A planet in one of the six houses gets a "
            "full point from the lagna, half a point from the Moon and a "
            "quarter from Venus.",
            f"The highest sum of one chart is {MOST_PAPA:g}. The custom is "
            "met when the groom's sum is not lower than the bride's.",
            "The six houses are those of Mangal dosha, which is why the "
            "count is seen as its wider form.",
        ),
        source=(
            "We found no old book with a table of these points and know no "
            "old verse for the custom, so this page names none. Papasamyam "
            "as counted here is a custom as practised today in Kerala and "
            "Tamil Nadu: the count that several South Indian sites describe "
            "in the same way. Others add Ketu or weigh the Sun as half, so "
            "another sum elsewhere is no mistake."
        ),
        related=(
            LinkGroup("The other check", (
                Link("Dasa Sandhi", "dasa-sandhi"),
            )),
            LinkGroup("The four planets in the 7th house", tuple(
                Link(f"{name} in the 7th house", house_slug(name, 7))
                for name in PAPA_PLANETS
            )),
        ),
    )


def dasa_sandhi_page() -> LearnPage:
    """Gives the learning page of Dasa Sandhi. Every rule and number on it is
    the one of vama/south_checks.py and of the Kundli Matching Report."""
    parts = (
        Part("What it is", (SANDHI_PARAGRAPH,)),
        Part("How it is counted", (
            f"Every change of mahadasha of the next {SANDHI_YEARS} years is "
            "listed for both charts. Each change of one chart is compared "
            "with each change of the other, and the two that lie closest "
            "together count.",
            "Within six months, a family that asks for this check would "
            "speak of Dasa Sandhi. With more than six months and less than "
            "a year, the usual rule is met and the stricter one of many "
            "families in Kerala is not. With more than a year, both forms "
            "of the custom are met. If one of the two charts has no change "
            "in that time, there is no pair to compare and the custom is "
            "met.",
        )),
        Part("What families do with the result", (
            "Families ask for Dasa Sandhi besides the ten poruthams. The "
            "distance adds nothing to the 36 points of Guna Milan. "
            f"{NEAR_SHARE} of 100 random couples have two changes within six "
            "months. Some teachers of our time do not use the rule. The "
            "decision stays with the family.",
        )),
        Part("What it does not tell", (
            "Dasa Sandhi predicts nothing about anybody's life, and nothing "
            "about how long a marriage lasts. It says when two mahadashas "
            "change. Two changes close together can also be read kindly: "
            "both start something new, and neither of them has to wait for "
            "the other.",
        )),
    )
    return LearnPage(
        slug="dasa-sandhi",
        group="marriage-checks",
        heading="Dasa Sandhi",
        title="Dasa Sandhi: what it means in marriage matching",
        description=(
            "Dasa Sandhi in plain words: when the mahadashas of two people "
            "change within six months or a year, what families do with it, "
            "and what it does not tell."
        ),
        lead=(
            "Dasa Sandhi asks whether the mahadashas of two people change "
            "close to each other. It is a custom of Kerala and Tamil Nadu "
            "as practised today, and we know no old verse for it."
        ),
        main_text=" ".join(
            paragraph for part in parts for paragraph in part.paragraphs
        ),
        facts=(
            ("Looks ahead", f"{SANDHI_YEARS} years"),
            ("Usual distance", "Six months"),
            ("In Kerala often", "A year"),
            ("Dasha used", "Vimshottari, from the Moon star of each chart"),
            ("Old verse", "None that we know"),
        ),
        parts=parts,
        helps=(
            "Write the next change of each chart into one shared calendar. "
            "Where two changes lie close together, leave room for both to "
            "get used to the new tone, and do not plan every other big "
            f"change for the same months. {CONSENT}"
        ),
        steps=south_steps(),
        rules=(
            f"The changes of mahadasha of the next {SANDHI_YEARS} years "
            "come from the Vimshottari dasha, counted from the Moon star of "
            "each chart.",
            f"Six months are counted as {NEAR_DAYS} days. The wider rule, "
            "often used in Kerala, is a year.",
            "Only the two changes that lie closest together are held "
            "against the rule.",
        ),
        source=(
            "We know no old verse for this rule, and the sites that "
            "describe it name none, so this page names none. The distance "
            "of six months or a year is a custom as practised today in "
            "Kerala and Tamil Nadu."
        ),
        related=(
            LinkGroup("The other check", (
                Link("Papasamyam", "papasamyam"),
            )),
            LinkGroup("The nine mahadashas", tuple(
                dasha_link(planet) for planet, _ in DASHA_SEQUENCE
            )),
        ),
    )


def build_pages() -> dict[str, LearnPage]:
    """Gives every learning page, {slug: page}, in the order of the groups."""
    pages = []
    for planet in PLANETS:
        for house in range(1, 13):
            pages.append(planet_in_house_page(planet, house))
    for planet in PLANETS:
        for sign in SIGNS:
            pages.append(planet_in_sign_page(planet, sign))
    for ruled in range(1, 13):
        for house in range(1, 13):
            pages.append(lord_in_house_page(ruled, house))
    for index in range(27):
        pages.append(star_page(index))
    for index in range(12):
        pages.append(sign_page(index))
    for planet, _ in DASHA_SEQUENCE:
        pages.append(dasha_page(planet))
    pages += [papasamyam_page(), dasa_sandhi_page()]
    return {page.slug: page for page in pages}


PAGES = build_pages()


# --- The lists on the group pages ------------------------------------------

def group_lists(group: Group) -> list[LinkGroup]:
    """Takes a group. Gives its pages as headed rows of links."""
    if group.slug == "planets-in-houses":
        return [
            LinkGroup(planet, tuple(
                Link(f"{ordinal(house)} house", house_slug(planet, house))
                for house in range(1, 13)
            ))
            for planet in PLANETS
        ]
    if group.slug == "planets-in-signs":
        return [
            LinkGroup(planet, tuple(
                Link(sign_label(sign), sign_slug(planet, sign))
                for sign in SIGNS
            ))
            for planet in PLANETS
        ]
    if group.slug == "house-lords":
        return [
            LinkGroup(
                f"Lord of the {ordinal(ruled)} house ({area(ruled)})",
                tuple(
                    Link(f"in the {ordinal(house)}", lord_slug(ruled, house))
                    for house in range(1, 13)
                ),
            )
            for ruled in range(1, 13)
        ]
    if group.slug == "nakshatras":
        return [LinkGroup("", tuple(
            Link(f"{name} ({NAKSHATRA_MEANINGS[name].lord})", star_slug(name))
            for name in NAKSHATRAS
        ))]
    if group.slug == "mahadashas":
        return [LinkGroup("", tuple(
            Link(f"{planet} mahadasha ({years} years)", dasha_slug(planet))
            for planet, years in DASHA_SEQUENCE
        ))]
    if group.slug == "marriage-checks":
        return [LinkGroup("", tuple(
            Link(page.heading, page.slug) for page in PAGES.values()
            if page.group == group.slug
        ))]
    return [LinkGroup("", tuple(
        Link(sign_label(sign), rashi_slug(sign)) for sign in SIGNS
    ))]


# --- Facts for search engines ----------------------------------------------

def crumbs_data(crumbs: list[tuple[str, str]]) -> dict:
    """Takes [(name, full address)]. Gives the breadcrumb list (JSON-LD)."""
    items = []
    for position, (name, address) in enumerate(crumbs, start=1):
        items.append({
            "@type": "ListItem", "position": position, "name": name,
            "item": address,
        })
    return {
        "@context": CONTEXT, "@type": "BreadcrumbList",
        "itemListElement": items,
    }


def article_data(page: LearnPage, address: str, page_url: str) -> dict:
    """Takes a page, the site's address and the page's address.

    Gives the Article facts. There is no date, because the tables have none
    that a reader could check.
    """
    brand = {
        "@type": "Organization", "name": BRAND, "url": f"{address}/",
        "logo": f"{address}/static/icon.svg",
    }
    return {
        "@context": CONTEXT,
        "@type": "Article",
        "headline": page.heading,
        "description": page.description,
        "url": page_url,
        "mainEntityOfPage": page_url,
        "inLanguage": "en-IN",
        "articleSection": GROUP_OF_SLUG[page.group].name,
        "image": f"{address}/static/share.png",
        "author": brand,
        "publisher": brand,
    }


# --- The routes ------------------------------------------------------------

def learn_paths() -> list[str]:
    """Gives the addresses of all learning pages, for the sitemap."""
    paths = [url_for("learn_index")]
    for group in GROUPS:
        paths.append(url_for("learn_page", slug=group.slug))
    for slug in PAGES:
        paths.append(url_for("learn_page", slug=slug))
    return paths


def add_learn_pages(app: Flask) -> None:
    """Takes the app. Adds /learn and its pages, and lists them in the sitemap.

    info_pages.sitemap() reads the functions in app.extensions["sitemap"].
    """
    app.extensions.setdefault("sitemap", []).append(learn_paths)

    def trail_of(*steps: tuple[str, str]) -> dict:
        """Takes (name, path) steps after "Learn", the open page last.

        Gives what the page needs: the breadcrumb links above it, the
        name of the open page, its full address and the facts for search
        engines (the breadcrumb list, to which a page may add more).
        """
        address = site_address(app)
        trail = [("Home", url_for("home")), ("Learn", url_for("learn_index"))]
        trail += list(steps)
        full = [(name, address + path) for name, path in trail]
        return {
            "crumbs": trail[:-1],
            "here": trail[-1][0],
            "public_url": full[-1][1],
            "structured_data": [crumbs_data(full)],
        }

    @app.get("/learn")
    def learn_index():
        """Gives the index of the learning pages."""
        counts = {}
        for page in PAGES.values():
            counts[page.group] = counts.get(page.group, 0) + 1
        return render_template(
            "learn_index.html", groups=GROUPS, counts=counts, **trail_of(),
        )

    @app.get("/learn/<slug>")
    def learn_page(slug):
        """Takes a slug. Gives a group page or a learning page."""
        group = GROUP_OF_SLUG.get(slug)
        if group:
            return render_template(
                "learn_group.html", group=group, lists=group_lists(group),
                **trail_of((group.name, url_for("learn_page", slug=slug))),
            )
        page = PAGES.get(slug)
        if page is None:
            abort(404)
        group = GROUP_OF_SLUG[page.group]
        trail = trail_of(
            (group.name, url_for("learn_page", slug=group.slug)),
            (page.heading, url_for("learn_page", slug=slug)),
        )
        article = article_data(page, site_address(app), trail["public_url"])
        trail["structured_data"].insert(0, article)
        today = day_in_india(app.config["NOW"]())
        return render_template(
            "learn.html", page=page, group=group,
            steps=step_links(page.steps, today), **trail,
        )
