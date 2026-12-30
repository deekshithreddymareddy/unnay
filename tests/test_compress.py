"""Pages and text files are sent packed, the owner's pages are not."""

import gzip
import re
from pathlib import Path

import pytest

from vama_web import create_app
from vama_web.csrf import COOKIE_NAME, undisguise

STATIC = Path(__file__).resolve().parent.parent / "vama_web" / "static"
GZIP = {"Accept-Encoding": "gzip, deflate, br"}


@pytest.fixture
def client(database):
    """Gives a visitor of a site with its own empty database."""
    return create_app({"ORDERS_DB": database}).test_client()


@pytest.mark.parametrize("name", ["style.css", "form.js", "places.js"])
def test_text_files_are_packed_without_a_change(client, name):
    content = (STATIC / name).read_bytes()
    answer = client.get(f"/static/{name}", headers=GZIP)
    assert answer.headers["Content-Encoding"] == "gzip"
    assert "Accept-Encoding" in answer.headers["Vary"]
    assert int(answer.headers["Content-Length"]) == len(answer.data)
    assert len(answer.data) < len(content) / 2
    assert gzip.decompress(answer.data) == content


@pytest.mark.parametrize("headers", [{}, {"Accept-Encoding": "gzip;q=0"}])
def test_a_browser_that_does_not_ask_gets_the_plain_file(client, headers):
    answer = client.get("/static/style.css", headers=headers)
    assert "Content-Encoding" not in answer.headers
    assert "Accept-Encoding" in answer.headers["Vary"]
    assert answer.data == (STATIC / "style.css").read_bytes()


def test_the_browser_can_ask_if_its_copy_is_still_right(client):
    first = client.get("/static/style.css", headers=GZIP)
    again = client.get("/static/style.css", headers={
        **GZIP, "If-None-Match": first.headers["ETag"],
    })
    assert again.status_code == 304
    assert again.data == b""


@pytest.mark.parametrize("path", [
    "/static/fonts/mukta-400-latin.woff2", "/static/icon.svg", "/favicon.ico",
])
def test_packed_and_tiny_files_stay_as_they_are(client, path):
    assert "Content-Encoding" not in client.get(path, headers=GZIP).headers


@pytest.mark.parametrize("path", [
    "/", "/find-report", "/method", "/sample-report", "/sample-report/career",
])
def test_pages_are_packed(client, path):
    answer = client.get(path, headers=GZIP)
    assert answer.headers["Content-Encoding"] == "gzip"
    assert "Accept-Encoding" in answer.headers["Vary"]
    page = gzip.decompress(answer.data)
    assert page.rstrip().endswith(b"</html>")
    assert len(answer.data) < len(page) / 2
    assert "Content-Encoding" not in client.get(path).headers


def test_the_owners_pages_are_not_packed(database):
    key = "9d2b7c4e1f0a8b6c3d5e7f9a1b2c4d6e8f0a"
    app = create_app({"ORDERS_DB": database, "OWNER_KEY": key})
    answer = app.test_client().get(f"/owner/stats?key={key}", headers=GZIP)
    assert answer.status_code == 200
    assert "Content-Encoding" not in answer.headers


def test_a_packed_page_never_shows_the_same_form_token_twice(client):
    """Else its size could give the token away bit by bit (BREACH)."""
    seen = set()
    for _ in range(5):
        page = gzip.decompress(client.get("/", headers=GZIP).data).decode()
        fields = set(re.findall(r'name="csrf_token" value="([^"]+)"', page))
        assert len(fields) == 1
        seen |= fields
        cookie = client.get_cookie(COOKIE_NAME).value
        assert cookie not in page and cookie.split(".")[0] not in page
        assert undisguise(fields.pop()) == cookie
    assert len(seen) == 5


def test_the_sample_report_may_be_kept_for_a_while(client):
    """It is the same for everyone and holds no form (cache_headers.py)."""
    answer = client.get("/sample-report", headers=GZIP)
    assert answer.headers["Cache-Control"] == "public, max-age=300"
    page = gzip.decompress(answer.data)
    assert b"csrf_token" not in page and b"<form" not in page


def test_no_other_window_can_reach_into_a_page(client):
    answer = client.get("/")
    assert answer.headers["Cross-Origin-Opener-Policy"] == "same-origin"


def test_the_rupee_sign_does_not_load_the_large_fonts():
    """Each font has a tiny file for it, and only that one claims the sign."""
    rules = re.findall(
        r"@font-face \{[^}]*\}", (STATIC / "style.css").read_text("utf-8")
    )
    small = [rule for rule in rules if "unicode-range: U+20B9;" in rule]
    assert len(small) == 3
    for rule in small:
        name = re.search(r"url\((.+?)\)", rule)[1]
        assert (STATIC / name).stat().st_size < 4000
    for rule in rules:
        for first, last in re.findall(r"U\+([0-9A-F]+)-([0-9A-F]+)", rule):
            assert not int(first, 16) <= 0x20B9 <= int(last, 16), rule
