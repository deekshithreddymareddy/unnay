# SPDX-License-Identifier: AGPL-3.0-or-later
"""What Papasamyam and Dasa Sandhi are: /papasamyam.

Families in Kerala and Tamil Nadu ask for both besides the ten poruthams. The
page explains how each is counted, in the words of the Kundli Matching Report
(vama/reports/milan_south.py). Both results for two real charts are only in
that report, and the page says so. It asks for nothing.
"""

from flask import Flask, render_template, url_for

from vama.reports import find_report
from vama.reports.milan_south import (
    PAPA_LIMITS, PAPA_PARAGRAPHS, SANDHI_LIMITS, SANDHI_PARAGRAPH,
)

from .guna_score import MILAN_ID
from .info_pages import site_address


def add_papasamyam(app: Flask) -> None:
    """Takes the app. Adds the page, and lists it in the sitemap."""
    app.extensions.setdefault("sitemap", []).append(
        lambda: [url_for("papasamyam")]
    )

    @app.get("/papasamyam")
    def papasamyam():
        """Gives the explanation of both checks."""
        return render_template(
            "papasamyam.html", report=find_report(MILAN_ID),
            papa_rules=PAPA_PARAGRAPHS, papa_limits=PAPA_LIMITS,
            sandhi_rule=SANDHI_PARAGRAPH, sandhi_limits=SANDHI_LIMITS,
            public_url=site_address(app) + url_for("papasamyam"),
        )
