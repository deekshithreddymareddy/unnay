"""The files people keep: PDF files and the picture of the chart."""

import json
import re
import threading
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path

import pytest
from book_checks import details_for, make_report, random_charts
from made_up_charts import main_chart
from PIL import Image
from pypdf import PdfReader
from test_web_shop import ANSWERS

from vama import calculate_chart
from vama.brand import SITE_NAME
from vama.constants import PLANET_NAMES, SIGNS
from vama.drawing import SMALLEST_TEXT, Scene
from vama.reports import EVERY_REPORT, REPORTS, find_report
from vama.reports.base import MINIMUM_PAGES, create_report, section_texts
from vama.writer import SampleWriter
from vama_web import create_app, kundli_view as view_module
from vama_web.bundle import BUNDLE_ID
from vama_web.exports import (
    kundli_pdf, look, report_file, report_pdf, scene_art, share_image,
)
from vama_web.exports.blocks import (
    DOT, SLIM_FROM_ROWS, SLIM_LEGEND_EVERY, SLIM_LONGEST_CELL, Box,
    fits_the_phone, reads_slim, slim_cards, wanted_widths,
)
from vama_web.exports.chapters import PETALS, ChapterTop
from vama_web.exports.flow import Kept
from vama_web.exports.pages import (
    A4_LAYOUT, FOOTER_LEADING, PAGE_CHANGES, PHONE_LAYOUT, footer_lines,
)
from vama_web.kundli_view import kundli_view
from vama_web.orders import OrderStore
from vama_web.payments import TestPayments
from vama_web.samples import sample_chart, sample_partner, sample_report_for

NOW = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
TODAY = date(2026, 12, 7)
FOLDER = Path(__file__).resolve().parent
EXPORTS = FOLDER.parent / "vama_web" / "exports"
REFERENCE = json.loads(
    (FOLDER / "pyjhora" / "reference.json").read_text(encoding="utf-8")
)
BIRTHS = [item["birth"] for item in REFERENCE["charts"]]
FORM = {
    "day": "1", "month": "6", "year": "1995", "hour": "2", "minute": "30",
    "ampm": "PM", "place": "1269843",
}
BORN = {"born": "1 June 1995, 2:30 PM", "place": "Hyderabad, India"}
each_report = pytest.mark.parametrize("kind", REPORTS, ids=lambda r: r.id)
# "About 50 pages" may be off by this many for a single chart.
MOST_PAGES_OFF = 5
each_style = pytest.mark.parametrize("style", ["north", "south"])
# The boxes at the end of a section, without spaces.
BOX_TITLES = ("Fromyourchart", "Whathelps", "Whenitmatters")
# The sizes of a normal text and of a heading. No words in a box have them.
OUTSIDE_BOX_SIZES = (11, 15)


def squeeze(text: str) -> str:
    """Takes a text. Gives it without spaces, as lines break differently."""
    return "".join(text.split())


def read(data: bytes) -> PdfReader:
    """Takes a PDF. Gives it opened for reading."""
    return PdfReader(BytesIO(data))


def page_text(page) -> str:
    """Takes a page. Gives the text between the header and the footer.

    Both stand in a strip of colour, and no text of the report does.
    """
    parts = []
    layout = A4_LAYOUT
    if page.mediabox.width == PHONE_LAYOUT.page_width:
        layout = PHONE_LAYOUT
    top = float(page.mediabox.height) - layout.header
    bottom = layout.footer

    def visit(text, matrix, text_matrix, _font, _size):
        """Takes each piece of text and keeps it if it is in the middle."""
        height = matrix[3] * text_matrix[5] + matrix[5]
        if text.strip() and not bottom < height < top:
            return
        parts.append(text)

    page.extract_text(visitor_text=visit)
    return "".join(parts)


def whole_text(data: bytes) -> str:
    """Takes a PDF. Gives the text of all pages without any spaces."""
    return squeeze("".join(page_text(page) for page in read(data).pages))


def texts_of(report) -> list[str]:
    """Takes a report. Gives every text that the buyer must find."""
    texts = [report.title, report.label, report.calculated,
             report.method_label, report.method_note]
    texts.extend(report.highlight.values())
    texts.extend(report.key_points)
    for item in report.focus:
        texts.append(item["why"])
    for graphic in report.more_graphics:
        texts.extend([graphic["title"], graphic["note"]])
        if graphic["kind"] == "bars":
            for row in graphic["rows"]:
                texts.extend([row["name"], row["note"], row["text"]])
    for item in report.sections:
        texts.append(item["heading"])
        texts.append(item.get("tag") or "")
        texts.extend(section_texts(item))
        for card in item.get("cards", []):
            texts.append(card["title"])
        if item.get("table"):
            texts.extend(item["table"]["head"])
            for row in item["table"]["rows"]:
                texts.extend(row)
    return texts


def is_there(text: str, found: str) -> bool:
    """True if the text stands in the PDF, in one piece or in two.

    A drawing that waited for the next page stands at its top, so it can come
    between the two halves of a paragraph that goes on there.
    """
    wanted = squeeze(str(text))
    if wanted in found:
        return True
    for cut in range(20, len(wanted) - 5):
        if wanted[:cut] not in found:
            return False
        if wanted[cut:] in found:
            return True
    return False


def assert_complete(report, data: bytes) -> None:
    """Fails if a text of the report is missing in the PDF."""
    found = whole_text(data)
    for text in texts_of(report):
        assert is_there(text, found), text


def assert_no_lonely_box(data: bytes) -> None:
    """Fails if a page before a new chapter holds nothing but a box.

    Such a page would be almost empty: the box belongs with the text above.
    """
    pages = read(data).pages
    texts = []
    for page in pages:
        texts.append(squeeze(page_text(page)))
    for number in range(1, len(texts) - 1):
        if not texts[number + 1].startswith("Chapter"):
            continue
        starts_with_box = False
        for title in BOX_TITLES:
            if texts[number].startswith(title):
                starts_with_box = True
        if not starts_with_box:
            continue
        sizes = []
        heights = []

        def visit(text, matrix, text_matrix, _font, size):
            """Keeps the size and height of each piece of text."""
            height = matrix[3] * text_matrix[5] + matrix[5]
            if text.strip() and 44 < height < 797:
                sizes.append(size)
                heights.append(height)

        pages[number].extract_text(visitor_text=visit)
        # A heading or a normal text is larger than the words in a box.
        # A page that is filled past its middle, such as by a map and its
        # table, is not almost empty either.
        more_than_boxes = min(heights) < 420
        for size in sizes:
            if size in OUTSIDE_BOX_SIZES:
                more_than_boxes = True
        assert more_than_boxes, (number + 1, texts[number][:60])


def assert_tidy(data: bytes) -> None:
    """Fails on an empty page, a heading at the end of a page, or a box
    alone before a chapter."""
    assert_no_lonely_box(data)
    for page in read(data).pages[1:]:
        pieces = []

        def visit(text, matrix, text_matrix, font, size):
            """Keeps the height, font and size of each piece of text."""
            height = matrix[3] * text_matrix[5] + matrix[5]
            if text.strip() and 44 < height < 797:
                pieces.append((height, font["/BaseFont"], size, text))

        page.extract_text(visitor_text=visit)
        assert len(pieces) > 1
        _, font, size, text = min(pieces, key=lambda piece: piece[0])
        assert not ("Eczar-SemiBold" in font and size >= 15), text


@pytest.fixture(scope="module")
def chart():
    return main_chart()


@pytest.fixture(scope="module")
def reports(chart):
    """All reports for one chart, by id."""
    made = {}
    for kind in REPORTS:
        made[kind.id] = make_report(kind, chart, 0, NOW)
    return made


def partner_for(kind, number: int = 0):
    """Takes a report type. Gives the made-up partner's chart, or None."""
    if kind.needs == "partner":
        return details_for(kind, number)["chart"]
    return None


@pytest.fixture(scope="module")
def view(chart):
    return kundli_view(chart, NOW)


# --- Paid reports ----------------------------------------------------------

@each_report
def test_pdf_holds_everything_from_the_report(kind, chart, reports):
    report = reports[kind.id]
    data = report_pdf(
        [report], chart, "Asha Rao", TODAY, partner=partner_for(kind)
    )
    assert_complete(report, data)
    assert_tidy(data)
    pages = read(data).pages
    assert len(pages) >= MINIMUM_PAGES
    for number, page in enumerate(pages[1:], start=2):
        assert f"Page {number} of {len(pages)}" in page.extract_text()
    cover = read(data).pages[0].extract_text()
    assert "For Asha Rao" in cover
    assert "Made on 7 December 2026" in cover
    assert report.label in cover
    assert len(data) < 1_500_000


@each_report
def test_the_promised_pages_and_graphics_are_there(kind):
    """The numbers in each ReportType are those of the real PDF files."""
    lengths = []
    for number, birth in enumerate(BIRTHS[:3]):
        chart = calculate_chart(
            datetime.fromisoformat(birth["local_time"]), birth["latitude"],
            birth["longitude"], tz=birth["tz"],
        )
        report = make_report(kind, chart, number, NOW)
        data = report_pdf(
            [report], chart, "", TODAY, partner=partner_for(kind, number)
        )
        assert_tidy(data)
        lengths.append(len(read(data).pages))
        assert report.graphics_count == kind.graphics
    assert min(lengths) >= MINIMUM_PAGES
    for length in lengths:
        assert abs(length - kind.pages) <= MOST_PAGES_OFF, lengths


def test_pdf_has_the_chosen_chart_style(chart, reports):
    report = reports["career"]
    north = report_pdf([report], chart, "", TODAY)
    south = report_pdf([report], chart, "", TODAY, style="south")
    assert_tidy(south)
    assert_complete(report, south)
    # The squares of a South Indian chart have the names of the signs.
    cover = read(south).pages[0].extract_text()
    for sign in SIGNS:
        assert sign in cover
        assert sign not in read(north).pages[0].extract_text()
    texts = []
    for data in (north, south):
        pages = [page.extract_text() for page in read(data).pages]
        texts.append(" ".join(" ".join(pages).split()))
    assert "Numbers are signs" in texts[0] and "red corner" not in texts[0]
    assert "red corner" in texts[1] and "Numbers are signs" not in texts[1]


def outline_entries(outline) -> list:
    """Takes the outline of a PDF. Gives all its entries, nested ones too.

    pypdf gives the entries inside a chapter as a list after the chapter.
    """
    entries = []
    for item in outline:
        if isinstance(item, list):
            entries.extend(outline_entries(item))
        else:
            entries.append(item)
    return entries


def test_contents_and_bookmarks_lead_to_the_right_pages(chart, reports):
    report = reports["career"]
    reader = read(report_pdf([report], chart, "", TODAY))
    entries = outline_entries(reader.outline)
    # The key points and the large drawing stand on page 2. The contents
    # follow, and then the pages with the birth details.
    assert entries[0].title == "Key points"
    assert reader.get_destination_page_number(entries[0]) == 1
    places = [entry.title for entry in entries]
    number = places.index("Contents")
    assert places[number + 1] == "Birth details"
    first_page = reader.get_destination_page_number(entries.pop(number))
    birth_page = reader.get_destination_page_number(entries[number])
    assert 1 < first_page < birth_page
    contents = ""
    links = 0
    for page in reader.pages[first_page:birth_page]:
        contents += squeeze(page.extract_text())
        # Every page has one link back to the contents at its foot.
        links += len(page["/Annots"]) - 1
    for page in reader.pages[1:]:
        assert len(page["/Annots"]) >= 1
    titles = []
    for entry in entries:
        page = reader.get_destination_page_number(entry)
        titles.append(entry.title)
        heading = squeeze(entry.title)
        assert heading in squeeze(reader.pages[page].extract_text())
        assert f"{heading}{page + 1}" in contents
    for item in report.sections:
        assert item["heading"] in titles
    assert links == len(titles)


def test_the_file_describes_itself_without_the_name(chart, reports):
    data = report_pdf([reports["love"]], chart, "Asha Rao", TODAY)
    reader = read(data)
    assert reader.metadata.title == reports["love"].title
    assert reader.metadata.author == SITE_NAME
    assert "Asha" not in str(dict(reader.metadata))
    assert reader.trailer["/Root"]["/Lang"] == "en-IN"


def test_the_site_address_is_only_there_if_it_is_known(chart, reports):
    made = [reports["love"]]
    with_site = report_pdf(made, chart, "", TODAY, site="https://a.example/")
    for page in read(with_site).pages[1:]:
        assert "a.example" in page.extract_text()
    for page in read(report_pdf(made, chart, "", TODAY)).pages[1:]:
        assert "a.example" not in page.extract_text()


def test_sample_is_marked_on_every_page(chart, reports):
    data = report_pdf([reports["yogas"]], chart, "", TODAY, sample=True)
    for page in read(data).pages:
        assert "Sample" in page.extract_text()


def test_report_from_before_the_key_points_still_works(chart, reports):
    old = replace(
        reports["spouse"], key_points=[], focus=[], charts=[],
        more_graphics=[], made_in="",
    )
    data = report_pdf([old], chart, "", TODAY)
    assert_complete(old, data)
    assert_tidy(data)
    assert "Keypoints" not in whole_text(data)


def test_older_report_shows_its_own_month(chart, reports):
    later = date(2027, 3, 1)
    data = report_pdf([reports["love"]], chart, "", later)
    cover = read(data).pages[0].extract_text()
    assert "Made in December 2026" in cover
    assert "2027" not in cover


def test_ai_text_is_labelled(chart, reports):
    sections = []
    for number, item in enumerate(reports["love"].sections):
        sections.append(dict(item, by_ai=number > 0))
    report = replace(reports["love"], is_sample=False, sections=sections)
    data = report_pdf([report], chart, "", TODAY)
    assert report.label in read(data).pages[0].extract_text()
    assert squeeze("AI-generated guidance") in whole_text(data)
    assert_complete(report, data)


@pytest.mark.parametrize("wanted", ["many", "none"])
def test_many_yogas_and_none(wanted):
    chosen = None
    for step in range(150):
        chart = calculate_chart(
            datetime(1970, 1, 5, 3, 10) + timedelta(days=67 * step,
                                                    hours=5 * step),
            19.07, 72.88, tz="Asia/Kolkata",
        )
        report = create_report(
            find_report("yogas"), chart, NOW, SampleWriter()
        )
        count = len(report.graphic["rows"])
        if wanted == "none":
            count = -count
        if chosen is None or count > chosen[0]:
            chosen = (count, chart, report)
    count, chart, report = chosen
    if wanted == "none" and count < 0:
        # No chart without yogas among these, so take the rows away.
        report = replace(report, graphic={"kind": "bars", "rows": []})
    data = report_pdf([report], chart, "W" * 40, TODAY)
    assert_complete(report, data)
    assert_tidy(data)


def full_text(data: bytes) -> list[str]:
    """Takes a PDF. Gives the whole text of each page, header and footer too,
    without spaces."""
    return [squeeze(page.extract_text()) for page in read(data).pages]


def test_every_page_after_the_cover_has_the_honest_footer(chart, reports):
    report = reports["career"]
    texts = full_text(report_pdf([report], chart, "", TODAY))
    assert squeeze(report_file.COVER_NOTE) in texts[0]
    assert "Computer-generated" not in texts[0]
    for text in texts[1:]:
        assert squeeze(report_file.FIXED_GUIDANCE) in text
        assert squeeze(report_file.GUIDANCE_END) in text
        assert "AI-generated" not in text
    assert "For adults 18+" in report_file.GUIDANCE_END


def test_the_footer_says_ai_only_when_an_ai_wrote(chart, reports):
    sections = []
    for number, item in enumerate(reports["love"].sections):
        sections.append(dict(item, by_ai=number == 0))
    report = replace(reports["love"], is_sample=False, sections=sections)
    assert report_file.guidance_line([report]).startswith("AI-generated")
    texts = full_text(report_pdf([report], chart, "", TODAY))
    for text in texts[1:]:
        assert squeeze(report_file.AI_GUIDANCE) in text
        assert "Computer-generated" not in text
    # In a file with two reports, one AI part is enough for the AI words.
    both = report_file.guidance_line([reports["career"], report])
    assert both.startswith("AI-generated")


def test_the_footer_adds_no_lines_to_a_page(chart, reports):
    """The footer stands in the free space below the text, also when the
    text of a page is some points higher. It fits in one A4 line."""
    for line in (report_file.guidance_line([reports["career"]]),
                 f"{report_file.AI_GUIDANCE} {report_file.GUIDANCE_END}"):
        for layout, count in ((A4_LAYOUT, 1), (PHONE_LAYOUT, 2)):
            lines = footer_lines(line, layout.text_width, layout.footer_size)
            assert len(lines) <= count
            assert " ".join(lines) == line
            # The line, the page number below it, and free space around.
            used = layout.number_base + layout.number_size
            used += len(lines) * layout.footer_size * FOOTER_LEADING
            assert used <= layout.footer - 1
            assert layout.footer <= layout.bottom - max(PAGE_CHANGES)
            assert layout.header < layout.top


def test_the_about_page_points_phone_readers_to_the_website(chart, reports):
    made = [reports["love"]]
    words = squeeze("Reading on a phone? The same report reads best")
    with_site = full_text(
        report_pdf(made, chart, "", TODAY, site="https://a.example/")
    )
    about = [text for text in with_site if words in text]
    assert len(about) == 1
    assert squeeze("Find my report at a.example/find-report.") in about[0]
    assert "/order/" not in "".join(with_site)
    # Without the address, and in a sample that nobody can find, it is not.
    for data in (report_pdf(made, chart, "", TODAY),
                 report_pdf(made, chart, "", TODAY, sample=True,
                            site="https://a.example/")):
        assert words not in "".join(full_text(data))


def page_size(data: bytes) -> tuple[int, int]:
    """Takes a PDF. Gives the size of its first page in whole points."""
    box = read(data).pages[0].mediabox
    return round(float(box.width)), round(float(box.height))


@each_report
def test_the_phone_pdf_of_every_sample_report(kind, monkeypatch):
    """Pages as tall and narrow as a phone, one column, and a table with more
    than 3 columns only where its cells are short."""
    heads = []
    real_table_blocks = report_file.table_blocks

    def counted(head, rows, *args, **kwargs):
        """Keeps the columns of every table that is drawn as a table."""
        heads.append(list(head))
        if len(head) > 3:
            width = args[0]
            assert fits_the_phone(head, rows, width), head
            assert sum(wanted_widths(head, rows)) <= 1.06 * width
        return real_table_blocks(head, rows, *args, **kwargs)

    monkeypatch.setattr(report_file, "table_blocks", counted)
    report = sample_report_for(kind, NOW)
    data = report_pdf(
        [report], sample_chart(), "", TODAY, sample=True,
        partner=sample_partner(), layout="phone",
    )
    assert page_size(data) == (330, 630)
    assert heads and max(len(head) for head in heads) <= 5
    texts = full_text(data)
    assert len(texts) >= MINIMUM_PAGES
    # Without the header and footer, so that a paragraph that runs on to
    # the next page is found whole.
    found = whole_text(data)
    # A row card has the first cell as its title, without the column name.
    # A sample has the sample box instead of "Calculated from your chart".
    first_columns = {report.calculated}
    for item in report.sections:
        if item.get("table") and len(item["table"]["head"]) > 3:
            first_columns.add(item["table"]["head"][0])
    for text in texts_of(report):
        if text not in first_columns:
            assert is_there(text, found), text
    for number, text in enumerate(texts[1:], start=2):
        assert f"Page{number}of{len(texts)}" in text
        assert squeeze(report_file.GUIDANCE_END) in text


def test_phone_tables_become_cards_with_every_cell(chart, reports):
    """A wide table with long cells. One with short cells stays a table."""
    report = reports["career"]
    width = PHONE_LAYOUT.text_width
    wide = [item for item in report.sections
            if item.get("table") and len(item["table"]["head"]) > 3
            and not fits_the_phone(
                item["table"]["head"], item["table"]["rows"], width
            )]
    assert wide
    found = whole_text(
        report_pdf([report], chart, "", TODAY, layout="phone")
    )
    for item in wide:
        head = item["table"]["head"]
        if reads_slim(item["table"]["rows"]):
            continue
        for row in item["table"]["rows"]:
            for name, cell in zip(head[1:], row[1:]):
                if cell.strip():
                    assert squeeze(f"{name}: {cell}") in found, (name, cell)


def long_table(rows: int) -> tuple[list[str], list[list[str]]]:
    """Takes a number of rows. Gives a table of cities with short cells."""
    head = ["City", "Country", "Closest line", "Distance"]
    return head, [
        [f"City {number}", "India", "Venus rising line, for love",
         f"{number * 10} km"]
        for number in range(1, rows + 1)
    ]


# The PDF for phones shows a wide table as one card for each row, with the name
# of the column in front of each line. There is no "last column" in it.
PLACE_IN_A_TABLE = re.compile(
    r"\b(?:first|last|support|number|birth-number) column\b|\bcolumn For\b"
    r"|\bboth rows\b|\brows? (?:for|puts|says)\b|\bsame row\b"
    r"|\bits row\b|\bwithin a row\b|\beach row checks\b", re.I,
)
# Texts that explain a table by the name of its column, such as: "Best star"
# names the star with the best average.
NAMES_A_COLUMN = re.compile(
    r'(?:^|(?<=[.,:] )|(?<=under )|(?<=so ))"([^"]+)" '
    r"(?:compares|tells|sets|are the|is the|joins|says|shows|names|reads"
    r"|gives|is what)"
)


@pytest.mark.parametrize("kind", EVERY_REPORT, ids=lambda kind: kind.id)
def test_a_text_names_a_column_by_its_heading(kind):
    """So a reader finds it in the table of the page and in the cards of the
    PDF for phones."""
    for number, chart in enumerate(random_charts(4, seed=35)):
        for item in make_report(kind, chart, number).sections:
            head = item["table"]["head"] if item["table"] else []
            for words in section_texts(item):
                assert not PLACE_IN_A_TABLE.search(words), (item["id"], words)
                for name in NAMES_A_COLUMN.findall(words):
                    assert name in head, (item["id"], name, head)


def test_only_a_very_long_table_with_short_cells_reads_slim():
    head, rows = long_table(SLIM_FROM_ROWS)
    assert reads_slim(rows)
    assert not reads_slim(rows[1:])
    # One long cell needs its own line under the name of its column.
    long_cell = [list(row) for row in rows]
    long_cell[5][2] = "x" * (SLIM_LONGEST_CELL + 1)
    assert not reads_slim(long_cell)
    # An empty cell in the middle would move the later cells one place up.
    gap = [list(row) for row in rows]
    gap[7][1] = ""
    assert not reads_slim(gap)
    # The last cell may be empty, like a month without a move in the sky.
    open_end = [list(row) for row in rows]
    open_end[7][-1] = " "
    assert reads_slim(open_end)


def test_a_slim_card_holds_a_row_in_two_lines():
    head, rows = long_table(SLIM_FROM_ROWS)
    rows[1][-1] = ""
    blocks = slim_cards(head, rows)
    cards = [block for block in blocks if isinstance(block, Box)]
    legends = [block for block in blocks if not isinstance(block, Box)]
    assert len(cards) == len(rows)
    # The line that names the columns comes again about once a page.
    assert len(legends) == -(-len(rows) // SLIM_LEGEND_EVERY)
    assert blocks.index(legends[1]) == SLIM_LEGEND_EVERY + 1
    for legend in legends:
        assert legend.getPlainText() == (
            "Each card: City, then Country \u00b7 Closest line \u00b7 Distance."
        )
    first, second = cards[0].blocks, cards[1].blocks
    assert [line.getPlainText() for line in first] == [
        "City 1", "India \u00b7 Venus rising line, for love \u00b7 10 km",
    ]
    # The empty last cell is left out, and no dot is left behind.
    assert second[1].getPlainText() == (
        "India \u00b7 Venus rising line, for love"
    )
    assert DOT.strip() == "\u00b7"


def test_the_60_months_get_slim_cards_on_the_phone(chart, reports):
    """Every month is still there with all its cells, the columns are named
    on the page, and the short tables keep their full cards."""
    report = reports["career"]
    months = next(item["table"] for item in report.sections
                  if item["heading"] == "All 60 months")
    assert reads_slim(months["rows"])
    found = whole_text(
        report_pdf([report], chart, "", TODAY, layout="phone")
    )
    legend = squeeze(
        f"Each card: {months['head'][0]}, then "
        f"{DOT.join(months['head'][1:])}."
    )
    assert found.count(legend) == -(-60 // SLIM_LEGEND_EVERY)
    for row in months["rows"]:
        rest = DOT.join(cell for cell in row[1:] if cell.strip())
        assert squeeze(f"{row[0]}{rest}") in found, row
    # No card of this table names a column before its cell any more.
    assert squeeze(f"{months['head'][3]}:") not in found
    # The wide page keeps the table: its head stands there once per page.
    wide = whole_text(report_pdf([report], chart, "", TODAY))
    assert "Eachcard:" not in wide


def test_a4_stays_the_default(chart, reports):
    data = report_pdf([reports["love"]], chart, "", TODAY)
    assert page_size(data) == (595, 842)


def legend_report(report, legend):
    """Takes a report and a legend. Gives the report with one more drawing
    that has this legend, in its first section."""
    scene = Scene(60)
    scene.box(10, 10, 60, 30, "white")
    scene.line(100, 25, 200, 25, "line-red")
    drawing = scene.finish(
        report.sections[0]["id"], "A test drawing", "Filled bars and a line.",
        "A test drawing.",
    )
    if legend is not None:
        drawing["legend"] = legend
    return replace(report, more_graphics=report.more_graphics + [drawing])


def test_a_legend_is_drawn_under_the_note(chart, reports):
    legend = [
        {"look": "ink", "label": "Your stronger months"},
        {"look": "white", "label": "Open slots"},
        {"look": "line-red", "label": "Today"},
        {"look": "line-dots", "label": "Year lines"},
    ]
    report = legend_report(reports["love"], legend)
    found = whole_text(report_pdf([report], chart, "", TODAY))
    note = squeeze("Filled bars and a line.")
    assert note in found
    after_note = found.split(note, 1)[1]
    for item in legend:
        assert squeeze(item["label"]) in after_note[:200], item
    # The words of a legend have the size of a note.
    assert scene_art.LEGEND_SIZE == look.styles()["note"].fontSize


def test_a_drawing_without_a_legend_looks_as_before(chart, reports):
    """Reports saved before the legends existed have none."""
    old = legend_report(reports["love"], None)
    empty = legend_report(reports["love"], [])
    assert scene_art.legend_block([], 300) is None
    assert whole_text(report_pdf([old], chart, "", TODAY)) == whole_text(
        report_pdf([empty], chart, "", TODAY)
    )


def test_a_long_legend_wraps_into_more_lines():
    items = [{"look": "field", "label": "A rather long label " * 2}] * 4
    block = scene_art.legend_block(items, 300)
    assert block.wrap(300, 1000)[1] == 4 * scene_art.LEGEND_LEADING
    one = scene_art.legend_block(items[:1], 600)
    assert one.wrap(600, 1000)[1] == scene_art.LEGEND_LEADING


def test_white_has_an_edge_on_paper():
    fill, edge = scene_art.FILL_COLOURS["white"]
    assert fill == look.WHITE and edge == look.LINE


def test_a_first_drawing_may_shrink_a_little_to_fit_its_page(reports):
    graphic = reports["numerology"].graphic
    assert graphic["kind"] == "scene"
    block = scene_art.FittingScene(graphic, A4_LAYOUT.text_width)
    _, full = block.wrap(A4_LAYOUT.text_width, 2000)
    _, tight = block.wrap(A4_LAYOUT.text_width, full - 20)
    assert tight <= full - 20
    assert block.scale >= block.full_scale * scene_art.SMALLEST_SHARE
    # Its smallest words are never smaller than the note above it.
    assert block.scale * SMALLEST_TEXT >= look.styles()["note"].fontSize
    # With much less room it keeps its size and goes to the next page.
    _, kept = block.wrap(A4_LAYOUT.text_width, full / 2)
    assert kept == full and block.split(A4_LAYOUT.text_width, full / 2) == []


def test_names_fit_on_the_cover(chart, reports):
    for name in ("W" * 40, "Zoë D'Souza", "<b>A & B</b>"):
        data = report_pdf([reports["love"]], chart, name, TODAY)
        assert f"For {name}" in read(data).pages[0].extract_text()
    data = report_pdf([reports["love"]], chart, "आशा", TODAY)
    # The cover note "For adults 18+." is not a name.
    cover = read(data).pages[0].extract_text()
    assert "For " not in cover.replace(report_file.COVER_NOTE, "")


# --- The kundli ------------------------------------------------------------

@each_style
def test_kundli_holds_every_part(view, style):
    data = kundli_pdf(view, BORN, TODAY, style)
    text = whole_text(data)
    wanted = [BORN["born"], BORN["place"], view["lagna"]["degree"],
              view["d9"]["lagna_rashi"], view["d10"]["lagna_rashi"],
              view["sade_sati"]["note"], view["kala_sarpa"]["meaning"],
              view["kala_sarpa"]["rules_differ"],
              view["ashtakavarga"]["levels_note"]]
    for planet in view["planets"]:
        wanted.extend([planet["degree"], planet["nakshatra"]])
    for part in view["panchang"]:
        wanted.extend([part["value"], part["note"]])
    periods = view["dasha"]["rows"] + view["dasha"]["pratyantars"]
    for row in view["dasha"]["rows"]:
        if row["current"]:
            periods = periods + row["antardashas"]
    for period in periods:
        wanted.append(f"{period['start']} to {period['end']}")
    for cycle in view["sade_sati"]["cycles"]:
        for phase in cycle["phases"]:
            for stay in phase["stays"]:
                wanted.append(stay["end"])
    for words in wanted:
        assert squeeze(words) in text, words
    assert 3 <= len(read(data).pages) <= 5
    assert_tidy(data)


def test_sade_sati_that_began_before_birth():
    """Saturn had left the first sign when this made-up person was born."""
    chart = calculate_chart(
        datetime(1996, 8, 3, 12), 28.6139, 77.209, tz="Asia/Kolkata"
    )
    view = kundli_view(chart, datetime(2026, 12, 8, tzinfo=timezone.utc))
    first = view["sade_sati"]["cycles"][0]
    assert first["at_birth"]
    over = []
    for phase in first["phases"]:
        for stay in phase["stays"]:
            if stay["before_birth"]:
                over.append(stay["end"])
    assert over
    text = whole_text(kundli_pdf(view, BORN, TODAY))
    assert "Beforebirth" in text
    for end in over:
        assert squeeze(f"to {end}") not in text


def test_a_missing_part_is_left_out(view):
    small = dict(view)
    for key in ("d10", "panchang", "ashtakavarga", "sade_sati", "kala_sarpa"):
        del small[key]
    small["dasha"] = dict(view["dasha"])
    del small["dasha"]["pratyantars"]
    text = whole_text(kundli_pdf(small, BORN, TODAY))
    assert "Planetpositions" in text and "Mahadashas" in text
    for words in ("Dashamsa", "panchang", "Ashtakavarga", "SadeSati"):
        assert words not in text


@each_style
def test_nine_planets_in_one_house(view, style):
    items = []
    for name in PLANET_NAMES:
        items.append(view_module._item(name, 1, 2, True))
    crowded = dict(view, d1=view_module._drawing(0, items))
    cover = read(kundli_pdf(crowded, BORN, TODAY, style)).pages[0]
    for name in PLANET_NAMES:
        assert name[:2] in cover.extract_text()
    assert share_image(crowded, style) != share_image(view, style)


# --- The picture -----------------------------------------------------------

@each_style
def test_picture_has_the_right_size_and_no_hidden_data(view, style):
    data = share_image(view, style)
    assert len(data) < 700_000
    picture = Image.open(BytesIO(data))
    picture.load()
    assert picture.format == "PNG" and picture.size == (1080, 1080)
    assert picture.info == {} and not picture.getexif()
    # Only the parts that a picture needs: no text, time or other notes.
    kinds = set()
    place = 8
    while place < len(data):
        length = int.from_bytes(data[place:place + 4], "big")
        kinds.add(data[place + 4:place + 8])
        place += length + 12
    assert kinds == {b"IHDR", b"IDAT", b"IEND"}


def test_picture_uses_nothing_but_the_chart(view):
    needed = {
        "d1": view["d1"],
        "moon": {"rashi": view["moon"]["rashi"],
                 "nakshatra": view["moon"]["nakshatra"]},
        "lagna": {"rashi": view["lagna"]["rashi"]},
    }
    assert share_image(needed) == share_image(view)


def test_the_fonts_come_with_their_licences():
    names = [path.name for path in (EXPORTS / "fonts").iterdir()]
    assert {"OFL-Eczar.txt", "OFL-Mukta.txt", "README.txt"} <= set(names)


# --- Several people at once ------------------------------------------------

def test_threads_do_not_disturb_each_other(chart, reports, view):
    def texts(kind_id):
        """Gives the texts of a report and a kundli made now."""
        data = report_pdf([reports[kind_id]], chart, "", TODAY)
        return whole_text(data), whole_text(kundli_pdf(view, BORN, TODAY))

    expected = {kind_id: texts(kind_id) for kind_id in reports}
    picture = share_image(view)
    results = []

    def work(kind_id):
        """Makes all three files and compares them."""
        same = texts(kind_id) == expected[kind_id]
        results.append(same and share_image(view) == picture)

    threads = []
    for kind_id in list(reports) * 2:
        threads.append(threading.Thread(target=work, args=(kind_id,)))
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert results == [True] * len(threads)


# --- The pages -------------------------------------------------------------

def make_app(database, **changes):
    """Takes the test database. Gives the website with pretend payments."""
    config = {
        "TESTING": True, "NOW": lambda: NOW, "WRITER": SampleWriter(),
        "PAYMENTS": TestPayments(), "ORDERS_DB": database,
        "PAYMENT_MODE": "test",
    }
    return create_app(config | changes)


def make_order(client, product) -> str:
    """Buys something. Gives the address of the paid order."""
    kundli = client.post("/kundli", data=FORM).location
    token = kundli.split("#")[0].rsplit("/", 1)[1]
    order = client.post(
        "/order", data={"kundli": token, "report": product}
    ).location
    kind = find_report(product)
    if kind is not None and kind.needs:
        client.post(f"{order}/details/{kind.needs}", data=ANSWERS[kind.needs])
    checkout = client.post(f"{order}/pay", data={"name": "Asha"}).location
    client.post(checkout, data={"result": "paid"})
    assert "Payment received" in client.get(order).get_data(as_text=True)
    return order


def assert_private_file(response, kind, name) -> None:
    """Fails if the answer is not a download that nobody may keep."""
    assert response.status_code == 200
    assert response.mimetype == kind
    assert response.headers["Content-Disposition"] == (
        f"attachment; filename={name}"
    )
    assert response.headers["Cache-Control"] == "private, no-store"
    assert response.headers["X-Robots-Tag"] == "noindex"


def test_kundli_downloads(database):
    client = make_app(database).test_client()
    kundli = client.post("/kundli", data=FORM).location
    north = client.get(f"{kundli}/kundli.pdf")
    assert_private_file(north, "application/pdf", "unnay-kundli.pdf")
    assert "1 June 1995, 2:30 PM" in read(north.data).pages[0].extract_text()
    south = client.get(f"{kundli}/kundli.pdf?style=south")
    assert "Sagittarius" in read(south.data).pages[0].extract_text()

    picture = client.get(f"{kundli}/chart.png")
    assert_private_file(picture, "image/png", "unnay-chart.png")
    assert client.get(f"{kundli}/chart.png?style=south").data != picture.data
    shown = client.get(f"{kundli}/chart.png?show=1")
    assert shown.headers["Content-Disposition"].startswith("inline")
    assert shown.data == picture.data


def test_report_download_waits_until_it_is_written(database):
    client = make_app(database).test_client()
    order = make_order(client, "career")
    for path in ("report.pdf", "report.pdf?report=career"):
        early = client.get(f"{order}/{path}")
        assert early.status_code == 303 and early.location == order

    client.post(f"{order}/report")
    done = client.get(f"{order}/report.pdf")
    assert_private_file(done, "application/pdf", "unnay-career-report.pdf")
    assert "For Asha" in read(done.data).pages[0].extract_text()
    saved = OrderStore(database).get(order.rsplit("/", 1)[1], NOW)
    assert_complete(saved.report, done.data)


def test_the_file_begins_with_the_answer(chart, reports):
    """The main result stands on the first page after the cover."""
    report = reports["love"]
    for layout in ("a4", "phone"):
        texts = full_text(report_pdf([report], chart, "", TODAY,
                                     layout=layout))
        assert squeeze(report.highlight["big"]) in texts[1]
        assert squeeze(report.key_points[0]) in texts[1]
        contents = [
            number for number, text in enumerate(texts)
            if "ContentsKeypoints" in text
        ]
        assert 2 <= contents[0] <= 3
    # With several reports each one begins with its own answer.
    both = [report, reports["career"]]
    texts = full_text(report_pdf(both, chart, "", TODAY, layout="phone"))
    for made in both:
        first = [text for text in texts[2:] if squeeze(made.title) in text
                 and squeeze(made.highlight["big"]) in text]
        assert first


def test_one_line_of_contents_may_fall_on_the_next_page():
    """A group with one line has no room at the foot of the page."""
    line = report_file.ContentsLine("Words", 9, "words", is_group=True)
    kept = Kept([line])
    kept.canv = None
    parts = kept.split(200, 2)
    assert line in parts and len(parts) > 1


@pytest.mark.parametrize("words", [
    "Your answer", "Your 7th house, its lord, Venus and Jupiter",
    "The person, the meeting and all the years that follow after it",
])
def test_a_long_chapter_title_stays_inside_its_band(words):
    """The band grows with a title of three lines or more."""
    top = ChapterTop(4, words, "part-4", 0)
    _, height = top.wrap(PHONE_LAYOUT.text_width, 500)
    used = 22 - 5 + 6 + len(top.lines) * (top.size - 1)
    assert height >= used + 2 + PETALS  # above the border of the band


def test_the_cover_on_the_page_has_the_colours_of_the_pdf():
    """The buyer opens the same cover that the page after payment shows."""
    static = Path(look.__file__).parents[1] / "static"
    style = (static / "style.css").read_text(encoding="utf-8")
    walls = style[style.index("\n.book-cover {"):]
    walls = walls[:walls.index("}")]
    for picture in ("cover-arch.svg", "cover-step.svg"):
        assert f"url({picture})" in walls
        drawing = (static / picture).read_text(encoding="utf-8")
        for code in (look.DEEP, look.SAFFRON, look.MARIGOLD, look.CREAM):
            assert code in drawing
            assert code in walls


def test_the_report_page_hands_over_the_pdf_first(database):
    client = make_app(database).test_client()
    order = make_order(client, "career")
    client.post(f"{order}/report")
    page = client.get(order).get_data(as_text=True)
    assert "Payment received." in page
    cover = page.index('class="book-cover"')
    ready = page.index("Your report is ready")
    open_it = page.index("Open my report (PDF)")
    save_it = page.index("Download my report (PDF)")
    send = page.index("Send to WhatsApp")
    here = page.index("Read it here")
    first_part = page.index('class="sheet report')
    assert cover < ready < open_it < save_it < send < here < first_part
    assert "A4 PDF to print" in page and "PDF for phones" in page
    assert "report=career&amp;size=phone&amp;show=1" in page
    assert "report=career&amp;style=south&amp;size=phone&amp;show=1" in page
    # The same honest line as at the foot of every PDF page.
    assert report_file.FIXED_GUIDANCE in page


def test_a_phone_opens_the_pdf_instead_of_saving_it(database):
    client = make_app(database).test_client()
    order = make_order(client, "career")
    client.post(f"{order}/report")
    for asked, kind in (("&show=1", "inline"), ("", "attachment"),
                        ("&show=yes", "attachment")):
        given = client.get(f"{order}/report.pdf?size=phone{asked}")
        assert given.status_code == 200
        assert given.mimetype == "application/pdf"
        header = given.headers["Content-Disposition"]
        assert header.startswith(kind)
        assert "unnay-career-report-phone.pdf" in header
        # Without its styles, Safari's engine showed the file in a tiny frame.
        rules = given.headers["Content-Security-Policy"]
        assert ("style-src 'unsafe-inline'" in rules) == (kind == "inline")
        assert "default-src 'none'" in rules
        assert "Asha" not in header
        assert "no-store" in given.headers["Cache-Control"]


def test_phone_files_can_be_downloaded(database):
    client = make_app(database).test_client()
    order = make_order(client, "career")
    client.post(f"{order}/report")
    phone = client.get(f"{order}/report.pdf?size=phone")
    assert_private_file(
        phone, "application/pdf", "unnay-career-report-phone.pdf"
    )
    assert page_size(phone.data) == (330, 630)
    # Anything else gives the A4 file.
    other = client.get(f"{order}/report.pdf?size=huge&report=career")
    assert_private_file(other, "application/pdf", "unnay-career-report.pdf")
    assert page_size(other.data) == (595, 842)
    sample = client.get("/sample-report/career/sample.pdf?size=phone")
    assert "unnay-career-sample-phone.pdf" in (
        sample.headers["Content-Disposition"]
    )
    assert page_size(sample.data) == (330, 630)


def test_each_report_of_a_bundle_has_its_own_file(database):
    client = make_app(database).test_client()
    order = make_order(client, BUNDLE_ID)
    client.post(f"{order}/report")
    # Without the partner's details these two are not written yet.
    waiting = client.get(f"{order}/report.pdf?report=milan")
    assert waiting.status_code == 303 and waiting.location == order
    client.post(f"{order}/details/partner", data=ANSWERS["partner"])
    client.post(f"{order}/report")

    saved = OrderStore(database).get(order.rsplit("/", 1)[1], NOW)
    for report_id in ("spouse", "milan"):
        file = client.get(f"{order}/report.pdf?report={report_id}")
        assert_private_file(
            file, "application/pdf", f"unnay-{report_id}-report.pdf"
        )
        assert_complete(saved.find_finished(report_id), file.data)
    # All of them in one file would have hundreds of pages.
    for path in ("report.pdf", "report.pdf?report=luck"):
        assert client.get(f"{order}/{path}").location == order


@each_report
def test_sample_download_is_public_and_made_once_a_day(
    database, kind, monkeypatch
):
    calls = []

    def counted(*args, **kwargs):
        """Counts how often a file is really drawn."""
        calls.append(1)
        return report_pdf(*args, **kwargs)

    monkeypatch.setattr("vama_web.downloads.report_pdf", counted)
    # The files of one day are shared by the whole site, so start empty.
    monkeypatch.setattr(
        "vama_web.downloads.samples", {"day": None, "files": {}}
    )
    times = [NOW]
    app = make_app(database, NOW=lambda: times[0])
    client = app.test_client()
    first = client.get(f"/sample-report/{kind.id}/sample.pdf")
    assert first.status_code == 200
    assert f"unnay-{kind.id}-sample.pdf" in (
        first.headers["Content-Disposition"]
    )
    for page in read(first.data).pages:
        assert "Sample" in page.extract_text()
    again = client.get(f"/sample-report/{kind.id}/sample.pdf")
    assert again.data == first.data and len(calls) == 1
    times[0] += timedelta(days=1)
    client.get(f"/sample-report/{kind.id}/sample.pdf")
    assert len(calls) == 2


@pytest.mark.parametrize("path", [
    "/kundli/wrong/kundli.pdf", "/kundli/wrong/chart.png",
    "/order/wrong/report.pdf", "/sample-report/wrong/sample.pdf",
])
def test_unknown_files_give_the_normal_404_page(database, path):
    response = make_app(database).test_client().get(path)
    assert response.status_code == 404
    assert "Page not found" in response.get_data(as_text=True)


def test_bought_files_stay_when_sales_are_switched_off(database):
    client = make_app(database).test_client()
    order = make_order(client, "love")
    client.post(f"{order}/report")
    later = make_app(database, PAYMENTS=None, PAYMENT_MODE="off").test_client()
    assert later.get(f"{order}/report.pdf").mimetype == "application/pdf"
    kundli = later.post("/kundli", data=FORM).location
    assert later.get(f"{kundli}/kundli.pdf").status_code == 200


def test_addresses_hold_no_personal_data(database):
    app = make_app(database)
    for rule in app.url_map.iter_rules():
        if rule.endpoint in ("kundli_pdf", "kundli_image", "report_pdf"):
            assert rule.arguments == {"token"}
    kundli = app.test_client().post("/kundli", data=FORM).location
    assert re.fullmatch(r"/kundli/[\w-]{20,}", kundli)


def test_the_samples_change_with_the_day_in_india():
    kind = find_report("spouse")
    # 20:00 UTC on 31 October is 1:30 AM on 1 November in India.
    evening = datetime(2026, 10, 31, 12, 0, tzinfo=timezone.utc)
    night = datetime(2026, 10, 31, 20, 0, tzinfo=timezone.utc)
    first = sample_report_for(kind, evening)
    second = sample_report_for(kind, night)
    assert second is not first
    assert (first.made_in, second.made_in) == (
        "October 2026", "November 2026",
    )
    assert sample_report_for(kind, night) is second
