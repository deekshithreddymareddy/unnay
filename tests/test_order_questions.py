"""The optional questions of the order page (see "asks" in base.py).

Until a report sets "asks" itself, these tests give the reports of QUESTIONS
their questions with a stand-in that records what calculate receives.
"""

import dataclasses
from datetime import datetime, timedelta, timezone
from html import unescape

import pytest
from test_extras import ListeningWriter, whole_database
from test_web_shop import ANSWERS, ReportMaker, Shop

import vama.reports
from vama.reports import REPORTS, find_report
from vama.reports.base import create_report, details_with_answers
from vama.writer import SampleWriter
from vama_web.cleanup import delete_old_charts
from vama_web.extras import (
    MOST_CITIES, MOST_SPELLINGS, QUESTIONS, answer_text, cities_by_country,
    details_for, read_extra, read_questions, report_details, summary,
)
from vama_web.orders import OrderStore
from vama_web.payments import TestPayments
from vama_web.places import default_index
from vama_web.samples import sample_chart
from vama_web.saved_charts import chart_from_birth

NOW = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
DUBAI, LONDON, SINGAPORE, TORONTO = "292223", "2643743", "1880252", "6167865"
PUNE = "1259229"
# The numerology report gets its two new answers inside its "numbers" form.
RECORDED_REPORTS = ("love", "milan", "places", "numerology")


def asked_by(report_id: str) -> tuple[str, ...]:
    """Takes a report id. Gives the questions that QUESTIONS gives it."""
    asks = []
    for question in QUESTIONS.values():
        if report_id in question.reports:
            asks.append(question.id)
    return tuple(asks)


def recording(kind, seen: list):
    """Takes a report type and a list. Gives a calculate that adds what it
    receives to the list and then works out the real facts."""
    takes_details = bool(kind.needs or kind.asks)

    def calculate(chart, now, details=None):
        """Records the details, then calls the real calculate. The free lines
        of found.py call it without details, and that is not an order."""
        if details is None:
            return kind.calculate(chart, now)
        seen.append((kind.id, details))
        if takes_details:
            return kind.calculate(chart, now, details)
        return kind.calculate(chart, now)

    return calculate


@pytest.fixture
def seen(monkeypatch):
    """Gives the reports of QUESTIONS their questions. Gives the list of
    (report id, details) that their calculate received."""
    seen = []
    kinds = []
    for kind in REPORTS:
        if kind.id in RECORDED_REPORTS:
            kind = dataclasses.replace(
                kind, asks=asked_by(kind.id) or kind.asks,
                calculate=recording(kind, seen),
            )
        kinds.append(kind)
    every = tuple(kinds) + vama.reports.SEPARATE_REPORTS
    monkeypatch.setattr(vama.reports, "EVERY_REPORT", every)
    return seen


@pytest.fixture
def shop(database, seen):
    """Gives the website with test payments and the questions in place."""
    return Shop(database, TestPayments())


@pytest.fixture
def maker(monkeypatch):
    """Gives control over how reports are written in this test."""
    maker = ReportMaker()
    monkeypatch.setattr("vama_web.shop.create_report", maker)
    return maker


def received(seen: list, report_id: str) -> dict:
    """Takes the recorded calls and a report id. Gives its last details."""
    for kind_id, details in reversed(seen):
        if kind_id == report_id:
            return details
    raise AssertionError(f"{report_id} was not calculated")


def read(source: dict, asked: list[str]):
    """Takes a sent form and the questions shown. Gives the read form."""
    return read_questions(source, asked, default_index())


def pay_and_write(shop: Shop, order: str) -> None:
    """Takes an order. Pays it and writes its reports."""
    shop.client.post(shop.start(order), data={"result": "paid"})
    shop.page(order)
    shop.client.post(f"{order}/report")


# --- The list of questions ---------------------------------------------------

def test_every_question_belongs_to_real_reports():
    ids = {kind.id for kind in REPORTS}
    for question in QUESTIONS.values():
        assert question.reports and set(question.reports) <= ids
        assert question.kind in ("choice", "cities", "town")
        assert (question.kind == "choice") == bool(question.choices)
        assert "name" not in question.label.lower()


def test_a_report_asks_only_listed_questions():
    """A report's "asks" and QUESTIONS must agree, so the order page never
    asks what the report does not use."""
    for kind in REPORTS:
        for question in kind.asks:
            assert question in QUESTIONS, (kind.id, question)
            assert kind.id in QUESTIONS[question].reports, (kind.id, question)


def test_the_city_list_has_all_our_cities():
    count = 0
    for _country, cities in cities_by_country():
        count += len(cities)
    assert count == 254


# --- Reading the answers -----------------------------------------------------

@pytest.mark.parametrize("question", ["status", "ordered_by"])
def test_each_choice_is_saved_and_empty_means_not_said(question):
    for value in QUESTIONS[question].choices:
        form = read({question: value}, [question])
        assert form.answers == {question: value}
    assert read({}, [question]).answers == {question: None}
    assert read({question: ""}, [question]).answers == {question: None}


@pytest.mark.parametrize("question, value", [
    ("status", "married"), ("status", "Single"), ("ordered_by", "priest"),
])
def test_an_unknown_choice_is_refused(question, value):
    form = read({question: value}, [question])
    assert form.answers is None and form.errors[question]


def test_questions_that_were_not_shown_are_not_read():
    form = read({"status": "single", "ordered_by": "family"}, ["status"])
    assert form.answers == {"status": "single"}


def test_cities_are_saved_by_id_without_repeats_or_empty_boxes():
    form = read({"cities": [DUBAI, "", DUBAI, LONDON]}, ["cities"])
    assert form.answers == {"cities": [DUBAI, LONDON]}
    assert read({"cities": ["", "", ""]}, ["cities"]).answers == {
        "cities": None,
    }
    assert answer_text("cities", [DUBAI, LONDON]) == (
        "Dubai, United Arab Emirates; London, United Kingdom"
    )


@pytest.mark.parametrize("cities", [
    ["123"], [DUBAI, "<b>"], [DUBAI, LONDON, SINGAPORE, TORONTO],
])
def test_unknown_or_too_many_cities_are_refused(cities):
    form = read({"cities": cities}, ["cities"])
    assert form.answers is None and form.errors["cities"]


def test_three_cities_are_the_most():
    assert MOST_CITIES == 3
    form = read({"cities": [DUBAI, LONDON, SINGAPORE]}, ["cities"])
    assert form.answers["cities"] == [DUBAI, LONDON, SINGAPORE]


def test_the_town_where_one_lives_is_saved_as_a_place():
    form = read({"place": PUNE}, ["lives_in"])
    town = form.answers["lives_in"]
    assert set(town) == {"latitude", "longitude", "zone", "label"}
    assert town["zone"] == "Asia/Kolkata" and "Pune" in town["label"]
    assert read({}, ["lives_in"]).answers == {"lives_in": None}


def test_an_unknown_town_is_refused():
    form = read({"place_text": "Qqqzzx"}, ["lives_in"])
    assert form.answers is None and form.errors["lives_in"]


def test_private_answers_are_not_shown_in_words_on_the_order_page():
    assert answer_text("status", "seeing", shown=False) == "Answered"
    assert answer_text("status", None, shown=False) == "Not answered"
    assert answer_text("ordered_by", "family", shown=False) == (
        "A parent or relative"
    )


# --- The name and its other spellings ------------------------------------------

def read_numbers(**changes):
    """Takes what is different from the usual numbers form. Gives it read."""
    return read_extra(
        "numbers", ANSWERS["numbers"] | changes, default_index(), NOW
    )


def test_a_business_name_and_other_spellings_are_saved():
    form = read_numbers(
        name_kind="business",
        spellings=["Aasha Rao", "", "asha rao", "AASHA  RAO", "Asha Raao"],
    )
    assert form.errors == {}
    assert form.answers["kind"] == "business"
    # The name itself and repeats are left out.
    assert form.answers["spellings"] == ["Aasha Rao", "Asha Raao"]
    text = summary("numbers", form.answers)
    assert "business" in text and "2 other spellings" in text


def test_without_a_choice_the_name_is_ones_own():
    form = read_numbers()
    assert form.answers["kind"] == "own" and form.answers["spellings"] == []


@pytest.mark.parametrize("changes, field", [
    ({"name_kind": "shop"}, "name_kind"),
    ({"spellings": ["Asa", "Ashaa", "Aasha", "Asha R", "Ashu"]}, "spellings"),
    ({"spellings": ["आशा"]}, "spellings"),
    ({"spellings": ["<b>Asha</b>"]}, "spellings"),
])
def test_wrong_name_answers_are_refused(changes, field):
    form = read_numbers(**changes)
    assert form.answers is None and form.errors[field]
    assert MOST_SPELLINGS == 4


def test_old_numbers_answers_still_work():
    """Answers saved before December 2026 have no kind and no spellings."""
    old = {"name": "Asha Rao", "phone": None, "house": ""}
    assert summary("numbers", old) == "Asha Rao"
    details = details_for("numbers", {"numbers": old})
    assert details["kind"] == "own" and details["spellings"] == []
    assert "kind" not in old


# --- From the answers to calculate ---------------------------------------------

def test_a_report_gets_only_its_own_answers_and_nothing_is_changed():
    kind = dataclasses.replace(find_report("places"), asks=("cities",))
    details = {"answers": {"cities": [DUBAI], "status": "single"}}
    given = details_with_answers(kind, details, None)
    assert given == {"answers": {"cities": [DUBAI]}}
    assert details == {"answers": {"cities": [DUBAI], "status": "single"}}
    assert details_with_answers(kind, None, None) == {"answers": {}}
    # Answers given on their own win over those inside the details.
    given = details_with_answers(kind, details, {"cities": [LONDON]})
    assert given["answers"] == {"cities": [LONDON]}


def test_report_details_adds_the_answers_only_for_reports_that_ask():
    extras = {"answers": {"status": "known"}}
    plain = find_report("spouse")
    assert report_details(plain, extras) is None
    asking = dataclasses.replace(find_report("love"), asks=("status",))
    assert report_details(asking, extras) == {"answers": {"status": "known"}}


def test_create_report_passes_the_answers_on(seen):
    chart = sample_chart()
    kind = vama.reports.find_report("love")
    create_report(
        kind, chart, NOW, SampleWriter(), None,
        {"status": "seeing", "cities": [DUBAI]},
    )
    assert received(seen, "love") == {"answers": {"status": "seeing"}}
    create_report(kind, chart, NOW, SampleWriter())
    assert received(seen, "love") == {"answers": {}}


def test_a_report_that_needs_details_still_needs_them(seen):
    chart = sample_chart()
    with pytest.raises(ValueError):
        create_report(
            vama.reports.find_report("milan"), chart, NOW, SampleWriter(),
            None, {"ordered_by": "family"},
        )


# --- The order page --------------------------------------------------------

def test_a_report_without_questions_has_no_question_page(shop):
    order = shop.order("spouse")
    assert "Optional: a few questions" not in shop.page(order)
    assert shop.client.get(f"{order}/questions").status_code == 404
    response = shop.client.post(f"{order}/questions", data={})
    assert response.status_code == 404


def test_a_question_is_saved_reloaded_and_reaches_calculate(shop, seen):
    order = shop.order("love")
    page = unescape(shop.page(order))
    assert "Optional: a few questions" in page
    assert f'href="{order}/questions"' in page
    assert "Not answered" in page
    form = unescape(shop.page(f"{order}/questions"))
    assert QUESTIONS["status"].label in form
    assert QUESTIONS["cities"].label not in form

    response = shop.client.post(f"{order}/questions", data={"status": "seeing"})
    assert response.status_code == 303
    assert response.location == f"{order}#pay"
    assert shop.saved(order).answers == {"status": "seeing"}
    page = unescape(shop.page(order))
    # A link to an order may be shared with the family.
    assert "Answered" in page
    assert QUESTIONS["status"].choices["seeing"] not in page

    pay_and_write(shop, order)
    assert shop.saved(order).is_done
    assert received(seen, "love")["answers"] == {"status": "seeing"}


def test_saved_answers_are_not_filled_in_again(shop):
    order = shop.order("love")
    shop.client.post(f"{order}/questions", data={"status": "known"})
    form = shop.page(f"{order}/questions")
    assert 'value="known" checked' not in form
    assert 'value="" checked' in form


def test_an_empty_answer_takes_out_the_earlier_one(shop):
    order = shop.order("love")
    shop.client.post(f"{order}/questions", data={"status": "known"})
    shop.client.post(f"{order}/questions", data={"status": ""})
    assert shop.saved(order).answers == {}


def test_an_order_without_answers_pays_and_writes_as_before(shop, seen):
    order = shop.order("love")
    assert "optional questions" in unescape(shop.page(order))
    pay_and_write(shop, order)
    assert shop.saved(order).is_done
    assert received(seen, "love") == {"answers": {}}


@pytest.mark.parametrize("data", [
    {"status": "maybe"}, {"status": "<script>"},
])
def test_bad_answers_are_not_saved(shop, data):
    order = shop.order("love")
    response = shop.client.post(f"{order}/questions", data=data)
    assert response.status_code == 400
    page = response.get_data(as_text=True)
    assert "Please fix the marked answers below." in page
    assert "has-error" in page
    assert shop.saved(order).answers == {}


def test_places_answers_reach_calculate(shop, seen):
    order = shop.order("places")
    form = unescape(shop.page(f"{order}/questions"))
    assert QUESTIONS["cities"].label in form
    assert QUESTIONS["lives_in"].label in form
    assert form.count('name="cities"') == MOST_CITIES
    assert "places.js" in form

    bad = shop.client.post(
        f"{order}/questions",
        data={"cities": [DUBAI, LONDON, SINGAPORE, TORONTO]},
    )
    assert bad.status_code == 400
    assert shop.saved(order).answers == {}
    # What was typed stays after a mistake.
    assert f'value="{DUBAI}" selected' in bad.get_data(as_text=True)

    response = shop.client.post(
        f"{order}/questions",
        data={"cities": [DUBAI, LONDON], "place": PUNE},
    )
    assert response.status_code == 303
    page = unescape(shop.page(order))
    assert "Dubai, United Arab Emirates; London, United Kingdom" in page
    pay_and_write(shop, order)
    answers = received(seen, "places")["answers"]
    assert answers["cities"] == [DUBAI, LONDON]
    assert answers["lives_in"]["zone"] == "Asia/Kolkata"


def test_who_orders_a_matching_report_reaches_calculate(shop, seen):
    order = shop.order("milan")
    shop.client.post(f"{order}/questions", data={"ordered_by": "family"})
    pay_and_write(shop, order)
    details = received(seen, "milan")
    assert details["answers"] == {"ordered_by": "family"}
    assert details["buyer_is"] == "bride" and "chart" in details


def test_name_kind_and_spellings_reach_calculate(shop, seen):
    order = shop.order("numerology")
    shop.client.post(
        f"{order}/details/numbers",
        data=ANSWERS["numbers"] | {
            "name_kind": "business", "spellings": ["Aasha Rao"],
        },
    )
    pay_and_write(shop, order)
    details = received(seen, "numerology")
    assert details["kind"] == "business"
    assert details["spellings"] == ["Aasha Rao"]
    assert details["answers"] == {}


def test_the_numbers_form_keeps_typed_spellings_after_a_mistake(shop):
    order = shop.order("numerology")
    response = shop.client.post(
        f"{order}/details/numbers",
        data=ANSWERS["numbers"] | {
            "numbers_name": "", "spellings": ["Aasha Rao"],
        },
    )
    assert response.status_code == 400
    assert 'value="Aasha Rao"' in response.get_data(as_text=True)


def test_a_bundle_asks_each_question_once(shop):
    order = shop.order("bundle")
    page = unescape(shop.page(order))
    form = unescape(shop.page(f"{order}/questions"))
    for question in QUESTIONS.values():
        assert page.count(question.label) == 1, question.id
        assert form.count(f"<legend>{question.label}</legend>") + form.count(
            f'<label for="place-text">{question.label}</label>'
        ) == 1, question.id


def test_answers_change_until_the_report_is_written(shop, seen, maker):
    order = shop.order("love")
    path = f"{order}/questions"
    shop.client.post(path, data={"status": "single"})
    shop.client.post(path, data={"status": "known"})
    assert shop.saved(order).answers == {"status": "known"}
    pay_and_write(shop, order)
    written = shop.saved(order)
    assert written.is_done

    # From now on the form only leads back, and nothing changes.
    assert shop.client.get(path).location == order
    shop.client.post(path, data={"status": "single"})
    assert shop.saved(order).answers == {"status": "known"}
    assert "Optional: a few questions" not in shop.page(order)


def test_in_a_bundle_answers_of_written_reports_stay(shop, seen, maker):
    """Love and places are written at once; milan waits for the partner."""
    order = shop.paid_order("bundle")
    shop.client.post(
        f"{order}/questions",
        data={"status": "seeing", "cities": [DUBAI]},
    )
    shop.client.post(f"{order}/report")
    saved = shop.saved(order)
    assert saved.open_questions == ["ordered_by"]
    form = unescape(shop.page(f"{order}/questions"))
    assert QUESTIONS["status"].label not in form
    shop.client.post(f"{order}/questions", data={"ordered_by": "couple"})
    assert shop.saved(order).answers == {
        "status": "seeing", "cities": [DUBAI], "ordered_by": "couple",
    }


def test_a_change_while_reports_are_written_is_asked_again(shop, maker):
    order = shop.paid_order("bundle")
    store = OrderStore(shop.database)
    claimed = shop.now
    assert store.claim_writing(shop.saved(order), claimed)
    response = shop.client.post(
        f"{order}/questions", data={"status": "single"}
    )
    assert response.status_code == 409
    page = response.get_data(as_text=True)
    assert "being written right now" in page
    assert 'value="single" checked' in page
    assert shop.saved(order).answers == {}

    store.finish_writing(shop.saved(order), claimed)
    response = shop.client.post(
        f"{order}/questions", data={"status": "single"}
    )
    assert response.status_code == 303


# --- Privacy ---------------------------------------------------------------

def test_answers_are_saved_only_with_the_order(shop):
    order = shop.order("places")
    shop.client.post(f"{order}/questions", data={"cities": [TORONTO]})
    rows = []
    for line in whole_database(shop.database).splitlines():
        if TORONTO in line:
            rows.append(line)
    assert len(rows) == 1
    assert "orders" in rows[0]


def test_answers_of_unpaid_orders_are_deleted_after_30_days(shop):
    order = shop.order("love")
    shop.client.post(f"{order}/questions", data={"status": "seeing"})
    shop.now += timedelta(days=31)
    delete_old_charts(shop.database, shop.now)
    assert shop.saved(order).answers == {}


def test_the_privacy_page_lists_the_new_answers(shop):
    page = unescape(shop.page("/privacy"))
    for words in (
        "whether you are seeing someone now",
        "a parent or relative is ordering it",
        "up to three cities you are thinking about",
        "the town where you live now",
        "up to four other spellings",
        "your answers to the optional questions",
        "deleted with it",
    ):
        assert words in page, words
    # The reports are named as the shop names them, so a new title follows.
    for question in QUESTIONS.values():
        for report_id in question.reports:
            assert find_report(report_id).title in page, report_id


def test_the_ai_never_sees_the_answers(seen):
    """For every report that asks something: the text sent to the AI is the
    same whatever was answered. Answers may only choose fixed wording.

    The seen fixture gives the reports of QUESTIONS their questions, so this
    test checks them even before a report sets its own "asks".
    """
    chart = sample_chart()
    partner = chart_from_birth(
        read_extra("partner", ANSWERS["partner"], default_index(), NOW)
        .answers["birth"]
    )
    needs = {
        "partner": {"chart": partner, "buyer_is": "bride"},
        "numbers": details_for("numbers", {"numbers": read_extra(
            "numbers", ANSWERS["numbers"], default_index(), NOW
        ).answers}),
    }
    variants = {
        "cities": [[DUBAI, LONDON]],
        "lives_in": [read({"place": PUNE}, ["lives_in"]).answers["lives_in"]],
    }
    for question in QUESTIONS.values():
        if question.choices:
            variants[question.id] = list(question.choices)
    checked = []
    for kind in vama.reports.REPORTS:
        if not kind.asks:
            continue
        checked.append(kind.id)
        details = needs.get(kind.needs)
        empty = ListeningWriter()
        create_report(kind, chart, NOW, empty, details, {})
        for question in kind.asks:
            for value in variants[question]:
                writer = ListeningWriter()
                create_report(
                    kind, chart, NOW, writer, details, {question: value}
                )
                assert writer.sent == empty.sent, (kind.id, question, value)
    assert set(checked) >= {"love", "milan", "places"}


def test_the_ai_never_sees_the_name_kind_or_the_spellings():
    """The numerology report is never sent to an AI service, whatever kind
    of name and other spellings were given, and neither is the places
    report, which holds the cities and the town where one lives."""
    chart = sample_chart()
    for changes in ({}, {
        "name_kind": "business", "spellings": ["Aasha Rao", "Asha Raao"],
    }):
        answers = read_extra(
            "numbers", ANSWERS["numbers"] | changes, default_index(), NOW
        ).answers
        writer = ListeningWriter()
        create_report(
            find_report("numerology"), chart, NOW, writer,
            details_for("numbers", {"numbers": answers}),
        )
        assert writer.sent == "", changes
    real_places = find_report("places")
    places = dataclasses.replace(
        real_places, asks=asked_by("places"),
        calculate=recording(real_places, []),
    )
    writer = ListeningWriter()
    create_report(
        places, chart, NOW, writer, None,
        {
            "cities": [DUBAI, LONDON],
            "lives_in": read({"place": PUNE}, ["lives_in"]).answers["lives_in"],
        },
    )
    assert writer.sent == ""
