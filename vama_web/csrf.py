"""CSRF protection: a form counts only if it was opened on our own site.

How it works:
1. A page with a form gives the browser a token twice: in a cookie and in a
   hidden field of the form.
2. When the form is sent, both must be there and be equal.
3. The token is a random part and a signature made with the SECRET_KEY. So a
   token that did not come from this site is refused, even if it is in both
   places.

Another website can make a browser send a form to us, but it cannot read our
cookie, so it cannot fill in the hidden field.

The hidden field holds the token in disguise, and every page another one
(disguise). Pages are sent packed, and somebody who sees the size of many
packed pages could otherwise guess the token bit by bit (the BREACH attack).

The token is random and says nothing about the visitor. The cookie is gone when
the browser is closed.
"""

import binascii
import hmac
import secrets
from base64 import urlsafe_b64decode, urlsafe_b64encode

from flask import Flask, current_app, g, render_template, request

from .settings import DEVELOPMENT

COOKIE_NAME = "vama_form"
FIELD_NAME = "csrf_token"

# Every POST is checked except these:
EXEMPT_PAGES = (
    "place_search",  # only looks up town names and changes nothing
    "payment_notice",  # sent by the payment company, which has no cookie
    "return_from_payment",  # the same, and it only leads to the order page
    "payu_back",  # PayU's answer, sealed with the salt (payu_page.py)
)


def signature(random_part: str, key: str) -> str:
    """Takes the random part of a token and the SECRET_KEY. Gives its seal."""
    message = f"form token {random_part}"
    return hmac.new(key.encode(), message.encode(), "sha256").hexdigest()


def make_token(key: str) -> str:
    """Takes the SECRET_KEY. Gives a new token."""
    random_part = secrets.token_urlsafe(24)
    return f"{random_part}.{signature(random_part, key)}"


def is_signed(token: str, key: str) -> bool:
    """Takes a token and the SECRET_KEY. Gives True if we made that token."""
    random_part, _, seal = token.partition(".")
    if not random_part:
        return False
    # As bytes, because compare_digest refuses text with unusual letters.
    right_seal = signature(random_part, key)
    return secrets.compare_digest(seal.encode(), right_seal.encode())


def mixed(one: bytes, other: bytes) -> bytes:
    """Takes two texts of the same length. Gives them mixed (XOR)."""
    return bytes(a ^ b for a, b in zip(one, other, strict=True))


def disguise(token: str) -> str:
    """Takes a token. Gives it mixed with random bytes, and those bytes in
    front. It looks different every time and says nothing without both."""
    plain = token.encode()
    noise = secrets.token_bytes(len(plain))
    return urlsafe_b64encode(noise + mixed(noise, plain)).decode()


def undisguise(field: str) -> str:
    """Takes what came in the hidden field. Gives the token in it, or the
    field itself if it is not in disguise."""
    if "." in field:  # the token itself has one, the disguise never
        return field
    try:
        both = urlsafe_b64decode(field.encode())
        half = len(both) // 2
        return mixed(both[:half], both[half:]).decode()
    except (binascii.Error, ValueError):  # also a UnicodeError
        return field


def csrf_token() -> str:
    """Gives the text for the hidden field: the visitor's token in disguise.
    All forms of one page get the same.

    It also notes that this page holds a token, so that no shared cache may
    keep the page (cache_headers.py).
    """
    g.page_has_form_token = True
    if "form_token" not in g:
        g.form_token = disguise(visitor_token())
    return g.form_token


def visitor_token() -> str:
    """Gives the visitor's token. Makes a new one if there is none yet."""
    key = current_app.config["SECRET_KEY"]
    token = request.cookies.get(COOKIE_NAME, "")
    if is_signed(token, key):
        return token
    g.new_csrf_token = make_token(key)
    return g.new_csrf_token


def form_is_ours() -> bool:
    """Looks at the form being sent. Gives True if it comes from our pages.

    Browsers say themselves whether a form was sent from a page of the same
    site (Sec-Fetch-Site), and no page can write that header. So a form also
    counts when its token is old: after a restart without SECRET_KEY, or when
    two tabs were opened at once and only one got the cookie. Without the
    header, as in old browsers, the token decides.
    """
    if request.headers.get("Sec-Fetch-Site") == "same-origin":
        return True
    from_cookie = request.cookies.get(COOKIE_NAME, "")
    from_form = undisguise(request.form.get(FIELD_NAME, ""))
    if not is_signed(from_cookie, current_app.config["SECRET_KEY"]):
        return False
    return secrets.compare_digest(from_cookie.encode(), from_form.encode())


def add_csrf_protection(app: Flask) -> None:
    """Takes the app. Checks all its forms from now on."""
    is_public = app.config["ENV_NAME"] != DEVELOPMENT

    @app.context_processor
    def token_for_templates() -> dict:
        """Lets templates write {{ csrf_token() }}."""
        return {"csrf_token": csrf_token}

    @app.before_request
    def check_form():
        """Stops a form that has no token or a wrong one."""
        if request.method != "POST":
            return None
        # No endpoint means the address is unknown, which gives a 404 page.
        if request.endpoint is None or request.endpoint in EXEMPT_PAGES:
            return None
        if form_is_ours():
            return None
        return render_template(
            "message.html",
            title="Please send the form again",
            text="For your safety we only accept forms opened on this site, "
                 "and this one could not be checked. Go back, reload the page "
                 "and try again. If it keeps happening, allow cookies for "
                 "this site.",
        ), 400

    @app.after_request
    def send_cookie(response):
        """Adds the cookie when this answer holds a new token."""
        if "new_csrf_token" in g:
            response.set_cookie(
                COOKIE_NAME,
                g.new_csrf_token,
                httponly=True,
                samesite="Lax",
                # On a public site always, also if a proxy hides the https.
                secure=is_public or request.is_secure,
            )
        return response
