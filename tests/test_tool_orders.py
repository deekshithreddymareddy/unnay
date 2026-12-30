"""The buttons that lead from a free result straight to the order page."""

import re
import sqlite3

import pytest
from flask.testing import FlaskClient
from test_free_tools import BIRTH, CHILD, LEAN, NOW, PARTNER, Site
from test_quick_checks import MARRY, MARS

from vama_web.orders import OrderStore

ORDER = "/order/from-tool"


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


def order_fields(page):
    """Takes a result page. Gives the hidden fields of its buy button."""
    form = re.search(
        rf'<form class="stack" method="post" action="{ORDER}">.*?</form>',
        page, re.DOTALL,
    )[0]
    return dict(re.findall(r'type="hidden" name="(\w+)" value="([^"]*)"',
                           form))


def saved_order(site, answer):
    """Takes the answer to the button. Gives the order it made."""
    assert answer.status_code == 303
    token = re.fullmatch(r"/order/([\w-]+)", answer.location)[1]
    return OrderStore(site.database).get(token, NOW)


@pytest.mark.parametrize("path, report", [
    (MARRY, "spouse"), (LEAN, "love"), (MARS, "milan"),
])
def test_one_press_opens_the_order(site, path, report):
    page = site.client.post(path, data=BIRTH).text
    fields = order_fields(page)
    assert fields["report"] == report
    answer = site.client.post(ORDER, data=fields)
    order = saved_order(site, answer)
    assert list(order.report_ids) == [report]
    assert not order.paid and order.extras == {}
    assert order.birth["local_time"] == "1995-06-01T14:30:00"
    # No kundli is made that nobody asked for.
    assert site.chart_count() == 0
    shown = site.client.get(answer.location).text
    assert "1 June 1995" in shown
    if report == "milan":
        assert f"{answer.location}/details/partner" in shown
    else:
        assert "Pay \u20b9" in shown


@pytest.mark.parametrize("side", ["bride", "groom"])
def test_guna_milan_takes_the_second_person_over(site, side):
    page = site.score(side).text
    fields = order_fields(page) | {"permission": "yes"}
    assert fields["buyer_is"] == side
    answer = site.client.post(ORDER, data=fields)
    order = saved_order(site, answer)
    assert order.extras["partner"]["buyer_is"] == side
    birth = order.extras["partner"]["birth"]
    assert birth["local_time"].startswith("1993-03-14T18:20")
    shown = site.client.get(answer.location).text
    assert "Pay \u20b9599" in shown  # MATCHING_PRICE
    # The written report counts the same points as the free score.
    points = re.search(r"([\d.]+) (?:of|out of) 36", page)[1]
    paid = site.client.post(f"{answer.location}/pay")
    done = site.client.post(paid.location, data={"result": "paid"})
    assert done.status_code in (302, 303)
    assert "Payment received" in site.client.get(answer.location).text
    site.client.post(f"{answer.location}/report")
    order = OrderStore(site.database).get(order.token, NOW)
    assert len(order.reports) == 1
    assert points in repr(order.reports[0])


def test_without_the_tick_the_order_page_asks(site):
    fields = order_fields(site.score().text)
    assert "permission" not in fields
    answer = site.client.post(ORDER, data=fields)
    assert saved_order(site, answer).extras == {}
    shown = site.client.get(answer.location).text
    assert f"{answer.location}/details/partner" in shown


def test_a_wrong_second_person_is_never_saved(site):
    fields = order_fields(site.score().text) | {"permission": "yes"}
    for change in ({"second_day": "99"}, {"second_year": "2015"},
                   {"buyer_is": "x"}):
        answer = site.client.post(ORDER, data=fields | change)
        assert saved_order(site, answer).extras == {}


def test_other_reports_take_no_second_person(site):
    fields = order_fields(site.score().text)
    fields |= {"permission": "yes", "report": "spouse"}
    answer = site.client.post(ORDER, data=fields)
    assert saved_order(site, answer).extras == {}


def test_changed_fields_make_no_order(site, database):
    good = BIRTH | {"report": "spouse"}
    young = site.client.post(ORDER, data=CHILD | {"report": "spouse"})
    assert young.status_code == 403
    broken = site.client.post(ORDER, data=good | {"hour": "44"})
    assert broken.status_code == 303
    assert broken.location == "/?report=spouse"
    for report in ("", "bundle", "any3", "nonsense"):
        answer = site.client.post(ORDER, data=good | {"report": report})
        assert answer.status_code == 404
    db = sqlite3.connect(database)
    assert db.execute("SELECT count(*) FROM orders").fetchone() == (0,)
    db.close()


def test_the_form_token_and_sales_are_needed(database):
    data = BIRTH | {"report": "spouse"}
    # The plain client sends no token, unlike the one in conftest.py.
    visitor = Site(database).app.test_client()
    assert FlaskClient.post(visitor, ORDER, data=data).status_code == 400
    closed = Site(database, PAYMENT_MODE="", PAYMENTS=None)
    assert closed.client.post(ORDER, data=data).status_code == 404
    assert ORDER not in closed.client.post(MARRY, data=BIRTH).text


def test_the_birth_details_of_the_partner_are_not_in_the_address(site):
    fields = order_fields(site.score().text) | {"permission": "yes"}
    answer = site.client.post(ORDER, data=fields)
    for value in (PARTNER["year"], PARTNER["place"], BIRTH["place"]):
        assert value not in answer.location
