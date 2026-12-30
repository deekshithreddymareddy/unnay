"""Marriage Timing: an earlier time that scores almost the same as the
strongest stretch is named first, so that nobody is told to wait for it.

In about four of ten charts six months come within CLOSE_MARGIN of the
strongest stretch and begin before it. The answer, the family page, the key
points, the line of the kundli page and the free check then say so.
"""

from datetime import datetime, timezone

import pytest
from test_free_tools import BIRTH, Site
from test_reports import build_text, random_adult_charts

from vama.reports import find_report, spouse
from vama.reports.timing_words import (
    CLOSE_MARGIN, TINY, average_of, sooner_note, sooner_rival, span_places,
)
from vama_web.found import age_in, sooner_age, spouse_ages, spouse_line
from vama_web.quick_checks import marriage_facts

NOW = datetime(2026, 12, 7, tzinfo=timezone.utc)
SPOUSE = find_report("spouse")
OLD_OPENING = "Your chart favours meeting your spouse from "
NEW_OPENING = "Your chart favours meeting your spouse in "


@pytest.fixture(scope="module")
def many():
    """Gives 80 random adults as (chart, facts, text)."""
    made = []
    for one in random_adult_charts(80):
        facts = SPOUSE.calculate(one, NOW)
        made.append((one, facts, SPOUSE.build_text(facts)))
    return made


def section_of(text: dict, section_id: str) -> dict:
    """Takes the text of a report. Gives the section with that id."""
    for item in text["sections"]:
        if item["id"] == section_id:
            return item
    raise KeyError(section_id)


def words_of(item: dict) -> str:
    """Takes a section. Gives its paragraphs as one text."""
    return " ".join(item["paragraphs"])


def test_a_sooner_stretch_really_is_close_and_earlier(many):
    apart = 0
    for _, facts, _ in many:
        timing = facts["book"]["timing"]
        best = average_of(timing, timing.best)
        low, high = span_places(timing)
        for rival in spouse.sooner_rivals(timing):
            apart += 1
            assert rival.first + rival.length - 1 < low
            assert best - average_of(timing, rival) <= CLOSE_MARGIN + TINY
            # Of equal stretches the earliest is the strongest one.
            assert average_of(timing, rival) < best
    assert apart


def test_the_answer_names_the_earlier_time_first(many):
    """With a separate earlier stretch the opening lists every close time in
    date order and says that the reader need not wait. Without one the old
    opening stays."""
    kinds = {"apart": 0, "span": 0, "none": 0}
    for _, facts, text in many:
        timing = facts["book"]["timing"]
        answer = section_of(text, "answer")
        words = words_of(answer)
        early = spouse.sooner_rivals(timing)
        if early:
            kinds["apart"] += 1
            assert words.startswith(NEW_OPENING)
            first = answer["paragraphs"][0]
            places = [first.index(one.dates)
                      for one in spouse.close_times(timing)]
            assert places == sorted(places)
            assert "you need not wait for the later dates" in words
            # Every close stretch is named once, not again as "almost".
            assert "Support is almost as high" not in words
            assert "by a small margin" in words
            assert words.count("scores highest") == 1
            assert any(early[0].dates in line for line in answer["found"])
        else:
            assert words.startswith(OLD_OPENING + facts["main"]["dates"])
        if not early and spouse.sooner_span(timing):
            kinds["span"] += 1
            assert f"So you need not wait for {timing.best.start}" in words
            assert len(answer["found"]) == 2
        if spouse.sooner_month(timing) is None:
            kinds["none"] += 1
            assert "need not wait for" not in words
            assert len(answer["found"]) == 1
    assert min(kinds.values()) > 0, kinds


def test_the_family_page_and_the_boxes_say_it_too(many):
    for _, facts, text in many:
        timing = facts["book"]["timing"]
        family = words_of(section_of(text, "family"))
        answer = section_of(text, "answer")
        boxes = " ".join(answer["when"])
        early = spouse.sooner_rivals(timing)
        if spouse.sooner_month(timing) is None:
            assert "the search need not wait" not in family
            continue
        assert "the search need not wait" in family
        if not early:
            first = timing.months[span_places(timing)[0]].month
            assert f"Support is close to its highest from {first}" in boxes
            assert f"highest from {first}, from" not in boxes + family
            continue
        assert early[0].dates in family
        # The earlier stretch has a box of its own or is a named window.
        assert early[0].dates in boxes
        second = facts["second"]
        if second is not None and second["dates"] == early[0].dates:
            assert spouse.ALMOST_AS_STRONG in boxes
        else:
            assert "Almost as strong, and sooner" in boxes
            assert any(
                line.startswith("Almost as strong, and sooner")
                for line in text["key_points"]
            )


def test_the_time_before_ends_where_the_answer_says_to_look(many):
    """"How to use the time before" once called every month up to the
    strongest stretch a time to get ready, also the earlier months of which
    the first page says that nobody need wait through them."""
    kinds = {"sooner": 0, "at once": 0, "strongest": 0}
    for _, facts, text in many:
        timing = facts["book"]["timing"]
        item = section_of(text, "until_then")
        words = words_of(item)
        boxes = " ".join(item["when"] + item["found"])
        first = facts["months"][0]["month"]
        month = spouse.sooner_month(timing)
        if month is None:
            kinds["strongest"] += 1
            assert "comes close to its highest" not in words + boxes
            continue
        assert "Your strongest stretch" not in words + boxes
        if month - first == 0:
            kinds["at once"] += 1
            assert f"at once, in {month}" in words
            assert item["table"] is None
            continue
        kinds["sooner"] += 1
        assert f"Getting ready: {first} to {month + (-1)}." in boxes
        assert f"first comes close to its highest in {month}" in words
        # No month of an earlier close stretch is a month of waiting.
        for rival in spouse.sooner_rivals(timing):
            assert rival.first >= month - first
    assert min(kinds.values()) > 0, kinds


def test_many_periods_of_the_first_years_stand_in_a_table(many):
    """Five paragraphs in a row once had the same three sentences."""
    kinds = {"table": 0, "sentences": 0}
    for _, facts, text in many:
        item = section_of(text, "growth")
        periods = facts["growth"]["periods"]
        words = words_of(item)
        if len(periods) < spouse.TABLE_FROM:
            kinds["sentences"] += 1
            assert item["table"] is None
            assert len(item["facts"]) == len(periods)
            continue
        kinds["table"] += 1
        rows = item["table"]["rows"]
        assert len(rows) == len(periods)
        assert "In the first years together it tends to bring" not in words
        # The table gives the dates, so they are not listed once more.
        assert item["facts"] == []
        for row, period in zip(rows, periods):
            assert row[0] == f"{period['maha']} / {period['lord']}"
            assert str(period["first"]) in row[1]
            assert str(period["last"]) in row[1]
            assert row[3] == spouse.LINK_WORDS[
                spouse.link_level(period["points"])]
    assert min(kinds.values()) > 0, kinds


def test_key_points_stay_short(many):
    for _, _, text in many:
        for line in text["key_points"][:-1]:
            assert len(line) <= spouse.LONGEST_POINT, line


def test_the_free_line_gives_both_ages(many):
    """The kundli page and the free check name the earlier age only when it
    is lower than the age at the strongest stretch."""
    seen = set()
    for chart, facts, _ in many:
        age = age_in(chart, facts["main"]["start"])
        sooner = sooner_age(chart, facts)
        line = spouse_line(chart, facts)
        ages = spouse_ages(chart, facts)
        if sooner is None:
            seen.add("one")
            assert line == (
                f"Your most favourable half-year begins when you are {age}."
            )
            assert ages == f"Age {age}"
            continue
        assert sooner < age
        assert f"when you are {sooner}," in line
        assert line.endswith(f"score highest when you are {age}.")
        timing = facts["book"]["timing"]
        joined = "or" if spouse.sooner_rivals(timing) else "to"
        seen.add(joined)
        assert ages == f"Age {sooner} {joined} {age}"
    assert seen == {"one", "or", "to"}


def test_the_free_check_shows_both_ages(database):
    """One birth with an earlier close stretch, as the page shows it."""
    site = Site(database)
    for chart, facts, _ in [
        (one, SPOUSE.calculate(one, NOW), None)
        for one in random_adult_charts(30)
    ]:
        if not spouse.sooner_rivals(facts["book"]["timing"]):
            continue
        if sooner_age(chart, facts) is None:
            continue
        answer = marriage_facts(chart, NOW)
        assert answer["ages"] == spouse_ages(chart, facts)
        assert answer["sooner"] == sooner_age(chart, facts)
        break
    else:
        raise AssertionError("no chart with an earlier stretch")
    page = site.client.post("/when-will-i-marry", data=BIRTH).text
    assert 'class="dates">Age ' in page
    assert "signs come together" in page


# --- The other books ---------------------------------------------------------

@pytest.mark.parametrize("report_id", ["career", "wealth", "spouse"])
def test_other_answers_say_that_the_earlier_time_need_not_be_waited_for(
    report_id,
):
    """Where the chapter on dates names a close stretch that begins before
    the strongest one, it adds that the reader need not wait; where none
    does, it does not."""
    kind = find_report(report_id)
    said = quiet = 0
    for chart in random_adult_charts(40):
        facts = kind.calculate(chart, NOW)
        timing = facts["book"]["timing"]
        rival = sooner_rival(timing)
        when = words_of(section_of(kind.build_text(facts), "when"))
        if rival is None:
            quiet += 1
            assert "no need to wait for the later dates" not in when
            continue
        assert rival.first < timing.best.first
        best = average_of(timing, timing.best)
        assert best - average_of(timing, rival) <= CLOSE_MARGIN + TINY
        if "Support is almost as high from" in when:
            said += 1
            assert "comes first, so there is no need to wait for" in when
    assert said and quiet


def test_it_stands_for_the_only_close_stretch():
    """One named stretch is "It"; with more, the first has its dates."""
    kind = find_report("career")
    forms = set()
    for chart in random_adult_charts(60):
        facts = kind.calculate(chart, NOW)
        timing = facts["book"]["timing"]
        rival = sooner_rival(timing)
        if rival is None:
            assert sooner_note(timing, []) == ""
            continue
        alone = sooner_note(timing, [rival])
        assert alone.startswith("It comes first")
        # The family version of Kundli Matching prints it too.
        assert " you " not in alone
        more = sooner_note(timing, [rival, timing.best])
        assert more.startswith(f"{rival.start} to {rival.end} comes first")
        forms.add("seen")
    assert forms


def test_the_career_answer_says_it_in_a_paragraph_of_its_own():
    """The opening of the Career Report is long already, so the sentence
    goes to the next paragraph, with its dates."""
    kind = find_report("career")
    said = 0
    for chart in random_adult_charts(40):
        facts = kind.calculate(chart, NOW)
        rival = sooner_rival(facts["book"]["timing"])
        answer = section_of(kind.build_text(facts), "answer")
        opening = answer["paragraphs"][0]
        assert "no need to wait" not in opening
        for paragraph in answer["paragraphs"]:
            assert len(paragraph.split()) <= 75, paragraph
        if rival is None:
            assert "no need to wait" not in words_of(answer)
            continue
        said += 1
        assert (
            f"{rival.start} to {rival.end} comes first, so there is no "
            "need to wait for the later dates."
        ) in words_of(answer)
    assert said


def test_love_ranks_its_stretches_by_their_average():
    """The Love or Arranged Marriage Report ranked six months by their
    signals first, so others could average a little more than its
    "strongest stretch" (35 of 200 charts), and it said so in a sentence
    of its own. It ranks by the average now, as Marriage Timing does."""
    kind = find_report("love")
    for number, chart in enumerate(random_adult_charts(60)):
        when = words_of(section_of(build_text(kind, chart, number), "when"))
        assert "a little higher on our scale" not in when, when
        assert "nother strong stretch" not in when, when
