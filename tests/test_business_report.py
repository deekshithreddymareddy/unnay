"""The Business or Job Report: the seven rules, ties, dates and wording.

The parts that came with the book are in test_business_book.py.
"""

import re
from datetime import datetime, timezone

import pytest
from test_reports import random_adult_charts

from vama.reports import business
from vama.reports.base import create_report
from vama.writer import SampleWriter

NOW = datetime(2026, 12, 8, tzinfo=timezone.utc)
LONGEST_PARAGRAPH = 70  # words
CHARTS = 120
# The sections that this report writes itself. The others are shared.
OWN_SECTIONS = (
    "answer", "reasons", "scores", "steps", "business", "job", "week", "style",
    "fields", "ways", "way-founder", "way-partner", "way-freelancer",
    "way-side", "tasks", "changes", "periods", "lines", "both-periods", "fits",
    "customers", "launch", "method",
)


@pytest.fixture(scope="module")
def all_facts():
    """The facts of many random adults."""
    facts = []
    for chart in random_adult_charts(CHARTS):
        facts.append(business.calculate(chart, NOW))
    return facts


@pytest.fixture(scope="module")
def all_texts(all_facts):
    """Gives pairs of facts and the text made from them."""
    return [(facts, business.build_text(facts)) for facts in all_facts]


def find_section(text, section_id):
    """Takes a text and an id. Gives that section."""
    for item in text["sections"]:
        if item["id"] == section_id:
            return item
    raise AssertionError(section_id)


def own_sections(text):
    """Takes a text. Gives the sections that only this report has."""
    found = [item for item in text["sections"] if item["id"] in OWN_SECTIONS]
    assert len(found) == len(OWN_SECTIONS)
    return found


def row(points, reason="x"):
    """Gives one row of the score table."""
    return {"rule": "x", "points": points, "reason": reason}


def rows(*points):
    """Takes the points of the seven rules. Gives them as rows."""
    return [row(number) for number in points]


def field(planet, points):
    """Gives one planet with its points for work."""
    return {"planet": planet, "points": points, "reasons": [], "strength": 0}


# --- Wording ---------------------------------------------------------------

def test_the_sun_and_the_moon_in_sentences(all_texts):
    """ "The Sun antardasha" is a name, and so it has "the" as well."""
    bare = re.compile(r"(?<![Tt]he )(?<![Yy]our )\b(?:Sun|Moon)\b")
    for _, text in all_texts:
        lines = list(text["key_points"])
        for item in own_sections(text):
            lines.extend(item["paragraphs"])
            lines.extend(item["found"] + item["when"] + item["helps"])
            for card in item["cards"]:
                lines.extend(card["paragraphs"])
                for part in card["lists"]:
                    lines.extend(part["items"])
        for line in lines:
            assert not bare.search(line), line


def test_short_paragraphs_and_no_fact_twice_in_a_section(all_texts):
    for _, text in all_texts:
        for item in own_sections(text):
            for paragraph in item["paragraphs"]:
                assert len(paragraph.split()) <= LONGEST_PARAGRAPH, paragraph
            assert len(set(item["facts"])) == len(item["facts"])


def test_the_percentage_is_explained_in_the_first_section(all_texts):
    for _, text in all_texts:
        scale = " ".join(text["sections"][0]["paragraphs"])
        for words in (
            "50% is exactly even", "47% to 53% counts as balanced",
            "54% to 62%, that is a lean", "63% or more is a clear result",
            "up to 19 points",
        ):
            assert words in scale


def test_income_is_not_judged():
    """Three calm sentences, and none of them tells what to do with money."""
    assert set(business.INCOME_MEANING) == {"strong", "medium", "weak"}
    for sentence in business.INCOME_MEANING.values():
        assert "your income may" in sentence
        assert not re.search(r"pric|careful|regular|matter|less|poor", sentence)


def test_lines_for_the_order_page():
    inside = business.REPORT.inside
    assert 5 <= len(inside) <= 6
    for line in inside:
        assert len(line.split()) <= 7


# --- The points ------------------------------------------------------------

def test_both_sides_can_get_the_same_points():
    """The table says "up to" once for both sides."""
    job = (
        business.LORD_POINTS["strong"], business.LINK_WITH_TENTH,
        business.MOST_PLANETS_IN_HOUSE,
        2 * business.SUN_SATURN_POINTS["strong"],
        2 * business.SUN_SATURN_AND_TENTH, business.LINK_WITH_ELEVENTH,
        business.MAHADASHA_POINTS + business.ANTARDASHA_POINTS,
    )
    assert tuple(most for _, most in business.RULES) == job
    assert business.MOST_POINTS == 19


def test_the_table_has_all_points_and_the_facts_do_not_repeat_them(all_texts):
    for facts, text in all_texts:
        table = find_section(text, "scores")["table"]["rows"]
        # Job first, as in the drawing and on the gauge.
        for column, side in ((1, "job"), (2, "business")):
            found = []
            for line in table:
                found.append(int(re.match(r"\d+", line[column]).group()))
            assert sum(found[:-1]) == found[-1] == facts[side]
            for number, rule in enumerate(business.RULES):
                assert found[number] <= rule[1]
            for fact in find_section(text, side)["facts"]:
                for side_row in facts[f"{side}_rows"]:
                    assert side_row["rule"] not in fact


@pytest.mark.parametrize("points, house, text", [
    ((0, 0, 0, 0, 0, 0, 0), 7,
     "Business gets no point from the seven rules, so this side has little "
     "support in your chart."),
    ((0, 0, 0, 0, 0, 0, 3), 7,
     "Business gets points from 1 of the 7 rules. The most it gets from any "
     "one rule is 3 points: the dasha that runs now."),
    ((1, 3, 0, 2, 0, 0, 0), 6,
     "A job gets points from 3 of the 7 rules. The most it gets from any one "
     "rule is 3 points: the link between your 6th and 10th lords."),
    ((0, 0, 1, 1, 1, 0, 0), 6,
     "A job gets points from 3 of the 7 rules. The most it gets from any one "
     "rule is 1 point: what sits in your 6th house; the condition of the Sun "
     "and Saturn; the contact of the Sun or Saturn with your 10th house."),
])
def test_rules_with_the_most_points(points, house, text):
    assert business.gains_text(rows(*points), house) == text


@pytest.mark.parametrize("points, job, percent", [
    (7, 3, 63), (3, 7, 38), (10, 7, 57), (0, 0, 50), (4, 0, 70),
])
def test_a_half_is_rounded_up(points, job, percent):
    """(7 + 3) / (7 + 3 + 6) is 62.5%, which is shown as 63%."""
    assert business.business_percent(points, job) == percent


def test_one_planet_runs_both_dashas():
    """It is named once. The points are those of both."""
    for chart in random_adult_charts(5):
        lord = business.lord_of_house(chart, 7)
        points, reasons = business.dasha_points(
            chart, (lord, lord), 7, ("Mercury",)
        )
        assert points == 3
        assert reasons == [
            f"{lord} runs the mahadasha and the antardasha, and rules the 7th "
            "house"
        ]


# --- Ties ------------------------------------------------------------------

def test_key_points_name_a_rule_with_the_most_points(all_texts):
    """They never call it "the main" one, because other rules can be equal.

    Only the side that leads has such a line. An even chart names a type of
    partner instead.
    """
    for facts, text in all_texts:
        last = text["key_points"][-1]
        if facts["book"]["maha_changes"] and len(text["key_points"]) == 6:
            # A new mahadasha takes the place of this line.
            assert "mahadasha begins on" in " ".join(text["key_points"])
        elif facts["side"] == "business":
            assert last.startswith("This speaks for business: ")
        elif facts["side"] == "job":
            assert last.startswith("This speaks for a job: ")
        else:
            assert last.startswith("A type of partner that may suit you: ")


@pytest.mark.parametrize("points, shown", [
    ((5, 3, 2, 0, 0, 0, 0), 2),
    ((4, 4, 2, 0, 0, 0, 0), 2),
    ((5, 3, 3, 1, 0, 0, 0), 3),
    ((4, 2, 2, 2, 2, 2, 0), 3),  # three at most
    ((9, 0, 0, 0, 0, 0, 0), 1),  # no planet without points
])
def test_number_of_planets_with_subjects(points, shown):
    planets = ("Venus", "Sun", "Moon", "Mars", "Mercury", "Jupiter", "Saturn")
    facts = {
        "fields": [field(*one) for one in zip(planets, points)],
        "turns": dict.fromkeys(planets, ""),
    }
    paragraphs = business.fields_section(facts)["paragraphs"]
    found = [one for one in paragraphs if "stands for" in one]
    assert len(found) == shown
    assert "a second chart made from your birth chart" in paragraphs[1]


def test_both_strongest_half_years_are_key_points(all_texts):
    """Both strongest half-years are named, the same one only once, and a
    line that reaches higher than the leaning side's is said in plain words.
    """
    same = higher = low = 0
    for facts, text in all_texts:
        points = " ".join(text["key_points"])
        own = facts["business_timing"].best.dates
        job = facts["job_timing"].best.dates
        assert "best half-year" not in points
        if own == job:
            same += 1
            assert points.count(own) == 1
            assert f"{own} is your strongest half-year on both paths" in points
            assert "birth chart alone" in points
            continue
        assert own in points and job in points
        side = business.higher_side(facts)
        if side == "business":
            higher += 1
            assert f"a business step is easiest from {own}" in points
        else:
            assert f"Strongest half-year for own business: {own}" in points
        if side == "job":
            higher += 1
            assert f"a step in a job is easiest from {job}" in points
        else:
            assert f"Strongest half-year for a job: {job}" in points
        if business.low_words(facts["job_timing"]) and side != "job":
            low += 1
            assert f"{job}, below our supportive mark." in points
    assert same and higher and low


# --- The coming periods ----------------------------------------------------

def test_the_drawing_has_every_period_with_both_shares(all_texts):
    """There is no table with the same numbers below it."""
    for facts, text in all_texts:
        assert find_section(text, "changes")["table"] is None
        graphic, = [one for one in text["more_graphics"]
                    if one["after"] == "changes"]
        for line, period in zip(graphic["rows"], facts["periods"], strict=True):
            assert line["name"] == f"{period['maha']} / {period['antar']}"
            assert line["note"] == period["dates"]
            job, share = re.fullmatch(
                r"(\d+)% job, (\d+)% business", line["text"]
            ).groups()
            assert int(share) == period["percent"]
            assert int(job) == 100 - period["percent"]


def test_a_period_that_ends_this_month_has_one_month(all_texts):
    ending = 0
    for facts, text in all_texts:
        assert not re.search(r"(\b[A-Z][a-z]+ \d{4}) to \1", str(text))
        first = facts["periods"][0]
        cards = find_section(text, "periods")["cards"]
        assert len(cards) == business.NEXT_PERIODS
        assert cards[0]["title"] == f"{first['antar']} antardasha"
        assert cards[0]["paragraphs"][0].startswith(
            f"It is running now, until {first['to']}, with {first['percent']}% "
        )
        if first["from"] == first["to"]:
            ending += 1
            assert first["dates"] == "December 2026"
    assert ending > 0


def test_the_birth_chart_has_its_own_share(all_facts):
    """Today's answer can come from the dasha, so the text gives both shares.

    It said "the result rests on your birth chart" for charts where the six
    rules of the birth chart alone give another answer.
    """
    other_answer = 0
    for facts in all_facts:
        scores = []
        for side in ("business", "job"):
            scores.append(business.total_points(facts[f"{side}_rows"][:6]))
        share = business.business_percent(*scores)
        section = business.changes_section(facts)
        assert (
            f"Without the dasha, they give {share}% for business and "
            f"{100 - share}% for a job."
        ) in section["paragraphs"][0]
        if business.verdict(share)["side"] != facts["side"]:
            other_answer += 1
        text = " ".join(section["paragraphs"])
        assert "rests on your birth chart" not in text
        assert "for a while" not in text
        assert "moves ahead" not in text
    assert other_answer > 10


def test_the_answer_changes_or_stays_but_not_both(all_texts):
    for facts, text in all_texts:
        changes = " ".join(find_section(text, "changes")["paragraphs"])
        sides = {period["side"] for period in facts["periods"]}
        flips = business.find_flips(facts)
        assert bool(flips) == (len(sides) > 1)
        point = text["key_points"][1]
        if flips:
            assert "the answer changes" in changes
            assert "stays the same" not in changes
            times = "once"
            if len(flips) > 1:
                times = f"{len(flips)} times"
            assert f"changes {times}" in changes
            months = flips[0]["start"] - facts["book"]["today"]
            soon = months <= 18
            if months <= business.SOON_MONTHS:
                # The coming answer leads the first key point; the second
                # says what follows after it.
                assert text["key_points"][0].startswith(
                    f"From {flips[0]['from']} your chart "
                )
                assert "again" in point or "stays the same" in point
            else:
                assert flips[0]["from"] in point
            if months <= business.SOON_MONTHS:
                pass
            elif soon:
                # A change within 18 months is flagged in the key points.
                assert point.startswith("Within 18 months, from ")
                assert f"({flips[0]['percent']}% business)" in point
            else:
                assert f"changes {times} in ten years" in point
                assert ("first in" in point) == (len(flips) > 1)
            for period in flips[:business.MOST_FLIPS]:
                assert business.flip_text(period) in changes
        else:
            assert "the answer changes" not in changes
            assert "stays the same" in changes and "stays the same" in point
            shares = [period["percent"] for period in facts["periods"]]
            assert f"{min(shares)}%" in changes and f"{max(shares)}%" in changes


def test_highlight_fits_the_result(all_texts):
    seen = set()
    for facts, text in all_texts:
        top = text["highlight"]
        seen.add((facts["side"], facts["clear"]))
        birth = facts["birth_percent"]
        assert top["note"].count("Your nature (birth chart): ") == 1
        if facts["side"] == "balanced":
            # A balanced result is still answered: by its form, and with the
            # side it tips to.
            assert top["small"] == "Too close to call a lean, so your answer is"
            # A light side project (under 4 points) gives one path at a
            # time instead.
            big = "A side project beside a job"
            if business.answer_kind(facts) == "serial":
                big = "One path at a time"
            assert top["big"] == big
            assert top["note"].startswith(business.hair_text(facts))
        else:
            assert top["big"].lower() == facts["side"]
            assert ("clearly favours" in top["small"]) == facts["clear"]
            if facts["side"] == "job":
                birth = 100 - birth
            assert f"Your nature (birth chart): {birth}% " in top["note"]
        if facts["periods"]:
            assert f"Right now (until {facts['periods'][0]['to']})" in (
                top["note"]
            )
    assert len(seen) == 5


def test_without_coming_periods():
    """A person above 120 years has no dasha. The text still works."""
    chart, = random_adult_charts(1)
    report = create_report(
        business.REPORT, chart, datetime(2150, 1, 1, tzinfo=timezone.utc),
        SampleWriter(),
    )
    ids = [item["id"] for item in report.sections]
    assert "periods" not in ids
    kinds = [graphic["kind"] for graphic in report.more_graphics]
    assert "rows" not in kinds
    changes = next(item for item in report.sections if item["id"] == "changes")
    assert "no coming periods to compare" in " ".join(changes["paragraphs"])


def test_a_launch_month_in_the_quietest_stretch_is_a_small_one(all_facts):
    """The best month of a weak year can lie in the quietest stretch. The card
    may then not send the buyer into a large opening."""
    seen = 0
    for facts in all_facts:
        quiet = business.path_roles(facts["business_timing"]).get("quiet")
        for year in facts["launches"]:
            text = " ".join(business.launch_card(facts, year)["paragraphs"])
            inside = quiet is not None and (
                0 <= year["best"]["month"] - quiet["stretch"].start
                < quiet["stretch"].length
            )
            assert ("A small trial suits it better" in text) == inside
            seen += inside
    assert seen
