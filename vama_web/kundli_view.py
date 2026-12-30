"""Turn a Chart into the values the kundli page shows."""

from datetime import datetime

from vama import Chart
from vama.ashtakavarga import MORE_EFFORT, STRONG, answer_ashtakavarga
from vama.brief import chart_brief
from vama.constants import PLANET_NAMES, RASHIS, SIGNS
from vama.dasha import exact_date, pratyantardashas
from vama.dashamsa import calculate_dashamsa
from vama.kala_sarpa import answer_kala_sarpa
from vama.matching import moon_place
from vama.navamsa import calculate_navamsa
from vama.panchang import calculate_panchang
from vama.question_dasha import answer_dasha
from vama.question_manglik import answer_manglik
from vama.question_strength import answer_strength
from vama.remedies import for_kundli
from vama.reports import find_report
from vama.reports.base import age_on
from vama.sade_sati import answer_sade_sati
from vama.time_check import ENOUGH_ROOM, Stays, check_birth_time
from vama.yogas import YOGA_TYPES, find_yogas
from vama.zodiac import format_degree

from .chart_layout import NORTH, SOUTH, arrange, border_signs
from .star_ids import star_id

SHORT_NAMES = {name: name[:2] for name in PLANET_NAMES}
# Left out of the free list of yoga names and of its count, as in the yogas
# report. A Yogakaraka is one planet, not a combination of planets. Old
# verses read Kemadruma gloomily, and a name without its meaning would only
# send people to a frightening web search; the report explains it with care.
NOT_ON_FREE_PAGE = ("yogakaraka", "kemadruma")

INDIAN_NAMES = {
    "Sun": "Surya", "Moon": "Chandra", "Mars": "Mangal", "Mercury": "Budh",
    "Jupiter": "Guru", "Venus": "Shukra", "Saturn": "Shani", "Rahu": "Rahu",
    "Ketu": "Ketu",
}


def _item(
    name: str, sign_index: int, house: int, retrograde: bool, degree: str = ""
) -> dict:
    """Takes one planet of a chart. Gives what a chart drawing needs."""
    title = f"{name}: {SIGNS[sign_index]}"
    if degree:
        title = f"{title} {degree}"
    title = f"{title}, house {house}"
    if retrograde:
        title = f"{title}, retrograde"
    return {
        "name": name, "sign_index": sign_index, "house": house,
        "retrograde": retrograde, "title": title,
    }


def _drawn(region, items: list[dict]) -> list[dict]:
    """Takes a house and its planets. Gives where and how large to draw them."""
    drawn = []
    for item, cell in zip(items, arrange(region, len(items))):
        drawn.append({
            "name": item["name"],
            "short": SHORT_NAMES[item["name"]],
            "retrograde": item["retrograde"],
            "title": item["title"],
            "x": cell.x,
            "y": round(cell.y + cell.picture / 2, 2),
            "size": cell.picture,
            "text_y": round(cell.y + cell.height - 1, 2),
            "font": cell.font,
            # The whole cell can be tapped, not only the picture.
            "left": round(cell.x - cell.width / 2, 2),
            "top": cell.y,
            "width": cell.width,
            "height": round(cell.height, 2),
        })
    return drawn


def north_chart(lagna_sign: int, items: list[dict]) -> list[dict]:
    """Takes the lagna sign and planets. Gives the 12 North Indian houses."""
    houses = []
    for number, region in NORTH.items():
        inside = [item for item in items if item["house"] == number]
        houses.append({
            "points": " ".join(f"{x},{y}" for x, y in region.polygon),
            "is_lagna": number == 1,
            "label": region.label,
            "sign_number": (lagna_sign + number - 1) % 12 + 1,
            "planets": _drawn(region, inside),
        })
    return houses


def south_chart(lagna_sign: int, items: list[dict]) -> list[dict]:
    """Takes the lagna sign and planets. Gives the 12 South Indian squares."""
    squares = []
    for sign_index, region in SOUTH.items():
        inside = [item for item in items if item["sign_index"] == sign_index]
        x, y = region.polygon[0]
        squares.append({
            "x": x,
            "y": y,
            "sign": SIGNS[sign_index],
            "is_lagna": sign_index == lagna_sign,
            "label": region.label,
            "planets": _drawn(region, inside),
        })
    return squares


def _drawing(lagna_sign: int, items: list[dict]) -> dict:
    """Takes one chart's lagna and planets. Gives both styles and the border."""
    return {
        "north": north_chart(lagna_sign, items),
        "south": south_chart(lagna_sign, items),
        "border": border_signs(lagna_sign),
    }


def d1_drawing(chart: Chart) -> dict:
    """Takes a chart. Gives the drawings of the birth chart (D1)."""
    items = []
    for p in chart.planets.values():
        degree = format_degree(p.point.degree_in_sign)[:6]
        items.append(_item(
            p.name, p.point.sign_index, p.house, p.retrograde, degree
        ))
    return _drawing(chart.lagna.point.sign_index, items)


def _divided_view(divided) -> dict:
    """Takes a D9 or D10 chart. Gives its drawings and the facts as text."""
    items = []
    rows = []
    for p in divided.planets:
        items.append(_item(p.name, p.sign_index, p.house, p.retrograde))
        rows.append({
            "name": p.name,
            "sign": SIGNS[p.sign_index],
            "house": p.house,
        })
    lagna = divided.lagna_sign_index
    return {
        "drawing": _drawing(lagna, items),
        "lagna_sign": SIGNS[lagna],
        "lagna_rashi": RASHIS[lagna],
        "rows": rows,
    }


def d9_view(chart: Chart) -> dict:
    """Takes a chart. Gives the D9 (Navamsa) drawings and facts."""
    return _divided_view(calculate_navamsa(chart))


def d10_view(chart: Chart) -> dict:
    """Takes a chart. Gives the D10 (Dashamsa) drawings and facts."""
    return _divided_view(calculate_dashamsa(chart))


def birth_chart_view(chart: Chart, name: str) -> dict:
    """Takes a chart and a title. Gives the D1 drawing for a paid report."""
    lagna = chart.lagna.point
    return {
        "name": name,
        "drawing": d1_drawing(chart),
        "lagna": f"{lagna.rashi} ({lagna.sign})",
        "middle": [f"{chart.rashi} rashi", f"{lagna.rashi} lagna"],
        "look": "",
    }


def divided_chart_view(view: dict, name: str, short: str, look: str) -> dict:
    """Takes a divisional chart from d9_view or d10_view, with its names.

    Gives the drawing for a paid report. look is its style: "d9" or "d10".
    """
    return {
        "name": name,
        "drawing": view["drawing"],
        "lagna": f"{view['lagna_rashi']} ({view['lagna_sign']})",
        "middle": [short, f"{view['lagna_rashi']} lagna"],
        "look": look,
    }


def report_charts(chart: Chart, partner: Chart | None = None) -> dict:
    """Takes a chart. Gives the drawings that a paid report can show.

    A report about two people also needs the chart of the partner.
    """
    charts = {
        "d1": birth_chart_view(chart, "Your birth chart (D1)"),
        "d9": divided_chart_view(
            d9_view(chart), "Navamsa (D9), for marriage and inner strength",
            "Navamsa", "d9",
        ),
        "d10": divided_chart_view(
            d10_view(chart), "Dashamsa (D10), for work", "Dashamsa", "d10"
        ),
    }
    if partner is not None:
        charts["partner-d1"] = birth_chart_view(
            partner, "Your partner's birth chart (D1)"
        )
        charts["partner-d9"] = divided_chart_view(
            d9_view(partner), "Your partner's navamsa (D9)", "Navamsa", "d9"
        )
    return charts


def clock_text(moment: datetime | None) -> str:
    """Takes a moment with its time zone. Gives "6:04 AM".

    None means that the Sun did not rise or set on that day.
    """
    if moment is None:
        return "None that day"
    return f"{moment:%I:%M %p}".lstrip("0")


def panchang_view(chart: Chart) -> list[dict]:
    """Takes a chart. Gives the eight parts of the birth panchang as texts."""
    panchang = calculate_panchang(chart)
    day_note = panchang.weekday_indian
    if panchang.before_sunrise:
        day_note = (
            f"{panchang.weekday_indian}. Born before sunrise, so the Hindu "
            f"day is still {panchang.weekday}, not {panchang.civil_weekday}"
        )
    return [
        {"name": "Weekday", "value": panchang.weekday, "note": day_note},
        {"name": "Tithi", "value": panchang.tithi,
         "note": f"Lunar day {panchang.tithi_number} of 30"},
        {"name": "Paksha", "value": panchang.paksha,
         "note": f"The {panchang.paksha_meaning}"},
        {"name": "Nakshatra", "value": panchang.nakshatra,
         "note": f"Pada {panchang.pada}, lord {panchang.nakshatra_lord}"},
        {"name": "Yoga", "value": panchang.yoga,
         "note": f"Number {panchang.yoga_number} of 27 (the yoga of the "
                 "birth day, not a chart yoga)"},
        {"name": "Karana", "value": panchang.karana,
         "note": "Half of a tithi"},
        {"name": "Sunrise", "value": clock_text(panchang.sunrise),
         "note": "At the birth place"},
        {"name": "Sunset", "value": clock_text(panchang.sunset),
         "note": "At the birth place"},
    ]


def points_look(level: str) -> str:
    """Takes a level of ashtakavarga points. Gives its name in style.css."""
    if level == STRONG:
        return "strong"
    if level == MORE_EFFORT:
        return "low"
    return "average"


def ashtakavarga_view(chart: Chart) -> dict:
    """Takes a chart. Gives the points of each sign, for both chart styles."""
    answer = answer_ashtakavarga(chart)
    squares = []
    by_house = {}
    by_sign = {}
    for row in answer["rows"]:
        sign_index = SIGNS.index(row["sign"])
        points_by_planet = []
        for name in answer["planets"]:
            points_by_planet.append(row["by_planet"][name])
        square = {
            "sign_index": sign_index,
            "sign": row["sign"],
            "house": row["house"],
            "points": row["points"],
            "level": row["level"],
            "look": points_look(row["level"]),
            "is_lagna": row["house"] == 1,
            "by_planet": points_by_planet,
        }
        squares.append(square)
        by_house[row["house"]] = square
        by_sign[sign_index] = square

    north = []
    for number, region in NORTH.items():
        xs = [x for x, _ in region.polygon]
        ys = [y for _, y in region.polygon]
        north.append({
            "points": " ".join(f"{x},{y}" for x, y in region.polygon),
            "label": region.label,
            "x": round(sum(xs) / len(xs), 2),
            "y": round(sum(ys) / len(ys), 2),
            "square": by_house[number],
        })
    south = []
    for sign_index, region in SOUTH.items():
        x, y = region.polygon[0]
        south.append({
            "x": x, "y": y, "label": region.label,
            "square": by_sign[sign_index],
        })
    return {
        "squares": squares,
        "north": north,
        "south": south,
        "planets": [SHORT_NAMES[name] for name in answer["planets"]],
        "planet_names": answer["planets"],
        "planet_totals": list(answer["planet_totals"].values()),
        "total": answer["grand_total"],
        "note": answer["note"],
        "levels_note": answer["levels_note"],
        "tables_note": answer["tables_note"],
    }


def _position(placement) -> dict:
    """Takes a planet or the lagna. Gives the texts for its row."""
    point = placement.point
    return {
        "name": placement.name,
        "indian_name": INDIAN_NAMES.get(placement.name, ""),
        "sign": point.sign,
        "rashi": point.rashi,
        "degree": format_degree(point.degree_in_sign)[:6],
        "house": placement.house,
        "nakshatra": point.nakshatra,
        "pada": point.pada,
        "retrograde": placement.retrograde,
    }


def bar_view(scores: list[dict]) -> dict:
    """Takes the planet scores. Gives the place of each bar, from 0 to 100.

    All bars share one scale. Bars above zero start at the zero line and go
    right, bars below zero go left.
    """
    highest = 0
    lowest = 0
    for score in scores:
        highest = max(highest, score["total"])
        lowest = min(lowest, score["total"])
    # At least 1, so that there is no division by zero if all scores are 0.
    points_wide = max(highest - lowest, 1)
    zero = -lowest * 100 / points_wide

    bars = []
    for score in scores:
        width = abs(score["total"]) * 100 / points_wide
        start = zero
        if score["total"] < 0:
            start = zero - width
        bars.append({
            "name": score["name"],
            "total_text": score["total_text"],
            "x": round(start, 2),
            "width": round(width, 2),
            "below_zero": score["total"] < 0,
        })
    return {"zero": round(zero, 2), "bars": bars}


def questions_view(chart: Chart, now: datetime) -> dict:
    """Takes a chart. Gives the free answers and the paid report for each."""
    strength = answer_strength(chart)
    return {
        "dasha": answer_dasha(chart, now),
        "dasha_report": find_report("career"),
        "strength": strength,
        "strength_bars": bar_view(strength["scores"]),
        "strength_report": find_report("yogas"),
        "manglik": answer_manglik(chart),
        # The Marriage Timing Report says itself that it leaves Manglik out.
        "manglik_report": find_report("milan"),
    }


def age_at(chart: Chart, moment: datetime) -> int:
    """Takes a chart and a later moment. Gives the age in full years then."""
    zone = chart.local_time.tzinfo
    return max(0, age_on(chart.local_time.date(), moment.astimezone(zone).date()))


def dasha_view(chart: Chart, now: datetime) -> dict:
    """Takes a chart. Gives all dasha periods, with the running ones marked."""
    zone = chart.local_time.tzinfo
    running = chart.dasha.at(now)

    def row(period, current) -> dict:
        """Takes one period. Gives its lord and dates as texts."""
        return {
            "lord": period.lord,
            "start": exact_date(period.start, zone),
            "end": exact_date(period.end, zone),
            "current": period is current,
        }

    maha_now, antar_now = running or (None, None)
    pratyantars = []
    if running:
        parts = pratyantardashas(maha_now, antar_now, chart.dasha.year_days)
        for period in parts:
            entry = row(period, None)
            entry["current"] = period.contains(now)
            pratyantars.append(entry)
    rows = []
    for maha in chart.dasha.mahadashas:
        entry = row(maha, maha_now)
        entry["age_from"] = age_at(chart, maha.start)
        entry["age_to"] = age_at(chart, maha.end)
        entry["antardashas"] = []
        for antar in maha.antardashas:
            entry["antardashas"].append(row(antar, antar_now))
        rows.append(entry)
    return {
        "pratyantars": pratyantars,
        "maha": row(maha_now, maha_now) if running else None,
        "antar": row(antar_now, antar_now) if running else None,
        "rows": rows,
    }


def chart_yogas_view(chart: Chart) -> dict:
    """Takes a chart. Gives the names of its yogas, free to see.

    The meanings and dates stay in the paid yogas report (CLAUDE.md: yoga
    names free, meanings locked). A name found twice, such as two Raja
    yogas, is listed once with its count. "count" is the number of yogas,
    the same number that the report gives.
    """
    counts: dict[str, int] = {}
    for yoga in find_yogas(chart):
        if yoga["id"] in NOT_ON_FREE_PAGE:
            continue
        name = YOGA_TYPES[yoga["id"]]["name"]
        counts[name] = counts.get(name, 0) + 1
    names = []
    for name, count in counts.items():
        names.append({"name": name, "count": count})
    return {
        "names": names,
        "count": sum(counts.values()),
        # The title comes from the registry, because titles may change.
        "report": find_report("yogas"),
    }


def _clock(moment: datetime, dated: bool) -> str:
    """Takes a moment. Gives "4:01 AM", or "4:01 AM, 13 Mar" if dated."""
    text = f"{moment:%I:%M %p}".lstrip("0")
    if dated:
        text += f", {moment.day} {moment:%b}"
    return text


def _stays_text(stays: Stays, born: datetime) -> str:
    """Takes one part of the time check. Gives from when to when it stays.

    Both times carry their date as soon as one of them is not on the day of
    birth: "1:29 AM to 3:10 AM, 13 Mar" read as two times of 13 March."""
    if stays.since is None or stays.until is None:
        return "all day"
    ends = (stays.since, stays.until)
    dated = any(end.date() != born.date() for end in ends)
    return " to ".join(_clock(end, dated) for end in ends)


def _lagna_sentence(lagna: Stays, born: datetime) -> str:
    """Takes the lagna's hours. Gives the answer about the birth time."""
    room = lagna.room(born)
    if room is None:
        return "Your lagna is the same for the whole day."
    if room >= ENOUGH_ROOM:
        return (
            "Your lagna and all houses stay the same even if your birth time "
            f"is wrong by {room} minutes."
        )
    side = "earlier"
    if lagna.since is None or (
        lagna.until is not None and lagna.until - born < born - lagna.since
    ):
        side = "later"
    unit = "minute" if room == 0 else "minutes"
    return (
        "Please check your birth time: your lagna is another one if you were "
        f"born {room + 1} {unit} {side}, and all houses change with it."
    )


def time_check_view(chart: Chart) -> dict:
    """Takes a chart. Gives how exact its birth time has to be."""
    check = check_birth_time(chart)
    born = chart.local_time
    moon = chart.planets["Moon"].point
    d9_lagna = RASHIS[calculate_navamsa(chart).lagna_sign_index]
    rows = []
    for stays, value in (
        (check.lagna, chart.lagna.point.rashi), (check.moon_sign, moon.rashi),
        (check.star, moon.nakshatra), (check.navamsa_lagna, d9_lagna),
    ):
        rows.append({
            "name": stays.name, "value": value,
            "hours": _stays_text(stays, born),
        })
    days = check.dasha_days
    return {
        "answer": _lagna_sentence(check.lagna, born), "rows": rows,
        "dasha": f"Ten minutes move your dasha dates by about {days} days.",
    }


def kundli_view(chart: Chart, now: datetime) -> dict:
    """Takes a chart and the current time. Gives all values for the page."""
    return {
        "d1": d1_drawing(chart),
        "d9": d9_view(chart),
        "d10": d10_view(chart),
        "panchang": panchang_view(chart),
        "ashtakavarga": ashtakavarga_view(chart),
        "brief": chart_brief(chart, now),
        "sade_sati": answer_sade_sati(chart, now),
        "kala_sarpa": answer_kala_sarpa(chart),
        "lagna": _position(chart.lagna),
        "moon": _position(chart.planets["Moon"]),
        "own_star": star_id(moon_place(chart)),
        "planets": [_position(p) for p in chart.planets.values()],
        "dasha": dasha_view(chart, now),
        "questions": questions_view(chart, now),
        "remedies": for_kundli(chart, now),
        "chart_yogas": chart_yogas_view(chart),
        "warnings": chart.warnings,
        "time_check": time_check_view(chart),
    }
