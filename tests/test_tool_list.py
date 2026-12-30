"""Tests for the page with all free tools (vama_web/tool_list.py)."""

import re

import pytest

from test_free_tools import Site, check_wording
from vama_web.counts import FREE_PAGES
from vama_web.tool_list import GROUPS, SHOWN_FIRST, shown_groups, tool_count

# Pages that are counted as free pages but are no tools.
NO_TOOLS = {"tools", "learn", "samples", "papasamyam"}


@pytest.fixture
def client(tmp_path):
    """Gives a test client of the site."""
    return Site(tmp_path / "orders.db").client


def all_tools():
    """Gives every tool of every group."""
    tools = []
    for _, members in GROUPS:
        tools.extend(members)
    return tools


def test_every_free_page_is_on_the_list():
    """A new free page has to get its line here too."""
    listed = {tool.endpoint for tool in all_tools()}
    assert len(listed) == len(all_tools())
    for page in FREE_PAGES:
        if page.name not in NO_TOOLS:
            assert listed & set(page.opens), page.name


def test_the_page_shows_every_tool_with_a_link_that_works(client):
    page = client.get("/free-tools").text
    main = page.split("<main")[1].split("</main>")[0]
    links = re.findall(r'<h3><a href="([^"]+)">', main)
    assert len(links) == len(all_tools()) == tool_count() - 1
    for link in links:
        assert client.get(link).status_code == 200, link
    assert f"All {tool_count()} give their answer free" in main
    assert main.count("Asks for: ") == len(links)


def test_the_page_is_public_and_leads_to_the_kundli(client):
    answer = client.get("/free-tools")
    assert "public" in answer.headers["Cache-Control"]
    assert 'rel="canonical"' in answer.text
    assert 'href="/#birth"' in answer.text
    assert "/free-tools</loc>" in client.get("/sitemap.xml").text


def test_the_first_page_and_the_footer_lead_to_the_list(client):
    page = client.get("/").text
    main, footer = page.split("<footer")
    assert f"See all {tool_count()} free tools</a>" in main
    assert f"All {tool_count()} free tools</a>" in footer


def test_the_words_are_short_and_calm(client):
    page = client.get("/free-tools").text
    check_wording(page)
    for tool in all_tools():
        assert len(tool.shows) <= 62, tool.title
        assert tool.shows.endswith("."), tool.title
        assert not tool.needs.endswith("."), tool.title


def test_the_usual_questions_come_first_and_no_tool_is_lost():
    endpoints = [tool.endpoint for tool in all_tools()]
    assert set(SHOWN_FIRST) <= set(endpoints)
    shown = shown_groups()
    assert [name for name, _ in shown] == [name for name, _ in GROUPS]
    for (_, before), (_, after) in zip(GROUPS, shown):
        assert sorted(map(str, before)) == sorted(map(str, after))
    marriage = [tool.endpoint for tool in shown[0][1]]
    assert marriage[:3] == ["marriage_age", "guna_milan", "mangal_dosha"]
