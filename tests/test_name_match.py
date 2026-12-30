"""Guna Milan by name: /guna-milan/by-name (vama_web/name_match.py)."""

import re
from html import unescape

import pytest
from test_free_tools import Site, check_wording

from vama.constants import NAKSHATRAS
from vama.matching import match_moons
from vama.name_letters import read_name, sounds
from vama.reports.milan import number_text
from vama_web.name_match import SAID, said, sound_choices

PAGE = "/guna-milan/by-name"


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


def send(site, groom, bride):
    """Sends two names. Gives the answer."""
    return site.client.post(PAGE, data={"groom": groom, "bride": bride})


def test_two_clear_names_lead_to_their_score(site):
    answer = send(site, "Ravi", "Priya")
    assert answer.status_code == 303
    # The names are not part of the address.
    assert answer.location == f"{PAGE}?groom=ra&bride=pa"
    page = site.client.get(answer.location).text
    table = sounds()
    total = number_text(match_moons(table["pa"].moon, table["ra"].moon).total)
    assert f'<p class="result">{total} of 36 gunas</p>' in page
    assert "stands for Chitra pada 3" in page
    assert "stands for Uttara Phalguni pada 3" in page
    assert "Ravi" not in page and "Priya" not in page
    # What a name cannot say stands above the table, with the better way.
    warning = page.index("This counts only if both names were chosen by")
    assert warning < page.index('href="/guna-milan"', warning) < page.index(
        "The eight kootas")
    assert "Kundli Matching Report" in page
    check_wording(page)


def test_the_score_is_that_of_the_two_stars(site):
    page = site.client.get(f"{PAGE}?groom=ti&bride=sha").text
    link = re.search(r'href="(/star-match\?[^"]+)"', page)[1]
    assert unescape(link) == "/star-match?groom=vishakha-1&bride=hasta-2"
    other = site.client.get(unescape(link)).text
    result = re.compile(r'<p class="result">([^<]+)</p>')
    assert result.search(page)[1] == result.search(other)[1]


def test_an_open_sound_is_asked_for(site):
    answer = send(site, "Tina", "Ravi")
    assert answer.status_code == 200
    page = answer.text
    assert "Tina begins with" in page and "Ravi begins with" in page
    assert re.findall(r'type="radio" name="groom" value="(\w+)"', page) == [
        "ti", "tti"
    ]
    assert '<input type="hidden" name="bride" value="ra">' in page
    assert "a hard t, as in Tina" in page
    # Nothing is kept: the next page is the empty form.
    assert "Tina" not in site.client.get(PAGE).text
    assert site.chart_count() == 0
    check_wording(page)


def test_an_unreadable_name_gets_the_whole_list(site):
    page = send(site, "ரவி", "Priya").text
    assert "We could not read this name." in page
    options = re.findall(r'<option value="(\w+)"', page)
    assert sorted(options) == sorted(sounds())


def test_empty_and_strange_input(site):
    answer = send(site, "", "Priya")
    assert answer.status_code == 400
    assert "Type the first name." in answer.text
    assert 'value="Priya"' in answer.text
    harmful = '"><script>alert(1)</script>'
    page = send(site, harmful, "Tina").text
    assert "<script>alert" not in page
    assert send(site, "x" * 5000, "Priya").status_code == 200
    for query in ("groom=ra", "groom=ra&bride=", "groom=ra&bride=zz"):
        answer = site.client.get(f"{PAGE}?{query}")
        assert answer.status_code == 400
        assert answer.text.count("Choose the sound the name begins with") == 1
        assert '<option value="ra" selected>' in answer.text


def test_a_sound_can_be_changed(site):
    page = site.client.get(f"{PAGE}?change=1&groom=ra&bride=pa")
    assert page.status_code == 200
    assert page.text.count(" selected>") == 2
    assert 'role="alert"' not in page.text
    assert "Choose from all sounds" not in page.text


def test_the_page_lists_the_letters_of_all_stars(site):
    page = site.client.get(PAGE).text
    table = page.split('class="star-letters"')[1].split("</table>")[0]
    for name in NAKSHATRAS:
        assert f">{name}</a>" in table
    assert table.count('lang="hi"') == 108
    check_wording(page)


def test_the_list_of_the_form_holds_every_sound_once():
    listed = [sound.id for group in sound_choices()
              for sound in group["sounds"]]
    assert sorted(listed) == sorted(sounds())
    assert sound_choices()[0]["name"] == "Vowels"
    names = [group["name"] for group in sound_choices()]
    assert len(set(names)) == len(names)


def test_every_open_sound_says_how_it_is_spoken():
    for name in ("Tina", "Tharun", "Dolly", "Shiva", "Gyan", "Jaideep",
                 "Eshwar", "Hrithik", "Chavan"):
        words = [said(sound) for sound in read_name(name)]
        assert all(words) and len(set(words)) == len(words), name
    known = set(sounds()) | {sound[:-1] for sound in sounds()}
    assert set(SAID) <= known


def test_the_page_is_public_and_linked(database):
    site = Site(database, SITE_URL="https://vama.example/")
    page = site.client.get(PAGE).text
    assert f'rel="canonical" href="https://vama.example{PAGE}"' in page
    assert "noindex" not in page
    result = site.client.get(f"{PAGE}?groom=ra&bride=pa").text
    assert "noindex" in result
    assert "https://wa.me/?text=" in result
    for path in ("/guna-milan", "/star-match", "/"):
        assert f'href="{PAGE}"' in site.client.get(path).text, path
    assert f"https://vama.example{PAGE}<" in site.client.get(
        "/sitemap.xml").text


def test_the_page_works_without_sales(database):
    site = Site(database, PAYMENT_MODE="")
    for path in (PAGE, f"{PAGE}?groom=ra&bride=pa"):
        page = site.client.get(path).text
        assert "Reports cannot be bought at the moment." in page
