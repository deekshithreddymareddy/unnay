"""The page that explains a Guna Milan score: /guna-milan/meaning."""

import re
from html import unescape

import pytest
from test_free_tools import Site, check_wording

from vama.matching import (
    AVERAGE_POINTS, MOST_POINTS, USUAL_MARK, bhakoot_rule, match_moons,
    nadi_rule, place_of_pada,
)
from vama_web.guna_meaning import (
    ROW_STARTS, STEP, all_pairs, general_facts, in_hundred, read_score,
    score_facts, table_rows,
)

PAGE = "/guna-milan/meaning"
ALL_SCORES = [number / 2 for number in range(2 * MOST_POINTS + 1)]


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


def places():
    """Gives the 108 Moons, star by star and pada by pada."""
    return [place_of_pada(number // 4, number % 4 + 1)
            for number in range(108)]


# --- The numbers -------------------------------------------------------------

def test_every_pair_is_counted_once_like_everywhere_else():
    pairs = all_pairs()
    assert len(pairs) == 108 * 108
    number = 0
    for bride in places():
        for groom in places():
            pair = pairs[number]
            match = match_moons(bride, groom)
            assert pair.total == match.total
            assert pair.nadi_zero == (match.find("nadi").points == 0)
            assert pair.bhakoot_zero == (match.find("bhakoot").points == 0)
            assert ("nadi" in pair.set_aside) == (
                pair.nadi_zero and nadi_rule(bride, groom) is not None)
            assert ("bhakoot" in pair.set_aside) == (
                pair.bhakoot_zero and bhakoot_rule(bride, groom) is not None)
            number += 1
    average = sum(pair.total for pair in pairs) / len(pairs)
    assert round(average, 1) == AVERAGE_POINTS


def test_the_numbers_of_the_page():
    """Counted once by hand, so that a change of a table is noticed."""
    facts = general_facts()
    assert facts["reach_mark"] == "70 in 100"
    assert facts["highest"] == "35"
    assert facts["pair_count"] == "11,664"
    assert facts["nadi_set_aside"] == "12 in 100"
    assert facts["bhakoot_set_aside"] == "40 in 100"
    assert facts["other_gana"] == "44 in 100"
    assert facts["turned"] == "74 in 100"


def test_another_gana_table_changes_the_total_by_one_or_two():
    changes = {abs(pair.total - pair.other_total) for pair in all_pairs()}
    assert changes == {0, 1, 2}


def test_the_rows_hold_every_score_once():
    rows = table_rows()
    assert [row["start"] for row in rows] == list(ROW_STARTS)
    for before, after in zip(rows, rows[1:]):
        assert before["end"] + STEP == after["start"]
    assert USUAL_MARK in ROW_STARTS
    counts = [
        sum(row["start"] <= pair.total <= row["end"] for pair in all_pairs())
        for row in rows
    ]
    assert sum(counts) == 108 * 108
    # From the last row on, neither of the two big kootas can be 0.
    assert rows[-1]["nadi"] == rows[-1]["bhakoot"] == "0%"
    assert [row["share"] for row in rows] == ["30%", "16%", "23%", "23%", "7%"]


@pytest.mark.parametrize("part, whole, text", [
    (0, 9, "none"), (9, 9, "all"), (1, 1000, "fewer than 1 in 100"),
    (999, 1000, "more than 99 in 100"), (1, 3, "33 in 100"),
])
def test_a_share_in_words(part, whole, text):
    assert in_hundred(part, whole) == text


def test_every_score_has_an_answer_in_whole_sentences():
    for score in ALL_SCORES:
        facts = score_facts(score)
        for name in ("place", "common", "reading", "hidden"):
            assert re.fullmatch(r"[A-Z0-9].*\.", facts[name]), facts[name]
        check_wording(" ".join(facts.values()))


@pytest.mark.parametrize("score, common, hidden", [
    (18, "70 in 100", "58 in 100 have 0 for Nadi"),
    (25, "30 in 100", "33 in 100 have 0 for Bhakoot"),
    (28, "12 in 100", "none have 0 for Bhakoot"),
    (30, "4 in 100", "No star pair with this score has 0"),
    (3, "Every pair", "all have 0 for Nadi and all have 0 for Bhakoot"),
    (36, "No pair", "no two Moons have exactly this total"),
])
def test_what_a_score_means(score, common, hidden):
    facts = score_facts(score)
    assert facts["common"].startswith(common)
    assert hidden in facts["hidden"]


# --- What visitors type ------------------------------------------------------

@pytest.mark.parametrize("text, score", [
    ("22", 22), (" 22.5 ", 22.5), ("22,5", 22.5), ("22/36", 22),
    ("22.5 / 36", 22.5), ("22 out of 36", 22), ("22 OF 36", 22),
    ("0", 0), ("36", 36), ("9.50", 9.5),
    ("\u0968\u0968", 22),  # the digits of a Hindi keyboard
])
def test_scores_are_read_as_people_write_them(text, score):
    assert read_score(text) == score


@pytest.mark.parametrize("text", [
    "", "36.5", "37", "-3", "22.3", "abc", "22/40", "1e1", "nan",
    "<b>22</b>", "22 " * 50,
])
def test_other_texts_are_not_a_score(text):
    assert read_score(text) is None


# --- The page ----------------------------------------------------------------

def test_the_page_asks_for_the_number_only(site):
    answer = site.client.get(PAGE)
    assert answer.status_code == 200
    form = answer.text.split("<form")[1].split("</form>")[0]
    assert re.findall(r'name="([^"]+)"', form) == ["score"]
    assert "csrf_token" not in answer.text
    assert answer.headers["Cache-Control"] == "public, max-age=300"
    assert site.chart_count() == 0


def test_a_score_marks_its_row_and_can_be_passed_on(database):
    site = Site(database, SITE_URL="https://vama.example/")
    page = site.client.get(f"{PAGE}?score=22,5").text
    assert "What does 22.5 of 36 gunas mean?" in page
    current = re.findall(r'<tr class="current">.*?</tr>', page, re.S)
    assert len(current) == 1
    assert "21 to 24.5" in current[0]
    assert "vama.example%2Fguna-milan%2Fmeaning%3Fscore%3D22.5" in page
    # One address for search engines, whatever the score.
    assert f'<link rel="canonical" href="https://vama.example{PAGE}">' in page
    sitemap = site.client.get("/sitemap.xml").text
    assert f"<loc>https://vama.example{PAGE}</loc>" in sitemap


@pytest.mark.parametrize("text", ["", "40", "<script>"])
def test_a_wrong_score_is_asked_for_again(site, text):
    answer = site.client.get(PAGE, query_string={"score": text})
    assert answer.status_code == 400
    assert 'role="alert"' in answer.text
    assert 'aria-describedby="score-error"' in answer.text
    assert "noindex" in answer.text
    assert "<script>" not in answer.text.split("<main")[1]


@pytest.mark.parametrize("score", [None, 0, 12, 18, 28, 32.5, 36])
def test_wording_and_links_of_the_page(site, score):
    query = {} if score is None else {"score": score}
    page = site.client.get(PAGE, query_string=query).text
    check_wording(page)
    for link in ('href="/guna-milan"', 'href="/star-match"',
                 'href="/mangal-dosha"', 'href="/sample-report/milan"'):
        assert link in page
    assert "a custom" in unescape(page)


def test_the_score_pages_lead_here_with_their_total(site):
    pages = [
        site.score().text,
        site.client.get("/star-match?groom=rohini-2&bride=hasta-1").text,
    ]
    for page in pages:
        total = re.search(r'class="result">([\d.]+) of 36', page)[1]
        assert f'href="{PAGE}?score={total}"' in page
        assert site.client.get(f"{PAGE}?score={total}").status_code == 200
    assert f'href="{PAGE}"' in site.client.get("/guna-milan").text
