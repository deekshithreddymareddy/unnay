"""The words of the career report: ties, reasons, the scale and the method.

The points behind them are tested in test_report_rules.py, the claims about
Jupiter and Saturn in test_transit_claims.py.
"""

import re
from datetime import datetime, timezone

import pytest
from book_checks import (
    check_banned_phrases, check_drawing_notes, check_no_age_for_ai,
    check_on_topic, check_report, make_report, random_charts,
)
from made_up_charts import main_chart
from test_reports import random_adult_charts

from vama import calculate_chart
from vama.constants import SIGN_LORDS, SIGNS
from vama.reports import career, timing_words
from vama.reports.base import section_texts
from vama.reports.timing_words import number_text
from vama.reports.topics.career import TOPIC
from vama.topic_timing import one_decimal

NOW = datetime(2026, 12, 8, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def made():
    """Gives (facts, text) of the report for 150 random adults."""
    results = []
    for chart in random_adult_charts(150):
        facts = career.calculate(chart, NOW)
        results.append((facts, career.build_text(facts)))
    return results


def sections_of(text: dict) -> dict:
    """Takes a report text. Gives {section id: section}."""
    sections = {}
    for item in text["sections"]:
        sections[item["id"]] = item
    return sections


def body_of(item: dict) -> str:
    """Takes a section. Gives its paragraphs as one text."""
    return " ".join(item["paragraphs"])


def half_year_totals(facts: dict) -> list[float]:
    """Gives the total of every six months in a row."""
    scores = [month["score"] for month in facts["months"]]
    totals = []
    for start in range(55):
        totals.append(round(sum(scores[start:start + 6]), 1))
    return totals


# --- Plain words -----------------------------------------------------------

BARE_NAME = re.compile(
    r"(?<!the )(?<!The )(?<!your )(?<!this )\b(?:Sun|Moon)\b(?! (?:maha|antar)dasha)"
)


def test_sentences_are_plain_and_short(made):
    for _, text in made:
        for item in text["sections"]:
            # The shared chapters (rewrite=False) are tested in test_books.py
            # and test_meanings.py. These rules are for the career's own text.
            if not item["rewrite"]:
                continue
            for paragraph in item["paragraphs"]:
                assert not BARE_NAME.search(paragraph), paragraph
                assert len(paragraph.split()) <= 75, paragraph
                assert not re.search(r"\bBPHS\b|\bPD\b|—", paragraph)
                assert not re.search(r"\b1 (?:\w+ )?months\b", paragraph)
                # Each section can be read alone.
                for words in ("in the same way", "the same patience",
                              "as described"):
                    assert words not in paragraph
                # "acts for Venus, which shares its sign, and acts for it"
                assert not re.search("acts for [^.]*acts for", paragraph)
            for fact in item["facts"]:
                assert "BPHS" not in fact


def test_the_three_conditions_are_explained_once(made):
    for _, text in made:
        everything = " ".join(body_of(item) for item in text["sections"])
        assert everything.count("6 or more is strong, 1 to 5 is medium") == 1
        assert everything.count("gives fair support") <= 1


def test_a_planet_without_a_link_is_never_a_reason_for_work(made):
    """It said "It matters for work because Moon has no direct link"."""
    seen = 0
    for facts, text in made:
        for year in facts["years"]:
            item = sections_of(text)[f"year_{year['number']}"]
            for paragraph in item["paragraphs"]:
                assert not re.search("because [^.]*no direct link", paragraph)
                match = re.search(r"the (\w+) antardasha runs\.", paragraph)
                if not match:
                    continue
                has_link = bool(facts["links"][match.group(1)])
                assert ("It matters for work" in paragraph) == has_link
                if not has_link:
                    seen += 1
                    # A planet in a house of this report is no planet
                    # "without a link": the line names its place.
                    placed = "gives this place no points" in paragraph
                    assert ("no direct link with your career houses"
                            in paragraph) != placed
                    assert "The general theme is" in paragraph
                    # It also said "this time tends to be quieter for work" in
                    # the months with the highest scores of the year.
                    assert ("adds little to work by itself"
                            in paragraph) != placed
                    assert "quieter" not in paragraph
    assert seen > 10


def test_each_antardasha_has_its_own_paragraph(made):
    for facts, text in made:
        for year in facts["years"]:
            item = sections_of(text)[f"year_{year['number']}"]
            about_dashas = []
            for paragraph in item["paragraphs"]:
                times = len(re.findall(
                    r"the \w+ antardasha (?:runs|goes on)", paragraph
                ))
                assert times <= 1
                if times:
                    about_dashas.append(paragraph)
            assert len(about_dashas) == len(year["spans"])
            for paragraph, span in zip(about_dashas, year["spans"]):
                assert span["dates"] in paragraph
                assert f"the {span['lords'][1]} antardasha" in paragraph


def test_an_antardasha_begins_in_its_real_month(made):
    """One that began late in November was said to begin in December."""
    seen = 0
    for facts, text in made:
        lords_before = facts["years"][0]["months"][-1]["lords"]
        for year in facts["years"][1:]:
            first = year["months"][0]
            if first["lords"] != lords_before:
                seen += first["begins"] != first["month"]
                body = body_of(sections_of(text)[f"year_{year['number']}"])
                antar = first["lords"][1]
                assert re.search(
                    rf"(?:From|In) {first['begins']}[^.]*, the {antar} "
                    "antardasha runs", body,
                )
            lords_before = year["months"][-1]["lords"]
    assert seen > 0


def test_the_house_is_read_through_its_lord_without_a_rank(made):
    """ "Mars says the most" came before "the Moon speaks loudest"."""
    for _, text in made:
        body = body_of(sections_of(text)["house"])
        assert "the most" not in body
        assert "lighter influence" not in body


# --- What a score means ----------------------------------------------------

def quiet_stretch(facts: dict) -> dict:
    """Gives the stretch of the "quiet" section: the quietest or least
    supported one that the shared chapters name, or the quietest six months
    when the months are even.
    """
    role = career.quiet_role(facts)
    if role is None:
        return facts["stretches"]["quietest"]
    return career.role_stretch(facts, role)


def test_the_first_section_explains_the_score(made):
    for facts, text in made:
        item = sections_of(text)["answer"]
        best = facts["stretches"]["best"]["average"]
        scores = [month["score"] for month in facts["months"]]
        usual = one_decimal(sum(scores) / 60)
        explained = item["paragraphs"][1]
        assert explained.startswith(f"What does {number_text(best)} mean?")
        assert (f"range from {number_text(min(scores))} to "
                f"{number_text(max(scores))}") in explained
        assert f"with an average of {number_text(usual)}." in explained
        assert ("only a little above" in explained) == (best - usual < 1)
        assert "top third of your own range" in item["paragraphs"][2]
        years = [paragraph for paragraph in item["paragraphs"]
                 if paragraph.startswith("The five years average")]
        assert len(years) == 1
        for year in facts["years"]:
            assert number_text(year["average"]) in years[0]


def test_low_support_is_said_once_in_the_answer(made):
    """A best stretch under 5.5 was called "your best half-year" alone."""
    seen = 0
    for facts, text in made:
        timing = facts["book"]["timing"]
        line = timing_words.low_support_line(timing)
        answer = body_of(sections_of(text)["answer"])
        if line:
            seen += 1
            assert answer.count(line) == 1
        assert "go patiently" not in answer
    assert seen > 5


def test_the_quiet_section_agrees_with_its_score(made):
    """A steady half-year was headed "A period to go patiently"."""
    kinds = set()
    for facts, text in made:
        role = career.quiet_role(facts)
        kind = role["role"] if role else "even"
        kinds.add(kind)
        item = sections_of(text)["quiet"]
        heading = {
            "quiet": "Your quietest stretch",
            "least": "Your least supported stretch",
            "even": "Your quieter months",
        }[kind]
        assert item["heading"] == heading
        body = body_of(item)
        assert ("quieter third of your own range" in body) == (kind == "quiet")
        quiet_lines = [line for line in text["key_points"]
                       if "quietest stretch" in line
                       or "least supported stretch" in line]
        # A new mahadasha takes its place among the key points.
        turn = timing_words.maha_change_points(facts["book"])
        assert len(quiet_lines) == (kind != "even" and not turn)
        if quiet_lines:
            assert role["stretch"].dates in quiet_lines[0]
    assert {"quiet", "least"} <= kinds


def test_the_quietest_stretch_is_about_an_average(made):
    """It said "The lowest scores come from", but these can lie outside it."""
    outside = 0
    for facts, text in made:
        stretch = quiet_stretch(facts)
        scores = [month["score"] for month in facts["months"]]
        inside = [month["score"] for month in stretch["months"]]
        outside += min(inside) > min(scores)
        totals = half_year_totals(facts)
        lowest = totals[stretch["start"]] == min(totals)
        item = sections_of(text)["quiet"]
        assert item["paragraphs"][0].startswith(
            f"From {stretch['dates']}, your months average "
            f"{number_text(stretch['average'])} out of 10"
        )
        assert ("no six months in a row average less"
                in item["paragraphs"][0]) == lowest
        assert "lowest scores" not in body_of(item)
    assert outside > 0


def test_the_next_window_fits_before_and_after_the_best(made):
    """It was "a second try", even two years before the best months."""
    kinds = set()
    for facts, text in made:
        best = facts["stretches"]["best"]
        another = career.roles_of(facts).get("another")
        paragraph = sections_of(text)["windows"]["paragraphs"][-1]
        assert not re.search("follow-up|second try|after|second window",
                             paragraph)
        if another is None:
            assert paragraph.startswith("No other six months stand apart")
            continue
        stretch = career.role_stretch(facts, another)
        scores = [month["score"] for month in facts["months"]]
        usual = one_decimal(sum(scores) / 60)
        kinds.add(stretch["start"] < best["start"])
        assert stretch["dates"] in paragraph
        assert (f"It averages {number_text(stretch['average'])}, next to "
                f"{number_text(usual)} for all 60 months.") in paragraph
        # The next strongest stretch never lies inside the close span.
        low, high = timing_words.span_places(facts["book"]["timing"])
        assert not timing_words.overlaps(stretch["start"], 6, low, high)
    assert kinds == {True, False}
    assert "follow-up" not in " ".join(career.REPORT.inside)


def test_the_strongest_stretch_is_explained_by_its_dasha_first(made):
    """The sky in the best months was told first, even when it was less
    helpful than usual. The parts of the score are worked out again.
    """
    told = {"dasha": 0, "less helpful": 0}
    for facts, text in made:
        months = facts["stretches"]["best"]["months"]
        paragraphs = sections_of(text)["windows"]["paragraphs"]
        lift = [paragraph for paragraph in paragraphs
                if paragraph.startswith("These months belong to")]
        if not career.running_lords(months):
            assert not lift
            continue
        assert len(lift) == 1
        # It comes before every paragraph about Jupiter and Saturn.
        for paragraph in paragraphs[:paragraphs.index(lift[0])]:
            assert "Jupiter" not in paragraph and "Saturn" not in paragraph
        for span in career.dasha_spans(months):
            assert f"the {span['lords'][1]} antardasha" in lift[0]
        sky = 0
        dasha = 0
        start = facts["stretches"]["best"]["start"]
        for place, month in enumerate(facts["months"]):
            points = dasha_points(facts, month)
            inside = start <= place < start + 6
            for part, value in (
                ("sky", month["jupiter"]["points"]),
                ("sky", month["saturn"]["points"]),
                ("dasha", points["links"]), ("dasha", points["condition"]),
            ):
                change = value / 6 * inside - value / 60
                if part == "sky":
                    sky += change
                else:
                    dasha += change
        less = "less helpful here than in your average month" in lift[0]
        assert less == (sky < -1e-6 and dasha > 1e-6)
        told["less helpful"] += less
        if "Most of their lift comes from these dasha periods" in lift[0]:
            told["dasha"] += 1
            assert dasha >= sky
    assert min(told.values()) > 0


# --- Why a time is better or quieter ---------------------------------------

def dasha_points(facts: dict, month: dict) -> dict:
    """Works out the links and condition of a month again."""
    totals = {}
    for name, links in facts["links"].items():
        totals[name] = sum(link.points for link in links)
    levels = {"strong": 2, "medium": 1, "weak": 0}
    result = {"links": 0, "condition": 0}
    for lord, share in zip(month["lords"], (0.4, 0.6)):
        result["links"] += 5 * share * totals[lord] / max(totals.values())
        level = facts["conditions"][lord]["level"]
        result["condition"] += share * levels[level]
    return result


def test_the_reasons_are_true(made):
    """Every "closer", "weaker", "more" and "less" is worked out again."""
    words = {
        ("links", 1): "closer links with career",
        ("links", -1): "lighter links with career",
        ("condition", 1): "in better condition than usual",
        ("condition", -1): "in weaker condition than usual",
    }
    sky = re.compile(
        r"(Jupiter|Saturn|Jupiter and Saturn) in the sky gives? (more|less)"
    )
    said = {key: 0 for key in words}
    for facts, text in made:
        usual = {"links": 0, "condition": 0, "jupiter": 0, "saturn": 0}
        for month in facts["months"]:
            points = dasha_points(facts, month)
            points["jupiter"] = month["jupiter"]["points"]
            points["saturn"] = month["saturn"]["points"]
            for part in usual:
                usual[part] += points[part] / 60
        for section_id, stretch, sign in (
            ("windows", facts["stretches"]["best"], 1),
            ("quiet", quiet_stretch(facts), -1),
        ):
            body = body_of(sections_of(text)[section_id])
            change = dict.fromkeys(usual, 0)
            for month in stretch["months"]:
                points = dasha_points(facts, month)
                points["jupiter"] = month["jupiter"]["points"]
                points["saturn"] = month["saturn"]["points"]
                for part in usual:
                    change[part] += (points[part] - usual[part]) / 6
            reasons = 0
            for (part, direction), phrase in words.items():
                if phrase in body:
                    assert direction == sign
                    assert change[part] * sign > 0
                    said[(part, direction)] += 1
                    reasons += 1
            for planets, word in sky.findall(body):
                assert word == ("more" if sign == 1 else "less")
                for planet in planets.split(" and "):
                    assert change[planet.lower()] * sign > 0
                    reasons += 1
            assert reasons, body
            # The largest reason is always told.
            largest = max(change, key=lambda part: change[part] * sign)
            if largest in ("links", "condition"):
                assert words[(largest, sign)] in body
    assert min(said.values()) > 0


# --- Ties ------------------------------------------------------------------

def test_the_lead_of_the_strongest_stretch(made):
    """ "With others close behind" when its lead is small, and the span in
    which support stays close when that is wider than six months.
    """
    kinds = {"clear": 0, "close": 0, "wider": 0}
    for facts, text in made:
        timing = facts["book"]["timing"]
        clear = timing_words.lead_is_clear(timing)
        wider = timing_words.span_is_wider(timing)
        kinds["clear" if clear else "close"] += 1
        kinds["wider"] += wider
        opening = sections_of(text)["answer"]["paragraphs"][0]
        first = text["key_points"][0]
        assert first.startswith(text["highlight"]["big"])
        assert ("with others close behind" in first) != clear
        assert ("No other six months in these five years come close"
                in opening) == clear
        # "By a small margin" was said of a lead that is none, too.
        shared = timing_words.ties_in_span(
            timing, *timing_words.span_places(timing)
        )
        assert ("by a small margin" in opening) == (wider and not shared)
        assert ("share the highest score" in opening) == (wider and shared)
    assert min(kinds.values()) > 5


def test_equal_half_years_are_named_and_are_equal(made):
    """Reads the dates in the text and adds up their scores."""
    longer = re.compile(
        r"Any six months between (\w+ \d{4}) and (\w+ \d{4}) have the same"
    )
    other = re.compile(
        r"(?:and so does|The months from) (\w+ \d{4}) to (\w+ \d{4})"
        r"(?=\.| have the same average)"
    )
    found = {"longer": 0, "other": 0}
    for facts, text in made:
        names = [str(month["month"]) for month in facts["months"]]
        totals = half_year_totals(facts)
        for section_id, name in (("windows", "best"), ("quiet", "quietest")):
            wanted = totals[facts["stretches"][name]["start"]]
            body = body_of(sections_of(text)[section_id])
            for first, last in longer.findall(body):
                found["longer"] += 1
                start = names.index(first)
                assert totals[start] == wanted
                for place in range(start, names.index(last) - 4):
                    assert totals[place] == totals[start]
            for first, last in other.findall(body):
                found["other"] += 1
                assert names.index(last) - names.index(first) == 5
                assert totals[names.index(first)] == wanted
    assert min(found.values()) > 0


def test_years_that_share_the_highest_average(made):
    ties = 0
    for facts, text in made:
        averages = [year["average"] for year in facts["years"]]
        shared = averages.count(max(averages)) > 1
        ties += shared
        answer = body_of(sections_of(text)["answer"])
        assert ("stands highest" in answer) != shared
        assert ("share the top place" in answer) == shared
    assert ties > 0


def field_line(text: dict) -> str:
    """Gives the key point on the field of work."""
    lines = [line for line in text["key_points"]
             if "field of work" in line or line.startswith("Two fields")]
    assert len(lines) == 1, text["key_points"]
    return lines[0]


def test_fields_of_work_with_ties(made):
    """Venus 5, Mars 3 and the Moon 3 were called the "two loudest"."""
    kinds = set()
    for facts, text in made:
        points = {row["planet"]: row["points"] for row in facts["fields"]}
        ranks = sorted(set(points.values()), reverse=True)
        first = {name for name in points if points[name] == ranks[0]}
        second = set()
        if len(first) == 1 and ranks[1] > 0:
            second = {name for name in points if points[name] == ranks[1]}
        kinds.add((len(first) > 1, len(second) > 1))

        item = sections_of(text)["fields"]
        told = re.findall(r"(?:^|\n)For (?:the )?(\w+) the old book names",
                          "\n".join(item["paragraphs"]))
        assert set(told) == first | second
        body = body_of(item)
        assert ("speaks loudest" in body) == (len(first) == 1)
        assert ("share the first place" in body) == (len(first) > 1)
        assert ("comes second" in body) == (len(second) == 1)
        assert ("share the second place" in body) == (len(second) > 1)
        for planet in first | second:
            assert career.MODERN_FIELDS[planet] in body
        # "More than or as many as any other planet" left the tie open.
        style = sections_of(text)["fits"]
        lead = style["found"][0]
        assert ("more than any other planet" in lead) == (len(first) == 1)
        assert ("have the most points" in lead) == (len(first) > 1)
        assert {name for name in points if name in lead} == first
        assert ("One of the planets that lead" in style["paragraphs"][0]) == (
            len(first) > 1
        )
        line = field_line(text)
        assert ("speaks loudest" in line) == (len(first) == 1)
        for planet in first if len(first) < 3 else ():
            # A long pair keeps the first role of each.
            role = career.MODERN_FIELDS[planet]
            if len(first) == 2 and "fields chapter" in line:
                role = role.split(", ")[0]
            assert role in line

        for marked in text["focus"]:
            name, why = marked["planet"], marked["why"]
            if "speaks loudest" in why:
                assert first == {name}
            if "shares first place" in why:
                assert name in first and len(first) > 1
            if "comes second" in why:
                assert second == {name}
            if "shares second place" in why:
                assert name in second and len(second) > 1
    assert {(False, False), (False, True), (True, False)} <= kinds


# --- The method ------------------------------------------------------------

def test_method_text_has_every_number_of_the_code(made):
    """The public method page shows only these paragraphs."""
    for _, text in made[:5]:
        item = sections_of(text)["method"]
        assert item["paragraphs"] == career.METHOD_TEXT
    text = " ".join(career.METHOD_TEXT)
    links = career.HOUSE_LORD_LINKS
    assert links[11][0] == links[1][0] and links[2][0] == links[9][0]
    for rule in (
        f"{links[10][0]} if it rules the 10th house",
        f"{career.SITS_IN_TENTH} if it sits there",
        f"{links[11][0]} if it rules the 11th or 1st",
        f"{links[2][0]} if it rules the 2nd or 9th",
        f"{career.MOON_TENTH_LORD} if it rules the 10th from the Moon",
        f"{career.SITS_WITH_TENTH_LORD} if it sits with the 10th lord",
        f"{career.ASPECTS_TENTH} if it aspects the 10th",
        f"The Sun, Mercury, Jupiter and Saturn get {career.NATURAL_POINTS} more",
        f"Up to {career.DASHA_MOST} come from the links",
        f"{career.MAHADASHA_SHARE:.0%} for the mahadasha",
        f"{career.ANTARDASHA_SHARE:.0%} for the antardasha",
        "2 for strong, 1 for medium and 0 for weak",
        f"six months that average {career.SUPPORTIVE_FROM} or more count as "
        "supportive",
        f"at least {career.YEAR_MARGIN} above your average month",
        f"at least {career.YEAR_MARGIN} below it",
        "top third of your range, is a year to push",
        f"A month gets {career.PLAN_ANTAR_POINTS} when the lord of its "
        "antardasha",
        f"and {career.PLAN_PART_POINTS} when the lord of its pratyantardasha",
        "Rahu and Ketu rule no sign",
        "our own modern method",
        "our own reading of them",
        f"begins at least {career.WINDOW + career.GAP} months before or after",
        f"{career.FIELD_FROM_LAGNA} points for the lagna, "
        f"{career.FIELD_FROM_MOON} for the Moon and {career.FIELD_FROM_SUN} "
        "for the Sun",
        f"gets {career.FIELD_IN_TENTH} if it sits in the 10th house, "
        f"{career.FIELD_TENTH_LORD} if it rules it and "
        f"{career.FIELD_ASPECTS_TENTH} if it aspects it",
        "The first month is the month in which a report is made.",
        "chapters 11, 21, 34, 47 and 48",
        "Phaladeepika calls Saturn difficult in four more signs",
    ):
        assert rule in text, rule
    assert career.CONDITION_POINTS == {"strong": 2, "medium": 1, "weak": 0}
    assert career.TOUCH_POINTS == 0.5
    assert len(set(range(1, 13)) - set(career.SATURN_HELPS)
               - set(career.SATURN_SLOWS)) == 4


def test_links_table_names_each_planet_once(made):
    for facts, text in made:
        for name, links, points in sections_of(text)["method"]["table"]["rows"]:
            numbers = re.findall(r"\((\d+(?:\.\d+)?)\)", links)
            assert sum(float(number) for number in numbers) == float(points)
            if numbers:
                parts = links.split("; ")
                starts = [part.startswith(f"{name} ") for part in parts]
                assert starts == [True] + [False] * (len(parts) - 1), links


def test_the_order_page_lines_are_short():
    assert 3 <= len(career.REPORT.inside) <= 5
    for line in career.REPORT.inside:
        assert len(line.split()) <= 12, line


def test_text_without_any_dasha_left():
    """After more than 120 years the last dasha has ended."""
    old = calculate_chart(
        datetime(1880, 3, 2, 5, 10), 17.385, 78.4867, tz="Asia/Kolkata"
    )
    text = career.build_text(career.calculate(old, NOW))
    assert "antardasha runs" not in body_of(sections_of(text)["year_1"])


# --- The round of R-career: plans, bands, years and the 60 months -----------

GOLDEN_PLANS = {
    # Virgo lagna, Moon in Libra. Made on 8 December 2026, so place 0 is
    # December 2026. Each window is (first, last, antardasha lord, peak).
    "job": ({"Mercury": [10], "Saturn": [6]},
            (0, 5, None, (1, 5)), (31, 40, None, None), None),
    "study": ({"Jupiter": [4], "Saturn": [5], "Venus": [9]},
              (53, 59, "Jupiter", None), None, (0, 3, None, None)),
    "raise": ({"Venus": [2], "Moon": [11]},
              (0, 10, "Moon", (2, 9)), (19, 20, None, None), None),
}


@pytest.fixture(scope="module")
def golden():
    """Gives (chart, facts, text) of the made-up main chart."""
    chart = main_chart()
    facts = career.calculate(chart, NOW)
    return chart, facts, career.build_text(facts)


def plan_points_by_hand(chart, facts: dict, plan: dict) -> list[int]:
    """Works out the points of a plan for each month again, from the houses
    of BPHS chapter 11: 2 for the antardasha lord, 1 for the
    pratyantardasha lord, 1 for Jupiter in the plan's signs (or the
    strongest stretch for a new job).
    """
    rules = {item["id"]: item for item in career.PLANS}[plan["id"]]
    lagna = chart.lagna.point.sign_index
    moon = chart.planets["Moon"].point.sign_index
    lords = set()
    for house in rules["houses"]:
        lords.add(SIGN_LORDS[(lagna + house - 1) % 12])
    start = facts["stretches"]["best"]["start"]
    result = []
    for place, month in enumerate(facts["months"]):
        points = 0
        if month["lords"] and month["lords"][1] in lords:
            points += 2
        if month["part"] in lords:
            points += 1
        jupiter = SIGNS.index(month["jupiter"]["sign"])
        if (jupiter - moon) % 12 + 1 in rules.get("jupiter_from_moon", ()):
            points += 1
        if (jupiter - lagna) % 12 + 1 in rules.get("jupiter_from_lagna", ()):
            points += 1
        if rules["id"] == "job" and start <= place < start + 6:
            points += 1
        result.append(points)
    return result


def window_tuple(window: dict | None) -> tuple | None:
    """Takes a window of a plan. Gives (first, last, antardasha, peak)."""
    if window is None:
        return None
    return (window["first"], window["last"], window["antar"], window["peak"])


def test_the_plans_of_the_made_up_chart(golden):
    """Golden values, worked out by hand from the dasha table of the chart:
    the Moon (11th lord) holds the antardasha until October 2027, Jupiter
    (4th lord) from May 2031; the 10th and 6th lords have none.
    """
    _chart, facts, text = golden
    assert facts["stretches"]["best"]["dates"] == (
        "December 2026 to May 2027"
    )
    for plan in facts["plans"]:
        lords, best, later, near = GOLDEN_PLANS[plan["id"]]
        assert plan["lords"] == lords
        assert window_tuple(plan["best"]) == best
        assert window_tuple(plan["next"]) == later
        assert window_tuple(plan["near"]) == near
    rows = sections_of(text)["plans"]["table"]["rows"]
    whole = "The whole window"
    assert [row[:3] for row in rows] == [
        ["A new job or role", "December 2026 to May 2027",
         "January 2027 to May 2027"],
        ["A new job: the next window", "July 2029 to April 2030", whole],
        ["Further study, such as a degree or course",
         "May 2031 onwards (Jupiter antardasha, which goes on after these "
         "five years)", whole],
        ["Further study: in the next 12 months",
         "December 2026 to March 2027", whole],
        ["Asking for a raise or promotion",
         "December 2026 to October 2027 (Moon antardasha)",
         "February 2027 to September 2027"],
        ["A raise: the next window", "July 2028 to August 2028", whole],
    ]
    assert rows[4][3] == (
        "The antardasha of the Moon, lord of your 11th house (gains). Most "
        "in February 2027 to September 2027: Jupiter over your 11th house; a "
        "short period of Venus, lord of your 2nd house (income)"
    )
    assert rows[3][3].startswith("A short period of Jupiter, lord of your "
                                 "4th house (education)")


def test_the_plan_windows_follow_their_rules(made, golden):
    """Each window is a whole antardasha of a lord of the plan, or a run of
    months with points and no such antardasha; it never ends in the month
    of the report; a window that is open now comes with a later one, one
    that begins a year or more ahead with one in the next 12 months.
    """
    chart, facts, _text = golden
    for plan in facts["plans"]:
        points = [row["points"] for row in plan["rows"]]
        assert points == plan_points_by_hand(chart, facts, plan)
    seen = {"next": 0, "near": 0, "antar": 0, "peak": 0}
    for facts, text in made:
        table = sections_of(text)["plans"]["table"]["rows"]
        for plan in facts["plans"]:
            rows = career.plan_rows(facts, plan)
            assert rows == table[:len(rows)]
            table = table[len(rows):]
            assert rows[0][0] == plan["name"]
            best = plan["best"]
            if best is None:
                assert rows[0][1] == "No month stands out"
                continue
            labels = [row[0] for row in rows]
            for window in (best, plan["next"], plan["near"]):
                if window is None:
                    continue
                first, last = window["first"], window["last"]
                assert last >= 1
                inside = plan["rows"][first:last + 1]
                if window["antar"]:
                    seen["antar"] += 1
                    assert {item["antar"] for item in inside} == {
                        window["antar"]
                    }
                    assert window["antar"] in plan["lords"]
                else:
                    assert all(item["points"] and item["antar"] is None
                               for item in inside)
                if first > 0 and window is not plan["near"]:
                    before = plan["rows"][first - 1]
                    assert before["antar"] != window["antar"] or (
                        window["antar"] is None and not before["points"]
                    )
                if window["peak"]:
                    seen["peak"] += 1
                    low, high = window["peak"]
                    top = max(item["points"] for item in inside)
                    assert first <= low <= high <= last
                    assert (low, high) != (0, 0)
                    assert {item["points"] for item in
                            plan["rows"][low:high + 1]} == {top}
            if plan["next"] is not None or plan["only"]:
                seen["next"] += 1
                assert best["first"] == 0 or best["last"] <= career.LATER_FROM
                assert labels[1].endswith(": the next window")
            if plan["next"] is not None:
                assert plan["next"]["first"] >= max(
                    career.LATER_FROM, best["last"] + 1
                )
            if plan["only"]:
                assert plan["next"] is None
                assert rows[1][1] == "No other window in these five years"
                assert sum(item["points"] > 0 for item in plan["rows"]) == (
                    best["last"] - best["first"] + 1
                )
            if plan["near"] is not None:
                seen["near"] += 1
                assert best["first"] >= career.NEXT_MONTHS
                assert plan["near"]["first"] < career.NEXT_MONTHS
                assert plan["near"]["last"] < career.NEXT_MONTHS
                assert labels[-1].endswith(": in the next 12 months")
            assert len(rows) == 1 + (plan["next"] is not None) + (
                plan["near"] is not None
            ) + plan["only"]
            for row in rows:
                # Every window has its own reasons.
                assert row[3] and row[3][0].isupper()
        assert not table
    assert min(seen.values()) > 10, seen


MONTH_NAME = (
    r"(?:January|February|March|April|May|June|July|August|September|"
    r"October|November|December)"
)


def test_no_plan_window_is_a_month_that_is_nearly_over():
    """From the second review: "December 2026" alone, read on 9 December,
    rested on a short period that ended on 15 December. Over 100 charts no
    window of the table is a single month that ends within 30 days of the
    report, and no window of the next 12 months covers the whole year.
    """
    now = datetime(2026, 12, 9, 12, tzinfo=timezone.utc)
    for chart in random_adult_charts(100):
        facts = career.calculate(chart, now)
        rows = sections_of(career.build_text(facts))["plans"]["table"]["rows"]
        first_month = facts["months"][0]["month"]
        for row in rows:
            assert row[1] != "December 2026", row
            if row[0].endswith(": in the next 12 months"):
                assert row[1] != "December 2026 to November 2027", row
        for plan in facts["plans"]:
            for window in (plan["best"], plan["next"], plan["near"]):
                if window is None or window["first"] != window["last"]:
                    continue
                _start, end = career.month_limits(
                    chart, first_month + window["last"]
                )
                assert (end - now).days > 30, window
            near = plan["near"]
            if near is not None and career.is_whole_year(near):
                cell = career.plan_rows(facts, plan)[-1][1]
                assert cell == "Most of the next 12 months"


def test_rahu_and_ketu_are_never_lords_of_a_plan(made):
    """Rahu and Ketu rule no sign: the twelve signs have seven lords."""
    for facts, _text in made:
        for plan in facts["plans"]:
            assert not {"Rahu", "Ketu"} & set(plan["lords"])
            for planet, houses in plan["lords"].items():
                for house in houses:
                    assert house in {
                        item["id"]: item for item in career.PLANS
                    }[plan["id"]]["houses"]


def test_the_plans_section_is_not_advice_and_not_for_the_ai(made):
    for _facts, text in made[:20]:
        item = sections_of(text)["plans"]
        assert not item["rewrite"]
        assert item["heading"] == "Your plans, dated"
        assert "This is not career advice" in item["paragraphs"][-1]
        assert item["table"]["head"] == [
            "Plan", "Window with most support", "Best months", "Why",
        ]
        ids = [part["id"] for part in text["sections"]]
        assert ids.index("plans") == ids.index("answer") + 1


def test_the_months_carry_the_bands_of_the_shared_chapters(made):
    for facts, _text in made:
        shared = timing_words.bands(facts["book"]["timing"])
        assert [month["band"] for month in facts["months"]] == shared
        # The score maths is unchanged: the absolute levels are still there.
        for month in facts["months"]:
            assert month["level"] == career.level_of(month["score"])


def test_the_kind_of_each_year(made):
    kinds = set()
    for facts, text in made:
        scores = [month["score"] for month in facts["months"]]
        # Both averages have one decimal, as in the text.
        usual = one_decimal(sum(scores) / 60)
        labels = []
        for year in facts["years"]:
            change = year["average"] - usual
            band = timing_words.band_in(min(scores), max(scores),
                                        year["average"])
            if change >= 0.5 - 1e-6 or (band == "stronger" and change > 1e-6):
                wanted = "above"
            elif change <= -0.5 + 1e-6 or (band == "quieter"
                                           and change < -1e-6):
                wanted = "below"
            else:
                wanted = "usual"
            assert year["kind"] == wanted
            kinds.add(wanted)
            tag, words = career.YEAR_KINDS[wanted]
            labels.append(tag)
            item = sections_of(text)[f"year_{year['number']}"]
            assert item["tag"] == tag
            assert item["paragraphs"][0].startswith(
                f"Year {year['number']} is {words} for you"
            )
        if len(set(labels)) > 1:
            line = career.years_point(facts)
            assert line in text["key_points"]
            assert len(line) <= career.KEY_POINT_LENGTH
            for label in labels:
                assert label in line
            if line != f"Year by year: {', '.join(labels)}.":
                # Years in a row of the same kind are named together, so
                # "build and learn, build and learn" is never printed.
                for earlier, later in zip(labels, labels[1:]):
                    assert f"{earlier}, {later}" not in line
                    assert f"{earlier} in year" in line
    assert kinds == {"above", "usual", "below"}


def test_the_months_for_a_new_job_are_a_key_point(made):
    """The free page "When will I get a job?" promises them, so a buyer sees
    them at once, with the same dates as in the table of the plans."""
    sooner = 0
    for facts, text in made:
        job = next(plan for plan in facts["plans"] if plan["id"] == "job")
        lines = [line for line in text["key_points"]
                 if line.startswith("For a new job, ")]
        assert len(lines) == (job["best"] is not None)
        if not lines:
            continue
        rows = sections_of(text)["plans"]["table"]["rows"]
        table = " ".join(" ".join(row[1:3]) for row in rows
                         if "new job" in row[0])
        dates = re.findall(
            r"(?:\d+ )?[A-Z][a-z]+ \d{4}(?: to (?:\d+ )?[A-Z][a-z]+ \d{4})?",
            lines[0],
        )
        assert dates
        for words in dates:
            for month in words.split(" to "):
                assert month in table, (lines[0], table)
        if job["near"] is not None:
            sooner += "comes sooner" in lines[0] or "open now" in lines[0]
    assert sooner > 5


def test_a_new_mahadasha_is_a_key_point(made):
    seen = 0
    for facts, text in made:
        changes = timing_words.maha_change_points(facts["book"])
        if changes:
            seen += 1
            assert changes[0] in text["key_points"]
            answer = body_of(sections_of(text)["answer"])
            for change in facts["book"]["maha_changes"]:
                assert f"your {change['lord']} mahadasha" in answer
    assert seen > 10


def test_the_year_names_its_pratyantardashas_once(made):
    seen = 0
    for facts, text in made:
        named = []
        for year in facts["years"]:
            parts = career.year_parts(facts, year)
            by_antar = {}
            for part in parts:
                by_antar.setdefault((part["maha"], part["antar"]), []).append(
                    part
                )
                if year["number"] > 1:
                    assert year["months"][0]["month"] - part["first"] <= 0
                assert part["first"] - year["months"][-1]["month"] <= 0
                key = (part["maha"], part["antar"], part["lord"],
                       part["start"])
                assert key not in named
                named.append(key)
            for inside in by_antar.values():
                assert len(inside) <= career.MOST_PARTS
            item = sections_of(text)[f"year_{year['number']}"]
            for part in parts:
                seen += 1
                # The dated lines stand in the box that no AI rewrites.
                lines = [line for line in item["when"]
                         if f"the {part['lord']} pratyantardasha" in line
                         and part["end_text"] in line]
                assert len(lines) == 1
            assert len(item["when"]) == len(parts)
        everything = " ".join(body_of(item) for item in text["sections"])
        assert everything.count("the pratyantardashas, give each year") == 1
    assert seen > 100


def test_the_table_of_all_60_months(made):
    for facts, text in made[:30]:
        item = sections_of(text)["months"]
        assert not item["rewrite"]
        rows = item["table"]["rows"]
        assert len(rows) == 60
        for month, row in zip(facts["months"], rows):
            assert row[0] == str(month["month"])
            assert row[1] == month["band"]
            assert float(row[2]) == pytest.approx(month["score"], abs=0.05)
            if month["lords"]:
                assert row[3].split(", ")[:2] == list(month["lords"])
                if month["part"]:
                    assert row[3].split(", ")[2] == month["part"]
            for planet, sign in month["changes"]:
                assert f"{planet} " in row[4]
        for part in facts["parts"]:
            # A pratyantardasha lies inside its antardasha.
            for month in facts["months"]:
                if part["start"] <= month["month"].middle < part["end"]:
                    assert tuple(month["lords"]) == (part["maha"],
                                                     part["antar"])


def test_old_words_are_gone(made):
    """From the review: a "go patiently" period with a supportive score, a
    "second window" years before the best, and a paragraph that said a low
    field planet would "cost you more strength".
    """
    for _facts, text in made:
        everything = " ".join(
            body_of(item) + " ".join(item["facts"]) for item in text["sections"]
        ) + " ".join(text["key_points"])
        for words in ("go patiently", "patient phase", "second window",
                      "At the other end", "cost you more strength",
                      "most public"):
            assert words not in everything, words


def test_every_month_theme_has_a_quiet_side():
    for theme in TOPIC.months.values():
        assert theme.quiet
        assert "most public" not in theme.theme


def test_the_top_box_has_no_number_below_one(made):
    for _facts, text in made:
        note = text["highlight"]["note"]
        assert not re.search(r"\b0\.\d", note), note
        assert "where your 60 months run from" in note


def test_the_drawing_shows_bands_and_kinds(made):
    for facts, text in made[:20]:
        graphic = text["graphic"]
        assert graphic["legend"] == list(career.MONTH_LEGEND)
        looks = {entry["look"] for entry in graphic["legend"]}
        for year, drawn in zip(facts["years"], graphic["years"]):
            assert drawn["level"] == career.YEAR_KINDS[year["kind"]][0]
            for month, bar in zip(year["months"], drawn["bars"]):
                assert bar["look"] == career.BAND_LOOKS[month["band"]]
                # The drawing puts "month-" before the look of a bar.
                assert f"month-{bar['look']}" in looks


def test_the_common_checks_on_twenty_charts():
    """Length, repeats, banned window words, drawing notes, the work and
    money topic of the shared chapters, and no age for the AI.
    """
    for number, chart in enumerate(random_charts(20, seed=19)):
        report = make_report(career.REPORT, chart, number)
        check_report(report)
        check_banned_phrases(report)
        check_drawing_notes(report)
        check_on_topic(report, TOPIC.keeps)
        check_no_age_for_ai(report)


# --- The second polish round: one rule for the sky, cards, years ----------

def test_the_slow_planets_follow_the_score(made):
    """The cards and the drawing of Jupiter and Saturn in the sky use the
    effect that the score gives each month (transit_facts): Saturn is
    slower only in the 12th, 1st, 2nd, 4th and 8th sign from the Moon.
    """
    seen = set()
    for facts, text in made[:60]:
        for key, planet in (("jupiter", "Jupiter"), ("saturn", "Saturn")):
            stays = facts["book"]["slow"][planet]
            for place, month in enumerate(facts["months"]):
                middle = place + 0.5
                for stay in stays:
                    if stay["from"] + 0.1 <= middle < stay["to"] - 0.1:
                        assert stay["name"] == month[key]["sign"]
                        assert stay["effect"] == month[key]["effect"]
                        seen.add((planet, stay["effect"]))
        sky = sections_of(text)["when-sky"]
        assert career.SKY_TAGS_NOTE in sky["paragraphs"]
        tags = {"helps": "helpful", "neutral": "neutral", "slows": "patient"}
        for card in sky["cards"]:
            planet, _, sign = card["title"].partition(" in ")
            if planet not in ("Jupiter", "Saturn"):
                continue
            for stay in facts["book"]["slow"][planet]:
                if sign.endswith(stay["name"]) or sign == stay["name"]:
                    assert card["tag"] == tags[stay["effect"]], card["title"]
    assert ("Saturn", "neutral") in seen and ("Saturn", "slows") in seen


def test_the_month_cards_have_lines_of_this_chart(made):
    """Each short period that begins in one of the twelve months names who
    leads it, with the houses its planet rules (Rahu and Ketu rule none);
    the months inside a plan window say so first.
    """
    seen = {"part": 0, "plan": 0}
    for facts, text in made[:40]:
        cards = sections_of(text)["year-months"]["cards"]
        extra = facts["book"]["extra_dates"]
        for row, card in zip(facts["book"]["year"], cards):
            dates = [named["items"] for named in card["lists"]
                     if named["name"] == "Dates that matter"][0]
            own = extra.get(row["month"], [])
            assert dates[:len(own)] == own
            for line in own:
                seen["plan"] += 1
                assert line.startswith("Your plans: month ") or (
                    line.startswith("Your plans: the one month")
                )
            starts = [day for day in row["dates"] if day["kind"] == "dasha"]
            fuller = [line for line in dates if " takes over the " in line]
            assert len(fuller) == len(starts)
            assert not [line for line in dates if "(pratyantardasha) begins"
                        in line]
            for day, line in zip(starts, fuller):
                seen["part"] += 1
                assert line.startswith(f"{day['date']}, ")
                if day["planet"] in ("Rahu", "Ketu"):
                    assert "rules no sign" in line
                else:
                    assert "lord of your" in line
    assert seen["part"] > 50 and seen["plan"] > 50, seen
    assert career.REPORT.subtitle.startswith(
        "Five years in months, the next twelve in detail"
    )


def test_open_support_is_not_told_to_wait(made):
    """When high support is open now and the strongest stretch comes later
    inside it, no line asks the reader to get ready for it, and the box
    "When it matters" never gives the same dates twice.
    """
    seen = 0
    for facts, text in made:
        item = sections_of(text)["when"]
        dated = [career.full_dates(line) for line in item["when"]]
        pairs = [dates for dates in dated if len(dates) == 2]
        assert len(pairs) == len(set(map(tuple, pairs)))
        if career.open_span_end(facts) is None:
            continue
        seen += 1
        everything = " ".join(item["helps"] + item["when"])
        assert "use the months before it to get ready" not in everything
        assert item["helps"][0] == career.open_line(facts)
        assert "already high now" in " ".join(text["key_points"])
        windows = sections_of(text)["windows"]
        assert windows["when"][0].startswith("Ask, apply or launch now")
    assert seen > 2


def test_the_years_lead_with_their_own_short_period(made):
    """From the second year of one antardasha on, a year names its short
    period with the most career links, and every year ends on its own
    highest months instead of a sentence from a pool.
    """
    seen = 0
    for facts, text in made[:60]:
        for year in facts["years"]:
            item = sections_of(text)[f"year_{year['number']}"]
            body = body_of(item)
            assert body.endswith(career.year_close(year))
            months = year["months"]
            highest = max(month["score"] for month in months)
            if any(month["score"] != highest for month in months):
                first = [month["month"] for month in months
                         if month["score"] == highest][0]
                assert str(first) in item["paragraphs"][-1]
            if "antardasha goes on. This year its short period" in body:
                seen += 1
                assert "with its theme of" not in body
    assert seen > 30
    for kind in career.YEAR_KINDS:
        assert "{when}" in career.YEAR_CLOSES[kind]


def test_the_book_keeps_only_work_lines_from_the_tables(made):
    """A "What helps" line of the meaning tables stays only when it speaks
    of work or money; every chapter still has a "What helps" box.
    """
    from_tables = career.table_helps()
    for _facts, text in made[:40]:
        for item in text["sections"]:
            lines = list(item["helps"])
            for card in item["cards"]:
                for named in card["lists"]:
                    if named["name"] == "What helps":
                        lines.extend(named["items"])
            for line in lines:
                if line in from_tables:
                    assert career.line_tags(line) & TOPIC.keeps, line
    from vama.glossary import GLOSSARY, meaning_in
    d9 = [entry for entry in GLOSSARY if entry["id"] == "d9"][0]
    assert "This book reads it for how firm a planet is" in meaning_in(
        d9, ("career",)
    )["meaning"]


# --- The third polish round: plans to act on, one tip, work-only sky --------

SLOW_LOOKS = {"helps": "marigold", "neutral": "field", "slows": "pale"}


def test_the_slow_planets_drawing_follows_the_score(made):
    """Third review: one Saturn rule everywhere. For every month, the box
    of Jupiter and of Saturn in the drawing of the slow planets has the look
    of the place that the score gives that month (helpful, neutral or
    slower from the Moon), so the drawing never shows Saturn slower where
    the score and the year text call it neutral.
    """
    checked = {"Jupiter": 0, "Saturn": 0}
    slower = 0
    for facts, text in made[:60]:
        drawing = [graphic for graphic in text["more_graphics"]
                   if graphic["after"] == "when-sky"][0]
        count = len(facts["months"])
        planets = list(facts["book"]["slow"])
        for key, planet in (("jupiter", "Jupiter"), ("saturn", "Saturn")):
            top = 6 + planets.index(planet) * 46
            boxes = [shape for shape in drawing["shapes"]
                     if shape["shape"] == "box" and shape["y"] == top]
            for place, month in enumerate(facts["months"]):
                middle = 46 + (place + 0.5) / count * 264
                inside = [box for box in boxes
                          if box["x"] + 1 <= middle <= box["x"] + box["width"]
                          - 1]
                if len(inside) != 1:
                    continue  # the sign changes close to the middle
                effect = month[key]["effect"]
                assert inside[0]["look"] == SLOW_LOOKS[effect], (
                    planet, month["month"]
                )
                checked[planet] += 1
                slower += planet == "Saturn" and effect == "slows"
    assert min(checked.values()) > 2000 and slower > 100, checked


def test_every_plan_window_leaves_time_to_act():
    """Third review: "so when do I switch?". Over 100 charts made on 10
    December: a window that is open already or ends within two months comes
    with the next window, or with a row that says there is none; a window
    of the next 12 months that goes on after them is shown to its real end
    ("November 2027 to February 2028", not "November 2027"); and no window
    is a single month that ends within 30 days.
    """
    now = datetime(2026, 12, 10, 12, tzinfo=timezone.utc)
    seen = {"later": 0, "none later": 0, "runs on": 0}
    for chart in random_adult_charts(100):
        facts = career.calculate(chart, now)
        months = facts["months"]
        for plan in facts["plans"]:
            best = plan["best"]
            if best is None:
                continue
            rows = career.plan_rows(facts, plan)
            windows = career.plan_windows(plan["rows"], months)
            earlier = [window for window in windows
                       if window["first"] < best["first"]]
            if best["first"] == 0 or best["last"] <= career.LATER_FROM:
                if plan["next"] is not None:
                    seen["later"] += 1
                elif plan["only"]:
                    seen["none later"] += 1
                else:
                    assert earlier, rows
                if plan["next"] is not None or plan["only"]:
                    assert rows[1][0].endswith(": the next window")
            for window in (best, plan["next"], plan["near"]):
                if window is None:
                    continue
                shown = career.whole_run(window)
                if shown["first"] == shown["last"]:
                    _start, end = career.month_limits(
                        chart, months[0]["month"] + shown["last"]
                    )
                    assert (end - now).days > 30, rows
            near = plan["near"]
            if near is not None and near["runs_to"] > near["last"] and (
                not career.is_whole_year(near)
            ):
                seen["runs on"] += 1
                cell = rows[-1][1]
                end = months[near["runs_to"]]["month"]
                assert str(end) in cell or "onwards" in cell, cell
                assert rows[-1][2].endswith("(inside the next 12 months)") or (
                    near["peak"]
                )
    assert seen["later"] > 30 and seen["runs on"] > 5, seen


def test_the_tips_count_from_the_first_high_month(made):
    """Third review: the table and the tips must not give a job-switcher two
    opposite instructions. The tip of the strongest six months never asks
    to prepare "two months earlier" for support that has begun or begins
    within two months; when support comes close to its highest before the
    strongest stretch, the tips and the "when" line count from that month.
    """
    seen = {"now": 0, "early": 0}
    for facts, text in made:
        sections = sections_of(text)
        tip = sections["windows"]["helps"][0]
        today = facts["book"]["today"]
        away = career.support_begins(facts) - today
        is_open = career.open_span_end(facts) is not None
        if away <= career.LATER_FROM or is_open:
            assert "two months" not in tip, tip
        if away <= 0 or is_open:
            seen["now"] += 1
            assert "high now" in tip
        early = career.early_span(facts)
        if early is None:
            continue
        seen["early"] += 1
        assert sections["windows"]["when"][0].startswith(
            f"Ask, apply or launch from {early[0]} to {early[1]}; "
        )
        assert tip.startswith(f"Prepare two months before {early[0]}") or (
            str(early[0]) in tip
        )
        best = facts["book"]["timing"].best
        if 0 < best.start - today <= timing_words.NEAR_MONTHS:
            helps = sections["when"]["helps"]
            assert helps[0] == career.early_line(facts)
            assert "first month of your strongest stretch" not in " ".join(
                helps
            )
    assert min(seen.values()) > 3, seen


def test_a_nearest_stretch_inside_the_strongest_is_named_once():
    """Third review: "strongest stretch June to November 2027" next to
    "nearest good stretch June to October 2027" named one stretch twice.
    Over 100 charts, such a nearest stretch is called the strongest one in
    the key points, and the "when" box does not give it again.
    """
    seen = 0
    for chart in random_adult_charts(100):
        facts = career.calculate(chart, NOW)
        if not career.near_is_best(facts):
            continue
        seen += 1
        text = career.build_text(facts)
        when = sections_of(text)["when"]["when"]
        assert not [line for line in when
                    if line.startswith("Your nearest good stretch")], when
        if career.open_span_end(facts) is None:
            assert career.near_best_line(facts) in text["key_points"]
    assert seen > 0


def all_texts_of(text: dict) -> list[str]:
    """Takes a report text. Gives every sentence, fact and table cell."""
    texts = list(text["key_points"])
    for item in text["sections"]:
        texts.extend(section_texts(item))
        if item["table"]:
            for row in item["table"]["rows"]:
                texts.extend(row)
    return texts


def test_the_sky_cards_and_shared_texts_keep_to_work(made):
    """Third review: off-topic lines. The cards of the slow planets name the
    work side of the house they pass from the lagna instead of the general
    reading ("Questions of belief often feel less like duty..."); no
    sentence on spending or saving stays in the book; the 5th house is
    "study and creativity", never romance; and the D9 drawing explains
    moolatrikona, so the word list of the PDF has it.
    """
    from vama.glossary import find_terms
    from vama.meanings.sentence_tags import split_sentences
    from vama.meanings.transits import FROM_LAGNA

    cards = 0
    for facts, text in made[:60]:
        for card in sections_of(text)["when-sky"]["cards"]:
            stay = career.stay_of_card(facts, card)
            planet = card["title"].partition(" in ")[0]
            house = stay["from_lagna"]
            assert card["paragraphs"][-1] == (
                f"{planet} passes through your {career.ordinal(house)} house, "
                f"counted from your lagna: {career.work_area(house)}."
            )
            body = " ".join(card["paragraphs"])
            for sentence in split_sentences(FROM_LAGNA[planet][house]):
                assert sentence not in body
            cards += 1
        texts = all_texts_of(text)
        for words in texts:
            assert "romance" not in words.lower(), words
        for item in text["sections"]:
            for line in item["helps"]:
                assert not career.is_spending(line), line
        for item in text["sections"]:
            parts = list(item["paragraphs"])
            for card in item["cards"]:
                parts.extend(card["paragraphs"])
            for paragraph in parts:
                for sentence in split_sentences(paragraph):
                    assert not career.is_spending(sentence), sentence
        d9 = [graphic for graphic in text["more_graphics"]
              if graphic["after"] == "d9"]
        for graphic in d9:
            ids = [entry["id"] for entry in find_terms(graphic["note"])]
            assert "moolatrikona" in ids
    assert cards > 200
    # A money sentence about earning stays; one about spending goes.
    assert not career.is_spending(
        "Income may follow old effort slowly, and large hopes are cut to a "
        "workable size."
    )
    assert career.is_spending(
        "Spending tends to drift towards escape, such as trips, late screens "
        "and things bought at midnight, so a short weekly look at it helps."
    )
    assert career.without_spending(
        "Gains have a habit of staying. Money may flow to bills and treats. "
        "It returns slowly. Work pays."
    ) == "Gains have a habit of staying. Work pays."


# --- What a buyer can compare inside one report ----------------------------

def test_the_years_give_the_real_day_of_each_move(made):
    """A year said "Around February 2027, Jupiter moves back into Cancer",
    and the chapter on dates said 25 January 2027: the months go by their
    middle. Now each year gives the day, in the order of the days.
    """
    seen = 0
    for facts, text in made:
        starts = {}
        for planet, stays in facts["book"]["slow"].items():
            starts[planet] = {stay["start"]: stay for stay in stays}
        for year in facts["years"]:
            body = body_of(sections_of(text)[f"year_{year['number']}"])
            assert not re.search(r"Around \w+ \d{4}, (?:Jupiter|Saturn)", body)
            order = []
            for day, planet in re.findall(
                r"On (\d+ \w+ \d{4}), (Jupiter|Saturn) moves", body
            ):
                assert day in starts[planet], (day, planet)
                order.append(starts[planet][day]["from"])
                seen += 1
            assert order == sorted(order)
            changes = sum(len(month["changes"]) for month in year["months"])
            assert len(order) == changes
    assert seen > 500


def test_the_old_book_names_no_trade_of_today(made):
    """The column "In the old book" listed software, engineering and
    fashion. It now holds what Phaladeepika 5.2-8 names.
    """
    new_words = re.compile(
        r"software|engineer|fashion|design|manufactur|operations|finance|"
        r"administration|data|marketing|logistics", re.I
    )
    for planet, old in career.OLD_FIELDS.items():
        assert not new_words.search(old), (planet, old)
        assert old != career.FIELDS[planet]
    for _, text in made[:20]:
        item = sections_of(text)["fields"]
        for row in item["table"]["rows"]:
            assert row[1] == career.OLD_FIELDS[row[0]]
            assert row[2] == career.MODERN_FIELDS[row[0]]
        assert "Phaladeepika, chapter 5" in body_of(item)


def test_a_planet_in_a_house_of_this_report_is_not_without_a_link(made):
    """"Mars has no direct link with your career houses" stood in the
    report of a person with Mars in the 6th house, which has a chapter of
    its own here. About 1 chart in 10 had such a sentence.
    """
    houses = set(TOPIC.houses)
    placed = plain = 0
    for facts, text in made:
        book = facts["book"]
        words = " ".join(
            body_of(item) + " " + " ".join(item["facts"])
            for item in text["sections"]
        )
        for planet, about in book["all_planets"].items():
            if facts["links"][planet]:
                continue
            tied = about["house"] in houses or houses & set(about["ruled"])
            wrong = re.search(
                rf"\b{planet}(?:, \w+ lord now,)? has no direct link", words
            )
            if tied:
                assert not wrong, (planet, wrong.group())
                place = career.unscored_place(book, planet)
                assert place.startswith(("sits in your", "rules your"))
                placed += f"{planet} {place}" in words
            else:
                assert career.unscored_place(book, planet) == ""
                plain += bool(wrong)
    assert placed > 10
    assert plain > 10
