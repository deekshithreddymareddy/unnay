"""The free kundli page: place search, form checks, chart drawing, pages."""

import itertools
import re
from datetime import datetime, timedelta, timezone
from html import escape, unescape

import pytest
from book_checks import random_charts

from vama.reports import EVERY_REPORT, REPORTS, find_report
from vama.yogas import YOGA_TYPES, find_yogas
from vama_web import create_app
from vama_web.birth_form import read_form
from vama_web.bundle import BUNDLE
from vama_web.catalogue import (
    FREE_TOOLS, QUESTIONS, SHELF, SHELF_AFTER_MEETING, SHELF_OTHERWISE,
    report_cards,
)
from vama_web.chart_layout import (
    BORDER_POINTS, FONT, NORTH, SIZE, SOUTH, arrange, border_signs,
)
from vama_web.kundli_view import NOT_ON_FREE_PAGE, chart_yogas_view
from vama_web.places import default_index
from vama_web.samples import sample_report_for

NOW = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
HYDERABAD = "1269843"
BIRTH = {
    "day": "1", "month": "6", "year": "1995", "hour": "2", "minute": "30",
    "ampm": "PM", "place": HYDERABAD,
}


@pytest.fixture(scope="module")
def places():
    return default_index()


@pytest.fixture
def client(database):
    return create_app({
        "TESTING": True, "NOW": lambda: NOW, "ORDERS_DB": database,
    }).test_client()


def open_kundli(client, birth=BIRTH):
    """Send the form and follow it to the private kundli page."""
    response = client.post("/kundli", data=birth)
    assert response.status_code == 303
    return client.get(response.location)


# --- Places ----------------------------------------------------------------

@pytest.mark.parametrize("text, expected", [
    ("hyderabad", "Hyderabad, Telangana, India"),
    ("Bangalore", "Bengaluru, Karnataka, India"),
    ("bombay", "Mumbai, Maharashtra, India"),
    ("Allahabad", "Prayagraj, Uttar Pradesh, India"),
    ("  NASHIK ", "Nashik, Maharashtra, India"),
    ("London, England", "London, England, United Kingdom"),
    ("akole", "Akole, Maharashtra, India"),
    ("Akkalkot", "Akkalkot, Maharashtra, India"),
])
def test_place_search_finds_the_obvious_place(places, text, expected):
    assert places.search(text)[0].label == expected


@pytest.mark.parametrize("text", ["", " ", "a", "zzzzqq", "<script>", "%%%"])
def test_place_search_without_a_match(places, text):
    assert places.search(text) == []


def test_nearest_place(places):
    town, distance = places.nearest_by_zone(19.51, 73.86)[0]
    assert town.name == "Akole"
    assert distance == pytest.approx(1.15, abs=0.1)
    # Across the date line, where the longitudes look far apart.
    assert places.nearest_by_zone(-18.0, -179.9)[0][0].region.endswith("Fiji")


def test_place_list_has_no_border_or_double_entries(places):
    assert places.search("Durbuk")[0].tz == "Asia/Kolkata"
    for text in ("Port Blair", "Jaisalmer", "Bhuj", "Gopavaram"):
        labels = [place.label for place in places.search(text)]
        assert len(labels) == len(set(labels)), text


def test_indian_places_use_indian_time(places):
    assert {
        p.tz for name in ("delhi", "chennai", "kolkata", "guwahati")
        for p in places.search(name)[:1]
    } == {"Asia/Kolkata"}


# --- Form ------------------------------------------------------------------

def test_good_details_give_a_chart(places):
    form = read_form(BIRTH, places, NOW)
    assert form.errors == {}
    assert form.local_time == datetime(1995, 6, 1, 14, 30)
    assert form.born_text == "1 June 1995, 2:30 PM"
    assert form.chart.rashi == "Mithuna"


@pytest.mark.parametrize("hour, ampm, expected", [
    ("12", "AM", 0), ("1", "AM", 1), ("12", "PM", 12), ("11", "PM", 23),
])
def test_twelve_hour_clock(places, hour, ampm, expected):
    form = read_form(BIRTH | {"hour": hour, "ampm": ampm}, places, NOW)
    assert form.local_time.hour == expected


@pytest.mark.parametrize("change, field", [
    ({"day": "31", "month": "2"}, "date"),
    ({"day": "0"}, "date"),
    ({"day": "x"}, "date"),
    ({"day": "²"}, "date"),
    ({"month": ""}, "date"),
    ({"year": "95"}, "date"),
    ({"year": "1899"}, "date"),
    ({"day": "8", "month": "12", "year": "2026"}, "date"),
    ({"hour": "13"}, "time"),
    ({"hour": "0"}, "time"),
    ({"minute": "60"}, "time"),
    ({"ampm": ""}, "time"),
    ({"place": ""}, "place"),
    ({"place": "nonsense"}, "place"),
    ({"place": "", "place_text": "zzzzqq"}, "place"),
])
def test_bad_details_are_explained(places, change, field):
    form = read_form(BIRTH | change, places, NOW)
    assert list(form.errors) == [field]
    assert form.chart is None


def test_unclear_place_offers_choices_and_accepts_one(places):
    unclear = BIRTH | {"place": "", "place_text": "Rampur"}
    form = read_form(unclear, places, NOW)
    assert "place" in form.errors
    assert len(form.choices) > 1

    chosen = form.choices[2]
    form = read_form(unclear | {"place_choice": chosen.id}, places, NOW)
    assert form.errors == {}
    assert form.place == chosen


@pytest.mark.parametrize("text", [
    "Mumbai", "pune", "Nashik", "Akole", "Akkalkot", "Bombay",
    "Port Blair", "Jaisalmer",
])
def test_a_plain_town_name_is_enough(places, text):
    form = read_form(BIRTH | {"place": "", "place_text": text}, places, NOW)
    assert form.errors == {}
    assert form.place == places.search(text)[0]


@pytest.mark.parametrize("text, offered", [
    ("Calcutta", "Kolkata, West Bengal, India"),
    ("Berhampur", "Brahmapur, Odisha, India"),
    ("Baroda", "Vadodara, Gujarat, India"),
])
def test_a_name_shared_by_two_towns_is_never_guessed(places, text, offered):
    form = read_form(BIRTH | {"place": "", "place_text": text}, places, NOW)
    assert list(form.errors) == ["place"]
    assert offered in [place.label for place in form.choices]


def test_an_indian_search_never_silently_gives_a_town_abroad(places):
    form = read_form(BIRTH | {"place": "", "place_text": "Goa"}, places, NOW)
    assert form.place is None


# --- Latitude and longitude ------------------------------------------------

VILLAGE = BIRTH | {"place": "", "latitude": "19.51", "longitude": "73.86"}


def test_typed_coordinates_give_a_chart(places):
    form = read_form(VILLAGE, places, NOW)
    assert form.errors == {}
    assert (form.chart.latitude, form.chart.longitude) == (19.51, 73.86)
    assert form.place.label == "19.5100° N, 73.8600° E"
    assert form.place.tz == "Asia/Kolkata"
    assert form.nearest_town == "Akole, Maharashtra, India"


@pytest.mark.parametrize("town", [
    {"place_text": "Nashik, Maharashtra, India"},
    {"place_text": "My village"},
    {"place": HYDERABAD},
    {"place_choice": HYDERABAD},
])
@pytest.mark.parametrize("numbers", [
    {"latitude": "40.71", "longitude": "-74.01"},  # New York
    {"latitude": "40.71", "longitude": ""},
])
def test_a_town_and_coordinates_together_are_refused(places, town, numbers):
    form = read_form(VILLAGE | numbers | town, places, NOW)
    assert list(form.errors) == ["place"]
    assert "not both" in form.errors["place"]
    assert form.place is None and form.chart is None


def test_a_hidden_town_can_be_left_behind_without_javascript(places):
    values = read_form(VILLAGE | {"place": HYDERABAD}, places, NOW).values
    assert read_form(values, places, NOW).errors == {}


def test_coordinates_south_and_west(places):
    form = read_form(
        VILLAGE | {"latitude": "-22.9", "longitude": "-43.2"}, places, NOW
    )
    assert form.place.label == "22.9000° S, 43.2000° W"
    assert form.place.tz == "America/Sao_Paulo"


def test_time_zone_is_asked_for_near_a_border(places):
    # Attari in Punjab, India. The nearest listed town is in Pakistan.
    attari = VILLAGE | {"latitude": "31.60", "longitude": "74.60"}
    form = read_form(attari, places, NOW)
    assert list(form.errors) == ["coordinates"]
    zones = {town.tz: town for town in form.clock_choices}
    assert set(zones) == {"Asia/Kolkata", "Asia/Karachi"}

    town = zones["Asia/Kolkata"]
    form = read_form(attari | {"clock_town": town.id}, places, NOW)
    assert form.errors == {}
    assert form.place.tz == "Asia/Kolkata"
    assert form.nearest_town == town.label

    # A town that was not offered does not count.
    form = read_form(attari | {"clock_town": HYDERABAD}, places, NOW)
    assert list(form.errors) == ["coordinates"]


@pytest.mark.parametrize("latitude, longitude, message", [
    ("19.51", "", "Enter both"),
    ("", "73.86", "Enter both"),
    ("north", "73.86", "Enter both"),
    ("nan", "73.86", "Enter both"),
    ("1e1", "73.86", "Enter both"),
    ("95", "73.86", "Latitude must be from -90 to 90."),
    ("-90.1", "73.86", "Latitude must be from -90 to 90."),
    ("1951", "73.86", "Latitude must be from -90 to 90."),
    ("19.51", "181", "Longitude must be from -180 to 180."),
    ("19.51", "-180.5", "Longitude must be from -180 to 180."),
    ("95", "200", "-90 to 90. Longitude must be from -180 to 180."),
    ("73.86", "19.51", "swapped"),
    ("-40", "-120", "no town in our list"),
])
def test_bad_coordinates_are_explained(places, latitude, longitude, message):
    form = read_form(
        VILLAGE | {"latitude": latitude, "longitude": longitude}, places, NOW
    )
    assert list(form.errors) == ["coordinates"]
    assert message in form.errors["coordinates"]


def test_changed_place_text_wins_over_the_earlier_pick(places):
    form = read_form(
        BIRTH | {"place_text": "Nashik, Maharashtra, India"}, places, NOW
    )
    assert form.place.name == "Nashik"


@pytest.mark.parametrize("change", [
    {"place_text": "varanasi"},
    {"place_text": "Varanasi, Uttar Pradesh, India", "place": "1253405"},
])
def test_changed_place_text_wins_over_a_ticked_choice(places, change):
    rampur = places.search("Rampur")[2]
    form = read_form(
        BIRTH | {"place": "", "place_choice": rampur.id} | change, places, NOW
    )
    assert form.errors == {}
    assert form.place.label == "Varanasi, Uttar Pradesh, India"


@pytest.mark.parametrize("day, month, hour, message", [
    ("14", "3", "2", "skipped that day"), ("7", "11", "1", "happened twice"),
])
def test_clock_change_is_explained(places, day, month, hour, message):
    new_york = places.search("New York City")[0]
    form = read_form(BIRTH | {
        "day": day, "month": month, "year": "2021", "hour": hour,
        "ampm": "AM", "place": new_york.id,
    }, places, NOW)
    assert message in form.errors["time"]


def test_future_is_judged_by_the_moment_of_birth(places):
    # 1:30 AM on 9 December in India, still 8 December in UTC.
    now = datetime(2026, 12, 8, 20, tzinfo=timezone.utc)
    birth = BIRTH | {
        "day": "9", "month": "12", "year": "2026", "hour": "12", "ampm": "AM",
    }
    assert read_form(birth, places, now).errors == {}
    later = read_form(birth, places, now - timedelta(hours=2))
    assert "in the future" in later.errors["date"]


@pytest.mark.parametrize("city", ["Amritsar", "Lahore", "Dhaka"])
def test_war_time_note_covers_british_india(places, city):
    form = read_form(BIRTH | {
        "day": "10", "month": "1", "year": "1944",
        "place": places.search(city)[0].id,
    }, places, NOW)
    assert any("war time" in w for w in form.chart.warnings)
    assert any("local time" in w for w in form.chart.warnings)


def test_polar_places_are_refused(places):
    tromso = places.search("Murmansk")[0]
    form = read_form(BIRTH | {"place": tromso.id}, places, NOW)
    assert "pole" in form.errors["place"]


# --- Drawing ---------------------------------------------------------------

def _inside(polygon, x, y):
    """True if the point is in the convex polygon, whichever way it winds."""
    sides = [
        (x2 - x1) * (y - y1) - (y2 - y1) * (x - x1)
        for (x1, y1), (x2, y2) in zip(polygon, polygon[1:] + polygon[:1])
    ]
    return all(s >= -1e-6 for s in sides) or all(s <= 1e-6 for s in sides)


@pytest.mark.parametrize("regions", [NORTH, SOUTH], ids=["north", "south"])
@pytest.mark.parametrize("count", range(1, 10))
def test_planets_stay_in_their_house_without_overlapping(regions, count):
    for region in regions.values():
        cells = arrange(region, count)
        assert len(cells) == count
        boxes = [
            (c.x - c.width / 2, c.y, c.x + c.width / 2, c.y + c.height)
            for c in cells
        ]
        for left, top, right, bottom in boxes:
            for corner in itertools.product((left, right), (top, bottom)):
                assert _inside(region.polygon, *corner)
                assert all(0 <= value <= SIZE for value in corner)
        for a, b in itertools.combinations(boxes, 2):
            assert (
                a[2] <= b[0] + 0.02 or b[2] <= a[0] + 0.02
                or a[3] <= b[1] + 0.02 or b[3] <= a[1] + 0.02
            )


def test_chart_text_is_12_pixels_on_a_small_phone():
    # The drawing is 404 units wide and 299 pixels on a 360 pixel phone.
    assert FONT * 299 / 404 >= 12
    for region in (*NORTH.values(), *SOUTH.values()):
        for count in range(1, 7):
            assert arrange(region, count)[0].font == FONT


def test_a_name_does_not_touch_the_picture_below_it():
    """Four planets in a side house once looked like one pile: the ring of
    Saturn cut into the name of Jupiter above it."""
    for region in (*NORTH.values(), *SOUTH.values()):
        for count in range(2, 7):
            tops = sorted({cell.y for cell in arrange(region, count)})
            height = arrange(region, count)[0].height
            for above, below in itertools.pairwise(tops):
                assert below - (above + height) >= 2.9


def test_border_shows_each_sign_beside_its_own_house():
    scorpio = 7
    signs = border_signs(scorpio)
    assert [point["sign"] for point in signs] == [
        7, 8, 9, 10, 11, 0, 1, 2, 3, 4, 5, 6,
    ]
    for house, (x, y) in enumerate(BORDER_POINTS, start=1):
        # The nearest point on the edge of the chart belongs to that house.
        edge = (min(max(x, 0), SIZE), min(max(y, 0), SIZE))
        assert _inside(NORTH[house].polygon, *edge), house


# --- Pages -----------------------------------------------------------------

def test_home_page(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Show my kundli" in response.text


def test_kundli_page_shows_the_chart(client):
    response = open_kundli(client)
    page = response.text
    assert response.status_code == 200
    for text in (
        "1 June 1995, 2:30 PM", "Hyderabad, Telangana, India", "Mithuna",
        "Ardra", "Kanya", "Mahadasha now",
        'href="/learn/saturn-mahadasha">What a Saturn mahadasha tends',
    ):
        assert text in page
    for style in ("north", "south"):
        drawing = re.search(
            rf'<svg class="{style}".*?</svg>', page, re.DOTALL
        ).group()
        assert len(re.findall('href="#p-', drawing)) == 9


def test_the_free_page_names_the_yogas_without_meanings(client):
    page = unescape(open_kundli(client).text)
    part = page.split('id="chart-yogas"', 1)[1].split("</section>", 1)[0]
    title = find_report("yogas").title
    assert "Yogas in your chart" in part
    words = re.sub(r"<[^>]+>", "", part)
    assert f"Meanings and dates are in the {title}." in words
    match = re.search(r"Your chart has (\d+) of the yogas we check for", part)
    names = re.findall(r'<li class="tag">(.*?)</li>', part)
    assert match and names
    total = 0
    for name in names:
        times = re.search(r"\((\d+) times\)$", name)
        total += int(times.group(1)) if times else 1
    assert total == int(match.group(1))
    # The meanings stay in the paid report.
    for kind in YOGA_TYPES.values():
        if kind.get("about"):
            assert kind["about"][:40] not in part
    assert "the yoga of the birth day, not a chart yoga" in page


def test_the_free_yoga_list_leaves_out_yogakaraka_and_kemadruma():
    """A Yogakaraka is one planet, and Kemadruma is explained with care in
    the report only. The count leaves both out, as the report does."""
    left_out = {"yogakaraka": 0, "kemadruma": 0}
    for chart in random_charts(40, seed=4):
        view = chart_yogas_view(chart)
        shown = [item["name"] for item in view["names"]]
        assert "Kemadruma" not in shown
        assert "Yogakaraka planet" not in shown
        found = find_yogas(chart)
        for yoga in found:
            if yoga["id"] in left_out:
                left_out[yoga["id"]] += 1
        kept = [y for y in found if y["id"] not in NOT_ON_FREE_PAGE]
        assert view["count"] == len(kept)
        assert view["count"] == sum(item["count"] for item in view["names"])
        assert len(shown) == len(set(shown))
        assert view["report"].id == "yogas"
    # Both were in some of these charts, so the filter was really used.
    assert min(left_out.values()) > 0, left_out


def test_dasha_periods_have_exact_dates(client):
    page = open_kundli(client, {
        "day": "6", "month": "9", "year": "1989", "hour": "8",
        "minute": "40", "ampm": "AM", "place_text": "Mysuru",
    }).text
    assert "<span>28 Apr 2019 to 27 Apr 2036</span>" in page
    assert "until 27 Apr 2036" in page
    part = page.split('id="dasha"')[1].split('id="sade-sati"')[0]
    ranges = re.findall(r"<span>([^<]+) to ([^<]+)</span>", part)
    assert len(ranges) > 80
    for text in itertools.chain(*ranges):
        assert re.fullmatch(r"[1-9]\d? [A-Z][a-z]{2} \d{4}", text)


def test_birth_details_never_appear_in_the_address(client):
    assert 'method="post"' in client.get("/").text
    first = client.post("/kundli", data=BIRTH).location
    assert re.fullmatch(r"/kundli/[\w-]{32}", first)
    assert 'content="noindex"' in client.get(first).text
    assert client.get("/kundli/x").status_code == 404
    # An old link with the details in it only leads to the empty form.
    old = client.get("/kundli", query_string=BIRTH)
    assert (old.status_code, old.location) == (302, "/")


def test_kundli_from_coordinates(client):
    page = open_kundli(client, VILLAGE).text
    assert "19.5100° N, 73.8600° E" in page
    assert "a nearby town, Akole, Maharashtra, India" in page


def test_unknown_town_opens_the_coordinates(client):
    unknown = BIRTH | {"place": "", "place_text": "zzzzqq"}
    page = client.post("/kundli", data=unknown).text
    assert "could not find that place" in page
    assert re.search(r'<details class="coordinates" open>', page)
    assert not re.search(
        r'<details class="coordinates" open>', client.get("/").text
    )


def test_only_drawn_graphics_are_used(client):
    page = open_kundli(client).text
    assert "<img" not in page
    for used in set(re.findall('href="#(p-[A-Za-z]+)"', page)):
        assert f'<symbol id="{used}"' in page


def test_form_errors_keep_what_was_typed(client):
    response = client.post("/kundli", data=BIRTH | {
        "month": "2", "day": "30", "place": "", "place_text": '"><b>x',
    })
    assert response.status_code == 400
    assert "That date does not exist" in response.text
    assert 'value="1995"' in response.text
    assert "<b>x" not in response.text


def test_place_suggestions(client):
    found = client.post("/places", data={"q": "hyder"}).json
    assert {"id": HYDERABAD, "label": "Hyderabad, Telangana, India"} in found
    assert len(found) <= 8


def test_private_pages_are_not_cached_or_leaked(client):
    headers = open_kundli(client).headers
    assert headers["Cache-Control"] == "private, no-store"
    assert headers["Referrer-Policy"] == "no-referrer"
    assert "default-src 'none'" in headers["Content-Security-Policy"]


def test_back_button_can_show_a_form_with_errors(client):
    response = client.post("/kundli", data=BIRTH | {"year": "98"})
    assert response.headers["Cache-Control"] == "private, no-cache"


def test_wrong_method_and_server_fault_have_a_full_page(database, monkeypatch):
    app = create_app({"ORDERS_DB": database})
    response = app.test_client().get("/places")
    assert response.status_code == 405
    assert '<a href="/privacy">' in response.text

    def broken(*_):
        raise OSError("disk")

    monkeypatch.setattr("vama_web.saved_charts.ChartStore.get", broken)
    response = app.test_client().get("/kundli/x")
    assert response.status_code == 500
    assert "Something went wrong" in response.text
    assert '<a href="/privacy">' in response.text


def test_unknown_page(client):
    response = client.get("/nothing-here")
    assert response.status_code == 404
    assert "Page not found" in response.text


# --- Charts, sections and cards --------------------------------------------

def test_both_charts_in_both_styles(client):
    page = open_kundli(client).text
    for classes in ("north", "south", "north d9", "south d9"):
        drawing = re.search(
            rf'<svg class="{classes}".*?</svg>', page, re.DOTALL
        ).group()
        assert len(re.findall('href="#p-', drawing)) == 9, classes
    assert "D9 lagna:" in page


def test_section_links_and_graphics_ids_exist(client):
    for page in (client.get("/").text, open_kundli(client).text):
        ids = set(re.findall(r'\bid="([^"]+)"', page))
        for target in re.findall(r'href="#([^"]+)"', page):
            assert target in ids, target
        # The content security policy would block these.
        assert ' style="' not in page


def test_home_page_cards(client):
    page = client.get("/").text
    assert "Coming soon" not in page
    assert page.count(">See sample</a>") == len(EVERY_REPORT)
    # Each card shows the report's own price, its cover, its question and the
    # answer that stands at the top of its sample.
    cards = re.split(r'<(?:li|div) class="card paid book ', page)[1:]
    # What people buy most comes first, and the Year Ahead has the fifth place.
    assert len(cards) == len(REPORTS) == len(EVERY_REPORT) == 13
    assert [kind.id for kind in REPORTS[:5]] == [
        "career", "spouse", "milan", "wealth", "year",
    ]
    # The text above the cards promises an answer with reasons, not a number of
    # pages. The cards do not repeat it thirteen times.
    shop_part = page.split('id="reports"')[1].split("How it works")[0]
    assert "a clear answer" in shop_part and "shows the reasons" in shop_part
    assert "samples for a made-up person" in shop_part
    assert "Reasons shown" not in shop_part
    assert not re.search(r"\d+ (pages|graphics|words)", shop_part)
    for kind, card in zip(REPORTS, cards):
        assert f'<h3 class="hook">{escape(kind.title)}</h3>' in card
        assert f"<strong>₹{kind.price // 100}<small" in card
        assert f'href="#cover-{kind.id}"' in card
        assert f'id="cover-{kind.id}"' in page
        assert QUESTIONS[kind.id] in card
        assert "In the sample" in card
        sample = sample_report_for(kind, NOW)
        if kind.id == "year":
            for point in sample.key_points[:3]:
                assert f"<li>{escape(point)}</li>" in card
        else:
            assert f"<strong>{escape(sample.highlight['big'])}</strong>" in card
        if kind.method_label:
            assert f"<li>{escape(kind.method_label)}</li>" in card
    # The bundle: its price, and the saving as the plain sum of the single
    # prices.
    assert BUNDLE.one_by_one == sum(kind.price for kind in REPORTS) == 128700
    assert BUNDLE.saving == 28800
    assert "<strong>₹999</strong><span>for all 13 <small" in page
    assert "<strong>₹288 less</strong> than the 13 bought one by one" in page
    assert "The 13 alone add up to ₹1,287." in page
    assert BUNDLE.for_each == 7700
    assert "Together it is about ₹77 for each." in page
    # The offer shows every report that is in it, and no other.
    offer = page.split('class="bundle-books"')[1].split("</ul>")[0]
    assert re.findall(r'href="#cover-(\w+)"', offer) == [
        item["report"].id for item in report_cards(REPORTS)
    ]
    assert " × ₹" not in page
    assert "The complete set" not in page
    # Nothing is on sale here, so no card leads to a purchase.
    assert "Get this report" not in page
    assert "Reports cannot be bought at the moment" in page
    for tool in FREE_TOOLS:
        assert f"<h3>{escape(tool['title'])}</h3>" in page
    assert "How we calculate" in page


def test_paid_reports_stand_right_after_the_birth_form(shop_client):
    """deekshith, 1 January 2027: "keep paid reports visible". They began five
    screens down on a phone."""
    page = shop_client.get("/").text
    form_end = page.index("</form>", page.index('id="birth"'))
    shelf = page[page.index('id="paid"'):].split("</section>")[0]
    assert form_end < page.index('id="paid"') < page.index("ask-first-title")
    assert "Paid reports, ₹99 each" in shelf
    for report_id in SHELF:
        assert f'href="#cover-{report_id}"' in shelf
        assert f'href="/?report={report_id}#birth"' in shelf
        page_of_sample = report_id.replace("spouse", "")
        assert f'href="/sample-report/{page_of_sample}'.rstrip("/") in shelf
    assert shelf.count(">Get for ₹99</a>") == len(SHELF) == 4
    assert "All 13 for ₹999" in shelf and 'href="#reports"' in shelf


@pytest.mark.parametrize("year, ids", [
    ("1995", SHELF_AFTER_MEETING), ("1960", SHELF_OTHERWISE),
])
def test_paid_reports_stand_near_the_top_of_a_kundli(shop_client, year, ids):
    page = open_kundli(shop_client, {**BIRTH, "year": year}).text
    shelf = page[page.index('id="paid"'):].split("</section>")[0]
    assert re.findall(r'name="report" value="(\w+)"', shelf) == list(ids)
    assert page.index('id="paid"') < page.index('id="brief"')
    assert shelf.count(">Get for ₹99</button>") == 4


def test_no_paid_reports_for_children_or_without_a_shop(shop_client, client):
    assert 'id="paid"' not in open_kundli(shop_client, {**BIRTH, "year": "2015"}).text
    assert 'id="paid"' not in open_kundli(client).text
    assert 'id="paid"' not in client.get("/").text


def test_questions_fit_beside_the_covers():
    assert set(QUESTIONS) == {kind.id for kind in EVERY_REPORT}
    for kind in REPORTS:
        question = QUESTIONS[kind.id]
        if kind.id == "year":  # its card is as wide as the page
            continue
        assert question.endswith("?") and len(question) <= 31, question


def test_a_card_shows_the_own_chart_before_the_sample(shop_client):
    page = open_kundli(shop_client).text
    cards = re.split(r'<(?:li|div) class="card paid book ', page)[1:]
    assert len(cards) == len(EVERY_REPORT)
    own = 0
    for card in cards:
        # One of the two, never both.
        assert ('class="found"' in card) != ("In the sample" in card)
        own += 'class="found"' in card
    assert own >= 9


@pytest.fixture
def shop_client(database):
    """Gives a test browser for the site with the test payment switched on."""
    return create_app({
        "TESTING": True, "NOW": lambda: NOW, "ORDERS_DB": database,
        "PAYMENT_MODE": "test",
    }).test_client()


@pytest.mark.parametrize("kind", REPORTS, ids=lambda report: report.id)
def test_home_card_leads_to_the_form_and_then_to_the_report(shop_client, kind):
    link = f"/?report={kind.id}#birth"
    assert f'href="{link}"' in shop_client.get("/").text
    page = shop_client.get(f"/?report={kind.id}").text
    assert "<strong>Make your free kundli first" in page
    assert f'<input type="hidden" name="report" value="{kind.id}">' in page

    sent = shop_client.post("/kundli", data=BIRTH | {"report": kind.id})
    assert sent.location.endswith(f"#report-{kind.id}")
    kundli = shop_client.get(sent.location.split("#")[0]).text
    assert f'id="report-{kind.id}"' in kundli
    # The wish survives a mistake in the form.
    wrong = shop_client.post(
        "/kundli", data=BIRTH | {"report": kind.id, "year": "1700"}
    )
    assert f'name="report" value="{kind.id}"' in wrong.text


def test_unknown_wanted_report_is_ignored(shop_client):
    page = shop_client.get("/?report=%22%3E%3Cscript%3E").text
    assert "<strong>Make your free kundli first" not in page
    assert "<script>" not in page
    sent = shop_client.post("/kundli", data=BIRTH | {"report": "luck"})
    assert "#" not in sent.location


# --- Free questions --------------------------------------------------------

def questions_part(page):
    """Takes the kundli page. Gives only the free checks of the chart."""
    return page.split('id="questions"')[1].split('id="tables"')[0]


def test_free_questions_come_after_dasha_and_before_reports(database):
    client = create_app({
        "TESTING": True, "NOW": lambda: NOW, "ORDERS_DB": database,
        "PAYMENT_MODE": "test",
    }).test_client()
    page = open_kundli(client).text
    dasha = page.index('id="dasha"')
    questions = page.index('id="questions"')
    reports = page.index('id="reports"')
    assert dasha < questions < reports

    part = questions_part(page)
    assert part.count("Why we say this") == 4
    # Once above all answers, right before the first one, then in the others.
    assert part.count("tendency, not a prediction") == 3
    assert "Coming soon" not in part
    links = re.findall(r'href="#(report-\w+)"', part)
    assert len(links) == 3
    for link in links:
        assert f'id="{link}"' in page


def test_free_questions_when_nothing_is_on_sale(client):
    part = questions_part(open_kundli(client).text)
    assert "Not on sale at the moment" in part
    assert "#report" not in part


def test_free_questions_for_a_child_do_not_sell(client):
    part = questions_part(open_kundli(client, BIRTH | {"year": "2015"}).text)
    assert "under 18" in part
    assert 'class="deeper"' not in part


def test_each_free_answer_leads_to_the_report_that_covers_it(shop_client):
    """The Marriage Timing Report says itself that it does not check Manglik,
    so the Manglik answer must not lead to it."""
    part = questions_part(open_kundli(shop_client).text)
    links = re.findall(r'href="#report-(\w+)"', part)
    assert links == ["career", "yogas", "milan"]


def test_free_questions_when_no_dasha_is_running(database):
    later = datetime(2130, 1, 1, tzinfo=timezone.utc)
    client = create_app({
        "TESTING": True, "NOW": lambda: later, "ORDERS_DB": database,
    }).test_client()
    page = open_kundli(client)
    assert page.status_code == 200
    assert "no period is running" in questions_part(page.text)
