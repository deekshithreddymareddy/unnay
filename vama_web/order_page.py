"""What the order page shows, from the first look to the finished report."""

from datetime import datetime
from urllib.parse import quote

from flask import Flask, current_app, render_template, url_for

from vama.brand import SITE_NAME
from vama.reports.base import Report, ReportType

from .after_report import after_steps
from .extras import NEEDS, QUESTIONS, answer_text, partner_chart, summary
from .file_cache import day_in_india
from .found import found_for, has_lines
from .info_pages import site_address
from .kundli_view import report_charts
from .learn_next import step_links
from .offers import (
    SECOND_ID, UPGRADE_ID, before_offer, cheaper_basket, product_as_sold,
    second_amount,
    second_choices,
)
from .orders import Order
from .samples import sample_report_for
from .saved_charts import ChartStore, chart_from_birth

# The career report has a drawing for each of five years, and the yogas report
# a bar for each yoga. A few are enough to see what it looks like.
YEARS_IN_PREVIEW = 2
BARS_IN_PREVIEW = 3
# Bundles from before Phase 6 had five short reports in one PDF. Twelve long
# ones would have 600 pages, so each of those has a file of its own.
MOST_IN_ONE_FILE = 5


def order_link(app: Flask, order: Order) -> str:
    """Takes an order. Gives the complete address of its private page."""
    return site_address(app) + url_for("show_order", token=order.token)


def ways_to_keep(app: Flask, order: Order) -> dict:
    """Takes an order. Gives the addresses behind the box "Keep your report".

    Nothing but the link is sent to WhatsApp. "email_app" opens the visitor's
    own email app. order.js puts the typed address after "mailto:".
    """
    link = order_link(app, order)
    subject = quote(f"{SITE_NAME} order {order.code}", safe="")
    body = quote(f"Order number: {order.code}\r\n{link}", safe="")
    return {
        "link": link,
        "whatsapp": f"https://wa.me/?text={quote(link, safe='')}",
        "email_app": f"mailto:?subject={subject}&body={body}",
        "can_send": app.config["MAILER"] is not None,
    }


def preview_graphic(report: Report) -> dict:
    """Takes a sample report. Gives its drawing, shortened if it is long.

    "is_part" is True if something was left out.
    """
    # A copy, because the sample itself is shared by all visitors.
    graphic = dict(report.graphic)
    graphic["is_part"] = False
    if graphic["kind"] == "months":
        graphic["is_part"] = len(graphic["years"]) > YEARS_IN_PREVIEW
        graphic["years"] = graphic["years"][:YEARS_IN_PREVIEW]
    elif graphic["kind"] == "bars":
        graphic["is_part"] = len(graphic["rows"]) > BARS_IN_PREVIEW
        graphic["rows"] = graphic["rows"][:BARS_IN_PREVIEW]
    return graphic


def previews(kinds: list[ReportType], now: datetime) -> list[dict]:
    """Takes report types. Gives what is inside each, from its sample.

    A bundle has many reports, so its page only shows what each one answers.
    """
    if len(kinds) > 1:
        return [{"kind": kind} for kind in kinds]
    shown = []
    for kind in kinds:
        sample = sample_report_for(kind, now)
        parts = []
        for part in sample.chapters:
            parts.append(part["title"])
        shown.append({
            "kind": kind, "parts": parts, "graphic": preview_graphic(sample),
        })
    return shown


def lines_before_paying(order: Order, now: datetime) -> dict[str, str]:
    """Takes an unpaid order and the time. Gives the lines "Your chart" of
    the kundli page (see found.py) for its reports, by report id.

    Once the second person of a match is known, the line that counts all
    possible stars says nothing more, so it is left out.
    """
    if not has_lines(chart_from_birth(order.birth), now):
        return {}
    lines = found_for(order.birth, now).lines
    shown = {}
    for report_id in order.report_ids:
        is_answered = report_id == "milan" and "partner" in order.extras
        if report_id in lines and not is_answered:
            shown[report_id] = lines[report_id]
    return shown


def asked_answers(order: Order) -> list[dict]:
    """Takes an order. Gives what it asks for besides the birth details.

    Each entry has the texts of the need, the reports that use it, and the
    saved answers in one line, or "".
    """
    asked = []
    for need in order.needs:
        titles = []
        for kind in order.kinds:
            if kind.needs == need:
                titles.append(kind.title)
        saved = ""
        if need in order.extras:
            saved = summary(need, order.extras[need])
        asked.append({
            "need": NEEDS[need], "titles": titles, "saved": saved,
            "can_change": order.can_change(need),
        })
    return asked


def asked_questions(order: Order) -> list[dict]:
    """Takes an order. Gives its optional questions that can still change.

    Each entry has the question, the titles of the reports that ask it, and
    the saved answer in words ("Not answered" if there is none). A bundle
    has each question once.
    """
    asked = []
    for question_id in order.open_questions:
        titles = []
        for kind in order.kinds:
            if question_id in kind.asks:
                titles.append(kind.title)
        asked.append({
            "question": QUESTIONS[question_id], "titles": titles,
            # A link to an order may be shared, so private answers only
            # read "Answered".
            "saved": answer_text(
                question_id, order.answers.get(question_id), shown=False
            ),
            "is_answered": bool(order.answers.get(question_id)),
        })
    return asked


def show_reading_page(order: Order, report: Report, **details) -> str:
    """Takes an order with several reports and one of them. Gives its page.

    details can hold a review with mistakes (see reviews_page.py).
    """
    place = order.reports.index(report)
    following = None
    if place + 1 < len(order.reports):
        following = order.reports[place + 1]
    charts = report_charts(
        chart_from_birth(order.birth), partner_chart(order.extras)
    )
    return render_template(
        "read.html", order=order, report=report, following=following,
        charts=charts, keep=ways_to_keep(current_app, order), **details,
    )


def offer_lines(order: Order, paid_before: int) -> dict:
    """Takes an order and what was paid for the order that an upgrade is made
    from (OrderStore.paid_before). Gives what its page says about the offers.

    "second" lists the reports an unpaid single report can add, and
    "first_amount" is what the first report costs in an order with a second
    one, and "second_amount" the second. "paid_before" is what an upgrade
    order took off the price of the bundle. "cheaper" is today's price if an
    unpaid order was made at a higher one. "before" is what an unpaid order
    cost before today's price offer (vama/price_offers.py).
    """
    lines = {
        "second": [], "first_amount": 0, "second_amount": 0, "paid_before": 0,
        "cheaper": 0, "before": 0,
    }
    if not order.paid:
        cheaper = cheaper_basket(order.product, order.amount)
        lines["cheaper"] = cheaper.amount if cheaper else 0
        lines["before"] = before_offer(order.product, order.amount)
        lines["second"] = second_choices(order.product, order.report_ids)
    if order.product == SECOND_ID:
        lines["second_amount"] = second_amount(order.amount)
        lines["first_amount"] = order.amount - lines["second_amount"]
    if order.product == UPGRADE_ID:
        lines["paid_before"] = paid_before
    return lines


def show_order_page(
    app: Flask, kundlis: ChartStore, order: Order, status: int, **details
):
    """Takes an order. Gives its page, in whatever state it is, and the status.

    details can hold payment_state ("open", "failed" or "unknown") with
    payment_waiting (True if an open payment may be paid already) and
    payment_reason (why it failed, in the company's words, or ""), a typed
    name with its name_error, mail_state with the typed mail_address,
    answers_missing if someone tried to pay without the extra answers,
    second_error if a second report was added without choosing one,
    review_typed with review_errors after a mistake in a review, and upgrade
    (see offers.py) on a finished order.
    """
    now = app.config["NOW"]()
    inside = []
    found = {}
    if not order.paid:
        inside = previews(order.kinds, now)
        found = lines_before_paying(order, now)
    charts = {}
    # A bundle has its reports on pages of their own.
    if order.reports and len(order.report_ids) == 1:
        charts = report_charts(
            chart_from_birth(order.birth), partner_chart(order.extras)
        )
    kundli_token = ""
    next_steps = []
    if order.is_done:
        # The client of an astrologer has somebody else to ask.
        if not order.from_pack:
            # The day in India, as on the free pages (learn.py).
            next_steps = step_links(
                after_steps(order.report_ids), day_in_india(now)
            )
        # The same birth details always have the same kundli page.
        kundli_token = kundlis.save(order.birth, now)
    # A bundle from before a report was added keeps its own name and price.
    product = product_as_sold(order.product, order.report_ids, order.amount)
    return render_template(
        "order.html",
        order=order,
        product=product,
        # The bundle, Any 3, two reports and the upgrade: several reports.
        is_bundle=len(order.report_ids) > 1,
        offers=offer_lines(
            order, app.extensions["orders"].paid_before(order)
        ),
        rupees=f"{order.amount // 100:,}",
        keep=ways_to_keep(app, order),
        inside=inside,
        found=found,
        asked=asked_answers(order),
        questions=asked_questions(order),
        one_file=order.is_done and len(order.reports) <= MOST_IN_ONE_FILE,
        charts=charts,
        kundli_token=kundli_token,
        next_steps=next_steps,
        **details,
    ), status
