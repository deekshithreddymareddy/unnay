"""Mend an address that is almost right.

Links travel through WhatsApp and are typed by hand. "/order/abc." with the
full stop of the sentence, "/panchang/" and "/Panchang" are then not found,
though it is clear what was meant.
"""

from urllib.parse import quote

from flask import Flask, redirect, request
from werkzeug import Response
from werkzeug.exceptions import HTTPException

# What can stand after a link in a text. A hyphen or an underscore can be the
# end of a secret, so they stay.
SIGNS_AFTER = "/.,;:!)]}>'\"*…।"
# These addresses hold a secret in which big and small letters differ.
SECRET_STARTS = ("/kundli/", "/order/", "/gift/", "/test-payment/", "/payu/")


def near_address(app: Flask, path: str) -> str:
    """Takes a path that was not found. Gives the one that was meant, or ""
    if the site has no page of that shape."""
    meant = path.rstrip(SIGNS_AFTER)
    if not meant.startswith(SECRET_STARTS):
        meant = meant.lower()
    if meant in ("", path):
        return ""
    try:
        app.url_map.bind("").match(meant, method="GET")
    except HTTPException:
        return ""
    return meant


def lead_to(path: str) -> Response:
    """Takes the path that was meant. Leads there and keeps what stands
    behind the question mark, such as a referral code."""
    query = request.query_string.decode("latin-1")
    return redirect(quote(path) + (f"?{query}" if query else ""), 302)


def add_near_addresses(app: Flask) -> None:
    """Takes the app. Takes the signs behind an address away before a page
    looks for it, because a private page has its own words for a wrong link."""

    @app.before_request
    def without_signs():
        """Leads an address with a sign behind it to the one without."""
        if request.method not in ("GET", "HEAD") or request.path == "/":
            return None
        if request.path[-1] not in SIGNS_AFTER:
            return None
        meant = near_address(app, request.path)
        return lead_to(meant) if meant else None
