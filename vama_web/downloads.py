"""The files people can download: PDF files, a picture of the chart and the
calendar of the Year Ahead Report.

The drawing itself is in vama_web/exports. No address and no file name here
holds a name or a birth detail. Each drawn file is kept on disk for the next
download (see file_cache.py).
"""

import logging
import random
import threading
import time
from datetime import date, datetime, timedelta
from io import BytesIO

from flask import Flask, Response, abort, redirect, request, send_file, url_for
from pypdf import PdfReader

from vama.brand import FILE_START
from vama.reports import EVERY_REPORT, find_report
from vama.reports.base import Report, ReportType

from .exports import kundli_pdf, report_pdf, share_image, year_calendar
from .exports.report_file import guidance_line
from .extras import partner_chart, partner_place
from .file_cache import INDIA, FileCache, day_in_india, make_key
from .kundli_view import kundli_view
from .order_page import MOST_IN_ONE_FILE
from .orders import OrderStore
from .samples import (
    PARTNER_PLACE, SAMPLE_PLACE, sample_chart, sample_partner,
    sample_report_for,
)
from .saved_charts import ChartStore, chart_from_birth
from .year_dates import keep_files_in, make_dates_ready, read_kept_years

log = logging.getLogger(__name__)

PDF = "application/pdf"
PNG = "image/png"
CALENDAR = "text/calendar"
# The sample files of one day, so that they are not drawn for each visitor.
# They are shared by the whole site: {(report id, layout, site): PDF}, and
# their numbers of pages: {(report id, layout, site): pages}.
samples_lock = threading.Lock()
samples: dict = {"day": None, "files": {}, "pages": {}}


def wanted_style() -> str:
    """Gives the chart style from the address: "south", or else "north"."""
    if request.args.get("style") == "south":
        return "south"
    return "north"


def wanted_layout() -> str:
    """Gives the page size from the address: "phone" with ?size=phone, or
    else "a4"."""
    if request.args.get("size") == "phone":
        return "phone"
    return "a4"


def report_file_name(reports: list[Report], layout: str = "a4") -> str:
    """Takes the reports in a file and its layout. Gives a name such as
    "unnay-career-report.pdf", or "unnay-career-report-phone.pdf".
    """
    end = ".pdf"
    if layout == "phone":
        end = "-phone.pdf"
    if len(reports) == 1:
        return f"{FILE_START}-{reports[0].report_id}-report{end}"
    return f"{FILE_START}-reports{end}"


def samples_of_today(today: date) -> dict:
    """Takes today's date. Gives the shared samples, emptied on a new day.

    Call it with samples_lock held.
    """
    if samples["day"] != today:
        samples["day"] = today
        samples["files"] = {}
        samples["pages"] = {}
    return samples


def sample_file(
    kind: ReportType, now: datetime, site: str, cache: FileCache,
    layout: str = "a4", background: bool = False,
) -> bytes:
    """Takes a report type, the time, the site's address, the file cache,
    the layout and whether this is background work. Gives the sample PDF of
    that report.

    Each file is drawn once a day and kept in memory and on disk, so a
    restart or a second process does not draw it again. The file cache
    makes sure that two visitors who come together do not make the same
    file twice; other samples can be sent meanwhile.
    """
    today = day_in_india(now)
    key = (kind.id, layout, site)
    with samples_lock:
        kept = samples_of_today(today)["files"].get(key)
    if kept is not None:
        return kept

    def draw() -> bytes:
        """Draws the sample PDF."""
        return report_pdf(
            [sample_report_for(kind, now)], sample_chart(), "", today,
            sample=True, site=site, partner=sample_partner(), layout=layout,
            place=SAMPLE_PLACE, partner_place=PARTNER_PLACE,
        )

    data = cache.get_or_make(
        cache.sample_name(kind.id, layout, site, today), draw, background
    )
    with samples_lock:
        samples_of_today(today)["files"][key] = data
    return data


def sample_pages_of_today(
    kind: ReportType, now: datetime, site: str, cache: FileCache,
    background: bool = False,
) -> int:
    """Takes a report type, the time, the site's address, the file cache
    and whether this is background work. Gives the pages of its sample PDF
    (A4) today.

    The number is kept for the day, because reading a PDF of 70 pages takes
    long.
    """
    key = (kind.id, "a4", site)
    with samples_lock:
        kept = samples_of_today(day_in_india(now))["pages"].get(key)
    if kept is not None:
        return kept
    pages = page_count(sample_file(kind, now, site, cache,
                                   background=background))
    with samples_lock:
        samples_of_today(day_in_india(now))["pages"][key] = pages
    return pages


def make_samples_ready(app: Flask) -> int:
    """Takes the app. Draws today's sample PDFs (A4) and counts their pages,
    unless that is done already. Gives how many samples it went through.

    Background work: it does not use the drawing slots of the visitors.
    Each process goes through the samples in its own order, so several
    processes that start together mostly find each other's files on disk.
    """
    cache: FileCache = app.extensions["file_cache"]
    kinds = list(EVERY_REPORT)
    random.shuffle(kinds)
    for kind in kinds:
        sample_pages_of_today(
            kind, app.config["NOW"](), app.config["SITE_URL"], cache,
            background=True,
        )
    return len(kinds)


def seconds_to_next_day(now: datetime) -> float:
    """Takes the time. Gives the seconds until one minute after the next
    midnight in India, when the samples of the new day are needed."""
    today = day_in_india(now)
    next_day = datetime.combine(
        today + timedelta(days=1), datetime.min.time(), INDIA
    ) + timedelta(minutes=1)
    return max(60.0, (next_day - now).total_seconds())


def start_making_samples_ready(app: Flask) -> threading.Thread:
    """Takes the app. Starts a thread that makes the samples and then the
    good dates of all cities ready, now and again after each midnight in
    India. Gives the thread.

    Without it, the first visitors of a sample page after each start and
    each new day would wait for the 70-page sample PDF to be drawn, one at a
    time. serve.py starts it; the tests and "python app.py" do not.
    """
    def places_and_year() -> tuple[list, int]:
        """Gives the cities with pages of good dates, and this year."""
        return (list(app.extensions["city_places"].values()),
                day_in_india(app.config["NOW"]()).year)

    def keep_samples_ready() -> None:
        """Makes the samples ready, then waits for the next day, forever."""
        try:
            # First of all, because it takes a moment and saves the first
            # visitors a wait.
            keep_files_in(app.extensions["file_cache"].folder)
            log.info("Read the dates of %s city years",
                     read_kept_years(*places_and_year()))
        except Exception:
            log.exception("Reading the kept dates failed")
        while True:
            started = time.monotonic()
            try:
                count = make_samples_ready(app)
                log.info("Made %s samples ready in %.0f s", count,
                         time.monotonic() - started)
            except Exception:
                # A visitor's request draws a sample that is missing.
                log.exception("Making the samples ready failed")
            started = time.monotonic()
            try:
                count = make_dates_ready(*places_and_year())
                log.info("The dates of %s city years are ready, after %.0f s",
                         count, time.monotonic() - started)
            except Exception:
                # A visitor's request works out what is missing.
                log.exception("Making the dates ready failed")
            time.sleep(seconds_to_next_day(app.config["NOW"]()))

    thread = threading.Thread(
        target=keep_samples_ready, name="samples-ready", daemon=True
    )
    thread.start()
    return thread


def page_count(data: bytes) -> int:
    """Takes a PDF. Gives its number of pages."""
    return len(PdfReader(BytesIO(data)).pages)


# Some browsers build a small page of their own around a PDF they show, and the
# strict rules of our pages took its styles away: the PDF stood in a frame the
# size of a stamp. A file holds no scripts of ours, so only its styles are freed.
SHOWN_FILE_POLICY = (
    "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'"
)


def send(data: bytes, kind: str, name: str, show: bool = False) -> Response:
    """Takes a finished file. Gives the answer that downloads it.

    With show the browser opens it instead.
    """
    response = send_file(
        BytesIO(data), mimetype=kind, as_attachment=not show,
        download_name=name,
    )
    if show:
        response.headers["Content-Security-Policy"] = SHOWN_FILE_POLICY
    return response


def private(response: Response) -> Response:
    """Takes an answer with someone's own file. Nobody may keep or list it."""
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["X-Robots-Tag"] = "noindex"
    return response


def add_downloads(app: Flask, charts: ChartStore, orders: OrderStore) -> None:
    """Takes the app and the saved charts and orders. Adds the downloads.

    It also gives the templates two helpers: the honest line at the foot of
    every PDF page, which the report page shows near the label, and the real
    number of pages of a sample PDF.
    """

    cache: FileCache = app.extensions["file_cache"]

    def sample_pages(kind: ReportType) -> int:
        """Takes a report type. Gives the pages of its sample PDF today."""
        return sample_pages_of_today(
            kind, app.config["NOW"](), app.config["SITE_URL"], cache
        )

    app.add_template_global(guidance_line, "guidance_line")
    app.add_template_global(sample_pages, "sample_pages")

    def view_for(token: str) -> tuple[dict, dict]:
        """Takes a kundli's token. Gives its birth details and its view."""
        birth = charts.get(token)
        if birth is None:
            abort(404)
        chart = chart_from_birth(birth)
        return birth, kundli_view(chart, app.config["NOW"]())

    @app.get("/kundli/<token>/kundli.pdf", endpoint="kundli_pdf")
    def download_kundli(token):
        """Takes the secret token. Gives the kundli as a PDF.

        It is drawn once a day for each style and kept until the cleanup.
        """
        birth, view = view_for(token)
        today = day_in_india(app.config["NOW"]())
        style = wanted_style()
        site = app.config["SITE_URL"]
        key = make_key("kundli pdf", birth, view, today, style, site)

        def draw() -> bytes:
            """Draws the kundli PDF."""
            return kundli_pdf(view, birth, today, style=style, site=site)

        data = cache.get_or_make(cache.kundli_name(token, key, ".pdf"), draw)
        return private(send(data, PDF, f"{FILE_START}-kundli.pdf"))

    @app.get("/kundli/<token>/chart.png", endpoint="kundli_image")
    def download_picture(token):
        """Takes the secret token. Gives a picture of the chart to share.

        With ?show=1 the browser shows it instead of downloading it.
        """
        birth, view = view_for(token)
        style = wanted_style()
        key = make_key("kundli picture", birth, view, style)
        data = cache.get_or_make(
            cache.kundli_name(token, key, ".png"),
            lambda: share_image(view, style),
        )
        show = request.args.get("show") == "1"
        return private(send(data, PNG, f"{FILE_START}-chart.png", show))

    @app.get("/sample-report/<report_id>/sample.pdf", endpoint="sample_pdf")
    def download_sample(report_id):
        """Takes a report id. Gives the sample of that report as a PDF.

        With ?size=phone it gives the narrow file for phones.
        """
        kind = find_report(report_id)
        if kind is None:
            abort(404)
        layout = wanted_layout()
        data = sample_file(
            kind, app.config["NOW"](), app.config["SITE_URL"], cache, layout
        )
        name = f"{FILE_START}-{kind.id}-sample.pdf"
        if layout == "phone":
            name = f"{FILE_START}-{kind.id}-sample-phone.pdf"
        return send(data, PDF, name)

    @app.get("/sample-report/year/sample.ics")
    def sample_calendar():
        """Gives the calendar file of the sample of the Year Ahead Report."""
        now = app.config["NOW"]()
        report = sample_report_for(find_report("year"), now)
        return send(year_calendar(report, now), CALENDAR,
                    f"{FILE_START}-year-sample.ics")

    @app.get("/order/<token>/year.ics")
    def order_calendar(token):
        """Takes the secret token. Gives the calendar file of a bought Year
        Ahead Report. Before it is written, it leads to the order page."""
        now = app.config["NOW"]()
        order = orders.get(token, now)
        if order is None or not order.paid:
            abort(404)
        report = order.find_finished("year")
        if report is None:
            return redirect(url_for("show_order", token=token), 303)
        return private(send(year_calendar(report, now), CALENDAR,
                            f"{FILE_START}-year-ahead.ics"))

    @app.get("/order/<token>/report.pdf", endpoint="report_pdf")
    def download_report(token):
        """Takes the secret token. Gives the bought report as a PDF.

        With ?report=career it gives one report of a bundle. Without it, a
        small bundle comes as one file. What is not written yet leads back to
        the order page. With ?size=phone it gives the narrow file for phones.
        With ?show=1 the browser opens the file instead of saving it.

        Each file is drawn once and kept (file_cache.py). Its date is the day
        it was first drawn.
        """
        now = app.config["NOW"]()
        order = orders.get(token, now)
        if order is None:
            abort(404)
        back = redirect(url_for("show_order", token=token), 303)
        wanted = request.args.get("report", "")
        if wanted:
            report = order.find_finished(wanted)
            if report is None:
                return back
            reports = [report]
        else:
            if not order.is_done or len(order.reports) > MOST_IN_ONE_FILE:
                return back
            reports = order.reports
        layout = wanted_layout()
        style = wanted_style()
        site = app.config["SITE_URL"]
        key = make_key(
            "report pdf", [finished.to_json() for finished in reports],
            order.birth, order.name, order.extras, layout, style, site,
        )

        def draw() -> bytes:
            """Draws the report PDF with today's date."""
            return report_pdf(
                reports, chart_from_birth(order.birth), order.name,
                day_in_india(now), site=site, style=style,
                partner=partner_chart(order.extras), layout=layout,
                place=order.birth.get("place", ""),
                partner_place=partner_place(order.extras),
            )

        # The order page asks for the head alone to have the file made ready.
        data = cache.get_or_make(
            cache.order_name(order.number, key), draw,
            early=request.method == "HEAD",
        )
        show = request.args.get("show") == "1"
        return private(send(data, PDF, report_file_name(reports, layout), show))
