"""The program that sets up a new server. The steps on the server itself were
tried on a fresh Ubuntu 24.04; here are the answers and the files."""

import configparser
import os
import re
from datetime import date

import pytest

from scripts import setup_server as setup


@pytest.fixture
def typed(monkeypatch):
    """Gives a function that sets what the owner types, one answer each."""
    def set_answers(*answers):
        """Takes the answers in order."""
        waiting = iter(answers)
        monkeypatch.setattr("builtins.input", lambda text: next(waiting))
        monkeypatch.setattr(setup.getpass, "getpass",
                            lambda text: next(waiting))
    return set_answers


@pytest.mark.parametrize("text, domain", [
    ("example.in", "example.in"),
    (" https://www.Example.co.in/ ", "example.co.in"),
    ("xn--p1b6ci4b4b3a.xn--h2brj9c", "xn--p1b6ci4b4b3a.xn--h2brj9c"),
    ("example", ""), ("example.in/shop", ""), ("exa mple.in", ""),
    ("-x.in", ""), ("127.0.0.1", ""), ("example.in {", ""), ("", ""),
])
def test_domain(text, domain):
    assert setup.clean_domain(text) == domain


@pytest.mark.parametrize("text, contact", [
    ("help@example.org", "help@example.org"),
    ("+91 90000 00000", "+91 90000 00000"),
    ("help", ""), ("123", ""), ('a"b@example.org', ""), ("", ""),
])
def test_contact(text, contact):
    assert setup.clean_contact(text) == contact


@pytest.mark.parametrize("text, address", [
    ("https://github.com/someone/unnay.git\n",
     "https://github.com/someone/unnay"),
    ("git@code.example.org:someone/unnay.git",
     "https://code.example.org/someone/unnay"),
    ("https://name:key@code.example.org/someone/unnay",
     "https://code.example.org/someone/unnay"),
    ("https://github.com/YOUR-NAME/unnay", ""),
    ("/home/me/unnay", ""), ("", ""),
])
def test_address_of_the_code(text, address):
    assert setup.clean_source(text) == address


def test_the_first_run_asks_and_makes_strong_keys(typed):
    typed("nonsense", "www.example.in", "help@example.org", "Asha Example",
          "1 Test Street, Pune 411001", "", "", "", "", "")
    new = setup.complete_settings({}, "https://github.com/someone/unnay")
    assert new["SITE_URL"] == "https://example.in"
    assert new["VAMA_ENV"] == "production"
    assert new["PROXY_COUNT"] == "1"
    assert "PAYMENT_MODE" not in new
    from vama_web.settings import key_problem
    assert key_problem(new["SECRET_KEY"]) == ""
    assert key_problem(new["VAMA_OWNER_KEY"]) == ""
    assert new["SECRET_KEY"] != new["VAMA_OWNER_KEY"]


def test_a_second_run_asks_nothing_and_changes_nothing(typed):
    typed("example.in", "help@example.org", "Asha Example",
          "1 Test Street, Pune 411001", "+91 90000 00000", "", "", "", "")
    first = setup.complete_settings({}, "https://github.com/someone/x")
    typed()
    kept = setup.read_settings(setup.settings_text(first))
    assert setup.complete_settings(kept, "https://github.com/other/y") == first


def test_payments(typed):
    old = {"SITE_URL": "https://example.in"}
    typed("abcDEF12", "short", "a-salt-that/is=long+enough", "2")
    new = setup.with_payments(old)
    assert new["PAYMENT_MODE"] == "payu" and new["PAYU_ENV"] == "live"
    assert new["PAYU_SALT"] == "a-salt-that/is=long+enough"
    assert new["VAMA_TRIAL_RUPEES"] == "2"
    # It ends by itself, even if nobody types the next answers.
    assert date.fromisoformat(new["VAMA_TRIAL_UNTIL"])
    assert setup.read_settings(setup.settings_text(new)) == new
    # The second time, Enter keeps the keys and ends the trial.
    typed("", "", "")
    later = setup.with_payments(new)
    assert "VAMA_TRIAL_RUPEES" not in later
    assert "VAMA_TRIAL_UNTIL" not in later
    assert later["PAYU_SALT"] == new["PAYU_SALT"]


def test_the_site_accepts_what_the_program_accepts():
    """Both files have a rule for the PayU key and salt."""
    from vama_web import settings
    for text in ("abcDEF12", "ab|cd1234", "with space", "x" * 8, "x" * 600):
        if setup.clean_payu_key(text):
            assert settings.PAYU_KEY_SHAPE.fullmatch(text)
        if setup.clean_payu_salt(text):
            assert settings.PAYU_SALT_SHAPE.fullmatch(text)


def test_a_setting_cannot_add_another_one():
    for value in ('x"\nPAYMENT_MODE="test', "x\\", 'x"'):
        with pytest.raises(SystemExit) as stop:
            setup.settings_text({"VAMA_CONTACT": value})
        assert value not in str(stop.value)


@pytest.mark.parametrize("cpus, memory, processes", [
    (1, 960, 1), (2, 1900, 2), (2, 960, 1), (4, 7900, 3), (4, 1900, 2),
    (8, 16000, 7), (1, 400, 1),
])
def test_number_of_processes(cpus, memory, processes):
    assert setup.number_of_processes(cpus, memory) == processes


def test_the_services_are_complete():
    for text in (setup.SITE_UNIT, setup.BACKUP_UNIT, setup.BACKUP_TIMER,
                 setup.WATCH_UNIT, setup.WATCH_TIMER,
                 setup.MAIL_TEST_UNIT):
        unit = configparser.ConfigParser(strict=False, interpolation=None)
        unit.optionxform = str
        unit.read_string(setup.fill(text))
        assert "Unit" in unit
    text = setup.fill(setup.SITE_UNIT)
    assert "User=unnay" in text and "ProtectSystem=strict" in text
    assert "backup_database.py instance/orders.db" in \
        setup.fill(setup.BACKUP_UNIT)


def test_caddyfile():
    text = setup.caddy_text("example.in", [8001, 8002], www=True)
    assert "reverse_proxy 127.0.0.1:8001 127.0.0.1:8002 {" in text
    assert "www.example.in {" in text
    assert "redir https://example.in{uri} permanent" in text
    assert text.count("{") == text.count("}")
    assert "www." not in setup.caddy_text("example.in", [8001], www=False)


@pytest.mark.parametrize("address, logged", [
    ("/kundli/abc_DE-1", "/kundli/*"),
    ("/order/abc/report.pdf?style=south", "/order/*/report.pdf*"),
    ("/payu/pay/VA-1", "/payu/pay/*"), ("/payu/back/VA-1", "/payu/back/*"),
    ("/gift/GIFT-1", "/gift/*"), ("/owner/stats?key=abc", "/owner/stats*"),
    ("/learn/moon", "/learn/moon"), ("/kundli", "/kundli"),
])
def test_the_log_never_holds_a_private_link(address, logged):
    """Caddy writes this log. Tried with Caddy 2.6.2 and 2.10.0."""
    assert re.sub(setup.PRIVATE_PART,
                  lambda found: f"{found[1] or ''}*", address) == logged
    assert setup.PRIVATE_PART in setup.caddy_text("example.in", [1], False)


def test_the_details_can_be_changed_and_taken_away(typed):
    old = {"VAMA_LEGAL_NAME": "Asha Example", "VAMA_ADDRESS": "Pune",
           "VAMA_GSTIN": "36ABCDE1234F1Z5"}
    typed("", "New Street, Pune", "", "", "", "-", "2999-01-01",
          "2026-01-01")
    new = setup.with_details(old)
    assert new["VAMA_LEGAL_NAME"] == "Asha Example"
    assert new["VAMA_ADDRESS"] == "New Street, Pune"
    assert "VAMA_GSTIN" not in new
    assert new["VAMA_AUDIT_DATE"] == "2026-01-01"


def test_the_site_accepts_the_same_gst_numbers():
    from vama_web.business import GSTIN_SHAPE
    for text in ("36ABCDE1234F1Z5", "36ABCDE1234F1X5", "123", ""):
        assert bool(setup.clean_gstin(text)) == \
            bool(GSTIN_SHAPE.fullmatch(text))


def test_mail(typed):
    typed("orders@example.org", "smtp.example.org", "25", "587", "me",
          "pass word", "secret", "no", "me@example.org")
    new = setup.with_mail({})
    assert new["MAIL_PORT"] == "587" and new["MAIL_PASSWORD"] == "secret"
    assert new["MAIL_FROM"] == "orders@example.org"
    assert new["VAMA_ALERT_EMAIL"] == "me@example.org"


def test_gmail_needs_only_the_app_password(typed):
    # Google shows it in four groups. The normal password never fits.
    shop = "shop" + "@gmail.com"
    typed(shop, "MyNormalPassword1", "abcd efgh\u00a0ijkl mnop",
          "me@example.org")
    assert setup.with_mail({"SITE_URL": "https://example.org"}) == {
        "SITE_URL": "https://example.org", "MAIL_HOST": "smtp.gmail.com",
        "MAIL_PORT": "587", "MAIL_USER": shop,
        "MAIL_FROM": shop, "MAIL_PASSWORD": "abcdefghijklmnop",
        "VAMA_ALERT_EMAIL": "me@example.org",
    }


def test_the_privacy_page_and_the_server_name_the_same_days():
    from vama_web.cleanup import LOG_DAYS
    assert f"MaxRetentionSec={LOG_DAYS}day" in setup.JOURNAL_TEXT


def test_the_settings_file_is_private(tmp_path):
    path = tmp_path / "unnay" / "env"
    for text in ("one", "two"):
        setup.write_private(path, text)
        assert path.read_text("utf-8") == text
        if os.name == "posix":
            assert path.stat().st_mode & 0o777 == 0o600


def test_it_stops_on_other_computers(monkeypatch):
    monkeypatch.setattr(setup.sys, "platform", "win32")
    with pytest.raises(SystemExit, match="Linux server"):
        setup.main([])


@pytest.mark.parametrize("answer, opened", [
    ("port 22\naddressfamily any\n", ["22/tcp", "80/tcp", "443/tcp"]),
    ("port 2222\nport 22\n", ["2222/tcp", "22/tcp", "80/tcp", "443/tcp"]),
])
def test_the_firewall_closes_on_a_server_nobody_used_ssh_on(
        monkeypatch, tmp_path, answer, opened):
    """Ubuntu 24.04 has no /run/sshd until the first visit over SSH, and
    sshd says nothing without it."""
    folder = tmp_path / "sshd"
    done = []

    def run(*words, quiet=False):
        """Stands in for the programs of the server."""
        done.append(words)
        if words[0] == "sshd":
            return answer if folder.is_dir() else ""
        return ""

    monkeypatch.setattr(setup, "SSH_FOLDER", folder)
    monkeypatch.setattr(setup, "run", run)
    setup.close_firewall()
    assert [w[2] for w in done if w[:2] == ("ufw", "allow")] == opened
    assert done[-1] == ("ufw", "--force", "enable")


def test_an_open_firewall_is_said_loudly(monkeypatch, tmp_path, capsys):
    """Without the port of SSH, closing would lock the owner out."""
    done = []
    monkeypatch.setattr(setup, "SSH_FOLDER", tmp_path / "sshd")
    monkeypatch.setattr(setup, "run",
                        lambda *words, quiet=False: done.append(words) or "")
    setup.close_firewall()
    assert not [words for words in done if words[0] == "ufw"]
    assert "THE FIREWALL IS NOT ON" in capsys.readouterr().out
