"""Digits from an Indian keyboard, and phone numbers and addresses as typed."""

from datetime import date, datetime, timezone

import pytest

from vama_web.birth_form import read_birth_date
from vama_web.find_report import read_birth_date as read_found_date
from vama_web.mailer import read_address
from vama_web.payu_page import read_phone
from vama_web.plain_digits import plain_digits


def test_every_indian_script_has_digits():
    assert plain_digits("१९९६ ౧౯౯౬ ೧೯೯೬ ১৯৯৬") == "1996 1996 1996 1996"
    assert plain_digits("5 März") == "5 März"


def test_a_birth_date_in_hindi_digits():
    typed = {"day": "५", "month": "3", "year": "१९९६"}
    now = datetime(2026, 12, 29, tzinfo=timezone.utc)
    form, born = read_birth_date(typed, now)
    assert born == date(1996, 3, 5) and not form.errors
    assert read_found_date(typed) == "1996-03-05"


@pytest.mark.parametrize("typed", ["²", "½", "五", "-5", "5.0"])
def test_other_signs_are_no_number(typed):
    now = datetime(2026, 12, 29, tzinfo=timezone.utc)
    assert read_birth_date(
        {"day": typed, "month": "3", "year": "1996"}, now)[1] is None


@pytest.mark.parametrize("typed", [
    "9876543210", "0091 98765 43210", "+91-09876543210", "९८७६५४३२१०",
    "0 98765 43210", "91 9876543210",
])
def test_ways_to_write_a_phone_number(typed):
    assert read_phone(typed) == "9876543210"


@pytest.mark.parametrize("typed", [
    ".asha@example.com", "asha.@example.com", "as..ha@example.com",
])
def test_dots_that_no_mail_server_takes(typed):
    assert read_address(typed) == ""
