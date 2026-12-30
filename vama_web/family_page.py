"""One page about a match that the buyer can send to both families.

It belongs to the Kundli Matching Report. A family seldom reads a whole book,
so this page says the same in short: the points, the old checks and the good
months. Every number is taken from the finished report, never counted again,
so the page and the report cannot differ. It names the two Moon signs and
birth stars, but no date, time or place of birth.

The names typed for it go only onto the page: they are not saved or logged.
The page is drawn by exports/family_page_file.py.
"""

from io import BytesIO

from flask import (
    Flask, abort, redirect, render_template, request, send_file, url_for,
)

from vama.brand import FILE_START
from vama.reports import find_report

from .buyer_name import read_name
from .exports.calendar_file import find_section
from .exports.family_page_file import family_page_pdf
from .orders import OrderStore
from .samples import sample_report_for

REPORT_ID = "milan"
FILE_NAME = f"{FILE_START}-kundli-matching-one-page.pdf"
# What the buyer can leave out: the value in the form and its name there.
PARTS = (
    ("mangal", "Mangal dosha of both"),
    ("south", "The checks of South India"),
    ("months", "Good months for both charts"),
)
ALL_PARTS = tuple(value for value, _name in PARTS)
# The rows of the table "Two Moons in the old groups" that the page shows.
MOON_ROWS = {"Moon sign": "Moon sign (rashi)", "Nakshatra": "Birth star"}
PAPA_CUSTOM = "Custom asks that the groom's sum is not the lower one."
GOOD_MONTHS = ("Strongest stretch", "Next strongest stretch", "Nearest good")


def found_in(report, section_id: str) -> list[str]:
    """Gives the short results of a part of the report, or []."""
    item = find_section(report, section_id)
    if item is None:
        return []
    return item.get("found") or []


def rows_in(report, section_id: str) -> list[list[str]]:
    """Gives the rows of the table in a part of the report, or []."""
    item = find_section(report, section_id)
    if item is None or not item.get("table"):
        return []
    return item["table"]["rows"]


def has_family_page(report) -> bool:
    """True for a Kundli Matching Report with the table of the 36 points."""
    rows = rows_in(report, "score")
    return report.report_id == REPORT_ID and len(rows) == 9


def name_sides(words: str, side: str) -> str:
    """Takes a line written to the buyer and the buyer's side, "groom" or
    "bride". Gives it with "the groom's chart" and "the bride's chart"."""
    other = "groom" if side == "bride" else "bride"
    words = words.replace("your partner's chart", f"the {other}'s chart")
    return words.replace("your chart", f"the {side}'s chart")


def in_order(buyer: str, partner: str, side: str) -> tuple[str, str]:
    """Takes the buyer's and the partner's value. Gives the groom's first."""
    if side == "groom":
        return buyer, partner
    return partner, buyer


def moon_rows(report, side: str) -> list[list[str]]:
    """Gives the Moon sign and the birth star, the groom's always first."""
    rows = []
    for row in rows_in(report, "kootas"):
        if row[0] in MOON_ROWS:
            name, buyer, partner = row[:3]
            rows.append([MOON_ROWS[name], *in_order(buyer, partner, side)])
    return rows


def old_rules(report) -> str:
    """Names each rule that sets a 0 aside for this pair, with its source,
    so that a family priest can look it up. Without one it gives ""."""
    words = ""
    for koota, rule, result, source in rows_in(report, "aside"):
        if result == "Applies":
            words += (
                f" The {koota} rule: {rule[0].lower()}{rule[1:]} ({source})."
            )
    return words


def checks_of(report, side: str, parts: tuple) -> list[tuple[str, str]]:
    """Gives the old checks besides the points: a name and its result."""
    checks = []
    for line in found_in(report, "aside")[:1]:
        checks.append(("Nadi and Bhakoot", line + old_rules(report)))
    if "mangal" in parts:
        results = []
        for line in found_in(report, "mars"):
            line = name_sides(line, side).replace("Mangal dosha in the ", "")
            results.append(line[0].upper() + line[1:])
        if results:
            # The groom first, as in the table above it.
            results.sort(reverse=True)
            checks.append(("Mangal dosha", " ".join(results)))
    if "south" in parts:
        for line in found_in(report, "poruthams")[:1]:
            checks.append(("Ten poruthams", line))
        rows = rows_in(report, "papasamyam")
        if rows:
            _name, buyer, partner = rows[-1]
            groom, bride = in_order(buyer, partner, side)
            checks.append(("Papasamyam", f"Groom's chart: {groom}. "
                           f"Bride's chart: {bride}. {PAPA_CUSTOM}"))
    return checks


def good_months(report) -> list[str]:
    """Gives the stretches of months in which both charts support steps
    towards a marriage, best first."""
    item = find_section(report, "when") or {}
    lines = []
    for line in item.get("when") or []:
        if line.startswith(GOOD_MONTHS):
            lines.append(line)
    return lines


def page_facts(report, side: str, parts: tuple = ALL_PARTS) -> dict:
    """Takes the finished report, the buyer's side and the wanted parts.
    Gives everything that the page prints, in its order."""
    rows = rows_in(report, "score")
    total = rows[-1][2]
    line = report.key_points[0] if report.key_points else ""
    if line.startswith(f"{total}: "):
        line = line[len(total) + 2:]
        line = line[0].upper() + line[1:]
    else:
        line = "The usual mark is 18 of 36."
    return {
        "total": total,
        "line": line,
        "moons": moon_rows(report, side),
        "kootas": [row[:3] for row in rows[:-1]],
        "checks": checks_of(report, side, parts),
        "months": good_months(report) if "months" in parts else [],
        "made_in": report.made_in,
    }


def known_names(order) -> dict[str, str]:
    """Takes an order. Gives the name that the form offers for each side:
    the name on the order for the buyer's side. A relative who ordered may
    have written their own name there, so then both stay empty."""
    names = {"groom": "", "bride": ""}
    side = order.extras.get("partner", {}).get("buyer_is", "")
    relative = order.extras.get("answers", {}).get("ordered_by") == "family"
    if side in names and not relative:
        names[side] = order.name or ""
    return names


def send_page(data: bytes, private: bool = True):
    """Takes the finished file. Gives the answer that downloads it. A
    buyer's own page may not be kept or listed by anybody."""
    answer = send_file(
        BytesIO(data), mimetype="application/pdf", as_attachment=True,
        download_name=FILE_NAME,
    )
    if private:
        answer.headers["Cache-Control"] = "private, no-store"
        answer.headers["X-Robots-Tag"] = "noindex"
    return answer


def add_family_page(app: Flask, orders: OrderStore) -> None:
    """Takes the app and the saved orders. Adds the page for the families
    and the page of the sample report."""
    app.add_template_global(has_family_page, "has_family_page")
    app.add_template_global(PARTS, "FAMILY_PAGE_PARTS")
    app.add_template_global(known_names, "family_page_names")

    def draw(report, side: str, names: tuple = ("", ""),
             parts: tuple = ALL_PARTS) -> bytes:
        """Gives the finished file."""
        facts = page_facts(report, side, parts)
        return family_page_pdf(facts, names, app.config["SITE_URL"])

    @app.post("/order/<token>/family-page.pdf")
    def family_page(token):
        """Takes two optional names and the wanted parts. Gives the page as
        a PDF. Nothing typed here is saved."""
        order = orders.get(token, app.config["NOW"]())
        if order is None or not order.paid:
            abort(404)
        report = order.find_finished(REPORT_ID)
        if report is None or not has_family_page(report):
            return redirect(url_for("show_order", token=token), 303)
        names = []
        for field in ("groom", "bride"):
            name, error = read_name(request.form.get(field, "")[:60])
            if error:
                return render_template(
                    "message.html", title="Please check the names",
                    text=f"{error} Go back one page to change it.",
                ), 400
            names.append(name)
        chosen = request.form.getlist("show")
        parts = tuple(part for part in ALL_PARTS if part in chosen)
        side = order.extras["partner"]["buyer_is"]
        return send_page(draw(report, side, tuple(names), parts))

    @app.get("/sample-report/milan/family-page.pdf")
    def sample_family_page():
        """Gives the page for the families of the sample report."""
        kind = find_report(REPORT_ID)
        report = sample_report_for(kind, app.config["NOW"]())
        return send_page(draw(report, "bride"), private=False)
