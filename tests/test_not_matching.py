"""The free page on the four reasons for "kundli not matching"
(vama_web/not_matching.py). Points and exceptions themselves are tested in
tests/test_matching.py and tests/test_questions.py."""

import random
from datetime import datetime, timedelta
from html import unescape
from types import SimpleNamespace
from urllib.parse import unquote

import pytest
from test_free_tools import (
    BIRTH, CHILD, PARTNER, Site, chart_of, check_wording, fields_to,
)
from test_next_step import check_line

from vama import calculate_chart
from vama.matching import match_moons, moon_place
from vama_web import not_matching as page_code
from vama_web.guna_meaning import all_pairs
from vama_web.not_matching import (
    ANY_SHARE, MANGAL_SHARE, NOT_HERE, SET_ASIDE, STANDS, Reason,
    four_reasons, headline, mangal_reason, open_lines, other_counts,
    pada_edges, shares,
    span_text,
)
from vama_web.star_ids import moons_by_id

START = "/kundli-not-matching"
SECOND = START + "/second-person"
ANSWER = START + "/answer"


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


def second_step(site, **changes):
    """Sends the first person. Gives the page with the second step."""
    data = BIRTH | {"buyer_is": "bride"} | changes
    return site.client.post(SECOND, data=data)


def answer(site, permission="yes", **changes):
    """Goes through both steps. Gives the page with the answer."""
    data = fields_to(second_step(site).text, ANSWER) | PARTNER | changes
    if permission:
        data["permission"] = permission
    return site.client.post(ANSWER, data=data)


def random_chart(source: random.Random):
    """Gives the chart of a made-up birth in India."""
    born = datetime(
        source.randint(1970, 2008), source.randint(1, 12),
        source.randint(1, 28), source.randint(0, 23), source.randint(0, 59),
    )
    place = source.choice([(28.6, 77.2), (13.1, 80.3), (22.6, 88.4)])
    return calculate_chart(born, *place, tz="Asia/Kolkata")


# --- The four reasons --------------------------------------------------------

def test_each_total_below_18_has_a_zero_for_nadi_or_bhakoot():
    """The page says so in both steps."""
    low = [pair for pair in all_pairs() if pair.total < 18]
    assert low
    assert all(pair.nadi_zero or pair.bhakoot_zero for pair in low)


def test_the_first_three_reasons_agree_with_the_match():
    moons = list(moons_by_id().values())
    source = random.Random(4)
    for _ in range(300):
        groom, bride = source.choice(moons), source.choice(moons)
        match = match_moons(bride, groom)
        low = page_code.total_reason(match)
        assert (low.state == STANDS) == (match.total < 18)
        for check in page_code.CHECKS:
            reason = page_code.koota_reason(check, groom, bride)
            rule = match.rule_for(check.koota)
            if match.find(check.koota).points:
                assert reason.state == NOT_HERE
            elif rule is None:
                assert reason.state == STANDS
            else:
                assert reason.state == SET_ASIDE
                # The rule and its source are only in the report.
                assert rule.source not in reason.text


def mars(level: str, yes_count: int, reason: str = "") -> dict:
    """Gives a made-up result of the Mangal dosha check."""
    rules = [{"applies": False, "reason": "no"}]
    if reason:
        rules.append({"applies": True, "reason": reason})
    return {"level": level, "yes_count": yes_count, "cancellations": rules}


@pytest.mark.parametrize("groom, bride, state, words", [
    (("Not Manglik", 0), ("Not Manglik", 0), NOT_HERE, "neither"),
    (("Present", 2), ("Mild", 1), NOT_HERE, "two such charts go together"),
    (("Present", 2), ("Not Manglik", 0), STANDS,
     "in the groom's chart and not in the bride's"),
    (("Not Manglik", 0), ("Mild", 1), STANDS,
     "from one of the three points only"),
    (("Present", 3), ("Mild, cancelled", 1, "Mars is in Leo, in your 1st "
                                            "house"),
     STANDS, "a common exception takes it out. A family"),
    (("Present but cancelled", 2, "Jupiter is with Mars in Leo"),
     ("Not Manglik", 0), SET_ASIDE, "and a common exception takes it out."),
    (("Mild, cancelled", 1, "a"), ("Mild, cancelled", 1, "b"), NOT_HERE,
     "takes it out of both"),
])
def test_mangal_dosha_in_one_chart_only(
    monkeypatch, groom, bride, state, words,
):
    monkeypatch.setattr(page_code, "answer_manglik", lambda who: mars(*who))
    reason = mangal_reason(groom, bride)
    assert reason.state == state
    assert words in reason.text
    assert "your" not in reason.text


def test_the_headline_counts_what_stands():
    def four(*states):
        """Gives four reasons with these states."""
        names = ("A total below 18", "Nadi dosha", "Bhakoot dosha", "Mangal")
        return [Reason(name, state, "") for name, state
                in zip(names, states, strict=True)]

    result, text = headline(four(STANDS, SET_ASIDE, NOT_HERE, STANDS))
    assert result == "2 of 4 reasons stand"
    assert text == ("What stands: a total below 18 and Mangal. What a rule "
                    "sets aside: Nadi dosha.")
    assert headline(four(*[NOT_HERE] * 3, STANDS))[0] == \
        "1 of 4 reasons stands"
    assert headline(four(NOT_HERE, SET_ASIDE, NOT_HERE, NOT_HERE))[0] == \
        "The only reason is set aside"
    assert headline(four(NOT_HERE, SET_ASIDE, SET_ASIDE, NOT_HERE))[0] == \
        "All reasons are set aside"
    assert headline(four(*[NOT_HERE] * 4))[0] == "None of the four reasons"


# --- The other counts --------------------------------------------------------

def test_the_moon_changes_its_pada_where_the_page_says_so():
    source = random.Random(8)
    for _ in range(25):
        chart = random_chart(source)
        here = moon_place(chart)
        for edge in pada_edges(chart):
            assert 0 <= edge.minutes < 8 * 60
            sign = -1 if edge.before else 1
            for minutes, moon in (
                (edge.minutes, here), (edge.minutes + 1, edge.moon),
            ):
                born = chart.local_time.replace(tzinfo=None) + \
                    timedelta(minutes=sign * minutes)
                other = calculate_chart(
                    born, chart.latitude, chart.longitude, tz="Asia/Kolkata"
                )
                assert moon_place(other) == moon


def test_the_table_names_the_total_across_a_near_change(monkeypatch):
    bride, groom = chart_of(BIRTH), chart_of(PARTNER)
    counts = other_counts(bride, groom, "bride")
    match = match_moons(moon_place(bride), moon_place(groom))
    assert counts["rows"][0][1] == f"{match.total:g} of 36"
    swapped = match_moons(moon_place(groom), moon_place(bride))
    assert counts["rows"][2][1] == f"{swapped.total:g} of 36"
    other = moons_by_id()["rohini-2"]
    edge = SimpleNamespace(
        minutes=3, moment=datetime(1994, 8, 14, 9, 37), before=True,
        moon=other,
    )
    monkeypatch.setattr(page_code, "pada_edges", lambda chart: [edge])
    counts = other_counts(bride, groom, "bride")
    total = match_moons(other, moon_place(groom)).total
    assert counts["rows"][3] == (
        "The first person born before 9:37 AM", f"{total:g} of 36"
    )
    assert "the exact time matters" in counts["time_line"]


def test_the_words_for_a_span():
    assert span_text(1) == "1 minute"
    assert span_text(47) == "47 minutes"
    assert span_text(60) == "1 hour"
    assert span_text(130) == "2 hours and 10 minutes"


# --- The shares on the first step --------------------------------------------

def test_the_shares_are_counted_right():
    assert shares() == {
        "low": "30 in 100", "nadi": "33 in 100", "bhakoot": "50 in 100",
    }
    source = random.Random(12)
    charts = [random_chart(source) for _ in range(400)]
    mangal = found = 0
    pairs = 3000
    for _ in range(pairs):
        states = [reason.state for reason
                  in four_reasons(*source.sample(charts, 2))]
        mangal += states[3] == STANDS
        found += set(states) != {NOT_HERE}
    assert abs(100 * mangal / pairs - MANGAL_SHARE) < 4
    assert abs(100 * found / pairs - ANY_SHARE) < 4


# --- The pages ---------------------------------------------------------------

def test_the_first_step_names_the_four_reasons(site):
    page = site.client.get(START)
    text = unescape(page.text)
    assert page.status_code == 200
    for words in ("Kundli not matching?", "87 in 100 pairs have at least",
                  "Can we marry if the kundli does not match?",
                  "section 5 of the Hindu Marriage Act", "49 in 100",
                  "Step 1 of 2: the first person"):
        assert words in text
    for path in ("/nadi-dosha", "/bhakoot-dosha", "/mangal-dosha",
                 "/will-my-parents-agree", "/sample-report/milan"):
        assert f'href="{path}"' in page.text
    check_wording(page.text)


def test_the_answer_shows_the_reasons_and_the_other_counts(site):
    page = answer(site)
    text = unescape(page.text)
    assert page.status_code == 200
    bride, groom = chart_of(BIRTH), chart_of(PARTNER)
    reasons = four_reasons(groom, bride)
    assert headline(reasons)[0] in text
    for reason in reasons:
        assert reason.text in text
    for name, total in other_counts(bride, groom, "bride")["rows"]:
        assert name in text
        assert total in text
    assert "Marriage needs the free consent of both adults." in text
    for line in open_lines(reasons):
        assert line in text
    aside = any(reason.state == SET_ASIDE for reason in reasons)
    assert ("so that your priest can look it up" in text) == aside
    check_wording(page.text)
    check_line(page.text, "milan")


def test_the_message_holds_no_birth_detail(site):
    page = unquote(unescape(answer(site).text))
    message = page.split("https://wa.me/?text=")[1].split('"')[0:3]
    message = " ".join(message)
    assert "kundli not matching" in message
    for detail in ("Lucknow", "Pune", BIRTH["year"], PARTNER["year"]):
        assert detail not in message


def test_a_side_and_the_permission_are_needed(site):
    page = site.client.post(SECOND, data=BIRTH)
    assert page.status_code == 400
    assert "Choose one of the two." in page.text
    page = answer(site, permission="")
    assert page.status_code == 400
    assert "if the person agrees" in page.text


def test_nobody_under_18(site):
    assert site.client.post(
        SECOND, data=BIRTH | CHILD | {"buyer_is": "groom"}
    ).status_code == 400
    page = answer(site, **CHILD)
    assert page.status_code == 400
    assert "18 or older for this check" in page.text


def test_nothing_is_saved(site):
    answer(site)
    assert site.chart_count() == 0


def test_the_pages_about_one_reason_lead_here(site):
    for path in ("/guna-milan/meaning", "/nadi-dosha", "/bhakoot-dosha",
                 "/will-my-parents-agree",
                 "/nadi-dosha?groom=krittika-1&bride=krittika-2",
                 "/star-match?groom=rohini-1&bride=hasta-1"):
        assert f'href="{START}"' in site.client.get(path).text, path
