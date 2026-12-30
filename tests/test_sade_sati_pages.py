"""The free Sade Sati pages for the twelve Moon signs."""

import re
from datetime import UTC, datetime, timedelta
from html import unescape

import pytest
from test_free_tools import Site, check_wording
from test_sade_sati import chart_with_moon_in

from vama.constants import RASHIS, SIGNS
from vama.sade_sati import (
    answer_sade_sati, find_cycles, group_stays, saturn_stays, signs_around,
)
from vama_web.rashifal import RASHI_IDS
from vama_web.sade_sati_pages import (
    REACH, dhaiya_rows, move_rows, phase_rows, state_now,
)

NOW = datetime(2026, 12, 24, 6, tzinfo=UTC)
IN_2027 = {
    # Moment: the signs with Sade Sati, and with Dhaiya. The same as in the
    # table of panchangbodh.com/sade-sati-2027, read on 24 December 2026.
    datetime(2027, 3, 1, tzinfo=UTC):
        ({"Kumbha", "Meena", "Mesha"}, {"Dhanu", "Simha"}),
    datetime(2027, 8, 1, tzinfo=UTC):
        ({"Meena", "Mesha", "Vrishabha"}, {"Makara", "Kanya"}),
    datetime(2027, 12, 1, tzinfo=UTC):
        ({"Kumbha", "Meena", "Mesha"}, {"Dhanu", "Simha"}),
    datetime(2028, 4, 1, tzinfo=UTC):
        ({"Meena", "Mesha", "Vrishabha"}, {"Makara", "Kanya"}),
}


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database, NOW=lambda: NOW)


def stays_at(now):
    """Takes a time. Gives Saturn's stays as the pages use them."""
    return saturn_stays(now - REACH, now + REACH)


# --- The dates ---------------------------------------------------------------

@pytest.mark.parametrize("now", IN_2027)
def test_the_signs_of_2027_agree_with_a_published_table(now):
    first = move_rows(stays_at(now), now)[0]
    assert first["now"]
    assert set(first["sade_sati"]) == IN_2027[now][0]
    assert set(first["dhaiya"]) == IN_2027[now][1]


def test_the_next_moves_of_saturn():
    moves = move_rows(stays_at(NOW), NOW)
    assert [move["dates"] for move in moves] == [
        "29 Mar 2025 to 3 Jun 2027", "3 Jun 2027 to 20 Oct 2027",
        "20 Oct 2027 to 23 Feb 2028", "23 Feb 2028 to 8 Aug 2029",
    ]


@pytest.mark.parametrize("sign", range(12))
def test_the_page_and_the_kundli_give_the_same_dates(sign):
    """The kundli page counts from a birth chart, this page from the sign."""
    chart = chart_with_moon_in(SIGNS[sign], 1990, 1)
    theirs = answer_sade_sati(chart, NOW)["cycles"]
    cycles = group_stays(stays_at(NOW), signs_around(sign))
    view = state_now(sign, cycles, NOW)
    assert view["cycle"] in find_cycles(chart)
    ours = [stay["dates"].split(" to ")
            for row in phase_rows(sign, view["cycle"], NOW)
            for stay in row["stays"]]
    for cycle in theirs:
        found = [[stay["start"], stay["end"]]
                 for phase in cycle["phases"] for stay in phase["stays"]]
        if found == ours:
            break
    else:
        pytest.fail("The kundli page has no cycle with these dates")


def test_every_day_of_thirty_years_has_an_answer():
    """Also in the short breaks, and always with a cycle before it."""
    breaks = 0
    for step in range(0, 30 * 365, 97):
        now = NOW + timedelta(days=step)
        stays = stays_at(now)
        running = set()
        for sign in range(12):
            view = state_now(sign, group_stays(stays, signs_around(sign)), now)
            assert view["before"].end <= now < view["cycle"].end
            assert view["before"].end < view["cycle"].start
            assert view["after"][0].start > view["cycle"].end
            for cycle in (view["before"], view["cycle"], view["after"][0]):
                assert 6 < (cycle.end - cycle.start).days / 365.25 < 9.5
            if "break" in view["answer"]:
                breaks += 1
            elif view["running"]:
                running.add(RASHIS[sign])
            assert [row["house"] for row in dhaiya_rows(sign, stays, now)
                    ] in ([4, 8], [8, 4])
        assert running == set(move_rows(stays, now)[0]["sade_sati"])
    assert breaks > 0


# --- The pages ---------------------------------------------------------------

def test_every_page_opens_and_keeps_the_wording_rules(site):
    titles = set()
    for name in RASHI_IDS:
        response = site.client.get(f"/sade-sati/{name}")
        assert response.status_code == 200
        check_wording(response.text)
        titles.add(re.search("<title>(.*?)</title>", response.text).group(1))
        assert "report=year" in response.text
        assert f'href="/rashifal/2027/{name}"' in response.text
    assert len(titles) == 12
    index = site.client.get("/sade-sati")
    check_wording(index.text)
    assert all(f'href="/sade-sati/{name}"' in index.text for name in RASHI_IDS)
    assert "Saturn is in Meena (Pisces) until 3 Jun 2027." in index.text


def test_the_answers_of_three_signs(site):
    page = unescape(site.client.get("/sade-sati/mesha").text)
    assert "Sade Sati runs now, in its first phase." in page
    assert "It began on 29 Mar 2025 and ends on 31 May 2032." in page
    page = unescape(site.client.get("/sade-sati/vrishabha").text)
    assert "No Sade Sati now. The next one starts on 3 Jun 2027." in page


def test_a_short_break_is_named(database):
    later = Site(database, NOW=lambda: datetime(2027, 12, 1, tzinfo=UTC))
    page = unescape(later.client.get("/sade-sati/vrishabha").text)
    assert "A short break of Sade Sati." in page
    assert "Saturn comes back to Mesha (Aries) on 23 Feb 2028." in page


def test_the_form_and_other_addresses(site):
    answer = site.client.get("/sade-sati?rashi=tula")
    assert answer.location == "/sade-sati/tula"
    assert site.client.get("/sade-sati?rashi=<b>").status_code == 200
    assert site.client.get("/sade-sati/aries").status_code == 404
    sitemap = site.client.get("/sitemap.xml").text
    assert sitemap.count("/sade-sati") == 13


def test_no_price_without_sales(database):
    without = Site(database, PAYMENT_MODE="off", NOW=lambda: NOW)
    for path in ("/sade-sati", "/sade-sati/mesha"):
        assert "₹" not in without.client.get(path).text
