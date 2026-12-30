"""The two free tools: the Guna Milan score and "Love or arranged?"."""

import re
import sqlite3
from datetime import datetime, timezone
from html import unescape

import pytest
from flask.testing import FlaskClient
from test_web_all_pages import HONEST, PROMISE_OR_FEAR, sentences_of

from vama.brand import SITE_NAME
from vama.matching import (
    BRIDE, GROOM, MOST_POINTS, MoonPlace, match_charts, match_moons,
    star_parts, website_gana_points, website_total,
)
from vama.reports import love
from vama.reports.milan import CONSENT, SUMMARY_SENTENCE
from vama_web import create_app
from vama_web.birth_form import FIELDS, read_form
from vama_web.extras import PERMISSION
from vama_web.free_tools import (
    FAMILY_SIDE, LOVE_ADULTS, OWN_SIDE, love_facts, strongest_reason,
)
from vama_web.guna_score import (
    GUNA_MILAN, first_sentence, guna_facts, website_note,
)
from vama_web.places import default_index
from vama_web.two_people import FIRST

NOW = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
BIRTH = {
    "day": "1", "month": "6", "year": "1995", "hour": "2", "minute": "30",
    "ampm": "PM", "place": "1269843",
}
PARTNER = {
    "day": "14", "month": "3", "year": "1993", "hour": "6", "minute": "20",
    "ampm": "PM", "place": "1259229",
}
CHILD = BIRTH | {"year": "2012"}
SCORE = "/guna-milan/score"
SECOND = "/guna-milan/second-person"
LEAN = "/love-or-arranged"


class Site:
    """The website in test payment mode, with a fixed clock."""

    def __init__(self, database, **config):
        """Takes the database path and extra settings."""
        self.database = database
        self.app = create_app({
            "TESTING": True, "NOW": lambda: NOW, "ORDERS_DB": database,
            "PAYMENT_MODE": "test", **config,
        })
        self.client = self.app.test_client()

    def second_step(self, side="bride", **changes):
        """Sends the first person. Gives the answer with the second step."""
        return self.client.post(SECOND, data=BIRTH | changes | {
            "buyer_is": side,
        })

    def score(self, side="bride", permission="yes", **changes):
        """Goes through both steps. Gives the answer with the score."""
        step = self.second_step(side)
        assert step.status_code == 200
        data = hidden_fields(step.text, "guna_milan_score")
        data |= PARTNER | changes
        if permission:
            data["permission"] = permission
        return self.client.post(SCORE, data=data)

    def chart_count(self) -> int:
        """Gives how many charts are saved."""
        db = sqlite3.connect(self.database)
        tables = db.execute(
            "SELECT name FROM sqlite_master WHERE name = 'charts'"
        ).fetchall()
        count = 0
        if tables:
            count = db.execute("SELECT COUNT(*) FROM charts").fetchone()[0]
        db.close()
        return count


@pytest.fixture
def site(database):
    """Gives the website with an empty database."""
    return Site(database)


def form_html(page: str, endpoint_path: str) -> str:
    """Takes a page and the address a form sends to. Gives that form."""
    for form in re.findall(r"<form\b.*?</form>", page, re.DOTALL):
        if f'action="{endpoint_path}"' in form:
            return form
    raise AssertionError(f"No form for {endpoint_path}")


def hidden_fields(page: str, endpoint: str) -> dict:
    """Takes a page and "guna_milan_score" or "save_kundli". Gives the hidden
    fields of the form that goes there, without the CSRF token.
    """
    path = {"guna_milan_score": SCORE, "save_kundli": "/kundli"}[endpoint]
    return fields_to(page, path)


def fields_to(page: str, path: str) -> dict:
    """Takes a page and the address of one of its forms. Gives the hidden
    fields of that form, without the CSRF token."""
    form = form_html(page, path)
    fields = dict(re.findall(
        r'<input type="hidden" name="(\w+)" value="([^"]*)">', form
    ))
    fields.pop("csrf_token", None)
    return {name: unescape(value) for name, value in fields.items()}


def chart_of(details: dict):
    """Takes birth fields. Gives the chart, as the forms calculate it."""
    return read_form(details, default_index(), NOW).chart


def check_wording(page: str) -> None:
    """The checks of tests/test_web_all_pages.py for one page."""
    for sentence in sentences_of(page):
        assert not PROMISE_OR_FEAR.search(sentence), sentence
        text = unescape(sentence).replace(SITE_NAME, "")
        if re.search(r"\bAI\b", text):
            assert HONEST.search(text), sentence


# --- The pages ---------------------------------------------------------------

def test_both_tools_are_on_the_first_page_and_in_the_menus(site):
    home = site.client.get("/").text
    for path, title in (
        ("/guna-milan", "Guna Milan score"), (LEAN, "Love or arranged?"),
    ):
        assert f'<a href="{path}">{title}</a>' in home
    footer = home.split("<footer")[1]
    assert '<a href="/guna-milan">Free Guna Milan</a>' in footer
    assert f'<a href="{LEAN}">Love or arranged?</a>' in footer
    header = home.split("<header")[1].split("</header>")[0]
    assert 'href="/guna-milan"' in header


def test_both_tools_are_public_pages_for_search_engines(database):
    site = Site(database, SITE_URL="https://vama.example/")
    sitemap = site.client.get("/sitemap.xml").text
    for path in ("/guna-milan", LEAN):
        assert f"<loc>https://vama.example{path}</loc>" in sitemap
        page = site.client.get(path).text
        assert f'<link rel="canonical" href="https://vama.example{path}">' \
            in page
        assert "noindex" not in page
        assert '"@type": "WebApplication"' in unescape(page) or \
            '"@type":"WebApplication"' in unescape(page)


@pytest.mark.parametrize("path, report", [
    ("/guna-milan", "milan"), (LEAN, "love"),
])
def test_each_tool_links_to_its_report_and_the_free_kundli(site, path, report):
    page = site.client.get(path).text
    assert f'href="/sample-report/{report}"' in page
    assert 'href="/#birth"' in page
    check_wording(page)


def test_back_can_show_a_result_again_but_no_proxy_keeps_it(site):
    for answer in (site.score(), site.client.post(LEAN, data=BIRTH)):
        assert answer.status_code == 200
        assert answer.headers["Cache-Control"] == "private, no-cache"
        assert 'name="robots" content="noindex"' in answer.text


# --- Guna Milan --------------------------------------------------------------

def test_the_first_step_carries_the_details_in_hidden_fields(site):
    step = site.second_step()
    assert step.status_code == 200
    data = hidden_fields(step.text, "guna_milan_score")
    for name in FIELDS:
        assert FIRST + name in data
    assert data["first_place"] == "1269843"
    assert data["buyer_is"] == "bride"
    # The details are not in any address, and the page says who comes first.
    assert "1269843" not in step.request.url
    assert "Counted as the bride." in step.text
    assert "Counted as the groom in the old tables." in step.text


def test_the_permission_box_is_never_ticked_in_advance(site):
    step = site.second_step().text
    box = re.search(r'<input type="checkbox" name="permission"[^>]*>', step)
    assert box and "checked" not in box[0]
    assert PERMISSION in unescape(step)
    answer = site.score(permission="")
    assert answer.status_code == 400
    assert "We can only use these details if the person agrees." in \
        answer.text
    box = re.search(r'<input type="checkbox" name="permission"[^>]*>',
                    answer.text)
    assert "checked" not in box[0]


def test_the_score_is_the_count_of_the_matching_report(site):
    answer = site.score()
    assert answer.status_code == 200
    page = unescape(answer.text)
    match = match_charts(chart_of(BIRTH), chart_of(PARTNER), BRIDE)
    total = f"{match.total:g}"
    assert f"{total} of {MOST_POINTS} gunas" in page
    for koota in match.kootas:
        assert f"<th scope=\"row\">{koota.name}</th>" in page
        assert f"{koota.points:g} of {koota.most}" in page
    assert SUMMARY_SENTENCE in page
    assert CONSENT in page
    assert "nothing is sent to an AI service" in page
    check_wording(answer.text)


def test_the_side_changes_only_the_side(site):
    groom = guna_facts(chart_of(BIRTH), chart_of(PARTNER), GROOM)
    bride = guna_facts(chart_of(BIRTH), chart_of(PARTNER), BRIDE)
    assert groom["side"] == "groom" and groom["other_side"] == "bride"
    assert bride["side"] == "bride" and bride["other_side"] == "groom"
    assert groom["first_moon"] == bride["first_moon"]
    for facts, side in ((groom, GROOM), (bride, BRIDE)):
        match = match_charts(chart_of(BIRTH), chart_of(PARTNER), side)
        assert facts["total"] == f"{match.total:g}"


def test_nothing_is_saved(site):
    site.score()
    site.client.post(LEAN, data=BIRTH)
    assert site.chart_count() == 0


def test_a_side_must_be_chosen(site):
    answer = site.client.post(SECOND, data=BIRTH)
    assert answer.status_code == 400
    assert "Choose one of the two." in answer.text


@pytest.mark.parametrize("who", ["first", "second"])
def test_both_people_must_be_adults(site, who):
    if who == "first":
        answer = site.second_step(**CHILD)
    else:
        answer = site.score(**{"year": "2012"})
    assert answer.status_code == 400
    assert GUNA_MILAN.too_young in answer.text


def test_wrong_details_of_the_second_person_keep_the_first(site):
    answer = site.score(day="31", month="2")
    assert answer.status_code == 400
    assert "That date does not exist." in answer.text
    assert hidden_fields(answer.text, "guna_milan_score")["first_day"] == "1"


def test_the_first_person_can_be_changed(site):
    step = site.second_step()
    form = form_html(step.text, SECOND)
    data = dict(re.findall(r'type="hidden" name="(\w+)" value="([^"]*)"',
                           form))
    data.pop("csrf_token")
    answer = site.client.post(SECOND, data=data)
    assert answer.status_code == 200
    assert 'name="day" inputmode="numeric" autocomplete="off" maxlength="2" ' \
        'placeholder="15" value="1"' in answer.text
    assert 'id="bride" name="buyer_is" value="bride" checked' in answer.text


def test_changed_hidden_fields_lead_back_to_the_first_step(site):
    step = site.second_step()
    data = hidden_fields(step.text, "guna_milan_score") | PARTNER
    data |= {"first_year": "2030", "permission": "yes"}
    answer = site.client.post(SCORE, data=data)
    assert answer.status_code == 400
    assert "Next: the second person" in answer.text


def pair_where_gana_tables_differ():
    """Gives two Moons for which the Gana table of other apps differs."""
    for star, sign, padas in star_parts():
        for other_star, other_sign, other_padas in star_parts():
            bride = MoonPlace(sign, star, padas[0])
            groom = MoonPlace(other_sign, other_star, other_padas[0])
            match = match_moons(bride, groom)
            if website_gana_points(bride, groom) != \
                    match.find("gana").points:
                return match
    raise AssertionError("No such pair")


def test_the_note_on_other_websites():
    match = pair_where_gana_tables_differ()
    note = website_note(match)
    assert "PyJHora" in note
    assert f"would read {website_total(match):g}" in note
    same = match_moons(MoonPlace(0, 0, 1), MoonPlace(0, 0, 1))
    assert "changes nothing here" in website_note(same)


def test_the_reading_is_one_sentence():
    assert first_sentence("One. Two. Three.") == "One."
    facts = guna_facts(chart_of(BIRTH), chart_of(PARTNER), BRIDE)
    assert facts["reading"].count(". ") == 0
    assert facts["reading"].endswith(".")
    assert facts["line"].startswith(f"{facts['total']} of 36:")


# --- Love or arranged --------------------------------------------------------

def test_the_lean_is_the_one_of_the_report(site):
    chart = chart_of(BIRTH)
    report = love.calculate(chart, NOW)
    facts = love_facts(chart, NOW)
    assert facts["lean"] == report["lean"]
    answer = site.client.post(LEAN, data=BIRTH)
    assert answer.status_code == 200
    page = unescape(answer.text)
    assert facts["sentence"] in page and facts["reason"]["text"] in page
    assert "This is a tendency, not a verdict." in page
    # The percentage and the other rules are only in the report.
    article = re.search(r"<article.*?</article>", page, re.S).group()
    assert "%" not in article and 'class="scale' not in article
    met = [item for item in report["love_rows"] + report["family_rows"]
           if item["points"]]
    assert f"Your chart meets {len(met)} of the eleven rules." in page
    assert "eleven rules. The points" not in article
    check_wording(answer.text)


def test_the_reason_has_the_most_points_of_the_side():
    rows_own = [
        {"rule": "Venus and Mars related", "points": 2, "reason": "x"},
        {"rule": "Mars touches the 5th or 7th house", "points": 1,
         "reason": "Mars sits in your 7th house"},
        {"rule": "5th lord linked with the 7th lord", "points": 0,
         "reason": "No"},
    ]
    rows_family = [
        {"rule": "7th lord linked with the 2nd lord", "points": 3,
         "reason": "y"},
        {"rule": "Jupiter tied to the 7th house or its lord", "points": 2,
         "reason": "z"},
    ]
    for lean, side in (("love", OWN_SIDE), ("arranged", FAMILY_SIDE),
                       ("both", FAMILY_SIDE)):
        reason = strongest_reason(rows_own, rows_family, lean)
        assert reason["side"] == side
        assert reason["text"][0].isupper() and reason["text"].endswith(".")
    # On a tie in the middle your own choice comes first.
    reason = strongest_reason(rows_own, rows_family[1:], "both")
    assert reason["side"] == OWN_SIDE
    assert strongest_reason([rows_own[2]], [], "love") is None


def test_the_lean_is_for_adults(site):
    answer = site.client.post(LEAN, data=CHILD)
    assert answer.status_code == 400
    assert LOVE_ADULTS in answer.text


def test_wrong_details_come_back_with_errors(site):
    answer = site.client.post(LEAN, data=BIRTH | {"hour": "13"})
    assert answer.status_code == 400
    assert "Enter an hour 1 to 12, minutes 0 to 59." in answer.text


# --- Going further -----------------------------------------------------------

@pytest.mark.parametrize("report", ["milan", "love"])
def test_the_quiet_button_makes_the_free_kundli(site, report):
    if report == "milan":
        page = site.score().text
    else:
        page = site.client.post(LEAN, data=BIRTH).text
    forms = re.findall(
        r'<form method="post" action="/kundli">.*?</form>', page, re.DOTALL
    )
    assert len(forms) == 1
    free = dict(re.findall(r'name="(\w+)" value="([^"]*)"', forms[0]))
    assert "report" not in free
    assert free["day"] == "1" and free["place"] == "1269843"
    free.pop("csrf_token")
    answer = site.client.post("/kundli", data=free)
    assert answer.status_code == 303
    assert answer.location.startswith("/kundli/")
    assert site.chart_count() == 1


def test_without_sales_only_the_free_kundli_is_offered(database):
    site = Site(database, PAYMENT_MODE="", PAYMENTS=None)
    page = site.client.post(LEAN, data=BIRTH).text
    assert page.count('action="/kundli"') == 1
    assert "Reports cannot be bought at the moment." in page


# --- Forms and limits --------------------------------------------------------

@pytest.mark.parametrize("path", [SECOND, SCORE, LEAN])
def test_forms_need_the_token(site, path):
    client = site.app.test_client()
    # The plain client sends no token, unlike the one in conftest.py.
    answer = FlaskClient.post(client, path, data=BIRTH)
    assert answer.status_code == 400
    assert "Please send the form again" in answer.text


@pytest.mark.parametrize("endpoint, send", [
    ("guna_milan_second", lambda site: site.second_step()),
    ("guna_milan_score", lambda site: site.score()),
    ("love_or_arranged_lean",
     lambda site: site.client.post(LEAN, data=BIRTH)),
])
def test_forms_are_limited_like_the_kundli_form(database, endpoint, send):
    site = Site(database, RATE_LIMITS={endpoint: 1})
    assert send(site).status_code == 200
    answer = send(site)
    assert answer.status_code == 429
    assert "Too many tries" in answer.text


def test_the_privacy_page_says_the_tools_store_nothing(site):
    privacy = unescape(site.client.get("/privacy").text)
    assert "Love or arranged?\" lean store nothing" in privacy
    assert "The second person's details never are." in privacy
