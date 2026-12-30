"""The posts for Instagram and WhatsApp (vama_web/posts.py) and their pictures
(vama_web/exports/post_image.py)."""

from datetime import date, datetime, timezone
from html import unescape
from io import BytesIO

import pytest
from PIL import Image

from vama.reports import find_report
from vama_web import create_app
from vama_web.exports.look import BODY, BOLD, TITLE
from vama_web.exports.post_image import (
    BOTTOM, SIZES, TOP, WIDE, fold, layout, post_image,
)
from vama_web.exports.share_file import Sheet
from vama_web.fast_pages import rows_of
from vama_web.places import default_index
from vama_web.posts import (
    AUTOPAY_DAY, DAILY_FILE, DAYS_BEFORE, NOTES_FILE, REST, SAMPLE_BY_MONTH,
    SAMPLE_DAY, SITE_MISSING, TOOL_POSTS, link_of, main, make_month,
    month_edges, read_arguments, tool_posts, write_daily, write_posts,
)
from vama_web.star_tools import city_places
from vama_web.tool_list import GROUPS, MARRIAGE, WORK

NOW = datetime(2026, 12, 24, 8, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    """Gives the site on 24 December 2026."""
    return create_app({
        "TESTING": True, "NOW": lambda: NOW, "PAYMENT_MODE": "test",
        "ORDERS_DB": tmp_path_factory.mktemp("posts") / "orders.db",
    })


@pytest.fixture(scope="module")
def year(app):
    """Gives the posts of each month of 2027 in Delhi."""
    return {month: make_month(app, f"2027-{month:02d}", "delhi")
            for month in range(1, 13)}


def test_every_month_has_enough_posts_on_its_own_days(year):
    for month, posts in year.items():
        assert 12 <= len(posts) <= 28, month
        assert all((post.day.year, post.day.month) == (2027, month)
                   for post in posts)
        names = [(post.day, post.name) for post in posts]
        assert names == sorted(set(names))


def test_every_month_has_two_posts_about_matching(year):
    """Six rashis, the other six in the next month, and one birth star. The
    numbers are those of the pages that the posts lead to."""
    seen, stars = set(), set()
    for month, posts in year.items():
        rashi = next(post for post in posts if post.name == "rashi-match")
        assert rashi.path == "/rashi-match"
        assert len(rashi.rows) == 6
        for name, others in rashi.rows:
            assert name not in others  # another rashi than one's own
            seen.add((month % 2, name))
        star = next(post for post in posts if post.path.startswith(
            "/star-match/"
        ))
        assert star.name == star.path[1:].replace("/", "-")
        stars.add(star.name)
        points = [float(text.removeprefix("up to ")) for _, text in star.rows]
        assert points == sorted(points, reverse=True)
        assert len(points) == 5
    assert len(seen) == len(stars) == 12


def test_the_new_year_has_a_post_on_the_year_of_one_person(app, year):
    """January shows its own year and December the next one."""
    for month, posts in year.items():
        found = [post for post in posts if post.name == "my-year"]
        assert len(found) == (month in (1, 12)), month
        for post in found:
            shown = 2027 if month == 1 else 2028
            assert post.title == f"Your {shown} by date of birth"
            assert post.path == "/horoscope-by-date-of-birth"


def test_the_week_before_valentines_day_has_three_posts_about_love(year):
    for month, posts in year.items():
        found = [post for post in posts if post.label == "Valentine's week"]
        assert len(found) == (3 if month == 2 else 0), month
        if month == 2:
            assert [post.day.day for post in found] == [8, 10, 13]
            assert [post.path for post in found] == [
                "/when-will-i-find-love", "/will-my-parents-agree",
                "/love-compatibility",
            ]
        # No tool has two posts in a month.
        tools = [post.path for post in posts if post.label == "Free tool"]
        others = {post.path for post in posts if post.label != "Free tool"}
        assert len(set(tools)) == len(tools) and not others & set(tools)


def test_a_post_about_a_day_comes_two_days_before_it(year):
    place = city_places(default_index())["delhi"]
    for row in rows_of("ekadashi", place, date(2027, 1, 3), date(2028, 1, 3)):
        found = [post for posts in year.values() for post in posts
                 if post.title == row["name"] and row["date"] in post.caption]
        assert len(found) == 1, row["name"]
        assert (row["day"] - found[0].day).days == 2


def test_every_link_leads_to_a_page(app, year):
    client = app.test_client()
    paths = {post.path for posts in year.values() for post in posts}
    for path in sorted(paths):
        answer = client.get(path, follow_redirects=True)
        assert answer.status_code == 200, path


def test_no_picture_has_words_over_its_edge(year):
    sheet = Sheet()
    for posts in year.values():
        for post in posts:
            for sizes in SIZES:
                lines = layout(sheet, post.title, post.rows, sizes)
                if sum(line[4] for line in lines) <= BOTTOM - TOP:
                    break
            else:
                raise AssertionError(f"{post.name} does not fit")
            for words, font, size, _colour, _above in lines:
                assert sheet.width(words, font, size) <= WIDE, words
            assert {line[1] for line in lines} <= {TITLE, BOLD, BODY}


def test_no_word_stands_alone_at_the_end():
    sheet = Sheet()
    words = "You need: one person's birth date, time and place."
    lines = fold(sheet, words, BODY, 44)
    assert " ".join(lines) == words
    assert len(lines) == 2 and len(lines[1].split()) > 1


def test_the_words_promise_nothing(year):
    text = " ".join(post.caption for posts in year.values()
                    for post in posts).lower()
    for bad in ("guarantee", "100%", "accurate", "danger", "none", "  "):
        assert bad not in text, bad
    assert "rashi" in text and "ekadashi" in text and "wedding dates" in text


def test_the_link_carries_the_referral_code(year):
    plain = next(post for post in year[2] if "?" not in post.path)
    asked = next(post for post in year[2] if "?" in post.path)
    site = "https://unnay.example"
    assert link_of(plain, site, "INSTA") == f"{site}{plain.path}?ref=INSTA"
    assert link_of(asked, site, "INSTA") == f"{site}{asked.path}&ref=INSTA"
    assert link_of(plain, "", "") == SITE_MISSING + plain.path


def test_the_files(year, tmp_path):
    posts = year[2][:3]
    write_posts(posts, tmp_path, "https://unnay.example", "")
    pictures = sorted(tmp_path.glob("*.png"))
    assert len(pictures) == 3
    text = (tmp_path / "captions.txt").read_text(encoding="utf-8")
    notes = (tmp_path / NOTES_FILE).read_text(encoding="utf-8")
    assert f"comes out {('one', 'two', 'three')[DAYS_BEFORE - 1]} days" in (
        " ".join(notes.split())
    )
    assert "Created using AI" in notes and "Created using AI" not in text
    for picture, post in zip(pictures, posts):
        assert picture.name in text and post.caption in text
        assert Image.open(picture).size == (1080, 1080)


def test_pictures_of_an_earlier_run_are_named(year, tmp_path):
    assert write_posts(year[2][:2], tmp_path, "", "") == []
    first = sorted(picture.name for picture in tmp_path.glob("*.png"))[0]
    assert write_posts(year[2][1:3], tmp_path, "", "") == [first]
    assert (tmp_path / first).exists()


def test_a_festival_has_one_post(year):
    """Holi is also the full Moon of Phalguna, and one picture is enough."""
    names = [post.name for posts in year.values() for post in posts]
    for name in ("holi", "guru-purnima", "raksha-bandhan", "diwali",
                 "karwa-chauth", "buddha-purnima", "hanuman-jayanti"):
        assert name in names
        assert [other for other in names if other.endswith(f"-{name}")] == []
    assert "magha-amavasya-mauni-amavasya-shani-amavasya" in names


def test_four_times_a_year_a_post_about_autopay(year):
    found = {}
    for month, posts in year.items():
        for post in posts:
            if post.name == "autopay-check":
                found[month] = post
    assert sorted(found) == [3, 6, 9, 12]
    assert all(post.day.day == AUTOPAY_DAY for post in found.values())
    assert found[3].path.startswith("/sample")


def test_every_month_has_a_post_on_a_complete_sample(app, year):
    """It leads to a whole report that can be read before paying."""
    seen = set()
    client = app.test_client()
    for month, posts in year.items():
        found = [post for post in posts if post.name.startswith("sample-")]
        assert len(found) == 1, month
        post = found[0]
        kind = find_report(SAMPLE_BY_MONTH[month - 1])
        # The first report's sample has the short address.
        tail = "" if kind.id == "spouse" else f"/{kind.id}"
        assert post.path == f"/sample-report{tail}"
        assert post.title == kind.title and kind.price
        assert [row[0] for row in post.rows] == list(kind.inside[:3])
        assert post.day.day >= SAMPLE_DAY
        assert [other.day for other in posts].count(post.day) == 1
        people = "couple" if kind.id == "milan" else "person"
        assert f"a made-up {people}, and" in post.caption
        assert "\u20b9" not in post.caption
        if kind.id not in seen:
            assert kind.title in unescape(client.get(post.path).text)
        seen.add(kind.id)
    assert seen == {"year", "milan", "career", "spouse"}
    assert SAMPLE_BY_MONTH[11] == SAMPLE_BY_MONTH[0] == "year"


def tool_titles() -> tuple[set[str], set[str], set[str]]:
    """Gives the titles of the tools that can have a post: those about
    marriage, those about work and the other ones."""
    everything = {group: {tool.title for tool in tools if "city" not in
                          tool.needs and tool.needs != "Nothing"}
                  for group, tools in GROUPS}
    rest = set().union(*(titles for group, titles in everything.items()
                         if group not in (MARRIAGE, WORK)))
    return everything[MARRIAGE], everything[WORK], rest


def test_tool_posts_are_about_marriage_and_twice_about_work(year):
    """Marriage tools lead to the reports that sell first, and work is what
    most people ask about first. A year has every tool of these two groups.
    The other tools are more than twelve and share one post a month, so a
    year cannot have them all: it has twelve different ones."""
    marriage, work, rest = tool_titles()
    assert TOOL_POSTS[0] == MARRIAGE
    assert [TOOL_POSTS.count(name) for name in (MARRIAGE, WORK, REST)
            ] == [3, 2, 1]
    seen, others = set(), []
    for posts in year.values():
        tools = [post.title for post in posts if post.label == "Free tool"]
        assert len([title for title in tools if title in marriage]) == 3
        assert len([title for title in tools if title in work]) == 2
        assert len([title for title in tools if title in rest]) == 1
        assert len(set(tools)) == len(tools)
        seen.update(tools)
        others.extend(title for title in tools if title in rest)
    # This one has a post of its own in every month (rashi_match_post).
    assert seen - rest == (marriage | work) - {"Rashi match"}
    assert len(rest) > 12 == len(others) == len(set(others))


def test_april_2027_goes_on_after_the_posts_of_march(year):
    """April 2027 was the first month with two posts about work. March, made
    before, had the government job, and my year and the mahadasha: work and
    the other tools go on with the next one. The three posts about marriage
    are those that April had before the split."""
    assert [post.title for post in year[4] if post.label == "Free tool"] == [
        "Guna Milan score", "When should I sit my exam?",
        "Kundli not matching?", "Varshphal", "Mangal dosha check",
        "Job or business?",
    ]


def test_the_other_tools_take_turns(app):
    """One post a month for all tools that are about neither marriage nor
    work: each has its turn once in as many months as there are of them."""
    _marriage, _work, rest = tool_titles()
    seen = []
    with app.test_request_context():
        for number in range(len(rest)):
            edges = month_edges(2027 + number // 12, number % 12 + 1)
            seen.extend(post.title for post in tool_posts(*edges, [])
                        if post.title in rest)
    assert len(seen) == len(rest) and set(seen) == rest


def test_a_picture_without_a_site_has_the_name():
    data = post_image("Label", "Title", [("One", "two")], "")
    assert Image.open(BytesIO(data)).size == (1080, 1080)


def test_the_daily_messages_of_a_month(app, tmp_path):
    with app.test_request_context():
        write_daily(date(2027, 2, 1), "delhi", tmp_path, "", "INSTA")
    text = (tmp_path / DAILY_FILE).read_text(encoding="utf-8")
    assert text.count("*Aaj ka rashifal, ") == 28
    assert "Sunday, 28 February 2027" in text
    assert text.count(f"{SITE_MISSING}/rashifal/today?ref=INSTA") == 28


@pytest.mark.parametrize("words", [
    ["2027-13"], ["February"], ["2027-02", "--city", "paris"],
    ["2027-02", "--ref", "!"],
])
def test_wrong_words_are_explained(words):
    with pytest.raises(SystemExit) as stopped:
        read_arguments(words)
    assert stopped.value.code == 2


def test_a_year_without_pages_is_refused(capsys):
    assert main(["2099-02"]) == 2
    assert "this year and the next one" in capsys.readouterr().out
