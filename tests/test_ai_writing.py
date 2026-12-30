"""The AI step: what it is told, what it may change, and how it may fail.

No test calls a real service. The texts of an AI are written by hand in
ai_rewrites.py.
"""

import dataclasses
import json
import logging
import re
from datetime import datetime, timezone

import pytest
from ai_rewrites import BAD, DRAFTS, GOOD, KEEP, made_up_chart
from book_checks import details_for
from made_up_charts import main_chart
from test_reports import (
    OLD_REPORT, claude_writer, fake_api, message, random_adult_charts,
)

from vama.constants import SIGNS
from vama.reports import REPORTS, find_report
from vama.reports import base
from vama.reports.base import (
    AI_LABEL, FIXED_LABEL, MINIMUM_WORDS, Report, age_on, build_request,
    create_report, drop_repeated_facts, least_share,
)
from vama.reports.checks import find_problems, tidy_text
from vama.reports.fact_order import fact_problem, write_numbers_in_digits
from vama.writer import SampleWriter

assert fake_api  # a fixture, used by its name below

NOW = datetime(2026, 12, 8, tzinfo=timezone.utc)
each_report = pytest.mark.parametrize("kind", REPORTS, ids=lambda r: r.id)
# Places and numerology come from the exact birth place, time and date, so
# they never go to an AI service. The other reports send chart facts only.
NEVER_SENT = ("places", "numerology")
SENT = [kind for kind in REPORTS if kind.id not in NEVER_SENT]
each_sent_report = pytest.mark.parametrize("kind", SENT, ids=lambda r: r.id)
# Reports about two people send only the sections about the buyer.
FEWEST_REWRITTEN = {"milan": 2, "harmony": 2}


def facts_of(kind, chart) -> dict:
    """Takes a report and a chart. Gives its facts, with made-up answers for
    a report that needs a partner, an occasion or a name.
    """
    if kind.needs:
        return kind.calculate(chart, NOW, details_for(kind, 0))
    return kind.calculate(chart, NOW)


def requests_for(chart) -> dict:
    """Gives {(report id, section id): request}, as the AI service gets it."""
    requests = {}
    for kind in REPORTS:
        sections = kind.build_text(facts_of(kind, chart))["sections"]
        drop_repeated_facts(sections)
        share = least_share(sections)
        for item in sections:
            if item["rewrite"]:
                requests[kind.id, item["id"]] = build_request(item, share)
    return requests


@pytest.fixture(scope="module")
def requests():
    return requests_for(made_up_chart())


# --- What is sent ----------------------------------------------------------

def sent_request(server, kind, chart) -> str:
    """Makes a report through the real library. Gives what was sent."""
    server.requests.clear()
    server.reply = 200, message("{}")
    create_report(
        kind, chart, NOW, claude_writer(server), details_for(kind, 0)
    )
    assert server.requests
    return json.dumps(server.requests[0][2], ensure_ascii=False)


@each_sent_report
def test_birth_details_have_no_way_into_the_request(fake_api, kind):
    """The birth date, time and place can change, and the request stays.

    The planets, houses and dashas are kept as they are. If any birth detail
    got into the text, the two requests would differ.
    """
    if kind.id == "karmic":
        pytest.skip(
            "The nodal returns are counted from the birth moment, so a changed "
            "birth date with the same planets is not a chart that can exist. "
            "test_no_birth_detail_is_in_the_request covers this report."
        )
    chart = made_up_chart()
    other = dataclasses.replace(
        chart,
        local_time=chart.local_time.replace(year=1981, month=3, day=9, hour=1),
        utc_time=chart.utc_time.replace(year=1981, month=3, day=8, hour=19),
        latitude=-33.5, longitude=151.25, ayanamsha=23.6,
    )
    first = sent_request(fake_api, kind, chart)
    assert sent_request(fake_api, kind, other) == first


@each_sent_report
def test_no_birth_detail_is_in_the_request(fake_api, kind):
    """The same for several people, by looking for the details themselves."""
    for chart in [made_up_chart(), *random_adult_charts(5)]:
        sent = sent_request(fake_api, kind, chart)
        born = chart.local_time
        age = age_on(born.date(), NOW.date())
        for private in (
            str(born.year), born.strftime("%H:%M"), born.isoformat(),
            f"{chart.latitude:.2f}", f"{chart.longitude:.2f}",
            "Kolkata", "+05:30", "latitude", "longitude", "birth date",
            "Lucknow", "India/",
        ):
            assert private not in sent, private
        assert not re.search(rf"\b(?:age|aged|turn\w*) {age}\b", sent)
        assert not re.search(rf"\b{age} years old\b", sent)


@pytest.mark.parametrize("report_id", NEVER_SENT)
def test_some_reports_are_never_sent(fake_api, report_id):
    """Their text comes from the birth date or the exact place and time."""
    kind = find_report(report_id)
    fake_api.requests.clear()
    report = create_report(
        kind, made_up_chart(), NOW, claude_writer(fake_api),
        details_for(kind, 0),
    )
    assert fake_api.requests == []
    assert report.label == FIXED_LABEL


def test_the_buyers_name_cannot_be_sent():
    """create_report does not even get it."""
    names = create_report.__code__.co_varnames[
        :create_report.__code__.co_argcount
    ]
    # "answers" holds only the optional order questions (status, who
    # orders, cities); none of them is a name, and
    # tests/test_order_questions.py checks they never reach the AI.
    assert names == ("kind", "chart", "now", "writer", "details", "answers")


@each_sent_report
def test_key_points_and_drawings_are_not_sent(fake_api, kind):
    chart = made_up_chart()
    sent = sent_request(fake_api, kind, chart)
    report = create_report(
        kind, chart, NOW, SampleWriter(), details_for(kind, 0)
    )
    for line in report.key_points:
        assert line not in sent
    for graphic in report.more_graphics:
        assert graphic["note"] not in sent


@each_sent_report
def test_one_request_stays_small(fake_api, kind):
    """Cost: the whole request of a report has at most 24,000 characters."""
    for chart in [main_chart(), made_up_chart()]:
        assert len(sent_request(fake_api, kind, chart)) < 24000


# --- What the AI may change ------------------------------------------------

@each_report
def test_every_draft_passes_its_own_checks(kind):
    """Many charts. A check that refuses the draft itself would be wrong."""
    for chart in random_adult_charts(25):
        sections = kind.build_text(facts_of(kind, chart))["sections"]
        drop_repeated_facts(sections)
        share = least_share(sections)
        for item in sections:
            if item["rewrite"]:
                request = build_request(item, share)
                assert find_problems(request["draft"], request) == [], (
                    chart.local_time, item["id"]
                )


def saved_request(report_id) -> dict:
    """Takes a report id. Gives the request for its draft in ai_rewrites.py."""
    draft = DRAFTS[report_id]
    return {
        "draft": draft, "facts": [], "keep": KEEP[report_id],
        "at_least_words": round(len(draft.split()) * 0.7),
    }


@pytest.mark.parametrize("report_id", GOOD)
def test_a_good_rewrite_passes(report_id):
    request = saved_request(report_id)
    assert find_problems(request["draft"], request) == []
    assert find_problems(GOOD[report_id], request) == []


@pytest.mark.parametrize(
    "name, report_id, right, wrong", BAD, ids=[entry[0] for entry in BAD],
)
def test_one_wrong_thing_is_caught(name, report_id, right, wrong):
    """Only this one thing differs from a text that passes."""
    assert GOOD[report_id].count(right) == 1
    text = GOOD[report_id].replace(right, wrong)
    assert find_problems(text, saved_request(report_id))


PLANET = re.compile(r"\b(?:Sun|Moon|Mars|Mercury|Jupiter|Venus|Saturn)\b")
HOUSE = re.compile(r"\b\d{1,2}(?:st|nd|rd|th)\b")
PERCENT = re.compile(r"\b\d+%")
DATE = re.compile(r"\b[A-Z][a-z]+ 20\d\d\b")
SIGN = re.compile(r"\b(?:" + "|".join(SIGNS) + r")\b")
NUMBER = re.compile(r"(?<![\w.,])\d+(?:\.\d+)?(?![\w.,%])")


@pytest.mark.parametrize("pattern", [
    PLANET, HOUSE, PERCENT, DATE, SIGN, NUMBER,
], ids=["planet", "house", "percent", "date", "sign", "number"])
def test_every_changed_fact_is_caught(requests, pattern):
    """Each fact of each draft is changed into another one of its kind.

    Not a single change may get through. Then each fact is also left out.
    """
    changed = 0
    for place, request in requests.items():
        draft = request["draft"]
        values = sorted(set(pattern.findall(draft)))
        for match in pattern.finditer(draft):
            before = draft[:match.start()]
            after = draft[match.end():]
            for other in [*values, ""]:
                if other == match.group():
                    continue
                changed += 1
                text = before + other + after
                assert fact_problem(text, draft), (place, match.group(), other)
    assert changed >= 10


def test_two_facts_that_changed_places_are_caught(requests):
    """All facts are still there, but two neighbours are swapped."""
    for place, request in requests.items():
        draft = request["draft"]
        for pattern in (PLANET, HOUSE, PERCENT, DATE, SIGN):
            found = list(pattern.finditer(draft))
            for first, second in zip(found, found[1:]):
                if first.group() == second.group():
                    continue
                text = (
                    draft[:first.start()] + second.group()
                    + draft[first.end():second.start()] + first.group()
                    + draft[second.end():]
                )
                assert fact_problem(text, draft), (place, first, second)


def test_the_problem_is_named_for_the_second_round():
    problem = fact_problem(
        "Venus rules the 7th house.", "Venus sits in the 7th house."
    )
    assert problem == (
        'the facts must be the same and in the same order: after "Venus" the '
        'draft has "7th" and the new text has "rules 7th"'
    )


def test_numbers_are_read_in_one_way():
    for written, digits in (
        ("fifty-seven per cent", "57%"), ("minus three", "-3"),
        ("the seventh house", "the 7th house"), ("a second window", None),
        ("the first and sixth houses", "the 1st and 6th houses"),
        ("two and a half years", "2.5 years"), ("the two of you", None),
        ("two years", "2 years"), ("one of them", None),
    ):
        assert write_numbers_in_digits(written) == (digits or written)


def test_dashes_are_tidied():
    """A dash is no reason to throw a good text away."""
    assert tidy_text("A calm time — and a good one.") == (
        "A calm time, and a good one."
    )
    assert tidy_text("June 2030 – November 2030") == "June 2030 to November 2030"
    assert tidy_text(None) is None


# --- When the AI does not deliver ------------------------------------------

# Added to every section below, so that each is a new text with the same facts.
ADDED = "Take your time with this part, and read it twice if you like."


class HandWriter(SampleWriter):
    """Adds a harmless sentence to each draft, and a promise to some."""
    name, is_sample = "by hand", False

    def __init__(self, spoil=()):
        self.spoil = spoil
        self.calls = 0

    def write(self, system, brief, note, schema):
        self.calls += 1
        answer = super().write(system, brief, note, schema)
        for section_id in answer:
            answer[section_id] += f"\n\n{ADDED}"
        for section_id in self.spoil:
            if section_id in answer:
                answer[section_id] += " Success is guaranteed."
        return answer


@each_sent_report
def test_a_report_with_ai_text(kind):
    report = create_report(
        kind, made_up_chart(), NOW, HandWriter(), details_for(kind, 0)
    )
    assert report.label == AI_LABEL == "Written with AI from calculated facts"
    assert report.label_note.startswith("AI-generated guidance")
    assert (report.writer, report.is_sample) == ("by hand", False)
    assert report.words >= MINIMUM_WORDS
    assert Report.from_json(report.to_json()) == report
    by_ai = 0
    for item in report.sections:
        # The rules and the method are never written by an AI.
        assert (item["paragraphs"][-1:] == [ADDED]) == item["by_ai"]
        by_ai += item["by_ai"]
    assert by_ai >= FEWEST_REWRITTEN.get(kind.id, 5)
    # The key points are the same with and without AI.
    plain = create_report(
        kind, made_up_chart(), NOW, SampleWriter(), details_for(kind, 0)
    )
    assert report.key_points == plain.key_points
    assert report.focus == plain.focus


def test_sections_in_standard_wording_are_named():
    writer = HandWriter(spoil=["answer"])
    report = create_report(find_report("love"), made_up_chart(), NOW, writer)
    assert writer.calls == 2
    assert report.label == AI_LABEL
    assert "Where your chart leans" in report.standard_headings
    assert "Where your chart leans" in report.label_note
    assert "guaranteed" not in report.to_json()


class FailingWriter(SampleWriter):
    """Fails in a chosen way."""
    name, is_sample = "failing", False

    def __init__(self, error):
        self.error = error

    def write(self, *_):
        raise self.error


@pytest.mark.parametrize("error", [
    base.ReportError("down"), KeyError("bug"), MemoryError(), TimeoutError(),
])
def test_no_failure_of_the_ai_stops_a_paid_report(error, caplog):
    chart = made_up_chart()
    for kind in REPORTS:
        with caplog.at_level(logging.ERROR):
            report = create_report(
                kind, chart, NOW, FailingWriter(error), details_for(kind, 0)
            )
        assert report == create_report(
            kind, chart, NOW, SampleWriter(), details_for(kind, 0)
        )
        assert report.label == FIXED_LABEL
        if kind.id not in NEVER_SENT:
            assert kind.title in caplog.text
        caplog.clear()


def test_a_failure_in_the_second_round_keeps_the_first(caplog):
    """The sections that were fine stay, and the rest has standard wording."""
    class FailsLater(HandWriter):
        def write(self, *told):
            if self.calls == 1:
                raise base.ReportError("down")
            return super().write(*told)

    report = create_report(
        find_report("love"), made_up_chart(), NOW,
        FailsLater(spoil=["answer"]),
    )
    assert report.label == AI_LABEL
    assert report.sections[0]["by_ai"] is False
    assert "Where your chart leans" in report.label_note


def test_no_second_round_after_a_slow_first_one(monkeypatch):
    clock = iter([0, 0, base.SECOND_ROUND_LIMIT + 1])
    monkeypatch.setattr(base.time, "monotonic", lambda: next(clock))
    writer = HandWriter(spoil=["answer"])
    create_report(find_report("love"), made_up_chart(), NOW, writer)
    assert writer.calls == 1


def test_without_ai_the_writer_is_not_asked():
    class Silent(SampleWriter):
        def write(self, *_):
            raise AssertionError("nobody may call this")

    report = create_report(
        find_report("love"), made_up_chart(), NOW, Silent()
    )
    assert report.is_sample and report.label == FIXED_LABEL


# --- Reports that were sold before -----------------------------------------

def test_old_ai_reports_keep_a_true_label():
    """In the first format every section of such a report was by the AI."""
    old = OLD_REPORT | {"writer": "claude", "is_sample": False}
    report = Report.from_json(json.dumps(old))
    assert report.label == AI_LABEL
    assert report.standard_headings == []
    assert report.key_points == [] and report.focus == []
    assert report.charts == ["d1"] and report.more_graphics == []


def test_reports_without_the_new_fields_still_open():
    """The format between the first one and this one."""
    made = create_report(
        find_report("career"), made_up_chart(), NOW, SampleWriter()
    )
    saved = json.loads(made.to_json())
    for name in ("key_points", "focus", "charts", "more_graphics"):
        del saved[name]
    report = Report.from_json(json.dumps(saved))
    assert report.sections == made.sections
    assert (report.key_points, report.charts) == ([], ["d1"])
    assert report.label == FIXED_LABEL
