"""The sample reports, which are free to read."""

import re
from datetime import datetime, timezone
from html import unescape
from io import BytesIO

import pytest
from book_checks import make_report, random_charts
from pypdf import PdfReader

from vama.reports import REPORTS, find_report
from vama_web import create_app
from vama_web.exports.report_file import (
    FIXED_GUIDANCE, GUIDANCE_END, report_pdf,
)
from vama_web.samples import LENGTH_NOTES

NOW = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)


@pytest.fixture
def client(monkeypatch, database):
    # Even with a key set, a sample page must not call the paid API.
    monkeypatch.setenv("AI_WRITING", "on")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    return create_app({
        "TESTING": True, "NOW": lambda: NOW, "ORDERS_DB": database,
    }).test_client()


@pytest.mark.parametrize("kind", REPORTS, ids=lambda report: report.id)
def test_every_report_has_a_sample(client, kind):
    response = client.get(f"/sample-report/{kind.id}", follow_redirects=True)
    page = response.get_data(as_text=True)
    assert response.status_code == 200
    # Signs such as "&" are escaped in the page, so the page is read back as
    # plain text first.
    assert kind.title in unescape(page)
    assert '<span class="tag">Sample report</span>' in page
    assert "How your own report will differ" in page
    assert "An AI service then rewrites the sentences" in page
    # No AI wrote this page, so it must not say so.
    assert "AI-generated guidance" not in page
    assert "Written by AI" not in page
    assert "From your chart" in page
    # One graphic, drawn with code. The policy of the site allows no styles.
    assert "<svg" in page.split("<main")[1]
    assert "style=" not in page
    assert ("Modern method" in page) == (kind.id == "love")


@pytest.mark.parametrize("report_id", ["career", "milan"])
def test_sample_page_gives_the_real_pages_of_the_sample_pdf(
    client, report_id
):
    kind = find_report(report_id)
    page = unescape(client.get(f"/sample-report/{report_id}").get_data(
        as_text=True
    ))
    data = client.get(f"/sample-report/{report_id}/sample.pdf").data
    pages = len(PdfReader(BytesIO(data)).pages)
    assert f"This sample has {pages} pages as a PDF" in page
    assert "yours may differ by a few" in page
    assert f"/sample-report/{report_id}/sample.pdf?size=phone" in page
    assert "PDF for phones" in page


def test_the_yogas_sample_says_how_long_a_report_of_ones_own_is(client):
    """The made-up person has more yogas than most people, so the sample is
    longer than most reports: "yours may differ by a few" was not true of
    it. The page gives the pages of most charts, and they are measured."""
    page = unescape(client.get("/sample-report/yogas").get_data(as_text=True))
    assert "yours may differ by a few" not in page
    assert LENGTH_NOTES["yogas"] in page
    low, high = map(int, re.search(
        r"most charts give (\d+) to (\d+) pages", LENGTH_NOTES["yogas"]
    ).groups())
    kind = find_report("yogas")
    inside = 0
    charts = random_charts(12, seed=7)
    for number, chart in enumerate(charts):
        report = make_report(kind, chart, number)
        file = report_pdf([report], chart, "", NOW.date())
        pages = len(PdfReader(BytesIO(file)).pages)
        assert low - 8 <= pages <= high + 8, pages
        inside += low <= pages <= high
    assert inside >= 9, inside


def test_sample_page_shows_the_footer_line_of_the_pdf(client):
    page = client.get("/sample-report/love").get_data(as_text=True)
    assert FIXED_GUIDANCE in page and GUIDANCE_END in page
    # A sample page has no order, so it offers no private PDF links.
    assert "Read it on this page" not in page


def test_a_scene_legend_is_drawn_under_the_note(client):
    graphic = {
        "kind": "scene", "after": "x", "title": "Title", "note": "The note.",
        "alt": "A drawing.", "width": 320, "height": 40, "shapes": [],
        "legend": [
            {"look": "ink", "label": "Stronger months"},
            {"look": "white", "label": "Open"},
            {"look": "line-red", "label": "Today"},
        ],
    }
    app = client.application
    with app.app_context():
        macro = app.jinja_env.get_template("_graphics.html").module.scene
        page = str(macro(graphic))
        old = str(macro({**graphic, "legend": []}))
        older = dict(graphic)
        del older["legend"]
        oldest = str(macro(older))
    assert page.index("The note.") < page.index("Stronger months")
    assert page.index("Today") < page.index('<svg class="scene"')
    assert 'class="k-ink"' in page and 'class="k-white"' in page
    assert '<path class="k-line-red"' in page
    assert "style=" not in page
    assert old == oldest and 'class="key"' not in oldest


def test_old_sample_address_shows_the_spouse_report(client):
    page = client.get("/sample-report").get_data(as_text=True)
    assert "January 2027" in page and "December 2033" in page
    assert "made-up person born in Lucknow in April 2000" in page
    assert "is Kumbha (Aquarius). It is the first place" in page


def test_unknown_sample(client):
    assert client.get("/sample-report/luck").status_code == 404
