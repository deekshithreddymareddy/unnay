"""The traditional remedies: nine planets, thirteen reports and the kundli.

The owner of this site wants simple free remedies only: no stones, no paid
pujas, no fasting and no promises.
"""

import re
from datetime import date
from io import BytesIO

import pytest
from book_checks import (
    NOW, PROMISE_OR_FEAR, find_section, make_report, random_charts,
)
from pypdf import PdfReader

from vama.chart_rules import condition
from vama.constants import PLANET_NAMES
from vama.planet_rules import join_words, with_the
from vama.question_strength import answer_strength
from vama.remedies import (
    GANESHA, REMEDIES, for_kundli, least_strong, mantra_of,
)
from vama.reports import EVERY_REPORT
from vama.reports.base import section_texts
from vama.reports.remedies import REMEDIES_CHAPTER, TOPIC_ACTS
from vama.shadbala import WEEKDAY_LORDS
from vama_web.exports.kundli_file import kundli_pdf
from vama_web.exports.ornaments import mantra_picture
from vama_web.kundli_view import kundli_view

CHARTS = random_charts(25, seed=84)
WEEKDAYS = (
    "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday",
    "Sunday",
)
# What must not be told, unless a sentence says that it is left out.
NEVER = re.compile(
    r"\b(gem\w*|sapphire\w*|rub(?:y|ies)|corals?|pearls?|emerald\w*|"
    r"rudraksha|yantra\w*|talisman\w*|fast(?:s|ing)?|vrat\w*|upvas\w*|"
    r"health\w*|ill(?:ness)?|diseases?|cures?|heals?|₹|buy now|order now|"
    r"pandits?|book a)\b", re.I,
)
each_report = pytest.mark.parametrize(
    "kind", EVERY_REPORT, ids=lambda kind: kind.id
)


def words_of(remedy) -> list[str]:
    """Gives every text of one remedy."""
    return [
        remedy.mantra, remedy.script, remedy.meaning, remedy.when,
        remedy.hymn, remedy.gift, remedy.temple, remedy.act,
    ]


# --- The nine planets ------------------------------------------------------

def test_every_planet_has_everything():
    assert set(REMEDIES) == set(PLANET_NAMES)
    for remedy in REMEDIES.values():
        assert all(words_of(remedy))
        assert remedy.mantra.startswith("Om ")
        assert remedy.mantra.endswith(" Namah")
        # In Devanagari letters only.
        assert re.fullmatch(r"[\u0900-\u097F ]+", remedy.script)
        assert not NEVER.search(" ".join(words_of(remedy)))
        assert not PROMISE_OR_FEAR.search(" ".join(words_of(remedy)))


def test_the_weekday_is_the_one_the_planet_rules():
    lords = {}
    for name in WEEKDAYS:
        lords[name] = WEEKDAY_LORDS[WEEKDAYS.index(name)]
    for planet, remedy in REMEDIES.items():
        if planet in ("Rahu", "Ketu"):
            assert remedy.day == "" and "any day" in remedy.when
        else:
            assert lords[remedy.day] == planet
            assert remedy.day in remedy.when


def test_every_mantra_has_its_picture():
    """reportlab cannot join Devanagari letters, so the PDF uses pictures."""
    for latin in [r.mantra for r in REMEDIES.values()] + [GANESHA["latin"]]:
        found = mantra_picture(latin)
        assert found is not None, latin
        assert 2 < found[1] < 12, latin
    assert mantra_picture("Om Nobody Namah") is None


# --- The paid reports ------------------------------------------------------

@each_report
def test_every_paid_report_has_the_chapter(kind):
    for number, chart in enumerate(CHARTS):
        report = make_report(kind, chart, number)
        item = find_section(report, "remedies")
        assert item["chapter"] == REMEDIES_CHAPTER
        assert not item["rewrite"]
        words = "\n".join(section_texts(item))
        for sentence in re.split(r"(?<=[.!?])\s+|\n", words):
            assert not NEVER.search(sentence), sentence
            assert not PROMISE_OR_FEAR.search(sentence), sentence
        # The two sentences that must always be there.
        assert "nobody can promise a result" in words
        assert "Nothing here is for sale, neither a stone nor a puja." in words
        planets = [card for card in item["cards"] if card["planet"]]
        assert 1 <= len(planets) <= 4
        names = [card["planet"] for card in planets]
        assert len(set(names)) == len(names)
        for card in planets:
            assert card["mantra"] == mantra_of(card["planet"])
            # Each one says why it was picked, by name.
            assert card["planet"] in " ".join(card["paragraphs"])
        for name in names:
            assert name in " ".join(item["found"])


LEAST_CARD = re.compile(
    r"Of (your seven planets|the planets [^,(]+(?: \(([^)]+)\))?), "
    r"(?:the )?(\w+) has the least strength: (\d+)% of what the classical "
    r"count \(Shadbala\) asks for\."
)
LOWER = re.compile(
    r" Of all seven, (?:the )?(\w+) has the least, (\d+)%, but it is not "
    r"one of them\."
)


@each_report
def test_the_least_strength_card_agrees_with_the_tables(kind):
    """The card said "Of the planets in this report, the Sun has the least
    strength: 108%". They are the planets behind the topic, and the Shadbala
    table of the same report, which has all seven, showed a planet with less
    in 1 report of 3. And the strength table called the planet of the card
    strong in 1 report of 12, though it had less Shadbala than it needs.
    Now the card says of which planets it speaks, names the lowest of all
    seven, and says what the other count adds (30 December 2026)."""
    for number, chart in enumerate(CHARTS):
        report = make_report(kind, chart, number)
        texts = [
            text
            for card in find_section(report, "remedies")["cards"]
            for text in card["paragraphs"]
            if "has the least strength" in text
        ]
        if not texts:
            continue
        assert len(texts) == 1
        found = LEAST_CARD.search(texts[0])
        assert found, texts[0]
        group, listed, name, percent = found.groups()
        lower = LOWER.search(texts[0])
        behind = [
            item["chapter"] for item in report.sections
            if item["chapter"].startswith("The planets behind your ")
        ]
        tables = [
            item["table"]["rows"] for item in report.sections
            if item["id"] == "shadbala"
        ]
        assert ("That is enough" in texts[0]) == (int(percent) >= 100)
        # The group is one that the reader finds in the report.
        if group == "your seven planets":
            assert lower is None
        elif behind:
            assert group == "the" + behind[0][3:]
            assert listed is None
        else:
            assert group.startswith("the planets that count most for your ")
            assert with_the(name) in listed
        # The Shadbala table of the report shows the same.
        if tables:
            shown = {
                row[0]: int(re.search(r"\((\d+)%\)", row[1]).group(1))
                for row in tables[0]
            }
            assert shown[name] == int(percent)
            lowest = min(shown.values())
            if lower is None:
                assert shown[name] == lowest
            else:
                assert shown[lower.group(1)] == int(lower.group(2)) == lowest
                assert lowest < shown[name]
                assert with_the(lower.group(1)) not in (listed or "")
        # The strength table, where the report names it.
        other = f"The strength table calls {with_the(name)} strong."
        named = any(
            "strength table" in text
            for item in report.sections if item["id"] != "remedies"
            for text in section_texts(item)
        )
        assert named == (kind.id != "numerology")
        differs = (
            named and int(percent) < 100
            and condition(chart, name) == "strong"
        )
        assert (other in texts[0]) == differs, texts[0]
        if differs:
            assert "Shadbala also counts the hour of birth" in texts[0]


def test_the_least_strength_card_has_all_its_forms():
    """Each form of the card is met among the test charts: the lowest of all
    seven, a lower planet outside the topic, and a planet that the strength
    table calls strong."""
    forms = set()
    for kind in EVERY_REPORT:
        if kind.id not in ("career", "muhurta"):
            continue
        for number, chart in enumerate(random_charts(40, seed=91)):
            report = make_report(kind, chart, number)
            for card in find_section(report, "remedies")["cards"]:
                for text in card["paragraphs"]:
                    if "has the least strength" not in text:
                        continue
                    forms.add((kind.id, "seven" if LOWER.search(text) is None
                               else "lower outside"))
                    if "The strength table calls" in text:
                        forms.add((kind.id, "strong"))
                    if "that count most for your" in text:
                        forms.add((kind.id, "named"))
    assert forms == {
        ("career", "seven"), ("career", "lower outside"),
        ("career", "strong"), ("muhurta", "seven"),
        ("muhurta", "lower outside"), ("muhurta", "named"),
        ("muhurta", "strong"),
    }


@each_report
def test_no_other_chapter_leans_on_them(kind):
    report = make_report(kind, CHARTS[0], 0)
    for item in report.sections:
        if item["id"] != "remedies":
            words = " ".join(section_texts(item)).lower()
            assert "mantra" not in words and "remed" not in words, item["id"]


def test_every_question_has_its_own_act():
    ids = {kind.id for kind in EVERY_REPORT}
    # These two bring cards of their own.
    assert set(TOPIC_ACTS) == ids - {"muhurta", "year"}
    texts = [text for _, text in TOPIC_ACTS.values()]
    assert len(set(texts)) == len(texts)


# --- The free kundli -------------------------------------------------------

def test_the_free_kundli_has_one_or_two():
    for chart in CHARTS:
        found = for_kundli(chart, NOW)
        lord = chart.dasha.at(NOW)[0].lord
        least = least_strong(chart)[0]
        names = [item["planet"] for item in found]
        assert names == list(dict.fromkeys([lord, least]))
        for item in found:
            words = " ".join([
                item["why"], item["on_page"], item["beside"], item["say"],
                item["give"],
            ])
            assert not NEVER.search(words)
            assert item["mantra"] == mantra_of(item["planet"])


def test_the_free_kundli_says_when_our_points_name_another_planet():
    """The card said "Saturn is the least strong of your seven planets", by
    Shadbala. On the same page our point table called another planet the
    weakest in 7 charts of 10, and this very planet the strongest in 1 of
    12. Now the card says what the table gives, and why the two differ."""
    kinds = set()
    for chart in random_charts(60, seed=77):
        name, percent = least_strong(chart)
        cards = {item["planet"]: item for item in for_kundli(chart, NOW)}
        card = cards.pop(name)
        # The file keeps its short line, for it has five full pages.
        assert f"(Shadbala {percent}%)." in card["why"]
        asks = "of what the classical count (Shadbala) asks for."
        assert asks in card["on_page"]
        assert ("That is enough" in card["on_page"]) == (percent >= 100)
        assert all(other["beside"] == "" for other in cards.values())
        # What the page shows under "Which is my strongest planet?".
        places = {
            place["title"].split(" (")[0]: place["planets"]
            for place in answer_strength(chart)["ranking"]
        }
        weakest = places.get("Weakest", places["Strongest"])
        if name in weakest:
            assert card["beside"] == ""
            kinds.add("the same planet")
            continue
        assert "Shadbala also counts the hour of birth" in card["beside"]
        if name in places["Strongest"]:
            words = f"gives {with_the(name)} the most points"
        else:
            last = join_words([with_the(planet) for planet in weakest])
            words = f"gives {last} the fewest points"
        assert words in card["beside"]
        kinds.add(words.rsplit(" ", 2)[1])
    assert kinds == {"the same planet", "most", "fewest"}


def test_the_kundli_file_shows_them_and_stays_short():
    born = {"name": "Asha Rao", "born": "1 June 1995", "place": "Hyderabad"}
    for chart in CHARTS:
        view = kundli_view(chart, NOW)
        pages = PdfReader(BytesIO(
            kundli_pdf(view, born, date(2026, 12, 29))
        )).pages
        assert len(pages) <= 5
        text = " ".join(page.extract_text() for page in pages)
        assert "Simple remedies" in text
        for item in view["remedies"]:
            assert item["mantra"]["latin"] in text
        assert "nobody can promise a result" in " ".join(text.split())
