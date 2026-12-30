"""The learning pages (/learn): every page opens, describes itself, is in the
sitemap and has its own text, with the rule and source behind it.
"""

import json
import re
import uuid
from collections import Counter
from datetime import datetime, timezone
from html import unescape
from pathlib import Path

import pytest
from test_web_all_pages import HONEST, PROMISE_OR_FEAR, sentences_of

from vama.brand import SITE_NAME
from vama.constants import NAKSHATRAS, SIGNS
from vama_web import create_app
from vama_web.learn import GROUPS, PAGES, lord_table

INSTANCE = Path(__file__).resolve().parent.parent / "instance"
PRIVATE_SETTINGS = ("SITE_URL", "SOURCE_URL", "PAYMENT_MODE", "AI_WRITING")

# Pages of the rest of the site whose title and description must differ too.
OTHER_PAGES = ("/", "/about", "/privacy", "/terms", "/refund-policy",
               "/contact", "/find-report")

LEARN_PATHS = (
    "/learn",
    *[f"/learn/{group.slug}" for group in GROUPS],
    *[f"/learn/{slug}" for slug in PAGES],
)

# Nothing about health, the length of life, children or remedies.
NOT_HERE = re.compile(
    r"\b(health\w*|illness\w*|ill|disease\w*|sick\w*|die|dies|died|dying|"
    r"longevity|life ?span|length of life|long life|medic\w*|hospitals?|"
    r"doctor\w*|surgery|injur\w*|fertil\w*|pregnan\w*|child|children|"
    r"remed\w*|gemstones?|puja)\b",
    re.I,
)


@pytest.fixture(scope="module")
def site():
    """Gives (test browser, {path: page}) for every learning page.

    The pages are opened once for all tests here, on a throw-away database.
    """
    INSTANCE.mkdir(exist_ok=True)
    database = INSTANCE / f"test-{uuid.uuid4().hex}.db"
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("VAMA_ENV", "development")
        for name in PRIVATE_SETTINGS:
            patch.delenv(name, raising=False)
        client = create_app({"ORDERS_DB": database}).test_client()
        pages = {}
        for path in LEARN_PATHS:
            response = client.get(path)
            assert response.status_code == 200, path
            pages[path] = response.text
        yield client, pages
    database.unlink(missing_ok=True)


def tag(page: str, name: str) -> str:
    """Takes a page and a meta tag name. Gives the tag's content."""
    found = re.findall(
        rf'<meta (?:name|property)="{name}" content="([^"]*)">', page
    )
    assert len(found) == 1, name
    return unescape(found[0])


def title_of(page: str) -> str:
    """Takes a page. Gives the text of its <title>."""
    return unescape(re.search("<title>(.*?)</title>", page)[1])


def main_text(page: str) -> str:
    """Takes a learning page. Gives the text of its meaning part."""
    part = re.search(
        r'<section id="meaning" class="meaning">(.*?)</section>', page, re.S
    )[1]
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", part)).split())


def structured(page: str) -> list[dict]:
    """Takes a page. Gives its JSON-LD facts."""
    return [
        json.loads(found) for found in re.findall(
            r'<script type="application/ld\+json">(.*?)</script>', page
        )
    ]


def test_the_tables_make_408_pages_and_two_checks_in_seven_groups():
    counts = Counter(page.group for page in PAGES.values())
    assert counts == {
        "planets-in-houses": 108, "planets-in-signs": 108,
        "house-lords": 144, "nakshatras": 27, "signs": 12,
        "mahadashas": 9, "marriage-checks": 2,
    }
    assert list(PAGES)[-2:] == ["papasamyam", "dasa-sandhi"]
    # A slug is never used twice, also not by a group page.
    assert not set(PAGES) & {group.slug for group in GROUPS}


def test_every_learn_page_opens(site):
    _, pages = site
    assert len(pages) == 1 + 7 + 410
    for path, page in pages.items():
        assert "<h1>" in page, path
        assert 'href="/#birth"' in page, path  # the free kundli
        assert "standard wording" in page, path


def test_titles_and_descriptions_are_unique(site):
    client, pages = site
    titles = Counter()
    descriptions = Counter()
    for path, page in pages.items():
        description = tag(page, "description")
        assert 40 <= len(description) <= 165, (path, description)
        assert tag(page, "og:description") == description
        assert tag(page, "og:title") == title_of(page)
        assert tag(page, "og:url") == f"http://localhost{path}"
        assert f'<link rel="canonical" href="http://localhost{path}">' in page
        assert "noindex" not in page, path
        assert title_of(page).endswith(f" | {SITE_NAME}")
        assert len(title_of(page)) <= 80, path
        titles[title_of(page)] += 1
        descriptions[description] += 1
    for path in OTHER_PAGES:
        other = client.get(path).text
        titles[title_of(other)] += 1
        descriptions[tag(other, "description")] += 1
    assert max(titles.values()) == 1, titles.most_common(2)
    assert max(descriptions.values()) == 1, descriptions.most_common(2)


def test_every_page_is_in_the_sitemap_once(site):
    client, _ = site
    sitemap = client.get("/sitemap.xml").text
    addresses = re.findall("<loc>(.*?)</loc>", sitemap)
    learn = [address for address in addresses if "/learn" in address]
    assert learn == [f"http://localhost{path}" for path in LEARN_PATHS]


def test_no_two_pages_share_their_main_text(site):
    _, pages = site
    texts = {}
    for path, page in pages.items():
        if path.count("/") == 2 and path[7:] in PAGES:
            texts[path] = main_text(page)
    assert len(texts) == 410
    assert len(set(texts.values())) == 410
    # Not even one sentence of the main text comes on two pages.
    seen = {}
    for path, text in texts.items():
        # No thin pages: the shortest text of the tables has 49 words.
        assert len(text.split()) >= 45, path
        for sentence in re.split(r"(?<=[.!?]) +", text):
            if len(sentence) > 40:
                assert sentence not in seen, (path, seen.get(sentence))
                seen[sentence] = path


def test_main_text_comes_from_the_tables():
    jupiter = PAGES["jupiter-in-7th-house"]
    from vama.meanings.planet_in_house import PLANET_IN_HOUSE
    assert jupiter.main_text == PLANET_IN_HOUSE["Jupiter"][7].means
    assert jupiter.helps == PLANET_IN_HOUSE["Jupiter"][7].helps


def test_articles_and_breadcrumbs_for_search_engines(site):
    _, pages = site
    for path, page in pages.items():
        facts = structured(page)
        kinds = [fact["@type"] for fact in facts]
        crumbs = facts[-1]
        assert crumbs["@type"] == "BreadcrumbList"
        names = [item["name"] for item in crumbs["itemListElement"]]
        assert names[:2] == ["Home", "Learn"]
        assert crumbs["itemListElement"][-1]["item"] == \
            f"http://localhost{path}"
        slug = path.removeprefix("/learn").lstrip("/")
        if slug in PAGES:
            assert kinds == ["Article", "BreadcrumbList"], path
            article = facts[0]
            heading = re.search("<h1>(.*?)</h1>", page)[1]
            assert article["headline"] == unescape(heading)
            assert article["url"] == f"http://localhost{path}"
            assert article["description"] == tag(page, "description")
            assert len(names) == 4
        else:
            assert kinds == ["BreadcrumbList"], path


def test_breadcrumbs_on_the_page_lead_back(site):
    _, pages = site
    page = pages["/learn/jupiter-in-7th-house"]
    crumbs = re.search(r'<nav class="crumbs".*?</nav>', page, re.S)[0]
    assert re.findall(r'href="([^"]+)"', crumbs) == [
        "/", "/learn", "/learn/planets-in-houses",
    ]
    assert '<li aria-current="page">Jupiter in the 7th house</li>' in crumbs


def test_every_link_on_a_learn_page_leads_somewhere(site):
    _, pages = site
    checked = 0
    for path, page in pages.items():
        for link in re.findall(r'href="(/learn[^"]*)"', page):
            assert unescape(link) in pages, (path, link)
            checked += 1
    assert checked > 5000


def test_pages_hold_no_birth_details_and_no_forms(site):
    _, pages = site
    for path, page in pages.items():
        assert "<form" not in page, path
        assert "/kundli/" not in page, path
        # The only input is the Pause switch that every page has.
        switch = '<input type="checkbox" id="still" class="unseen">'
        assert page.count(switch) == 1, path
        assert "<input" not in page.replace(switch, ""), path


def test_no_fear_no_health_and_no_ai_claims(site):
    _, pages = site
    for path, page in pages.items():
        descriptions = re.findall(r'content="([^"]*)"', page)
        for sentence in sentences_of(page) + descriptions:
            sentence = unescape(sentence)
            assert not PROMISE_OR_FEAR.search(sentence), (path, sentence)
            assert not NOT_HERE.search(sentence), (path, sentence)
            text = sentence.replace(SITE_NAME, "")
            if re.search(r"\bAI\b|artificial intelligence|Claude", text):
                assert HONEST.search(text), (path, sentence)


def test_no_text_is_repeated_on_a_page(site):
    _, pages = site
    for path, page in pages.items():
        for sentence, times in Counter(sentences_of(page)).items():
            if len(sentence) > 30 and sentence[-1] in ".!?":
                assert times <= 2, (path, times, sentence)


def test_rahu_and_ketu_are_never_house_lords():
    for ruled in range(1, 13):
        for house in range(1, 13):
            lords = {row[1].text for row in lord_table(ruled, house).rows}
            assert not lords & {"Rahu", "Ketu"}
    # Aries lagna: Libra is the 7th sign, so Venus is the 7th lord, and in
    # the 10th house it stands in Capricorn.
    row = lord_table(7, 10).rows[0]
    assert [cell.text for cell in row] == [
        "Aries (Mesha)", "Venus", "Capricorn (Makara)",
    ]
    assert row[2].slug == "venus-in-capricorn"


def test_each_lord_page_names_its_verse():
    assert "verse 1," in PAGES["1st-lord-in-1st-house"].source
    assert "verse 13," in PAGES["2nd-lord-in-1st-house"].source
    assert "verse 144," in PAGES["12th-lord-in-12th-house"].source


def test_the_rules_fit_the_place():
    rules = " ".join(PAGES["jupiter-in-1st-house"].rules)
    assert "directional strength (dig bala) in the 1st house, so it counts " \
        "as strong here" in rules
    assert "this is one of them" in " ".join(
        PAGES["saturn-in-6th-house"].rules
    )
    assert "debilitated in Aries" in PAGES["saturn-in-aries"].rules[0]
    assert "exalted in Karka (Cancer)" in PAGES["jupiter-in-cancer"].rules[0]
    assert "own sign" in PAGES["moon-in-cancer"].rules[0]
    assert "up to 15 degrees" in PAGES["mercury-in-virgo"].rules[0]
    assert "general tradition" in " ".join(PAGES["rahu-in-gemini"].rules)
    assert "Phaladeepika, chapter 8" in PAGES["sun-in-1st-house"].source
    assert "chapter 18, on the 7th house" in \
        PAGES["sun-in-7th-house"].source


def test_nakshatra_and_sign_facts():
    krittika = dict(PAGES["krittika-nakshatra"].facts)
    assert krittika["Place"] == "26°40′ Aries to 10°00′ Taurus"
    assert krittika["Lord"].startswith("The Sun, whose Vimshottari dasha "
                                       "lasts 6 years")
    revati = dict(PAGES["revati-nakshatra"].facts)
    assert revati["Place"] == "16°40′ Pisces to 30°00′ Pisces"
    padas = PAGES["ashwini-nakshatra"].parts[1].entries
    navamsas = [name.split("navamsa ")[1] for name, _ in padas]
    assert navamsas == list(SIGNS[:4])
    taurus = dict(PAGES["taurus-vrishabha-rashi"].facts)
    assert taurus["Exalted here"] == "The Moon"
    assert taurus["Nakshatras"] == (
        "Krittika (padas 2 to 4), Rohini (all four padas) and Mrigashira "
        "(padas 1 and 2)"
    )
    assert len(NAKSHATRAS) == 27


def test_unknown_learn_page_is_not_found(site):
    client, _ = site
    assert client.get("/learn/pluto-in-13th-house").status_code == 404


def test_the_footer_links_to_learn(site):
    client, _ = site
    footer = client.get("/").text.split("<footer")[1]
    assert '<a href="/learn">Learn astrology</a>' in footer


def next_part(page: str) -> str:
    """Takes a learning page. Gives the box with the free checks."""
    return re.search(
        r'<section class="learn-next".*?</section>', page, re.S
    ).group()


@pytest.mark.parametrize("slug, paths", [
    ("mars-in-7th-house", ["/mangal-dosha", "/when-will-i-marry"]),
    ("mars-in-8th-house", ["/mangal-dosha"]),
    ("mars-in-3rd-house", []),
    ("saturn-in-7th-house", ["/marriage-delay", "/when-will-i-marry"]),
    ("saturn-in-6th-house", ["/exam-timing"]),
    ("mercury-in-4th-house", ["/exam-timing"]),
    ("mars-in-5th-house", []),
    ("7th-lord-in-12th-house",
     ["/marriage-delay", "/when-will-i-marry", "/life-abroad"]),
    ("venus-in-7th-house", ["/when-will-i-marry", "/future-spouse"]),
    ("venus-in-2nd-house", ["/future-spouse", "/money-style"]),
    ("sun-in-12th-house", ["/life-abroad"]),
    ("11th-lord-in-9th-house", ["/money-style", "/life-abroad"]),
    ("7th-lord-in-10th-house", ["/when-will-i-marry", "/which-career"]),
    ("sun-in-10th-house", ["/government-job", "/which-career"]),
    ("6th-lord-in-10th-house",
     ["/government-job", "/when-will-i-get-a-job", "/which-career"]),
    ("10th-lord-in-4th-house", ["/when-will-i-get-a-job", "/which-career"]),
    ("5th-lord-in-7th-house",
     ["/love-or-arranged", "/when-will-i-marry", "/exam-timing"]),
    ("5th-lord-in-5th-house", ["/exam-timing"]),
    ("5th-lord-in-2nd-house",
     ["/will-my-parents-agree", "/exam-timing", "/money-style"]),
    ("5th-lord-in-9th-house",
     ["/will-my-parents-agree", "/exam-timing", "/life-abroad"]),
    ("venus-in-5th-house", ["/when-will-i-find-love", "/future-spouse"]),
    ("saturn-in-aries", ["/sade-sati"]),
    ("rahu-in-aries", ["/kaal-sarp"]),
    ("rahu-in-9th-house", ["/kaal-sarp", "/pitra-dosh", "/life-abroad"]),
    ("9th-lord-in-8th-house", ["/pitra-dosh", "/life-abroad"]),
    ("9th-lord-in-5th-house", ["/life-abroad"]),
    ("ketu-in-10th-house", ["/kaal-sarp", "/which-career"]),
    ("sun-in-aries", []),
    ("venus-mahadasha", ["/mahadasha"]),
    ("saturn-mahadasha", ["/mahadasha", "/sade-sati"]),
    ("rahu-mahadasha", ["/mahadasha", "/kaal-sarp"]),
    ("moon-in-cancer", ["/rashifal/2027/karka", "/rashi-match/karka-karka",
                         "/sade-sati/karka"]),
    ("cancer-karka-rashi", ["/rashifal/2027/karka",
                             "/rashi-match/karka-karka", "/sade-sati/karka"]),
    ("rohini-nakshatra", ["/star-match/rohini", "/star-match", "/nadi-dosha",
                           "/panchang"]),
    ("papasamyam", ["/papasamyam", "/sample-report/milan"]),
    ("dasa-sandhi", ["/papasamyam", "/sample-report/milan"]),
])
def test_a_page_leads_to_the_free_checks_that_fit(database, slug, paths):
    """The rashifal is the one of the year that most visitors look for."""
    now = datetime(2026, 12, 20, 6, 0, tzinfo=timezone.utc)
    client = create_app({
        "TESTING": True, "NOW": lambda: now, "ORDERS_DB": database,
    }).test_client()
    links = re.findall(
        r'href="([^"]+)"', next_part(client.get(f"/learn/{slug}").text)
    )
    assert links == [*paths, "/#birth", "/method"]
    for path in paths:
        assert client.get(path).status_code == 200, path


def test_the_way_to_the_kundli_comes_right_after_the_reading(site):
    """It stood below all the rules and links, where few people get."""
    _, pages = site
    for path in LEARN_PATHS[1 + len(GROUPS):]:
        page = pages[path]
        assert page.count('class="learn-next"') == 1, path
        assert (page.index('id="meaning"') < page.index('id="next-title"')
                < page.index("The rule behind it")), path


def test_the_two_checks_before_a_marriage_name_no_verse(site):
    """Papasamyam and Dasa Sandhi are customs: the pages say so, count as
    vama/south_checks.py counts, and promise nothing about a marriage."""
    from vama.reports.milan_south import PAPA_PARAGRAPHS, SANDHI_PARAGRAPH
    _, pages = site
    papa = unescape(pages["/learn/papasamyam"])
    sandhi = unescape(pages["/learn/dasa-sandhi"])
    for paragraph in PAPA_PARAGRAPHS:
        assert paragraph in papa
    assert SANDHI_PARAGRAPH in sandhi
    assert "know no old verse for the custom" in papa
    assert "We know no old verse for this rule" in sandhi
    for page in (papa, sandhi):
        assert "a custom as practised today in Kerala and Tamil Nadu" in page
        assert not re.search(r"verses? \d|chapter \d", page)
        assert "predicts nothing about anybody's life, and nothing about " \
            "how long a marriage lasts" in page
        assert "A marriage needs the free consent of both adults." in page
        assert 'href="/papasamyam"' in page
        assert 'href="/sample-report/milan"' in page
    group = unescape(pages["/learn/marriage-checks"])
    assert "old book behind it" not in group
    assert re.findall(r'href="(/learn/[a-z-]+)">(?:Papa|Dasa)', group) == [
        "/learn/papasamyam", "/learn/dasa-sandhi",
    ]
