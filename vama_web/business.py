"""Who runs the shop, as Indian law wants buyers to see it.

The Consumer Protection (E-Commerce) Rules, 2020 (rules 4 and 7) ask every
online shop to show its legal name, its postal address, how to reach customer
care, and the name, contact and designation of a grievance officer. From
1 January 2027 they also ask for a yearly self-audit for dark patterns and a
certificate about it. Only the owner knows these facts, so they are settings,
and a public site does not take real payments without the first two:

VAMA_LEGAL_NAME     the owner's name as on the PAN card, or the company's.
VAMA_ADDRESS        the postal address, parts separated by commas.
VAMA_PHONE          the customer care number, optional but expected.
VAMA_GRIEVANCE_OFFICER   the officer's name. Not set: the legal name.
VAMA_GRIEVANCE_CONTACT   the officer's email or phone. Not set: VAMA_CONTACT.
VAMA_GSTIN          only if the business is registered for GST.
VAMA_AUDIT_DATE     the day the owner finished the self-audit in
                    LAUNCH_LEGAL.md, such as 2027-01-01. Not set: the site
                    shows no certificate.
"""

import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from flask import Flask, render_template

from .file_cache import day_in_india
from .settings import read_setting

# Two digits for the state, the PAN, and three more characters.
GSTIN_SHAPE = re.compile(r"\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]")
# The self-audit is yearly, so an older one no longer counts.
AUDIT_DAYS = 365


@dataclass(frozen=True)
class Business:
    name: str = ""
    address: str = ""
    phone: str = ""
    officer: str = ""
    officer_contact: str = ""
    gstin: str = ""
    audit_day: date | None = None

    @property
    def is_named(self) -> bool:
        """True if visitors can see who they buy from, and where."""
        return bool(self.name and self.address)

    def audit_is_fresh(self, today: date) -> bool:
        """Takes the day. Tells whether the self-audit was made in the last
        year. A day in the future does not count."""
        if self.audit_day is None or not self.is_named:
            return False
        return 0 <= (today - self.audit_day).days <= AUDIT_DAYS


def read_audit_day(text: str) -> date | None:
    """Takes the text of VAMA_AUDIT_DATE. Gives the day, or None if it is
    empty. Stops the site if it is not a day."""
    if not text:
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise RuntimeError(
            "VAMA_AUDIT_DATE must be a day such as 2027-01-01."
        ) from None


def business_from_environment() -> Business:
    """Gives the facts about the seller from the settings."""
    name = read_setting("VAMA_LEGAL_NAME")
    gstin = read_setting("VAMA_GSTIN").upper()
    if gstin and not GSTIN_SHAPE.fullmatch(gstin):
        raise RuntimeError(
            "VAMA_GSTIN must be the 15 characters of the GST registration. "
            "Leave it out if the business is not registered."
        )
    return Business(
        name=name,
        address=read_setting("VAMA_ADDRESS"),
        phone=read_setting("VAMA_PHONE"),
        officer=read_setting("VAMA_GRIEVANCE_OFFICER") or name,
        officer_contact=(read_setting("VAMA_GRIEVANCE_CONTACT")
                         or read_setting("VAMA_CONTACT")),
        gstin=gstin,
        audit_day=read_audit_day(read_setting("VAMA_AUDIT_DATE")),
    )


def long_day(day: date) -> str:
    """Takes a day. Gives it as people read it, such as "1 January 2027"."""
    return f"{day.day} {day:%B %Y}"


def add_business(app: Flask) -> None:
    """Takes the app. Gives every template the seller, and adds the page on
    how the site sells, with the certificate of the self-audit."""

    @app.context_processor
    def seller() -> dict:
        """Gives every template the facts about the seller."""
        business = app.config["BUSINESS"]
        today = day_in_india(app.config["NOW"]())
        return {"business": business,
                "audit_is_fresh": business.audit_is_fresh(today)}

    @app.get("/fair-selling")
    def fair_selling():
        """Gives the page about dark patterns, with the certificate if the
        owner made the self-audit in the last year."""
        business = app.config["BUSINESS"]
        now: datetime = app.config["NOW"]()
        certified = next_check = ""
        if business.audit_is_fresh(day_in_india(now)):
            certified = long_day(business.audit_day)
            next_check = long_day(business.audit_day
                                  + timedelta(days=AUDIT_DAYS))
        return render_template("fair_selling.html", certified=certified,
                               next_check=next_check)
