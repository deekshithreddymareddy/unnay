"""The PDF of a free kundli: a few pages to print or keep.

It is made from the same dict as the web page, kundli_view. A part whose key is
missing is left out.
"""

from datetime import date

from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import Flowable, KeepTogether, Spacer, Table

from .blocks import (
    Box, BoxRow, Heading, Picture, bold, note_box, plain, planet_picture, rich_text,
    side_by_side, table_blocks, table_look, text,
)
from .chapters import mantra_blocks
from .chart_art import draw_chart, draw_points
from .graphics import legend
from .look import (
    BODY, BOLD, CREAM, DEEP, HEADING, INK, LINE, MARIGOLD, MUTED, NOW,
    ON_DEEP, PALE, PAPER, RED, TITLE, WHITE, can_print, colour, pdf_lock,
    printable, printed_planet, styles,
)
from .pages import (
    BRAND, PAGE_HEIGHT, PAGE_WIDTH, SIDE, TEXT_WIDTH, FileDetails,
    balanced_lines, fitting_size, make_file, paint_footer, paint_wall,
)

BAND = 214  # height of the dark band at the top of the first page
FACTS = 74  # height of the marigold strip below it
FIRST_CHART = 388  # width of the birth chart on the first page
SPACE = 22  # between two columns

HOW = (
    ("Planets", "Swiss Ephemeris, a precise astronomy library."),
    ("Zodiac", "Sidereal, with Lahiri ayanamsa."),
    ("Houses", "Whole sign, so the rising sign is the whole 1st house."),
    ("Dasha", "Vimshottari, with a year of 365.25 days."),
    ("Rahu and Ketu", "The mean node. They rule no sign."),
)
DISCLAIMER = (
    "Everything in this file is calculated by fixed rules. No AI is used. "
    "Astrology is a tradition, not a science. Use it for reflection, not for "
    "major decisions."
)

REMEDIES_FIRST = (
    "For a difficult time, old books name small acts: the name of the planet, "
    "and food given away."
)
REMEDIES_LAST = (
    "This is tradition and optional, and nobody can promise a result. There "
    "is nothing to buy: no stone and no puja."
)


# --- The first page --------------------------------------------------------

def paint_fact(canvas, x, width, name, meaning, value, more) -> None:
    """Writes one of the three facts in the marigold strip."""
    top = PAGE_HEIGHT - BAND + FACTS / 2
    canvas.setFillColor(colour(INK))
    canvas.setFont(BOLD, 10)
    canvas.drawString(x, top - 18, name)
    start = x + canvas.stringWidth(name, BOLD, 10) + 5
    canvas.setFont(BODY, 10)
    canvas.drawString(start, top - 18, meaning)
    value = printable(value)
    canvas.setFont(TITLE, fitting_size(value, TITLE, 21, width - 22))
    canvas.drawString(x, top - 42, value)
    canvas.setFont(BODY, 10)
    canvas.drawString(x, top - 59, printable(more))


def paint_facts(canvas, view) -> None:
    """Draws the strip with rashi, nakshatra and lagna."""
    moon = view["moon"]
    lagna = view["lagna"]
    bottom = PAGE_HEIGHT - BAND - FACTS / 2
    canvas.setFillColor(colour(MARIGOLD))
    canvas.roundRect(SIDE, bottom, TEXT_WIDTH, FACTS, 10, fill=1, stroke=0)
    width = TEXT_WIDTH / 3
    paint_fact(canvas, SIDE + 16, width, "Rashi", "Moon sign",
               moon["rashi"], moon["sign"])
    paint_fact(canvas, SIDE + width + 16, width, "Nakshatra", "Birth star",
               moon["nakshatra"], f"Pada {moon['pada']}")
    paint_fact(canvas, SIDE + 2 * width + 16, width, "Lagna", "Rising sign",
               lagna["rashi"], f"{lagna['sign']} {lagna['degree']}")
    canvas.setStrokeColor(colour(INK))
    canvas.setLineWidth(0.4)
    for number in (1, 2):
        x = SIDE + number * width
        canvas.line(x, bottom + 12, x, bottom + FACTS - 12)


def birth_lines(birth: dict) -> list[str]:
    """Takes the birth details. Gives the lines under the title."""
    lines = [birth["born"], birth["place"]]
    if birth.get("nearest_town"):
        lines.append(
            f"Time zone taken from a nearby town, {birth['nearest_town']}"
        )
    return lines


def middle_texts(view: dict) -> list[str]:
    """Takes the view. Gives the texts inside a South Indian birth chart."""
    moon = view["moon"]
    return [
        f"{moon['rashi']} rashi", moon["nakshatra"], f"pada {moon['pada']}",
        f"{view['lagna']['rashi']} lagna",
    ]


def chart_hint(style: str) -> str:
    """Takes the chart style. Says in two lines how to read the drawing."""
    if style == "south":
        return (
            "The yellow square with the red corner is the 1st house, your "
            "lagna. Houses run clockwise from it. R marks a retrograde "
            "planet, one that appears to move backwards."
        )
    return (
        "The yellow house is the 1st house, your lagna. Houses run "
        "anticlockwise. Numbers are signs: 1 is Aries, 12 is Pisces. R marks "
        "a retrograde planet, one that appears to move backwards."
    )


def paint_first_page(canvas, view, birth, details, style, total) -> None:
    """Draws the whole first page: title, three facts and the birth chart."""
    canvas.setFillColor(colour(CREAM))
    canvas.rect(0, 0, PAGE_WIDTH, PAGE_HEIGHT, fill=1, stroke=0)
    paint_footer(canvas, details, total or 1)
    paint_wall(canvas, 0, PAGE_HEIGHT - BAND, PAGE_WIDTH, BAND)
    canvas.drawImage(printed_planet("Saturn"), 452, PAGE_HEIGHT - 128, 96, 96,
                     mask="auto")
    canvas.drawImage(printed_planet("Moon"), 404, PAGE_HEIGHT - 66, 34, 34,
                     mask="auto")
    canvas.setFillColor(colour(MARIGOLD))
    canvas.setFont(TITLE, 19)
    canvas.drawString(SIDE, PAGE_HEIGHT - 52, BRAND)
    canvas.setFillColor(colour(WHITE))
    name = birth.get("name", "")
    title = "Your kundli"
    if name and can_print(name):
        title = f"Kundli of {name}"
    canvas.setFont(TITLE, fitting_size(title, TITLE, 34, 340))
    canvas.drawString(SIDE, PAGE_HEIGHT - 98, title)
    y = PAGE_HEIGHT - 120
    canvas.setFillColor(colour(ON_DEEP))
    for line in birth_lines(birth):
        line = printable(line)
        canvas.setFont(BODY, fitting_size(line, BODY, 12, 380))
        canvas.drawString(SIDE, y, line)
        y -= 16
    paint_facts(canvas, view)

    top = PAGE_HEIGHT - BAND - FACTS / 2 - 40
    centre = PAGE_WIDTH / 2
    canvas.setFillColor(colour(INK))
    canvas.setFillColor(colour(DEEP))
    canvas.setFont(HEADING, 17)
    canvas.drawCentredString(centre, top, "Birth chart (D1 Rashi)")
    bottom = top - 16 - FIRST_CHART
    draw_chart(
        canvas, centre - FIRST_CHART / 2, bottom, FIRST_CHART, view["d1"],
        style=style, middle=middle_texts(view),
    )
    canvas.setFillColor(colour(MUTED))
    canvas.setFont(BODY, 9.5)
    y = bottom - 20
    for line in balanced_lines(chart_hint(style), BODY, 9.5, 420):
        canvas.drawCentredString(centre, y, line)
        y -= 13.5



# --- The other pages -------------------------------------------------------

def heading(words: str, key: str) -> Heading:
    """Takes the words and a short name. Gives a heading with a bookmark."""
    return Heading(words, "heading", key, 0)


def planet_blocks(view: dict) -> list[Flowable]:
    """Gives the table with the lagna and the nine planets."""
    lines = [[
        "", text("Planet", "head cell"), text("Sign", "head cell"),
        text("Degree", "head cell"), text("Nakshatra", "head cell"),
        text("Pada", "right head cell"), text("House", "right head cell"),
    ]]
    for item in [view["lagna"], *view["planets"]]:
        name = bold(item["name"])
        if item["retrograde"]:
            name += f' <font name="{BOLD}" color="{RED}">R</font>'
        if item["indian_name"] and item["indian_name"] != item["name"]:
            name += f' <font color="{MUTED}">{plain(item["indian_name"])}'
            name += "</font>"
        picture = ""
        if item["name"] != "Lagna":
            picture = planet_picture(item["name"], 17)
        lines.append([
            picture, rich_text(name, "cell"),
            text(f"{item['sign']} ({item['rashi']})", "cell"),
            text(item["degree"], "cell"), text(item["nakshatra"], "cell"),
            text(str(item["pada"]), "right cell"),
            text(str(item["house"]), "right cell"),
        ])
    table = Table(
        lines, colWidths=[27, 103, 122, 50, 95, 34, TEXT_WIDTH - 431]
    )
    table.setStyle(table_look(len(lines)) + [
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("RIGHTPADDING", (0, 0), (-2, -1), 4),
        ("BACKGROUND", (0, 1), (-1, 1), colour(PALE)),
    ])
    table.spaceAfter = 14
    return [heading("Planet positions", "planets"), table]


def paint_small_chart(canvas, width, height, drawing, style, middle) -> None:
    """Draws a chart that fills its block."""
    draw_chart(canvas, 0, 0, width, drawing, style=style, middle=middle)


def divided_chart(part: dict, name: str, words: str, style: str, width: float):
    """Takes D9 or D10. Gives its title, drawing and lagna as blocks."""
    middle = [name.split(" ")[0], f"{part['lagna_rashi']} lagna"]
    picture = Picture(
        width, paint_small_chart, part["drawing"], style, middle, width=width
    )
    picture.spaceAfter = 6
    lagna = (
        f"{bold('Lagna:')} {plain(part['lagna_rashi'])} "
        f"({plain(part['lagna_sign'])})"
    )
    return [text(name, "small heading"), picture, rich_text(lagna, "boxed"),
            text(words, "note")]


def divided_blocks(view: dict, style: str) -> list[Flowable]:
    """Gives the D9 and D10 charts next to each other."""
    width = (TEXT_WIDTH - SPACE) / 2
    charts = []
    if view.get("d9"):
        charts.append(divided_chart(
            view["d9"], "Navamsa (D9)",
            "Read for marriage and for how strong each planet really is.",
            style, width,
        ))
    if view.get("d10"):
        charts.append(divided_chart(
            view["d10"], "Dashamsa (D10)", "Read for work and public life.",
            style, width,
        ))
    if not charts:
        return []
    if len(charts) == 1:
        charts.append([])
    note = text(
        "Both are read together with the birth chart, not instead of it. "
        "The D9 lagna changes about every 13 minutes and the D10 lagna about "
        "every 12, so they are only as good as the birth time.", "note",
    )
    return [KeepTogether([
        heading("Divided charts", "divided"),
        side_by_side(charts[0], charts[1], width, TEXT_WIDTH, SPACE),
        Spacer(1, 4), note,
    ])]


def panchang_blocks(view: dict) -> list[Flowable]:
    """Gives the birth panchang, four parts in a row."""
    parts = view.get("panchang")
    if not parts:
        return []
    lines = []
    row = []
    for part in parts:
        row.append([
            text(part["name"], "note"), text(part["value"], "small value"),
            text(part["note"], "small note"),
        ])
        if len(row) == 4:
            lines.append(row)
            row = []
    if row:
        while len(row) < 4:
            row.append("")
        lines.append(row)
    table = Table(lines, colWidths=[TEXT_WIDTH / 4] * 4)
    table.setStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 11),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
        ("INNERGRID", (0, 0), (-1, -1), 0.6, colour(LINE)),
        ("BOX", (0, 0), (-1, -1), 0.6, colour(LINE)),
    ])
    table.spaceAfter = 5
    note = text(
        "The Hindu calendar at the moment of birth. Its day runs from sunrise "
        "to sunrise.", "note",
    )
    return [KeepTogether([
        heading("Birth panchang", "panchang"), table, note
    ])]


def paint_now(canvas, width, height, periods) -> None:
    """Draws the maroon strip with the two or three running periods."""
    canvas.setFillColor(colour(DEEP))
    canvas.roundRect(0, 0, width, height, 9, fill=1, stroke=0)
    step = width / len(periods)
    for number, (name, period) in enumerate(periods):
        x = number * step + 12
        canvas.drawImage(
            printed_planet(period["lord"]), x, height / 2 - 16, 32, 32,
            mask="auto",
        )
        x += 41
        canvas.setFillColor(colour(ON_DEEP))
        canvas.setFont(BODY, 9.5)
        canvas.drawString(x, height - 18, name)
        canvas.setFillColor(colour(MARIGOLD))
        canvas.setFont(TITLE, 16)
        canvas.drawString(x, height - 35, period["lord"])
        canvas.setFillColor(colour(WHITE))
        canvas.setFont(BODY, 9.5)
        canvas.drawString(x, height - 49, f"until {period['end']}")


def period_list(title: str, periods: list[dict], width: float) -> list:
    """Takes dasha periods. Gives a small table, the running one marked."""
    lines = []
    look = [
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("LEFTPADDING", (0, 0), (0, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (1, 0), (1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, colour(LINE)),
    ]
    for number, period in enumerate(periods):
        dates = plain(f"{period['start']} to {period['end']}")
        if period["current"]:
            look.append(
                ("BACKGROUND", (0, number), (-1, number), colour(NOW))
            )
        lines.append([
            rich_text(bold(period["lord"]), "tiny cell"),
            rich_text(dates, "right tiny cell"),
        ])
    table = Table(lines, colWidths=[40, width - 40])
    table.setStyle(look)
    return [text(title, "column heading"), table]


def three_columns(columns: list[list[Flowable]], space: float) -> Table:
    """Takes up to three lists of blocks. Gives them next to each other."""
    width = (TEXT_WIDTH - 2 * space) / 3
    while len(columns) < 3:
        columns.append([])
    table = Table([columns], colWidths=[width + space, width + space, width])
    table.setStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), space),
        ("RIGHTPADDING", (2, 0), (2, 0), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ])
    return table


def dasha_blocks(view: dict) -> list[Flowable]:
    """Gives the running periods, and the three levels as lists."""
    dasha = view["dasha"]
    space = 10
    width = (TEXT_WIDTH - 2 * space) / 3
    columns = [period_list("Mahadashas", dasha["rows"], width)]
    running = []
    for row in dasha["rows"]:
        if row["current"]:
            running = row["antardashas"]
    if running:
        columns.append(period_list(
            f"In the {dasha['maha']['lord']} mahadasha", running, width
        ))
    pratyantars = dasha.get("pratyantars") or []
    if pratyantars:
        columns.append(period_list(
            f"In the {dasha['antar']['lord']} antardasha", pratyantars,
            width,
        ))

    blocks: list[Flowable] = [heading("Dasha periods", "dasha")]
    if dasha.get("maha"):
        periods = [("Mahadasha now", dasha["maha"]),
                   ("Antardasha now", dasha["antar"])]
        for period in pratyantars:
            if period["current"]:
                periods.append(("Pratyantardasha now", period))
        strip = Picture(60, paint_now, periods)
        strip.spaceAfter = 14
        blocks.append(strip)
    table = three_columns(columns, space)
    table.spaceAfter = 8
    blocks.append(table)
    blocks.append(text(
        "Vimshottari dasha. A mahadasha is split into nine antardashas, and "
        "each of these into nine pratyantardashas.", "note",
    ))
    return [KeepTogether(blocks)]


def paint_points(canvas, width, height, squares, total, style) -> None:
    """Draws the ashtakavarga points so that they fill their block."""
    draw_points(canvas, 0, 0, width, squares, total, style)


def ashtakavarga_blocks(view: dict, style: str) -> list[Flowable]:
    """Gives the total points of the twelve signs and what they mean."""
    part = view.get("ashtakavarga")
    if not part:
        return []
    width = 178  # so that Kala Sarpa has room on the same page
    notes_width = TEXT_WIDTH - width - SPACE
    picture = Picture(
        width, paint_points, part["squares"], part["total"], style,
        width=width,
    )
    notes = [
        text(part.get("note", "Each sign gets points from the seven planets "
                      "and the lagna. All charts have 337 points in total."),
             "boxed"),
        Spacer(1, 4),
        legend([("points-strong", "30 or more: strong")], notes_width),
        legend([("points-average", "25 to 29: average")], notes_width),
        legend([("points-low", "Under 25: needs more effort")], notes_width),
        text("This total of the seven tables is called sarvashtakavarga.",
             "note"),
    ]
    row = side_by_side([picture], notes, width, TEXT_WIDTH, SPACE)
    row.spaceAfter = 8
    return [
        KeepTogether([
            heading("Ashtakavarga points", "ashtakavarga"),
            row,
            text(part["levels_note"], "note"),
            text(part["tables_note"], "note"),
        ]),
        Spacer(1, 7),
        *planet_points_blocks(part),
    ]


def planet_points_blocks(part: dict) -> list[Flowable]:
    """Takes the ashtakavarga part. Gives the seven tables."""
    names = part.get("planet_names")
    if not names:
        return []
    rows = []
    for square in part["squares"]:
        cells = [f"{square['sign']}, house {square['house']}"]
        for points in square["by_planet"]:
            cells.append(str(points))
        cells.append(str(square["points"]))
        rows.append(cells)
    totals = ["All signs"]
    for points in part["planet_totals"]:
        totals.append(str(points))
    totals.append(str(part["total"]))
    rows.append(totals)
    return table_blocks(
        ["Sign", *names, "All"], rows, TEXT_WIDTH, strong_rows=[len(rows) - 1]
    )


def stays_text(phase: dict) -> str:
    """Takes one phase of a Sade Sati. Gives its dates, one per line.

    Dates that were over before the birth are left out.
    """
    lines = []
    for stay in phase["stays"]:
        if stay["before_birth"]:
            continue
        line = plain(f"{stay['start']} to {stay['end']}")
        if stay["current"]:
            line = f"<b>{line} (now)</b>"
        lines.append(line)
    if not lines:
        return "Before birth"
    return "<br/>".join(lines)


def sade_sati_blocks(view: dict) -> list[Flowable]:
    """Gives every Sade Sati of the life with the dates of its phases."""
    part = view.get("sade_sati")
    if not part:
        return []
    blocks: list[Flowable] = [
        heading("Sade Sati", "sade-sati"),
        result_line(part["result"], part["now_text"]),
    ]
    cycles = part["cycles"]
    if cycles:
        head = [text("Years", "head cell")]
        for phase in cycles[0]["phases"]:
            head.append(text(phase["phase"], "head cell"))
        while len(head) < 4:
            head.append("")
        lines = [head]
        running = []
        for number, cycle in enumerate(cycles):
            row = [rich_text(bold(cycle["years"]), "tiny cell")]
            for phase in cycle["phases"]:
                row.append(rich_text(stays_text(phase), "tiny cell"))
            while len(row) < 4:
                row.append("")
            lines.append(row)
            if cycle["state"] == "now":
                running.append(number)
        table = Table(
            lines, colWidths=[82] + [(TEXT_WIDTH - 82) / 3] * 3
        )
        table.setStyle(table_look(len(lines), running))
        table.spaceAfter = 7
        blocks.append(table)
    blocks.append(text(part["note"], "note"))
    return [KeepTogether(blocks)]


def result_line(result: str, words: str) -> Table:
    """Takes a short result and a sentence. Gives them next to each other."""
    result = printable(result)
    style = styles()["result"]
    width = stringWidth(result, style.fontName, style.fontSize) + 22
    width = min(width, 190)
    label = Box([text(result, "result")], MARIGOLD, padding=7)
    table = side_by_side(
        [label], [text(words, "boxed")], width, TEXT_WIDTH, 14, "MIDDLE"
    )
    table.spaceAfter = 10
    return table


def kala_sarpa_blocks(view: dict) -> list[Flowable]:
    """Gives the result of the Kala Sarpa check."""
    part = view.get("kala_sarpa")
    if not part:
        return []
    return [KeepTogether([
        heading("Kala Sarpa", "kala-sarpa"),
        result_line(part["result"], part["meaning"]),
        text(part["note"], "note"),
        text(part["rules_differ"], "note"),
    ])]


def remedy_card(item: dict, width: float) -> Box:
    """Takes one remedy of the free kundli. Gives its card."""
    inside = width - 24
    head = side_by_side(
        [planet_picture(item["planet"], 26)],
        [text(item["planet"], "small heading")], 26, inside, space=9,
        align="MIDDLE",
    )
    head.spaceAfter = 4
    return Box([
        head,
        text(item["why"], "boxed"),
        *mantra_blocks(item["mantra"], inside),
        rich_text(f"{bold('Say')} {plain(item['say'])}", "boxed"),
        rich_text(f"{bold('Give')} {plain(item['give'])}", "boxed"),
    ], PALE)


def remedy_blocks(view: dict) -> list[Flowable]:
    """Gives the one or two simple remedies of the free kundli."""
    items = view.get("remedies")
    if not items:
        return []
    if len(items) == 2:
        half = (TEXT_WIDTH - SPACE) / 2
        cards = BoxRow(*[remedy_card(item, half) for item in items],
                       space=SPACE)
    else:
        cards = remedy_card(items[0], TEXT_WIDTH)
    return [KeepTogether([
        heading("Simple remedies", "remedies"),
        text(REMEDIES_FIRST, "text"),
        cards,
        text(REMEDIES_LAST, "note"),
    ])]


def how_blocks() -> list[Flowable]:
    """Gives the box that says how everything was calculated."""
    lines = [
        rich_text(f"{bold(name + ':')} {plain(words)}", "how")
        for name, words in HOW
    ]
    inside = TEXT_WIDTH - 24
    box = Box([
        text("How it was calculated", "small heading"),
        side_by_side(lines[:3], lines[3:], inside * 0.52, inside, 8),
    ], PAPER)
    return [Spacer(1, 8), KeepTogether([
        box, text(DISCLAIMER, "note")
    ])]


def kundli_pdf(
    view: dict, birth: dict, made_on: date, style: str = "north",
    site: str = "",
) -> bytes:
    """Takes the dict from kundli_view and the birth details. Gives a PDF.

    style is "north" or "south". site is the address of the website or "".
    """
    details = FileDetails(
        title="Kundli", subject=f"A birth chart calculated by {BRAND}.",
        site=site, footer=f"Made on {made_on.day} {made_on:%B %Y}",
    )

    def first_page(canvas, total):
        """Draws the page with the birth chart."""
        paint_first_page(canvas, view, birth, details, style, total)

    def make_blocks(_pages: dict) -> list[Flowable]:
        """Gives everything after the first page."""
        blocks: list[Flowable] = []
        blocks.extend(planet_blocks(view))
        blocks.extend(divided_blocks(view, style))
        if view.get("warnings"):
            # Here it has room. At the top it would add a page to the file.
            blocks.append(
                note_box("Check your birth time", list(view["warnings"]))
            )
        blocks.extend(panchang_blocks(view))
        blocks.extend(dasha_blocks(view))
        # Here it fills the page. At the end it would need one of its own.
        blocks.extend(how_blocks())
        blocks.extend(ashtakavarga_blocks(view, style))
        blocks.extend(kala_sarpa_blocks(view))
        blocks.extend(sade_sati_blocks(view))
        blocks.extend(remedy_blocks(view))
        return blocks

    with pdf_lock:
        return make_file(details, first_page, make_blocks)
