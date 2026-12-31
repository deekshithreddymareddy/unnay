"""Government service: the section of the Career Report and the free page
"Will I get a government job?"."""

import random
import re
from collections import Counter
from datetime import datetime, timedelta
from html import unescape

import pytest
from test_free_tools import BIRTH, CHILD, NOW, Site, check_wording
from test_future_spouse import charts

from vama import calculate_chart
from vama.chart_rules import lord_of_house, planets_in_house
from vama.reports import find_report
from vama.reports.career import government_section
from vama.reports.career_service import (
    AT_LEAST, BRANCHES, MEANS, NUMBERS, OLD, SIGNS_IN_ALL, branch_text,
    common_text, ministers, service_facts,
)
from vama.reports.career_service import NOW as MODERN
from vama_web.government_job import government_answer

PAGE = "/government-job"
PERSON = calculate_chart(
    datetime(1995, 6, 1, 14, 30), 17.38405, 78.45636, tz="Asia/Kolkata"
)
# Words that would promise a post.
PROMISES = re.compile(
    r"you will (get|clear|pass|be selected)|guarantee|confirmed|surely|"
    r"100 ?%|remed", re.I,
)


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


# --- The signs ---------------------------------------------------------------

def test_each_share_is_what_random_charts_give():
    """The page prints these numbers, so they are counted again here."""
    dice = random.Random(11)
    signs, numbers = Counter(), Counter()
    count = 3000
    for _ in range(count):
        born = datetime(1950, 1, 1) + timedelta(
            minutes=dice.randrange(58 * 365 * 1440)
        )
        chart = calculate_chart(
            born, dice.uniform(9, 31), dice.uniform(70, 92),
            tz="Asia/Kolkata",
        )
        found = service_facts(chart)["found"]
        signs.update(sign["key"] for sign in found)
        for number in range(1, len(found) + 1):
            numbers[number] += 1
    for key, words in {**OLD, **MODERN}.items():
        assert abs(100 * signs[key] / count - words[1]) < 3.5, key
    for number, share in AT_LEAST.items():
        assert abs(100 * numbers[number] / count - share) < 3.5, number


@pytest.mark.parametrize("chart", charts(40))
def test_the_signs_fit_the_chart(chart):
    facts = service_facts(chart)
    keys = {sign["key"] for sign in facts["found"]}
    tenth = lord_of_house(chart, 10)
    inside = planets_in_house(chart, 10)
    if "Sun" in inside or tenth == "Sun":
        assert "sun_tenth" in keys
    if "Saturn" in inside:
        assert "saturn" in keys
    # Saturn aspects the 3rd, 7th and 10th house from its own place.
    far = (10 - chart.planets["Saturn"].house) % 12 + 1
    assert ("saturn" in keys) == (far in (1, 3, 7, 10))
    first, fifth = lord_of_house(chart, 1), lord_of_house(chart, 5)
    together = chart.planets[first].house == chart.planets[fifth].house
    assert ("friend" in keys) == (
        together and first != fifth
        and chart.planets[first].house in (1, 4, 5, 7, 9, 10)
    )
    degrees = {
        name: spot.point.longitude % 30
        for name, spot in chart.planets.items() if name not in ("Rahu", "Ketu")
    }
    order = sorted(degrees, key=degrees.get, reverse=True)
    assert ministers(chart) == tuple(order[:2])
    texts = [sign["text"] for sign in facts["found"]]
    assert len(set(texts)) == len(texts)
    assert sum(row[2] for row in facts["rows"]) == len(texts)
    assert len(facts["rows"]) == SIGNS_IN_ALL == len(MEANS) == 7


def test_no_result_sounds_better_or_worse_than_it_is():
    assert "9 have none" in common_text(0)
    assert "closes no door" in common_text(0)
    assert "one sign alone says little" in common_text(1)
    assert "common result" in common_text(2)
    assert "33 have three or more" in common_text(3)
    assert "2 have five or more" in common_text(7)


def test_each_planet_has_a_branch():
    for planet, branch in BRANCHES.items():
        text = branch_text([planet])
        assert branch in text and "our own reading" in text
    both = branch_text(["Sun", "Moon"])
    assert BRANCHES["Sun"] in both and BRANCHES["Moon"] in both


@pytest.mark.parametrize("chart", charts(12))
def test_the_section_is_true_and_promises_nothing(chart):
    facts = find_report("career").calculate(chart, NOW)
    item = government_section(facts)
    text = " ".join([*item["paragraphs"], *item["found"], *item["helps"]])
    assert not PROMISES.search(text), text
    for sign in facts["service"]["found"]:
        assert text.count(f"{sign['text']}. ") == 1
    assert len(item["table"]["rows"]) == SIGNS_IN_ALL
    assert NUMBERS[len(facts["service"]["found"])] in item["found"][0]
    job = next(plan for plan in facts["plans"] if plan["id"] == "job")
    assert bool(item["when"]) == (job["best"] is not None)


@pytest.mark.parametrize("year, exams", [(1964, False), (2002, True)])
def test_only_a_buyer_young_enough_reads_about_exams(year, exams):
    """A buyer of 62 was told when to sit an exam for a public post."""
    chart = calculate_chart(
        datetime(year, 8, 2, 4, 40), 17.38405, 78.45636, tz="Asia/Kolkata"
    )
    item = government_section(find_report("career").calculate(chart, NOW))
    text = " ".join([*item["paragraphs"], *item["when"], *item["helps"]])
    assert ("suit an exam and an interview" in text) is exams
    assert ("Most public exams have an upper age limit" in text) is not exams
    assert ("public body" in text) is not exams
    assert not PROMISES.search(text), text


# --- The page ----------------------------------------------------------------

def test_the_answer_leads_to_the_career_report(site):
    page = unescape(site.client.post(PAGE, data=BIRTH).text)
    check_wording(page)
    assert not PROMISES.search(page)
    answer = government_answer(PERSON, NOW)
    facts = find_report("career").calculate(PERSON, NOW)
    # One sign is explained, and the others are only in the report.
    first, *others = facts["service"]["found"]
    assert first["text"] in page and answer["common"] in page
    for sign in others:
        assert sign["text"] not in page
    # The months are only in the report.
    for line in government_section(facts)["when"]:
        assert line.split(": ")[1].rstrip(".") not in page
    assert 'name="report" value="career"' in page
    assert 'name="answer" value="government_job_answer"' in page
    assert site.chart_count() == 0


def test_the_form_promises_nobody_a_post(site):
    page = unescape(site.client.get(PAGE).text)
    check_wording(page)
    assert not PROMISES.search(page)
    assert "nobody can promise you a selection" in page
    for words in (*OLD.values(), *MODERN.values()):
        assert words[0] in page


def test_children_and_bad_dates_get_the_form_again(site):
    for changes in (CHILD, {"day": "31", "month": "2"}):
        answer = site.client.post(PAGE, data=BIRTH | changes)
        assert answer.status_code == 400
        assert 'role="alert"' in answer.text
