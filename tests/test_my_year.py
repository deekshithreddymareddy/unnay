"""The free page "My year by date of birth"."""

import re
from datetime import datetime, timezone
from html import unescape

import pytest
from test_free_tools import BIRTH, CHILD, NOW, Site, check_wording
from test_job_timing import MONTH_NAMES, PERSON, people

from vama.reports import find_report
from vama.reports.year import SIDES, side_facts, side_timings
from vama.spouse_timing import Month
from vama.topic_timing import local_month
from vama_web.my_year import (
    NONE_AT_ALL, NONE_FOR_A_SIDE, QUIET_WORDS, USUAL_MONTHS, halves_text,
    headline, without_repeats, year_answer,
)

PAGE = "/horoscope-by-date-of-birth"
PROMISES = re.compile(
    r"you will (get|find|be|earn|marry)|guarantee|surely|100 ?%|remed|"
    r"\bfail|\bpuja|gemstone|unlucky|\blucky", re.I,
)


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


def stronger_counts(chart, now) -> list[int]:
    """Gives the number of stronger months for love, work and money."""
    first = local_month(chart, now) + 1
    counts = []
    for timing in side_timings(chart, now).values():
        rows = side_facts(chart, timing, first)["months"]
        counts.append(sum(row["band"] == "stronger" for row in rows))
    return counts


def test_the_shares_are_what_random_charts_give():
    """The page prints these numbers, so they are counted again here."""
    counts = [stronger_counts(chart, NOW) for chart in people(400, 6, NOW)]
    sides = [count for row in counts for count in row]
    assert abs(sum(sides) / len(sides) - USUAL_MONTHS) < 0.6
    none = sum(count == 0 for count in sides)
    assert abs(100 * none / len(sides) - NONE_FOR_A_SIDE) < 6
    at_all = sum(max(row) == 0 for row in counts)
    assert abs(100 * at_all / len(counts) - NONE_AT_ALL) < 5


def test_the_halves_of_the_stronger_months():
    first = Month(2027, 1)
    assert halves_text([first + 2]) == "It lies in the first half of 2027."
    assert halves_text([first, first + 1]) == (
        "Both lie in the first half of 2027."
    )
    assert halves_text([first + place for place in (6, 7, 11)]) == (
        "All lie in the second half of 2027."
    )
    assert halves_text([first + place for place in (1, 6, 7)]) == (
        "You find 1 in the first half of 2027 and 2 in the second half of "
        "2027."
    )
    assert halves_text([first + place for place in (5, 6, 12)]).count(
        "half of"
    ) == 3


def test_no_sentence_about_the_halves_stands_three_times():
    """Three sides with their one stronger month in the same half-year."""
    one = "It lies in the first half of 2028."
    two = "You find 1 in the first half of 2027 and 2 in the second half."
    for text, short in ((one, "The same half-year as for love."),
                        (two, "Spread over the year as for love.")):
        sides = without_repeats([
            {"short": name, "stronger": 1, "text": text}
            for name in ("love", "work", "money")
        ])
        assert [side["text"] for side in sides] == [text, short, short]
        check_wording(short)
    quiet = [{"short": name, "stronger": 0, "text": QUIET_WORDS[name]}
             for name in QUIET_WORDS]
    assert without_repeats(quiet) == quiet
    mixed = without_repeats([
        {"short": "love", "stronger": 0, "text": QUIET_WORDS["love"]},
        {"short": "work", "stronger": 2, "text": one},
        {"short": "money", "stronger": 2, "text": one},
    ])
    assert mixed[2]["text"] == "The same half-year as for work."


def test_the_headline_names_the_side_with_the_most_stronger_months():
    def text(*counts):
        """Gives the headline for the stronger months of the three sides."""
        return headline([
            {"short": name, "stronger": count}
            for name, count in zip(SIDES, counts)
        ])

    assert text(0, 0, 0)[0] == "A year to prepare"
    assert text(4, 4, 4)[0] == "An even year"
    assert text(1, 5, 2) == (
        "Work leads your year",
        "Work has 5 stronger months in the next twelve, more than the other "
        "two sides of your life.",
    )
    assert text(3, 0, 3)[0] == "Love and money lead your year"
    assert text(0, 2, 0)[0] == "A calm year, with work in front"
    assert text(1, 0, 1)[0] == "A calm year, with love and money in front"
    assert "each have 1 stronger month in" in text(1, 0, 1)[1]


@pytest.mark.parametrize("now", [
    NOW, datetime(2027, 6, 30, 19, 0, tzinfo=timezone.utc),
    datetime(2028, 2, 29, 6, 0, tzinfo=timezone.utc),
])
def test_the_answer_agrees_with_the_report(now):
    report = find_report("year")
    for chart in people(15, now.month + 40, now):
        answer = year_answer(chart, now)
        facts = report.calculate(chart, now)
        text = report.build_text(facts)
        assert answer["dates"] == text["highlight"]["big"]
        book = str(text["sections"])
        for side in answer["sides"]:
            short = side["short"].capitalize()
            assert f"{short} has {side['stronger'] or 'no'} stronger" in book
        assert [side["stronger"] for side in answer["sides"]] == (
            stronger_counts(chart, now)
        )
        assert answer["saturn"] in book
        assert answer["moves"]
        for move in answer["moves"]:
            assert f"{move['date']}: {move['words']}" in book
            assert "antardasha" not in move["words"]


# --- The page ----------------------------------------------------------------

def test_the_answer_leads_to_the_year_ahead_report(site):
    page = unescape(site.client.post(PAGE, data=BIRTH).text)
    check_wording(page)
    assert not PROMISES.search(page)
    answer = year_answer(PERSON, NOW)
    assert answer["big"] in page and answer["why"] in page
    article = re.search(r"<article.*?</article>", page, re.S).group()
    for side in answer["sides"]:
        assert side["text"] in article
    assert article.count("<i") == 36
    assert article.count('<i class="on">') == sum(
        side["stronger"] for side in answer["sides"]
    )
    # Only the span of the year names months; the stronger ones do not.
    lists = article.split("<h2>Love, work and money</h2>")[1].split("<h2>")[0]
    for month in MONTH_NAMES:
        assert month not in lists
    assert 'name="report" value="year"' in page
    assert 'name="answer" value="my_year_answer"' in page
    assert site.chart_count() == 0


def test_the_form_page_names_the_year_people_look_for(site):
    page = unescape(site.client.get(PAGE).text)
    check_wording(page)
    assert not PROMISES.search(page)
    year = re.search(r"<h1>(\d{4}) horoscope by date of birth</h1>", page)
    assert int(year.group(1)) in (NOW.year, NOW.year + 1)
    assert f"About {USUAL_MONTHS} of 12" in page
    for share in (NONE_FOR_A_SIDE, NONE_AT_ALL):
        assert f"{share} of 100" in page


def test_many_answers_read_well(site):
    """Every kind of answer, as the page shows it."""
    from flask import render_template

    kinds = set()
    for chart in people(60, 28, NOW):
        answer = year_answer(chart, NOW)
        kinds.add(answer["big"])
        with site.client.application.test_request_context(PAGE):
            page = unescape(render_template(
                "my_year_answer.html", answer=answer, usual=USUAL_MONTHS,
                first=dict.fromkeys(("name", *BIRTH), "1"),
                report=find_report("year"),
            ))
        text = re.sub(r"<[^>]+>", " ", page)
        assert not PROMISES.search(text)
        assert "None" not in text and ".." not in text
        assert " ." not in re.sub(r"\s+\.", ".", text)
    assert len(kinds) >= 5


def test_ages_outside_the_report_get_the_form_again(site):
    old = {"year": str(NOW.year - 95)}
    for changes in (CHILD, old, {"day": "31", "month": "2"}):
        answer = site.client.post(PAGE, data=BIRTH | changes)
        assert answer.status_code == 400
        assert 'role="alert"' in answer.text
