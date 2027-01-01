"""Set-up shared by all tests."""

import os
import shutil
import uuid
from datetime import date
from pathlib import Path

import pytest
from flask import Flask
from flask.testing import FlaskClient

from vama_web.csrf import COOKIE_NAME, FIELD_NAME, make_token
from vama_web.exports.look import load_fonts

INSTANCE = Path(__file__).resolve().parent.parent / "instance"

PRIVATE_SETTINGS = (
    "SECRET_KEY", "PAYMENT_MODE", "AI_WRITING", "ANTHROPIC_API_KEY",
    "VAMA_MODEL", "VAMA_CONTACT", "SITE_URL", "SOURCE_URL", "PROXY_COUNT",
    "MAIL_HOST", "MAIL_PORT", "MAIL_USER", "MAIL_PASSWORD", "MAIL_FROM",
    "VAMA_OWNER_KEY", "RAZORPAY_KEY_ID", "RAZORPAY_KEY_SECRET",
    "RAZORPAY_WEBHOOK_SECRET", "VAMA_PAYMENT_LINK",
    "PAYU_KEY", "PAYU_SALT", "PAYU_ENV", "PAYU_SHOWN_NAME",
    "VAMA_TRIAL_RUPEES",
    "VAMA_LEGAL_NAME", "VAMA_ADDRESS", "VAMA_PHONE",
    "VAMA_GRIEVANCE_OFFICER", "VAMA_GRIEVANCE_CONTACT", "VAMA_GSTIN",
    "VAMA_AUDIT_DATE", "VAMA_TRIAL_UNTIL", "VAMA_ALERT_EMAIL",
)

# Already here, because some fixtures make an app before the one below runs.
os.environ["VAMA_ENV"] = "development"


@pytest.fixture(autouse=True, scope="session")
def fonts():
    """Many tests measure words. Each one must also pass on its own."""
    load_fonts()


@pytest.fixture(autouse=True, scope="session")
def a_day_of_the_new_year_offer():
    """The prices of all tests are those of 5 January 2027, in the New Year
    offer. tests/test_price_offers.py sets other days."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr("vama.price_offers.today", lambda: date(2027, 1, 5))
        yield


@pytest.fixture(autouse=True)
def no_private_settings(monkeypatch):
    """Tests must not depend on the settings of the computer they run on."""
    monkeypatch.setenv("VAMA_ENV", "development")
    for name in PRIVATE_SETTINGS:
        monkeypatch.delenv(name, raising=False)


class FormClient(FlaskClient):
    """A test browser that sends the CSRF token with every form.

    tests/test_security.py uses the plain FlaskClient to check the token.
    """

    def post(self, *args, **kwargs):
        """Takes what client.post takes. Adds the cookie and hidden field."""
        token = make_token(self.application.config["SECRET_KEY"])
        self.set_cookie(COOKIE_NAME, token)
        data = dict(kwargs.get("data") or {})
        data[FIELD_NAME] = token
        kwargs["data"] = data
        return super().post(*args, **kwargs)


@pytest.fixture(autouse=True)
def writing_finishes_within_the_request(monkeypatch):
    """The button's request waits up to 3 s for the background writing
    (writing_pool.py). Most tests expect the report right after the button,
    and a busy computer can take longer than 3 s for a bundle, so here it
    waits up to a minute. Tests of the background writing set
    WRITING_WAIT_SECONDS themselves."""
    monkeypatch.setattr("vama_web.shop.DEFAULT_WAIT_SECONDS", 60.0)


@pytest.fixture(autouse=True)
def forms_have_a_token(monkeypatch):
    """Every app.test_client() gives a FormClient."""
    monkeypatch.setattr(Flask, "test_client_class", FormClient)


@pytest.fixture
def database():
    """Gives the path of an empty database and deletes it afterwards."""
    # Not tmp_path, because the user's temp folder is not always writable.
    INSTANCE.mkdir(exist_ok=True)
    path = INSTANCE / f"test-{uuid.uuid4().hex}.db"
    yield path
    path.unlink(missing_ok=True)
    # SQLite's WAL files, if a connection was still open (database.py).
    for ending in ("-wal", "-shm"):
        try:
            path.with_name(path.name + ending).unlink(missing_ok=True)
        except PermissionError:
            pass  # Windows: still open in a thread that ends soon
    # The PDF files kept for it (vama_web/file_cache.py).
    shutil.rmtree(path.with_name(f"{path.stem}-files"), ignore_errors=True)


@pytest.fixture
def any_three_on(monkeypatch):
    """Sets a price for Any 3 that saves ₹48, so that the offer is shown.

    Today's price saves nothing, so it is not on offer."""
    from vama_web.offers import ANY_THREE

    monkeypatch.setitem(vars(ANY_THREE), "price", 24900)
    monkeypatch.setattr("vama_web.offers.ANY_THREE_PRICE", 24900)
