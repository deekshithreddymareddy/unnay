"""The pages of a paid report that every printed kundli opens with: the birth
details, the birth star and panchang, the places of the planets and the dates
of the mahadashas.

All of it is calculated from the chart. Nothing here explains or predicts.
"""

from dataclasses import dataclass
from datetime import date, datetime, time

from reportlab.platypus import Flowable, Spacer, Table

from vama import Chart
from vama.constants import RASHIS, SIGN_LORDS
from vama.dasha import exact_date
from vama.matching import GANA_WORDS, moon_place
from vama.zodiac import format_degree

from ..kundli_view import age_at, clock_text, panchang_view
from .blocks import (
    Picture, bold, plain, planet_picture, rich_text, side_by_side, table_look,
    text,
)
from .flow import splits_anywhere
from .look import (
    BODY, BOLD, DEEP, HEADING, INK, LINE, MARIGOLD, MUTED, PALE, RED, colour,
    printable, printed_planet, printed_sign,
)
from .pages import fitting_size

TILE_HEIGHT = 84
TILE_SPACE = 8
COLUMN_SPACE = 14
# A mahadasha that begins at this age or later is left out.
LAST_AGE = 100
PLANETS_NOTE = "R marks a retrograde planet."
STARS_NOTE = " The number after a nakshatra is its pada."
# tests/test_many_charts.py makes this comparison again.
CHECKED_NOTE = (
    " Positions from Swiss Ephemeris with the Lahiri ayanamsa. For 400 random "
    "births we compared the signs, the D9 and D10 charts, the ashtakavarga "
    "points and the mahadasha dates with PyJHora, a program of others, and "
    "found no difference."
)
RETROGRADE = f' <font name="{BOLD}" color="{RED}">R</font>'
HOUSE_WIDTH = 36  # of the column with the house
NARROW = 420  # a text column narrower than this is that of a phone
DASHA_NOTE = (
    "Vimshottari dasha, with a year of 365.25 days. The first period had "
    "already begun before the birth, so only the rest of it is shown."
)


@dataclass(frozen=True)
class Person:
    """One person of a report: what the report calls them, the chart, the
    name and the birth place as typed. name and place may be ""."""
    called: str  # such as "You" or "The bride"
    chart: Chart
    name: str = ""
    place: str = ""

    @property
    def born(self) -> str:
        """Gives the birth in words, such as "1 June 1995, 2:30 PM"."""
        moment = self.chart.local_time
        return f"{moment.day} {moment:%B %Y}, {clock_text(moment)}"


def degrees_text(degrees: float, names: str) -> str:
    """Takes a latitude and "NS", or a longitude and "EW". Gives "17.38° N"."""
    side = names[0] if degrees >= 0 else names[1]
    return f"{abs(degrees):.2f}° {side}"


def zone_text(moment: datetime) -> str:
    """Takes the birth. Gives how far its clock was from UTC, "UTC+5:30"."""
    minutes = round(moment.utcoffset().total_seconds() / 60)
    sign = "+" if minutes >= 0 else "-"
    hours, minutes = divmod(abs(minutes), 60)
    return f"UTC{sign}{hours}:{minutes:02d}"


# --- What stands in the tables ---------------------------------------------

def person_rows(
    person: Person, is_short: bool = False
) -> list[tuple[str, str]]:
    """Takes a person. Gives the names and values of the birth details, with
    is_short in fewer rows."""
    chart = person.chart
    moment = chart.local_time
    parts = {part["name"]: part for part in panchang_view(chart)}
    rows = []
    if person.name:
        rows.append(("Name", person.name))
    rows.append(("Birth date", f"{moment.day} {moment:%B %Y}"))
    rows.append(("Weekday", f"{moment:%A}"))
    rows.append(("Birth time", clock_text(moment)))
    if person.place:
        rows.append(("Birth place", person.place))
    north = degrees_text(chart.latitude, "NS")
    east = degrees_text(chart.longitude, "EW")
    sunrise = parts["Sunrise"]["value"]
    sunset = parts["Sunset"]["value"]
    if is_short:
        rows.append(("Coordinates", f"{north}, {east}"))
        rows.append(("Time zone", zone_text(moment)))
        rows.append(("Sunrise and sunset", f"{sunrise}, {sunset}"))
    else:
        rows.extend([
            ("Latitude", north), ("Longitude", east),
            ("Time zone", zone_text(moment)),
            ("Sunrise", sunrise), ("Sunset", sunset),
        ])
    rows.append(("Ayanamsa", f"Lahiri, {format_degree(chart.ayanamsha)}"))
    return rows


def star_rows(person: Person) -> list[tuple[str, str]]:
    """Takes a person. Gives the birth star and the panchang of the birth."""
    chart = person.chart
    moon = chart.planets["Moon"].point
    lagna = chart.lagna.point
    place = moon_place(chart)
    parts = {part["name"]: part["value"] for part in panchang_view(chart)}
    return [
        ("Lagna", f"{lagna.rashi} ({lagna.sign})"),
        ("Lagna lord", SIGN_LORDS[lagna.sign_index]),
        ("Rashi", f"{moon.rashi} ({moon.sign})"),
        ("Rashi lord", SIGN_LORDS[moon.sign_index]),
        ("Nakshatra", f"{moon.nakshatra}, pada {moon.pada}"),
        ("Nakshatra lord", moon.nakshatra_lord),
        ("Tithi", f"{parts['Tithi']}, {parts['Paksha']} paksha"),
        ("Yoga", parts["Yoga"]),
        ("Karana", parts["Karana"]),
        ("Gana", f"{place.gana} ({GANA_WORDS[place.gana]})"),
        ("Yoni and nadi", f"{place.yoni}, {place.nadi}"),
    ]


def words_used() -> str:
    """Gives the hard words of these pages, for the list of words."""
    return (
        "Lagna, rashi, nakshatra, pada, tithi, karana, gana, yoni, nadi, "
        "ayanamsa, mahadasha, retrograde, panchang"
    )


# --- The blocks ------------------------------------------------------------

def details_table(
    titles: list[str], rows: list[tuple[str, ...]], width: float
) -> Table:
    """Takes the words of the head and the rows. Gives a table with a name
    and one or two values in each row."""
    share = 0.38 if len(titles) == 1 else 0.28
    if len(titles) == 1:
        lines = [[text(titles[0], "head cell"), ""]]
    else:
        lines = [["", *(text(title, "head cell") for title in titles)]]
    for name, *values in rows:
        lines.append([
            rich_text(bold(name), "cell"),
            *(text(value, "cell") for value in values),
        ])
    rest = width * (1 - share) / (len(lines[0]) - 1)
    table = Table(
        lines, colWidths=[width * share] + [rest] * (len(lines[0]) - 1),
        repeatRows=1,
    )
    look = table_look(len(lines))
    if len(titles) == 1:
        look.append(("SPAN", (0, 0), (-1, 0)))
    table.setStyle(look)
    table.spaceAfter = 11
    splits_anywhere(table, len(lines))
    return table


def joined_rows(first: list, second: list) -> list[tuple[str, str, str]]:
    """Takes the rows of two people. Gives them with two values each."""
    others = dict(second)
    rows = []
    for name, value in first:
        rows.append((name, value, others.pop(name, "")))
    for name, value in others.items():
        rows.append((name, "", value))
    return [row for row in rows if row[0] != "Name"]


def details_blocks(
    people: list[Person], width: float, is_narrow: bool
) -> list[Flowable]:
    """Gives the tables with the birth details of one person or of two."""
    titles = ("Date and place", "Birth star and panchang")
    if len(people) == 1:
        half = width if is_narrow else (width - COLUMN_SPACE) / 2
        tables = [
            details_table([titles[0]], person_rows(people[0]), half),
            details_table([titles[1]], star_rows(people[0]), half),
        ]
        if is_narrow:
            return tables
        row = side_by_side(
            tables[:1], tables[1:], half, width, COLUMN_SPACE
        )
        row.spaceAfter = 6
        return [row]
    names = [person.name or person.called for person in people]
    first, second = people
    return [
        details_table(names, joined_rows(
            person_rows(first, True), person_rows(second, True)
        ), width),
        details_table(names, joined_rows(
            star_rows(first), star_rows(second)
        ), width),
    ]


def paint_tiles(canvas, width, height, chart) -> None:
    """Draws the three facts that people know by heart, each in a tile."""
    moon = chart.planets["Moon"].point
    lagna = chart.lagna.point
    tiles = (
        ("Rashi", RASHIS[moon.sign_index], moon.sign,
         printed_sign(moon.sign_index, DEEP)),
        ("Nakshatra", moon.nakshatra, f"Pada {moon.pada}",
         printed_planet("Moon")),
        ("Lagna", RASHIS[lagna.sign_index], lagna.sign,
         printed_sign(lagna.sign_index, DEEP)),
    )
    wide = (width - 2 * TILE_SPACE) / 3
    for number, (name, value, more, picture) in enumerate(tiles):
        left = number * (wide + TILE_SPACE)
        middle = left + wide / 2
        canvas.setFillColor(colour(PALE))
        canvas.setStrokeColor(colour(MARIGOLD))
        canvas.setLineWidth(1)
        canvas.roundRect(left, 0, wide, height, 8, fill=1, stroke=1)
        canvas.drawImage(
            picture, middle - 12, height - 32, 24, 24, mask="auto"
        )
        for words, font, size, code, base in (
            (name, BODY, 9.5, MUTED, 40), (value, HEADING, 15, DEEP, 23),
            (more, BODY, 9.5, INK, 9),
        ):
            words = printable(words)
            canvas.setFillColor(colour(code))
            canvas.setFont(font, fitting_size(words, font, size, wide - 8))
            canvas.drawCentredString(middle, base, words)


def tiles(chart: Chart) -> Picture:
    """Takes a chart. Gives the row with rashi, nakshatra and lagna."""
    picture = Picture(TILE_HEIGHT, paint_tiles, chart)
    picture.spaceAfter = 12
    return picture


def planet_row(items: list, style: str, with_stars: bool) -> list:
    """Takes the same planet, or the lagna, in one chart or in two. Gives
    the cells of its row: picture, name, and in each chart the sign, the
    nakshatra if asked, and the house."""
    name = bold(items[0].name)
    # The nodes go backwards in every chart, the others in some.
    if all(item.retrograde for item in items):
        name += RETROGRADE
    picture = ""
    if items[0].name != "Lagna":
        picture = planet_picture(items[0].name, 15)
    row = [picture, rich_text(name, "cell")]
    for item in items:
        point = item.point
        degree = format_degree(point.degree_in_sign)[:6]
        sign = plain(f"{point.sign} {degree}")
        if item.retrograde and not all(other.retrograde for other in items):
            sign += RETROGRADE
        row.append(rich_text(sign, style))
        if with_stars:
            row.append(text(f"{point.nakshatra} {point.pada}", style))
        row.append(text(str(item.house), "right cell"))
    return row


def planets_table(people: list[Person], width: float) -> Table:
    """Takes one person or two. Gives the table with the lagna and the nine
    planets, for two people next to each other.

    On a phone the table for two has no room for the nakshatras.
    """
    is_pair = len(people) > 1
    with_stars = not is_pair or width >= NARROW
    style = "tiny cell" if is_pair else "cell"
    titles = [text("Sign and degree", "head cell")]
    if with_stars:
        titles.append(text("Nakshatra", "head cell"))
    titles.append(text("House", "right head cell"))
    step = len(titles)

    lines: list[list] = []
    if is_pair:
        lines.append(["", ""])
        for person in people:
            name = text(person.name or person.called, "head cell")
            lines[0].extend([name] + [""] * (step - 1))
    lines.append(["", text("Planet", "head cell"), *titles * len(people)])
    heads = len(lines)
    places = [[person.chart.lagna, *person.chart.planets.values()]
              for person in people]
    for items in zip(*places):
        lines.append(planet_row(list(items), style, with_stars))

    first = 54 if is_pair else 0.27 * (width - 62)
    rest = (width - 24 - first) / len(people) - HOUSE_WIDTH
    shares = (0.5, 0.5) if with_stars else (1,)
    widths = [24, first]
    for _person in people:
        widths.extend([*(rest * share for share in shares), HOUSE_WIDTH])
    table = Table(lines, colWidths=widths, repeatRows=heads)
    look = table_look(len(lines), heads=heads)
    look.extend([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (1, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-2, -1), 2),
        ("BACKGROUND", (0, heads), (-1, heads), colour(PALE)),
    ])
    if is_pair:
        second = 2 + step
        look.extend([
            ("SPAN", (2, 0), (second - 1, 0)), ("SPAN", (second, 0), (-1, 0)),
            ("RIGHTPADDING", (second - 1, 0), (second - 1, -1), 6),
            ("LINEBEFORE", (second, 0), (second, -1), 0.8, colour(LINE)),
        ])
    table.setStyle(look)
    table.spaceAfter = 5
    splits_anywhere(table, len(lines))
    return table


def month_of(made_in: str, made_on: date) -> tuple[date, date]:
    """Takes the month of a report ("December 2026"), or "" for an old one,
    and the day of the file. Gives the first and the last moment to mark."""
    if not made_in:
        return made_on, made_on
    first = datetime.strptime(made_in, "%B %Y").date()
    following = date(first.year + first.month // 12, first.month % 12 + 1, 1)
    return first, following


def dasha_table(
    chart: Chart, first: date, last: date, width: float, title: str = ""
) -> Table:
    """Takes a chart and the time to mark. Gives the table with the
    mahadashas, and marks the one or two that run in that time.

    With a title, the narrow table for one of two people. It has no ages.
    """
    zone = chart.local_time.tzinfo
    begin = datetime.combine(first, time(0), zone)
    end = datetime.combine(last, time(0), zone)
    lines = [[
        "", text(title or "Mahadasha", "head cell"),
        text("From", "head cell"), text("To", "head cell"),
    ]]
    if not title:
        lines[0].append(text("Age", "right head cell"))
    marked = []
    for period in chart.dasha.mahadashas:
        age = age_at(chart, period.start)
        if age >= LAST_AGE:
            break
        begun = period.start < end or period.start <= begin
        if begun and period.end > begin:
            marked.append(len(lines) - 1)
        lines.append([
            planet_picture(period.lord, 15),
            rich_text(bold(period.lord), "cell"),
            text(exact_date(period.start, zone), "cell"),
            text(exact_date(period.end, zone), "cell"),
        ])
        if not title:
            ages = f"{age} to {age_at(chart, period.end)}"
            lines[-1].append(text(ages, "right cell"))
    ages_wide = 0 if title else 62
    rest = width - 24 - ages_wide
    widths = [24, rest * 0.32, rest * 0.34, rest * 0.34]
    if not title:
        widths.append(ages_wide)
    table = Table(lines, colWidths=widths, repeatRows=1)
    table.setStyle(table_look(len(lines), marked) + [
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (1, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-2, -1), 2),
    ])
    table.spaceAfter = 5
    splits_anywhere(table, len(lines))
    return table


def dasha_note(made_in: str) -> Flowable:
    """Takes the month of the report or "". Gives the line below the table."""
    when = f"in {made_in}" if made_in else "on the day of this file"
    return rich_text(
        f"{bold('Marked:')} {plain(f'the period that runs {when}.')} "
        f"{plain(DASHA_NOTE)}", "note",
    )


def whose(person: Person) -> str:
    """Takes a person. Gives "Your" or "The bride's", for a heading."""
    if person.called == "You":
        return "Your"
    return f"{person.called}'s"


def add_birth_pages(writer, people: list[Person]) -> None:
    """Adds the birth details and the places of the planets. writer is the
    Writer of report_file.py.

    Two people share the tables.
    """
    width = writer.width
    is_narrow = writer.layout.is_narrow
    if not writer.many:
        writer.heading("Birth details", "birth")
    if len(people) == 1:
        writer.add(tiles(people[0].chart))
    writer.add(*details_blocks(people, width, is_narrow))
    note = PLANETS_NOTE
    if len(people) == 1 or not is_narrow:
        note += STARS_NOTE
    note += CHECKED_NOTE
    writer.heading("Planet positions", "planets")
    writer.add(planets_table(people, width), text(note, "note"),
               Spacer(1, 6))


def add_dasha_dates(
    writer, people: list[Person], made_in: str, made_on: date
) -> None:
    """Adds the mahadashas of one person or of two. made_in is the month of
    the report or "", and made_on the day of the file."""
    width = writer.width
    first, last = month_of(made_in, made_on)
    if len(people) == 1:
        writer.heading("Mahadasha dates", "dashas")
        writer.add(dasha_table(people[0].chart, first, last, width),
                   dasha_note(made_in), Spacer(1, 6))
        return
    if writer.layout.is_narrow:
        for number, person in enumerate(people, start=1):
            writer.heading(
                f"{whose(person)} mahadasha dates", f"dashas-{number}"
            )
            writer.add(dasha_table(person.chart, first, last, width),
                       dasha_note(made_in), Spacer(1, 6))
        return
    half = (width - COLUMN_SPACE) / 2
    tables = []
    for person in people:
        tables.append(dasha_table(
            person.chart, first, last, half, person.name or person.called
        ))
    row = side_by_side(tables[:1], tables[1:], half, width, COLUMN_SPACE)
    row.spaceAfter = 5
    writer.heading("Mahadasha dates", "dashas")
    writer.add(row, dasha_note(made_in), Spacer(1, 6))
