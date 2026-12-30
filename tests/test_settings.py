"""PAYMENT_MODE, the .env file, and what stops a public site from starting."""

import importlib.util
import os
import re
import secrets
from pathlib import Path

import pytest
from conftest import PRIVATE_SETTINGS

from vama_web import cleanup, create_app
from vama_web.payments import TestPayments
from vama_web.settings import key_problem, load_env_file

PROJECT = Path(__file__).resolve().parent.parent
GOOD_KEY = "c4e1b7a9f02d5836bd71e0a94c8f3526"


@pytest.mark.parametrize("mode", [None, "", "live", "off", "testing", "1"])
def test_no_test_payment_page_outside_test_mode(monkeypatch, database, mode):
    if mode is not None:
        monkeypatch.setenv("PAYMENT_MODE", mode)
    app = create_app({"ORDERS_DB": database})
    assert app.config["PAYMENTS"] is None
    for rule in app.url_map.iter_rules():
        assert "test-payment" not in rule.rule
    client = app.test_client()
    assert client.get("/test-payment/x").status_code == 404
    assert client.post("/test-payment/x").status_code == 404
    assert client.post("/order").status_code == 404


@pytest.mark.parametrize("mode", ["test", " TEST "])
def test_test_mode(monkeypatch, database, mode):
    monkeypatch.setenv("PAYMENT_MODE", mode)
    app = create_app({"ORDERS_DB": database})
    assert app.config["PAYMENTS"].is_test


def test_pretend_payments_cannot_be_used_without_test_mode(database):
    with pytest.raises(RuntimeError, match="PAYMENT_MODE=test"):
        create_app({"ORDERS_DB": database, "PAYMENTS": TestPayments()})


def test_env_file(monkeypatch, database):
    # Set first, so that monkeypatch removes them again after the test.
    for name in ("VAMA_T1", "VAMA_T2", "VAMA_T3", "VAMA_T4"):
        monkeypatch.setenv(name, "x")
        monkeypatch.delenv(name)
    monkeypatch.setenv("VAMA_T2", "already set")
    file = database.with_suffix(".env")
    try:
        file.write_text(
            "﻿VAMA_T1=test\n# VAMA_T4=no\n\nVAMA_T2=other\nnonsense\n"
            "VAMA_T3 = \"a=b\" \n",
            encoding="utf-8",
        )
        load_env_file(file)
    finally:
        file.unlink()
    assert os.environ["VAMA_T1"] == "test"
    assert os.environ["VAMA_T2"] == "already set"
    assert os.environ["VAMA_T3"] == "a=b"
    assert "VAMA_T4" not in os.environ
    load_env_file(file)  # a missing file is fine


def test_example_file_names_every_setting_and_holds_no_values():
    text = (PROJECT / ".env.example").read_text(encoding="utf-8")
    named = re.findall(r"^#?([A-Z_]+)=(.*)$", text, re.MULTILINE)
    assert {name for name, _ in named} == {"VAMA_ENV", *PRIVATE_SETTINGS}
    assert [value for _, value in named if value] == []

    # And every setting that the code reads is in this list.
    read = set()
    for folder in ("vama", "vama_web"):
        for file in (PROJECT / folder).rglob("*.py"):
            code = file.read_text(encoding="utf-8")
            read.update(re.findall(
                r'(?:read_setting|environ\.get)\(\s*"([A-Z_]+)"', code
            ))
    assert len(read) > 5
    assert read <= {"VAMA_ENV", *PRIVATE_SETTINGS}


# --- A public site ---------------------------------------------------------

class RealPayments:
    """Stands for a payment company."""

    is_test, checkout_origin = False, "https://pay.example.com"


class HiddenTestPayments(TestPayments):
    """Pretend payments that say they are real."""

    is_test = False


@pytest.fixture
def public(monkeypatch, database):
    """Gives a function that starts the site as a public server would."""
    monkeypatch.delenv("VAMA_ENV")
    monkeypatch.setenv("SECRET_KEY", GOOD_KEY)
    monkeypatch.setenv("SOURCE_URL", "https://example.org/code")
    monkeypatch.setenv("VAMA_LEGAL_NAME", "Asha Example")
    monkeypatch.setenv("VAMA_ADDRESS", "1 Test Street, Pune 411001")

    def start(**config):
        """Takes extra settings. Gives the app."""
        return create_app({"ORDERS_DB": database, **config})

    return start


@pytest.mark.parametrize("value", [None, "", "production", "dev", "prod", "x"])
def test_everything_but_development_is_a_public_site(
    monkeypatch, public, value
):
    if value is not None:
        monkeypatch.setenv("VAMA_ENV", value)
    assert public().config["ENV_NAME"] == "production"
    monkeypatch.delenv("SECRET_KEY")
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        public()


@pytest.mark.parametrize("value", ["development", " Development "])
def test_development_makes_its_own_key(monkeypatch, public, value):
    monkeypatch.setenv("VAMA_ENV", value)
    monkeypatch.delenv("SECRET_KEY")
    first, second = public(), public()
    assert len(first.config["SECRET_KEY"]) == 64
    assert first.config["SECRET_KEY"] != second.config["SECRET_KEY"]


@pytest.mark.parametrize("key", [
    "", "   ", "change-me", "secret", GOOD_KEY[:31], "a" * 64, "0123" * 16,
    "change-me-change-me-change-me-change-me",
    "CHANGE_ME_4f8a2c91b7d3e605aa17",
    "your-secret-key-goes-here-1234567890", "replace_me_with_something_random",
    "django-insecure-8f3k2l9d7s6a5q4w3e2r", "example-key-2b7f91c4d0a8e365ff12",
])
def test_public_site_needs_a_real_key(monkeypatch, public, key):
    monkeypatch.setenv("SECRET_KEY", key)
    with pytest.raises(RuntimeError, match="SECRET_KEY") as error:
        public()
    # The message goes to the log, so the key must not be in it.
    if len(key.strip()) > 10:
        assert key not in str(error.value)


def test_random_keys_are_accepted():
    for make in (secrets.token_hex, secrets.token_urlsafe):
        for _ in range(200):
            assert key_problem(make(24)) == ""


@pytest.mark.parametrize("config", [
    {"PAYMENT_MODE": "test"}, {"PAYMENT_MODE": " TEST "},
    {"PAYMENTS": TestPayments()}, {"PAYMENTS": HiddenTestPayments()},
    {"PAYMENTS": TestPayments(), "PAYMENT_MODE": "live"},
    {"PAYMENTS": TestPayments(), "PAYMENT_MODE": "test"},
])
def test_public_site_refuses_pretend_payments(public, config):
    with pytest.raises(RuntimeError, match="only for your own computer"):
        public(CONTACT="help@example.com", **config)


def test_public_site_refuses_test_mode_from_the_environment(
    monkeypatch, public
):
    monkeypatch.setenv("PAYMENT_MODE", "test")
    with pytest.raises(RuntimeError, match="only for your own computer"):
        public()


def test_public_site_with_real_payments_starts_without_ai(public):
    app = public(PAYMENTS=RealPayments(), CONTACT="help@example.com")
    assert app.config["WRITER"].is_sample
    for rule in app.url_map.iter_rules():
        assert "test-payment" not in rule.rule


def test_public_site_needs_its_address_to_send_links(public):
    """Otherwise a forged request could put another website into our email."""
    mailer = object()
    with pytest.raises(RuntimeError, match="SITE_URL"):
        public(MAILER=mailer)
    for wrong in (
        "http://vama.example", "https://", "https:///x", "https://a b.example",
        "https://vama.example?a", "https://vama.example/#a",
    ):
        with pytest.raises(RuntimeError, match="https://"):
            public(SITE_URL=wrong)
    for right in ("https://vama.example", "https://vama.example/"):
        public(MAILER=mailer, SITE_URL=right)


@pytest.mark.parametrize("value", [
    "", "https://github.com/YOUR-NAME/unnay", "example.org/code",
    "http://example.org/code", "javascript:alert(1)", "https://",
    "https://github.com/your-name/unnay.git", "https://example.org/my code",
])
def test_public_site_must_offer_its_source_code(monkeypatch, public, value):
    """AGPL, section 13. The placeholder is not an offer."""
    monkeypatch.setenv("SOURCE_URL", value)
    with pytest.raises(RuntimeError, match="SOURCE_URL"):
        public()


def test_public_site_refuses_debug_mode(monkeypatch, public):
    """Otherwise a fault would show the code, with a place to type commands."""
    monkeypatch.setenv("FLASK_DEBUG", "1")
    with pytest.raises(RuntimeError, match="FLASK_DEBUG"):
        public()
    monkeypatch.setenv("FLASK_DEBUG", "0")
    public()


def test_config_can_name_the_environment(public, monkeypatch):
    assert public(ENV_NAME="development", PAYMENT_MODE="test")
    monkeypatch.setenv("VAMA_ENV", "development")
    with pytest.raises(RuntimeError, match="only for your own computer"):
        public(ENV_NAME="production", PAYMENT_MODE="test")


def test_cookie_is_always_secure_on_a_public_site(public):
    cookie = public().test_client().get("/").headers["Set-Cookie"]
    assert "Secure" in cookie and "HttpOnly" in cookie


@pytest.mark.parametrize("given, expected", [
    (None, "development"), ("", "development"), ("production", "production"),
])
def test_start_file_is_for_this_computer(monkeypatch, given, expected):
    """The main app.py sets development, but only if nothing is set."""
    monkeypatch.delenv("VAMA_ENV")
    if given is not None:
        monkeypatch.setenv("VAMA_ENV", given)
    spec = importlib.util.spec_from_file_location("start", PROJECT / "app.py")
    start = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(start)

    class Stop(Exception):
        pass

    def stop():
        raise Stop

    # Otherwise a file saved during the tests would end the test program.
    monkeypatch.setattr(start, "end_after_change", lambda seen: None)
    monkeypatch.setattr("vama_web.settings.load_env_file", lambda: None)
    monkeypatch.setattr("vama_web.create_app", stop)
    with pytest.raises(Stop):
        start.run_site("first")
    assert os.environ["VAMA_ENV"] == expected


def test_cleanup_command_needs_no_key(monkeypatch, database, capsys):
    monkeypatch.delenv("VAMA_ENV")
    real = create_app

    def with_test_database(config):
        return real(config | {"ORDERS_DB": database})

    monkeypatch.setattr("vama_web.settings.load_env_file", lambda: None)
    monkeypatch.setattr("vama_web.create_app", with_test_database)
    cleanup.main()
    assert "Deleted 0 charts" in capsys.readouterr().out
