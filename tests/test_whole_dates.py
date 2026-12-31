"""Dates and times in narrow table cells are held together on a phone."""

import pytest
from markupsafe import Markup

from vama_web.words import keep_whole

HARD = "\u00a0"


@pytest.mark.parametrize(("text", "wanted"), [
    ("15 Sep 2002", "15_Sep_2002"),
    ("Until 9 December 2028", "Until 9_December_2028"),
    ("2:38 AM, 14 Aug to 5:08 AM, 16 Aug",
     "2:38_AM, 14_Aug to 5:08_AM, 16_Aug"),
    ("March 2027 and May 2028", "March_2027 and May_2028"),
    ("Krittika pada 2 to 4", "Krittika pada 2_to_4"),
    ("The 7 houses may change 3 times", "The 7 houses may change 3 times"),
])
def test_what_is_held_together(text, wanted):
    assert keep_whole(text) == wanted.replace("_", HARD)


def test_html_stays_html_and_text_stays_text():
    """The words of a visitor must never become HTML on this way."""
    assert isinstance(keep_whole(Markup("<b>5 Mar</b>")), Markup)
    assert not isinstance(keep_whole("<b>5 Mar</b>"), Markup)
    assert keep_whole(12) == "12"
