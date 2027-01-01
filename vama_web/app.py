"""Flask application: pages and routes."""

import subprocess
import sys
from pathlib import Path

# If someone runs this file directly (the Run button in VS Code), start the
# website with the app.py in the main folder. This must come before the imports
# below, which only work when this file is loaded as part of vama_web.
if __name__ == "__main__":
    start_file = Path(__file__).resolve().parent.parent / "app.py"
    try:
        sys.exit(subprocess.call([sys.executable, str(start_file)]))
    except KeyboardInterrupt:
        sys.exit(0)

import calendar
from datetime import datetime, timezone

from flask import (
    Flask, abort, jsonify, redirect, render_template, request, url_for,
)

from werkzeug.middleware.proxy_fix import ProxyFix

from vama.brand import SITE_NAME
from vama.reports import (
    EVERY_REPORT, REPORTS, SEPARATE_REPORTS, find_report,
)
from vama.reports.base import MINIMUM_AGE, is_old_enough
from vama.writer import writer_from_environment

from .app_check import add_app_check
from .baby_letters import add_baby_letters
from .biodata import add_biodata
from .birth_form import read_form
from .birth_signs import add_birth_signs
from .business import add_business, business_from_environment
from .bundle import BUNDLE, rupees_text, single_prices_text
from .button_addresses import add_button_addresses
from .cache_headers import add_static_versions, page_rule, static_rule
from .catalogue import (
    ALSO_NEEDS, FREE_TOOLS, SHELF, SHELF_AFTER_MEETING, SHELF_OTHERWISE,
    how_it_works, reasons_to_trust, report_cards, shelf_cards, topic_buttons,
)
from .chart_checks import add_chart_checks
from .cleanup import KEEP_DAYS, LOG_DAYS, UNPAID_DAYS, add_cleanup
from .compress import pack_page, pack_static_file
from .counts import note_mistakes
from .csrf import add_csrf_protection
from .daily_rashifal import add_daily_rashifal
from .dasha_page import add_dasha_page
from .downloads import add_downloads
from .faq import questions_and_answers
from .eclipse_page import add_eclipse_page
from .exam_timing import add_exam_timing
from .family_page import add_family_page
from .fast_pages import add_fast_pages
from .festival_page import add_festival_page
from .file_cache import (
    DEFAULT_DRAWING_SLOTS,
    DEFAULT_SLOT_WAIT_SECONDS,
    DrawingBusy,
    FileCache,
    cache_folder,
    day_in_india,
)
from .find_love import add_find_love, is_love_season
from .found import found_for, has_lines
from .free_tools import add_free_tools
from .future_spouse import add_future_spouse
from .government_job import add_government_job
from .guna_meaning import add_guna_meaning
from .guna_score import add_guna_score
from .info_pages import add_info_pages, site_address
from .job_timing import add_job_timing
from .kharmas_page import add_kharmas_page
from .kundli_view import kundli_view, report_charts
from .learn import add_learn_pages
from .love_match import add_love_match
from .mailer import mailer_from_environment
from .marriage_delay import add_marriage_delay
from .muhurat_pages import add_muhurat_pages
from .money_abroad import add_money_abroad
from .name_match import add_name_match
from .name_rashi import add_name_rashi
from .my_year import add_my_year
from .near_address import add_near_addresses, lead_to, near_address
from .no_birth_time import add_no_birth_time
from .not_matching import add_not_matching
from .numbers_page import add_numbers_page
from .offers import find_product
from .orders import OrderStore
from .panchang_pages import add_panchang_pages
from .papa_page import add_papasamyam
from .parents_agree import add_parents_agree
from .pitra_page import add_pitra_page
from .places import default_index
from .quick_checks import add_quick_checks
from .rashi_pairs import add_rashi_pairs
from .rashifal import add_rashifal_pages, new_year_block
from .receipts import add_receipts
from .rate_limit import DEFAULT_LIMITS, add_rate_limits
from .sade_sati_marriage import add_sade_sati_marriage
from .sade_sati_pages import add_sade_sati_pages
from .samples import (
    LENGTH_NOTE, LENGTH_NOTES, SAMPLE_DETAILS, SAMPLE_PERSON, sample_chart,
    sample_partner, sample_report_for,
)
from .scenes import scene_svg
from .saved_charts import ChartStore, chart_from_birth
from .settings import (
    TEST_MODE, check_environment, environment_name, is_placeholder,
    payment_mode, payments_for_mode, proxy_count, read_setting, source_url,
)
from .shop import add_shop
from .star_doshas import add_star_doshas
from .star_partners import add_star_partners
from .star_tools import FIRST_CITY, add_star_tools
from .tool_list import add_tool_list
from .structured_data import (
    faq_data, free_tool_data, product_data, site_data,
)
from .transit_page import add_transit_page
from .upapada_page import add_upapada
from .varshphal_page import add_varshphal
from .waiting_page import add_waiting_page
from .wedding_season import wedding_season
from .wheel import wheel_points
from .words import add_words
from .work_checks import add_work_checks

# How long the page for a busy moment (DrawingBusy) waits before it tries
# again. About the time it takes to draw two report PDFs.
BUSY_RETRY_SECONDS = 5

SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'none'; style-src 'self'; script-src 'self'; "
        "img-src 'self'; font-src 'self'; connect-src 'self'; "
        "form-action 'self'; base-uri 'none'; frame-ancestors 'none'"
    ),
    # The address of a private page is its key, so never pass it on.
    "Referrer-Policy": "no-referrer",
    # No window from another site can reach into ours, and ours into none.
    # The page also gets a fresh start in the browser: it does not have to
    # wait while the browser clears away the empty page that was there before,
    # which on a phone took up to a second.
    "Cross-Origin-Opener-Policy": "same-origin",
    "X-Content-Type-Options": "nosniff",
    # The site uses none of these, so nothing on it can ask for them.
    "Permissions-Policy": (
        "camera=(), microphone=(), geolocation=(), payment=(), usb=()"
    ),
}


def configure(app: Flask, config: dict | None) -> None:
    """Takes the new app and optional settings, and fills in app.config."""
    app.config["NOW"] = lambda: datetime.now(timezone.utc)
    app.config["ENV_NAME"] = environment_name()
    # Signs the form tokens. A public site does not start without it.
    app.config["SECRET_KEY"] = read_setting("SECRET_KEY")
    app.config["PAYMENT_MODE"] = payment_mode()
    # An email address or phone number for people who need help.
    app.config["CONTACT"] = read_setting("VAMA_CONTACT")
    app.config["SITE_URL"] = read_setting("SITE_URL")
    # Where the source code is published, such as a GitHub page.
    app.config["SOURCE_URL"] = source_url()
    app.config["PROXY_COUNT"] = proxy_count()
    app.config["RATE_LIMITS"] = dict(DEFAULT_LIMITS)
    # No form here needs more than a few KB. Without a limit, one request with a
    # huge file could fill the disk.
    app.config["MAX_CONTENT_LENGTH"] = 256 * 1024
    # One file for saved charts, orders and reports.
    app.config["ORDERS_DB"] = Path(app.instance_path) / "orders.db"
    app.config.update(config or {})
    if "BUSINESS" not in app.config:
        # Who sells here: name, address, grievance officer (business.py).
        app.config["BUSINESS"] = business_from_environment()

    if "WRITER" not in app.config:
        app.config["WRITER"] = writer_from_environment()
    if "PAYMENTS" not in app.config:
        app.config["PAYMENTS"] = payments_for_mode(app.config["PAYMENT_MODE"])
    if "MAILER" not in app.config:
        app.config["MAILER"] = mailer_from_environment()
    check_environment(app.config)

    payments = app.config["PAYMENTS"]
    if payments and payments.is_test:
        if app.config["PAYMENT_MODE"] != TEST_MODE:
            raise RuntimeError(
                "Pretend payments need PAYMENT_MODE=test. Otherwise anyone "
                "could get a report without paying."
            )


def security_headers(app: Flask) -> dict[str, str]:
    """Takes the app. Gives the headers to send with every page."""
    headers = dict(SECURITY_HEADERS)
    payments = app.config["PAYMENTS"]
    if payments and payments.checkout_origin:
        # The Pay button's form leads there. Browsers also check each place
        # that address sends them on to, such as Razorpay's own payment page
        # after its short link, so a provider may name those as well.
        origins = [payments.checkout_origin]
        origins += getattr(payments, "redirect_origins", ())
        policy = headers["Content-Security-Policy"]
        headers["Content-Security-Policy"] = policy.replace(
            "form-action 'self'",
            f"form-action 'self' {' '.join(origins)}",
        )
    return headers


def create_app(config: dict | None = None) -> Flask:
    """Takes optional settings, used by the tests. Gives the website."""
    app = Flask(__name__)
    configure(app, config)
    app.jinja_env.trim_blocks = True
    app.jinja_env.lstrip_blocks = True

    proxies = app.config["PROXY_COUNT"]
    if proxies:
        # Take the visitor's address from the proxy. Without a proxy anyone
        # could write a false address there, so this is off by default.
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=proxies, x_proto=proxies)

    payments = app.config["PAYMENTS"]
    headers = security_headers(app)
    places = default_index()
    charts = ChartStore(app.config["ORDERS_DB"])
    sample_charts = report_charts(sample_chart(), sample_partner())

    def log_fault(fault) -> None:
        """Takes a fault. Writes it to the log without the page's address.

        Flask would log the address, and the address of a private page is its
        key.
        """
        app.logger.error(
            "Fault in %s [%s]", request.endpoint, request.method,
            exc_info=fault,
        )

    app.log_exception = log_fault

    add_words(app)
    add_static_versions(app)
    app.jinja_env.globals["site_name"] = SITE_NAME
    app.jinja_env.filters["scene"] = scene_svg
    # Amounts in paise, written as people read them: "₹2,588".
    app.jinja_env.filters["rupees"] = rupees_text

    # These run before every page, in this order.
    add_csrf_protection(app)
    add_rate_limits(app)
    add_cleanup(app)

    @app.context_processor
    def page_facts() -> dict:
        """Gives every template what it needs to describe the site honestly."""
        ai_writes = not app.config["WRITER"].is_sample
        made_how_fast = "Made instantly"
        if ai_writes:
            made_how_fast = "Ready in a few minutes"
        return {
            "ai_writes": ai_writes,
            "made_how_fast": made_how_fast,
            "test_mode": app.config["PAYMENT_MODE"] == TEST_MODE,
            "sales_on": app.config["PAYMENTS"] is not None,
            # The prices of single reports, such as "₹299, ₹399 or ₹499".
            "single_prices": single_prices_text(EVERY_REPORT),
            "free_tools": FREE_TOOLS,
            "paid_reports": EVERY_REPORT,
            "report_cards": report_cards(REPORTS),
            "separate_cards": report_cards(SEPARATE_REPORTS),
            "topic_buttons": topic_buttons(REPORTS),
            # Called only where cards are shown: the first call of a day
            # writes the samples.
            "sample_of": lambda kind: sample_report_for(
                kind, app.config["NOW"]()
            ),
            "also_needs": ALSO_NEEDS,
            "bundle": BUNDLE,
            "minimum_age": MINIMUM_AGE,
            "keep_days": KEEP_DAYS,
            "unpaid_days": UNPAID_DAYS,
            "log_days": LOG_DAYS,
        }

    def form_page(form=None, status=200):
        """Takes a form with errors, or None. Gives the first page.

        Someone who clicked a paid report comes here first, with its id in
        "report". The page then says to make the free kundli first. The link
        of our reel "When will you meet your spouse?" has "ask=spouse". Then
        the page begins with that question, and the kundli with its answer
        (meeting.py).
        """
        values = {}
        errors = {}
        choices = []
        clock_choices = []
        if form:
            values = form.values
            errors = form.errors
            note_mistakes(errors)
            choices = form.choices
            clock_choices = form.clock_choices
        ai_writes = not app.config["WRITER"].is_sample
        questions = questions_and_answers(ai_writes, payments is not None)
        # "Open source" is only said once the real address is set.
        published_source = app.config["SOURCE_URL"]
        if is_placeholder(published_source):
            published_source = ""
        address = site_address(app)
        now = app.config["NOW"]()
        sample_kind = find_report("spouse")
        page = render_template(
            "home.html",
            # One chart and one report of the made-up person, as a preview.
            person=SAMPLE_PERSON,
            sample_drawing=sample_charts["d1"]["drawing"],
            sample=sample_report_for(sample_kind, now),
            sample_price=sample_kind.price,
            steps=how_it_works(payments is not None, ai_writes),
            reasons=reasons_to_trust(published_source),
            questions=questions,
            structured_data=[
                site_data(address), free_tool_data(address),
                faq_data(questions),
            ],
            values=values,
            errors=errors,
            choices=choices,
            clock_choices=clock_choices,
            months=list(calendar.month_name)[1:],
            wheel=wheel_points(200, 180),
            wanted=find_product(request.values.get("report", "")),
            shelf=shelf_cards(EVERY_REPORT, SHELF),
            asks_for_spouse=request.values.get("ask") == "spouse",
            new_year=new_year_block(day_in_india(now)),
            love_season=is_love_season(day_in_india(now)),
            wedding_season=wedding_season(
                app.extensions["city_places"][FIRST_CITY], day_in_india(now)
            ),
        )
        return page, status

    @app.after_request
    def add_headers(response):
        """Takes each answer before it is sent and adds the headers."""
        for name, value in headers.items():
            response.headers.setdefault(name, value)
        if request.endpoint in ("static", "favicon"):
            response.headers["Cache-Control"] = static_rule(app.static_folder)
            return pack_static_file(response)
        # Pages that are the same for everyone may be kept for a while, all
        # others are private (see cache_headers.py). The browser may keep the
        # form with errors, so that its Back button can show it again.
        response.headers["Cache-Control"] = page_rule(response)
        return pack_page(response)

    @app.get("/")
    def home():
        """Gives the first page with an empty birth form."""
        return form_page()

    @app.post("/places")
    def place_search():
        """Takes the typed text. Gives matching places as JSON for places.js.

        It is sent by POST because server logs keep addresses, and a birth
        place does not belong there.
        """
        found = []
        for place in places.suggest(request.form.get("q", "")):
            found.append({"id": place.id, "label": place.label})
        return jsonify(found)

    @app.post("/kundli")
    def save_kundli():
        """Takes the birth form, saves it and goes to its private page.

        If a paid report was clicked before, the page opens at its card. After
        the question of our reel it opens at the answer (_meet_first.html).
        """
        now = app.config["NOW"]()
        form = read_form(request.form, places, now)
        if form.errors:
            return form_page(form, 400)
        token = charts.save(form.birth_details(), now)
        wanted = find_product(request.form.get("report", ""))
        part = "meet" if request.form.get("ask") == "spouse" else None
        if wanted and payments:
            part = f"report-{wanted.id}"
        return redirect(
            url_for("show_kundli", token=token, _anchor=part), 303
        )

    @app.get("/kundli")
    def old_kundli_link():
        """Sends old links, and a reloaded form with errors, to the form."""
        return redirect(url_for("home"))

    @app.get("/kundli/<token>")
    def show_kundli(token):
        """Takes the secret token. Gives the kundli page."""
        birth = charts.get(token)
        if birth is None:
            return render_template(
                "message.html",
                title="This kundli is not here",
                text=f"Free kundlis are deleted after {KEEP_DAYS} days. Enter "
                     "the birth details again to get the same chart. If the "
                     "link is new, check it for typing mistakes.",
                kundli_gone=True,
            ), 404
        now = app.config["NOW"]()
        chart = chart_from_birth(birth)
        adult = is_old_enough(chart, now)
        offer = payments is not None and adult
        found = found_for(birth, now) if has_lines(chart, now) else None
        meeting = found.meeting if found else None
        shelf = SHELF_AFTER_MEETING if meeting else SHELF_OTHERWISE
        return render_template(
            "kundli.html", token=token, birth=birth, offer=offer, adult=adult,
            found=found.lines if found else {},
            asked=found.answers if found else [],
            meeting=meeting, shelf=shelf_cards(EVERY_REPORT, shelf),
            kinds={kind.id: kind for kind in EVERY_REPORT},
            **kundli_view(chart, now),
        )

    @app.get("/sample-report", defaults={"report_id": "spouse"})
    @app.get("/sample-report/<report_id>")
    def sample_report(report_id):
        """Takes a report id. Gives an example of it for a made-up person."""
        kind = find_report(report_id)
        if kind is None:
            abort(404)
        report = sample_report_for(kind, app.config["NOW"]())
        address = site_address(app)
        picture = url_for("static", filename=f"share-{kind.id}.png")
        really_sold = payments is not None and not payments.is_test
        product = product_data(
            kind, address + url_for("sample_report", report_id=kind.id),
            address + picture, really_sold,
            app.extensions["reviews"].rating(kind.id),
            address + url_for("refund_policy"),
        )
        return render_template(
            "sample_report.html", report=report, kind=kind,
            person=SAMPLE_PERSON, is_sample_page=True,
            details_note=SAMPLE_DETAILS.get(kind.needs, ""),
            length_note=LENGTH_NOTES.get(kind.id, LENGTH_NOTE),
            charts=sample_charts,
            structured_data=[product],
        )

    add_info_pages(app)
    add_business(app)
    add_receipts(app, OrderStore(app.config["ORDERS_DB"]))
    # Finished PDF files and pictures, kept for the next download.
    # DRAWING_SLOTS: how many requests may draw a file at once (serve.py
    # sets it from VAMA_DRAWING_SLOTS; see file_cache.py).
    app.extensions["file_cache"] = FileCache(
        cache_folder(app.config),
        app.config.get("DRAWING_SLOTS") or DEFAULT_DRAWING_SLOTS,
        app.config.get("DRAWING_SLOT_WAIT_SECONDS", DEFAULT_SLOT_WAIT_SECONDS),
    )
    add_shop(app, charts)
    add_downloads(app, charts, OrderStore(app.config["ORDERS_DB"]))
    add_family_page(app, OrderStore(app.config["ORDERS_DB"]))
    add_guna_score(app, places)
    add_free_tools(app, places)
    add_love_match(app, places)
    add_papasamyam(app)
    add_not_matching(app, places)
    add_star_tools(app, places)
    add_star_doshas(app)
    add_rashi_pairs(app)
    add_star_partners(app)
    add_guna_meaning(app)
    add_app_check(app)
    add_name_match(app)
    add_biodata(app, charts)
    add_panchang_pages(app, places)
    add_rashifal_pages(app)
    add_daily_rashifal(app, places)
    add_name_rashi(app)
    add_baby_letters(app, places)
    add_muhurat_pages(app, places)
    add_kharmas_page(app, places)
    add_waiting_page(app, places)
    add_eclipse_page(app, places)
    add_fast_pages(app, places)
    add_festival_page(app, places)
    add_transit_page(app)
    add_sade_sati_pages(app)
    add_quick_checks(app, places)
    add_future_spouse(app, places)
    add_marriage_delay(app, places)
    add_sade_sati_marriage(app, places)
    add_find_love(app, places)
    add_parents_agree(app, places)
    add_upapada(app, places)
    add_dasha_page(app, places)
    add_government_job(app, places)
    add_job_timing(app, places)
    add_exam_timing(app, places)
    add_my_year(app, places)
    add_birth_signs(app, places)
    add_no_birth_time(app, places)
    add_work_checks(app, places)
    add_chart_checks(app, places)
    add_pitra_page(app, places)
    add_money_abroad(app, places)
    add_numbers_page(app)
    add_varshphal(app, places)
    add_learn_pages(app)
    add_tool_list(app)
    add_button_addresses(app)
    add_near_addresses(app)

    @app.errorhandler(404)
    def not_found(_error):
        """Gives the page for an address that does not exist. One that is
        almost right leads on to the page that was meant."""
        if request.method in ("GET", "HEAD"):
            meant = near_address(app, request.path)
            if meant:
                return lead_to(meant)
        return render_template(
            "message.html",
            title="Page not found",
            text="This link does not lead anywhere. A long link is easily cut "
                 "off when it is copied, so check that it is complete. A "
                 "report you bought can also be opened with its order number.",
        ), 404

    @app.errorhandler(405)
    def wrong_method(_error):
        """Gives the page for an address that only works from a button."""
        return render_template(
            "message.html",
            title="This page cannot be opened directly",
            text="It only works from a button on the site. Go back to the "
                 "page you came from, or start again from the first page.",
        ), 405

    @app.errorhandler(413)
    def too_large(_error):
        """Gives the page for a form with far too much text in it."""
        return render_template(
            "message.html",
            title="This form is too large",
            text="Go back, shorten what you typed and send it again.",
        ), 413

    @app.errorhandler(DrawingBusy)
    def drawing_busy(_error):
        """Gives the page for a file that cannot be drawn at this moment,
        because many others are being drawn. It tries again by itself, also
        without JavaScript, and asks browsers and proxies to wait as long."""
        return render_template(
            "message.html",
            title="One moment, please",
            text="Many PDF files are being made at this moment. This page "
                 f"tries again by itself in {BUSY_RETRY_SECONDS} seconds.",
            refresh=BUSY_RETRY_SECONDS,
        ), 503, {"Retry-After": str(BUSY_RETRY_SECONDS)}

    @app.errorhandler(500)
    def server_fault(_error):
        """Gives the page for a fault in the site. log_fault logs it."""
        return render_template(
            "message.html",
            title="Something went wrong",
            text="The fault is on our side. Please try again in a few "
                 "minutes. If you were paying, your order is safe. Open its "
                 "link and check it before you pay again.",
        ), 500

    return app
