"""Ashtakoota: the old count of 36 points between two Moons.

Eight kootas are compared, worth 1 to 8 points. Only the two Moons count: their
sign, nakshatra and pada. Everything else in the two charts plays no part.

Sources (MC is Muhurta Chintamani, chapter 6, numbered as in the edition of
Kedar Datt Joshi; Maniprabha and Piyushadhara are commentaries on it):

- The eight kootas and their most points: MC 6.21.
- The points inside a koota: Daivajna Manohara, quoted in Piyushadhara.
- Custom, not in a verse: the half point in Vashya, which of the yoni pairs get
  1, 2 or 3 points, the mark of 18, and that the points stay as they are when
  tradition sets a 0 aside.

The old tables have a side for the bride and one for the groom. With our tables
this only changes Varna and Gana. Every table here is [bride][groom].

The words "bride" and "groom" only say from which side the tables are counted.
"""

from dataclasses import dataclass

from .chart import Chart
from .constants import NAKSHATRAS, SIGN_LORDS, SIGNS
from .planet_rules import count_houses, friendship
from .spouse_timing import ordinal

MOST_POINTS = 36
USUAL_MARK = 18  # custom: half of the points. The verses name no limit.
# The average over all 108 x 108 pairs of padas. A test works it out again.
AVERAGE_POINTS = 20.8

BRIDE = "bride"
GROOM = "groom"

# id, name, most points, what it is read for (in our own words)
KOOTAS = (
    ("varna", "Varna", 1, "outlook on life"),
    ("vashya", "Vashya", 2, "pull and influence"),
    ("tara", "Tara", 3, "how the two birth stars support each other"),
    ("yoni", "Yoni", 4, "instinct and closeness"),
    ("maitri", "Graha Maitri", 5, "friendship of the two minds"),
    ("gana", "Gana", 6, "temperament"),
    ("bhakoot", "Bhakoot", 7, "family life and shared plans"),
    ("nadi", "Nadi", 8, "inner rhythm"),
)

# --- Varna -----------------------------------------------------------------
# The four groups of the signs, 1 to 4 (MC 6.22, Narada Samhita 29.140). The old
# names are those of the four varnas. Here they are only names of sign groups
# and have nothing to do with a person's caste, as Joshi says on this verse. So
# our pages only show the numbers.
VARNA_OF_SIGN = (2, 3, 4, 1, 2, 3, 4, 1, 2, 3, 4, 1)

# --- Vashya ----------------------------------------------------------------
# The groups are those of Piyushadhara on MC 6.23 and Maniprabha p. 177. The
# points are the chart in Maniprabha p. 176, which is the same from both sides.
VASHYA_OF_SIGN = (
    "four-footed", "four-footed", "human", "water", "four-footed", "human",
    "human", "scorpion", "four-footed", "water", "water", "water",
)
VASHYA_GROUPS = ("human", "four-footed", "water", "scorpion")
VASHYA_POINTS = (
    (2, 1, 0.5, 1),
    (1, 2, 1, 0),
    (0.5, 1, 2, 1),
    (1, 0, 1, 2),
)

# --- Tara ------------------------------------------------------------------
TARA_BAD = (3, 5, 7)  # MC 6.24
TARA_GOOD_POINTS = 1.5  # for each of the two directions

# --- Yoni ------------------------------------------------------------------
# The animals and the seven pairs with 0 are from MC 6.25-26. The steps 1 to 3
# follow a commonly used table; the printed editions differ from each other.
YONI_GROUPS = (
    "Horse", "Elephant", "Sheep", "Serpent", "Dog", "Cat", "Rat", "Cow",
    "Buffalo", "Tiger", "Deer", "Monkey", "Mongoose", "Lion",
)
YONI_OF_STAR = (
    "Horse", "Elephant", "Sheep", "Serpent", "Serpent", "Dog", "Cat", "Sheep",
    "Cat", "Rat", "Rat", "Cow", "Buffalo", "Tiger", "Buffalo", "Tiger", "Deer",
    "Deer", "Dog", "Monkey", "Mongoose", "Monkey", "Lion", "Horse", "Lion",
    "Cow", "Elephant",
)
YONI_POINTS = (
    (4, 2, 2, 3, 2, 2, 2, 1, 0, 1, 3, 3, 2, 1),
    (2, 4, 3, 3, 2, 2, 2, 2, 3, 1, 2, 3, 2, 0),
    (2, 3, 4, 2, 1, 2, 1, 3, 3, 1, 2, 0, 3, 1),
    (3, 3, 2, 4, 2, 1, 1, 1, 1, 2, 2, 2, 0, 2),
    (2, 2, 1, 2, 4, 2, 1, 2, 2, 1, 0, 2, 1, 1),
    (2, 2, 2, 1, 2, 4, 0, 2, 2, 1, 3, 3, 2, 1),
    (2, 2, 1, 1, 1, 0, 4, 2, 2, 2, 2, 2, 1, 2),
    (1, 2, 3, 1, 2, 2, 2, 4, 3, 0, 3, 2, 2, 1),
    (0, 3, 3, 1, 2, 2, 2, 3, 4, 1, 2, 2, 2, 1),
    (1, 1, 1, 2, 1, 1, 2, 0, 1, 4, 1, 1, 2, 1),
    (3, 2, 2, 2, 0, 3, 2, 3, 2, 1, 4, 2, 2, 1),
    (3, 3, 0, 2, 2, 3, 2, 2, 2, 1, 2, 4, 3, 2),
    (2, 2, 3, 0, 1, 2, 1, 2, 2, 2, 2, 3, 4, 2),
    (1, 0, 1, 2, 1, 1, 2, 1, 1, 1, 1, 2, 2, 4),
)

# --- Graha Maitri ----------------------------------------------------------
# How the two lords of the Moon signs see each other, in alphabetical order
# (MC 6.27-28). One lord for both signs gives 5 as well.
MAITRI_POINTS = {
    ("friend", "friend"): 5,
    ("friend", "neutral"): 4,
    ("neutral", "neutral"): 3,
    ("enemy", "friend"): 1,
    ("enemy", "neutral"): 0.5,
    ("enemy", "enemy"): 0,
}
SAME_LORD_POINTS = 5

# --- Gana ------------------------------------------------------------------
# The groups are from MC 6.29, the points from Daivajna Manohara on MC 6.30.
GANA_GROUPS = ("Deva", "Manushya", "Rakshasa")
GANA_OF_STAR = (
    "Deva", "Manushya", "Rakshasa", "Manushya", "Deva", "Manushya", "Deva",
    "Deva", "Rakshasa", "Rakshasa", "Manushya", "Manushya", "Deva", "Rakshasa",
    "Deva", "Rakshasa", "Deva", "Rakshasa", "Rakshasa", "Manushya", "Manushya",
    "Deva", "Rakshasa", "Rakshasa", "Manushya", "Manushya", "Deva",
)
GANA_POINTS = (
    (6, 4, 2),
    (5, 6, 1),
    (0, 0, 6),
)
# Neutral words for our pages.
GANA_WORDS = {
    "Deva": "gentle", "Manushya": "practical", "Rakshasa": "strong-willed",
}

# --- Bhakoot ---------------------------------------------------------------
# The sign of the one counted from the sign of the other (MC 6.31).
BHAKOOT_BAD = (2, 5, 6, 8, 9, 12)
BHAKOOT_POINTS = 7

# --- Nadi ------------------------------------------------------------------
NADI_GROUPS = ("Adi", "Madhya", "Antya")  # MC 6.34
NADI_ROW = ("Adi", "Madhya", "Antya", "Antya", "Madhya", "Adi")  # repeats
NADI_POINTS = 8


@dataclass(frozen=True)
class MoonPlace:
    """Where the Moon of one person stood at birth."""

    sign: int  # 0 = Aries
    star: int  # 0 = Ashwini
    pada: int  # 1 to 4

    @property
    def sign_name(self) -> str:
        """Such as "Libra"."""
        return SIGNS[self.sign]

    @property
    def star_name(self) -> str:
        """Such as "Chitra"."""
        return NAKSHATRAS[self.star]

    @property
    def lord(self) -> str:
        """The planet that rules the sign."""
        return SIGN_LORDS[self.sign]

    @property
    def varna(self) -> int:
        """The sign group, 1 to 4."""
        return VARNA_OF_SIGN[self.sign]

    @property
    def vashya(self) -> str:
        """One of VASHYA_GROUPS."""
        return VASHYA_OF_SIGN[self.sign]

    @property
    def yoni(self) -> str:
        """One of YONI_GROUPS."""
        return YONI_OF_STAR[self.star]

    @property
    def gana(self) -> str:
        """One of GANA_GROUPS."""
        return GANA_OF_STAR[self.star]

    @property
    def nadi(self) -> str:
        """One of NADI_GROUPS."""
        return NADI_ROW[self.star % 6]


@dataclass(frozen=True)
class Koota:
    """One of the eight results."""

    id: str
    name: str
    points: float
    most: int
    measures: str


@dataclass(frozen=True)
class Rule:
    """A rule by which tradition sets a 0 aside."""

    id: str
    koota: str  # "nadi" or "bhakoot"
    condition: str
    source: str
    weaker: bool = False  # the old commentary only allows it in case of need


@dataclass(frozen=True)
class Match:
    """The whole count between two Moons."""

    bride: MoonPlace
    groom: MoonPlace
    kootas: tuple[Koota, ...]  # in the old order, from 1 to 8 points
    total: float
    set_aside: tuple[Rule, ...]  # at most one for Nadi and one for Bhakoot

    def find(self, koota_id: str) -> Koota:
        """Takes an id such as "nadi". Gives that koota."""
        for koota in self.kootas:
            if koota.id == koota_id:
                return koota
        raise KeyError(koota_id)

    def rule_for(self, koota_id: str) -> Rule | None:
        """Takes "nadi" or "bhakoot". Gives the rule that applies, or None."""
        for rule in self.set_aside:
            if rule.koota == koota_id:
                return rule
        return None


@dataclass(frozen=True)
class StarFit:
    """How one nakshatra, or its part in one sign, counts with a given Moon."""

    place: MoonPlace  # its pada is the first one of "padas"
    padas: tuple[int, ...]  # those that lie in this sign
    match: Match
    total: float
    other_total: float  # the same pair, counted from the other side
    reason: str


# In the order in which they are tested. The first one that fits counts.
NADI_RULES = (
    Rule("N1", "nadi", "Both Moons are in one sign, but in different stars",
         "Muhurta Chintamani 6.37; Narada Samhita 29.124"),
    Rule("N2", "nadi", "Both Moons are in one star, but in different signs",
         "Muhurta Chintamani 6.37; Narada Samhita 29.124"),
    Rule("N3", "nadi", "One star and one sign, but different padas",
         "Muhurta Chintamani 6.37, last quarter; a weaker rule", weaker=True),
)
BHAKOOT_RULES = (
    Rule("B1", "bhakoot", "One planet rules both Moon signs",
         "Muhurta Chintamani 6.32"),
    Rule("B2", "bhakoot",
         "The lords of the two Moon signs are friends of each other",
         "Muhurta Chintamani 6.32 and 6.33"),
    Rule("B3", "bhakoot",
         "A friendly six-eight: an even sign and the 6th sign from it",
         "Jaganmohana, as quoted in Piyushadhara on 6.32"),
)


# --- The two Moons ---------------------------------------------------------

def moon_place(chart: Chart) -> MoonPlace:
    """Takes a birth chart. Gives the place of its Moon."""
    point = chart.planets["Moon"].point
    return MoonPlace(point.sign_index, point.nakshatra_index, point.pada)


def place_of_pada(star: int, pada: int) -> MoonPlace:
    """Takes a nakshatra, 0 to 26, and a pada, 1 to 4. Gives the place.

    Nine padas make a sign, so these two decide the sign as well.
    """
    return MoonPlace((star * 4 + pada - 1) // 9, star, pada)


# --- The eight kootas ------------------------------------------------------

def varna_points(bride: MoonPlace, groom: MoonPlace) -> float:
    """1 point if the groom's sign group is the same or higher. 1 is highest."""
    if groom.varna <= bride.varna:
        return 1
    return 0


def vashya_points(bride: MoonPlace, groom: MoonPlace) -> float:
    """0 to 2 points from the kinds of the two Moon signs."""
    row = VASHYA_GROUPS.index(bride.vashya)
    column = VASHYA_GROUPS.index(groom.vashya)
    return VASHYA_POINTS[row][column]


def star_count(start: MoonPlace, end: MoonPlace) -> int:
    """Counts the stars from one Moon to the other, with both ends: 1 to 27."""
    return (end.star - start.star) % 27 + 1


def tara_of(start: MoonPlace, end: MoonPlace) -> int:
    """Gives the tara, 1 to 9, when counting from one Moon to the other."""
    return (star_count(start, end) - 1) % 9 + 1


def tara_points(bride: MoonPlace, groom: MoonPlace) -> float:
    """1.5 points for each of the two counts that does not end on 3, 5 or 7."""
    points = 0
    if tara_of(bride, groom) not in TARA_BAD:
        points += TARA_GOOD_POINTS
    if tara_of(groom, bride) not in TARA_BAD:
        points += TARA_GOOD_POINTS
    return points


def yoni_points(bride: MoonPlace, groom: MoonPlace) -> float:
    """0 to 4 points from the animals of the two stars."""
    row = YONI_GROUPS.index(bride.yoni)
    column = YONI_GROUPS.index(groom.yoni)
    return YONI_POINTS[row][column]


def maitri_points(bride: MoonPlace, groom: MoonPlace) -> float:
    """0 to 5 points from how the lords of the two Moon signs see each other."""
    if bride.lord == groom.lord:
        return SAME_LORD_POINTS
    first = friendship(bride.lord, groom.lord)
    second = friendship(groom.lord, bride.lord)
    if first > second:
        first, second = second, first
    return MAITRI_POINTS[(first, second)]


def gana_points(bride: MoonPlace, groom: MoonPlace) -> float:
    """0 to 6 points from the temperament of the two stars."""
    row = GANA_GROUPS.index(bride.gana)
    column = GANA_GROUPS.index(groom.gana)
    return GANA_POINTS[row][column]


def bhakoot_points(bride: MoonPlace, groom: MoonPlace) -> float:
    """7 points, or 0 if the signs are 2/12, 5/9 or 6/8 from each other."""
    if count_houses(bride.sign, groom.sign) in BHAKOOT_BAD:
        return 0
    return BHAKOOT_POINTS


def nadi_points(bride: MoonPlace, groom: MoonPlace) -> float:
    """8 points for two different nadis, 0 for the same one."""
    if bride.nadi == groom.nadi:
        return 0
    return NADI_POINTS


POINTS_OF = {
    "varna": varna_points, "vashya": vashya_points, "tara": tara_points,
    "yoni": yoni_points, "maitri": maitri_points, "gana": gana_points,
    "bhakoot": bhakoot_points, "nadi": nadi_points,
}


# --- When a 0 is set aside -------------------------------------------------

def find_rule(rules: tuple[Rule, ...], rule_id: str) -> Rule:
    """Takes a list of rules and an id. Gives that rule."""
    for rule in rules:
        if rule.id == rule_id:
            return rule
    raise KeyError(rule_id)


def nadi_rule(bride: MoonPlace, groom: MoonPlace) -> Rule | None:
    """Gives the rule that sets a Nadi of 0 aside, or None."""
    if nadi_points(bride, groom) > 0:
        return None
    same_sign = bride.sign == groom.sign
    same_star = bride.star == groom.star
    if same_sign and not same_star:
        return find_rule(NADI_RULES, "N1")
    if same_star and not same_sign:
        return find_rule(NADI_RULES, "N2")
    if same_star and bride.pada != groom.pada:
        return find_rule(NADI_RULES, "N3")
    return None


def lords_are_friends(bride: MoonPlace, groom: MoonPlace) -> bool:
    """True if the two sign lords are friends of each other, both ways."""
    if friendship(bride.lord, groom.lord) != "friend":
        return False
    return friendship(groom.lord, bride.lord) == "friend"


def is_friendly_six_eight(first: int, second: int) -> bool:
    """True if one sign is even and the other is the 6th from it.

    The even signs are Taurus, Cancer and so on. Their index is odd, because
    Aries has the index 0.
    """
    if first % 2 == 1 and (first + 5) % 12 == second:
        return True
    return second % 2 == 1 and (second + 5) % 12 == first


def bhakoot_rule(bride: MoonPlace, groom: MoonPlace) -> Rule | None:
    """Gives the rule that sets a Bhakoot of 0 aside, or None.

    All three need a clear Nadi: its full points, or a 0 that is set aside.
    """
    if bhakoot_points(bride, groom) > 0:
        return None
    if nadi_points(bride, groom) == 0 and nadi_rule(bride, groom) is None:
        return None
    if bride.lord == groom.lord:
        return find_rule(BHAKOOT_RULES, "B1")
    if lords_are_friends(bride, groom):
        return find_rule(BHAKOOT_RULES, "B2")
    if is_friendly_six_eight(bride.sign, groom.sign):
        return find_rule(BHAKOOT_RULES, "B3")
    return None


# --- The whole count -------------------------------------------------------

def match_moons(bride: MoonPlace, groom: MoonPlace) -> Match:
    """Takes two Moons. Gives the eight kootas, the total and the rules.

    A rule that sets a 0 aside never changes the points.
    """
    kootas = []
    total = 0
    for koota_id, name, most, measures in KOOTAS:
        points = POINTS_OF[koota_id](bride, groom)
        total += points
        kootas.append(Koota(koota_id, name, points, most, measures))
    rules = []
    for rule in (nadi_rule(bride, groom), bhakoot_rule(bride, groom)):
        if rule is not None:
            rules.append(rule)
    return Match(bride, groom, tuple(kootas), total, tuple(rules))


def match_charts(chart: Chart, partner: Chart, chart_is: str) -> Match:
    """Takes two charts and the side of the first, "bride" or "groom"."""
    return match_for(moon_place(chart), moon_place(partner), chart_is)


def match_for(own: MoonPlace, other: MoonPlace, own_is: str) -> Match:
    """Takes two Moons and the side of the first, "bride" or "groom"."""
    if own_is == BRIDE:
        return match_moons(own, other)
    if own_is == GROOM:
        return match_moons(other, own)
    raise ValueError(f"Unknown side: {own_is}")


# --- One Moon with all 27 nakshatras ----------------------------------------

def star_parts() -> list[tuple[int, int, tuple[int, ...]]]:
    """Gives every nakshatra with its sign and the padas in that sign.

    Nine nakshatras lie in two signs, so there are 36 parts.
    """
    parts = []
    for star in range(27):
        by_sign = {}
        for pada in range(1, 5):
            sign = place_of_pada(star, pada).sign
            by_sign.setdefault(sign, []).append(pada)
        for sign, padas in by_sign.items():
            parts.append((star, sign, tuple(padas)))
    return parts


def pair_reason(own: MoonPlace, other: MoonPlace) -> str:
    """Takes two Moons. Says in one line what decides most of the points.

    Such as "Venus with Saturn, 4th sign, Tiger with Lion, both strong-willed,
    different nadi". The own Moon is always named first.
    """
    lords = f"{own.lord} with {other.lord}"
    if own.lord == other.lord:
        lords = f"lord {own.lord} for both"
    animals = f"{own.yoni} with {other.yoni}"
    if own.yoni == other.yoni:
        animals = f"{own.yoni} for both"
    tempers = f"{GANA_WORDS[own.gana]} with {GANA_WORDS[other.gana]}"
    if own.gana == other.gana:
        tempers = f"both {GANA_WORDS[own.gana]}"
    place = f"{ordinal(count_houses(own.sign, other.sign))} sign"
    if own.sign == other.sign:
        place = "same sign"
    nadi = "different nadi"
    if own.nadi == other.nadi:
        nadi = "same nadi"
    return f"{lords}, {place}, {animals}, {tempers}, {nadi}"


def star_fits(own: MoonPlace, own_is: str = "") -> list[StarFit]:
    """Takes one Moon. Gives its points with all 27 nakshatras, best first.

    own_is is "bride", "groom" or "". Without a side both ways of counting are
    tried, and the lower total is used, so nothing is made to look better than
    it is. Only Varna and Gana can differ. A nakshatra in two signs comes
    twice, because the sign changes the points.
    """
    fits = []
    for star, sign, padas in star_parts():
        # For the same star, another pada than the own one is taken if there
        # is one, because only the pada decides about rule N3.
        pada = padas[0]
        if star == own.star and pada == own.pada and len(padas) > 1:
            pada = padas[1]
        place = MoonPlace(sign, star, pada)
        as_bride = match_for(own, place, BRIDE)
        as_groom = match_for(own, place, GROOM)
        chosen, other = as_bride, as_groom
        if own_is == GROOM:
            chosen, other = as_groom, as_bride
        elif own_is != BRIDE and as_groom.total < as_bride.total:
            chosen, other = as_groom, as_bride
        fits.append(StarFit(
            place, padas, chosen, chosen.total, other.total,
            pair_reason(own, place),
        ))
    fits.sort(key=lambda fit: (-fit.total, fit.place.star, fit.place.sign))
    return fits


# --- The Gana table of other apps --------------------------------------------
# Not used for our points. Some apps and websites use another Gana table. This
# one is in the open-source program PyJHora 5.0.6
# (jhora/horoscope/match/compatibility.py, gana_array), which names the
# Saravali website as its source. The report shows it next to ours, so that a
# buyer who compares with such an app sees where a different total comes from.
# [bride][groom], in the order of GANA_GROUPS, like GANA_POINTS.
# tests/test_milan_websites.py checks it against all 11,664 pada pairs that
# tests/pyjhora/matching.json holds.
WEBSITE_GANA_POINTS = (
    (6, 6, 0),
    (5, 6, 0),
    (1, 0, 6),
)


def website_gana_points(bride: MoonPlace, groom: MoonPlace) -> float:
    """Gives the Gana points of WEBSITE_GANA_POINTS for two Moons."""
    row = GANA_GROUPS.index(bride.gana)
    column = GANA_GROUPS.index(groom.gana)
    return WEBSITE_GANA_POINTS[row][column]


def website_total(match: Match) -> float:
    """Takes our match. Gives its total with the Gana points of
    WEBSITE_GANA_POINTS instead of ours. Every other koota stays as it is,
    so the difference shows the Gana table alone.
    """
    ours = match.find("gana").points
    theirs = website_gana_points(match.bride, match.groom)
    return match.total - ours + theirs


# --- The ten poruthams of South India ---------------------------------------
# Not part of the 36 points. Families in Tamil Nadu and Kerala ask for these
# ten checks, and each one only matches or does not. B. V. Raman, Muhurtha
# (Electional Astrology), names the same ten for South India; Tamil
# panchangams print them with small differences between editions. Counts go
# from the bride's star (or sign) to the groom's, with both ends.
#
# Our choices, each with its reason:
# - Dina: the count divided by 9 leaves 2, 4, 6, 8 or 0, the helpful taras of
#   Muhurta Chintamani 6.24 in all three rounds of nine.
# - Gana: one group for both, or one Deva and one Manushya: the pairs that
#   get 4 or more of 6 points in GANA_POINTS (Daivajna Manohara).
# - Yoni: any pair except the seven opposite animals of MC 6.25-26, the pairs
#   with 0 in YONI_POINTS.
# - Rasi Adhipathi: one lord for both signs, or two lords that are friends or
#   neutral in both directions (no enmity), as in Graha Maitri (MC 6.27-28).
# - Mahendra, Stree Deergha, Rasi, Vasya, Rajju and Vedha: the counts, lists
#   and groups as printed in Tamil panchangams; the first five are the same
#   as in the open-source program PyJHora 5.0.6.
# tests/test_milan_poruthams.py has golden pairs and compares every pair of
# padas with PyJHora (tests/pyjhora/poruthams.json). Where PyJHora's South
# Indian method differs (Dina, Gana, Yoni, Rasi Adhipathi, Vedha), the test counts
# the pairs and the reason is written there.
PORUTHAMS = (
    ("dina", "Dina"),
    ("gana", "Gana"),
    ("mahendra", "Mahendra"),
    ("stree", "Stree Deergha"),
    ("yoni", "Yoni"),
    ("rasi", "Rasi"),
    ("rasi_lord", "Rasi Adhipathi"),
    ("vasya", "Vasya"),
    ("rajju", "Rajju"),
    ("vedha", "Vedha"),
)
DINA_GOOD = (2, 4, 6, 8, 0)  # remainder of the star count divided by 9
MAHENDRA_COUNTS = (4, 7, 10, 13, 16, 19, 22, 25)
STREE_MORE_THAN = 13  # the groom's star lies more than 13 stars on
RASI_MORE_THAN = 6  # the groom's sign lies beyond the 6th from the bride's
# For each sign of the bride, the signs of the groom that are vasya to it.
VASYA_SIGNS = (
    (4, 7), (3, 6), (5,), (7, 8), (6,), (2, 11), (5, 9), (3,), (11,),
    (0, 10), (0,), (9,),
)
# The five rajjus. Counted 1 to 27 from Ashwini, the stars go up from the foot
# to the head, down again, and up again.
RAJJU_GROUPS = ("foot", "waist", "navel", "neck", "head")
RAJJU_OF_STAR = (
    "foot", "waist", "navel", "neck", "head", "neck", "navel", "waist",
    "foot", "foot", "waist", "navel", "neck", "head", "neck", "navel", "waist",
    "foot", "foot", "waist", "navel", "neck", "head", "neck", "navel", "waist",
    "foot",
)
# The pairs of stars in vedha, counted 1 to 27 from Ashwini: Ashwini and
# Jyeshtha, Bharani and Anuradha, and so on, and Mrigashira, Chitra and
# Dhanishta with each other. PyJHora adds up the two numbers (19, 28 or 37)
# instead, which also catches pairs that are not on this list.
VEDHA_PAIRS = (
    (1, 18), (2, 17), (3, 16), (4, 15), (5, 14), (5, 23), (14, 23),
    (6, 22), (7, 21), (8, 20), (9, 19), (10, 27), (11, 26), (12, 25),
    (13, 24),
)


@dataclass(frozen=True)
class Porutham:
    """One of the ten poruthams for a pair."""
    id: str
    name: str
    matches: bool


def porutham_checks(bride: MoonPlace, groom: MoonPlace) -> dict[str, bool]:
    """Takes the two Moons. Gives {porutham id: True if it matches}."""
    count = star_count(bride, groom)
    signs = count_houses(bride.sign, groom.sign)
    if bride.lord == groom.lord:
        lords_agree = True
    else:
        lords_agree = "enemy" not in (
            friendship(bride.lord, groom.lord),
            friendship(groom.lord, bride.lord),
        )
    return {
        "dina": count % 9 in DINA_GOOD,
        "gana": gana_points(bride, groom) >= 4,
        "mahendra": count in MAHENDRA_COUNTS,
        "stree": count > STREE_MORE_THAN,
        "yoni": yoni_points(bride, groom) > 0,
        "rasi": signs > RASI_MORE_THAN,
        "rasi_lord": lords_agree,
        "vasya": groom.sign in VASYA_SIGNS[bride.sign],
        "rajju": RAJJU_OF_STAR[bride.star] != RAJJU_OF_STAR[groom.star],
        "vedha": not in_vedha(bride.star + 1, groom.star + 1),
    }


def in_vedha(first: int, second: int) -> bool:
    """Takes two stars, counted 1 to 27. True if they are a pair of
    VEDHA_PAIRS, in either order.
    """
    return (first, second) in VEDHA_PAIRS or (second, first) in VEDHA_PAIRS


def poruthams_for(own: MoonPlace, other: MoonPlace,
                  own_is: str) -> list[Porutham]:
    """Takes one Moon, the other one and the side of the first ("bride" or
    "groom"). Gives the ten poruthams in the usual order.
    """
    bride, groom = own, other
    if own_is == GROOM:
        bride, groom = other, own
    checks = porutham_checks(bride, groom)
    found = []
    for porutham_id, name in PORUTHAMS:
        found.append(Porutham(porutham_id, name, checks[porutham_id]))
    return found
