"""The owner's buttons for links with a code, on the page /owner/stats.

A link with a code (?ref=DIWALI-REEL, referrals.py) shows how many visits,
kundlis and sales one post, ad or partner brought. The owner makes and closes
the codes here. Only the owner's key opens it.
"""

import logging

from flask import Flask, redirect, request, url_for

from .owner_page import check_owner_key
from .referrals import LONGEST_LABEL, ReferralStore, read_ref_code

log = logging.getLogger(__name__)

# What the page says after a button, by the word in its address.
DONE = {
    "made": "The link is ready. Copy it from the table below.",
    "closed": "The link is closed. New orders no longer count for it.",
    "bad": "A code has 3 to 20 letters, digits and hyphens, such as "
           "DIWALI-REEL. Nothing was made.",
    "taken": "That code already exists. Choose another one, so that the "
             "numbers of two links never mix.",
    "gone": "That code is unknown or already closed.",
}


def add_owner_links(app: Flask, referrals: ReferralStore) -> None:
    """Takes the app and the codes. Adds the two buttons."""

    @app.context_processor
    def link_words() -> dict:
        """Gives the owner's page what the last button did."""
        return {"link_done": DONE.get(request.args.get("link", ""), ""),
                "link_failed": request.args.get("link") in (
                    "bad", "taken", "gone"),
                "longest_label": LONGEST_LABEL}

    @app.post("/owner/links")
    def owner_links():
        """Takes a code and what to do with it. Goes back to the page."""
        owner_key = check_owner_key(app)
        now = app.config["NOW"]()
        code = read_ref_code(request.form.get("code", ""))
        if request.form.get("action") == "close":
            done = "closed" if referrals.close(code, now) else "gone"
        elif not code:
            done = "bad"
        else:
            label = " ".join(request.form.get("label", "").split())
            done = "made" if referrals.add(code, label, now) else "taken"
        log.info("Link %s: %s", code or "-", done)
        return redirect(url_for(
            "owner_stats", key=owner_key, link=done, _anchor="codes",
        ), 303)
