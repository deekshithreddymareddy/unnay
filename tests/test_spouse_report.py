"""Spouse timing: the rules, the windows and the text about them.

What all reports share is in test_reports.py.
"""

import re
from datetime import datetime, timezone
from pathlib import Path

import pytest
from jinja2 import Environment, FileSystemLoader
from test_reports import random_adult_charts

from vama import calculate_chart
from vama.reports import find_report, spouse
from vama.reports.base import create_report
from vama.spouse_timing import (
    ANTARDASHA_SHARE, CLEAR_LINK, GAP_MONTHS, HORIZON_MONTHS,
    HOUSE_LORD_POINTS, MAHADASHA_SHARE, MOST_MONTHS, TRANSIT_POINTS,
    WINDOW_MONTHS, Month, find_windows, marriage_links,
    score_months,
)
from vama.writer import SampleWriter
from vama_web.exports.graphics import year_marks
from vama_web.scenes import scene_svg

NOW = datetime(2026, 12, 7, tzinfo=timezone.utc)
SPOUSE = find_report("spouse")
TEMPLATES = Path(__file__).resolve().parent.parent / "vama_web" / "templates"
# The sections this report writes itself. The others come from book.py.
# "second_window" and "quiet" are left out when no such stretch is named.
OWN_IDS = {
    "answer", "next_year", "why", "family", "second_window", "quiet",
    "slow_planets", "years", "until_then", "seventh", "lord", "your_side",
    "jupiter", "navamsa", "partner", "meeting", "growth", "fits",
    "fit_signs", "fits_table", "method", "fit_method",
}


def make_chart(*when):
    """Takes a birth time. Gives a chart for Hyderabad."""
    return calculate_chart(
        datetime(*when), 17.385, 78.4867, tz="Asia/Kolkata"
    )


@pytest.fixture(scope="module")
def chart():
    # Virgo lagna, so Pisces is the 7th house and Jupiter its lord. Jupiter is
    # in Pisces, Moon in Leo, Ketu in Aquarius.
    """Gives the chart that most tests here use."""
    return make_chart(1998, 6, 1, 14, 30)


@pytest.fixture(scope="module")
def timing(chart):
    """Gives the windows of that chart."""
    return find_windows(chart, NOW)


# --- Timing rules ----------------------------------------------------------

def test_links_follow_the_house_rulers(chart):
    """Links follow the house rulers."""
    texts = {
        name: {link.text for link in links}
        for name, links in marriage_links(chart).items()
    }
    assert texts["Jupiter"] == {
        "Jupiter is the planet that blesses marriage",
        "Jupiter rules your 7th house (marriage)",
        "Jupiter sits in your 7th house",
    }
    assert texts["Venus"] == {
        "Venus is the planet of love and marriage",
        "Venus rules your 2nd house (family)",
    }
    assert texts["Saturn"] == {
        "Saturn rules your 5th house (romance)",
        "Saturn rules the 7th house counted from your Moon",
    }
    assert texts["Moon"] == {"Moon rules your 11th house (hopes fulfilled)"}
    assert texts["Ketu"] == {"Ketu acts for Saturn, the lord of its sign"}


def test_month_arithmetic():
    """Months can be added and subtracted."""
    assert Month(2026, 12) + 1 == Month(2027, 1)
    assert Month(2027, 1) + 84 == Month(2034, 1)
    assert Month(2027, 3) - Month(2026, 12) == 3
    assert str(Month(2030, 6)) == "June 2030"


def test_search_starts_next_month_and_covers_the_horizon(chart):
    """Search starts next month and covers the horizon."""
    scores = score_months(chart, NOW)
    assert len(scores) == HORIZON_MONTHS
    assert scores[0].month == Month(2027, 1)
    for item in scores[::12]:
        running = chart.dasha.at(item.month.middle)
        assert item.lords == tuple(period.lord for period in running)


@pytest.mark.parametrize("year", range(1940, 2009, 12))
def test_windows_are_well_formed_for_many_charts(year):
    """Windows are well formed for many charts."""
    for hour in (1, 9, 17):
        chart = make_chart(year, year % 12 + 1, 11, hour, 20)
        timing = find_windows(chart, NOW)
        for window in (timing.main, timing.second):
            assert window.end - window.start == WINDOW_MONTHS - 1
            offset = window.start - timing.first_month
            assert 0 <= offset <= HORIZON_MONTHS - WINDOW_MONTHS
        apart = abs(timing.main.start - timing.second.start)
        assert apart >= WINDOW_MONTHS + GAP_MONTHS
        assert timing.main.signals >= timing.second.signals
        # The built-in text must pass the same checks as the model's.
        create_report(SPOUSE, chart, NOW, SampleWriter())


def test_rating_needs_signals_that_act_together():
    # February to July 2030 has three signals, but never in the same months.
    # May to October has the 7th lord's antardasha throughout.
    """Rating needs signals that act together."""
    chart = make_chart(1991, 11, 6, 16, 58)
    main = find_windows(chart, NOW).main
    assert main.label == "May 2030 to October 2030"
    assert main.strength == "moderate"


@pytest.mark.parametrize("birth", [
    (1991, 11, 6, 16, 58), (1967, 8, 4, 9, 45), (1998, 10, 18, 17, 44),
    (1984, 3, 2, 5, 10), (2001, 7, 23, 22, 5),
])
def test_ratings_hold_in_most_months(birth):
    """Ratings hold in most months."""
    chart = make_chart(*birth)
    scores = score_months(chart, NOW)
    timing = find_windows(chart, NOW)
    for window in (timing.main, timing.second):
        offset = window.start - timing.first_month
        months = scores[offset:offset + WINDOW_MONTHS]
        assert sum(m.signals >= window.signals for m in months) >= MOST_MONTHS


def test_same_chart_gives_the_same_window(chart, timing):
    """Same chart gives the same window."""
    assert find_windows(chart, NOW) == timing


# --- The quiet months and the text -----------------------------------------

def test_quietest_months_have_the_fewest_signals(chart, timing):
    """Quietest months have the fewest signals."""
    quiet = timing.quietest
    assert quiet.end - quiet.start == WINDOW_MONTHS - 1
    scores = score_months(chart, NOW)
    offset = quiet.start - timing.first_month
    assert 0 <= offset <= HORIZON_MONTHS - WINDOW_MONTHS
    chosen = sum(m.signals for m in scores[offset:offset + WINDOW_MONTHS])
    start = timing.main.start - timing.first_month
    best = sum(m.signals for m in scores[start:start + WINDOW_MONTHS])
    assert chosen < best


def test_report_states_all_three_periods(chart, timing):
    """Report states all three periods."""
    assert timing.main.label == "June 2030 to November 2030"
    assert timing.second.label == "June 2031 to November 2031"
    report = create_report(SPOUSE, chart, NOW, SampleWriter())
    assert report.highlight["big"] == timing.main.label
    # The strongest stretch comes first on the cover, the others in date
    # order, each with the look of its role.
    spans = report.graphic["spans"]
    dates = [span["dates"] for span in spans]
    assert dates == [
        timing.main.label, timing.quietest.label, timing.second.label,
    ]
    assert [span["look"] for span in spans] == ["main", "quietest", "second"]
    assert [span["name"] for span in spans] == [
        "Strongest stretch", "Quietest stretch", "Next strongest stretch",
    ]
    text = {}
    for item in report.sections:
        text[item["id"]] = " ".join(item["paragraphs"])
    everything = " ".join(text.values())
    for label in dates:
        assert label in everything


# --- The text for many charts ----------------------------------------------

@pytest.fixture(scope="module")
def many():
    """Gives 60 random adults as (chart, facts, sections by id)."""
    made = []
    for one in random_adult_charts(60):
        facts = SPOUSE.calculate(one, NOW)
        sections = {}
        for item in SPOUSE.build_text(facts)["sections"]:
            sections[item["id"]] = item
        made.append((one, facts, sections))
    return made


def text_of(item):
    """Takes a section. Gives its paragraphs as one text."""
    return " ".join(item["paragraphs"])


def test_paragraphs_are_short_and_name_the_sun_and_the_moon_well(many):
    """Paragraphs are short and name the Sun and the Moon well."""
    bare = re.compile(
        r"(?<!the )(?<!The )(?<!your )(?<!Your )(?<!partner's )"
        # "Moon sign" and "Moon star" are names of their own.
        r"\b(?:Sun|Moon)\b(?! (?:maha|antar)dasha| signs?\b| stars?\b)"
    )
    for _, facts, sections in many:
        for name, item in sections.items():
            if name not in OWN_IDS:
                continue
            for paragraph in item["paragraphs"]:
                assert len(paragraph.split()) <= 70, paragraph
                assert not bare.search(paragraph), paragraph
                # "in January 2027 to May 2032" is wrong English.
                assert not re.search(r"\bin [A-Z]\w+ \d{4} to ", paragraph)
                assert ";" not in paragraph
        for line in SPOUSE.build_text(facts)["key_points"]:
            assert not bare.search(line), line


def test_the_lead_is_told_as_it_is(many):
    """The answer never says that no other stretch has more support. When
    other six months come within half a point, it names the span where
    support stays close to its highest, and the key point says so too.
    """
    spans = 0
    for _, facts, sections in many:
        timing = facts["book"]["timing"]
        text = text_of(sections["answer"])
        lines = SPOUSE.build_text(facts)["key_points"]
        assert "No other stretch has more support" not in text
        assert lines[0].startswith(facts["main"]["dates"])
        assert "is your best time" in lines[0]
        first, last = spouse.close_span(timing)
        if spouse.span_is_wider(timing):
            spans += 1
            assert (
                f"Support stays close to its highest from {first} to {last}."
            ) in text
            note = lines[0].split("(", 1)[-1]
            assert "support" in note or "almost as strong" in note
        else:
            assert "Support stays close to its highest" not in text
        if spouse.lead_is_clear(timing):
            assert "come close to it" in text
    assert spans


def test_window_roles_name_every_chapter_alike(many):
    """The answer, the family page and the chapter on dates use the same
    names and dates for the stretches.
    """
    for _, facts, sections in many:
        for window in facts["windows"]:
            line = f"{spouse.full_name(window)}: {window['dates']}"
            assert any(
                when.startswith(line) for when in sections["answer"]["when"]
            ), line
            assert window["dates"] in " ".join(
                sections["family"]["when"] + sections["family"]["paragraphs"]
            ) or window["name"] in text_of(sections["family"])


def test_signals_are_told_as_they_are(many):
    """"At least two signals" holds in four months; each month is listed."""
    for one, facts, sections in many:
        months = score_months(one, NOW)
        for name, section_id in (
            ("main", "why"), ("second", "second_window"), ("quietest", "quiet"),
        ):
            if facts[name] is None:
                assert section_id not in sections
                continue
            start = facts[name]["offset"]
            real = [m.signals for m in months[start:start + WINDOW_MONTHS]]
            line = ", ".join(str(number) for number in real)
            assert sections[section_id]["facts"][0] == (
                f"Signals month by month, out of 4: {line}"
            )
            if name == "quietest":
                text = text_of(sections["quiet"])
                # Another stretch can have a smaller sum, so none is given.
                assert "possible signals" not in text
                assert "In most" not in text
                continue
            if name == "main":
                section_id = "answer"
            words = re.search(
                r"In most months of (?:this window|this stretch|your "
                r"strongest stretch) we count "
                r"(all four|at least three|at least two|at least one) signal",
                text_of(sections[section_id]),
            ).group(1)
            last = words.split()[-1]
            number = ("one", "two", "three", "four").index(last) + 1
            assert sum(signals >= number for signals in real) >= MOST_MONTHS


def test_antardashas_have_their_full_dates(many):
    """Those that reach beyond the seven years are not cut."""
    for one, facts, sections in many:
        rows = sections["years"]["table"]["rows"]
        months = score_months(one, NOW)
        for row, item in ((rows[0], months[0]), (rows[-1], months[-1])):
            period = one.dasha.at(item.month.middle)[1]
            first = period.start.astimezone(one.local_time.tzinfo)
            last = period.end.astimezone(one.local_time.tzinfo)
            assert row[1] == f"{first:%B %Y} to {last:%B %Y}"


def test_a_sign_of_the_birth_chart_adds_nothing_new_in_d9(many):
    """A sign of the birth chart adds nothing new in D9."""
    again = 0
    for _, facts, sections in many:
        told = facts["navamsa"]["sign"] in (
            facts["seventh_sign"], facts["lord_sign"]
        )
        text = text_of(sections["navamsa"])
        assert ("This sign already described" in text) == told
        assert ("This adds a side" in text) == (not told)
        again += told
    assert again


def test_periods_with_equal_points_share_the_first_place(many):
    """Periods with equal points share the first place."""
    shared = 0
    for _, facts, sections in many:
        most = max(row["points"] for row in facts["dashas"])
        lords = {
            row["lords"][1] for row in facts["dashas"] if row["points"] == most
        }
        text = text_of(sections["years"])
        if most == 0:
            continue
        assert ("share the closest link" in text) == (len(lords) > 1)
        # A mahadasha planet can have more points, so the level is named.
        assert "Among the antardasha planets in this table" in text
        shared += len(lords) > 1
        highest = max(facts["points"].values())
        first = list(facts["points"].values()).count(highest)
        assert ("share the first place" in text) == (first > 1)
    assert shared


def test_points_in_the_table_say_what_they_mean(many):
    """Points in the table say what they mean."""
    for one, facts, sections in many:
        links = marriage_links(one)
        rows = sections["years"]["table"]["rows"]
        for row in rows:
            points = sum(k.points for k in links[row[0].split(" / ")[1]])
            meaning = "clear"
            if points < CLEAR_LINK:
                meaning = "slight"
            if points == 0:
                meaning = "none"
            assert row[-1] == f"{points:g} ({meaning})"
        totals = [sum(k.points for k in some) for some in links.values()]
        assert (
            f"between {min(totals):g} and {max(totals):g} points"
            in text_of(sections["years"])
        )


def test_no_reason_is_given_twice(many):
    """One planet can run both dashas, and both windows can share a planet."""
    both = 0
    for _, facts, sections in many:
        second = sections.get("second_window", {"paragraphs": []})
        text = " ".join([text_of(sections["why"]), text_of(second)])
        for reason in re.findall(r"helps because ([^.]+)\.", text):
            assert text.count(f"helps because {reason}") == 1, reason
        both += "runs the antardasha as well" in text
    assert both


def test_each_signal_is_told_as_it_is(many):
    """A dasha below 3 points is never said to give a signal."""
    for _, facts, sections in many:
        text = text_of(sections["why"])
        for item in facts["main"]["dashas"]:
            clear = f"{item['lord']} {item['level']} helps because" in text
            twice = item["level"] == "antardasha" and (
                f"{item['lord']} runs the antardasha as well" in text
            )
            if not twice:
                assert clear == (item["points"] >= CLEAR_LINK)


def test_reasons_of_rahu_with_the_7th_lord():
    """Rahu and Venus, the 7th lord, are together in Libra."""
    one = calculate_chart(
        datetime(1994, 11, 27, 6, 35), 26.85, 80.95, tz="Asia/Kolkata"
    )
    sections = {}
    for item in create_report(SPOUSE, one, NOW, SampleWriter()).sections:
        sections[item["id"]] = item
    assert (
        "The Rahu mahadasha helps because Rahu sits with your 7th lord and "
        "acts for Venus, the lord of its sign, and Venus rules your 7th house "
        "(marriage)."
    ) in sections["why"]["paragraphs"][3]
    # Both dashas of the next strongest stretch were explained in the
    # strongest one, so one sentence says so for both.
    assert sections["second_window"]["paragraphs"][2] == (
        "The Rahu mahadasha and the Jupiter antardasha help, as in your "
        "strongest stretch."
    )


def test_every_house_of_venus_has_its_own_idea(many):
    """Every house of Venus has its own idea."""
    facts = many[0][1]
    texts = set()
    for lord in ("Venus", "Mars"):
        for house in range(1, 13):
            changed = facts | {"venus_house": house, "lord": lord}
            text = text_of(spouse.your_side_section(changed))
            assert spouse.CLOSENESS_BY_HOUSE[house][1] in text
            assert "coffee" not in text
            texts.add(text)
    assert len(texts) == 24


def test_partner_advice_goes_on_in_small_letters(many):
    """Partner advice goes on in small letters."""
    for _, _, sections in many:
        assert re.search(
            r"such a person: [a-z]", text_of(sections["partner"])
        )


def test_method_text_gives_the_numbers_of_the_rules(chart):
    """Method text gives the numbers of the rules."""
    text = text_of(spouse.method_section())
    assert HOUSE_LORD_POINTS[7][0] == 4 and "4 if it rules the 7th" in text
    for house in (2, 5, 11):
        assert HOUSE_LORD_POINTS[house][0] == 2
    assert f"if they have {CLEAR_LINK} points or more" in text
    assert MOST_MONTHS == 4 and "at least four of its months" in text
    assert (ANTARDASHA_SHARE, MAHADASHA_SHARE) == (0.6, 0.4)
    assert "antardasha lord counts 60% and the mahadasha lord 40%" in text
    assert TRANSIT_POINTS == {"Jupiter": (2, 1), "Saturn": (1.5, 0.5)}
    assert "Jupiter adds 2 points for the 7th house and 1 for each" in text
    assert "Saturn 1.5 and 0.5" in text
    assert GAP_MONTHS == 6 and "at least six months between" in text


def test_lines_for_the_order_page_are_short():
    """Lines for the order page are short."""
    assert 3 <= len(SPOUSE.inside) <= 5
    for line in SPOUSE.inside:
        assert len(line.split()) <= 7


# --- The years on the timeline ---------------------------------------------

@pytest.mark.parametrize("month", range(1, 13))
def test_years_on_the_timeline(month):
    """The page and the PDF work them out from the first month alone."""
    first = Month(2027, month)
    graphic = {
        "kind": "timeline", "months": HORIZON_MONTHS, "first": str(first),
        "last": str(first + (HORIZON_MONTHS - 1)), "spans": [],
    }
    marks = year_marks(graphic)
    for mark in marks:
        if mark["has_line"]:
            assert first + mark["start"] == Month(mark["year"], 1)
    assert sum(mark["has_line"] for mark in marks) == 7
    named = [mark for mark in marks if mark["has_name"]]
    assert len(named) >= 6
    # Two numbers need the room of 9 months on a small phone.
    for one, following in zip(named, named[1:]):
        assert following["start"] - one["start"] >= 9

    templates = Environment(
        loader=FileSystemLoader(TEMPLATES), autoescape=True
    )
    # The app adds this filter; the graphics file needs it to load.
    templates.filters["scene"] = scene_svg
    page = templates.get_template("_graphics.html").module.timeline(graphic)
    assert "style=" not in page
    assert re.findall(r">(\d{4})</text>", page) == [
        str(mark["year"]) for mark in named
    ]
    lines = [float(x) for x in re.findall(r'<line x1="([\d.]+)%"', page)]
    assert lines == [
        round(mark["start"] * 100 / HORIZON_MONTHS, 3)
        for mark in marks if mark["has_line"]
    ]
