"""The program that looks at the public site from outside
(scripts/check_site.py), tried on a real server on this computer."""

import threading

import pytest
from werkzeug.serving import make_server

from scripts import check_site as check
from vama.writer import SampleWriter
from vama_web import create_app
from vama_web.business import Business
from vama_web.payments import ManualLink, TestPayments


@pytest.fixture
def site(database):
    """Gives a function that starts the site and gives its address."""
    servers = []

    def start(**settings) -> str:
        """Takes settings of the app. Gives the address of the site."""
        server = make_server("127.0.0.1", 0, None, threaded=True)
        address = f"http://127.0.0.1:{server.server_port}"
        server.app = create_app({
            "TESTING": True, "ORDERS_DB": database, "SITE_URL": address,
            "WRITER": SampleWriter(), "CONTACT": "help@example.com",
            "BUSINESS": Business("Asha Example", "1 Test Street, Pune"),
        } | settings)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        servers.append(server)
        return address

    yield start
    for server in servers:
        server.shutdown()


@pytest.fixture(autouse=True)
def fewer_pages(monkeypatch):
    """Five pages of the sitemap are enough here."""
    monkeypatch.setattr(check, "PAGES_TO_TRY", 5)


def said(found, state) -> str:
    """Gives all findings of one kind as one text."""
    return " ".join(text for kind, text in found.lines if kind == state)


def test_a_site_that_sells_has_nothing_to_fix(site, monkeypatch):
    monkeypatch.setenv("VAMA_OWNER_KEY", "3f9c" + "0a17be52d4" * 6)
    address = site(
        PAYMENTS=ManualLink("https://pay.example/shop"),
        PAYMENT_MODE="manual_link",
    )
    found = check.check_site(address + "/", with_order=True)
    assert found.to_fix == 0, said(found, check.FIX)
    good = said(found, check.OK)
    assert 'with the button "Pay ₹699"' in good
    assert "The owner's page is closed" in good
    assert "5 pages picked at random open" in good


def test_a_site_before_the_payments_are_on(site, capsys):
    address = site(PAYMENTS=None)
    assert check.main([address]) == 0
    printed = capsys.readouterr().out
    assert "LOOK Nothing is on sale yet" in printed
    assert "Nothing to fix." in printed


def test_mistakes_are_named_with_what_to_do(site, capsys):
    address = site(
        PAYMENTS=TestPayments(), PAYMENT_MODE="test", CONTACT="",
        SITE_URL="https://old.example", BUSINESS=Business(),
    )
    assert check.main([address]) == 1
    printed = capsys.readouterr().out
    assert "FIX  The site is in test mode" in printed
    assert "Set VAMA_CONTACT." in printed
    assert "does not say who sells here" in printed
    assert "LOOK The yearly dark-pattern certificate" in printed
    assert printed.count(f"Set SITE_URL to {address}.") == 2
    assert "5 to fix." in printed


def test_a_site_that_does_not_answer():
    found = check.check_site("http://127.0.0.1:9")
    assert found.to_fix == 1
    assert "The first page does not open" in said(found, check.FIX)


def test_open_files_and_broken_pages_are_found(site, monkeypatch):
    address = site(PAYMENTS=None)
    real = check.Visitor.open

    def broken(self, path, form=None):
        """Answers as a site whose settings are open and kundli is not."""
        answer = real(self, path, form)
        if path == "/.env":
            answer.status = 200
        if path == "/kundli" or "/learn" in path:
            answer.status = 500
        return answer

    monkeypatch.setattr(check.Visitor, "open", broken)
    monkeypatch.setattr(check, "PAGES_TO_TRY", 60)
    bad = said(check.check_site(address), check.FIX)
    assert "Everybody can open /.env" in bad
    assert "A free kundli cannot be made: 500" in bad
    assert "These pages do not open: /learn" in bad


def test_a_public_site_needs_https(capsys):
    with pytest.raises(SystemExit):
        check.main(["http://unnay.example"])
    assert "starts with https://" in capsys.readouterr().err


def test_the_https_part(monkeypatch):
    """The way from http and www, and the days of the certificate."""
    def answer(address, status=200):
        """Gives an answer that ended at this address."""
        return check.Answer(status, "", {}, address, 0.1)

    class Net:
        """Stands in for the visitor."""
        ways = {}

        def open(self, path):
            """Gives where the address leads."""
            return self.ways[path]

    net, site = Net(), "https://a.example"
    net.ways = {"http://a.example/": answer(f"{site}/"),
                "https://www.a.example/": answer(f"{site}/")}
    monkeypatch.setattr(check, "days_left", lambda host: 80)
    found = check.Findings()
    check.check_https(site, net, found)
    assert [state for state, _ in found.lines] == [check.OK] * 3

    net.ways = {"http://a.example/": answer("http://a.example/"),
                "https://www.a.example/": answer("", 0)}
    monkeypatch.setattr(check, "days_left", lambda host: 3)
    found = check.Findings()
    check.check_https(site, net, found)
    assert [state for state, _ in found.lines] == [
        check.FIX, check.FIX, check.LOOK,
    ]
