"""Policy pages, tags for search engines, and the small files they read."""

import re
import struct

import pytest

from vama_web import create_app
from vama_web.bundle import BUNDLE

# The sitemap lists the samples in the order of the twelve reports.
PAGES = (
    "/", "/sample-report/career", "/sample-report", "/sample-report/milan",
    "/sample-report/wealth", "/sample-report/harmony", "/sample-report/love",
    "/sample-report/business", "/sample-report/karmic",
    "/sample-report/numerology", "/sample-report/yogas",
    "/sample-report/places", "/sample-report/muhurta",
    "/sample-report/year", "/method", "/about", "/privacy", "/terms", "/refund-policy", "/contact",
    "/fair-selling",
    # The free tools (vama_web/free_tools.py).
    "/guna-milan", "/love-or-arranged", "/guna-milan/meaning",
    "/guna-milan/by-name", "/biodata", "/rashi-by-name", "/baby-name-letters",
    "/when-will-i-marry", "/mangal-dosha", "/future-spouse", "/varshphal",
)
# Each sample report has its own picture. "/sample-report" is Marriage Timing.
PICTURES = {"/sample-report": "share-spouse.png"} | {
    path: f"share-{path.rsplit('/', 1)[1]}.png"
    for path in PAGES if path.startswith("/sample-report/")
}


def make_client(database, **config):
    """Takes settings. Gives a test browser for the site."""
    return create_app({"ORDERS_DB": database, **config}).test_client()


def tag(page, name):
    """Takes a page and a meta tag name. Gives the tag's content."""
    found = re.findall(
        rf'<meta (?:name|property)="{name}" content="([^"]*)">', page
    )
    assert len(found) == 1, name
    return found[0]


def test_every_public_page_describes_itself(database):
    client = make_client(database)
    descriptions = set()
    for path in PAGES:
        response = client.get(path)
        assert response.status_code == 200
        page = response.text
        assert 40 <= len(tag(page, "description")) <= 165, path
        descriptions.add(tag(page, "description"))
        assert tag(page, "og:description") == tag(page, "description")
        assert tag(page, "og:title") == re.search(
            "<title>(.*?)</title>", page
        )[1]
        assert tag(page, "og:url") == f"http://localhost{path}"
        picture = PICTURES.get(path, "share.png")
        assert tag(page, "og:image") == f"http://localhost/static/{picture}"
        assert "noindex" not in page
        for link in (
            "/method", "/about", "/privacy", "/terms", "/refund-policy",
            "/contact",
        ):
            assert f'<a href="{link}">' in page, (path, link)
    assert len(descriptions) == len(PAGES)


def test_share_images_have_the_promised_size(database):
    client = make_client(database)
    pictures = set()
    for name in ("share.png", *PICTURES.values()):
        picture = client.get(f"/static/{name}").data
        assert struct.unpack(">II", picture[16:24]) == (1200, 630)
        pictures.add(picture)
    # The site picture and one for each of the thirteen reports.
    assert len(pictures) == 14


def test_favicon(database):
    response = make_client(database).get("/favicon.ico")
    assert response.status_code == 200
    reserved, kind, count = struct.unpack("<HHH", response.data[:6])
    assert (reserved, kind, count) == (0, 1, 3)


def test_robots_and_sitemap_use_the_public_address(database):
    client = make_client(database, SITE_URL="https://vama.example/")
    robots = client.get("/robots.txt")
    assert robots.mimetype == "text/plain"
    assert "Sitemap: https://vama.example/sitemap.xml" in robots.text
    sitemap = client.get("/sitemap.xml")
    assert sitemap.mimetype == "application/xml"
    assert sitemap.text.startswith("<?xml")
    addresses = re.findall("<loc>(.*?)</loc>", sitemap.text)
    # The learning pages come after these (tests/test_web_learn.py).
    # So do those for birth stars and wedding dates (tests/test_star_tools.py)
    # and the daily panchang (tests/test_daily_panchang.py)
    # the rashifal (tests/test_rashifal.py) and the good dates
    # (tests/test_muhurat_pages.py), and Sade Sati
    # (tests/test_sade_sati_pages.py), and Kharmas
    # (tests/test_kharmas_page.py), and the rashi by birth
    # (tests/test_birth_signs.py) and the checks about work
    # (tests/test_work_checks.py), and those of a chart
    # (tests/test_chart_checks.py and tests/test_money_abroad.py),
    # and the numbers (tests/test_numbers_page.py), and the list of
    # all free tools (tests/test_tool_list.py) and the love
    # compatibility check (tests/test_love_match.py), and the
    # eclipses (tests/test_eclipses.py) and the days of the Moon
    # (tests/test_fast_days.py) and festivals (tests/test_festivals.py)
    # and the transits of a year (tests/test_transit_page.py) and the page
    # on a late marriage (tests/test_spouse_pace.py) and on a government
    # job (tests/test_career_service.py), and the dashas
    # (tests/test_dasha_page.py), and the times in which weddings wait
    # (tests/test_waiting_times.py) and the Upapada
    # (tests/test_upapada.py) and the time of a job
    # (tests/test_job_timing.py) and Pitra dosh (tests/test_pitra.py)
    # and the doshas of two stars (tests/test_star_doshas.py)
    # and pairs of rashis (tests/test_rashi_pairs.py). The page of a star
    # lies under /star-match (tests/test_star_partners.py). The page that
    # tests a matching app is in tests/test_app_check.py, and Papasamyam
    # in tests/test_papa_page.py, and exams in tests/test_exam_timing.py.
    # The year of one person is in tests/test_my_year.py, and the two pages
    # for people in love are in tests/test_find_love.py. The page for people
    # without a birth time is in tests/test_no_birth_time.py, and the one on
    # Sade Sati and marriage in tests/test_spouse_saturn.py. Aaj ka rashifal
    # is in tests/test_daily_rashifal.py, and the four reasons for "kundli not
    # matching" are in tests/test_not_matching.py.
    later = ("/learn", "/star-match", "/compare-matches", "/wedding-dates",
             "/panchang", "/rashifal", "/muhurat",
             "/sade-sati", "/kharmas", "/rashi-nakshatra",
             "/job-or-business", "/which-career", "/raj-yoga", "/kaal-sarp",
             "/money-style", "/life-abroad", "/numerology", "/free-tools",
             "/love-compatibility", "/grahan",
             "/ekadashi", "/purnima", "/amavasya", "/festivals",
             "/gochar", "/marriage-delay", "/pradosh", "/sankashti",
             "/government-job", "/mahadasha", "/chaturmas",
             "/upapada-lagna", "/when-will-i-get-a-job",
             "/pitra-dosh", "/nadi-dosha", "/bhakoot-dosha", "/rashi-match",
             "/guna-milan/check-your-app", "/papasamyam", "/exam-timing",
             "/horoscope-by-date-of-birth", "/when-will-i-find-love",
             "/will-my-parents-agree", "/kundli-without-birth-time",
             "/marriage-in-sade-sati", "/rashifal/today",
             "/kundli-not-matching")
    others = [address for address in addresses
              if not address.removeprefix("https://vama.example")
              .startswith(later)]
    assert others == [f"https://vama.example{path}" for path in PAGES]
    assert "https://vama.example/learn/jupiter-in-7th-house" in addresses


def test_error_page_is_not_listed(database):
    page = make_client(database).get("/nothing-here").text
    assert tag(page, "robots") == "noindex"
    assert "og:url" not in page


def test_policies_cover_what_they_must(database):
    client = make_client(database)
    privacy = client.get("/privacy").text
    assert "birth date, time and place you enter" in privacy
    assert "anyone who has the link can open the page" in privacy
    assert "only chart results" in privacy
    assert "add a name to print on the report" in privacy
    assert "opened with its order number and the birth date" in privacy
    terms = client.get("/terms").text
    assert "Astrology is for reflection" in terms
    assert "major decisions" in terms
    # The prices of single reports, and the bundle, from the code.
    assert BUNDLE.price == 199900
    assert "Each paid report costs ₹299, ₹399, ₹499, ₹599 or ₹699" in terms
    assert f"All {BUNDLE.count} together cost ₹1,999" in terms
    assert "only way back" not in terms


@pytest.mark.parametrize("mailer, expected", [
    (None, "opens your own email app"),
    (object(), "We do not store the address"),
])
def test_privacy_page_says_what_happens_to_an_email(
    database, mailer, expected
):
    page = make_client(database, MAILER=mailer).get("/privacy").text
    assert expected in page


class FakeClaude:
    name, is_sample = "claude", False


@pytest.mark.parametrize("config, expected, unexpected", [
    ({}, "No AI service is connected", "Claude, an AI service"),
    ({"WRITER": FakeClaude()}, "Claude, an AI service",
     "No AI service is connected"),
])
def test_privacy_page_says_whether_ai_is_used(
    database, config, expected, unexpected
):
    page = make_client(database, **config).get("/privacy").text
    assert expected in page
    assert unexpected not in page


def test_pages_say_when_nothing_is_on_sale(database):
    client = make_client(database)
    for path in ("/privacy", "/terms", "/refund-policy"):
        assert "No reports are on sale" in client.get(path).text
    assert "payment company on its own page" not in client.get("/privacy").text
    client = make_client(database, PAYMENT_MODE="test")
    for path in ("/privacy", "/terms", "/refund-policy"):
        page = client.get(path).text
        assert "No reports are on sale" not in page
        assert "test mode" in page


def test_nothing_is_promised_without_a_contact(database):
    client = make_client(database, CONTACT="")
    assert "To have yours deleted" not in client.get("/privacy").text
    assert "no contact address yet" in client.get("/refund-policy").text
    assert "What to include" not in client.get("/contact").text
    client = make_client(database, CONTACT="help@example.com")
    assert "To have yours deleted" in client.get("/privacy").text
    assert "no contact address yet" not in client.get("/refund-policy").text
    assert "What to include" in client.get("/contact").text


def test_contact_page(database):
    page = make_client(database, CONTACT="help@example.com").get("/contact").text
    assert 'href="mailto:help@example.com"' in page
    page = make_client(database, CONTACT="").get("/contact").text
    assert "No contact address has been set up" in page
