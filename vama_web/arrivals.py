"""Where visitors come from: Google, Instagram, a partner's link and so on.

The owner needs to know which post, ad or search brings people. So each visit
that begins on one of our public pages adds one to a number for that day, such
as "on 29 December 2026, 12 visits came from Google" (the table of counts.py).
Nothing is kept about the visitor, no cookie is set, and the address they came
from is only looked at.

How a visit is recognised: our pages never tell where a click came from
(Referrer-Policy: no-referrer), so a click inside the site looks like a visit
from nowhere. But browsers say themselves whether a page was opened from the
same site (Sec-Fetch-Site), and that is not a new visit. A browser too old to
say it counts only if it names another site or brings a code (?ref=).

The Back button and a reload repeat the first request with the same words, so
they would count again. By then the browser has the cookie of the forms
(csrf.py), which goes when the browser is closed. Who has it is no new visit.
Only whether it is there is looked at. So somebody who comes twice without
closing the browser counts once.

Many apps, WhatsApp above all, do not say that a visitor comes from them.
These visits stand under NOBODY. A link with a code (referrals.py) tells them
apart, and shows the orders too.
"""

from collections.abc import Mapping
from urllib.parse import urlsplit

from flask import Request

from .csrf import COOKIE_NAME

NOBODY = "none"
OTHER = "other"
# The name in the table, and the words of the owner's page.
SOURCES = {
    "google": "Google",
    "google-ads": "Google ads",
    "search": "Other search engines",
    "instagram": "Instagram",
    "facebook": "Facebook",
    "meta": "Instagram or Facebook, not said which",
    "youtube": "YouTube",
    "whatsapp": "WhatsApp, where it says so",
    "telegram": "Telegram",
    "x": "X (Twitter)",
    "ai": "AI assistants, such as ChatGPT",
    OTHER: "Other websites",
    NOBODY: "Not said: WhatsApp and other apps, typed or saved addresses",
}
# The end of the address of a website, or of an Android app.
SITES = {
    "instagram.com": "instagram", "com.instagram.android": "instagram",
    "facebook.com": "facebook", "fb.com": "facebook", "fb.me": "facebook",
    "messenger.com": "facebook", "com.facebook.katana": "facebook",
    "youtube.com": "youtube", "youtu.be": "youtube",
    "com.google.android.youtube": "youtube",
    "whatsapp.com": "whatsapp", "wa.me": "whatsapp",
    "com.whatsapp": "whatsapp",
    "telegram.org": "telegram", "t.me": "telegram",
    "org.telegram.messenger": "telegram",
    "twitter.com": "x", "x.com": "x", "t.co": "x",
    "chatgpt.com": "ai", "openai.com": "ai", "perplexity.ai": "ai",
    "gemini.google.com": "ai", "claude.ai": "ai", "copilot.microsoft.com": "ai",
    "bing.com": "search", "duckduckgo.com": "search",
    "ecosia.org": "search", "yandex.com": "search", "search.brave.com": "search",
    "com.google.android.googlequicksearchbox": "google",
    "mail.google.com": OTHER,
}
# Words in the names of the browsers inside these apps.
APP_BROWSERS = {"instagram": "instagram", "fban/": "facebook",
                "fbav/": "facebook"}
# What a visitor reads for them (app_around).
APP_NAMES = {"instagram": "the Instagram app", "facebook": "the Facebook app"}
# Android puts this into the name of the browser inside any other app.
INSIDE_AN_APP = "; wv)"
# These parts of an address hold a secret. Who opens one is no new visitor.
PRIVATE_PARTS = ("token", "code", "payment_id")
# The pages of the owner and the steps of a payment.
NOT_COUNTED = ("/owner/", "/payu", "/payment", "/test-payment")


def source_of_site(address: str) -> str:
    """Takes the address a visitor came from, or "". Gives its name in
    SOURCES."""
    try:
        site = urlsplit(address)
        host = (site.hostname or "").removesuffix(".")
    except ValueError:
        return OTHER
    if not host:
        return NOBODY
    parts = host.split(".")
    for start in range(len(parts)):
        name = SITES.get(".".join(parts[start:]))
        if name:
            return name
    if site.scheme == "android-app":
        return OTHER
    # google.com, google.co.in and so on, but not google.example.com.
    owner = parts[-2:-1]
    if len(parts) > 2 and len(parts[-2]) <= 3:
        owner = parts[-3:-2]
    if owner == ["google"]:
        return "google"
    if owner == ["yahoo"]:
        return "search"
    return OTHER


def source_of(headers: Mapping[str, str], query: Mapping[str, str]) -> str:
    """Takes the headers and the part behind "?" of a first visit. Gives
    where it came from, as a name in SOURCES."""
    # Google adds this to the address of an ad that was clicked.
    if "gclid" in query or "gbraid" in query or "wbraid" in query:
        return "google-ads"
    source = source_of_site(headers.get("Referer", ""))
    if source not in (NOBODY, OTHER, "facebook"):
        return source
    # Links of ads on Instagram also lead over facebook.com. So the app that
    # shows our page is asked first. An ad that ran only on Instagram stood
    # with 108 of its 314 visits under Facebook.
    browser = headers.get("User-Agent", "").lower()
    for word, name in APP_BROWSERS.items():
        if word in browser:
            return name
    # Instagram and Facebook add this to every link that is tapped there.
    if "fbclid" in query:
        return "meta"
    return source


def app_around(headers: Mapping[str, str]) -> str:
    """Takes the headers of a request. Gives the app whose own browser shows
    the page, such as "the Instagram app", or "" for a normal browser.

    Such a window can open a UPI app only if its maker built that in (PayU's
    page on WebViews, https://docs.payu.in/docs/webview-for-mobile-apps).
    """
    browser = headers.get("User-Agent", "").lower()
    for word, name in APP_BROWSERS.items():
        if word in browser:
            return APP_NAMES[name]
    return "another app" if INSIDE_AN_APP in browser else ""


def is_arrival(request: Request, brings_code: bool) -> bool:
    """Takes a request for a page and whether it has an open code behind
    "?ref=". Tells whether a visit begins with it."""
    if request.path.startswith(NOT_COUNTED) or COOKIE_NAME in request.cookies:
        return False
    if any(part in (request.view_args or {}) for part in PRIVATE_PARTS):
        return False
    # A page the browser loads before anybody opened it is no visit yet.
    if "prefetch" in request.headers.get("Sec-Purpose", ""):
        return False
    came_from = request.headers.get("Sec-Fetch-Site", "")
    if came_from:
        return came_from in ("none", "cross-site", "same-site")
    host = ""
    try:
        host = urlsplit(request.headers.get("Referer", "")).hostname or ""
    except ValueError:
        pass
    return brings_code or bool(host and host != request.host.split(":")[0])
