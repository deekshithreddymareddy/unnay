"""The extra answers: a partner, an occasion, or a name with numbers."""

import re
import sqlite3
from datetime import datetime, timedelta, timezone
from html import unescape

import pytest
from test_web_shop import ANSWERS, CountingWriter, ReportMaker, Shop

from vama.muhurta import ACTIVITIES, MEDICAL_NOTE
from vama.reports import REPORTS
from vama_web.cleanup import delete_old_charts
from vama_web.extras import (
    MEDICAL, NEEDS, PERMISSION, read_extra, read_phone, summary,
)
from vama_web.payments import TestPayments
from vama_web.orders import OrderStore
from vama_web.places import default_index

NOW = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
PARTNER = ANSWERS["partner"]
OCCASION = ANSWERS["occasion"]
NUMBERS = ANSWERS["numbers"]
WITH_NEEDS = [kind for kind in REPORTS if kind.needs]
each_need = pytest.mark.parametrize("need", list(NEEDS))


def read(need: str, **changes):
    """Takes a kind of answer and what is different. Gives the read form."""
    return read_extra(need, ANSWERS[need] | changes, default_index(), NOW)


@pytest.fixture
def shop(database):
    """Gives the website with an empty database and test payments."""
    return Shop(database, TestPayments())


@pytest.fixture
def maker(monkeypatch):
    """Gives control over how reports are written in this test."""
    maker = ReportMaker()
    monkeypatch.setattr("vama_web.shop.create_report", maker)
    return maker


def whole_database(path) -> str:
    """Takes a database file. Gives everything in it as one text."""
    with sqlite3.connect(path) as db:
        text = "\n".join(db.iterdump())
    db.close()
    return text


# --- Reading the forms -----------------------------------------------------

@each_need
def test_complete_answers_are_accepted(need):
    form = read(need)
    assert form.errors == {}
    assert form.answers is not None
    assert summary(need, form.answers)


def test_partner_answers_hold_no_name_and_no_more_than_needed():
    answers = read("partner").answers
    assert set(answers) == {"birth", "buyer_is"}
    assert answers["buyer_is"] == "bride"
    assert "name" not in answers["birth"]


@pytest.mark.parametrize("changes, field", [
    ({"permission": ""}, "permission"),
    ({"permission": "no"}, "permission"),
    ({"buyer_is": ""}, "side"),
    ({"buyer_is": "priest"}, "side"),
    ({"year": "2010"}, "date"),
    ({"day": "31", "month": "2"}, "date"),
    ({"hour": ""}, "time"),
    ({"place": ""}, "place"),
])
def test_wrong_partner_answers_are_not_saved(changes, field):
    form = read("partner", **changes)
    assert form.answers is None
    assert field in form.errors


def test_partner_has_to_be_18_on_this_very_day():
    """The 18th birthday is the first day that counts."""
    birthday = read("partner", day="7", month="12", year="2008")
    day_before = read("partner", day="8", month="12", year="2008")
    assert birthday.answers is not None
    assert "18 or older" in day_before.errors["date"]


@pytest.mark.parametrize("activity", list(ACTIVITIES))
def test_every_occasion_can_be_chosen(activity):
    answers = read("occasion", activity=activity).answers
    assert answers["activity"] == activity
    assert answers["zone"] == "Asia/Kolkata"


def test_medical_dates_are_never_searched():
    form = read("occasion", activity=MEDICAL)
    assert form.answers is None
    assert form.errors["activity"] == MEDICAL_NOTE
    assert "Please follow your doctor's timing" in MEDICAL_NOTE
    assert MEDICAL not in ACTIVITIES


@pytest.mark.parametrize("activity", ["", "surgery", "stock"])
def test_unknown_occasion_is_refused(activity):
    assert read("occasion", activity=activity).answers is None


@pytest.mark.parametrize("typed", [
    "9876543210", "+91 98765 43210", "09876543210", "0091-98765-43210",
    "(98765) 43210",
])
def test_one_phone_number_in_many_spellings(typed):
    """The digits of India's country code are the same for everyone."""
    kept, problem = read_phone(typed)
    assert problem == ""
    assert kept == {"total": 45, "last": "10"}


@pytest.mark.parametrize("typed", [
    "12345", "1234567890123456", "98765abcde", "0000000000", "+44 7911 123",
])
def test_wrong_phone_numbers_are_refused(typed):
    kept, problem = read_phone(typed)
    assert kept is None and problem


def test_digits_of_other_scripts_count_too():
    assert read_phone("९८७६५४३२१०") == ({"total": 45, "last": "10"}, "")


@pytest.mark.parametrize("house", ["Rose Villa", "0", "1" * 31])
def test_a_house_without_a_number_to_add_is_refused(house):
    form = read("numbers", house=house)
    assert form.answers is None and form.errors["house"]


def test_phone_and_house_are_optional():
    answers = read("numbers", phone="", house="").answers
    assert answers["phone"] is None and answers["house"] == ""


@pytest.mark.parametrize("name", ["", "   ", "'", "आशा", "<b>Asha</b>"])
def test_a_name_without_english_letters_is_refused(name):
    form = read("numbers", numbers_name=name)
    assert form.answers is None
    assert form.errors["numbers_name"]


@pytest.mark.parametrize("name, words", [
    ("Rao & Sons", "letters, spaces, dots"), ("Studio 24", "without numbers"),
    ("x" * 41, "at most"), ("Asha." + " ." * 20 + "Rao", "to 40 letters"),
])
def test_the_error_says_what_is_wrong_with_a_name(name, words):
    problem = read("numbers", numbers_name=name).errors["numbers_name"]
    assert words in problem
    # The name is needed here, unlike the name on a report.
    assert "empty" not in problem


# --- Buying a report that needs more ---------------------------------------

def test_three_kinds_of_reports_ask_for_more():
    needs = {}
    for kind in WITH_NEEDS:
        needs[kind.id] = kind.needs
    assert needs == {
        "milan": "partner", "harmony": "partner", "muhurta": "occasion",
        "numerology": "numbers",
    }


@pytest.mark.parametrize("kind", WITH_NEEDS, ids=lambda kind: kind.id)
def test_a_single_report_is_paid_only_after_its_answers(shop, kind):
    order = shop.order(kind.id)
    form = f"{order}/details/{kind.needs}"
    page = unescape(shop.page(order))
    assert NEEDS[kind.needs].button in page
    assert f'href="{form}"' in page

    # Someone who sends the payment form anyway gets no payment.
    response = shop.client.post(f"{order}/pay", data={"name": "Asha"})
    assert response.status_code == 400
    assert not shop.payments.return_urls
    assert shop.saved(order).name == "Asha"

    response = shop.client.post(form, data=ANSWERS[kind.needs])
    assert response.status_code == 303
    assert response.location == f"{order}#pay"
    saved = shop.saved(order)
    assert saved.open_needs == []
    page = unescape(shop.page(order))
    assert summary(kind.needs, saved.extras[kind.needs]) in page

    shop.client.post(shop.start(order), data={"result": "paid"})
    shop.page(order)
    shop.client.post(f"{order}/report")
    assert shop.saved(order).is_done
    assert kind.title in unescape(shop.page(order))


@each_need
def test_typed_answers_stay_after_a_mistake(shop, need):
    kind = [one for one in WITH_NEEDS if one.needs == need][0]
    order = shop.order(kind.id)
    wrong = {"place": "", "numbers_name": "", "activity": ""}
    response = shop.client.post(
        f"{order}/details/{need}", data=ANSWERS[need] | wrong
    )
    assert response.status_code == 400
    page = response.get_data(as_text=True)
    assert "Please fix the marked details below." in page
    assert 'aria-invalid="true"' in page
    assert shop.saved(order).extras == {}
    if need == "partner":
        assert 'value="1993"' in page
        assert PERMISSION in unescape(page)
    if need == "numbers":
        assert 'value="12-4"' in page


def test_a_wedding_can_have_the_birth_star_of_the_other_person(shop):
    wedding = OCCASION | {"activity": "wedding", "partner_star": "hasta-2"}
    order = shop.order("muhurta")
    form = unescape(shop.page(f"{order}/details/occasion"))
    assert "Only for a wedding: the other person's birth star" in form
    shop.client.post(f"{order}/details/occasion", data=wedding)
    assert "also for the birth star Hasta, pada 2" in shop.page(order)
    shop.client.post(shop.start(order), data={"result": "paid"})
    shop.page(order)
    shop.client.post(f"{order}/report")
    page = unescape(shop.page(order))
    assert "Twelve months of dates for both of you" in page

    # Any other occasion leaves the star out, and an invented one is refused.
    assert "partner_star" not in read(
        "occasion", partner_star="hasta-2").answers
    wrong = read("occasion", activity="wedding", partner_star="hasta-5")
    assert wrong.answers is None and "partner_star" in wrong.errors
    # Without a star the report is written all the same.
    assert "partner_star" not in read(
        "occasion", activity="wedding", partner_star="").answers


def test_the_doctor_sentence_is_on_the_page(shop):
    order = shop.order("muhurta")
    response = shop.client.post(
        f"{order}/details/occasion", data=OCCASION | {"activity": MEDICAL}
    )
    assert response.status_code == 400
    page = unescape(response.get_data(as_text=True))
    assert "Please follow your doctor's timing." in page


def test_answers_that_an_order_does_not_need_have_no_page(shop):
    order = shop.order("spouse")
    for need in (*NEEDS, "other"):
        path = f"{order}/details/{need}"
        assert shop.client.get(path).status_code == 404
        data = ANSWERS.get(need, {})
        assert shop.client.post(path, data=data).status_code == 404
    unknown = f"/order/{'x' * 32}/details/partner"
    assert shop.client.get(unknown).status_code == 404


def test_saved_answers_are_not_filled_in_again(shop):
    """A link to an order may be shared with the family."""
    order = shop.order("milan")
    path = f"{order}/details/partner"
    shop.client.post(path, data=PARTNER)
    page = shop.page(path)
    assert "1993" not in page
    assert "checked" not in page


def test_answers_change_until_the_report_is_written(shop):
    order = shop.order("numerology")
    path = f"{order}/details/numbers"
    shop.client.post(path, data=NUMBERS)
    shop.client.post(path, data=NUMBERS | {"numbers_name": "Aasha Rao"})
    assert shop.saved(order).extras["numbers"]["name"] == "Aasha Rao"
    shop.client.post(shop.start(order), data={"result": "paid"})
    shop.page(order)
    shop.client.post(path, data=NUMBERS | {"numbers_name": "Ashaa Rao"})
    shop.client.post(f"{order}/report")
    written = shop.saved(order)

    # From now on the form only leads back.
    assert shop.client.get(path).location == order
    shop.client.post(path, data=NUMBERS)
    assert shop.saved(order).extras["numbers"]["name"] == "Ashaa Rao"
    assert shop.saved(order).reports == written.reports


# --- The bundle ------------------------------------------------------------

def test_a_bundle_is_paid_first_and_answered_later(shop, maker):
    order = shop.paid_order("bundle")
    page = unescape(shop.page(order))
    for need in NEEDS.values():
        assert need.button in page

    shop.client.post(f"{order}/report")
    without = [kind.id for kind in REPORTS if not kind.needs]
    assert maker.made == without
    saved = shop.saved(order)
    assert not saved.is_done and saved.ready_to_write == []

    # Asking again writes nothing, and it is not counted as a failed try.
    tries = saved.tries
    shop.client.post(f"{order}/report")
    assert maker.made == without
    assert shop.saved(order).tries == tries

    shop.client.post(f"{order}/details/partner", data=PARTNER)
    shop.client.post(f"{order}/report")
    assert maker.made == without + ["milan", "harmony"]
    for need in ("occasion", "numbers"):
        shop.client.post(f"{order}/details/{need}", data=ANSWERS[need])
    shop.client.post(f"{order}/report")
    saved = shop.saved(order)
    assert saved.is_done
    assert [report.report_id for report in saved.reports] == [
        kind.id for kind in REPORTS
    ]


def test_a_first_answer_is_kept_while_reports_are_written(shop, maker):
    """A bundle can take minutes. An answer sent meanwhile is not lost."""
    order = shop.paid_order("bundle")
    store = OrderStore(shop.database)
    claimed = shop.now
    assert store.claim_writing(shop.saved(order), claimed)
    assert shop.saved(order).writing
    response = shop.client.post(f"{order}/details/partner", data=PARTNER)
    assert response.status_code == 303
    assert "partner" in shop.saved(order).extras

    # Once that writing is over, the reports that needed it are written too.
    store.finish_writing(shop.saved(order), claimed)
    shop.client.post(f"{order}/report")
    assert "milan" in maker.made and "harmony" in maker.made


def test_a_change_while_reports_are_written_is_asked_again(shop, maker):
    """The writer may be using the saved answer, so it is not changed now.

    The buyer is told so, and keeps what was typed.
    """
    order = shop.paid_order("bundle")
    path = f"{order}/details/partner"
    shop.client.post(path, data=PARTNER)
    before = shop.saved(order).extras
    store = OrderStore(shop.database)
    claimed = shop.now
    assert store.claim_writing(shop.saved(order), claimed)

    response = shop.client.post(path, data=PARTNER | {"year": "1994"})
    assert response.status_code == 409
    page = response.get_data(as_text=True)
    assert "being written right now" in page
    assert "Nothing was saved" in page
    assert 'value="1994"' in page
    assert shop.saved(order).extras == before
    assert "being written right now" in shop.page(path)

    # Afterwards it can be changed as before.
    store.finish_writing(shop.saved(order), claimed)
    response = shop.client.post(path, data=PARTNER | {"year": "1994"})
    assert response.status_code == 303
    assert shop.saved(order).extras != before


def test_late_answers_open_an_order_that_had_failed_often(shop, maker):
    """Failed tries with other reports must not block the new ones."""
    order = shop.paid_order("bundle")
    maker.error, maker.fail_on = KeyError("bug"), "spouse"
    for _ in range(4):
        shop.client.post(f"{order}/report")
    maker.error = None
    shop.client.post(f"{order}/details/partner", data=PARTNER)
    assert shop.saved(order).can_try
    shop.client.post(f"{order}/report")
    assert "milan" in maker.made


# --- Privacy ---------------------------------------------------------------

def test_the_phone_number_is_nowhere_in_the_database(shop):
    order = shop.order("numerology")
    shop.client.post(f"{order}/details/numbers", data=NUMBERS)
    text = whole_database(shop.database)
    assert "Asha Rao" in text
    for part in ("9876543210", "98765", "43210"):
        assert part not in text


def test_the_partner_is_saved_only_with_the_order(shop):
    order = shop.order("milan")
    shop.client.post(f"{order}/details/partner", data=PARTNER)
    rows = []
    for line in whole_database(shop.database).splitlines():
        if "1993-03-14" in line:
            rows.append(line)
    assert len(rows) == 1
    assert rows[0].startswith('INSERT INTO "orders"') or (
        rows[0].startswith("INSERT INTO orders")
    )


class ListeningWriter(CountingWriter):
    """Keeps everything that would be sent to an AI service."""

    def __init__(self):
        super().__init__()
        self.sent = ""

    def write(self, system, brief, note, schema):
        self.sent += f"{system}\n{brief}\n{note}\n{schema}\n"
        return super().write(system, brief, note, schema)


@pytest.mark.parametrize("kind", WITH_NEEDS, ids=lambda kind: kind.id)
def test_the_ai_never_sees_the_answers_themselves(database, kind):
    shop = Shop(database, TestPayments(), ListeningWriter())
    order = shop.order(kind.id)
    shop.client.post(
        f"{order}/details/{kind.needs}", data=ANSWERS[kind.needs]
    )
    shop.client.post(shop.start(order), data={"result": "paid"})
    shop.page(order)
    shop.client.post(f"{order}/report")
    assert shop.saved(order).is_done
    # The numerology report keeps its standard wording, so it sends nothing.
    if kind.id == "numerology":
        assert shop.writer.sent == ""
    else:
        assert shop.writer.sent
    for private in (
        "1993", "1995", "14 March", "1 June", "Pune", "Hyderabad", "18.5",
        "17.38", "6:20", "2:30", "98765", "Asha", "Rao", "12-4",
    ):
        assert private not in shop.writer.sent, private


def test_answers_of_unpaid_orders_are_deleted_after_30_days(shop):
    unpaid = shop.order("milan")
    shop.client.post(f"{unpaid}/details/partner", data=PARTNER)
    paid = shop.order("milan")
    shop.client.post(f"{paid}/details/partner", data=PARTNER)
    shop.client.post(shop.start(paid), data={"result": "paid"})
    shop.page(paid)

    shop.now += timedelta(days=29)
    delete_old_charts(shop.database, shop.now)
    assert shop.saved(unpaid).extras

    shop.now += timedelta(days=2)
    delete_old_charts(shop.database, shop.now)
    assert shop.saved(unpaid).extras == {}
    assert shop.saved(unpaid).birth  # the order itself stays
    assert shop.saved(paid).extras


def test_answers_stay_while_a_payment_is_under_way(shop, maker):
    """A single report cannot be written without its answers."""
    order = shop.order("milan")
    shop.client.post(f"{order}/details/partner", data=PARTNER)
    checkout = shop.start(order)  # the payment page stays open

    shop.now += timedelta(days=31)
    delete_old_charts(shop.database, shop.now)
    assert shop.saved(order).extras

    shop.client.post(checkout, data={"result": "paid"})
    shop.page(order)
    shop.client.post(f"{order}/report")
    assert shop.saved(order).is_done
    assert maker.made == ["milan"]


@pytest.mark.parametrize("first, second", [
    ("groom", "bride"), ("bride", "groom"),
])
def test_the_order_page_says_who_is_counted_as_what(shop, first, second):
    """Some of the 36 points depend on the side, so a wrong tap has to be
    seen before the payment."""
    order = shop.order("milan")
    answers = {**ANSWERS["partner"], "buyer_is": first}
    shop.client.post(f"{order}/details/partner", data=answers)
    assert f", counted as the {second}." in unescape(shop.page(order))


def found_lines(page: str) -> list[str]:
    """Takes a page. Gives its lines "Your chart" (see found.py)."""
    return re.findall(r'class="found"><strong>Your chart</strong> ([^<]+)<',
                      page)


def test_the_order_page_repeats_the_line_about_the_chart(shop):
    """What made someone choose the report also stands where they pay. Once
    the second person is known, the line about all stars is left out."""
    order = shop.order("spouse")
    [line] = found_lines(shop.page(order))
    assert line in found_lines(shop.page(shop.kundli()))
    assert not found_lines(shop.page(shop.paid_order("spouse")))

    match = shop.order("milan")
    assert len(found_lines(shop.page(match))) == 1
    shop.answer(match)
    assert not found_lines(shop.page(match))
    assert len(found_lines(shop.page(shop.order("bundle")))) >= 7
