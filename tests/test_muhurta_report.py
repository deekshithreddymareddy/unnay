"""The report of good dates (muhurta): its text, its drawings and its limits.

The search itself is tested in test_muhurta.py. Here the finished report is
checked: that every part names the same best date, that times are written the
same way everywhere, that the city stays out of what an AI service may see,
and that nothing medical is ever offered.
"""

import re
import time
from dataclasses import replace
from datetime import date, datetime, timezone

import pytest
from made_up_charts import main_chart
from reportlab.pdfbase.pdfmetrics import stringWidth

from book_checks import (
    NOW, all_lines, check_banned_phrases, check_drawing_notes,
    check_no_age_for_ai, check_on_topic, check_report, drawing_words,
    find_section, make_report, random_charts,
)
from vama.kharmas import WAITING
from vama.matching import place_of_pada
from vama.muhurta import ACTIVITIES, Choice, tara_is_closed, tara_of
from vama.reports.topics.muhurta import TOPICS
from vama.reports import muhurta
from vama.reports.base import (
    build_request, create_report, least_share, section_texts,
)
from vama.reports.book import FITS, WHEN
from vama.reports.checks import find_problems
from vama.spouse_timing import Month
from vama.wedding_year import person_of_moon, wedding_days
from vama.writer import SampleWriter
from vama_web.exports.look import BODY, BOLD, load_everything

MYSURU = {
    "activity": "business", "latitude": 12.2958, "longitude": 76.6394,
    "zone": "Asia/Kolkata", "place": "Mysuru, Karnataka, India",
}
# Times in other forms, which must not appear: "14:05", "9:10am", "9 am".
# A dot is not looked for, because verse numbers such as "2.17" have one.
OTHER_CLOCK = re.compile(
    r"\b\d{1,2}:\d{2}(?! (?:AM|PM)\b)|\b\d{1,2}(?::\d{2})? ?[ap]\.?m\b"
)


def occasion(activity: str, **place) -> dict:
    """Takes an activity and perhaps another place. Gives the details."""
    details = dict(MYSURU)
    details["activity"] = activity
    details.update(place)
    return details


def report_for(activity: str, chart=None, **place):
    """Makes the report in standard wording for the made-up person."""
    return create_report(
        muhurta.REPORT, chart or main_chart(), NOW, SampleWriter(),
        occasion(activity, **place),
    )


@pytest.fixture(scope="module")
def golden():
    """The facts and the text for the made-up person, a launch in Mysuru."""
    facts = muhurta.calculate(main_chart(), NOW, MYSURU)
    return facts, muhurta.build_text(facts)


# --- Every chart -------------------------------------------------------------

def test_many_charts_pass_the_book_checks():
    """40 charts, all eight activities, three cities (the final suite: 200).

    The first 20 also pass the newer checks: no old window words, no colour
    that is wrong on one of the two looks, nothing off the topic of the
    activity and no age in what an AI service may see.
    """
    for number, chart in enumerate(random_charts(40)):
        report = make_report(muhurta.REPORT, chart, number)
        check_report(report)
        assert report.graphics_count >= 12
        assert report.words >= 5000
        if number < 20:
            activity = list(ACTIVITIES)[number % len(ACTIVITIES)]
            check_banned_phrases(report)
            check_drawing_notes(report)
            check_on_topic(report, TOPICS[activity].keeps)
            check_no_age_for_ai(report)


# --- The golden person -------------------------------------------------------

def test_golden_person(golden):
    """6 September 1989, 8:40 AM, Mysuru: star Vishakha, Moon in Libra."""
    facts, text = golden
    assert (facts["birth_star"], facts["moon_sign"], facts["lagna"]) == (
        "Vishakha", "Libra", "Virgo",
    )
    search = facts["search"]
    assert (search.standard, len(search.to_leave_out)) == (34, 26)
    found = []
    for choice in search.choices[:4]:
        found.append((
            muhurta.date_text(muhurta.choice_date(choice)),
            muhurta.hours_text(choice.best), choice.best.score,
        ))
    # Since 9 December 2026 a window keeps 10 minutes from Rahu Kaal,
    # Yamaganda and Gulika: Rahu Kaal ends at 2:01 PM on 20 January.
    assert found == [
        ("Wednesday, 20 January 2027", "2:11 PM to 3:38 PM", 100),
        ("Friday, 12 February 2027", "2:09 PM to 3:23 PM", 94),
        ("Friday, 22 January 2027", "1:29 PM to 3:17 PM", 91),
        ("Thursday, 11 February 2027", "12:10 PM to 1:55 PM", 91),
    ]
    # On 22 January the hours shown keep 10 minutes from the Durmuhurtam
    # that ends at 1:45 PM.
    third = search.choices[2]
    assert muhurta.best_hours(facts, third) == "1:55 PM to 3:17 PM"
    # 28 January has 93 points, but Varjyam leaves no 45 clear minutes in
    # its window, so the dates whose hours keep clear come first.
    shown = facts["shown"][date(2027, 1, 28)]
    assert shown.window.score == 93 and not shown.is_clear
    assert all(facts["shown"][muhurta.choice_date(choice)].is_clear
               for choice in search.choices)
    assert text["highlight"] == {
        "small": "Your best date", "big": "Wednesday, 20 January 2027",
        "note": "2:11 PM to 3:38 PM, local time, 100 of 100 points",
    }


def test_the_best_date_is_the_same_everywhere(golden):
    """Answer, key points, top box, table, cards, WHEN and the drawings."""
    facts, text = golden
    day = "Wednesday, 20 January 2027"
    hours = "2:11 PM to 3:38 PM"
    sections = {item["id"]: item for item in text["sections"]}
    assert day in sections["answer"]["paragraphs"][0]
    assert hours in sections["answer"]["paragraphs"][0]
    assert sections["answer"]["chapter"] == "Your answer"
    assert text["key_points"][0] == f"Your best date: {day}, {hours}."
    assert sections["dates"]["table"]["rows"][0][1:3] == [day, hours]
    assert sections["date-cards"]["cards"][0]["title"] == f"1. {day}"
    # The chapter WHEN names the same date before its windows of months.
    assert sections["when"]["when"][0] == f"Your best date: {day}, {hours}."
    assert f"Best single date in the next 90 days: {day}." in (
        sections["when"]["found"]
    )
    assert day in sections["when-days"]["paragraphs"][0]
    assert sections["when-days"]["chapter"] == WHEN
    assert "20 January" in text["graphic"]["alt"].split(";")[0]
    band = text["more_graphics"][0]
    assert band["title"] == "20 January, from midnight to midnight"
    assert f"Best hours {hours}" in band["alt"]


def test_when_and_the_ten_dates_agree(golden):
    """Every one of the ten dates stands in its month in the WHEN table."""
    facts, text = golden
    table = find_section_in(text, "when-days")["table"]
    listed = []
    for row in table["rows"]:
        month = row[0]
        if row[2] == "none":
            continue
        for number in re.findall(r"\d+", row[2]):
            listed.append(f"{number} {month}")
    expected = []
    for choice in facts["search"].choices:
        day = muhurta.choice_date(choice)
        expected.append(f"{day.day} {day:%B %Y}")
    assert sorted(listed) == sorted(expected)


def find_section_in(text: dict, section_id: str) -> dict:
    """Takes the result of build_text and an id. Gives that section."""
    for item in text["sections"]:
        if item["id"] == section_id:
            return item
    raise AssertionError(section_id)


def test_fits_names_weekdays_tithis_stars_and_lagnas(golden):
    _, text = golden
    fits = find_section_in(text, "fits")
    assert fits["chapter"] == FITS
    names = [row[0] for row in fits["table"]["rows"]]
    assert names == ["Weekdays", "Tithis", "Stars", "Rising signs"]
    for row in fits["table"]["rows"]:
        assert row[2], row  # every item has its reason
    assert "Uttara Ashadha" in fits["table"]["rows"][2][1]


def test_ten_cards_give_every_reason(golden):
    """Each card names all nine parts of the score and its extras."""
    facts, text = golden
    cards = find_section_in(text, "date-cards")["cards"]
    assert len(cards) == 10
    for card, choice in zip(cards, facts["search"].choices):
        lines = []
        for named in card["lists"]:
            lines.extend(named["items"])
        parts = len(choice.best.judgement.parts)
        extras = len(choice.best.judgement.extras)
        assert len([line for line in lines if " of " in line]) == parts
        assert len(lines) >= parts + extras
        assert card["tag"].startswith(f"{choice.best.score} points")


def test_the_cards_say_which_half_decides_the_points_of_the_moon():
    """The Moon 2nd, 5th or 9th from the birth Moon gives 10 points in the
    bright half and 3 in the dark one. Two cards of one report said "Moon
    2nd from yours" with 10 and with 3, and the reason stood only in a
    table four chapters on (30 December 2026). It now stands once above
    the cards, when one of them has such a Moon."""
    seen = set()
    for chart in random_charts(12, seed=9):
        facts = muhurta.calculate(chart, NOW, MYSURU)
        part = find_section_in(muhurta.build_text(facts), "date-cards")
        places = [choice.best.judgement.moon_place
                  for choice in facts["search"].choices]
        wanted = any(place in (2, 5, 9) for place in places)
        assert (muhurta.MOON_HALF_NOTE in part["paragraphs"]) == wanted
        for card, choice in zip(part["cards"], facts["search"].choices):
            place = choice.best.judgement.moon_place
            if place not in (2, 5, 9):
                continue
            lines = [line for named in card["lists"]
                     for line in named["items"]
                     if line.startswith("Moon ") and " from yours" in line]
            bright = choice.best.piece.tithi <= 15
            assert lines[0].endswith("10 of 10" if bright else "3 of 10")
            seen.add(bright)
        seen.add(("note", wanted))
    assert {True, False} <= seen
    assert ("note", True) in seen


# --- Wording -----------------------------------------------------------------

def test_all_times_have_one_form():
    """"9:10 AM to 10:40 AM", always with a date, in the city's time."""
    for activity in ACTIVITIES:
        report = report_for(activity)
        for line in all_lines(report):
            assert not OTHER_CLOCK.search(line), line
        dates = find_section(report, "dates")
        for row in dates["table"]["rows"]:
            assert re.fullmatch(
                r"\d{1,2}:\d{2} [AP]M to \d{1,2}:\d{2} [AP]M"
                r"( \(partly in [A-Za-z ]+\))?", row[2]
            ), row
        best = find_section(report, "best-day")
        assert "Asia/Kolkata" in " ".join(best["facts"])


def test_dates_in_kharmas_stand_behind_the_others():
    """A family in the north would not open a shop on 30 December, although
    that day has the most points. The report says so and names it."""
    chart = main_chart()
    for activity in ACTIVITIES:
        facts = muhurta.calculate(chart, NOW, occasion(activity))
        report = report_for(activity)
        words = " ".join(all_lines(report))
        if activity not in WAITING:
            assert not facts["kharmas"]
            assert "Kharmas" not in words
            continue
        assert [item.sign_index for item in facts["kharmas"]] == [8]
        dates = muhurta.kharmas_dates(facts)
        assert dates
        for result in dates:
            day = result.day.day
            assert date(2026, 12, 16) <= day <= date(2027, 1, 14)
        outside = [choice for choice in facts["search"].choices
                   if not muhurta.in_kharmas(facts, choice.result)]
        assert facts["search"].choices[:len(outside)] == tuple(outside)
        assert "Kharmas: 16 December 2026 to 14 January 2027." in words
        answer = find_section(report, "answer")
        assert muhurta.shown_words(facts, dates[0]) in " ".join(
            answer["paragraphs"]
        )
        rows = find_section(report, "all-dates")["table"]["rows"]
        marked = [row for row in rows if "(in Kharmas)" in row[0]]
        assert len(marked) == len(dates)


def test_the_dates_for_a_new_home_leave_kharmas_for_last():
    """The rule for a new home closes only the December part of Kharmas."""
    late = datetime(2027, 2, 20, tzinfo=timezone.utc)
    facts = muhurta.calculate(main_chart(), late, occasion("home"))
    found = muhurta.new_home_choices(facts["new_home"])
    waits = [one for one, _ in found]
    assert waits == sorted(waits) and any(waits) and not all(waits)
    rows = muhurta.new_home_section(facts)["table"]["rows"]
    assert ["(in Kharmas)" in row[0] for row in rows] == waits


def test_a_reader_in_a_hurry_hears_of_dates_outside_the_ten():
    """Dates in Kharmas come last, so an early one may not be in the ten."""
    now = datetime(2026, 12, 25, tzinfo=timezone.utc)
    facts = muhurta.calculate(main_chart(), now, occasion("business"))
    text = muhurta.hurry_text(facts)
    sooner = muhurta.sooner_dates(facts)
    chosen = [choice.result for choice in facts["search"].choices]
    assert len(sooner) > 1 and all(one not in chosen for one in sooner)
    assert f"Outside the ten, {len(sooner)} dates pass sooner" in text
    assert muhurta.date_cell(facts, sooner[0]) in text


def test_a_best_date_in_kharmas_says_so():
    """With no other date that keeps every rule, one in Kharmas is first."""
    chart = main_chart()
    facts = muhurta.calculate(chart, NOW, occasion("business"))
    dates = muhurta.kharmas_dates(facts)
    choices = [choice for choice in facts["search"].choices
               if choice.result in dates]
    if not choices:
        shown = facts["shown"][dates[0].day.day]
        choices = [Choice(dates[0], (shown.window,))]
    facts["search"] = replace(facts["search"], choices=tuple(choices))
    assert "falls in Kharmas" in muhurta.kharmas_answer(facts)[0]
    assert "falls in Kharmas" in muhurta.kharmas_point(facts)


def test_the_wedding_is_only_a_shortlist_for_the_family_priest():
    report = report_for("wedding")
    assert report.highlight["small"] == (
        "First date to discuss with your family priest"
    )
    assert find_section(report, "dates")["heading"] == (
        "A shortlist to discuss with your family priest"
    )
    assert "family priest" in find_section(report, "answer")["paragraphs"][0]
    assert find_section(report, "priest")
    words = " ".join(section_texts(find_section(report, "answer")))
    assert "best date" not in words.lower()


def test_a_wedding_report_reads_both_birth_stars_and_a_whole_year():
    """The ten dates and the year list suit both people. The year list is the
    one that the free page for two birth stars gives (wedding_year.py)."""
    chart = main_chart()
    other = place_of_pada(12, 2)  # Hasta
    details = occasion("wedding", partner=other)
    facts = muhurta.calculate(chart, NOW, details)
    alone = muhurta.calculate(chart, NOW, occasion("wedding"))
    own = facts["search"].person
    free = wedding_days(
        facts["search"].place, facts["search"].days[0].day.day, 365,
        (replace(own, partner=None), person_of_moon(other)),
    )
    dates = [item.day for item in facts["wedding_days"]]
    assert {item.day for item in free} <= set(dates)
    assert set(dates) < {item.day for item in alone["wedding_days"]}
    for item in facts["wedding_days"]:
        for piece in item.window.pieces:
            for star in (own.star, other.star):
                tara, cycle = tara_of(star, piece.star)
                assert not tara_is_closed(tara, cycle, piece.pada)
                assert (tara, cycle) != (1, 1)
    # A date that keeps every rule among the ten is in the year list too.
    for choice in facts["search"].choices:
        if not choice.is_compromise:
            assert choice.result.day.day in dates

    report = report_for("wedding", partner=other)
    check_report(report)
    check_banned_phrases(report)
    section = find_section(report, "wedding-year")
    assert section["heading"] == "Twelve months of dates for both of you"
    assert len(section["table"]["rows"]) == len(dates)
    assert "Hasta" in section["paragraphs"][1]
    assert "both birth stars" in find_section(report, "priest")[
        "paragraphs"][0]


def test_a_wedding_report_without_the_other_star_says_so():
    report = report_for("wedding")
    section = find_section(report, "wedding-year")
    assert section["heading"] == "Twelve months of wedding dates"
    assert "not given" in section["paragraphs"][1]
    assert "one of two people" in find_section(report, "priest")[
        "paragraphs"][0]
    # Other occasions have no such list, and a partner changes nothing.
    shop = muhurta.calculate(
        main_chart(), NOW, occasion("business", partner=place_of_pada(12, 2))
    )
    assert shop["partner"] is None and not shop["wedding_days"]


def test_nothing_medical_is_offered():
    for activity in ("surgery", "medical", "operation", "", "Business"):
        with pytest.raises(ValueError, match="follow your doctor's timing"):
            muhurta.calculate(main_chart(), NOW, occasion(activity))
    limits = find_section(report_for("study"), "limits")
    assert "Please follow your doctor's timing" in " ".join(
        limits["paragraphs"]
    )
    # The website offers exactly these eight.
    assert list(ACTIVITIES) == [
        "business", "home", "vehicle", "property", "contract", "journey",
        "study", "wedding",
    ]


def test_no_legal_financial_or_medical_advice_and_calm_days_to_leave_out():
    report = report_for("property")
    text = " ".join(
        " ".join(section_texts(item)) for item in report.sections
    ).lower()
    for word in ("lawyer", "stock market", "surgery", "operation"):
        assert not re.search(rf"\b{word}\b", text), word
    leave = find_section(report, "leave")
    assert leave["paragraphs"][0].startswith("This is a quiet list")
    # The 3rd, 5th and 7th taras keep their names, never a fear word.
    for word in ("death", "killer", "danger"):
        assert word not in text


def test_every_rule_names_its_source():
    """The table of sources covers each rule, with "modern" where it is."""
    report = report_for("home")
    rows = find_section(report, "sources")["table"]["rows"]
    rules = [row[0] for row in rows]
    for rule in (
        "Stars for this activity", "Weekdays for this activity",
        "Tithis for this activity", "Rising signs for this activity",
        "Season for this activity", "Empty tithis and new Moon",
        "Vishti karana", "Yogas that are left out", "Tarabala", "Chandrabala",
        "Yamaganda and Gulika", "Rahu Kaal", "Jupiter or Venus near the Sun",
        "Eclipse days", "Lagna not 8th from birth",
    ):
        assert rule in rules, rule
    for row in rows:
        assert row[1], row
    sources = dict(rows)
    assert "modern" in sources["Rahu Kaal"]
    assert "modern" in sources["All points and levels"]


# --- Places and the AI -------------------------------------------------------

def test_the_city_is_named_only_where_no_ai_writes():
    """And the drafts that an AI service may get pass its checks."""
    for activity in ("business", "home", "journey", "wedding"):
        sections = report_for(activity).sections
        share = least_share(sections)
        rewritten = [item for item in sections if item["rewrite"]]
        assert 5 <= len(rewritten) <= 8
        for item in sections:
            words = " ".join([item["heading"], *section_texts(item)])
            if item["rewrite"]:
                assert "Mysuru" not in words, item["id"]
                assert "Asia/Kolkata" not in words, item["id"]
        for item in rewritten:
            request = build_request(item, share)
            assert find_problems(request["draft"], request) == [], item["id"]


def test_a_city_with_summer_time():
    """New York changes its clocks on 14 March 2027, inside the 90 days."""
    report = create_report(
        muhurta.REPORT, main_chart(),
        datetime(2027, 1, 20, 12, tzinfo=timezone.utc), SampleWriter(),
        occasion(
            "journey", latitude=40.7143, longitude=-74.006,
            zone="America/New_York", place="New York, USA",
        ),
    )
    check_report(report)
    words = " ".join(section_texts(find_section(report, "best-day")))
    assert "The clocks there change on 14 March 2027." in words


def test_far_north_where_the_sun_does_not_rise():
    """Tromso in December: the search goes on calmly, with compromises."""
    report = report_for(
        "study", latitude=69.6492, longitude=18.9553, zone="Europe/Oslo",
        place="Tromso, Norway",
    )
    check_report(report)
    lines = " ".join(all_lines(report))
    assert "No sunrise on this date" in lines or "stand in" in lines


def test_the_report_is_made_in_under_three_seconds():
    """A city that no other test uses, so nothing of it is kept yet."""
    start = time.perf_counter()
    facts = muhurta.calculate(
        main_chart(), NOW,
        occasion("home", latitude=13.0827, longitude=80.2707,
                 place="Chennai, India"),
    )
    muhurta.build_text(facts)
    assert time.perf_counter() - start < 3


# --- The drawings ------------------------------------------------------------

def word_boxes(scene: dict) -> list[tuple]:
    """Takes a drawing. Gives the room that each text takes."""
    boxes = []
    for shape in scene["shapes"]:
        if shape["shape"] != "words":
            continue
        font = BODY
        if shape["bold"]:
            font = BOLD
        width = stringWidth(shape["words"], font, shape["size"])
        left = shape["x"]
        if shape["side"] == "middle":
            left -= width / 2
        elif shape["side"] == "end":
            left -= width
        top = shape["y"] - shape["size"] * 0.72
        boxes.append((left, top, left + width, shape["y"], shape["words"]))
    return boxes


OWN = (
    "dates", "best-day", "limb-tithi", "tara", "leave-hours", "fits-lagna",
    "chart-start", "day-2", "day-3", "day-4", "day-5",
)


def test_text_in_drawings_stays_inside_and_never_overlaps():
    load_everything()
    charts = random_charts(12, seed=5)
    for number, chart in enumerate(charts):
        details = occasion(list(ACTIVITIES)[number % 8])
        text = muhurta.build_text(muhurta.calculate(chart, NOW, details))
        scenes = [text["graphic"]]
        for scene in text["more_graphics"]:
            if scene["after"] in OWN:
                scenes.append(scene)
        assert len(scenes) >= 12  # the calendar and eleven of our own
        for scene in scenes:
            assert scene["alt"]
            boxes = word_boxes(scene)
            for left, top, right, bottom, words in boxes:
                assert -0.5 <= left and right <= scene["width"] + 0.5, words
                assert top >= 0 and bottom <= scene["height"], words
            for place, first in enumerate(boxes):
                for second in boxes[place + 1:]:
                    apart = (
                        first[2] <= second[0] or second[2] <= first[0]
                        or first[3] <= second[1] or second[3] <= first[1]
                    )
                    assert apart, (scene["title"], first[4], second[4])


def test_the_calendar_lights_up_the_ten_dates(golden):
    """The main drawing: the best date dark, the others in order."""
    facts, text = golden
    calendar = text["graphic"]
    assert calendar["after"] == "dates"
    moving = []
    for shape in calendar["shapes"]:
        if shape["shape"] == "box" and shape.get("move") == "pop":
            moving.append(shape)
    assert len(moving) == 10
    darkest = [shape for shape in moving if shape["look"] == "ink"]
    assert len(darkest) == 1
    # Every square of the ten shows when its hours begin, and the legend
    # explains the looks, so the note names no colour.
    assert calendar["note"].endswith("under 20 January means 2:11 PM.")
    words = [shape["words"] for shape in calendar["shapes"]
             if shape["shape"] == "words"]
    assert "2:11p" in words
    looks = [entry["look"] for entry in calendar["legend"]]
    assert looks[:2] == ["ink", "marigold"]
    assert {"field", "paper", "open"} <= set(looks)


def test_every_drawing_has_a_legend_and_its_own_note(golden):
    """No colour words, and no two notes alike (the day bands name their
    date and its sunrise)."""
    _, text = golden
    notes = []
    for scene in [text["graphic"], *text["more_graphics"]]:
        if scene["after"] not in OWN:
            continue
        assert scene.get("legend"), scene["title"]
        for words in drawing_words(scene):
            assert not re.search(
                r"\b(white|light|dark|navy|blue|black|cream)\b", words, re.I
            ) or "dark half" in words, words
        notes.append(scene["note"])
    assert len(notes) == len(set(notes))


def test_extra_dates_reach_the_month_lines(golden):
    """The book's own month lines name each of the ten with its hours."""
    facts, _ = golden
    lines = []
    for month_lines in facts["book"]["extra_dates"].values():
        lines.extend(month_lines)
    assert "20 January: your best date, 2:11 PM to 3:38 PM." in lines
    assert "22 January: one of your ten dates, 1:55 PM to 3:17 PM." in lines
    assert len(lines) == len(set(lines)) == 10


def plan_cards(report) -> list[dict]:
    """Gives the four cards of "Your plan in four steps"."""
    return find_section(report, "year-plan")["cards"]


def step_of(card: dict) -> str:
    """Takes a card of the plan. Gives its step."""
    (steps,) = card["lists"]
    assert steps["name"] == "Your step"
    (step,) = steps["items"]
    return step


def test_the_plan_names_the_best_date_in_its_own_months(golden):
    """The made-up person: all ten dates are in the first three months."""
    facts, _ = golden
    first, second, third, fourth = plan_cards(report_for("business"))
    assert first["paragraphs"][-1].startswith(
        "Your best date, 20 January 2027, and 9 more of your ten dates fall "
        "in these months."
    )
    assert step_of(first) == (
        "Choose your day among these dates and fix its hours with everybody "
        "who has to be there."
    )
    for card in (second, third, fourth):
        step = step_of(card)
        assert card["title"] in step, step
        assert step.startswith(
            ("If the day for your launch", "The same holds for ")
        )
        assert "your ten dates" not in " ".join(card["paragraphs"])
    assert "goes by the dates of this report" in find_section(
        report_for("business"), "year-plan"
    )["paragraphs"][0]
    assert list(facts["book"]["plan_steps"]) == [
        rows[0]["month"] for rows in muhurta.quarters(facts["book"])
    ]


def test_the_plan_never_speaks_against_the_dates_of_the_report():
    """The plan told a buyer "Collect offers and names, and decide later" in
    the months of the best date (55 of 120 reports), and "Place the main day
    in these months" where the report has no date (30 December 2026)."""
    seen = set()
    for number, chart in enumerate(random_charts(24, seed=41)):
        details = occasion(list(ACTIVITIES)[number % len(ACTIVITIES)])
        facts = muhurta.calculate(chart, NOW, details)
        report = create_report(
            muhurta.REPORT, chart, NOW, SampleWriter(), details
        )
        own = set()
        for steps in TOPICS[details["activity"]].talk.steps.values():
            own.update(steps)
        best = muhurta.choice_date(muhurta.best_choice(facts))
        named = 0
        cards = plan_cards(report)
        for rows, card in zip(muhurta.quarters(facts["book"]), cards):
            months = [row["month"] for row in rows]
            inside = [
                choice for choice in facts["search"].choices
                if muhurta.in_months(muhurta.choice_date(choice), months)
            ]
            step = step_of(card)
            words = card["paragraphs"][-1]
            assert step not in own, step
            assert "decide later" not in step
            assert "Place the main day" not in step
            if muhurta.in_months(best, months):
                named += 1
                assert muhurta.plain_date(best) in words
                seen.add("best")
            elif inside:
                assert words.startswith(f"{len(inside)} "), words
                first = min(muhurta.choice_date(one) for one in inside)
                assert muhurta.plain_date(first) in words
                seen.add("others")
            else:
                assert "fall in these months" not in words or (
                    details["activity"] == "wedding"
                )
                assert card["title"] in step, step
                seen.add("none")
        assert named == 1
    assert seen == {"best", "others", "none"}


def test_the_steps_of_the_plan_fit_one_date_a_compromise_and_a_wedding(
    golden,
):
    facts, _ = golden
    best = muhurta.best_choice(facts)
    other = facts["search"].choices[1]
    one = muhurta.dates_step(facts, [best], "quieter")
    assert one["texts"] == [
        "Your best date, 20 January 2027, falls in these months. Here the "
        "day decides, not the month: a quieter time suits a modest start "
        "that can grow."
    ]
    assert one["step"].startswith("Fix the hours of this date")
    apart = muhurta.dates_step(facts, [other], "stronger")
    day = muhurta.plain_date(muhurta.choice_date(other))
    assert apart["texts"] == [
        f"1 of your ten dates falls in these months: {day}. By your own "
        "periods these are stronger months as well."
    ]
    assert apart["step"].startswith("Keep this date as another choice")

    # Fewer than ten dates are not called ten, and a compromise is named.
    few = dict(facts)
    broken = replace(best.best, breaks=("the weekday",))
    nearest = replace(best, windows=(broken, *best.windows[1:]))
    assert nearest.is_compromise
    few["search"] = replace(facts["search"], choices=(nearest, other))
    found = muhurta.dates_step(few, list(few["search"].choices), "ordinary")
    assert found["texts"][0].startswith("The nearest date, ")
    assert "and 1 more of your dates fall in these months." in (
        found["texts"][0]
    )
    assert "leaves aside" in found["step"]

    months = [rows[0]["month"] for rows in muhurta.quarters(facts["book"])]
    later = muhurta.later_step(facts, months[2:3], "stronger", False)
    assert later == {"texts": [], "step": (
        f"If the day for your launch has to wait until {months[2]}, these "
        "stronger months stand behind it. Look for the day with your stars, "
        f"weekdays and rising signs under \"{FITS}\"."
    )}
    again = muhurta.later_step(facts, months[3:4], "stronger", True)
    assert again["step"].startswith(f"The same holds for {months[3]}: ")

    wedding = muhurta.calculate(main_chart(), NOW, occasion("wedding"))
    days = wedding["wedding_days"]
    assert len(days) > 1
    held = Month(days[0].day.year, days[0].day.month)
    many = muhurta.wedding_step(wedding, [held, held + 1, held + 2])
    assert " dates of the list of twelve months fall in these months" in (
        many["texts"][0]
    )
    assert muhurta.plain_date(days[0].day) in many["texts"][0]
    assert "take these dates to your family priest" in many["step"]
    empty = muhurta.wedding_step(wedding, [held + (-3)])
    assert empty["texts"] == []
    assert empty["step"].startswith(
        f"The list of twelve months has no date in {held + (-3)}."
    )
    first = muhurta.dates_step(
        wedding, list(wedding["search"].choices), "ordinary"
    )
    assert first["texts"][0].startswith("The first date on your shortlist, ")
    assert "more dates of your shortlist" in first["texts"][0]
    assert "family priest" in first["step"]


def test_a_change_of_period_closes_none_of_the_dates():
    """The answer to "When does my own time change?" ended "If your date
    falls near this change, choose one that is a week or two away from it".
    No rule of the search says so, and the best date was that near in 14 of
    240 reports (30 December 2026)."""
    for number, chart in enumerate(random_charts(6, seed=41)):
        details = occasion(list(ACTIVITIES)[number % len(ACTIVITIES)])
        report = create_report(
            muhurta.REPORT, chart, NOW, SampleWriter(), details
        )
        lines = all_lines(report)
        assert not [line for line in lines if "a week or two away" in line]
        (card,) = [
            card for card in find_section(report, "questions")["cards"]
            if card["title"] == "When does my own time change?"
        ]
        assert card["paragraphs"][-1].endswith(
            "this change closes none of your dates."
        )


def test_birth_star_and_all_dates(golden):
    """The chapter on the birth star names the dates it closed, and the list
    of all dates holds every date that keeps every rule."""
    facts, text = golden
    star = find_section_in(text, "birth-star")
    assert not star["rewrite"]
    assert star["paragraphs"][0].startswith("The sky over Mysuru")
    # Every date it closed, with the hours and points it would have.
    assert star["table"]["rows"] == [
        ["Sunday, 10 January 2027", "2:16 PM to 3:12 PM", "76",
         "tara Vadha, round 1"],
        ["Friday, 5 March 2027", "5:14 PM to 6:33 PM", "75",
         "tara Vadha, round 1"],
    ]
    every = find_section_in(text, "all-dates")
    assert len(every["table"]["rows"]) == facts["search"].standard == 34


def test_quiet_hours_are_named_with_their_date(golden):
    """Durmuhurtam and Varjyam: grouped by name, always with the date."""
    facts, text = golden
    sheet = find_section_in(text, "day-2")
    # Friday: the 4th and the 9th muhurta, as Drik Panchang prints them.
    assert (
        "Many Telugu and Tamil calendars print Durmuhurtam from 9:06 AM to "
        "9:53 AM and from 1:01 PM to 1:47 PM on 12 February."
    ) in sheet["paragraphs"]
    # The window just before the best hours runs into a Durmuhurtam; the
    # sheet says so, and the table keeps the two windows apart.
    assert (
        "Just before it, from 12:48 PM, the time is open too, with Taurus "
        "rising and 91 points. Durmuhurtam from 1:01 PM to 1:47 PM falls "
        "inside it."
    ) in sheet["paragraphs"]
    rows = sheet["table"]["rows"]
    assert ["Best hours", "2:09 PM to 3:23 PM", "94 points, Gemini rising"]         in rows
    assert rows.index(["Second choice", "12:48 PM to 2:08 PM",
                       "91 points, Taurus rising, partly in Durmuhurtam"])         < rows.index(["Durmuhurtam", "1:01 PM to 1:47 PM",
                      "many calendars print it"])
    for number in range(2, 6):
        item = find_section_in(text, f"day-{number}")
        assert not item["rewrite"]
        assert item["helps"]
    helps = [find_section_in(text, f"day-{number}")["helps"][0]
             for number in range(2, 6)]
    assert len(set(helps)) == 4


def test_the_chart_chapter_uses_the_houses_of_the_activity():
    """Business: the 10th, 7th, 11th and 2nd houses; a wedding: its own."""
    for activity in ("business", "wedding"):
        facts = muhurta.calculate(main_chart(), NOW, occasion(activity))
        item = muhurta.chart_section(facts)
        houses = [row[0] for row in item["table"]["rows"]]
        expected = [f"{muhurta.ordinal(number)}" for number in
                    TOPICS[activity].rules.houses]
        assert houses == expected
        assert not item["rewrite"]


def test_shown_hours_keep_clear_of_the_printed_times():
    """Second fix round, 10 December 2026. On 12 charts in three cities:

    The hours shown for a date keep 10 minutes from Durmuhurtam and
    Varjyam and last 45 minutes; a date without such hours never stands
    before one with them. No card tells a family to "begin at" a time.
    The morning column ends by 12:30 PM, and a closed date of the birth
    star names its hours.
    """
    from book_checks import details_for
    from vama import muhurta as engine
    margin = engine.EDGE_MARGIN * engine.MINUTE
    for number, chart in enumerate(random_charts(12, seed=17)):
        details = details_for(muhurta.REPORT, number)
        facts = muhurta.calculate(chart, NOW, details)
        text = muhurta.build_text(facts)
        choices = facts["search"].choices
        clear = []
        for choice in choices:
            shown = facts["shown"][muhurta.choice_date(choice)]
            clear.append(shown.is_clear and not choice.is_compromise)
            assert shown.window is choice.best
            if not shown.is_clear:
                continue
            assert (shown.end - shown.start).total_seconds() >= 45 * 60
            for _, start, end in muhurta.quiet_spans(
                facts, choice.result.day
            ):
                before = engine.local_time(start - margin, facts["zone"])
                after = engine.local_time(end + margin, facts["zone"])
                assert shown.end <= before or shown.start >= after, (
                    details["place"], shown,
                )
        # Among the dates that keep every rule: first those outside Kharmas,
        # and in each of the two groups the clear ones first.
        good = [(muhurta.in_kharmas(facts, choice.result), not one)
                for one, choice in zip(clear, choices)
                if not choice.is_compromise]
        assert good == sorted(good)
        for item in text["sections"]:
            for line in section_texts(item):
                assert "begin at" not in line, line
        for row in find_section_in(text, "all-dates")["table"]["rows"]:
            if row[3] != "none":
                end = datetime.strptime(row[3].split(" to ")[1], "%I:%M %p")
                assert (end.hour, end.minute) <= (12, 30), row
        star = find_section_in(text, "birth-star")
        if star["table"]:
            for row in star["table"]["rows"]:
                assert " to " in row[1] and len(row[3]) <= 30, row
