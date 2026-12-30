"""The pages for reviews (see reviews.py).

1. Under a finished report the buyer can choose one to five stars and write a
   few words (_review_form.html). The buyer can change or delete the review
   there at any time.
2. The owner reads new reviews on /owner/reviews?key=... and shows each one,
   with an answer if wanted, or leaves it out for one of a few fixed reasons.
   That page uses VAMA_OWNER_KEY, the same key as /owner/stats, and does not
   exist without it. Nothing is shown before the owner has looked at it, so
   without the key there is no form for new reviews either.
3. /reviews shows them all, the newest first, with the rules and how many were
   left out. The page of a report's sample, its order page, its card and the
   first page show the newest ones or the average.

No review is ever made up or paid for. Without reviews these places stay
empty, and nothing leads to /reviews.
"""

import threading
import time
from collections.abc import Callable
from datetime import datetime

from flask import Flask, abort, redirect, render_template, request, url_for

from vama.reports import find_report

from .buyer_name import read_name
from .counts import INDIA
from .order_page import show_reading_page
from .orders import Order, OrderStore
from .owner_page import check_owner_key
from .reviews import (
    HIDDEN, LONGEST_ANSWER, LONGEST_WORDS, MOST_STARS, REASONS, SHOWN,
    STAR_WORDS, STARS_MISSING, WAITING, Rating, Review, ReviewStore,
    read_stars, read_words,
)

# How long a process may go on with the numbers it read. The owner's own
# clicks count at once in the process that answers them.
SECONDS_KEPT = 60
ON_ONE_PAGE = 20
# The newest ones on the page of a sample and before paying.
FEW = 3
# How many decided reviews the owner can look at again.
DECIDED_SHOWN = 30
REVIEW_CHANGED = (
    "The buyer has changed or deleted that review since you opened this page. "
    "Please read it again."
)
# More than anybody may send. What is longer is cut, and then refused.
LONGEST_TYPED = 3000


class ReviewBoard:
    """The numbers that many pages need, read once a minute."""

    def __init__(self, store: ReviewStore, is_test: bool):
        """Takes the reviews, and whether the site runs in test mode."""
        self._store = store
        self.is_test = is_test
        self._lock = threading.Lock()
        self._ratings: dict[str, Rating] = {}
        self._read_at = None

    def rating(self, report_id: str = "") -> Rating:
        """Takes a report id, or "" for all reports. Gives its rating."""
        with self._lock:
            now = time.monotonic()
            if self._read_at is None or now - self._read_at > SECONDS_KEPT:
                self._ratings = self._store.ratings(self.is_test)
                self._read_at = now
            ratings = self._ratings
        if report_id:
            return ratings.get(report_id, Rating())
        return Rating(
            count=sum(rating.count for rating in ratings.values()),
            stars=sum(rating.stars for rating in ratings.values()),
        )

    def newest(self, report_id: str = "", most: int = FEW) -> list[Review]:
        """Takes a report id, or "" for all. Gives the newest reviews."""
        if not self.rating(report_id).count:
            return []
        return self._store.shown(self.is_test, report_id, most)

    def forget(self) -> None:
        """Reads the numbers again the next time."""
        with self._lock:
            self._read_at = None


def day_text(moment: datetime) -> str:
    """Takes a time. Gives its day in India, such as "5 January 2027"."""
    day = moment.astimezone(INDIA)
    return f"{day.day} {day:%B %Y}"


def report_title(report_id: str) -> str:
    """Takes a report id. Gives the title of the report."""
    kind = find_report(report_id)
    return kind.title if kind else report_id


def add_reviews(
    app: Flask, orders: OrderStore, order_page: Callable
) -> None:
    """Takes the app, the orders and the function that shows an order. Adds
    the buyer's form, the page of all reviews and the owner's page."""
    store = ReviewStore(app.config["ORDERS_DB"])
    payments = app.config["PAYMENTS"]
    is_test = bool(payments and payments.is_test)
    board = ReviewBoard(store, is_test)
    app.extensions["reviews"] = board
    app.jinja_env.globals.update(
        review_rating=board.rating, newest_reviews=board.newest,
        most_stars=MOST_STARS,
    )
    app.jinja_env.filters["review_day"] = day_text
    app.jinja_env.filters["report_title"] = report_title

    def sitemap_paths() -> list[str]:
        """Gives /reviews to the sitemap once there is a review."""
        return [url_for("all_reviews")] if board.rating().count else []

    app.extensions.setdefault("sitemap", []).append(sitemap_paths)

    # --- The buyer ---------------------------------------------------------

    @app.context_processor
    def review_form_facts() -> dict:
        """Gives the templates what the form under a report needs."""
        def own_review(order: Order, report_id: str) -> Review | None:
            """Takes an order and one of its reports. Gives its review."""
            return store.find(order.number, report_id)
        return {
            "own_review": own_review, "star_words": STAR_WORDS,
            "review_reasons": REASONS, "longest_review": LONGEST_WORDS,
            "reviews_open": bool(app.config["OWNER_KEY"]),
        }

    @app.post("/order/<token>/review/<report_id>")
    def send_review(token, report_id):
        """Takes the stars, the words and the name to show, or "delete"."""
        order = orders.get(token, app.config["NOW"]()) or abort(404)
        report = order.find_finished(report_id)
        if not order.paid or report is None:
            abort(404)
        if len(order.report_ids) == 1:
            back = url_for("show_order", token=token, _anchor="review")
        else:
            back = url_for("read_report", token=token, report_id=report_id,
                           _anchor="review")
        if request.form.get("delete") == "yes":
            store.delete(order.number, report_id)
            board.forget()
            return redirect(back, 303)
        if not app.config["OWNER_KEY"]:
            abort(404)  # nobody could look at it
        typed = {
            name: request.form.get(name, "")[:LONGEST_TYPED]
            for name in ("stars", "words", "name")
        }
        stars = read_stars(typed["stars"])
        words, words_error = read_words(typed["words"])
        name, name_error = read_name(typed["name"])
        errors = {"words": words_error, "name": name_error,
                  "stars": "" if stars else STARS_MISSING}
        if any(errors.values()):
            details = {"review_typed": typed, "review_errors": errors}
            if len(order.report_ids) == 1:
                return order_page(order, 400, **details)
            return show_reading_page(order, report, **details), 400
        store.save(order.number, report_id, stars, words, name,
                   app.config["NOW"]())
        board.forget()
        return redirect(back, 303)

    # --- Every visitor -----------------------------------------------------

    @app.get("/reviews")
    def all_reviews():
        """Gives the shown reviews of all reports or of one of them."""
        report_id = request.args.get("report", "")
        if report_id and find_report(report_id) is None:
            abort(404)
        page = max(1, request.args.get("page", 1, type=int))
        found = store.shown(is_test, report_id, ON_ONE_PAGE + 1,
                            (min(page, 10_000) - 1) * ON_ONE_PAGE)
        if page > 1 and not found:
            abort(404)
        return render_template(
            "reviews.html", reviews=found[:ON_ONE_PAGE], page=page,
            has_older=len(found) > ON_ONE_PAGE, chosen=report_id,
            rating=board.rating(report_id),
            left_out=store.count(HIDDEN, is_test),
        )

    # --- The owner ---------------------------------------------------------

    def owner_page(owner_key: str, status: int = 200, **details):
        """Takes the key. Gives the owner's page with the new reviews and
        the last ones that were decided."""
        decided = store.in_state(SHOWN, is_test, DECIDED_SHOWN)
        decided += store.in_state(HIDDEN, is_test, DECIDED_SHOWN)
        decided.sort(key=lambda review: review.written_at, reverse=True)
        return render_template(
            "owner_reviews.html", owner_key=owner_key,
            waiting=store.in_state(WAITING, is_test, ON_ONE_PAGE),
            waiting_count=store.count(WAITING, is_test),
            decided=decided[:DECIDED_SHOWN], longest_answer=LONGEST_ANSWER,
            **details,
        ), status

    @app.context_processor
    def waiting_reviews() -> dict:
        """Gives the owner's pages how many reviews wait."""
        return {"reviews_waiting": lambda: store.count(WAITING, is_test)}

    @app.get("/owner/reviews")
    def owner_reviews():
        """Gives the owner the reviews to look at."""
        return owner_page(check_owner_key(app))

    @app.post("/owner/reviews")
    def decide_review():
        """Shows a review with the owner's answer, or leaves it out."""
        owner_key = check_owner_key(app)
        number = request.form.get("number", type=int) or 0
        written_at = request.form.get("written_at", "")
        choice = request.form.get("choice", "")
        if choice == "show":
            typed = request.form.get("answer", "")[:LONGEST_TYPED]
            answer, error = read_words(typed, LONGEST_ANSWER)
            if error:
                return owner_page(owner_key, 400, error=error,
                                  error_number=number, typed_answer=typed)
            known = store.show(number, written_at, answer)
        elif choice == "hide":
            reason = request.form.get("reason", "")
            if reason not in REASONS:
                return owner_page(
                    owner_key, 400, error_number=number,
                    error="Please choose a reason. Few stars are not one.",
                )
            known = store.hide(number, written_at, reason)
        else:
            known = False
        if not known:
            return owner_page(owner_key, 400,
                              error=REVIEW_CHANGED)
        board.forget()
        return redirect(url_for("owner_reviews", key=owner_key), 303)
