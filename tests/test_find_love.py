"""The free pages "When will I find love?" and "Will my parents agree to my
love marriage?". Both use the Love or Arranged Marriage Report."""

import re
from datetime import datetime, timezone
from html import unescape

import pytest
from test_free_tools import BIRTH, CHILD, NOW, Site, check_wording
from test_job_timing import MONTH_NAMES, PERSON, people

from vama.reports import find_report
from vama.reports.love import bridge_facts, talk_months, top_settings
from vama.reports.timing_words import NEXT_MONTHS, best_months_of_year
from vama.reports.topics.love import SETTINGS
from vama_web.find_love import (
    STRONGEST_IN_ONE_YEAR, leader, love_answer, nearest,
)
from vama_web.job_timing import half_year
from vama_web.parents_agree import (
    ANSWERS, COMMON, SIGNS, parents_answer,
)

LOVE = "/when-will-i-find-love"
PARENTS = "/will-my-parents-agree"
PROMISES = re.compile(
    r"you will (find|meet|marry|get)|they will agree|guarantee|surely|"
    r"100 ?%|remed|\bnever\b|\bpuja|gemstone|unlucky|soulmate", re.I,
)
TIMES = [
    NOW, datetime(2027, 6, 30, 19, 0, tzinfo=timezone.utc),
    datetime(2028, 2, 29, 6, 0, tzinfo=timezone.utc),
]


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


def facts_of(chart, now):
    """Gives the facts of the report."""
    return find_report("love").calculate(chart, now)


# --- The shares --------------------------------------------------------------

def test_the_shares_of_the_four_signs_are_what_random_charts_give():
    """The page prints these numbers, so they are counted again here."""
    count = 1500
    found = [0] * len(SIGNS)
    exactly = [0] * len(COMMON)
    for chart in people(count, 7, NOW):
        bridges = bridge_facts(chart)["to_family"]
        rows = [bool(bridge["reason"]) for bridge in bridges]
        exactly[sum(rows)] += 1
        for place, has in enumerate(rows):
            found[place] += has
    for number, (_name, share) in zip(found, SIGNS):
        assert abs(100 * number / count - share) < 4
    for number, share in zip(exactly, COMMON):
        assert abs(100 * number / count - share) < 4
    assert sum(COMMON) == 100


def test_the_share_of_a_strongest_time_within_a_year():
    count = 400
    soon = 0
    for chart in people(count, 8, NOW):
        soon += facts_of(chart, NOW)["paths"]["own_best"].first < NEXT_MONTHS
    assert abs(100 * soon / count - STRONGEST_IN_ONE_YEAR) < 7


# --- The answers agree with the report ---------------------------------------

@pytest.mark.parametrize("now", TIMES)
def test_the_time_for_love_is_the_one_of_the_report(now):
    for chart in people(40, now.month + 30, now):
        paths = facts_of(chart, now)["paths"]
        answer = love_answer(chart, now)
        for line, words in (
            ("own_best", "strongest"), ("family_best", "family_strongest"),
        ):
            best = paths[line]
            if best.first == 0:
                assert answer[words] == "from next month"
            else:
                assert answer[words] == f"from the {half_year(best.start)}"
        near = best_months_of_year(paths["own"][:NEXT_MONTHS])
        assert answer["near"]["count"] == len(near)
        assert answer["far"] == (paths["own_best"].first >= NEXT_MONTHS)
        halves = [f"the {half_year(item.month)}" for item in near]
        named = [half for half in dict.fromkeys(halves)
                 if half in answer["near"]["best"]]
        assert bool(near) == bool(named)
        for half in dict.fromkeys(halves):
            is_most = halves.count(half) == max(map(halves.count, halves))
            assert (half in named) == is_most
        titles = [place["title"].lower() for place in answer["places"]]
        assert titles == [
            title.lower() for title in top_settings(facts_of(chart, now))
        ]


@pytest.mark.parametrize("now", TIMES)
def test_the_four_signs_are_the_bridges_of_the_report(now):
    for chart in people(40, now.month + 40, now):
        facts = facts_of(chart, now)
        answer = parents_answer(chart, now)
        reasons = [row["reason"] for row in facts["bridges"]["to_family"]]
        count = sum(bool(reason) for reason in reasons)
        assert (answer["big"], answer["text"]) == ANSWERS[count]
        assert answer["common"] == COMMON[count]
        assert bool(answer["first"]) == bool(count)
        found = talk_months(facts)
        told = [line for line in answer["lines"] if "talk at home" in line]
        if found:
            assert told[0].startswith(f"{len(found)} of your next twelve")
        else:
            assert not told


def test_who_leads_counts_all_twelve_months():
    class Item:
        """A month with a score."""

        def __init__(self, score):
            self.score = score

    def text(own, family):
        """Gives the sentence for two lines of months."""
        return leader({
            "own": [Item(score) for score in own],
            "family": [Item(score) for score in family],
        })

    assert text([5] * 12, [2] * 12).startswith("In all of the next twelve")
    assert "close to each other" in text([5] * 12, [5] * 12)
    assert text([5] * 9 + [1] * 3, [3] * 12) == (
        "Of the next twelve months, your own search leads in 9 and "
        "introductions lead in 3."
    )


def test_even_months_are_called_alike():
    line = facts_of(PERSON, NOW)["paths"]["own"]
    even = nearest([line[0]] * NEXT_MONTHS)
    assert even["count"] == 0 and "alike" in even["text"]
    assert even["best"] == ""


def test_a_time_years_away_does_not_open_the_answer(site):
    """Seven of ten people read "Strongest time: from the first half of 2031"
    as their first line, and the good months of this year only below it."""
    from flask import render_template

    seen = set()
    for chart in people(40, 23, NOW):
        answer = love_answer(chart, NOW)
        with site.client.application.test_request_context(LOVE):
            page = unescape(render_template(
                "find_love_answer.html", answer=answer,
                first=dict.fromkeys(("name", *BIRTH), "1"),
                report=find_report("love"),
            ))
        first = re.search(r'class="dates">(.*?)</p>', page).group(1)
        far = answer["far"] and bool(answer["near"]["best"])
        seen.add(far)
        if far:
            assert "Your best time in the coming year" in page
            assert first.lower() == answer["near"]["best"]
            assert first.startswith("The ")
            assert ("The strongest time of the next five years runs "
                    f"{answer['strongest']}.") in page
        else:
            assert first == f"Strongest time: {answer['strongest']}"
            assert "next five years" not in page
    assert seen == {True, False}


# --- The pages ---------------------------------------------------------------

@pytest.mark.parametrize("path, endpoint", [
    (LOVE, "find_love_answer"), (PARENTS, "parents_agree_answer"),
])
def test_the_answer_leads_to_the_love_report(site, path, endpoint):
    page = unescape(site.client.post(path, data=BIRTH).text)
    check_wording(page)
    article = re.search(r"<article.*?</article>", page, re.S).group()
    assert not PROMISES.search(article)
    # The months are only in the report.
    for month in MONTH_NAMES:
        assert not re.search(rf"\b{month} 20\d\d", article), month
    assert 'name="report" value="love"' in page
    assert f'name="answer" value="{endpoint}"' in page
    assert site.chart_count() == 0


@pytest.mark.parametrize("path", [LOVE, PARENTS])
def test_the_form_promises_nothing(site, path):
    page = unescape(site.client.get(path).text)
    check_wording(page)
    assert not PROMISES.search(page)
    assert "modern" in page


def test_the_page_never_answers_for_the_parents(site):
    form = unescape(site.client.get(PARENTS).text)
    assert "It cannot say yes or no for your parents." in form
    for _name, share in SIGNS:
        assert f"{share} of 100" in form
    answer = unescape(site.client.post(PARENTS, data=BIRTH).text)
    assert "no chart knows it" in answer
    assert "free consent of both adults" in answer
    # Help for people who are not safe: the emergency number of India and
    # the helpline for women.
    assert "call 112" in answer and "181" in answer


@pytest.mark.parametrize("path, template, make", [
    (LOVE, "find_love_answer.html", love_answer),
    (PARENTS, "parents_agree_answer.html", parents_answer),
])
def test_many_answers_read_well(site, path, template, make):
    """Every kind of answer, as the page shows it."""
    from flask import render_template

    kinds = set()
    for chart in people(80, 19, NOW):
        answer = make(chart, NOW)
        kinds.add(answer.get("big") or answer["strongest"])
        with site.client.application.test_request_context(path):
            page = unescape(render_template(
                template, answer=answer, consent="",
                first=dict.fromkeys(("name", *BIRTH), "1"),
                report=find_report("love"),
            ))
        # Tags inside a sentence go without a space, all others with one.
        text = re.sub(r"</?(strong|span|small|a)\b[^>]*>", "", page)
        text = re.sub(r"<[^>]+>", " ", text)
        assert not PROMISES.search(text)
        assert "None" not in text and ".." not in text
        assert "  ." not in text and " ," not in text
        assert not re.search(r"\b1 (months|have)\b", text)
    assert len(kinds) >= 4


def test_the_form_opens_in_steps_and_comes_back_complete(site):
    """steps.js shows the date first. A form with a mistake comes back without
    it, so that every marked field can be seen."""
    page = site.client.get(LOVE).text
    assert 'alone stepwise"' in page and "steps.js" in page
    for name in ("day", "month", "year", "hour", "minute", "ampm",
                 "place_text"):  # all there for a browser without scripts
        assert f'name="{name}"' in page
    assert "Example of an answer" in page
    assert re.search("the (first|second) half of 20[0-9]{2}</strong>", page)
    page = site.client.post(LOVE, data={**BIRTH, "minute": ""}).text
    assert "Please fix the marked details" in page
    assert "stepwise" not in page and "steps.js" not in page


@pytest.mark.parametrize("path", [LOVE, PARENTS])
def test_children_and_bad_dates_get_the_form_again(site, path):
    for changes in (
        CHILD, {"day": "31", "month": "2"}, {"year": "1920"},
    ):
        answer = site.client.post(path, data=BIRTH | changes)
        assert answer.status_code == 400
        assert 'role="alert"' in answer.text


@pytest.mark.parametrize("day, shown", [
    ((2027, 1, 31), False), ((2027, 2, 1), True), ((2027, 2, 14), True),
    ((2027, 2, 15), False),
])
def test_the_first_page_speaks_of_love_before_valentines_day(
    database, day, shown
):
    noon = datetime(*day, 6, 30, tzinfo=timezone.utc)
    page = unescape(Site(database, NOW=lambda: noon).client.get("/").text)
    check_wording(page)
    assert ("For Valentine’s week</h2>" in page) == shown
    block = re.search(r'aria-labelledby="love-season-title".*?</section>',
                      page, re.S)
    assert bool(block) == shown
    if shown:
        for path in (LOVE, PARENTS, "/love-compatibility", "/gift"):
            assert f'href="{path}"' in block.group()


def test_every_place_to_meet_has_words():
    assert sorted(SETTINGS) == list(range(1, 13))
