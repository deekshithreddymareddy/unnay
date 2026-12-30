"""Simple traditional remedies for the nine planets, and how one is picked.

Only what is free or costs a handful of food: the name of the planet, a small
gift of food, a temple, a kind act. The owner of this site decided on
29 December 2026: no stones, no paid pujas, no promises and no fasting.

Where each line comes from (BPHS is Brihat Parashara Hora Shastra):

who is honoured  the planet that troubles a person at a given time: BPHS
                 84.26-27; the one that stands badly in a dasha or in the
                 sky: Phaladeepika 26.49
mantra           the plain "I bow to" form of the planet's Sanskrit name, which
                 everyone may say. The seed mantras are learned from a teacher,
                 so they are left out
28 and 108       the number of offerings in BPHS 84.21-22; 11 is custom
gift             the grain of each planet: Phaladeepika 2.28; the cooked rice
                 of each planet: BPHS 84.23-24. For Rahu the verse names meat,
                 so only the grain is used
temple           the places of the planets: Phaladeepika 2.15-16 (Sun, Moon,
                 Mercury, Saturn); the deity of each planet: BPHS 33.63-74
                 (Sun, Moon, Mars, Venus, Rahu, Ketu); for Jupiter the hymn to
                 Shiva in BPHS 53.31, 54.20-22, 56.6-7 and 58.65-66
hymn             the remedies of the antardashas in BPHS 52 to 59. Hanuman for
                 Mars and Saturn is a later custom, and the text says so
kind act         the people and things of each planet: Phaladeepika 2.1-7. The
                 act itself is our own; for Rahu and Ketu the book names nobody
"""

from dataclasses import dataclass
from datetime import datetime

from .chart import Chart
from .planet_rules import join_words, start_with_the, with_the
from .question_strength import SCORED_PLANETS, score_planet
from .shadbala import shadbala


@dataclass(frozen=True)
class Remedy:
    """What tradition offers for one planet."""

    mantra: str  # in English letters
    script: str  # in Devanagari
    meaning: str
    day: str  # "" for Rahu and Ketu, which have no weekday of their own
    when: str  # goes on after the number of times: "on a Sunday"
    hymn: str  # for those who like a longer text
    gift: str
    temple: str
    act: str


REMEDIES = {
    "Sun": Remedy(
        "Om Suryaya Namah", "ॐ सूर्याय नमः", "Om, I bow to Surya, the Sun",
        "Sunday", "on a Sunday morning",
        "the Aditya Hridayam, the hymn to the Sun",
        "Wheat, or rice cooked with jaggery.",
        "A Shiva temple, or a quiet minute outdoors at sunrise.",
        "Give time to a father or grandfather, or to an older person who has "
        "been a guide.",
    ),
    "Moon": Remedy(
        "Om Chandraya Namah", "ॐ चन्द्राय नमः",
        "Om, I bow to Chandra, the Moon",
        "Monday", "on a Monday evening",
        "a hymn to the Goddess Durga",
        "Rice, or rice cooked in milk (kheer).",
        "A temple of the Goddess, such as Parvati or Durga.",
        "Give time to a mother or grandmother, or to someone who has given "
        "care.",
    ),
    "Mars": Remedy(
        "Om Mangalaya Namah", "ॐ मङ्गलाय नमः", "Om, I bow to Mangala, Mars",
        "Tuesday", "on a Tuesday",
        "the Hanuman Chalisa, a later custom",
        "Toor dal or red lentils.",
        "A temple of Kartikeya (Murugan). Many people go to Hanuman.",
        "Help a brother, a sister or a cousin with something practical.",
    ),
    "Mercury": Remedy(
        "Om Budhaya Namah", "ॐ बुधाय नमः", "Om, I bow to Budha, Mercury",
        "Wednesday", "on a Wednesday",
        "the Vishnu Sahasranama, the thousand names of Vishnu",
        "Whole green gram (moong).",
        "A Vishnu temple, also one of Rama or Krishna.",
        "Help a student for an hour, or pass on a good book.",
    ),
    "Jupiter": Remedy(
        "Om Gurave Namah", "ॐ गुरवे नमः",
        "Om, I bow to Guru, the teacher, Jupiter",
        "Thursday", "on a Thursday",
        "the Shiva Sahasranama, the thousand names of Shiva",
        "Bengal gram (chana dal), or rice with curd.",
        "A Shiva temple, or a quiet minute under a peepal tree.",
        "Thank a teacher, and pass on something learned from one.",
    ),
    "Venus": Remedy(
        "Om Shukraya Namah", "ॐ शुक्राय नमः", "Om, I bow to Shukra, Venus",
        "Friday", "on a Friday",
        "a hymn to Lakshmi or Durga",
        "Black-eyed beans (lobia), or rice with ghee.",
        "A Lakshmi temple.",
        "Give away clothes in good condition, clean and folded.",
    ),
    "Saturn": Remedy(
        "Om Shanaishcharaya Namah", "ॐ शनैश्चराय नमः",
        "Om, I bow to Shanaishchara, the slow one, Saturn",
        "Saturday", "on a Saturday",
        "the Hanuman Chalisa, a later custom",
        "Black sesame, or rice cooked with sesame.",
        "A temple of Shasta (Ayyappa). Many people go to Hanuman.",
        "Thank someone whose hard work makes the day easier, and pay such "
        "people on time.",
    ),
    "Rahu": Remedy(
        "Om Rahave Namah", "ॐ राहवे नमः", "Om, I bow to Rahu",
        "", "on any day",
        "a prayer to the Goddess Durga",
        "Black gram (urad).",
        "A Durga temple.",
        "Be good company to someone who is new or left out.",
    ),
    "Ketu": Remedy(
        "Om Ketave Namah", "ॐ केतवे नमः", "Om, I bow to Ketu",
        "", "on any day",
        "a hymn to Ganesha or to the Goddess Durga",
        "Horse gram (kulthi), or a mix of grains.",
        "A Ganesha temple.",
        "Give food or water to an animal that needs it.",
    ),
}

# Said before a new beginning.
GANESHA = {
    "script": "ॐ गणेशाय नमः", "latin": "Om Ganeshaya Namah",
    "meaning": "Om, I bow to Ganesha",
}
TIMES = "11, 28 or 108 times"


def mantra_of(planet: str) -> dict:
    """Takes a planet. Gives its mantra in both scripts, with the meaning."""
    remedy = REMEDIES[planet]
    return {
        "script": remedy.script, "latin": remedy.mantra,
        "meaning": remedy.meaning,
    }


def least_strong(chart: Chart) -> tuple[str, int] | None:
    """Gives the planet with the least of the Shadbala it needs, and how much
    it has in percent. None where there is no Shadbala."""
    found = shadbala(chart)
    if found is None:
        return None
    least = min(found, key=lambda name: found[name].share)
    return least, round(found[least].share * 100)


ENOUGH = " That is enough, so read this as care and not as repair."
POINTS_FIRST = (
    'Our point table, shown under "Which is my strongest planet?", goes '
    "mainly by sign and house, and it gives {who} the {end} points."
)
SHADBALA_ADDS = (
    " Shadbala also counts the hour of birth, the planet's movement and "
    "the aspects on it."
)


def least_words(name: str, percent: int) -> str:
    """Says by which count a planet has the least strength, and whether it
    has enough all the same."""
    text = (
        f"Of your seven planets, {with_the(name)} has the least strength: "
        f"{percent}% of what the classical count (Shadbala) asks for."
    )
    return text + ENOUGH if percent >= 100 else text


def beside_points(chart: Chart, name: str) -> str:
    """The free kundli page ranks the planets by our own points too, and in
    seven charts of ten that table calls another planet the weakest. Gives
    the sentences that say so, or "" where the two counts agree."""
    totals = {
        planet: score_planet(chart, planet)["total"]
        for planet in SCORED_PLANETS
    }
    fewest = [
        planet for planet in SCORED_PLANETS
        if totals[planet] == min(totals.values())
    ]
    if name in fewest:
        return ""
    if totals[name] == max(totals.values()):
        first = POINTS_FIRST.format(who=with_the(name), end="most")
    else:
        who = join_words([with_the(planet) for planet in fewest])
        first = POINTS_FIRST.format(who=who, end="fewest")
    return first + SHADBALA_ADDS


def for_kundli(chart: Chart, now: datetime) -> list[dict]:
    """The one or two remedies of the free kundli: for the planet of the
    mahadasha that runs now, and for the one with the least strength.

    "why" is the short reason of the kundli file, which has five full pages.
    The page has room for "on_page", the same with the percent explained,
    and for "beside", which is about the point table of the page."""
    reasons: dict[str, list[str]] = {}
    fuller: dict[str, list[str]] = {}
    running = chart.dasha.at(now)
    if running is not None:
        lord = running[0].lord
        reasons[lord] = [
            f"{start_with_the(lord)} rules the mahadasha that runs now."
        ]
        fuller[lord] = list(reasons[lord])
    least = least_strong(chart)
    beside = {}
    if least is not None:
        name, percent = least
        reasons.setdefault(name, []).append(
            f"{start_with_the(name)} is the least strong of your seven planets "
            f"(Shadbala {percent}%)."
        )
        fuller.setdefault(name, []).append(least_words(name, percent))
        beside[name] = beside_points(chart, name)
    return [
        {
            "planet": name, "why": " ".join(why),
            "on_page": " ".join(fuller[name]),
            "beside": beside.get(name, ""),
            "mantra": mantra_of(name),
            "say": f"this line {TIMES}, {REMEDIES[name].when}.",
            "give": REMEDIES[name].gift[0].lower() + REMEDIES[name].gift[1:],
        }
        for name, why in reasons.items()
    ]
