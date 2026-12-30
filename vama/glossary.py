"""The astrology words of this site, each explained in one or two sentences.

"forms" are the words as they come in running text. Small and capital letters
make no difference. The single word "aspect" is left out on purpose, because in
ordinary English it means something else ("every aspect of life").
"""

import re

GLOSSARY = (
    {
        "id": "dasha", "term": "Dasha",
        "forms": ("dasha", "dashas"),
        "meaning": "A stretch of time in which one planet sets the tone. The "
                   "Vimshottari system shares 120 years among the nine "
                   "planets.",
    },
    {
        "id": "mahadasha", "term": "Mahadasha",
        "forms": ("mahadasha", "mahadashas"),
        "meaning": "The long period of one planet, from 6 years for the Sun "
                   "to 20 years for Venus. It sets the main theme of those "
                   "years.",
    },
    {
        "id": "antardasha", "term": "Antardasha",
        "forms": ("antardasha", "antardashas"),
        "meaning": "A shorter period inside a mahadasha. Each mahadasha has "
                   "nine of them, one for every planet.",
    },
    {
        "id": "pratyantardasha", "term": "Pratyantardasha",
        "forms": ("pratyantardasha", "pratyantardashas"),
        "meaning": "The next smaller period, inside an antardasha. It lasts "
                   "from a few days to about half a year.",
    },
    {
        "id": "lagna", "term": "Lagna",
        "forms": ("lagna", "lagnas"),
        "meaning": "The sign that rises in the east at the moment of birth, "
                   "also called the ascendant. It is the 1st house, and all "
                   "other houses are counted from it.",
    },
    {
        "id": "rashi", "term": "Rashi",
        "forms": ("rashi", "rashis"),
        "meaning": "One of the twelve signs, from Mesha (Aries) to Meena "
                   "(Pisces). \"Your rashi\" usually means the sign your Moon "
                   "is in.",
    },
    {
        "id": "nakshatra", "term": "Nakshatra",
        "forms": ("nakshatra", "nakshatras"),
        "meaning": "One of the 27 star groups along the path of the Moon. The "
                   "one your Moon was in at birth decides which dasha you "
                   "start with.",
    },
    {
        "id": "pada", "term": "Pada",
        "forms": ("pada", "padas"),
        "meaning": "A quarter of a nakshatra. Each pada belongs to one sign "
                   "of the D9 chart.",
    },
    {
        "id": "house", "term": "House",
        "forms": ("house", "houses"),
        "meaning": "One of twelve areas of life, such as home, work or "
                   "partnership. On this site each house is one whole sign, "
                   "counted from the lagna.",
    },
    {
        "id": "lord", "term": "Lord",
        "forms": ("lord", "lords"),
        "meaning": "The planet that rules a sign, and with it the house in "
                   "that sign. Mars, for example, is the lord of Aries and "
                   "Scorpio.",
    },
    {
        "id": "aspect", "term": "Aspect",
        "forms": (
            "aspects", "aspecting", "aspected", "aspect each other",
            "aspect the", "aspect a planet",
        ),
        "meaning": "The influence of a planet on a place further away. Each "
                   "planet from Sun to Saturn aspects the 7th house from "
                   "itself, and Mars, Jupiter and Saturn aspect two more.",
    },
    {
        "id": "yoga", "term": "Yoga",
        "forms": ("yoga", "yogas"),
        "meaning": "A special combination of planets that the old texts "
                   "describe. It is read as a talent or a theme, and has "
                   "nothing to do with exercise.",
    },
    {
        "id": "d1", "term": "D1 (birth chart)",
        "forms": ("D1",),
        "meaning": "The main birth chart. It shows in which sign and house "
                   "each planet stood at the moment of birth.",
    },
    {
        "id": "d9", "term": "D9 (Navamsa)",
        "forms": ("D9", "Navamsa"),
        "meaning": "A second chart, made by cutting each sign into nine "
                   "parts. It is read for marriage, and for how firm a planet "
                   "really is.",
    },
    {
        "id": "d10", "term": "D10 (Dashamsa)",
        "forms": ("D10", "Dashamsa"),
        "meaning": "A chart made by cutting each sign into ten parts. It is "
                   "read for work and position, together with the birth "
                   "chart.",
    },
    {
        "id": "transit", "term": "Transit",
        "forms": ("transit", "transits"),
        "meaning": "The place of a planet in the sky on a given date, "
                   "compared with your birth chart.",
    },
    {
        "id": "retrograde", "term": "Retrograde",
        "forms": ("retrograde",),
        "meaning": "Seeming to move backwards, as seen from the Earth. The "
                   "planets from Mars to Saturn do this at times, and Rahu "
                   "and Ketu always do.",
    },
    {
        "id": "exalted", "term": "Exalted",
        "forms": ("exalted", "exaltation"),
        "meaning": "In the sign where a planet is at its strongest, such as "
                   "the Sun in Aries.",
    },
    {
        "id": "debilitated", "term": "Debilitated",
        "forms": ("debilitated", "debilitation"),
        "meaning": "In the sign opposite to the one where a planet is "
                   "exalted, so it has less strength there. Other planets can "
                   "make up for this.",
    },
    {
        "id": "combust", "term": "Combust",
        "forms": ("combust",),
        "meaning": "So close to the Sun that the planet cannot be seen in the "
                   "sky. It is read as having less strength of its own.",
    },
    {
        "id": "rahu", "term": "Rahu",
        "forms": ("Rahu",),
        "meaning": "Not a body but a point in the sky, where the Moon crosses "
                   "the path of the Sun on its way north. It rules no sign.",
    },
    {
        "id": "ketu", "term": "Ketu",
        "forms": ("Ketu",),
        "meaning": "The point exactly opposite Rahu, where the Moon crosses "
                   "the path of the Sun on its way south. It rules no sign.",
    },
    {
        "id": "sade_sati", "term": "Sade Sati",
        "forms": ("Sade Sati",),
        "meaning": "The seven and a half years or so in which Saturn passes "
                   "through the sign before your Moon sign, the Moon sign "
                   "itself and the sign after it. It is read as a time for "
                   "patience and steady work.",
    },
    {
        "id": "ashtakavarga", "term": "Ashtakavarga",
        "forms": ("ashtakavarga", "ashtakavargas"),
        "meaning": "A count of helpful points in each sign, given by the "
                   "seven planets and the lagna. A sign with more points is "
                   "read as better supported.",
    },
    {
        "id": "tithi", "term": "Tithi",
        "forms": ("tithi", "tithis"),
        "meaning": "A day of the Moon calendar, the time in which the Moon "
                   "moves 12 degrees further from the Sun. A lunar month has "
                   "30 of them.",
    },
    {
        "id": "karana", "term": "Karana",
        "forms": ("karana", "karanas"),
        "meaning": "Half a tithi. There are eleven kinds, and they follow "
                   "each other in a fixed order.",
    },
    {
        "id": "ayanamsa", "term": "Ayanamsa",
        "forms": ("ayanamsa", "ayanamsha"),
        "meaning": "The difference between the zodiac of the seasons, used in "
                   "the West, and the zodiac of the stars, used in India. It "
                   "is about 24 degrees today, and this site uses the Lahiri "
                   "value.",
    },
    {
        "id": "muhurta", "term": "Muhurta",
        "forms": ("muhurta", "muhurtas", "muhurat", "muhurats"),
        "meaning": "A good moment chosen for a beginning, such as a wedding "
                   "or moving into a home, found with the rules of the "
                   "almanac.",
    },
    {
        "id": "panchang", "term": "Panchang",
        "forms": ("panchang", "panchanga", "panchangs"),
        "meaning": "The Indian almanac of five parts for each day: tithi, "
                   "weekday, nakshatra, yoga and karana. Here the yoga is the "
                   "sum of the Sun and the Moon, in 27 parts.",
    },
    {
        "id": "tarabala", "term": "Tarabala",
        "forms": ("tarabala", "tara bala"),
        "meaning": "The nine steps counted from your birth star to the star "
                   "of a day. Some steps count as helpful for a beginning.",
    },
    {
        "id": "chandrabala", "term": "Chandrabala",
        "forms": ("chandrabala", "chandra bala"),
        "meaning": "The place of the Moon of a day, counted from your birth "
                   "Moon sign. Some places count as helpful for a beginning.",
    },
    {
        "id": "rahu_kaal", "term": "Rahu Kaal",
        "forms": ("rahu kaal", "rahu kalam", "yamaganda", "gulika"),
        "meaning": "Rahu Kaal, Yamaganda and Gulika are each one eighth of "
                   "the daylight. By custom they are left out when a "
                   "beginning is planned.",
    },
    {
        "id": "abhijit", "term": "Abhijit",
        "forms": ("abhijit",),
        "meaning": "The stretch around midday, the 8th of 15 equal parts of "
                   "the daylight. Many almanacs count it as a good time.",
    },
    {
        "id": "sankranti", "term": "Sankranti",
        "forms": ("sankranti", "sankrantis"),
        "meaning": "The moment the Sun enters a new sign. It happens about "
                   "once a month.",
    },
    {
        "id": "ashtakoota", "term": "Ashtakoota",
        "forms": ("ashtakoota", "kundli milan", "guna milan"),
        "meaning": "The old way of matching two birth charts through eight "
                   "parts of the Moon, with 36 points in all.",
    },
    {
        "id": "atmakaraka", "term": "Atmakaraka",
        "forms": ("atmakaraka", "atmakarakas"),
        "meaning": "In the Jaimini school, the planet that has gone furthest "
                   "through its sign. It is read as the planet of the soul.",
    },
    {
        "id": "karakamsha", "term": "Karakamsha",
        "forms": ("karakamsha",),
        "meaning": "The sign in which the Atmakaraka stands in the D9 chart.",
    },
    {
        "id": "nodal_return", "term": "Nodal return",
        "forms": ("nodal return", "nodal returns"),
        "meaning": "The day when Rahu and Ketu in the sky come back to their "
                   "places at birth, about every 18.6 years. Reading it is a "
                   "modern method.",
    },
    {
        "id": "d2", "term": "D2 (Hora)",
        "forms": ("d2", "hora chart"),
        "meaning": "A chart that splits every sign into two halves, one of "
                   "the Sun and one of the Moon. It is read for money.",
    },
    # Words of the chart and of the yogas.
    {
        "id": "shadbala", "term": "Shadbala",
        "forms": ("shadbala",),
        "meaning": "Six-fold strength: the classical count of how strong a "
                   "planet is, from its place, direction, time, movement, "
                   "nature and the aspects on it.",
    },
    {
        "id": "rupa", "term": "Rupa",
        "forms": ("rupa", "rupas"),
        "meaning": "The unit of Shadbala. The old books say how many rupas "
                   "each planet should have.",
    },
    {
        "id": "sarvashtakavarga", "term": "Sarvashtakavarga",
        "forms": ("sarvashtakavarga",),
        "meaning": "The ashtakavarga points of all seven planets added up for "
                   "each sign, at most 56. About 28 is the average, and a "
                   "sign with more points is read as better supported.",
    },
    {
        "id": "moolatrikona", "term": "Moolatrikona",
        "forms": ("moolatrikona", "mulatrikona"),
        "meaning": "A part of one sign where a planet works with steady "
                   "strength, next only to its exaltation. For the Sun it is "
                   "the first 20 degrees of Leo.",
    },
    {
        "id": "yogakaraka", "term": "Yogakaraka",
        "forms": ("yogakaraka", "yogakarakas"),
        "meaning": "A planet that rules both a kendra and a trikona house "
                   "from your lagna, such as Saturn for a Taurus lagna. It is "
                   "read as an especially helpful planet for that chart.",
    },
    {
        "id": "vargottama", "term": "Vargottama",
        "forms": ("vargottama",),
        "meaning": "A planet that stands in the same sign in the birth chart "
                   "and in the D9 chart. It is read as steady and true to its "
                   "own nature.",
    },
    {
        "id": "kendra", "term": "Kendra (angle)",
        "forms": ("kendra", "kendras"),
        "meaning": "The 1st, 4th, 7th and 10th houses, the four corners of "
                   "the chart. Planets here are read as visible and active.",
    },
    {
        "id": "trikona", "term": "Trikona (trine)",
        "forms": ("trikona", "trikonas"),
        "meaning": "The 1st, 5th and 9th houses. They are read as the houses "
                   "of good fortune and of what comes easily.",
    },
    {
        "id": "kind_planet", "term": "Kind planet",
        "forms": ("kind planet", "kind planets"),
        "meaning": "Our plain name for a natural benefic: Jupiter, Venus, a "
                   "waxing Moon, and Mercury when it is not with a harsh "
                   "planet. Its presence is read as gentle support.",
    },
    {
        "id": "dhana_yoga", "term": "Dhana yoga",
        "forms": ("dhana yoga", "dhana yogas"),
        "meaning": "A yoga that links the lords of the money houses, the 2nd "
                   "and 11th, with the lords of the 5th or 9th. It describes "
                   "a talent for earning, not an amount.",
    },
    # Words of matching two charts.
    {
        "id": "guna", "term": "Guna",
        "forms": ("guna", "gunas", "36-guna"),
        "meaning": "One point of the 36 in Ashtakoota matching. Each of the "
                   "eight kootas gives from 1 to 8 gunas.",
    },
    {
        "id": "koota", "term": "Koota",
        "forms": ("koota", "kootas"),
        "meaning": "One of the eight parts of Ashtakoota matching, such as "
                   "Varna, Vashya or Nadi. Each one compares a single feature "
                   "of the two Moons.",
    },
    {
        "id": "varna", "term": "Varna (not caste)",
        "forms": ("varna",),
        "meaning": "The koota for the outlook of the two Moon signs, taken "
                   "from the element of each sign. On this site it says "
                   "nothing about caste or birth family.",
    },
    {
        "id": "vashya", "term": "Vashya",
        "forms": ("vashya",),
        "meaning": "The koota that sorts the Moon signs into four groups "
                   "(human, four-footed, water, and Scorpio alone) and reads "
                   "how easily two people go along with each other.",
    },
    {
        "id": "tara", "term": "Tara",
        "forms": ("tara",),
        "meaning": "The koota that counts the stars from one birth star to "
                   "the other in steps of nine. Some steps count as helpful.",
    },
    {
        "id": "yoni", "term": "Yoni",
        "forms": ("yoni",),
        "meaning": "The koota that gives each birth star an animal and "
                   "compares the two animals for instinct and ease together.",
    },
    {
        "id": "graha_maitri", "term": "Graha Maitri",
        "forms": ("graha maitri",),
        "meaning": "The koota that asks whether the lords of the two Moon "
                   "signs are friendly, neutral or unfriendly to each other. "
                   "It is read as ease of thinking alike.",
    },
    {
        "id": "gana", "term": "Gana",
        "forms": ("gana", "ganas"),
        "meaning": "The koota of temperament. Each birth star belongs to "
                   "Deva, Manushya or Rakshasa, read today as gentle, "
                   "practical or strong-willed, and the two are compared.",
    },
    {
        "id": "bhakoot", "term": "Bhakoot",
        "forms": ("bhakoot", "bhakut"),
        "meaning": "The koota that looks at how far apart the two Moon signs "
                   "are. Some distances count as helpful for a shared home.",
    },
    {
        "id": "nadi", "term": "Nadi",
        "forms": ("nadi", "nadis"),
        "meaning": "The koota with the most points, 8. It sorts every birth "
                   "star into one of three groups, and two different groups "
                   "earn the full points.",
    },
    {
        "id": "manglik", "term": "Manglik",
        "forms": ("manglik",),
        "meaning": "The old name for Mars in some houses of a chart, looked "
                   "at in matching. Old rules also say when it does not "
                   "count, and it is one factor among many.",
    },
    {
        "id": "dosha", "term": "Dosha",
        "forms": ("dosha", "doshas"),
        "meaning": "A flaw in a table of stars, such as a Nadi dosha when "
                   "both Moons share one nadi. It is never a flaw in a "
                   "person, and the old books also say when it does not "
                   "count.",
    },
    # Words of the almanac.
    {
        "id": "shukla", "term": "Shukla (bright half)",
        "forms": ("shukla", "shukla paksha"),
        "meaning": "The bright half of the lunar month, when the Moon grows "
                   "from new to full. Shukla is also the name of one of the "
                   "27 yogas of the panchang.",
    },
    {
        "id": "krishna", "term": "Krishna (dark half)",
        "forms": ("krishna", "krishna paksha"),
        "meaning": "The dark half of the lunar month, when the Moon shrinks "
                   "from full to new.",
    },
    {
        "id": "vishti", "term": "Vishti (Bhadra)",
        "forms": ("vishti", "vishti karana"),
        "meaning": "One of the eleven karanas, also called Bhadra. By custom "
                   "it is left out when a beginning is planned.",
    },
    {
        "id": "siddhi_yoga", "term": "Siddhi yoga",
        "forms": ("siddhi yoga", "siddhi yogas"),
        "meaning": "A pair of weekday and star of the day that the almanac "
                   "counts as good for bringing a beginning to its end.",
    },
    {
        "id": "durmuhurtam", "term": "Durmuhurtam",
        "forms": ("durmuhurtam", "durmuhurtams", "durmuhurta"),
        "meaning": "One or two short stretches of each day, fixed by the "
                   "weekday, that the almanac leaves out for beginnings. Each "
                   "is one fifteenth of the daylight or of the night.",
    },
    {
        "id": "varjyam", "term": "Varjyam",
        "forms": ("varjyam", "varjya"),
        "meaning": "A stretch of about an hour and a half inside each "
                   "nakshatra that the almanac leaves out for beginnings. "
                   "Where it starts depends on the nakshatra.",
    },
)

# Some words mean something else in one report. find_terms() gives these
# meanings when the report is named.
REPORT_MEANINGS = {
    "milan": {
        "abhijit": "The 28th star, used in some matching tables. This report "
                   "uses the usual 27.",
    },
    "muhurta": {
        "yoga": "One of the 27 parts of the panchang, from the Sun and the "
                "Moon together. It is not a yoga of the birth chart.",
        "tara": "One of the nine steps counted from your birth star to the "
                "star of a day. The steps repeat three times around the 27 "
                "stars, and five of the nine support a beginning.",
    },
    "business": {
        "d9": "A second chart, made by cutting each sign into nine parts. It "
              "is read for how lasting a planet's results are.",
    },
    "career": {
        "d9": "A second chart, made by cutting each sign into nine parts. "
              "This book reads it for how firm a planet is; other reports "
              "also read it for marriage.",
    },
}

# The names of old books. A word inside them, such as "Muhurta" in "Muhurta
# Chintamani", is not a term of the report, so they are taken out first.
SOURCE_BOOKS = (
    "Muhurta Chintamani", "Brihat Parashara Hora Shastra", "Phaladeepika",
    "Brihat Jataka", "Kalaprakasika", "Saravali", "Jataka Parijata",
    "Brihat Samhita", "Muhurta Martanda",
)


def build_pattern() -> re.Pattern:
    """Gives one pattern that finds every form as a whole word.

    Longer forms come first, so a short form never takes a part of a long one.
    A plain "aspects of" is ordinary English and is left out.
    """
    forms = []
    for entry in GLOSSARY:
        forms.extend(entry["forms"])
    forms.sort(key=len, reverse=True)
    choices = "|".join(re.escape(form) for form in forms)
    return re.compile(
        rf"(?<![\w-])(?!aspects of\b)(?:{choices})(?![\w-])", re.IGNORECASE
    )


_PATTERN = build_pattern()
_ENTRY_OF_FORM = {}
for _entry in GLOSSARY:
    for _form in _entry["forms"]:
        _ENTRY_OF_FORM[_form.lower()] = _entry
_SOURCE_BOOK = re.compile(
    "|".join(re.escape(book) for book in SOURCE_BOOKS), re.IGNORECASE
)


def without_source_books(text: str) -> str:
    """Takes a text. Gives it with the names of the old books taken out.

    "Muhurta Chintamani 1.34" becomes " 1.34", so the book's name alone
    never adds "Muhurta" to the word list.
    """
    return _SOURCE_BOOK.sub(" ", text)


def meaning_in(entry: dict, report_ids=()) -> dict:
    """Takes an entry and the ids of the reports. Gives the entry to print.

    If one of the reports has its own meaning for the word (REPORT_MEANINGS),
    the entry comes back as a copy with that meaning. Otherwise it is the
    entry itself.
    """
    for report_id in report_ids:
        own = REPORT_MEANINGS.get(report_id, {}).get(entry["id"])
        if own:
            return {**entry, "meaning": own}
    return entry


def find_terms(text: str, report_ids=()) -> list[dict]:
    """Takes a text and the ids of its reports. Gives the entries in it.

    They come in the order of the text, and each entry comes once.
    "antardasha" gives only that entry, never "dasha" too. The names of old
    books are taken out before the search. With report ids such as
    ("milan",), a word that the report uses in its own sense gets that
    report's meaning. Without report ids every meaning is the usual one.
    """
    found = []
    seen = set()
    for match in _PATTERN.finditer(without_source_books(text)):
        entry = _ENTRY_OF_FORM[match.group().lower()]
        if entry["id"] not in seen:
            seen.add(entry["id"])
            found.append(meaning_in(entry, report_ids))
    return found
