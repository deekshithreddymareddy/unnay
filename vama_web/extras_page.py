"""The pages that ask for the extra answers of an order (see extras.py).

One page for each kind of answer a report needs, and one page with all the
optional questions of the order.
"""

import calendar

from flask import Flask, abort, redirect, render_template, request, url_for

from vama.muhurta import ACTIVITIES

from .extras import (
    MEDICAL, MOST_CITIES, MOST_SPELLINGS, NAME_KINDS, NEEDS, PERMISSION,
    QUESTIONS, ExtraForm, QuestionForm, cities_by_country, read_extra,
    read_questions,
)
from .orders import Order, OrderStore
from .places import PlaceIndex, default_index


def add_extras_page(app: Flask, orders: OrderStore) -> None:
    """Takes the app and the orders. Adds the form for the extra answers."""
    places = default_index()

    def find_open_need(token: str, need: str) -> Order:
        """Takes the token and a kind of answer. Gives the order.

        Anything that this order does not ask for leads to the 404 page.
        """
        order = orders.get(token, app.config["NOW"]())
        if order is None or need not in order.needs:
            abort(404)
        return order

    def extra_page(
        order: Order, need: str, form: ExtraForm | None, status: int = 200
    ):
        """Takes an order and a typed form, or None. Gives the page.

        Saved answers are not filled in again, because a link to an order may
        be shared. Only what was just typed stays. If the reports are being
        written just now, the page asks to send the answers again later.
        """
        values = {}
        errors = {}
        choices = []
        clock_choices = []
        if form is not None:
            values = form.values
            errors = form.errors
            choices = form.choices
            clock_choices = form.clock_choices
        users = []
        for kind in order.kinds:
            if kind.needs == need:
                users.append(kind)
        return render_template(
            "extras.html", order=order, need=NEEDS[need], users=users,
            values=values, errors=errors, choices=choices,
            clock_choices=clock_choices, permission=PERMISSION,
            activities=ACTIVITIES, medical=MEDICAL, name_kinds=NAME_KINDS,
            most_spellings=MOST_SPELLINGS,
            months=list(calendar.month_name)[1:],
            must_wait=order.must_wait(need),
        ), status

    @app.get("/order/<token>/details/<need>")
    def show_extra(token, need):
        """Takes the token and a kind of answer. Gives the empty form."""
        order = find_open_need(token, need)
        if order.must_wait(need):
            # The form says to send it again once the writing is over.
            return extra_page(order, need, None)
        if not order.can_change(need):
            return redirect(url_for("show_order", token=token), 303)
        return extra_page(order, need, None)

    @app.post("/order/<token>/details/<need>")
    def save_extra(token, need):
        """Takes the filled form. Saves it and goes back to the order.

        Answers that cannot change just now are not thrown away in silence:
        the form comes back with what was typed and asks to send it again.
        """
        order = find_open_need(token, need)
        form = read_extra(need, request.form, places, app.config["NOW"]())
        if order.must_wait(need):
            return extra_page(order, need, form, 409)
        if not order.can_change(need):
            # The report is written, so the answers can no longer change.
            return redirect(url_for("show_order", token=token), 303)
        if form.answers is None:
            return extra_page(order, need, form, 400)
        orders.set_extra(order, need, form.answers)
        part = None
        if not order.paid:
            part = "pay"
        return redirect(url_for("show_order", token=token, _anchor=part), 303)

    add_questions_page(app, orders, places)


def add_questions_page(
    app: Flask, orders: OrderStore, places: PlaceIndex
) -> None:
    """Takes the app, the orders and the place list.

    Adds the page with the optional questions of an order. Like the other
    answers, they can change until the report that asks them is written.
    """

    def find_asking_order(token: str) -> Order:
        """Takes the token. Gives the order, or the 404 page if it has no
        optional questions."""
        order = orders.get(token, app.config["NOW"]())
        if order is None or not order.questions:
            abort(404)
        return order

    def questions_page(
        order: Order, form: QuestionForm | None, status: int = 200
    ):
        """Takes an order and a typed form, or None. Gives the page.

        Saved answers are not filled in again, because a link to an order may
        be shared. Only what was just typed stays.
        """
        values = {}
        errors = {}
        choices = []
        if form is not None:
            values = form.values
            errors = form.errors
            choices = form.choices
        asked = []
        for question_id in order.open_questions:
            titles = []
            for kind in order.kinds:
                if question_id in kind.asks:
                    titles.append(kind.title)
            asked.append({"question": QUESTIONS[question_id], "titles": titles})
        return render_template(
            "questions.html", order=order, asked=asked, values=values,
            errors=errors, choices=choices, cities=cities_by_country(),
            most_cities=MOST_CITIES, must_wait=order.writing,
            has_town="lives_in" in order.open_questions,
        ), status

    @app.get("/order/<token>/questions")
    def show_questions(token):
        """Takes the token. Gives the empty form with the open questions."""
        order = find_asking_order(token)
        if not order.open_questions:
            return redirect(url_for("show_order", token=token), 303)
        return questions_page(order, None)

    @app.post("/order/<token>/questions")
    def save_questions(token):
        """Takes the filled form. Saves it and goes back to the order.

        Every question on the page is saved as sent, so an empty one takes
        out an earlier answer. Answers that cannot change just now are not
        thrown away in silence: the form comes back with what was typed.
        """
        order = find_asking_order(token)
        if not order.open_questions:
            # Every report that asks them is written.
            return redirect(url_for("show_order", token=token), 303)
        form = read_questions(request.form, order.open_questions, places)
        if order.writing:
            return questions_page(order, form, 409)
        if form.answers is None:
            return questions_page(order, form, 400)
        orders.set_answers(order, form.answers)
        part = None
        if not order.paid:
            part = "pay"
        return redirect(url_for("show_order", token=token, _anchor=part), 303)
