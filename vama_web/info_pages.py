"""Method, about and policy pages, and the files that search engines read."""

from datetime import timedelta
from pathlib import Path

from flask import Flask, Response, abort, render_template, request, url_for

from vama.question_strength import POINT_RULES
from vama.reports import EVERY_REPORT
from vama.reports.base import Report

from .samples import sample_report_for

# Pages that search engines may list. Kundli and order pages are private.
PUBLIC_PAGES = (
    "home", "sample_report", "method", "about", "privacy", "terms",
    "refund_policy", "contact", "fair_selling",
)

ABOUT_PHOTO = "about-photo.jpg"


def site_address(app: Flask) -> str:
    """Gives the site's public address without a slash at the end.

    SITE_URL wins. Without it, the address the visitor used is taken.
    """
    if app.config["SITE_URL"]:
        return app.config["SITE_URL"].rstrip("/")
    return request.url_root.rstrip("/")


def method_text(report: Report) -> list[str]:
    """Takes a report. Gives the paragraphs on how it was worked out.

    They are the same in every report of that kind, so the method page can
    never say something else than the reports do.
    """
    for item in report.sections:
        if item["id"] == "method":
            return item["paragraphs"]
    return []


def share_picture() -> str:
    """Gives the address of the picture shown when this page is shared.

    Each report has its own picture. All other pages share one.
    """
    report_id = (request.view_args or {}).get("report_id", "")
    for report in EVERY_REPORT:
        if report.id == report_id:
            return url_for("static", filename=f"share-{report.id}.png")
    return url_for("static", filename="share.png")


def add_info_pages(app: Flask) -> None:
    """Takes the app and adds the routes in this file to it."""
    photo = Path(app.static_folder) / ABOUT_PHOTO

    @app.context_processor
    def page_address() -> dict:
        """Gives every template the full addresses its meta tags need."""
        address = site_address(app)
        public_url = ""
        if request.endpoint in PUBLIC_PAGES:
            public_url = address + url_for(
                request.endpoint, **(request.view_args or {})
            )
        return {
            "public_url": public_url,
            "share_image_url": address + share_picture(),
        }

    @app.get("/about")
    def about():
        """Gives the page about who builds the site."""
        return render_template("about.html", has_photo=photo.exists())

    @app.get("/method")
    def method():
        """Gives the page that explains every rule, with its source."""
        samples = []
        for kind in EVERY_REPORT:
            report = sample_report_for(kind, app.config["NOW"]())
            samples.append({"kind": kind, "text": method_text(report)})
        return render_template(
            "method.html", reports=samples, strength_rules=POINT_RULES
        )

    @app.get("/privacy")
    def privacy():
        """Gives the privacy page."""
        return render_template("privacy.html")

    @app.get("/terms")
    def terms():
        """Gives the terms page."""
        return render_template("terms.html")

    @app.get("/refund-policy")
    def refund_policy():
        """Gives the refund page."""
        return render_template("refund_policy.html")

    @app.get("/contact")
    def contact():
        """Gives the contact page."""
        return render_template("contact.html")

    @app.get("/.well-known/security.txt")
    def security_txt():
        """Tells people who found a security hole where to write (RFC 9116)."""
        contact = app.config["CONTACT"]
        if not contact:
            abort(404)
        ends = app.config["NOW"]() + timedelta(days=180)
        way = f"mailto:{contact}" if "@" in contact else f"tel:{contact}"
        lines = [
            f"Contact: {way.replace(' ', '')}",
            f"Expires: {ends:%Y-%m-%dT00:00:00Z}",
            "Preferred-Languages: en",
        ]
        return Response("\n".join(lines) + "\n", mimetype="text/plain")

    @app.get("/favicon.ico")
    def favicon():
        """Gives the icon at the address browsers try by themselves."""
        return app.send_static_file("favicon.ico")

    @app.get("/robots.txt")
    def robots():
        """Gives the rules for search engines.

        Kundli and order pages are not blocked here on purpose. They carry a
        "noindex" tag, and a search engine must open a page to see that tag.
        """
        lines = [
            "User-agent: *",
            "Allow: /",
            f"Sitemap: {site_address(app)}{url_for('sitemap')}",
        ]
        return Response("\n".join(lines) + "\n", mimetype="text/plain")

    @app.get("/sitemap.xml")
    def sitemap():
        """Gives the list of public pages as XML."""
        addresses = []
        for page in PUBLIC_PAGES:
            if page == "sample_report":
                for report in EVERY_REPORT:
                    path = url_for(page, report_id=report.id)
                    addresses.append(site_address(app) + path)
            else:
                addresses.append(site_address(app) + url_for(page))
        # Other parts of the site add functions here that give the paths of
        # their own public pages, such as learn.py for /learn.
        for more_paths in app.extensions.get("sitemap", []):
            for path in more_paths():
                addresses.append(site_address(app) + path)
        xml = render_template("sitemap.xml", addresses=addresses)
        return Response(xml, mimetype="application/xml")
