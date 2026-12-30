"""The free page /will-my-parents-agree: "Will my parents agree to my love
marriage?".

It shows how many of four signs of a love match that the family welcomes stand
in the birth chart, and explains one of them. All of it comes from the Love or
Arranged Marriage Report (vama/reports/love.py), so the page and the report
always agree. The other signs, what the family tends to listen to, the months
for a talk and whom to tell first are only in the report, and the page says so.

A chart cannot give the answer of the parents, so the page never says yes or
no. As with the tools in free_tools.py, nothing typed here is saved.
"""

from datetime import datetime

from flask import Flask, render_template, request, url_for

from vama.chart import Chart
from vama.reports import find_report
from vama.reports.base import MINIMUM_AGE
from vama.reports.book import capital
from vama.reports.love import CONSENT, add_the, talk_months
from vama.reports.topics.love import LOVE_TO_FAMILY

from .birth_form import BirthForm
from .found import OLDEST_AGE, has_lines
from .free_tools import LOVE_ID, form_parts, listing, months, read_adult
from .in_report import lines_of, more_signs
from .places import PlaceIndex

AGES = f"This check is for ages {MINIMUM_AGE} to {OLDEST_AGE}."
# The four signs in plain words, in the order of LOVE_TO_FAMILY, and how many
# of 100 random charts have each. Counted in 16,000 charts; a test counts
# them again.
SIGNS = (
    ("The lord of your 5th house (love) is linked with the lord of your 2nd "
     "(family)", 45),
    ("The lord of your 5th house (love) is linked with the lord of your 9th "
     "(elders)", 32),
    ("Venus (affection) and Jupiter (good advice) are linked", 22),
    ("The lord of your lagna (you) is linked with the lord of your 2nd "
     "(family)", 39),
)
# By the number of signs: so many of 100 charts have exactly this many.
COMMON = (19, 38, 31, 11, 1)
# By the number of signs: the heading of the answer and one sentence.
ANSWERS = (
    ("Your chart leaves this open",
     "It has none of our four signs of a love match that the family "
     "welcomes. Time, good manners and one ally at home then count for more."),
    ("One of four signs of a welcome",
     "Your chart has one of our four signs of a love match that the family "
     "welcomes. One is enough to begin with."),
    ("Two of four signs of a welcome",
     "Your chart has two of our four signs of a love match that the family "
     "welcomes. That is fair ground."),
    ("Three of four signs of a welcome",
     "Your chart has three of our four signs of a love match that the family "
     "welcomes, so such a match lies close to you."),
    ("All four signs of a welcome",
     "Your chart has all four of our signs of a love match that the family "
     "welcomes. Our count cannot be more open than that."),
)


def talk_line(facts: dict) -> str:
    """Takes the facts of the report. Says how many of the next twelve months
    have more support for a talk at home, or "" when they are alike."""
    found = len(talk_months(facts))
    if not found:
        return ""
    verb = "has" if found == 1 else "have"
    return (
        f"{found} of your next twelve months {verb} more support for a talk "
        "at home than the rest. Which ones, by name."
    )


def parents_answer(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the time. Gives what the page shows."""
    facts = find_report(LOVE_ID).calculate(chart, now)
    rows = []
    for bridge, words, (name, share) in zip(
        facts["bridges"]["to_family"], LOVE_TO_FAMILY, SIGNS
    ):
        reason = bridge["reason"]
        rows.append({
            "name": name, "share": share, "found": bool(reason),
            "why": capital(add_the(reason)) + "." if reason else "",
            "means": words.means,
        })
    count = sum(row["found"] for row in rows)
    big, text = ANSWERS[count]
    first = next((row for row in rows if row["found"]), None)
    return {
        "big": big, "text": text, "first": first, "count": count,
        "common": COMMON[count],
        "lines": lines_of(
            LOVE_ID, facts, talk_line(facts), more_signs(count - 1),
            "How your family may take the news, and what they listen to.",
        ),
    }


def add_parents_agree(app: Flask, places: PlaceIndex) -> None:
    """Takes the app and the place list. Adds the page. Its form is limited
    per address like the kundli form (rate_limit.py)."""
    report = find_report(LOVE_ID)

    app.extensions.setdefault("sitemap", []).append(
        lambda: [url_for("parents_agree")]
    )

    def form_page(form: BirthForm | None = None, status: int = 200,
                  listed: dict | None = None):
        """Takes a form with errors, or None. Gives the page with the form."""
        page = render_template(
            "parents_agree.html", months=months(), report=report,
            signs=SIGNS, consent=CONSENT, **form_parts(form),
            **(listed or {}),
        )
        return page, status

    @app.get("/will-my-parents-agree")
    def parents_agree():
        """Gives the form. Without errors it is a page for search engines."""
        return form_page(listed=listing(
            app, "Will my parents agree to my love marriage? Free check",
            "parents_agree",
        ))

    @app.post("/will-my-parents-agree")
    def parents_agree_answer():
        """Takes the birth details. Gives the signs, without saving them."""
        now = app.config["NOW"]()
        form = read_adult(request.form, places, now, AGES)
        # The months of the report name ages some years ahead.
        if form.chart is not None and not has_lines(form.chart, now):
            form.errors["date"] = AGES
        if form.errors:
            return form_page(form, 400)
        return render_template(
            "parents_agree_answer.html", first=form.values, report=report,
            answer=parents_answer(form.chart, now), consent=CONSENT,
        )
