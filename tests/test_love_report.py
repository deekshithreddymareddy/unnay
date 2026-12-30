"""The meter of the love report: ties, no repeats and no contradictions.

The chapters around it are tested in test_love_book.py.
"""

import re
from collections import Counter

import pytest
from book_checks import NOW, random_charts
from made_up_charts import simple_chart

from vama.reports import love
from vama.reports.base import create_report
from vama.reports.book import FITS
from vama.writer import SampleWriter

# The chapters that only this report has. The shared chapters are tested for
# all reports in test_books.py.
OWN_CHAPTERS = (
    "Your answer", "How you love and choose", "Family, friends and marriage",
    "How the two ways could mix", FITS, "How we worked this out",
)
SIDES = (("love_rows", "your own choice", love.OWN_PICTURES),
         ("family_rows", "family involvement", love.FAMILY_PICTURES))


@pytest.fixture(scope="module")
def made():
    """Gives the facts and the finished report of 100 random adults."""
    pairs = []
    for chart in random_charts(100, seed=5):
        report = create_report(love.REPORT, chart, NOW, SampleWriter())
        pairs.append((love.calculate(chart, NOW), report))
    return pairs


def paragraphs_of(report, section_id) -> list[str]:
    """Takes a report and a section id. Gives its paragraphs."""
    for item in report.sections:
        if item["id"] == section_id:
            return item["paragraphs"]
    raise AssertionError(section_id)


def own_sections(report) -> list[dict]:
    """Takes a report. Gives the sections of the chapters of this report."""
    sections = []
    for item in report.sections:
        if item["chapter"] in OWN_CHAPTERS or item["id"] == "paths":
            sections.append(item)
    return sections


def whole_text(report) -> str:
    """Takes a report. Gives its key points and own sentences as one text.

    The lines "From your chart" are left out: they are short lists such as
    "Moon in Leo, 10th house".
    """
    lines = list(report.key_points)
    for item in own_sections(report):
        lines.extend(item["found"])
        lines.extend(item["paragraphs"])
        lines.extend(item["when"])
        lines.extend(item["helps"])
        for card in item["cards"]:
            lines.extend(card["paragraphs"])
    return "\n".join(lines)


def test_two_rules_with_the_same_points_share_first_place(made):
    ties = Counter()
    for facts, report in made:
        picture = paragraphs_of(report, "practice")[0]
        for rows, side, pictures in SIDES:
            most = max(item["points"] for item in facts[rows])
            leading = [item for item in facts[rows]
                       if item["points"] == most and most > 0]
            met = [item for item in facts[rows] if item["points"]]
            lines = [line for line in report.key_points
                     if f"for {side} share first place: " in line
                     or f" reason for {side}: " in line]
            ties[rows, len(leading)] += 1
            assert len(lines) == (len(leading) > 0)
            if len(leading) == 1:
                word = "Only" if len(met) == 1 else "Main"
                # The reason in plain words, without its points.
                assert lines[0] == (
                    f"{word} reason for {side}: "
                    f"{love.plain_reason(leading[0])}."
                )
                assert "point" not in lines[0].replace("pointing", "")
            if len(leading) == 2:
                assert lines[0].startswith("Two reasons for")
            # The key point and the picture name the leading rules, no others.
            for item in facts[rows]:
                leads = item in leading
                assert (pictures[item["rule"]] in picture) == leads
                if len(leading) == 2:
                    short = love.SHORT_RULES[item["rule"]]
                    assert (f"the {short}" in lines[0]) == leads
    # All three cases were really seen, on both sides.
    for rows, _, _ in SIDES:
        assert all(ties[rows, number] for number in (0, 1, 2))
        assert ties[rows, 3] == 0


def test_the_percentage_is_explained_where_it_first_appears(made):
    seen = set()
    for facts, report in made:
        first, scale = paragraphs_of(report, "answer")[:2]
        higher = max(facts["percent"], 100 - facts["percent"])
        assert f"{facts['percent']}%" in first
        assert "45% to 55%" in scale and "counts as both" in scale
        assert "A clear result is 65% or more" in scale
        if facts["lean"] == "both":
            kind = "neither way has a real lead"
        elif higher < 65:
            kind = f"Your {higher}% lies between the two, so it is a lean"
        else:
            kind = f"Your {higher}% reaches that border"
        assert kind in scale
        seen.add(re.sub(r"\d+", "", kind))
    assert len(seen) == 3


def test_halves_are_rounded_up():
    # (7 + 3) / (7 + 3 + 6) = 62.5%, and (3 + 3) / (3 + 7 + 6) = 37.5%
    assert love.love_percent(7, 3) == 63
    assert love.love_percent(3, 7) == 38


def test_about_one_chart_in_four_is_clear(made):
    clear = 0
    for facts, _ in made:
        clear += max(facts["percent"], 100 - facts["percent"]) >= 65
    # 27% of 3,000 charts. A sample of 100 gives a few points more or less.
    assert 0.18 < clear / len(made) < 0.40


def test_sun_and_moon_have_their_article(made):
    for _, report in made:
        text = whole_text(report)
        # "Your Moon" is fine too.
        assert not re.search(
            r"(?<![Tt]he )(?<![Yy]our )\b(?:Sun|Moon)\b", text
        )
        assert not re.search(r"(?:^|[.!?] )the ", text, re.M)


def test_medium_is_explained_once_and_not_repeated(made):
    for _, report in made:
        text = whole_text(report)
        assert text.count("fair support") == 1
        assert "medium condition" not in text
        assert text.count("takes nothing away") == 1


def test_no_long_paragraph_no_short_book_name_and_no_double_fact(made):
    for _, report in made:
        for item in own_sections(report):
            assert len(set(item["facts"])) == len(item["facts"])
            for paragraph in item["paragraphs"]:
                assert len(paragraph.split()) <= 70, paragraph
        assert not re.search(r"\b(?:BPHS|PD)\b", whole_text(report))


def test_one_fact_that_meets_two_rules_is_told_once():
    # Aquarius lagna: Mercury rules the 5th, the Sun the 7th, Jupiter the 2nd
    # and 11th. Jupiter with the Sun meets three rules on two sides.
    chart = simple_chart("Aquarius", Sun="Virgo", Jupiter="Virgo",
                         Mercury="Cancer", Saturn="Scorpio")
    texts = love.found_paragraphs(love.family_rows(chart))
    assert texts[0].startswith("The Sun, lord of the 7th, and Jupiter, lord of "
                               "the 2nd, share the sign Virgo (3 points).")
    assert texts[1].startswith(
        'The same fact also meets the rule "Jupiter tied to the 7th house or '
        'its lord" (2 points).'
    )


def test_one_lord_of_family_and_elders_has_its_strength_told_once(made):
    """With Virgo or Pisces rising, one planet rules the 2nd and the 9th."""
    seen = 0
    for facts, report in made:
        second, ninth = facts["houses"][2], facts["houses"][9]
        if second["lord"] == ninth["lord"] and second["level"] != "medium":
            seen += 1
            text = " ".join(paragraphs_of(report, "relatives"))
            assert text.count(f"is {second['level']}, so") == 1
            assert text.count(f"{second['lord']}. ") == 2
    assert seen > 0


@pytest.mark.parametrize("first, second, same", [
    ("Mars, lord of the 5th, sits in the 7th house",
     "Mars sits in your 7th house", True),
    ("Venus, lord of the 11th, and Mars, lord of the 5th, aspect each other",
     "Mars and Venus aspect each other", True),
    ("Venus, lord of the 7th, sits in the 11th house",
     "Venus sits in your 5th house", False),
    ("Jupiter rules your 7th house", "Jupiter aspects your 7th house", False),
])
def test_same_fact(first, second, same):
    assert love.same_fact(first, second) is same


def test_every_met_rule_is_explained_and_the_table_is_complete(made):
    for facts, report in made:
        table = report.sections[-2]["table"]["rows"]
        cells = []
        for rows, section_id, side, total in (
            ("love_rows", "own_choice", "Own choice", facts["love"]),
            ("family_rows", "family", "Family", facts["family"]),
        ):
            text = " ".join(paragraphs_of(report, section_id))
            possible = 0
            for item in facts[rows]:
                possible += item["worth"]
                cells.append([item["rule"], side,
                              f"{item['points']} of {item['worth']}"])
                assert (item["meaning"] in text) == (item["points"] > 0)
            cells.append(["Total", side, f"{total} of {possible}"])
        assert table == cells


def test_friends_section_agrees_with_the_meter(made):
    """Venus in the 11th counts 3 points, also if the 11th lord has no link.

    The section once said that the house "adds nothing to the meter" there.
    """
    seen = 0
    for facts, report in made:
        text = " ".join(paragraphs_of(report, "friends"))
        assert "adds nothing" not in text and "no link" not in text
        assert ("If this house adds points to your meter, they are listed "
                'under "What speaks for your own choice".') in text
        own = [item for item in report.sections if item["id"] == "own_choice"]
        assert own[0]["heading"].startswith("What speaks for your own choice: ")
        link, = [item for item in facts["love_rows"]
                 if item["rule"].startswith("11th lord")]
        if facts["venus"]["house"] == 11 and not link["points"]:
            seen += 1
            assert ("Venus sits in your 11th house (3 points)"
                    in " ".join(own[0]["paragraphs"]))
    assert seen > 0


def test_one_circle_for_romance_and_friends_is_one_key_point(made):
    """The romance lines only fill the key points up to six, after the lean,
    its reasons, the timing and the family plan."""
    seen = 0
    shown = 0
    for facts, report in made:
        text = "\n".join(report.key_points)
        shown += "For romance, your chart points to" in text
        fifth, eleventh = facts["houses"][5], facts["houses"][11]
        if fifth["lord_house"] == eleventh["lord_house"]:
            seen += 1
            assert "A useful introduction" not in text
    assert seen > 0 and shown > 0


def test_sign_is_only_used_for_the_zodiac(made):
    for _, report in made:
        headings = " ".join(item["heading"] for item in report.sections)
        text = f"{whole_text(report)} {headings}"
        # "a sign of its own" is the zodiac sign that a planet rules.
        assert not re.search(
            r"\bsigns? (?:of|for)\b(?! its own)", text, re.I
        )
        assert not re.search(r"\b(?:main|only|small) signs?\b", text, re.I)


def test_lord_and_aspect_are_explained_in_the_first_rule_section(made):
    for _, report in made:
        first = paragraphs_of(report, "own_choice")[0]
        assert "The lord of a house is the planet that rules its sign." in first
        assert "To aspect a house means" in first


def test_method_names_what_is_old_and_what_is_modern():
    text = " ".join(love.method_section()["paragraphs"])
    assert (
        "The 9th house as teacher and father, and the 11th as gain and "
        "fulfilment, are in Phaladeepika 1.14 and 1.15. Reading them as elders "
        "and wishes is modern."
    ) in text
    assert "Verse 18.3 is about Venus and Mars sitting together." in text
    assert 'Mars "touches" the 5th or 7th house when it sits in it or' in text
    assert love.REPORT.method_label == "Modern method"


def test_lines_for_the_order_page():
    assert 3 <= len(love.REPORT.inside) <= 5
    for line in love.REPORT.inside:
        assert len(line.split()) <= 9
