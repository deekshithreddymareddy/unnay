"""An address that is almost right leads to the page that was meant."""

import pytest

from vama_web import create_app


@pytest.fixture
def client(tmp_path):
    """Gives a visitor of a site with an empty database."""
    return create_app({
        "TESTING": True, "ORDERS_DB": tmp_path / "orders.db",
        "PAYMENT_MODE": "test",
    }).test_client()


@pytest.mark.parametrize("typed, meant", [
    ("/panchang/", "/panchang"), ("/Panchang", "/panchang"),
    ("/panchang/Delhi", "/panchang/delhi"), ("/about.", "/about"),
    ("/rashifal/today)", "/rashifal/today"),
    ("/order/aB_c-", None), ("/order/aB_c.", "/order/aB_c"),
    ("/kundli/aB_c.", "/kundli/aB_c"),
    ("/order/aB_c/report.pdf,", "/order/aB_c/report.pdf"),
    ("/Panchang/?ref=PRIYA", "/panchang?ref=PRIYA"),
    ("/no-such-page/", None), ("/order/aB_c", None), ("/.", None),
])
def test_where_it_leads(client, typed, meant):
    answer = client.get(typed)
    if meant is None:
        assert answer.status_code == 404
    else:
        assert answer.status_code == 302
        assert answer.headers["Location"] == meant


def test_it_never_leads_to_another_site(client):
    for path in ("/\\evil.com/", "/%2F%2Fevil.com/", "/Evil.com/."):
        assert client.get(path).status_code == 404


def test_a_form_is_not_sent_on(client):
    answer = client.post("/Kundli/", headers={"Sec-Fetch-Site": "same-origin"})
    assert answer.status_code == 404
