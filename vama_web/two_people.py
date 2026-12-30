# SPDX-License-Identifier: AGPL-3.0-or-later
"""The two steps of a free tool for two people.

The Guna Milan score (free_tools.py) and the love compatibility check
(love_match.py) both need two births. Two full forms on one page would be long
on a phone, so the first person comes first. The second step carries those
details in hidden fields, and the last page shows the answer. Nothing of it is
saved.

Each tool has a template of its own for the first step and for the answer. The
second step looks the same for all (two_people_second.html).
"""

from collections.abc import Callable
from dataclasses import dataclass

from flask import Flask, render_template, request

from .birth_form import BirthForm
from .extras import SIDES
from .free_tools import (
    birth_values, form_parts, listing, months, read_adult,
)
from .places import PlaceIndex

# The hidden fields that carry the first person to the second step.
FIRST = "first_"
NO_PERMISSION = "We can only use these details if the person agrees."
NO_SIDE = "Choose one of the two."


@dataclass(frozen=True)
class TwoPeople:
    """The addresses and the words of one tool for two people."""
    name: str  # the heading of the second step, and the name for searches
    path: str  # the address, such as "/guna-milan"
    answer_path: str  # the address of the answer
    endpoint: str  # the first step; the second one ends with "_second"
    answer_endpoint: str
    template: str  # the page of the first step
    second_title: str  # the heading above the second person's fields
    first_label: str  # how the first person is named there
    change_label: str  # the button that leads back to the first person
    permission: str  # the words beside the box
    purpose: str  # goes on after "We use these details only to"
    button: str
    too_young: str


def read_side(source) -> str:
    """Takes the form. Gives "groom", "bride" or "" if neither was chosen."""
    side = source.get("buyer_is", "")
    if side in SIDES:
        return side
    return ""


def add_two_people(
    app: Flask, places: PlaceIndex, tool: TwoPeople, page_values: dict,
    show_answer: Callable[[BirthForm, BirthForm, str], str],
) -> None:
    """Takes the app, the place list and a tool. Adds its three pages.

    page_values are for the first step's template. show_answer takes the two
    checked forms and the side of the first person, and gives the last page.
    """
    second_endpoint = tool.endpoint + "_second"

    def first_step(form: BirthForm | None = None, side: str = "",
                   status: int = 200, listed: dict | None = None):
        """Takes the first person's form with its errors, or None, and the
        side. Gives the first step."""
        parts = form_parts(form)
        parts["values"]["buyer_is"] = side
        page = render_template(
            tool.template, months=months(), **page_values, **parts,
            **(listed or {}),
        )
        return page, status

    def second_step(first: BirthForm, side: str,
                    form: BirthForm | None = None, permission: str = "",
                    status: int = 200):
        """Takes the checked first person, the side, and the second person's
        form with its errors or None. Gives the second step."""
        parts = form_parts(form)
        parts["values"]["permission"] = permission
        page = render_template(
            "two_people_second.html", tool=tool, first=first.values,
            second_endpoint=second_endpoint, first_born=first.born_text,
            first_place=first.place.label, side=side, prefix=FIRST,
            months=months(), **parts,
        )
        return page, status

    @app.get(tool.path, endpoint=tool.endpoint)
    def start():
        """Gives the first step, empty."""
        return first_step(listed=listing(app, tool.name, tool.endpoint))

    @app.post(tool.path + "/second-person", endpoint=second_endpoint)
    def second_person():
        """Takes the first person and the side. Gives the second step.

        The button "Change the first person" sends the hidden details back
        here with "change", and gets the first step filled in again.
        """
        side = read_side(request.form)
        if request.form.get("change"):
            values = birth_values(request.form, FIRST)
            return first_step(BirthForm(values), side)
        form = read_adult(
            request.form, places, app.config["NOW"](), tool.too_young
        )
        if not side:
            form.errors["side"] = NO_SIDE
        if form.errors:
            return first_step(form, side, 400)
        return second_step(form, side)

    @app.post(tool.answer_path, endpoint=tool.answer_endpoint)
    def answer():
        """Takes both people, the side and the permission. Gives the answer.

        Nothing of it is saved.
        """
        now = app.config["NOW"]()
        side = read_side(request.form)
        first = read_adult(
            birth_values(request.form, FIRST), places, now, tool.too_young
        )
        if not side:
            first.errors["side"] = NO_SIDE
        if first.errors:
            # Only changed hidden fields can lead here.
            return first_step(first, side, 400)
        second = read_adult(request.form, places, now, tool.too_young)
        permission = request.form.get("permission", "")
        if permission != "yes":
            second.errors["permission"] = NO_PERMISSION
        if second.errors:
            return second_step(first, side, second, permission, 400)
        return show_answer(first, second, side)
