"""Your chart in brief: five short texts at the top of the free kundli.

The first three come from tables of what the old books say about the Moon sign,
the birth star and the lagna. The last two are short forms of the free
questions "current dasha" and "strongest planet". No AI.

Only calm traits of character were taken from the books. What they say about
illness, death, looks, marriages, children and caste is left out on purpose.
"""

from datetime import datetime

from .chart import Chart
from .planet_rules import houses_touched, join_words
from .question_dasha import answer_dasha
from .question_strength import PLANET_MEANINGS, answer_strength
from .spouse_timing import NODES

# The verses are numbered as in these English translations:
# Brihat Jataka: N. Chidambaram Iyer (1885) and V. Subrahmanya Sastri.
# Phaladeepika and Jataka Parijata: V. Subrahmanya Sastri.
# Horasara: R. Santhanam.
# Saravali: an English text on archive.org that does not name its translator.
# "Satyacharya" is an older author. Iyer quotes his verses on the twelve lagnas
# in the notes to Brihat Jataka 18.20.

# Moon sign: (text, where it is written)
MOON_SIGNS = {
    "Aries": (
        "Tradition links this Moon with courage, and with anger that passes "
        "quickly. It is also said to give pride, a love of travel and skill "
        "in helping others.",
        "Brihat Jataka 17.1",
    ),
    "Taurus": (
        "Tradition links this Moon with patience, generosity and firm "
        "friendships. People with it are said to bear hard times calmly, and "
        "to enjoy good food.",
        "Brihat Jataka 17.2",
    ),
    "Gemini": (
        "Tradition links this Moon with a sharp mind, a sense of humour and "
        "sweet speech. People with it are said to love music and to guess "
        "well what others are thinking.",
        "Brihat Jataka 17.3",
    ),
    "Cancer": (
        "Tradition links this Moon with loyal friendship and a heart that is "
        "won by kind words. People with it are said to love water and green "
        "places.",
        "Brihat Jataka 17.4",
    ),
    "Leo": (
        "Tradition links this Moon with courage, generosity and firm "
        "principles. People with it are said to be proud and close to their "
        "mother, and to stay angry over small things for long.",
        "Brihat Jataka 17.5",
    ),
    "Virgo": (
        "Tradition links this Moon with modesty, truthfulness and gentle "
        "speech. People with it are said to love learning and to have skill "
        "in arts such as music and painting.",
        "Brihat Jataka 17.6",
    ),
    "Libra": (
        "Tradition links this Moon with intelligence, honesty and respect "
        "for holy people. People with it are said to enjoy travel, to be "
        "good at trade and to help their relatives.",
        "Brihat Jataka 17.7",
    ),
    "Scorpio": (
        "Tradition links this Moon with hard work, skill and courage. People "
        "with it are also said to win respect, and to keep much to "
        "themselves.",
        "Saravali 23.51 and Brihat Jataka 17.8",
    ),
    "Sagittarius": (
        "Tradition links this Moon with good speech, generosity and an "
        "inventive mind that is busy with many things. People with it are "
        "said to yield to kindness, never to force.",
        "Brihat Jataka 17.9",
    ),
    "Capricorn": (
        "Tradition links this Moon with love of family, inner strength and a "
        "friendly manner. People with it are said to work slowly, to listen "
        "to advice and to have a gift for writing.",
        "Brihat Jataka 17.10",
    ),
    "Aquarius": (
        "Tradition links this Moon with attachment to friends and a love of "
        "flowers and perfume. People with it are said to keep going on long "
        "roads without tiring.",
        "Brihat Jataka 17.11",
    ),
    "Pisces": (
        "Tradition links this Moon with learning, music and the fine arts. "
        "People with it are said to speak politely and to win over even "
        "unfriendly people, though they can be a little irritable.",
        "Brihat Jataka 17.12 and Saravali 23.79",
    ),
}

# Birth star: (text, where it is written)
BIRTH_STARS = {
    "Ashwini": (
        "The old books describe people of this star as intelligent, skilled "
        "in their work and well liked, with a taste for ornaments.",
        "Brihat Jataka 16.1",
    ),
    "Bharani": (
        "The old books describe people of this star as truthful and able, the "
        "kind who carry a task through to the end.",
        "Brihat Jataka 16.1",
    ),
    "Krittika": (
        "The old books describe people of this star as energetic and often "
        "well known, with useful learning and a hearty appetite.",
        "Brihat Jataka 16.2 and Jataka Parijata 9.84",
    ),
    "Rohini": (
        "The old books describe people of this star as truthful, clean in "
        "their habits and sweet in speech, with a settled mind.",
        "Brihat Jataka 16.2",
    ),
    "Mrigashira": (
        "The old books describe people of this star as active, able and good "
        "with words, though a little timid and quick to change their mind.",
        "Brihat Jataka 16.3",
    ),
    "Ardra": (
        "The old books describe people of this star as strong and proud, "
        "with much self-respect, though restless in mind.",
        "Brihat Jataka 16.3, Jataka Parijata 9.85 and Horasara 28.6",
    ),
    "Punarvasu": (
        "The old books describe people of this star as patient, good-natured "
        "and quiet, and happy with simple things.",
        "Brihat Jataka 16.4",
    ),
    "Pushya": (
        "The old books describe people of this star as calm, learned and "
        "generally liked, with control over their desires and a wish to do "
        "good.",
        "Brihat Jataka 16.5",
    ),
    "Ashlesha": (
        "The old books describe people of this star as wise, good speakers "
        "who can lead others, though quick to change their mind.",
        "Horasara 28.9",
    ),
    "Magha": (
        "The old books describe people of this star as hard-working and "
        "respectful to the gods and their ancestors, with some pride.",
        "Brihat Jataka 16.6 and Jataka Parijata 9.86",
    ),
    "Purva Phalguni": (
        "The old books describe people of this star as sweet in speech, open-"
        "handed with gifts and fond of wandering.",
        "Brihat Jataka 16.6",
    ),
    "Uttara Phalguni": (
        "The old books describe people of this star as well liked and "
        "grateful, the kind who earn through their own learning and enjoy "
        "comfort.",
        "Brihat Jataka 16.7 and Jataka Parijata 9.86",
    ),
    "Hasta": (
        "The old books describe people of this star as active and bold, and "
        "as friends of the learned.",
        "Brihat Jataka 16.7 and Jataka Parijata 9.87",
    ),
    "Chitra": (
        "The old books describe people of this star as careful and good-"
        "natured, with a sense of honour and a love of colourful clothes and "
        "flowers.",
        "Brihat Jataka 16.8 and Jataka Parijata 9.87",
    ),
    "Swati": (
        "The old books describe people of this star as mild, kind and sweet "
        "in speech, with self-control and a good head for trade.",
        "Brihat Jataka 16.8",
    ),
    "Vishakha": (
        "The old books describe people of this star as clever speakers who "
        "respect their teachers and the learned, though quick to argue.",
        "Brihat Jataka 16.9 and Horasara 28.16",
    ),
    "Anuradha": (
        "The old books describe people of this star as kind and virtuous, "
        "with a love of moving from place to place and little patience when "
        "hungry.",
        "Brihat Jataka 16.9 and Horasara 28.17",
    ),
    "Jyeshtha": (
        "The old books describe people of this star as cheerful, contented "
        "and virtuous, though with a quick temper.",
        "Brihat Jataka 16.10",
    ),
    "Mula": (
        "The old books describe people of this star as firm in their views "
        "yet gentle towards others, with some pride and a liking for comfort.",
        "Brihat Jataka 16.10",
    ),
    "Purva Ashadha": (
        "The old books describe people of this star as proud, calm in mind "
        "and loyal to their friends.",
        "Brihat Jataka 16.11 and Jataka Parijata 9.88",
    ),
    "Uttara Ashadha": (
        "The old books describe people of this star as well-behaved and "
        "grateful, with many friends and a clear sense of what is right.",
        "Brihat Jataka 16.11",
    ),
    "Shravana": (
        "The old books describe people of this star as learned and devout, "
        "and often well known.",
        "Brihat Jataka 16.12 and Jataka Parijata 9.89",
    ),
    "Dhanishta": (
        "The old books describe people of this star as brave, generous with "
        "gifts and fond of music, though also keen on money.",
        "Brihat Jataka 16.12",
    ),
    "Shatabhisha": (
        "The old books describe people of this star as truthful, daring and "
        "independent, though blunt in speech and quick to jump into things.",
        "Brihat Jataka 16.13",
    ),
    "Purva Bhadrapada": (
        "The old books describe people of this star as clever and dutiful, "
        "able to build up money and careful about spending it.",
        "Brihat Jataka 16.13 and Horasara 28.25",
    ),
    "Uttara Bhadrapada": (
        "The old books describe people of this star as good speakers, happy "
        "and virtuous, with a gentle and generous nature.",
        "Brihat Jataka 16.14 and Jataka Parijata 9.90",
    ),
    "Revati": (
        "The old books describe people of this star as liked by everyone, "
        "brave and honest, never wanting what belongs to others.",
        "Brihat Jataka 16.14",
    ),
}

# Lagna: (text, where it is written)
LAGNAS = {
    "Aries": (
        "With this sign rising, a person is said to come across as fiery and "
        "always on the move, yet ready to help brothers and relatives.",
        "Phaladeepika 9.1 and Satyacharya",
    ),
    "Taurus": (
        "With this sign rising, a person is said to come across as calm, "
        "generous and forgiving, and able to bear hardship.",
        "Phaladeepika 9.2 and Jataka Parijata 9.104",
    ),
    "Gemini": (
        "With this sign rising, a person is said to come across as sweet in "
        "speech, quick to read other people's thoughts, and fond of music and "
        "of home.",
        "Phaladeepika 9.3 and Satyacharya",
    ),
    "Cancer": (
        "With this sign rising, a person is said to come across as "
        "intelligent, soft in voice and surrounded by friends, though a "
        "little timid.",
        "Phaladeepika 9.4, Jataka Parijata 9.105 and Satyacharya",
    ),
    "Leo": (
        "With this sign rising, a person is said to come across as strong, "
        "energetic and firm in mind, with some pride and a temper that small "
        "things can stir.",
        "Phaladeepika 9.5 and Satyacharya",
    ),
    "Virgo": (
        "With this sign rising, a person is said to come across as modest, "
        "truthful and kind in speech, with sound judgement and skill in many "
        "kinds of work.",
        "Phaladeepika 9.6 and Jataka Parijata 9.106",
    ),
    "Libra": (
        "With this sign rising, a person is said to come across as calm and "
        "fair in an argument, and clever in trade, though slow to decide.",
        "Phaladeepika 9.7 and Jataka Parijata 9.107",
    ),
    "Scorpio": (
        "With this sign rising, a person is said to come across as proud and "
        "a little stern, someone who takes charge and looks after a large "
        "family.",
        "Jataka Parijata 9.108 and Satyacharya",
    ),
    "Sagittarius": (
        "With this sign rising, a person is said to come across as a good "
        "speaker, generous and intent on work, and won over only by kindness.",
        "Phaladeepika 9.9",
    ),
    "Capricorn": (
        "With this sign rising, a person is said to come across as brave and "
        "often on the move, slow to start but sure to finish a task once "
        "taken up.",
        "Phaladeepika 9.10",
    ),
    "Aquarius": (
        "With this sign rising, a person is said to come across as able to "
        "keep going on long roads and fond of flowers and perfume, though a "
        "little stern at first.",
        "Phaladeepika 9.11 and Satyacharya",
    ),
    "Pisces": (
        "With this sign rising, a person is said to come across as learned, "
        "spirited and kind to friends, and grateful for past favours.",
        "Phaladeepika 9.12 and Jataka Parijata 9.109",
    ),
}

# The same life areas as HOUSE_AREAS in planet_rules.py, cut down to one or two
# words, because two planets with three houses each must fit in two sentences.
SHORT_AREAS = {
    1: ("self",),
    2: ("family", "money"),
    3: ("effort", "siblings"),
    4: ("home",),
    5: ("study", "love"),
    6: ("work", "competition"),
    7: ("partner",),
    8: ("change", "research"),
    9: ("luck", "teachers"),
    10: ("career",),
    11: ("gains", "friends"),
    12: ("expenses", "time abroad"),
}

DASHA_SOURCE = (
    "Brihat Parashara Hora Shastra 46 to 48, the Vimshottari periods"
)
STRENGTH_SOURCE = (
    "Our point table, shown under \"Which is my strongest planet?\""
)

# With more planets than this at the top, only their names fit.
MOST_PLANETS_EXPLAINED = 3


def moon_item(chart: Chart) -> dict:
    """Takes a chart. Gives the text about the Moon sign."""
    moon = chart.planets["Moon"].point
    text, source = MOON_SIGNS[moon.sign]
    return {
        "title": f"Moon in {moon.sign} ({moon.rashi} rashi)",
        "text": text,
        "source": f"{source}, the Moon in the signs",
    }


def star_item(chart: Chart) -> dict:
    """Takes a chart. Gives the text about the birth star."""
    text, source = BIRTH_STARS[chart.nakshatra]
    return {
        "title": f"Birth star {chart.nakshatra} (nakshatra)",
        "text": text,
        "source": f"{source}, the birth stars",
    }


def lagna_item(chart: Chart) -> dict:
    """Takes a chart. Gives the text about the lagna."""
    lagna = chart.lagna.point
    text, source = LAGNAS[lagna.sign]
    # Nobody would find "Satyacharya" alone, so the place is named as well.
    source = source.replace(
        "Satyacharya", "Satyacharya (notes to Brihat Jataka 18.20)"
    )
    return {
        "title": f"{lagna.rashi} lagna ({lagna.sign} rising)",
        "text": text,
        "source": f"{source}, the rising signs",
    }


def with_article(planet: str) -> str:
    """Takes a planet. Gives "the Sun", "the Moon", or just "Mars"."""
    if planet in ("Sun", "Moon"):
        return f"the {planet}"
    return planet


def start_sentence(text: str) -> str:
    """Takes a text. Gives it with a capital first letter."""
    return text[0].upper() + text[1:]


def month_and_year(chart: Chart, moment: datetime) -> str:
    """Takes a moment. Gives "June 2030", by the clock of the birth place."""
    local = moment.astimezone(chart.local_time.tzinfo)
    return f"{local:%B %Y}"


def short_areas_text(chart: Chart, planet: str) -> str:
    """Takes a dasha lord. Gives its life areas, such as "money and career".

    They belong to the houses it rules and the one it sits in. Rahu and Ketu
    rule no sign. They are read through the lord of their sign, as in the free
    question, so its houses are added to the one they sit in.
    """
    houses = set(houses_touched(chart, planet))
    if planet in NODES:
        sign_lord = chart.planets[planet].point.sign_lord
        houses.update(houses_touched(chart, sign_lord))
    words = []
    for house in sorted(houses):
        for word in SHORT_AREAS[house]:
            words.append(word)
    return join_words(words)


def no_period_item(chart: Chart, now: datetime) -> dict:
    """Takes a chart in which no period is running now. Gives the text.

    That happens before birth and after the last period of the list.
    """
    if now < chart.utc_time:
        first = chart.dasha.mahadashas[0]
        end = month_and_year(chart, first.end)
        title = "Dasha periods start at birth"
        text = (
            f"The birth time is still ahead, so no period is running yet. The "
            f"first one will be the {first.lord} mahadasha, until {end}."
        )
    else:
        last = chart.dasha.mahadashas[-1]
        end = month_and_year(chart, last.end)
        title = "No dasha period now"
        text = (
            f"The full round of dasha periods takes 120 years. The list for "
            f"this chart ended in {end}, so no period is running now."
        )
    return {"title": title, "text": text, "source": DASHA_SOURCE}


def dasha_item(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the current time. Gives the text about the dasha."""
    answer = answer_dasha(chart, now)
    if answer is None:
        return no_period_item(chart, now)

    # The answer has the dates as finished texts with a day. Here only the
    # month and the year are shown, so the periods themselves are needed.
    maha, antar = chart.dasha.at(now)
    maha_end = month_and_year(chart, maha.end)
    antar_end = month_and_year(chart, antar.end)
    maha_name = with_article(maha.lord)
    maha_areas = short_areas_text(chart, maha.lord)

    if maha.lord == antar.lord:
        text = (
            f"{start_sentence(maha_name)} leads both the long period, until "
            f"{maha_end}, and the shorter one inside it, until {antar_end}. "
            f"They tend to bring up: {maha_areas}."
        )
    else:
        antar_name = with_article(antar.lord)
        antar_areas = short_areas_text(chart, antar.lord)
        text = (
            f"{start_sentence(maha_name)} leads the long period, until "
            f"{maha_end}. It tends to bring up: {maha_areas}. The shorter "
            f"one, until {antar_end}, belongs to {antar_name}: {antar_areas}."
        )
    return {
        "title": f"Now: {maha.lord} mahadasha, {antar.lord} antardasha",
        "text": text,
        "source": DASHA_SOURCE,
    }


def strength_item(chart: Chart) -> dict:
    """Takes a chart. Gives the text about the strongest planet or planets."""
    strongest = answer_strength(chart)["ranking"][0]
    planets = strongest["planets"]
    names = strongest["names"]

    if len(planets) == 1:
        stands_for, shows_as = PLANET_MEANINGS[planets[0]]
        return {
            "title": f"Strongest planet: {names}",
            "text": (
                f"{start_sentence(with_article(planets[0]))} scores highest in this chart. "
                f"It stands for {stands_for}, and its strength often shows "
                f"as {shows_as}."
            ),
            "source": STRENGTH_SOURCE,
        }

    in_sentence = []
    for planet in planets:
        in_sentence.append(with_article(planet))
    text = (
        f"{start_sentence(join_words(in_sentence))} share the highest score."
    )
    if len(planets) <= MOST_PLANETS_EXPLAINED:
        meanings = []
        for planet in planets:
            stands_for = PLANET_MEANINGS[planet][0]
            meanings.append(
                f"{start_sentence(with_article(planet))} stands for "
                f"{stands_for}"
            )
        text = f"{text} {'. '.join(meanings)}."
    else:
        text = f"{text} No single planet stands out in this chart."
    return {
        "title": f"Strongest planets: {names}",
        "text": text,
        "source": STRENGTH_SOURCE,
    }


def chart_brief(chart: Chart, now: datetime) -> list[dict]:
    """Takes a chart and the current time (with a time zone).

    Gives five dicts with "title", "text" and "source", in this order: Moon
    sign, birth star, lagna, current dasha, strongest planet.
    """
    return [
        moon_item(chart),
        star_item(chart),
        lagna_item(chart),
        dasha_item(chart, now),
        strength_item(chart),
    ]
