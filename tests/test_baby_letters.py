"""The first letters of a baby's name (vama/baby_name.py) and their page."""

import random
import re
from datetime import datetime, timedelta
from html import unescape

import pytest
from test_free_tools import BIRTH, Site, check_wording

from vama import calculate_chart
from vama.baby_name import name_sounds, sound_of_pada
from vama.name_letters import sounds_of_star

PAGE = "/baby-name-letters"
NEWBORN = BIRTH | {"day": "2", "month": "12", "year": "2026"}


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


def test_the_sound_is_that_of_the_moons_pada_and_holds_as_long_as_it_says():
    chance = random.Random(12)
    for _ in range(60):
        born = datetime(2015, 1, 1) + timedelta(
            minutes=chance.randrange(12 * 365 * 1440))
        chart = calculate_chart(born, 19.07, 72.87, tz="Asia/Kolkata")
        found = name_sounds(chart)
        moon = chart.planets["Moon"].point
        assert found.own.moon.star_name == moon.nakshatra
        assert found.own.moon.pada == moon.pada
        assert found.own in found.star and found.own in found.sign
        assert {item.moon.sign for item in found.sign} == {found.own.moon.sign}
        assert found.since <= chart.local_time <= found.until
        assert 5 < (found.until - found.since).total_seconds() / 3600 < 7
        # Two minutes outside the hours it is the neighbour's sound.
        for moment, other in ((found.since - timedelta(minutes=2),
                               found.before),
                              (found.until + timedelta(minutes=2),
                               found.after)):
            near = calculate_chart(
                moment.replace(tzinfo=None), 19.07, 72.87, tz="Asia/Kolkata"
            )
            assert name_sounds(near).own == other


def test_the_padas_run_through_all_stars():
    assert sound_of_pada(0) == sounds_of_star(0)[0]
    assert sound_of_pada(107) == sounds_of_star(26)[3]
    assert sound_of_pada(108) == sound_of_pada(0)
    assert sound_of_pada(-1) == sound_of_pada(107)


def test_the_page_gives_the_letters_and_saves_nothing(site):
    form = site.client.get(PAGE)
    assert form.status_code == 200
    check_wording(form.text)
    assert 'content="noindex"' not in form.text
    assert form.text.count('scope="row"') == 27
    answer = site.client.post(PAGE, data=NEWBORN)
    assert answer.status_code == 200
    check_wording(answer.text)
    page = unescape(answer.text)
    assert "The name begins with" in page and "This holds for a birth" in page
    assert 'content="noindex"' in page
    # A child's page offers no report and names no price.
    assert "₹" not in page and "report=" not in page
    message = unescape(re.search(r'href="(https://wa\.me/[^"]+)"', page)[1])
    for secret in ("2026", "Hyderabad", "December", "PM"):
        assert secret not in message
    assert site.chart_count() == 0


def test_wrong_details_come_back_with_the_form(site):
    answer = site.client.post(PAGE, data=NEWBORN | {"day": "31", "month": "2"})
    assert answer.status_code == 400
    assert "Please fix the marked details" in answer.text
    assert 'value="2026"' in answer.text
