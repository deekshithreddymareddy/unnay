"""Sends pages, the style sheet, scripts and drawings in a smaller, packed form.

A page is 25 to 280 KB of text, and packed about a fifth of it, which a phone
with a weak connection feels.

The size of a packed page can give away parts of a secret in it, if somebody
can put text of their own into the same page and see the size (the BREACH
attack). So a page may only hold secrets that this cannot reach:
- The token of a form looks different on every page (csrf.disguise).
- The pages of a kundli or an order open only with the secret in their
  address. Who can open them knows it already.
- The owner's pages are left unpacked. They have few visitors and the most
  secrets.
"""

import gzip

from flask import request

PACKED_TYPES = (
    "text/css", "text/javascript", "application/javascript", "image/svg+xml",
)
SMALLEST = 1000  # bytes. Packing less than this saves nothing.
LEVEL = 6  # 9 takes a quarter more time and saves nothing
UNPACKED_PAGES = "/owner/"


def pack_static_file(response):
    """Takes the answer for a static file. Gives it packed if that helps.

    Nothing changes for pictures and fonts, which are packed already, and for
    browsers that did not ask for the gzip form.
    """
    if response.mimetype not in PACKED_TYPES:
        return response
    return pack(response)


def pack_page(response):
    """Takes the answer for a page. Gives it packed, unless it is one of the
    owner's pages or no page at all."""
    if response.mimetype != "text/html":
        return response
    if request.path.startswith(UNPACKED_PAGES):
        return response
    return pack(response)


def pack(response):
    """Takes an answer with text. Gives it packed if the browser asked."""
    response.vary.add("Accept-Encoding")
    if response.status_code != 200 or request.method == "HEAD":
        return response
    if request.accept_encodings["gzip"] <= 0:
        return response

    response.direct_passthrough = False  # so that the file can be read here
    content = response.get_data()
    if len(content) < SMALLEST:
        return response
    response.set_data(gzip.compress(content, LEVEL, mtime=0))
    response.headers["Content-Encoding"] = "gzip"
    # Ranges would count the bytes of the file, not of the packed form.
    response.headers.pop("Accept-Ranges", None)
    # A weak mark says: the same content, but not the same bytes.
    mark, _ = response.get_etag()
    if mark:
        response.set_etag(mark, weak=True)
    return response
