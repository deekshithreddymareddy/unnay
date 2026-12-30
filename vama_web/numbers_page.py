"""The free numbers of a birth date: /numerology.

It shows the birth number (moolank) and the destiny number (bhagyank), with
every sum.
Nothing is calculated here: the sums are in vama/numbers.py and the words are
those of the Numerology Report (vama/reports/topics/numerology.py). The
number of a name, its spellings, the phone and house number, the personal years
and the dates are only in the report.

Numerology is not Vedic astrology and the page says so. It never says that a
number brings luck, and it advises nobody to change a name or a phone.

The report also reads one chapter from the birth chart, so its order needs the
time and place of birth. The button leads to the free kundli, which asks for
them. Nothing typed here is saved.
"""

from datetime import date

from flask import Flask, render_template, request, url_for

from vama.numbers import (
    LETTERS_OF_VALUE, birth_number, full_date_total, personal_year,
    reduce_number,
)
from vama.reports import find_report
from vama.reports.base import MINIMUM_AGE, age_on
from vama.reports.numerology import (
    NO_STUDY, a_number, friends_text, reduction_text,
)
from vama.reports.topics.numerology import NUMBERS

from .birth_form import BirthForm, read_birth_date
from .file_cache import day_in_india
from .free_tools import listing, months

REPORT_ID = "numerology"
ADULTS = f"This page is for people aged {MINIMUM_AGE} or older."
EMPTY_DATE = {"day": "", "month": "", "year": ""}

def number_rows() -> list[dict]:
    """Gives the nine numbers with their planets and words, for the table."""
    return [
        {"number": number, "planet": text.planet, "words": text.words}
        for number, text in NUMBERS.items()
    ]


def letter_rows() -> list[dict]:
    """Gives the values 1 to 8 with their letters, for the table."""
    return [
        {"value": value, "letters": ", ".join(letters)}
        for value, letters in LETTERS_OF_VALUE.items()
    ]


def number_facts(born: date, today: date) -> dict:
    """Takes a birth date and today. Gives what the page shows."""
    birth = birth_number(born)
    total = full_date_total(born)
    destiny = reduce_number(total)
    return {
        "birth": birth, "birth_sum": reduction_text(born.day),
        "birth_text": NUMBERS[birth].book, "planet": NUMBERS[birth].planet,
        "destiny": destiny, "destiny_sum": reduction_text(total),
        "destiny_text": NUMBERS[destiny].path,
        "friends": friends_text({"birth": birth}),
        "lines": [
            "The number of your name, and whether it goes with "
            f"{a_number(birth)}. Up to four spellings compared.",
            "The number of your phone and of your house, next to "
            f"{a_number(birth)}.",
            f"Your personal year {today.year} has the number "
            f"{personal_year(born, today.year)}. What that stands for, and "
            "your next twelve months one by one.",
        ],
    }


def add_numbers_page(app: Flask) -> None:
    """Takes the app. Adds the page. Its form is limited per address
    (rate_limit.py)."""
    report = find_report(REPORT_ID)

    def numbers_path() -> list[str]:
        """Gives the address of the form, for the sitemap."""
        return [url_for("numerology")]

    app.extensions.setdefault("sitemap", []).append(numbers_path)

    def numbers_form(form: BirthForm | None = None, status: int = 200,
                     listed: dict | None = None):
        """Takes a form with errors, or None. Gives the page with the form."""
        page = render_template(
            "numerology.html", months=months(), report=report,
            values=form.values if form else EMPTY_DATE,
            errors=form.errors if form else {},
            numbers=number_rows(), letters=letter_rows(),
            minimum_age=MINIMUM_AGE, **(listed or {}),
        )
        return page, status

    @app.get("/numerology")
    def numerology():
        """Gives the form."""
        return numbers_form(listed=listing(
            app, "Free numerology calculator", "numerology"
        ))

    @app.post("/numerology")
    def numerology_answer():
        """Takes a birth date. Gives its two numbers, without saving it."""
        now = app.config["NOW"]()
        form, born = read_birth_date(request.form, now)
        if born and age_on(born, day_in_india(now)) < MINIMUM_AGE:
            form.errors["date"] = ADULTS
        if form.errors:
            return numbers_form(form, 400)
        return render_template(
            "numerology_answer.html", report=report, no_study=NO_STUDY,
            answer=number_facts(born, day_in_india(now)),
        )
