"""Which answers a browser or Cloudflare may keep, and for how long.

Private pages hold birth details, an order or a secret token in their
address, so nobody may keep them: "private, no-store", as before.

Public pages are the same for everyone (the learn pages, the method, the
sample reports and their PDFs, the policies, the sitemap). They may be kept
for a few minutes, so that a launch spike is mostly served by Cloudflare. A
page is only public if all of these hold:
- its endpoint is in PUBLIC_PAGES;
- it was a GET or HEAD request with the answer 200;
- it holds no form token. A form token belongs to one visitor (csrf.py), so
  a kept page with a form would give it to the next visitor, and the form
  would fail for them. The first page has the birth form, so it stays
  private;
- it sets no cookie.

Static files: the style sheet and the scripts are linked with "?v=" and a
hash of their content (static_version), so a new version has a new address
and the old one may be kept for a year. Other static files, and an address
with an old or no version, are kept for an hour.
"""

import hashlib
from functools import lru_cache
from pathlib import Path

from flask import Flask, Response, g, request

# The endpoints of pages that are the same for every visitor.
PUBLIC_PAGES = {
    "home", "learn_index", "learn_page", "method", "sample_report",
    "sample_pdf", "sample_family_page", "about", "contact", "privacy",
    "terms", "refund_policy", "fair_selling",
    "robots", "sitemap", "packs_page", "gift_page", "guna_milan",
    "love_or_arranged", "find_report", "wedding_dates",
    "wedding_dates_start", "muhurat_index", "muhurat", "rashifal_start",
    "rashifal", "rashifal_today", "rashifal_today_sign", "sade_sati",
    "sade_sati_sign", "marriage_age", "mangal_dosha", "guna_meaning",
    "app_check", "varshphal", "kharmas",
    "future_spouse", "birth_signs", "job_or_business", "which_career",
    "raj_yoga", "kaal_sarp", "pitra_dosh", "money_style", "life_abroad",
    "numerology", "free_tool_list", "love_match", "papasamyam",
    "not_matching",
    "eclipses", "ekadashi", "purnima", "amavasya", "ekadashi_file",
    "purnima_file", "amavasya_file", "festivals", "festivals_file",
    "transits_start", "transits", "marriage_delay", "government_job",
    "mahadasha", "chaturmas", "chaturmas_file", "upapada", "job_timing",
    "exam_timing", "my_year", "find_love", "parents_agree",
    "no_birth_time", "sade_sati_marriage",
    "pradosh", "pradosh_file", "sankashti", "sankashti_file",
}
# Pages: short, so a change to the site shows soon.
PUBLIC_PAGE = "public, max-age=300"
# Files that change at most once a day, such as the sample PDFs.
PUBLIC_FILE = "public, max-age=3600"
PRIVATE = "private, no-store"
# The page that answers a form: the free answer, or the form with errors. The
# browser may show it again on Back, but asks first on every other visit.
# With "no-store", Back from an order page to a free answer ended in the
# browser's own error page ("Confirm form resubmission").
PRIVATE_FORM = "private, no-cache"
# Answers to a form that Back must not show again: the form for PayU, which
# works once, and the owner's pages.
NEVER_SHOWN_AGAIN = {
    "payu_pay", "mark_paid_by_hand", "send_waiting_mail", "decide_review",
}
# A static file whose address holds the hash of its content.
VERSIONED = "public, max-age=31536000, immutable"
UNVERSIONED = "public, max-age=3600"
FILE_ENDPOINTS = {
    "sample_pdf", "sample_family_page", "robots", "sitemap",
}
# Static files that are linked with "?v=".
VERSIONED_ENDINGS = (".css", ".js")


@lru_cache(maxsize=256)
def file_hash(path: str, changed: int) -> str:
    """Takes a file's path and its change time. Gives a short content hash.

    The change time is part of the key, so an edited file gets a new hash.
    """
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:10]


def static_version(folder: str, filename: str) -> str:
    """Takes the static folder and a file name in it. Gives the hash of
    its content, or "" if it is not a style sheet or script or not there."""
    if not filename.endswith(VERSIONED_ENDINGS):
        return ""
    path = Path(folder) / filename
    try:
        changed = path.stat().st_mtime_ns
    except (FileNotFoundError, NotADirectoryError):
        return ""
    return file_hash(str(path), changed)


def page_rule(response: Response) -> str:
    """Takes the answer to a page. Gives its Cache-Control header."""
    if (
        request.method == "POST" and response.mimetype == "text/html"
        and response.status_code < 500
        and request.endpoint not in NEVER_SHOWN_AGAIN
    ):
        return PRIVATE_FORM
    if request.endpoint not in PUBLIC_PAGES:
        return PRIVATE
    if request.method not in ("GET", "HEAD") or response.status_code != 200:
        return PRIVATE
    if g.get("page_has_form_token") or response.headers.get("Set-Cookie"):
        return PRIVATE
    if request.endpoint in FILE_ENDPOINTS:
        return PUBLIC_FILE
    return PUBLIC_PAGE


def static_rule(folder: str) -> str:
    """Takes the static folder. Gives the Cache-Control header for the
    static file of this request."""
    filename = (request.view_args or {}).get("filename", "")
    wanted = request.args.get("v", "")
    if wanted and wanted == static_version(folder, filename):
        return VERSIONED
    return UNVERSIONED


def add_static_versions(app: Flask) -> None:
    """Takes the app. Adds "?v=" and the content hash to the addresses of
    the style sheets and scripts that templates make with url_for."""

    @app.url_defaults
    def add_version(endpoint: str, values: dict) -> None:
        """Adds v to a static address that has none."""
        if endpoint != "static" or "v" in values:
            return
        version = static_version(app.static_folder, values.get("filename", ""))
        if version:
            values["v"] = version
