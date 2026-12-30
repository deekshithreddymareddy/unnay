"""The rashi of a name: /rashi-by-name (vama_web/name_rashi.py)."""

import re
from html import unescape

import pytest
from test_free_tools import Site, check_wording

from vama.constants import RASHIS
from vama.name_letters import sounds
from vama_web.name_rashi import rashi_letters

PAGE = "/rashi-by-name"


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


def test_a_clear_name_leads_to_its_rashi(site):
    answer = site.client.post(PAGE, data={"name": "Priya"})
    assert answer.status_code == 303
    assert answer.location == f"{PAGE}?sound=pa"
    page = site.client.get(answer.location).text
    assert '<p class="result">Kanya (Virgo)</p>' in page
    assert "Uttara Phalguni pada 3" in page
    assert "Priya" not in page
    # The difference to the birth rashi stands above the links.
    assert page.index("This is the naam rashi") < page.index("rashifal 20")
    main = page[page.index("<main"):page.index("</main>")]
    links = re.findall(r'href="(/(?:rashifal|sade-sati)/[^"]+)"', main)
    assert [link.rsplit("/", 1)[1] for link in links] == ["kanya"] * 3
    for link in links:
        assert site.client.get(link).status_code == 200
    assert "Year Ahead Report" in page
    check_wording(page)


def test_every_sound_has_a_page(site):
    for sound in sounds().values():
        page = site.client.get(f"{PAGE}?sound={sound.id}")
        assert page.status_code == 200
        assert f'<p class="result">{RASHIS[sound.moon.sign]} (' in page.text


def test_an_open_sound_is_asked_for(site):
    page = site.client.post(PAGE, data={"name": "Shilpa"}).text
    assert "Shilpa begins with" in page
    assert re.findall(r'name="sound" value="(\w+)"', page) == ["sha", "si"]
    assert f'action="{PAGE}"' in page
    assert "Show the rashi" in page
    assert "Shilpa" not in site.client.get(PAGE).text
    check_wording(page)


def test_empty_and_strange_input(site):
    answer = site.client.post(PAGE, data={"name": "  "})
    assert answer.status_code == 400 and "Type the first name." in answer.text
    page = site.client.post(PAGE, data={"name": "<b>Xena</b>"}).text
    assert "<b>Xena" not in page
    page = site.client.post(PAGE, data={"name": "Xena"}).text
    assert "We could not read this name." in page
    for sound in ("", "zz", "RA", "ra "):
        answer = site.client.get(PAGE, query_string={"sound": sound})
        assert answer.status_code == 400
        assert "Choose the sound the name begins with." in answer.text
    page = site.client.get(f"{PAGE}?change=1&sound=ra")
    assert page.status_code == 200
    assert '<option value="ra" selected>' in page.text


def test_the_list_holds_nine_sounds_for_each_rashi(site):
    rows = rashi_letters()
    assert [row["rashi"] for row in rows] == list(RASHIS)
    assert {len(row["sounds"]) for row in rows} == {9}
    # As every panchang has it.
    assert " ".join(sound.text for sound in rows[0]["sounds"]) == (
        "Chu Che Cho La Li Lu Le Lo A"
    )
    assert " ".join(sound.text for sound in rows[10]["sounds"]) == (
        "Gu Ge Go Sa Si Su Se So Da"
    )
    check_wording(site.client.get(PAGE).text)


def test_the_page_is_public_and_linked(database):
    site = Site(database, SITE_URL="https://vama.example/")
    page = site.client.get(PAGE).text
    assert f'rel="canonical" href="https://vama.example{PAGE}"' in page
    assert "noindex" not in page
    assert "noindex" in site.client.get(f"{PAGE}?sound=pa").text
    for path in ("/rashifal", "/sade-sati", "/free-tools"):
        assert f'href="{PAGE}"' in site.client.get(path).text, path
    message = re.search(
        r'href="(https://wa\.me/[^"]+)"',
        site.client.get(f"{PAGE}?sound=pa").text,
    )[1]
    assert "vama.example%2Frashi-by-name" in unescape(message)
