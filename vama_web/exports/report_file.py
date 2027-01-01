"""The PDF of a paid report, or of several reports in one file.

It holds the same content as the web page, in the same order as
templates/_report.html.
"""

from datetime import date

from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    CondPageBreak, Flowable, KeepTogether, PageBreak, Spacer, Table,
)

from vama import Chart
from vama.glossary import find_terms
from vama.reports.base import AI_LABEL, MINIMUM_AGE, Report, section_texts

from ..kundli_view import report_charts
from .birth_pages import (
    Person, add_birth_pages, add_dasha_dates, words_used,
)
from .blocks import (
    Box, ContentsLine, Heading, Picture, bold, fits_the_phone, line_box,
    note_box, plain, planet_picture, reads_slim, rich_text, row_cards,
    side_by_side, slim_cards, table_blocks, tag, text,
)
from .chapters import (
    ChapterTop, boxes_in_least_room, cards_blocks, found_box, section_boxes,
)
from .chart_art import draw_chart
from .covers import A4_COVER, PHONE_COVER, paint_cover
from .flow import Figure, FiguresHere, spaces_and_heights
from .graphics import (
    months_blocks, rows_blocks, scale_blocks, timeline_blocks, yoga_blocks,
)
from .look import (
    MARIGOLD, PALE, TITLE, can_print, pdf_lock, printable, styles,
)
from .pages import (
    A4_LAYOUT, BRAND, LAYOUTS, FileDetails, Layout, fitting_size, make_file,
    short_address,
)
from .scene_art import FittingScene, beside_blocks, scenes_blocks

NUMBER_WORDS = {
    2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six", 7: "Seven",
    8: "Eight", 9: "Nine", 10: "Ten", 11: "Eleven", 12: "Twelve",
    13: "Thirteen",
}
CHART_WIDTH = 236  # of a chart inside the report, in points
PHONE_CHART_WIDTH = 236  # so that a chart fills the width of a phone
# How to read the first chart, in each of the two styles.
CHART_HINTS = {
    "north": (
        "The yellow house is the 1st house, the lagna. Numbers are signs: 1 "
        "is Aries, 12 is Pisces. R marks a retrograde planet."
    ),
    "south": (
        "The yellow square with the red corner is the 1st house, the lagna. "
        "Houses run clockwise from it. R marks a retrograde planet."
    ),
}
DISCLAIMER = (
    "It describes tendencies in traditional astrology, not certain events. "
    "Please do not base major decisions on it."
)
# The line at the foot of every page after the cover. Its first words follow
# the honest label: no AI writes a report in standard wording, so it must not
# say "AI-generated" (see DECISIONS.md, "Please decide or provide").
AI_GUIDANCE = "AI-generated guidance from your calculated chart."
FIXED_GUIDANCE = (
    "Computer-generated guidance from your calculated chart, in standard "
    "wording."
)
GUIDANCE_END = f"Tendencies, not certain events. For adults {MINIMUM_AGE}+."
# Under the label on the cover.
COVER_NOTE = f"For adults {MINIMUM_AGE}+. Tendencies, not certain events."
# Tables with more columns than this become one small card per row on the
# narrow phone page, except where all cells are short.
MOST_PHONE_COLUMNS = 3
# The page of the website where a buyer finds a report again.
FIND_PAGE = "/find-report"


# --- What the file is called and when it was made --------------------------

def file_title(reports: list[Report]) -> str:
    """Takes the reports in the file. Gives the title for the cover."""
    if len(reports) == 1:
        return reports[0].title
    count = NUMBER_WORDS.get(len(reports), str(len(reports)))
    return f"Your {count.lower()} reports"


def made_text(reports: list[Report], made_on: date) -> str:
    """Takes the reports and the day of this file. Says when it was made.

    A report keeps the month in which it was written. If the file is made in a
    later month, the cover must not look as if the report were new.
    """
    made_in = reports[0].made_in
    if made_in and made_in != f"{made_on:%B %Y}":
        return f"Made in {made_in}"
    return f"Made on {made_on.day} {made_on:%B %Y}"


def labels(reports: list[Report]) -> str:
    """Takes the reports. Gives the honest label, or both if they differ."""
    found = []
    for report in reports:
        if report.label not in found:
            found.append(report.label)
    return " / ".join(found)


def guidance_line(reports: list[Report]) -> str:
    """Takes the reports. Gives the honest line for the foot of each page.

    It starts with "AI-generated" only when an AI wrote at least one part,
    the same rule as Report.label. The report page on the website shows the
    same line.
    """
    for report in reports:
        if report.label == AI_LABEL:
            return f"{AI_GUIDANCE} {GUIDANCE_END}"
    return f"{FIXED_GUIDANCE} {GUIDANCE_END}"


# --- The parts of one report -----------------------------------------------

class Writer:
    """Collects the blocks of the file and the lines for the contents."""

    def __init__(self, many: bool, layout: Layout = A4_LAYOUT):
        """Takes True if the file holds more than one report, and the size
        of its pages."""
        self.many = many
        self.layout = layout
        self.width = layout.text_width  # of the text column, in points
        self.blocks: list[Flowable] = []
        # Each line has its words, its link name, and True if it is a title
        # above a group of lines.
        self.contents: list[tuple[str, str, bool]] = []
        self.in_chapter = False  # True inside a chapter of a long report
        self.prefix = ""  # makes the link names of each report different

    def add(self, *blocks: Flowable) -> None:
        """Takes blocks and puts them at the end of the file."""
        self.blocks.extend(blocks)

    def heading(self, words: str, key: str, style: str = "heading") -> None:
        """Adds a heading, and a line for it in the table of contents."""
        key = f"{self.prefix}{key}"
        level = 0
        if self.many:
            level = 1
        if self.in_chapter:
            level += 1
        self.blocks.append(Heading(words, style, key, level))
        # With several long reports, only the chapters are in the contents.
        if not (self.many and self.in_chapter):
            self.contents.append((words, key, False))

    def chapter(self, number: int, title: str) -> None:
        """Adds the head of a chapter, below the text before it."""
        self.in_chapter = True
        key = f"{self.prefix}chapter-{number}"
        level = 0
        if self.many:
            level = 1
        if not self.layout.is_narrow:
            self.add(FiguresHere())
        self.add(ChapterTop(number, title, key, level))
        self.contents.append((title, key, not self.many))

    def report_title(self, words: str, key: str) -> None:
        """Adds the title of a report in a file with several."""
        self.blocks.append(Heading(words, "title", key, 0))
        self.contents.append((words, key, True))


def label_box(report: Report, sample: bool) -> Box:
    """Takes a report. Gives the box that says what was calculated."""
    if sample:
        return line_box("Sample report", [
            "This is the report of a made-up person. In your own report, the "
            "dates, scores, planets and yogas are calculated from your birth "
            "details, and the text is put together from those results.",
        ])
    notes = [f"Calculated from your chart: {report.calculated}."]
    if report.is_sample:
        notes.append(
            "Standard wording: the sentences around those facts come from a "
            "fixed template. No AI is used when your report is made."
        )
    else:
        note = (
            "AI-generated guidance: an AI service wrote the sentences that "
            "explain those facts."
        )
        if report.standard_headings:
            headings = "; ".join(report.standard_headings)
            note += (
                f" These parts have standard wording instead: {headings}."
            )
        notes.append(note)
    if report.made_in:
        notes.append(
            f'Made in {report.made_in}. "Now" in the text means that month.'
        )
    return line_box(report.label, notes)


def phone_note(site: str) -> str:
    """Takes the address of the website. Gives the line for phone readers.

    It names the public Find my report page, never the private link of the
    order, because a PDF may be passed on to others.
    """
    return (
        "Reading on a phone? The same report reads best on the website: open "
        f"it with Find my report at {short_address(site)}{FIND_PAGE}."
    )


def add_about(
    writer: Writer, report: Report, sample: bool, site: str = ""
) -> None:
    """Adds the honest label and the note about the method.

    With the site's address, a paid report also says where it reads best on
    a phone. A sample cannot be found there, so it does not.
    """
    boxes = [label_box(report, sample)]
    if report.method_label:
        boxes.append(note_box(report.method_label, [report.method_note]))
    writer.add(*boxes_in_least_room(boxes, writer.width))
    if site and not sample:
        writer.add(text(phone_note(site), "boxed"), Spacer(1, 4))


def add_key_points(writer: Writer, report: Report) -> None:
    """Adds the box with the key points. Old reports have none."""
    if not report.key_points:
        return
    blocks = []
    for point in report.key_points:
        blocks.append(text(point, "point", "•"))
    writer.heading("Key points", "key-points")
    writer.add(Box(blocks, PALE, padding=14))


def unbroken_dates(words: str) -> str:
    """Takes "June 2030 to November 2030". Keeps each date on one line."""
    parts = []
    for part in words.split(" to "):
        parts.append(plain(part).replace(" ", "\u00a0"))
    return " to ".join(parts)


def add_highlight(writer: Writer, report: Report) -> None:
    """Adds the pale yellow box with the main result and its drawing."""
    padding = 14 if writer.layout.is_narrow else 18
    inside = writer.width - 2 * padding
    highlight = report.highlight
    size = 27
    for part in highlight["big"].split(" to "):
        size = min(size, fitting_size(printable(part), TITLE, 27, inside))
    big = ParagraphStyle("big", styles()["big"], fontSize=size)
    big_words = plain(highlight["big"])
    if report.graphic.get("kind") == "timeline" or " to " in big_words:
        big_words = unbroken_dates(highlight["big"])
    blocks = [
        rich_text(bold(highlight["small"]), "boxed"),
        rich_text(big_words, changed=big),
        text(highlight["note"], "boxed"),
    ]
    kind = report.graphic.get("kind")
    if kind == "timeline":
        blocks.append(Spacer(1, 8))
        blocks.extend(timeline_blocks(report.graphic, inside))
    elif kind == "scale":
        blocks.append(Spacer(1, 4))
        blocks.extend(scale_blocks(report.graphic))
    writer.add(Box(blocks, PALE, MARIGOLD, padding=padding, after=12))


def find_planet(drawing: dict, name: str) -> dict:
    """Takes a chart drawing and a planet. Gives what is known about it."""
    for house in drawing["north"]:
        for planet in house["planets"]:
            if planet["name"] == name:
                return planet
    return {"title": name}


def focus_lines(
    view: dict, focus: list[dict], is_first: bool, width: float
) -> list:
    """Takes a chart, the marked planets and the width of the notes. Gives a
    line for each of them.

    The first chart says why the planet matters. The others say where it is.
    """
    lines = []
    for item in focus:
        name = item["planet"]
        # Such as "Venus: Virgo 28°48', house 1".
        place = find_planet(view["drawing"], name)["title"]
        place = place.split(": ", 1)[-1]
        words = bold(name)
        if is_first:
            words += f" {plain(item['why'])}"
        note = [rich_text(words, "boxed"), text(f"In {place}", "note")]
        line = side_by_side(
            [planet_picture(name, 30)], note, 30, width, space=9,
            align="MIDDLE",
        )
        line.spaceAfter = 9
        lines.append(line)
    return lines


def chart_picture(
    view: dict, marked: list[str], style: str, size: float = CHART_WIDTH
) -> Picture:
    """Takes a chart, the marked planets, the style and the size. Gives the
    drawing."""
    return Picture(size, paint_chart, view, marked, style, width=size)


def lagna_line(view: dict) -> Flowable:
    """Takes a chart. Gives the line with its lagna."""
    return rich_text(f"{bold('Lagna:')} {plain(view['lagna'])}", "boxed")


def add_charts(
    writer: Writer, report: Report, charts: dict, style: str
) -> None:
    """Adds the person's own charts, with the important planets marked.

    Two charts stand next to each other on a wide page. A single one has its
    notes beside it.
    """
    wanted = []
    for name in report.charts:
        if name in charts:
            wanted.append(name)
    if not wanted:
        return
    if len(wanted) > 1 and not writer.layout.is_narrow:
        add_chart_pairs(writer, report, charts, style, wanted)
        return
    first = True
    for name in wanted:
        view = charts[name]
        # The reasons are about the buyer's planets, not about the partner's.
        focus = report.focus
        if name.startswith("partner-"):
            focus = []
        marked = [item["planet"] for item in focus]
        size = CHART_WIDTH
        if writer.layout.is_narrow:
            size = PHONE_CHART_WIDTH
        picture = chart_picture(view, marked, style, size)
        # On a narrow page the notes stand below the chart, not beside it.
        notes_width = writer.width - CHART_WIDTH - 22
        if writer.layout.is_narrow:
            notes_width = writer.width
        notes = [lagna_line(view), Spacer(1, 6)]
        notes.extend(focus_lines(view, focus, first, notes_width))
        if first:
            notes.append(text(chart_hint(style, bool(marked)), "note"))
        if writer.layout.is_narrow:
            # Not the heading alone at the foot of a page.
            writer.add(CondPageBreak(PHONE_CHART_WIDTH + 40))
        writer.heading(report.chart_name(name, view["name"]), f"chart-{name}")
        if writer.layout.is_narrow:
            picture.hAlign = "CENTER"
            picture.spaceAfter = 10
            writer.add(picture, *notes, Spacer(1, 12))
        else:
            row = side_by_side(
                [picture], notes, CHART_WIDTH, writer.width, 22
            )
            row.spaceAfter = 10
            writer.add(row)
        first = False


def chart_hint(style: str, is_marked: bool) -> str:
    """Takes the chart style. Says how to read the chart."""
    if is_marked:
        return ("A ring marks the planets that matter here. "
                f"{CHART_HINTS[style]}")
    return CHART_HINTS[style]


def add_chart_pairs(
    writer: Writer, report: Report, charts: dict, style: str,
    wanted: list[str],
) -> None:
    """Adds two or more charts, two in a row, and one list of the planets
    that matter with their places in each chart of the buyer."""
    space = writer.width - 2 * CHART_WIDTH
    marked = [item["planet"] for item in report.focus]
    for number in range(0, len(wanted), 2):
        cells = []
        for name in wanted[number:number + 2]:
            view = charts[name]
            # Only the buyer's own planets are marked.
            rings = [] if name.startswith("partner-") else marked
            holder = Writer(writer.many, writer.layout)
            holder.prefix = writer.prefix
            holder.heading(
                report.chart_name(name, view["name"]), f"chart-{name}",
                "small heading",
            )
            writer.contents.extend(holder.contents)
            cells.append([*holder.blocks, chart_picture(view, rings, style),
                          Spacer(1, 5), lagna_line(view)])
        while len(cells) < 2:
            cells.append([])
        row = side_by_side(
            cells[0], cells[1], CHART_WIDTH, writer.width, space
        )
        row.spaceBefore = 12
        row.spaceAfter = 8
        writer.add(row)
    lines = []
    half = (writer.width - 20) / 2
    for item in report.focus:
        name = item["planet"]
        places = []
        for chart in wanted:
            if chart.startswith("partner-"):
                continue
            place = find_planet(charts[chart]["drawing"], name)["title"]
            kind = chart.upper()
            places.append(f"{kind}: {place.split(': ', 1)[-1]}")
        note = [
            rich_text(f"{bold(name)} {plain(item['why'])}", "boxed"),
            text("; ".join(places), "note"),
        ]
        line = side_by_side(
            [planet_picture(name, 26)], note, 26, half, space=9,
            align="MIDDLE",
        )
        line.spaceAfter = 6
        lines.append(line)
    if lines:
        middle = (len(lines) + 1) // 2
        row = side_by_side(
            lines[:middle], lines[middle:], half, writer.width, 20
        )
        row.spaceAfter = 4
        writer.add(row)
    writer.add(text(chart_hint(style, bool(marked)), "note"), Spacer(1, 6))


def paint_chart(canvas, width, height, view, marked, style) -> None:
    """Draws a chart that fills its block."""
    draw_chart(
        canvas, 0, 0, width, view["drawing"], style, marked, view["middle"]
    )


def add_drawing(writer: Writer, report: Report) -> None:
    """Adds the large drawings that stand alone: months or yoga bars.

    It follows the key points on their page, with no page break in between:
    a drawing may become a little smaller to fit there.
    """
    kind = report.graphic.get("kind")
    width = writer.width
    if kind == "months":
        writer.heading("Five years, month by month", "drawing")
        writer.add(*months_blocks(report.graphic, width), Spacer(1, 8))
    elif kind == "bars" and report.graphic["rows"]:
        writer.heading("Your yogas, by power now", "drawing")
        writer.add(*yoga_blocks(report.graphic, width), Spacer(1, 4))
    elif kind == "scene":
        writer.add(FittingScene(report.graphic, width))


def add_table(writer: Writer, table: dict) -> None:
    """Adds the table of a section.

    On the narrow phone page, a table with more than three columns becomes
    one small card for each row, so that nobody has to zoom. One with short
    cells, such as "Yes" and "No", stays a table. A long one, such as the 60
    months, gets slim cards of two lines, or it would fill a dozen pages.
    """
    if (
        writer.layout.is_narrow and len(table["head"]) > MOST_PHONE_COLUMNS
        and not fits_the_phone(table["head"], table["rows"], writer.width)
    ):
        cards = slim_cards if reads_slim(table["rows"]) else row_cards
        writer.add(*cards(table["head"], table["rows"]))
        return
    # A table marked "whole" (such as the ten dates) stays on one page.
    writer.add(*table_blocks(
        table["head"], table["rows"], writer.width,
        whole=table.get("whole", False),
        page_height=writer.layout.text_height,
    ))


def add_sections(writer: Writer, report: Report) -> None:
    """Adds all sections. A long report has them in chapters."""
    chapters = report.chapters
    for part in chapters:
        if len(chapters) > 1:
            writer.chapter(part["number"], part["title"])
        for item in part["sections"]:
            add_section(writer, report, item)
    writer.in_chapter = False


def add_section(writer: Writer, report: Report, item: dict) -> None:
    """Adds one section: boxes, text, drawings, cards, table and facts.

    On a wide page a drawing stands beside the text of its section.
    """
    scenes = []
    others = []
    for graphic in report.more_graphics:
        if graphic["after"] == item["id"]:
            if graphic["kind"] == "scene":
                scenes.append(graphic)
            else:
                others.append(graphic)
    boxes = section_boxes(item)
    paragraphs = [text(paragraph) for paragraph in item["paragraphs"]]

    writer.heading(item["heading"], f"part-{item['id']}")
    if item.get("tag"):
        writer.add(tag(item["tag"]))
    writer.add(*found_box(item))
    if len(scenes) % 2 and not writer.layout.is_narrow:
        blocks, boxes = beside_blocks(
            scenes.pop(0), paragraphs, boxes, writer.width
        )
        writer.add(*blocks)
    else:
        writer.add(*paragraphs)
    writer.add(*scenes_blocks(scenes, writer.width))
    for graphic in others:
        writer.add(*rows_blocks(graphic, writer.width))
    writer.add(*cards_blocks(item.get("cards", []), writer.width))
    if item.get("table"):
        add_table(writer, item["table"])
    writer.add(*boxes_in_least_room(boxes, writer.width))


def add_answer(writer: Writer, report: Report) -> None:
    """Adds the main result of a report and its key points."""
    add_highlight(writer, report)
    add_key_points(writer, report)


def add_chapters(writer: Writer, report: Report, sample: bool) -> None:
    """Adds the chapters of one report and the line that closes it."""
    add_sections(writer, report)
    label = report.label
    if sample:
        label = f"Sample report. {label}"
    # It stays with the last text. A table that may go on on the next page
    # is free to do so, and the list of words follows below the note.
    last = writer.blocks[-1]
    if not (isinstance(last, Table) and last.splitByRow):
        last.keepWithNext = 1
    writer.add(text(f"{label}. {DISCLAIMER}", "closing note"))


# --- Words explained -------------------------------------------------------

def all_texts(report: Report, charts: dict) -> list[str]:
    """Takes a report. Gives every text in it that may hold a hard word."""
    texts = [report.method_note, report.highlight["note"]]
    texts.extend(report.key_points)
    for name in report.charts:
        if name in charts:
            texts.append(report.chart_name(name, charts[name]["name"]))
            texts.append(CHART_HINTS["north"])  # the same words as "south"
    for item in report.focus:
        texts.append(item["why"])
    for graphic in report.more_graphics:
        texts.append(graphic["title"])
        texts.append(graphic["note"])
    for item in report.sections:
        texts.append(item["heading"])
        texts.extend(section_texts(item))
        if item.get("table"):
            texts.extend(item["table"]["head"])
            for row in item["table"]["rows"]:
                texts.extend(row)
    return texts


def add_glossary(
    writer: Writer, reports: list[Report], charts: dict
) -> None:
    """Adds a table of the astrology words that occur in the reports.

    It follows the last text and may go on on the next page.
    """
    texts = [words_used()]
    report_ids = []
    for report in reports:
        texts.extend(all_texts(report, charts))
        report_ids.append(report.report_id)
    rows = []
    # With the report ids, a word that a report uses in its own sense (such
    # as Abhijit in Kundli Matching) gets that report's meaning.
    for entry in find_terms("\n".join(texts), report_ids):
        rows.append([entry["term"], entry["meaning"]])
    if not rows:
        return
    rows.sort(key=lambda row: row[0].lower())
    title = "Astrology words explained"
    table = table_blocks(["Word", "Meaning"], rows, writer.width)
    if writer.many or len(reports[0].chapters) > 1:
        writer.add(FiguresHere(), Spacer(1, 14))
        writer.report_title(title, "words")
        writer.blocks[-1].keepWithNext = 1
    else:
        writer.heading(title, "words")
    writer.add(*table)


# --- The table of contents -------------------------------------------------

def contents_groups(
    contents: list[tuple[str, str, bool]], pages: dict
) -> list[list[ContentsLine]]:
    """Takes the headings and their pages. Gives their lines in groups: a
    report or a chapter with the headings in it. The lines before the first
    title are a group too."""
    groups: list[list[ContentsLine]] = [[]]
    for words, key, is_title in contents:
        if is_title:
            groups.append([])
        groups[-1].append(ContentsLine(
            words, pages.get(key), key, is_group=is_title, small=True
        ))
    return [group for group in groups if group]


def contents_blocks(
    contents: list[tuple[str, str, bool]], pages: dict,
    layout: Layout = A4_LAYOUT,
) -> list[Flowable]:
    """Takes the headings, their pages and the layout. Gives the table of
    contents: two columns of groups, or one on the narrow phone page.

    A list too long for one page goes on on the next one.
    """
    groups = contents_groups(contents, pages)
    if layout.is_narrow:
        return [KeepTogether(group) for group in groups]
    space = 28
    width = (layout.text_width - space) / 2
    most = layout.text_height - 60
    blocks: list[Flowable] = []
    while groups:
        columns: list[list[ContentsLine]] = [[], []]
        taken = 0
        total = sum(spaces_and_heights(group, width) + 11 for group in groups)
        # The last page has two columns of about the same height.
        target = min(most, total / 2)
        for number, column in enumerate(columns):
            while taken < len(groups):
                tall = spaces_and_heights(column + groups[taken], width)
                before = spaces_and_heights(column, width) if column else 0
                over = tall - target
                if column and tall > most:
                    break
                if not number and column and over > target - before:
                    break
                column.extend(groups[taken])
                taken += 1
        row = side_by_side(
            columns[0], columns[1], width, layout.text_width, space
        )
        row.spaceAfter = 10
        if blocks:
            blocks.append(PageBreak())
        blocks.append(row)
        groups = groups[taken:]
    return blocks


# --- The first pages -------------------------------------------------------

def taken_out(writer: Writer) -> list[Flowable]:
    """Takes the writer. Gives its blocks and leaves it without them."""
    blocks = writer.blocks
    writer.blocks = []
    return blocks


def has_room(
    blocks: list[Flowable], more: list[Flowable], layout: Layout
) -> bool:
    """Takes the blocks of a page and more of them. True if all of them fit
    on that page, where a drawing may become smaller."""
    width = layout.text_width
    room = layout.text_height - spaces_and_heights(blocks, width)
    if more:
        room -= max(blocks[-1].getSpaceAfter(), more[0].getSpaceBefore())
    if len(more) == 1 and isinstance(more[0], Figure):
        return more[0].fits(width, room)
    return spaces_and_heights(more, width) <= room


def opening_blocks(
    writer: Writer, report: Report, sample: bool, site: str
) -> tuple[list[Flowable], list[Flowable]]:
    """Takes the only report of a file. Gives what stands between the cover
    and the contents, and what follows the contents.

    The answer comes first. The large drawing and the note about the method
    stand below it where they have room, so that its page is full.
    """
    add_answer(writer, report)
    answer = taken_out(writer)
    add_drawing(writer, report)
    drawing = taken_out(writer)
    add_about(writer, report, sample, site)
    about = taken_out(writer)
    layout = writer.layout
    if layout.is_narrow:
        return answer + drawing + about, []
    if has_room(answer + about, drawing, layout):
        return answer + about + drawing, []
    if has_room(answer, drawing, layout):
        return answer + drawing, about
    return answer + about, drawing


def join_opening(
    opening: list[Flowable], contents: list[Flowable],
    after: list[Flowable], layout: Layout,
) -> list[Flowable]:
    """Takes what stands before the contents, the contents, and what follows
    them. Puts them together with page breaks where a part needs one."""
    room = layout.text_height
    if layout.is_narrow:
        # The contents may begin in the middle of a page and go on.
        return [
            *opening, Spacer(1, 6), CondPageBreak(room * 0.35), *contents,
            Spacer(1, 8), CondPageBreak(room * 0.4),
        ]
    tall = min(
        spaces_and_heights(contents[:2], layout.text_width), room - 7
    )
    # The birth details begin on a new page, unless the page before it is
    # still almost empty.
    return [
        *opening, Spacer(1, 6), CondPageBreak(tall), *contents,
        Spacer(1, 8), *after, CondPageBreak(room * 0.5),
    ]


# --- The whole file --------------------------------------------------------

def running_titles(reports: list[Report]) -> dict[str, tuple[str, ...]]:
    """Takes the reports. Gives what stands at the top of the pages of each
    part, by the link name of its heading."""
    titles: dict[str, tuple[str, ...]] = {}
    if len(reports) > 1:
        titles["birth"] = ("Birth details",)
        for number, report in enumerate(reports, start=1):
            titles[f"r{number}"] = (report.title,)
    elif len(reports[0].chapters) > 1:
        for part in reports[0].chapters:
            chapter = f"Chapter {part['number']}"
            titles[f"chapter-{part['number']}"] = (
                f"{chapter}: {part['title']}", chapter,
            )
    titles["words"] = ("Astrology words explained",)
    return titles


def people_of(
    reports: list[Report], chart: Chart, name: str, place: str,
    partner: Chart | None, partner_place: str,
) -> list[Person]:
    """Gives the buyer, and the second person of a report about two.

    A family reads "The bride" and "The groom", as in the titles of their
    charts (Report.chart_name).
    """
    called = "You"
    other = "Your partner"
    is_about_two = False
    for report in reports:
        if "partner-d1" not in report.charts:
            continue
        is_about_two = True
        end = " birth chart (D1)"
        own_title = report.chart_name("d1", "")
        if own_title.endswith(f"'s{end}"):
            called = own_title.removesuffix(f"'s{end}")
            other = report.chart_name("partner-d1", "").removesuffix(
                f"'s{end}"
            )
    if not can_print(name):
        name = ""
    people = [Person(called, chart, name, place)]
    if partner is not None and is_about_two:
        people.append(Person(other, partner, "", partner_place))
    return people


def birth_lines(people: list[Person]) -> list[str]:
    """Takes the people of the file. Gives the lines about their birth for
    the cover."""
    if len(people) == 1:
        person = people[0]
        return [line for line in (person.born, person.place) if line]
    lines = []
    for person in people:
        words = f"{person.called}: {person.born}"
        if person.place:
            words += f", {person.place.split(',')[0]}"
        lines.append(words)
    return lines


def report_pdf(
    reports: list[Report], chart: Chart, name: str, made_on: date,
    sample: bool = False, site: str = "", style: str = "north",
    partner: Chart | None = None, layout: str = "a4", place: str = "",
    partner_place: str = "",
) -> bytes:
    """Takes one or more finished reports for the same chart. Gives a PDF.

    name is the person's name or "". made_on is the day. sample writes
    "Sample" on every page. site is the address of the website or "".
    style is "north" or "south", for all charts. partner is the chart of the
    other person in a report about two. layout is "a4", the file to keep or
    print, or "phone", a narrow file for reading on a phone. place and
    partner_place are the birth places as the buyer chose them, or "".
    """
    many = len(reports) > 1
    charts = report_charts(chart, partner)
    title = file_title(reports)
    page_layout = LAYOUTS[layout]
    details = FileDetails(
        title=title,
        subject=f"Astrology report from {BRAND}. {labels(reports)}.",
        site=site,
        sample=sample,
        footer=guidance_line(reports),
        layout=page_layout,
        parts=running_titles(reports),
        contents="contents",
    )
    people = people_of(reports, chart, name.strip(), place, partner,
                       partner_place)

    def first_page(canvas, _total):
        """Draws the cover, made smaller on the page for phones."""
        subtitle = ""
        titles = [report.title for report in reports]
        if not many:
            subtitle = reports[0].subtitle
            titles = []
        canvas.scale(page_layout.cover_scale, page_layout.cover_scale)
        paint_cover(
            canvas, page_layout.cover_height,
            PHONE_COVER if page_layout.is_narrow else A4_COVER,
            title, subtitle, titles, name.strip(), birth_lines(people),
            made_text(reports, made_on), labels(reports), COVER_NOTE, sample,
            charts["d1"], style,
        )

    def make_blocks(pages: dict) -> list[Flowable]:
        """Takes the page of each heading. Gives everything after the cover."""
        writer = Writer(many, page_layout)
        opening: list[Flowable] = []
        after_contents: list[Flowable] = []
        if many:
            writer.add(PageBreak())
            writer.report_title("Birth details", "birth")
        else:
            # A file with one report begins with the answer, right after the
            # cover. Nobody should have to turn the pages of the contents
            # first.
            opening, after_contents = opening_blocks(
                writer, reports[0], sample, site
            )
        add_birth_pages(writer, people)
        made_in = reports[0].made_in
        if many:
            add_dasha_dates(writer, people, made_in, made_on)
        else:
            add_charts(writer, reports[0], charts, style)
            add_dasha_dates(writer, people, made_in, made_on)
        for number, report in enumerate(reports, start=1):
            if many:
                writer.prefix = f"r{number}-"
                writer.add(PageBreak())
                writer.report_title(report.title, f"r{number}")
                add_answer(writer, report)
                # The note for phone readers once, for the whole file.
                add_about(writer, report, sample, site if number == 1 else "")
                add_drawing(writer, report)
                add_charts(writer, report, charts, style)
            add_chapters(writer, report, sample)
        add_glossary(writer, reports, charts)
        contents: list[Flowable] = [
            Heading("Contents", "title", "contents", 0),
            *contents_blocks(writer.contents, pages, page_layout),
        ]
        if many:
            return contents + writer.blocks
        return (join_opening(opening, contents, after_contents, page_layout)
                + writer.blocks)

    with pdf_lock:
        return make_file(details, first_page, make_blocks)
