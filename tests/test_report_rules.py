"""The points of the career, business and love reports, worked by hand."""

from datetime import datetime, timezone

import pytest
from made_up_charts import main_chart, simple_chart

from vama.reports import business, career, love

NOW = datetime(2026, 12, 8, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def chart():
    return main_chart()


def points(rows) -> dict:
    """Takes rule rows. Gives {rule: points} for the rules that are met."""
    return {row["rule"]: row["points"] for row in rows if row["points"]}


# --- Love or arranged ------------------------------------------------------

def test_love_points_of_the_main_chart(chart):
    facts = love.calculate(chart, NOW)
    assert points(facts["love_rows"]) == {
        "5th lord linked with the 7th lord": 4,
        "Mars touches the 5th or 7th house": 1,  # from Leo to Pisces
    }
    assert points(facts["family_rows"]) == {
        "Jupiter tied to the 7th house or its lord": 2,  # it rules Pisces
        "Saturn tied to the 7th house or its lord": 2,
    }
    assert (facts["love"], facts["family"]) == (5, 4)
    # (5 + 3) / (5 + 4 + 6) = 53%
    assert facts["percent"] == 53
    assert facts["lean"] == "both"


def test_a_clear_lean_to_your_own_choice():
    """Taurus lagna: Mercury rules the 5th, Mars the 7th, Jupiter the 11th."""
    chart = simple_chart("Taurus", Mercury="Sagittarius", Venus="Virgo",
                         Jupiter="Sagittarius", Mars="Leo", Saturn="Aries",
                         Moon="Aries")
    own = love.own_choice_rows(chart)
    family = love.family_rows(chart)
    assert points(own) == {
        "Venus in the 5th, 7th or 11th house": 3,
        "11th lord linked with the 5th or 7th lord": 2,
        "Mars touches the 5th or 7th house": 1,  # it rules the 7th
    }
    assert points(family) == {"5th and 7th lords not linked": 1}
    # (6 + 3) / (6 + 1 + 6) = 69%
    assert love.love_percent(6, 1) == 69
    for row in own:
        if row["rule"].startswith("11th lord"):
            assert row["reason"] == (
                "Jupiter, lord of the 11th, and Mercury, lord of the 5th, "
                "share the sign Sagittarius"
            )


def test_the_reason_names_two_lords_that_aspect_each_other(chart):
    for row in love.own_choice_rows(chart):
        if row["rule"].startswith("5th lord"):
            assert row["reason"] == (
                "Saturn, lord of the 5th, and Jupiter, lord of the 7th, "
                "aspect each other"
            )


def test_mars_aspecting_venus_one_way_gives_nothing():
    """Mars in Taurus aspects Sagittarius. Venus there aspects only Gemini."""
    chart = simple_chart("Aries", Mars="Taurus", Venus="Sagittarius")
    assert "Venus and Mars related" not in points(love.own_choice_rows(chart))


def test_love_rules_one_by_one():
    # Aries lagna: the Sun rules the 5th, Venus the 2nd and 7th, Jupiter the
    # 9th, Saturn the 11th.
    chart = simple_chart("Aries", Sun="Libra", Venus="Libra", Rahu="Leo",
                         Mars="Libra", Saturn="Leo", Jupiter="Virgo",
                         Moon="Virgo")
    assert points(love.own_choice_rows(chart)) == {
        "5th lord linked with the 7th lord": 4,
        "Venus in the 5th, 7th or 11th house": 3,
        "Rahu tied to the 5th, the 7th, Venus or the 7th lord": 3,
        "Venus and Mars related": 2,
        "11th lord linked with the 5th or 7th lord": 2,
        "Mars touches the 5th or 7th house": 1,
    }
    chart = simple_chart("Aries", Sun="Virgo", Venus="Pisces", Jupiter="Pisces",
                         Saturn="Libra", Moon="Virgo")
    rows = points(love.family_rows(chart))
    assert rows["7th lord linked with the 2nd lord"] == 3  # both are Venus
    assert rows["7th lord linked with the 9th lord"] == 3
    assert rows["Jupiter tied to the 7th house or its lord"] == 2
    assert rows["Saturn tied to the 7th house or its lord"] == 2


@pytest.mark.parametrize("own, family, percent", [
    (0, 0, 50), (15, 0, 86), (0, 11, 18), (4, 4, 50),
])
def test_love_percent_never_reaches_the_ends(own, family, percent):
    assert love.love_percent(own, family) == percent


# --- Business or job -------------------------------------------------------

def test_business_points_of_the_main_chart(chart):
    facts = business.calculate(chart, NOW)
    assert facts["lords"] == ("Mercury", "Moon")
    assert points(facts["business_rows"]) == {
        "7th lord linked with the 10th lord": 3,  # Jupiter in the 10th
        "Condition of Mercury": 4,  # strong
        "Mercury touches the 10th house": 2,  # it rules Gemini
        "Running dasha": 2,  # Mercury mahadasha
    }
    assert points(facts["job_rows"]) == {
        "Condition of the 6th lord": 1,  # Saturn, medium
        "Planets in the 6th house": 1,  # Rahu
        "Condition of Sun and Saturn": 2,  # both medium
        "Sun or Saturn touches the 10th house": 1,  # Saturn aspects Gemini
    }
    assert (facts["business"], facts["job"]) == (11, 5)
    # (11 + 3) / (11 + 5 + 6) = 64%
    assert (facts["percent"], facts["side"]) == (64, "business")
    assert facts["clear"]


@pytest.mark.parametrize("percent, side, clear", [
    (47, "balanced", False), (53, "balanced", False),
    (54, "business", False), (62, "business", False), (63, "business", True),
    (46, "job", False), (38, "job", False), (37, "job", True),
])
def test_business_verdict(percent, side, clear):
    assert business.verdict(percent) == {"side": side, "clear": clear}


# --- Career ----------------------------------------------------------------

def test_career_links_of_the_main_chart(chart):
    totals = {}
    for name, links in career.career_links(chart).items():
        totals[name] = career.link_total(links)
    assert totals == {
        "Sun": 1, "Moon": 4, "Mars": 0, "Mercury": 7, "Jupiter": 4,
        "Venus": 4, "Saturn": 2,
        "Rahu": 1,  # half of Saturn, the lord of Aquarius
        "Ketu": 0.5,  # half of the Sun, which shares Leo
    }


@pytest.mark.parametrize("made, first, last", [
    (datetime(2026, 12, 8), "December 2026", "November 2031"),
    # 23:30 on 31 December in India.
    (datetime(2026, 12, 31, 18), "December 2026", "November 2031"),
    # Still 31 December in London, but already 1 January in India.
    (datetime(2026, 12, 31, 23, 59), "January 2027", "December 2031"),
    (datetime(2027, 1, 1), "January 2027", "December 2031"),
])
def test_career_starts_in_the_month_it_is_made(chart, made, first, last):
    """A report made in December must not begin in January.

    The month is the one at the birth place of the chart, here India.
    """
    facts = career.calculate(chart, made.replace(tzinfo=timezone.utc))
    assert str(facts["months"][0]["month"]) == first
    assert str(facts["months"][-1]["month"]) == last
    assert facts["years"][0]["dates"].startswith(first)
    text = career.build_text(facts)
    assert text["graphic"]["years"][0]["bars"][0]["title"].startswith(first)
    assert f"from {first} to {last}" in text["sections"][0]["paragraphs"][1]


def test_one_career_month_by_hand(chart):
    """January 2027: Mercury mahadasha, Moon antardasha."""
    month = career.score_months(chart, NOW)[1]
    assert str(month["month"]) == "January 2027"
    assert month["lords"] == ("Mercury", "Moon")
    links = 5 * (0.4 * 7 / 7 + 0.6 * 4 / 7)
    strong_mercury_medium_moon = 0.4 * 2 + 0.6 * 1
    jupiter = 1  # in Leo: 11th from the Moon, no touch of Gemini or Virgo
    saturn = 1 + 0.5  # in Pisces: 6th from the Moon, aspects Mercury's Virgo
    expected = links + strong_mercury_medium_moon + jupiter + saturn
    assert month["score"] == round(expected, 1) == 7.6
    assert month["level"] == "supportive"


def test_career_months_and_windows(chart):
    facts = career.calculate(chart, NOW)
    months = facts["months"]
    assert len(months) == 60
    assert [len(year["months"]) for year in facts["years"]] == [12] * 5
    for month in months:
        assert 0 <= month["score"] <= 10

    # No other six months in a row may beat the chosen ones.
    sums = []
    for start in range(55):
        sums.append(sum(month["score"] for month in months[start:start + 6]))
    best = text_window(career.build_text(facts)["highlight"]["big"], months)
    assert sums[best] == max(sums)


def text_window(dates: str, months: list[dict]) -> int:
    """Takes "June 2028 to November 2028". Gives the place of its first month."""
    names = [str(month["month"]) for month in months]
    first, last = dates.split(" to ")
    assert names.index(last) - names.index(first) == 5
    return names.index(first)


def test_career_goes_on_when_no_dasha_is_left():
    from vama import calculate_chart
    old = calculate_chart(
        datetime(1906, 3, 2, 5, 10), 17.385, 78.4867, tz="Asia/Kolkata"
    )
    assert len(career.calculate(old, NOW)["months"]) == 60
