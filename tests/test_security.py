"""CSRF tokens, limits per internet address, saved charts and their cleanup."""

import re
import sqlite3
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path

import pytest
from flask.testing import FlaskClient

from vama_web import create_app
from vama_web.cleanup import KEEP_DAYS, delete_old_charts
from vama_web.csrf import (
    COOKIE_NAME, disguise, is_signed, make_token, undisguise,
)
from vama_web.rate_limit import (
    DEFAULT_LIMITS, TIDY_ABOVE, WINDOW, RateLimiter, address_block,
)

NOW = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
BIRTH = {
    "day": "1", "month": "6", "year": "1995", "hour": "2", "minute": "30",
    "ampm": "PM", "place": "1269843",
}
TEMPLATES = Path(__file__).resolve().parent.parent / "vama_web" / "templates"


class Site:
    """The website with a clock that the test can move."""

    def __init__(self, database, **config):
        """Takes the database path and extra settings."""
        self.now = NOW
        self.database = database
        self.app = create_app({
            "TESTING": True, "NOW": lambda: self.now, "ORDERS_DB": database,
            "PAYMENT_MODE": "test", **config,
        })
        self.client = self.app.test_client()

    def kundli(self, **changes) -> str:
        """Takes changed birth details. Gives the address of the kundli."""
        response = self.client.post("/kundli", data=BIRTH | changes)
        assert response.status_code == 303
        return response.location

    def order(self, kundli) -> str:
        """Takes the address of a kundli. Gives the address of a new order."""
        data = {"kundli": kundli.rsplit("/", 1)[1], "report": "spouse"}
        response = self.client.post("/order", data=data)
        assert response.status_code == 303
        return response.location

    def chart_count(self) -> int:
        """Gives how many charts are saved."""
        db = sqlite3.connect(self.database)
        count = db.execute("SELECT COUNT(*) FROM charts").fetchone()[0]
        db.close()
        return count


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


# --- CSRF ------------------------------------------------------------------

def plain_client(site) -> FlaskClient:
    """Gives a test browser that adds no token by itself."""
    return FlaskClient(site.app, site.app.response_class, use_cookies=True)


def token_on(page: str) -> str:
    """Takes a page. Gives the text in the hidden field of its form."""
    return re.search(r'name="csrf_token" value="([\w.=-]+)"', page)[1]


def test_buying_with_the_token_from_each_page(site):
    """The whole way through, as a browser does it."""
    client = plain_client(site)

    def send(page_address, form_address, **fields):
        """Opens a page and sends a form with that page's token."""
        fields["csrf_token"] = token_on(client.get(page_address).text)
        response = client.post(form_address, data=fields)
        assert response.status_code in (302, 303), form_address
        return response.location

    kundli = send("/", "/kundli", **BIRTH)
    order = send(
        kundli, "/order", kundli=kundli.rsplit("/", 1)[1], report="spouse"
    )
    checkout = send(order, f"{order}/pay")
    send(checkout, checkout, result="paid")
    assert "Payment received" in client.get(order).text
    send(order, f"{order}/report")
    assert "Most favourable time" in client.get(order).text
    code = re.search(r"VA-\w{4}-\w{4}", client.get(order).text)[0]
    found = send(
        "/find-report", "/find-report", order_number=code, day="1", month="6",
        year="1995",
    )
    assert found == order


@pytest.mark.parametrize("wrong", ["", "x" * 43, "é", None])
def test_forms_without_the_right_token_do_nothing(site, wrong):
    kundli = site.kundli()
    order = site.order(kundli)
    checkout = site.client.post(f"{order}/pay").location

    client = plain_client(site)
    client.get("/")  # sets the cookie
    assert client.get_cookie(COOKIE_NAME) is not None
    forms = {
        "/kundli": BIRTH | {"year": "1990"},
        "/order": {"kundli": kundli.rsplit("/", 1)[1], "report": "career"},
        f"{order}/pay": {},
        f"{order}/report": {},
        f"{order}/email": {"email": "a@example.org"},
        "/find-report": {"order_number": "VA-7K3M-9QX2"},
        checkout: {"result": "paid"},
    }
    for address, fields in forms.items():
        if wrong is not None:
            fields = fields | {"csrf_token": wrong}
        response = client.post(address, data=fields)
        assert response.status_code == 400, address
        assert "Please send the form again" in response.text
    assert site.chart_count() == 1
    assert "Payment received" not in client.get(order).text


def test_the_field_alone_is_not_enough(site):
    """Another website could send any field, but not our cookie."""
    client = plain_client(site)
    token = make_token(site.app.config["SECRET_KEY"])
    response = client.post("/kundli", data=BIRTH | {"csrf_token": token})
    assert response.status_code == 400
    client.set_cookie(COOKIE_NAME, "")
    response = client.post("/kundli", data=BIRTH | {"csrf_token": ""})
    assert response.status_code == 400


def test_a_token_that_we_did_not_sign_is_refused(site):
    """Even if it is in the cookie and in the form."""
    client = plain_client(site)
    key = site.app.config["SECRET_KEY"]
    good = make_token(key)
    random_part, seal = good.split(".")
    for token in (
        "t" * 43, f"{random_part}.", f".{seal}", f"{random_part}x.{seal}",
        f"{random_part}.{seal[:-1]}", f"{random_part}.{'0' * 64}",
        make_token("another key"), ".", "\u00e9.\u00e9",
    ):
        assert not is_signed(token, key)
        client.set_cookie(COOKIE_NAME, token)
        response = client.post("/kundli", data=BIRTH | {"csrf_token": token})
        assert response.status_code == 400, token
        # The next page with a form replaces it.
        assert is_signed(
            undisguise(token_on(client.get("/").text)), key)
    client.set_cookie(COOKIE_NAME, good)
    response = client.post("/kundli", data=BIRTH | {"csrf_token": good})
    assert response.status_code == 303


def test_the_disguise_of_a_token(site):
    token = make_token(site.app.config["SECRET_KEY"])
    assert undisguise(disguise(token)) == token != disguise(token)
    # Pages that were open before this version hold the token itself.
    assert undisguise(token) == token
    for broken in ("", "a", "AAAA", "é", "=", "____", disguise(token)[:-8]):
        assert undisguise(broken) != token


def test_the_payment_company_needs_no_token(site):
    client = plain_client(site)
    order = site.order(site.kundli())
    assert client.post("/payment-notice").status_code == 204
    assert client.post(f"{order}/return").status_code == 303
    assert client.post("/places", data={"q": "hyder"}).status_code == 200


def test_cookie_is_private_and_stays_the_same(site):
    client = plain_client(site)
    first = client.get("/")
    cookie = first.headers["Set-Cookie"]
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie
    assert "Expires" not in cookie and "Max-Age" not in cookie
    second = client.get("/")
    assert "Set-Cookie" not in second.headers
    # The same token, each time in another disguise.
    assert token_on(first.text) != token_on(second.text)
    assert undisguise(token_on(first.text)) == \
        undisguise(token_on(second.text))
    # Pages without a form set no cookie.
    assert "Set-Cookie" not in plain_client(site).get("/privacy").headers
    secure = plain_client(site).get("/", base_url="https://localhost")
    assert "Secure" in secure.headers["Set-Cookie"]


def test_every_form_in_the_templates_has_the_token():
    forms = 0
    for file in TEMPLATES.glob("*.html"):
        if file.name == "payu_go.html":
            continue  # its form goes to PayU, which must not get our token
        text = file.read_text(encoding="utf-8")
        for form in re.findall(r"<form\b.*?</form>", text, re.DOTALL):
            if 'method="get"' in form:
                # It only looks something up. The token must not get into
                # the address of the page, which people share.
                assert "csrf" not in form, file.name
                continue
            token = "csrf_token()"
            if file.name == "_macros.html":
                token = "csrf"  # the kundli page gives it to the card
            assert f'value="{{{{ {token} }}}}"' in form, file.name
            forms += 1
    assert forms >= 7


# --- Limits per internet address -------------------------------------------

def test_too_many_kundlis_from_one_address(database):
    site = Site(database, RATE_LIMITS={"save_kundli": 3})
    for _ in range(3):
        site.kundli()
    response = site.client.post("/kundli", data=BIRTH)
    assert response.status_code == 429
    assert "Please wait 10 minutes" in response.text
    assert response.headers["Retry-After"] == "600"
    # Other pages are not limited, and other addresses are not affected.
    assert site.client.get("/").status_code == 200
    other = {"REMOTE_ADDR": "10.0.0.9"}
    response = site.client.post("/kundli", data=BIRTH, environ_base=other)
    assert response.status_code == 303
    site.now += WINDOW
    site.kundli()


def test_too_many_orders_from_one_address(database):
    site = Site(database, RATE_LIMITS={"new_order": 2})
    kundli = site.kundli()
    order = site.order(kundli)
    site.order(kundli)
    data = {"kundli": kundli.rsplit("/", 1)[1], "report": "spouse"}
    assert site.client.post("/order", data=data).status_code == 429
    # Someone who already has an order can still pay.
    assert site.client.post(f"{order}/pay").status_code == 303


def test_limits_are_on_by_default(site):
    assert site.app.config["RATE_LIMITS"] == DEFAULT_LIMITS
    assert DEFAULT_LIMITS == {
        "save_kundli": 150, "new_order": 150, "save_extra": 200,
        "order_from_tool": 150,
        "add_second": 150, "remove_second": 150, "upgrade": 150,
        "order_at_price_today": 150,
        "new_gift": 150, "enter_gift_code": 20, "show_gift": 30,
        "open_gift": 20, "new_pack": 150, "use_pack": 20, "owner_stats": 20,
        "send_review": 20, "owner_reviews": 60, "decide_review": 60,
        "owner_orders": 60, "help_order": 60, "owner_links": 60,
        "owner_payments": 60, "mark_paid_by_hand": 60,
        "send_waiting_mail": 20, "save_pay_mail": 10,
        "guna_milan_second": 150, "guna_milan_score": 150,
        "love_match_second": 150, "love_match_answer": 150,
        "not_matching_second": 150, "not_matching_answer": 150,
        "love_or_arranged_lean": 150, "marriage_age_answer": 150,
        "future_spouse_answer": 150, "birth_signs_answer": 150,
        "marriage_delay_answer": 150, "upapada_answer": 150,
        "find_love_answer": 150, "parents_agree_answer": 150,
        "no_birth_time_answer": 150, "sade_sati_marriage_answer": 150,
        "job_or_business_answer": 150, "which_career_answer": 150,
        "government_job_answer": 150, "job_timing_answer": 150,
        "exam_timing_answer": 150, "my_year_answer": 150,
        "mahadasha_answer": 150,
        "raj_yoga_answer": 150, "kaal_sarp_answer": 150,
        "pitra_dosh_answer": 150,
        "money_style_answer": 150, "life_abroad_answer": 150,
        "numerology_answer": 300,
        "name_match_read": 60, "name_rashi_read": 60,
        "baby_letters_answer": 150,
        "mangal_dosha_answer": 150, "varshphal_answer": 150,
        "wedding_dates_two": 150,
        "biodata_file": 200,
        "gift_card": 200,
        "family_page": 200, "sample_family_page": 200,
        "check_find_report": 10,
        "email_order_link": 10, "kundli_pdf": 200, "kundli_image": 200,
        "report_pdf": 200,
    }


def test_every_limited_page_exists(site):
    """A renamed page would lose its limit without anyone noticing."""
    pages = set(DEFAULT_LIMITS)
    if not site.app.view_functions.keys() & {"kundli_pdf", "report_pdf"}:
        pages -= {"kundli_pdf", "kundli_image", "report_pdf"}
    assert pages <= site.app.view_functions.keys()


@pytest.mark.parametrize("method", ["GET", "HEAD"])
def test_downloads_are_limited_too(database, method):
    """Pages that are opened with GET count if they are in the list."""
    site = Site(database, RATE_LIMITS={"contact": 2})
    for _ in range(2):
        assert site.client.open("/contact", method=method).status_code == 200
    response = site.client.open("/contact", method=method)
    assert response.status_code == 429
    assert response.headers["Retry-After"] == "600"
    if method == "GET":
        assert "many requests for files" in response.text
        assert "Please wait 10 minutes" in response.text
    for _ in range(5):
        assert site.client.get("/privacy").status_code == 200
    site.now += WINDOW
    assert site.client.get("/contact").status_code == 200


@pytest.mark.parametrize("address, block", [
    ("203.0.113.7", "203.0.113.7"),
    ("::ffff:203.0.113.7", "203.0.113.7"),
    ("2001:db8:1:2:3:4:5:6", "2001:db8:1:2::/64"),
    ("2001:db8:1:2::1", "2001:db8:1:2::/64"),
    ("2001:db8:1:3::1", "2001:db8:1:3::/64"),
    (None, "unknown"), ("nonsense", "unknown"),
])
def test_one_customer_is_counted_once(address, block):
    assert address_block(address) == block


@pytest.mark.parametrize("proxies, expected", [(0, 429), (1, 303)])
def test_address_behind_a_proxy(database, proxies, expected):
    """The proxy's word counts only if PROXY_COUNT says there is a proxy."""
    site = Site(database, RATE_LIMITS={"save_kundli": 1}, PROXY_COUNT=proxies)
    answers = []
    for visitor in ("203.0.113.1", "203.0.113.2"):
        answers.append(site.client.post(
            "/kundli", data=BIRTH, headers={"X-Forwarded-For": visitor}
        ).status_code)
    assert answers == [303, expected]


def test_limiter_forgets_old_addresses():
    limiter = RateLimiter(1)
    for number in range(TIDY_ABOVE + 1):
        assert limiter.allow(str(number), NOW)
    assert limiter.allow("new", NOW + WINDOW)
    assert len(limiter._times) == 1


# --- Saved charts ----------------------------------------------------------

def test_same_details_use_the_same_chart(site):
    first = site.kundli()
    # The same town, once by its id and once by its name.
    again = site.kundli(place="", place_text="Hyderabad, Telangana, India")
    assert first == again
    assert site.chart_count() == 1
    assert site.kundli(minute="31") != first
    assert site.chart_count() == 2


def test_orders_for_the_same_chart_stay_separate(site):
    kundli = site.kundli()
    assert site.order(kundli) != site.order(kundli)


def test_charts_without_an_order_go_after_30_days(site):
    free = site.kundli()
    ordered = site.kundli(year="1990")
    order = site.order(ordered)
    renewed = site.kundli(year="1985")

    site.now += timedelta(days=KEEP_DAYS - 1)
    assert site.client.get(free).status_code == 200
    assert site.kundli(year="1985") == renewed

    site.now += timedelta(days=2)
    response = site.client.get(free)
    assert response.status_code == 404
    assert "deleted after 30 days" in response.text
    assert site.client.get(ordered).status_code == 200
    assert site.client.get(order).status_code == 200
    # Its details were entered again two days ago.
    assert site.client.get(renewed).status_code == 200
    assert site.chart_count() == 2


def test_cleanup_command_and_empty_database(database):
    assert delete_old_charts(database, NOW) == 0
    site = Site(database)
    site.kundli()
    assert delete_old_charts(database, NOW + timedelta(days=30)) == 0
    assert delete_old_charts(database, NOW + timedelta(days=31)) == 1


def test_a_failed_cleanup_does_not_stop_the_page(site, monkeypatch):
    def broken(*_):
        raise sqlite3.OperationalError("locked")

    monkeypatch.setattr("vama_web.cleanup.delete_old_charts", broken)
    assert site.client.get("/").status_code == 200


def test_visitors_are_told_about_the_30_days(site):
    assert "It works for 30 days" in site.client.get(site.kundli()).text
    privacy = site.client.get("/privacy").text
    assert "deleted 30 days after" in privacy
    assert "one cookie" in privacy


# --- Big files and the error log -------------------------------------------

@pytest.mark.parametrize("address", ["/places", "/find-report", "/kundli"])
def test_a_huge_file_is_refused(site, address):
    """Flask writes big files to the disk before a page can look at them."""
    data = {"q": "Pune", "file": (BytesIO(b"x" * 300 * 1024), "big.bin")}
    answer = site.client.post(
        address, data=data, content_type="multipart/form-data"
    )
    assert answer.status_code == 413


def test_the_error_log_does_not_hold_the_secret_link(
    site, monkeypatch, caplog
):
    kundli = site.kundli()

    def broken(*_args):
        raise KeyError("bug")

    monkeypatch.setattr("vama_web.app.kundli_view", broken)
    site.app.config["PROPAGATE_EXCEPTIONS"] = False
    answer = site.client.get(kundli)
    assert answer.status_code == 500
    assert "Something went wrong" in answer.text
    assert "Fault in show_kundli [GET]" in caplog.text
    assert "KeyError" in caplog.text
    assert kundli.rsplit("/", 1)[1] not in caplog.text
