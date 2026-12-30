"""What all paid reports share: the registry, the text, the AI request.

What the AI may change is tested in test_ai_writing.py, the key points in
test_key_points.py. The size and the repeats of all reports are in test_books.py.
"""

import json
import threading
import time
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer

import anthropic
import pytest
from book_checks import (
    ADVICE, EXACT_SENTENCES, PROMISE_OR_FEAR, details_for, make_report,
)
from book_checks import random_charts
from made_up_charts import main_chart

from vama import calculate_chart
from vama.reports import REPORTS, find_report
from vama.reports.base import (
    AI_LABEL, ATTEMPTS, FIXED_LABEL, MINIMUM_WORDS, SYSTEM_PROMPT,
    Report, ReportError, age_on, build_request, create_report,
    drop_repeated_facts, least_share, section, section_words,
)
from vama.reports.checks import find_problems
from vama.writer import (
    DEFAULT_MODEL, ClaudeWriter, SampleWriter, writer_from_environment,
)

NOW = datetime(2026, 12, 8, tzinfo=timezone.utc)
CAREER = find_report("career")
each_report = pytest.mark.parametrize("kind", REPORTS, ids=lambda r: r.id)


def make_chart(*when):
    """Takes year, month, day, hour, minute. Gives a chart in Hyderabad."""
    return calculate_chart(
        datetime(*when), 17.385, 78.4867, tz="Asia/Kolkata"
    )


def many_charts():
    """Gives 36 charts of adults, spread over dates and hours."""
    charts = []
    for number in range(36):
        charts.append(make_chart(
            1936 + number * 2, number % 12 + 1, number % 28 + 1,
            number * 5 % 24, number * 7 % 60,
        ))
    return charts


def random_adult_charts(number):
    """Gives charts of adults born in India, always the same ones.

    Other test files import it from here, so it stays under this name.
    """
    return random_charts(number)


def build_text(kind, chart, number=0):
    """Gives the text of a report, with made-up answers if it needs some."""
    details = details_for(kind, number)
    if details is None:
        return kind.build_text(kind.calculate(chart, NOW))
    return kind.build_text(kind.calculate(chart, NOW, details))


@pytest.fixture(scope="module")
def charts():
    return many_charts()


@pytest.fixture(scope="module")
def chart():
    return main_chart()


# --- The registry ----------------------------------------------------------

def test_every_report_can_be_found():
    for report in REPORTS:
        assert report.title and report.promise and report.details
        assert find_report(report.id) is report
    assert find_report("luck") is None


# Reports that rest on classical rules only, so they carry no label.
CLASSICAL_REPORTS = ("spouse", "career", "business", "yogas")


def test_modern_methods_are_labelled():
    """A report that mixes in a modern method says so, with a note."""
    labelled = [report.id for report in REPORTS if report.method_label]
    assert "love" in labelled
    assert "No classical verse" in find_report("love").method_note
    for report_id in labelled:
        assert find_report(report_id).method_note.strip(), report_id
    for report_id in CLASSICAL_REPORTS:
        assert report_id not in labelled, report_id


# --- The text of every report ----------------------------------------------

@each_report
def test_every_draft_passes_its_own_checks(kind, charts):
    """The AI service gets these drafts, and its answer has the same checks."""
    for number, chart in enumerate(charts[::3]):
        text = build_text(kind, chart, number)
        assert text["graphic"]["kind"]
        assert text["highlight"]["big"]
        share = least_share(text["sections"])
        for item in text["sections"]:
            if item["rewrite"]:
                draft = "\n\n".join(item["paragraphs"])
                assert find_problems(draft, build_request(item, share)) == []


def test_a_fact_line_is_dropped_the_third_time():
    sections = []
    for number in range(3):
        sections.append(section(f"s{number}", "Title", [], ["Same", str(number)]))
    drop_repeated_facts(sections)
    kept = [item["facts"] for item in sections]
    assert kept == [["Same", "0"], ["Same", "1"], ["2"]]


@each_report
def test_no_advice_promise_or_fear(kind, charts):
    """What stands around the text. The text itself is in book_checks.py."""
    lines = [
        kind.title, kind.subtitle, kind.promise, kind.details,
        kind.method_note, *kind.inside,
    ]
    for number, chart in enumerate(charts[::3]):
        report = make_report(kind, chart, number, NOW)
        lines.extend(report.highlight.values())
        lines.extend(report.key_points)
    for line in lines:
        for exact in EXACT_SENTENCES:
            line = line.replace(exact, "")
        assert not ADVICE.search(line), line
        assert not PROMISE_OR_FEAR.search(line), line


def test_business_and_career_say_that_they_are_not_advice(chart, charts):
    for one in [chart, *charts]:
        business = create_report(
            find_report("business"), one, NOW, SampleWriter()
        )
        first = business.sections[0]
        assert first["heading"] == "What your chart leans towards"
        assert "not career or money advice" in first["paragraphs"][-1]
    career = create_report(CAREER, chart, NOW, SampleWriter())
    assert "not career or money advice" in career.sections[0]["paragraphs"][-1]


@each_report
def test_same_chart_gives_the_same_report(kind, chart):
    first = make_report(kind, chart, 0, NOW)
    assert make_report(kind, main_chart(), 0, NOW) == first


@each_report
def test_report_is_labelled_and_survives_saving(kind, chart):
    report = make_report(kind, chart, 0, NOW)
    assert report.is_sample and report.label == FIXED_LABEL
    assert "AI" not in FIXED_LABEL
    assert "No AI wrote them" in report.label_note
    assert report.words >= MINIMUM_WORDS
    assert report.made_in == "December 2026"
    assert Report.from_json(report.to_json()) == report


@each_report
def test_under_18_is_refused(kind):
    with pytest.raises(ValueError):
        make_report(kind, make_chart(2008, 12, 9, 9, 0), 0, NOW)
    make_report(kind, make_chart(2008, 12, 8, 9, 0), 0, NOW)


def test_age():
    born = datetime(2000, 2, 29).date()
    assert age_on(born, datetime(2018, 2, 28).date()) == 17
    assert age_on(born, datetime(2018, 3, 1).date()) == 18


def test_every_yoga_shows_how_common_it_is(chart):
    report = create_report(find_report("yogas"), chart, NOW, SampleWriter())
    tags = [item["tag"] for item in report.sections if item["tag"]]
    assert len(tags) == len(report.graphic["rows"]) == 8
    for tag in tags:
        assert tag.startswith("found in about ") and "% of charts" in tag


def test_popular_gajakesari_gets_a_note_only_when_it_is_alone(charts):
    kind = find_report("yogas")
    notes = 0
    for chart in charts:
        facts = kind.calculate(chart, NOW)
        text = json.dumps(kind.build_text(facts)["sections"])
        ids = [yoga["id"] for yoga in facts["yogas"]]
        if facts["popular_gajakesari"]:
            notes += 1
            assert "gajakesari" not in ids
            assert "popular" in text.lower()
    assert notes > 0


# --- What the AI service is told -------------------------------------------

class RecordingWriter(SampleWriter):
    """Gives the drafts back and keeps what it was told."""
    name, is_sample = "recording", False

    def write(self, system, brief, note, schema):
        self.told = json.dumps([system, brief, note, schema])
        return super().write(system, brief, note, schema)


@each_report
def test_ai_never_gets_birth_date_time_or_place(kind):
    writer = RecordingWriter()
    create_report(
        kind, make_chart(1998, 6, 1, 14, 37), NOW, writer,
        details_for(kind, 1),
    )
    # Places and numerology send nothing at all, so there is nothing to read.
    told = getattr(writer, "told", "")
    for private in (
        "1998", "14:37", "2:37", "17.385", "78.48", "Hyderabad", "Kolkata",
        "latitude", "born",
    ):
        assert private not in told


def test_prompt_states_the_product_rules():
    for rule in (
        "Death, illness", "accidents", "gemstones", "guaranteed",
        "Never add, guess or move one", "in exactly the same order",
        # Strict word checks that the model has to know about.
        "Do not mention health", 'never start a sentence with "Cancer"',
    ):
        assert rule in " ".join(SYSTEM_PROMPT.split())


# --- Checks on a rewritten section -----------------------------------------

REQUEST = {
    "heading": "Your best time",
    "draft": "June 2030 to November 2030 is favoured, with 62% support. "
             "Your Moon is in Karka (Cancer), and Jupiter rules the 7th. "
             "Both are read together, and neither of them decides alone.",
    "facts": ["Jupiter is strong (7 points)", "Gajakesari yoga"],
    "keep": [],
    "at_least_words": 1,
}


@pytest.mark.parametrize("text", [
    "This may bring the death of a relative.",
    "Watch out for illness.",
    "An accident is possible.",
    "Wear a yellow sapphire.",
    "A simple remedy will help.",
    "Do a PUJA on Friday.",
    "You have Mangal dosha.",
    "There is a risk of cancer.",
    "Your partner may fall ill or pass away early.",
    "Poor health may delay things.",
    "There may be a car crash.",
    "Cancer may affect your family.",
    "You are mangalik.",
    "Sapphires and rubies suit you.",
    "Wear Pukhraj on Thursday.",
    "Keep a fast on Thursdays.",
    "Chant Om Shukraya Namah.",
    "Consult an astrologer for a detailed reading.",
    "Success is guaranteed.",
    "You will definitely marry.",
    "You are destined for this.",
    "A divorce is possible.",
])
def test_forbidden_subjects_are_caught(text):
    """The sentence is added to a text that is fine without it."""
    problems = find_problems(f"{REQUEST['draft']} {text}", REQUEST)
    assert "forbidden word" in problems[0]


@pytest.mark.parametrize("text", [
    "It will happen in March 2051.",
    "By 2051 you will be settled.",
    "Good from August 2030 to September 2031.",
    "June 2030 to July 2030 is favoured.",
    "Most likely around December or August.",
    "Expect it on 14 February.",
    "It starts in May.",
    "Think of mid-'29.",
    "You will marry by age 31.",
    "It happens within two years.",
    "Good things come in the late 2030s.",
    "You have 63% support.",
    "Venus helps you.",
    "Shukra helps you.",
    "Your Moon is in Leo.",
    "Your Moon is in Simha.",
    "Jupiter rules the 8th.",
    "Jupiter rules the tenth house.",
    "You have the Hamsa yoga.",
    "Jupiter is exalted.",
    "Jupiter is retrograde.",
])
def test_invented_facts_are_caught(text):
    assert find_problems(f"{REQUEST['draft']} {text}", REQUEST)


@pytest.mark.parametrize("text", [
    "June 2030 – November 2030 stands out, with 62% support. Your Moon is in "
    "Karka (Cancer). Jupiter rules the seventh house.",
    "Between June 2030 and November 2030 you have sixty-two percent support. "
    "The Moon is in Karka (Cancer), while Jupiter is lord of the 7th.",
])
def test_other_words_for_the_same_facts_are_allowed(text):
    assert find_problems(text, REQUEST) == []


@pytest.mark.parametrize("text", [
    "They may work in hospitality.",
    "You may meet accidentally on a trip. Meet the deadline first.",
    "May you both march ahead. Things may move fast. A skilled pair.",
    "They may be a fast thinker. You may meet at a music recital.",
    "The sun came out and they walked on.",
])
def test_harmless_words_are_allowed(text):
    assert find_problems(f"{REQUEST['draft']} {text}", REQUEST) == []


def test_length_needed_words_and_empty_text():
    long = REQUEST | {"at_least_words": 50}
    assert find_problems(REQUEST["draft"], long) == [
        "it has 31 words and needs 50"
    ]
    keep = REQUEST | {"keep": ["stay open"]}
    assert find_problems(REQUEST["draft"], keep) == [
        'it must contain "stay open"'
    ]
    for nothing in (None, 5, [], " "):
        assert find_problems(nothing, REQUEST)


# --- Rewriting, trying again and falling back ------------------------------

class ScriptedWriter(SampleWriter):
    """Gives the drafts back, but spoils chosen sections in each round."""
    name, is_sample = "scripted", False

    def __init__(self, *rounds):
        self.rounds = list(rounds)
        self.notes = []
        self.asked = []

    def write(self, system, brief, note, schema):
        self.notes.append(note)
        self.asked.append(list(brief["sections"]))
        assert schema["required"] == list(brief["sections"])
        answer = super().write(system, brief, note, schema)
        spoiled = self.rounds.pop(0)
        for section_id in answer:
            if spoiled == "all" or section_id in spoiled:
                answer[section_id] += " Wear a ruby."
        return answer


def test_only_the_failed_section_is_asked_for_again(chart):
    writer = ScriptedWriter(["answer"], [])
    report = create_report(CAREER, chart, NOW, writer)
    assert writer.notes[0] is None
    assert "ruby" in writer.notes[1]
    assert writer.asked[1] == ["answer"]
    assert "ruby" not in report.to_json()
    assert report.label == AI_LABEL


def test_a_section_that_fails_twice_keeps_the_standard_wording(chart):
    report = create_report(
        CAREER, chart, NOW, ScriptedWriter(["answer"], ["answer"])
    )
    assert "ruby" not in report.to_json()
    first = report.sections[0]
    assert (first["id"], first["by_ai"]) == ("answer", False)
    assert first["heading"] in report.standard_headings
    # Tables and method notes are never given to the AI.
    written = [item["by_ai"] for item in report.sections]
    assert any(written)


def test_bad_text_is_never_delivered(chart):
    """If every section fails twice, the buyer gets the standard report."""
    writer = ScriptedWriter(*["all"] * ATTEMPTS)
    report = create_report(CAREER, chart, NOW, writer)
    assert writer.rounds == []
    assert report == create_report(CAREER, chart, NOW, SampleWriter())


@pytest.mark.parametrize("answer", [None, [], {}, {"answer": 5}, "text"])
def test_wrong_shape_gives_the_standard_report(chart, answer):
    class Broken(SampleWriter):
        name, is_sample = "broken", False

        def write(self, *_):
            return answer

    report = create_report(CAREER, chart, NOW, Broken())
    assert report == create_report(CAREER, chart, NOW, SampleWriter())


@each_report
def test_a_shorter_rewrite_still_leaves_enough_words(kind, charts):
    """If every section is cut to its limit, 5,000 words remain."""
    for number, chart in enumerate(charts[::4]):
        sections = build_text(kind, chart, number)["sections"]
        share = least_share(sections)
        total = 0
        for item in sections:
            words = section_words(item)
            if item["rewrite"]:
                request = build_request(item, share)
                draft_words = len(request["draft"].split())
                words += request["at_least_words"] - draft_words
            total += words
        assert total >= MINIMUM_WORDS


# --- Reports sold before the registry --------------------------------------

OLD_REPORT = {
    "first_month": "January 2027", "last_month": "December 2033",
    "main": {"from": "June 2030", "to": "November 2030", "offset": 41,
             "strength": "strong"},
    "second": {"from": "June 2031", "to": "November 2031", "offset": 53,
               "strength": "moderate"},
    "answer": {
        "headline": "June 2030 to November 2030 stands out",
        "answer": "First text.", "why": "Second text.",
        "meeting": "Third text.", "partner": "Fourth text.",
        "second_window": "Fifth text.", "until_then": "Sixth text.",
    },
    "writer": "sample", "is_sample": True,
}


def test_old_spouse_reports_still_open():
    report = Report.from_json(json.dumps(OLD_REPORT))
    assert report.report_id == "spouse"
    assert report.highlight["big"] == "June 2030 to November 2030"
    assert report.highlight["note"] == "Strong support in your chart"
    assert len(report.sections) == 6
    assert report.sections[0]["heading"] == OLD_REPORT["answer"]["headline"]
    assert report.label == FIXED_LABEL
    # The first version also saved the label.
    old = OLD_REPORT | {"label": AI_LABEL}
    assert Report.from_json(json.dumps(old)) == report


# --- Choosing and calling the writer ---------------------------------------

@pytest.mark.parametrize("switch, key", [
    (None, None), (None, "test-key"), ("", "test-key"), ("off", "test-key"),
    ("1", "test-key"), ("true", "test-key"), ("yes", "test-key"),
    ("on", None), ("on", "  "),
])
def test_ai_is_off_unless_both_settings_are_there(monkeypatch, switch, key):
    """A key alone must not start to cost money."""
    for name, value in (("AI_WRITING", switch), ("ANTHROPIC_API_KEY", key)):
        monkeypatch.delenv(name, raising=False)
        if value is not None:
            monkeypatch.setenv(name, value)
    assert writer_from_environment().is_sample


@pytest.mark.parametrize("switch", ["on", "ON", " On "])
def test_claude_with_the_switch_and_a_key(monkeypatch, switch):
    monkeypatch.setenv("AI_WRITING", switch)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.delenv("VAMA_MODEL", raising=False)
    writer = writer_from_environment()
    assert (writer.name, writer.is_sample) == (DEFAULT_MODEL, False)
    monkeypatch.setenv("VAMA_MODEL", "claude-opus-5-5")
    assert writer_from_environment().name == "claude-opus-5-5"


@pytest.fixture
def fake_api():
    """A local stand-in for the Claude API, used through the real SDK."""
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            size = int(self.headers["Content-Length"])
            server.requests.append(
                (self.path, dict(self.headers), json.loads(self.rfile.read(size)))
            )
            time.sleep(server.wait)
            status, body = server.reply
            data = json.dumps(body).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            try:
                self.end_headers()
                self.wfile.write(data)
            except OSError:
                pass  # the caller did not wait for the answer

        def log_message(self, *_):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    server.requests = []
    server.wait = 0  # seconds before the answer
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server
    server.shutdown()
    server.server_close()


@pytest.fixture(autouse=True)
def no_waiting(monkeypatch):
    monkeypatch.setattr("vama.writer.RETRY_SECONDS", 0)


def claude_writer(server):
    return ClaudeWriter("test-key", client=anthropic.Anthropic(
        api_key="test-key", max_retries=0,
        base_url=f"http://127.0.0.1:{server.server_port}",
    ))


def message(text, stop_reason="end_turn"):
    return {
        "id": "msg_test", "type": "message", "role": "assistant",
        "model": DEFAULT_MODEL, "stop_reason": stop_reason,
        "stop_sequence": None,
        "content": [
            {"type": "thinking", "thinking": "", "signature": "x"},
            {"type": "text", "text": text},
        ],
        "usage": {"input_tokens": 1200, "output_tokens": 900},
    }


def drafts(kind, chart) -> dict:
    """Gives {section id: draft} for the sections that the AI rewrites."""
    texts = {}
    for item in kind.build_text(kind.calculate(chart, NOW))["sections"]:
        if item["rewrite"]:
            texts[item["id"]] = "\n\n".join(item["paragraphs"])
    return texts


def test_claude_request_and_answer(fake_api, chart):
    good_answer = drafts(CAREER, chart)
    fake_api.reply = 200, message(json.dumps(good_answer))
    report = create_report(CAREER, chart, NOW, claude_writer(fake_api))
    assert not report.is_sample
    assert report.label == AI_LABEL
    assert report.writer == DEFAULT_MODEL
    for item in report.sections:
        assert item["by_ai"] == (item["id"] in good_answer)

    (path, headers, body), = fake_api.requests
    assert path.startswith("/v1/messages")
    assert body["model"] == DEFAULT_MODEL
    assert body["system"] == SYSTEM_PROMPT
    assert body["output_config"]["effort"] == "low"
    assert body["output_config"]["format"]["type"] == "json_schema"
    schema = body["output_config"]["format"]["schema"]
    assert schema["required"] == list(good_answer)
    told = json.loads(body["messages"][0]["content"])
    assert list(told["sections"]) == list(good_answer)


@pytest.mark.parametrize("reply", [
    (401, {"type": "error", "error": {"type": "authentication_error",
                                      "message": "invalid key"}}),
    (529, {"type": "error", "error": {"type": "overloaded_error",
                                      "message": "busy"}}),
    (200, message("", "refusal")),
    (200, message('{"headline": "cut', "max_tokens")),
    (200, message("not json")),
])
def test_claude_failures_give_the_standard_report(fake_api, chart, reply):
    """The writer raises ReportError, and create_report goes on without it."""
    fake_api.reply = reply
    with pytest.raises(ReportError):
        claude_writer(fake_api).write("system", {"sections": {}}, None, {})
    report = create_report(CAREER, chart, NOW, claude_writer(fake_api))
    assert report == create_report(CAREER, chart, NOW, SampleWriter())


@pytest.mark.parametrize("status, requests", [(529, 2), (429, 2), (401, 1)])
def test_only_passing_problems_are_retried_once(
    fake_api, status, requests
):
    fake_api.reply = status, {
        "type": "error", "error": {"type": "x", "message": "x"},
    }
    with pytest.raises(ReportError):
        claude_writer(fake_api).write("system", {"sections": {}}, None, {})
    assert len(fake_api.requests) == requests


def test_library_does_not_retry_by_itself():
    assert ClaudeWriter("test-key")._client.max_retries == 0


def test_unreachable_api_gives_the_standard_report(chart):
    client = anthropic.Anthropic(
        api_key="test-key", max_retries=0, base_url="http://127.0.0.1:9",
        timeout=timedelta(seconds=5).total_seconds(),
    )
    writer = ClaudeWriter("test-key", client=client)
    report = create_report(CAREER, chart, NOW, writer)
    assert report == create_report(CAREER, chart, NOW, SampleWriter())


def test_a_timeout_is_not_repeated(fake_api, chart):
    """A buyer who waited for the whole time must not wait for it twice."""
    fake_api.wait = 1
    fake_api.reply = 200, message("{}")
    client = anthropic.Anthropic(
        api_key="test-key", max_retries=0, timeout=0.2,
        base_url=f"http://127.0.0.1:{fake_api.server_port}",
    )
    writer = ClaudeWriter("test-key", client=client)
    with pytest.raises(ReportError):
        writer.write("system", {"sections": {}}, None, {})
    assert len(fake_api.requests) == 1
