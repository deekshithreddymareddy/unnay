"""The free marriage biodata maker (biodata.py and exports/biodata_file.py)."""

from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

import pytest
from pypdf import PdfReader

from vama_web import create_app
from vama_web.biodata import PARTS, longest
from vama_web.exports.biodata_file import (
    FOOT, SIZES, paint_parts, split_pages,
)
from vama_web.exports.pages import PAGE_HEIGHT

NOW = datetime(2026, 12, 24, 8, tzinfo=timezone.utc)
BIRTH = {"day": "1", "month": "6", "year": "1995", "hour": "2",
         "minute": "30", "ampm": "PM", "place": "1269843"}


@pytest.fixture
def client(database):
    """Gives a visitor of the website."""
    app = create_app({
        "TESTING": True, "NOW": lambda: NOW, "ORDERS_DB": database,
        "PAYMENT_MODE": "test",
    })
    return app.test_client()


def text_of(answer) -> tuple[str, int]:
    """Takes the answer with a PDF. Gives its words and number of pages."""
    pages = PdfReader(BytesIO(answer.data)).pages
    return " ".join(pages[0].extract_text().split()), len(pages)


def test_the_pdf_holds_what_was_typed_and_no_empty_field(client):
    answer = client.post("/biodata", data={
        "name": "Ananya  Example", "work": "Teacher", "colour": "blue",
    })
    assert answer.mimetype == "application/pdf"
    assert "no-store" in answer.headers["Cache-Control"]
    words, pages = text_of(answer)
    assert pages == 1
    assert "Ananya Example" in words and "Teacher" in words
    assert "Father" not in words and "Contact" not in words


def full_form(letter: str) -> dict:
    """Gives a form with every field as long as it may be."""
    form = {"name": letter * 80, "top_line": letter * 80, "photo": "yes"}
    for _title, fields in PARTS:
        for name, _label, _example, most in fields:
            form[name] = (letter * most)[:most]
    return form


def test_ordinary_full_texts_stay_on_one_page(client):
    form = full_form("word ")
    for name, value in form.items():
        if name != "photo":
            form[name] = value[:longest(name)].strip()
    assert text_of(client.post("/biodata", data=form))[1] == 1


def test_no_letter_is_lost_when_everything_is_as_wide_as_possible(client):
    form = full_form("W")
    pages = PdfReader(
        BytesIO(client.post("/biodata", data=form).data)
    ).pages
    assert len(pages) == 2
    typed = sum(len(value) for name, value in form.items() if name != "photo")
    # "Work" and "What I hope for" have a W too.
    words = "".join(page.extract_text() for page in pages)
    assert words.count("W") == typed + 2
    parts = [(title, [(field[1], "W" * field[3]) for field in fields])
             for title, fields in PARTS]
    top = PAGE_HEIGHT - 120
    first, second = split_pages(parts, top, SIZES[-1], True)
    assert first + second == parts
    assert paint_parts(None, first, top, SIZES[-1], "blue", True) >= FOOT
    end = paint_parts(None, second, PAGE_HEIGHT - 50, SIZES[-1], "blue", False)
    assert end >= FOOT


@pytest.mark.parametrize("form, words", [
    ({}, "Please enter the name."),
    ({"name": "తెలుగు"}, "English letters"),
    ({"name": "A", "work": "x" * 241}, "at most 240 letters"),
])
def test_mistakes_are_named_and_the_text_is_kept(client, form, words):
    answer = client.post("/biodata", data=form | {"mother": "Mrs <Kept>"})
    assert answer.status_code == 400
    assert words in answer.text
    assert "Mrs &lt;Kept&gt;" in answer.text


def test_a_kundli_fills_in_the_birth_details(client):
    address = client.post("/kundli", data=BIRTH).location.split("#")[0]
    page = client.get(f"{address}/biodata").text
    for value in ("1 June 1995", "2:30 PM", "Mithuna", "Ardra, pada 4"):
        assert f'value="{value}"' in page
    assert f'{address}/biodata"' in client.get(address).text
    assert client.get("/kundli/unknown/biodata").status_code == 404


def test_a_child_gets_no_biodata(client):
    address = client.post(
        "/kundli", data=BIRTH | {"year": "2015"}
    ).location.split("#")[0]
    assert client.get(f"{address}/biodata").status_code == 302
    assert "/biodata" not in client.get(address).text.split("<footer")[0]


def test_nothing_typed_is_saved(client, database):
    client.get("/biodata")
    client.post("/biodata", data={"name": "Zqxv Example", "phone": "4242424"})
    for file in Path(database).parent.rglob("*"):
        if file.is_file():
            data = file.read_bytes()
            assert b"Zqxv" not in data and b"4242424" not in data


def test_every_field_has_a_name_of_its_own():
    names = [field[0] for _title, fields in PARTS for field in fields]
    assert len(names) == len(set(names))
    assert longest("work") == 240 and longest("name") == 80
