"""A free marriage biodata: a form, and one A4 page as a PDF.

Nothing typed here is saved or logged. The form is sent by POST, the PDF is
drawn at once and sent back. From a kundli page the form opens with the birth
details and the birth star of that kundli already filled in, and everything
can be changed or cleared before the PDF is made.
"""

from io import BytesIO

from flask import (
    Flask, abort, redirect, render_template, request, send_file, url_for,
)

from vama.question_manglik import NOT_MANGLIK, PRESENT
from vama.reports import find_report
from vama.reports.base import is_old_enough

from .exports.biodata_file import COLOURS, biodata_pdf
from .exports.look import can_print
from .free_tools import tool_data
from .info_pages import site_address
from .kundli_view import kundli_view
from .saved_charts import ChartStore, chart_from_birth

SHORT = 80  # letters in a normal field
LONG = 240  # in a field with several lines

# Every part of the biodata: its title and its fields. A field is its name in
# the form, its label, the example in the empty field, and its longest length.
PARTS = (
    ("Birth details", (
        ("born", "Date of birth", "14 March 1998", SHORT),
        ("time", "Time of birth", "6:45 AM", SHORT),
        ("place", "Place of birth", "", SHORT),
        ("rashi", "Rashi", "", SHORT),
        ("star", "Nakshatra", "", SHORT),
        ("manglik", "Manglik", "", SHORT),
        ("gotra", "Gotra", "", SHORT),
    )),
    ("About me", (
        ("height", "Height", "5 ft 6 in", SHORT),
        ("education", "Education", "", LONG),
        ("work", "Work", "", LONG),
        ("languages", "Languages", "", SHORT),
        ("community", "Religion and community", "", SHORT),
        ("interests", "Interests", "", LONG),
    )),
    ("Family", (
        ("father", "Father", "", SHORT),
        ("mother", "Mother", "", SHORT),
        ("siblings", "Brothers and sisters", "", LONG),
        ("home", "Family home", "", SHORT),
    )),
    ("What I hope for", (
        ("hopes", "In a partner", "", LONG),
    )),
    ("Contact", (
        ("contact", "Contact person", "", SHORT),
        ("phone", "Phone", "", SHORT),
        ("address", "Address", "", LONG),
    )),
)
COLOUR_NAMES = {"maroon": "Maroon", "blue": "Blue", "green": "Green"}
# Only these two levels are the same in most traditions.
MANGLIK_WORDS = {NOT_MANGLIK: "No", PRESENT: "Yes"}
LETTERS = "Please use English letters here. Our PDF fonts have no others yet."


def longest(name: str) -> int:
    """Takes the name of a field. Gives how many letters it may hold."""
    for _title, fields in PARTS:
        for field in fields:
            if field[0] == name:
                return field[3]
    return SHORT


def read_biodata(form) -> tuple[dict, dict]:
    """Takes the sent form. Gives the typed texts and the errors by field."""
    values, errors = {}, {}
    names = ["name", "top_line"]
    for _title, fields in PARTS:
        names.extend(field[0] for field in fields)
    for name in names:
        value = " ".join(form.get(name, "").split())
        values[name] = value[:longest(name)]
        if len(value) > longest(name):
            errors[name] = f"Please use at most {longest(name)} letters."
        elif not can_print(value):
            errors[name] = LETTERS
    if not values["name"]:
        errors["name"] = "Please enter the name."
    values["colour"] = form.get("colour", "")
    if values["colour"] not in COLOURS:
        values["colour"] = "maroon"
    values["photo"] = "yes" if form.get("photo") == "yes" else ""
    return values, errors


def filled_parts(values: dict) -> list[tuple[str, list]]:
    """Takes the typed texts. Gives the parts that have any, for the PDF."""
    parts = []
    for title, fields in PARTS:
        rows = [(field[1], values[field[0]]) for field in fields
                if values[field[0]]]
        if rows:
            parts.append((title, rows))
    return parts


def from_kundli(birth: dict, view: dict) -> dict:
    """Takes saved birth details and the kundli's view. Gives the fields that
    a kundli can fill in.

    Manglik is filled in only for a plain yes or no, because the traditions
    differ about the cases between.
    """
    born, _, clock = birth["born"].partition(", ")
    moon = view["moon"]
    result = view["questions"]["manglik"]["result"]
    values = {
        "name": birth.get("name", ""), "born": born, "time": clock,
        "place": birth["place"], "rashi": moon["rashi"],
        "star": f"{moon['nakshatra']}, pada {moon['pada']}",
        "manglik": MANGLIK_WORDS.get(result, ""),
    }
    return {name: value for name, value in values.items() if can_print(value)}


def add_biodata(app: Flask, charts: ChartStore) -> None:
    """Adds the pages of the biodata maker to the app."""

    def form_page(values: dict, errors: dict, token: str = ""):
        """Gives the form with these texts and errors."""
        listed = {}
        if not errors and not token:
            address = site_address(app)
            listed = {
                "public_url": address + url_for("biodata"),
                "structured_data": [
                    tool_data(address, "Marriage biodata maker", "biodata")
                ],
            }
        return render_template(
            "biodata.html", values=values, errors=errors, parts=PARTS,
            colours=COLOUR_NAMES, short=SHORT, token=token,
            report=find_report("spouse"), **listed,
        ), 400 if errors else 200

    def paths() -> list[str]:
        """Gives the address of the empty form for the sitemap."""
        return [url_for("biodata")]

    app.extensions.setdefault("sitemap", []).append(paths)

    @app.get("/biodata")
    def biodata():
        """Gives the empty form."""
        return form_page({"colour": "maroon"}, {})

    @app.get("/kundli/<token>/biodata")
    def biodata_from_kundli(token):
        """Takes a kundli's token. Gives the form with its birth details."""
        birth = charts.get(token)
        if birth is None:
            abort(404)
        now = app.config["NOW"]()
        chart = chart_from_birth(birth)
        if not is_old_enough(chart, now):
            return redirect(url_for("show_kundli", token=token))
        values = from_kundli(birth, kundli_view(chart, now))
        return form_page({"colour": "maroon"} | values, {}, token)

    @app.post("/biodata")
    def biodata_file():
        """Takes the sent form. Gives the PDF, or the form with errors."""
        values, errors = read_biodata(request.form)
        if errors:
            return form_page(values, errors)
        data = biodata_pdf(
            values["name"], filled_parts(values), values["top_line"],
            values["colour"], bool(values["photo"]), app.config["SITE_URL"],
        )
        return send_file(
            BytesIO(data), mimetype="application/pdf", as_attachment=True,
            download_name="marriage-biodata.pdf",
        )
