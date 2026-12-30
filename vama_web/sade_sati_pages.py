"""The free Sade Sati dates: /sade-sati, and one page for each Moon sign.

Everybody with the same Moon sign has the same dates, so these pages need no
birth details. The dates come from vama/sade_sati.py, as on the kundli page.
The addresses have no year in them: the pages always show the cycle that runs
now, or the next one.
"""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from flask import Flask, abort, redirect, render_template, request, url_for

from vama.constants import RASHIS, SIGNS
from vama.dasha import exact_date
from vama.reports import find_report
from vama.sade_sati import (
    BACKGROUND, PHASES, Cycle, Stay, cycle_state, group_stays, saturn_stays,
    signs_around,
)

from .info_pages import site_address
from .rashifal import DHAIYA_LINE, RASHI_IDS, YEAR_ID, rashi_id
from .star_ids import whatsapp_link
from .star_tools import first_year

ZONE = ZoneInfo("Asia/Kolkata")
# Saturn needs about 30 years for all signs. The page names the next cycle and
# the one after it, which can end 60 years from now. A shorter reach would cut
# it off and give a wrong end.
REACH = timedelta(days=65 * 365)
NEXT_MOVES = 4
PHASE_NAMES = ("First phase", "Middle phase", "Last phase")
# A Moon sign has a Dhaiya while Saturn is in the 4th or the 8th sign from it.
DHAIYA_HOUSES = (4, 8)


def sign_name(sign_index: int) -> str:
    """Takes a sign, 0 = Aries. Gives "Mesha (Aries)"."""
    return f"{RASHIS[sign_index]} ({SIGNS[sign_index]})"


def span_row(start: datetime, end: datetime, now: datetime) -> dict:
    """Takes the start and end of a stay and the time. Gives its texts."""
    return {
        "dates": f"{exact_date(start, ZONE)} to {exact_date(end, ZONE)}",
        "now": start <= now < end, "past": end <= now,
    }


def phase_rows(moon_sign: int, cycle: Cycle, now: datetime) -> list[dict]:
    """Takes a Moon sign, a cycle and the time. Gives the three phases."""
    rows = []
    for name, (_, other_name, meaning), sign in zip(
        PHASE_NAMES, PHASES, signs_around(moon_sign)
    ):
        rows.append({
            "name": name, "other_name": other_name.lower(),
            "sign": sign_name(sign), "meaning": meaning,
            "stays": [span_row(stay.start, stay.end, now)
                      for stay in cycle.stays if stay.sign_index == sign],
        })
    return rows


def state_now(moon_sign: int, cycles: list[Cycle], now: datetime) -> dict:
    """Takes a Moon sign, its cycles and the time.

    Gives the cycle to show, the short answer, and a text with its dates.
    """
    past = [item for item in cycles if cycle_state(item, now) == "past"]
    current = [item for item in cycles if cycle_state(item, now) == "now"]
    coming = [item for item in cycles if cycle_state(item, now) == "future"]
    if not current:
        shown = coming[0]
        start = exact_date(shown.start, ZONE)
        return {
            "cycle": shown, "running": False, "before": past[-1],
            "after": coming[1:2],
            "answer": f"No Sade Sati now. The next one starts on {start}.",
            "short": f"Next: {years_text(shown)}",
            "text": f"The last one ended on {exact_date(past[-1].end, ZONE)}. "
                    f"The next one runs until {exact_date(shown.end, ZONE)}.",
        }
    shown = current[0]
    end = exact_date(shown.end, ZONE)
    view = {
        "cycle": shown, "running": True, "before": past[-1],
        "after": coming[:1],
    }
    for stay in shown.stays:
        if stay.contains(now):
            number = signs_around(moon_sign).index(stay.sign_index)
            name = PHASE_NAMES[number].lower()
            view["answer"] = f"Sade Sati runs now, in its {name}."
            view["short"] = f"Now, {name}. Ends {end}"
            view["text"] = (
                f"It began on {exact_date(shown.start, ZONE)} and ends on "
                f"{end}. Saturn is in {sign_name(stay.sign_index)} until "
                f"{exact_date(stay.end, ZONE)}."
            )
            return view
    # Saturn turned back, or went ahead, and is outside for some months.
    back = [stay for stay in shown.stays if stay.start > now][0]
    view["answer"] = "A short break of Sade Sati."
    view["short"] = f"Short break. Ends {end}"
    view["text"] = (
        f"Saturn comes back to {sign_name(back.sign_index)} on "
        f"{exact_date(back.start, ZONE)}. This Sade Sati ends on {end}."
    )
    return view


def years_text(cycle: Cycle) -> str:
    """Takes a cycle. Gives "2027 to 2034"."""
    return (f"{cycle.start.astimezone(ZONE).year} to "
            f"{cycle.end.astimezone(ZONE).year}")


def dhaiya_rows(moon_sign: int, stays: list[Stay], now: datetime
                ) -> list[dict]:
    """Takes a Moon sign, Saturn's stays and the time. Gives the Dhaiya that
    runs now or comes next, for the 4th and for the 8th sign."""
    rows = []
    for house in DHAIYA_HOUSES:
        sign = (moon_sign + house - 1) % 12
        for cycle in group_stays(stays, [sign]):
            if cycle.end > now:
                rows.append({
                    "house": house, "sign": sign_name(sign),
                    "start": cycle.start,
                    "stays": [span_row(stay.start, stay.end, now)
                              for stay in cycle.stays],
                })
                break
    return sorted(rows, key=lambda row: row["start"])


def move_rows(stays: list[Stay], now: datetime) -> list[dict]:
    """Takes Saturn's stays and the time. Gives where Saturn is now and its
    next moves, each with the Moon signs that have Sade Sati or Dhaiya."""
    rows = []
    for stay in stays:
        if stay.end <= now:
            continue
        sign = stay.sign_index
        row = span_row(stay.start, stay.end, now)
        row["sign"] = sign_name(sign)
        row["until"] = exact_date(stay.end, ZONE)
        row["sade_sati"] = [
            RASHIS[(sign + step) % 12] for step in (-1, 0, 1)
        ]
        row["dhaiya"] = [
            RASHIS[(sign - house + 1) % 12] for house in DHAIYA_HOUSES
        ]
        rows.append(row)
        if len(rows) == NEXT_MOVES:
            break
    return rows


def add_sade_sati_pages(app: Flask) -> None:
    """Takes the app. Adds the pages of this file."""

    def sade_sati_paths() -> list[str]:
        """Gives the public addresses for the sitemap."""
        return [url_for("sade_sati")] + [
            url_for("sade_sati_sign", rashi=name) for name in RASHI_IDS
        ]

    app.extensions.setdefault("sitemap", []).append(sade_sati_paths)

    @app.get("/sade-sati")
    def sade_sati():
        """Gives all twelve Moon signs, or leads the form to its page."""
        if request.args.get("rashi") in RASHI_IDS:
            return redirect(url_for(
                "sade_sati_sign", rashi=request.args["rashi"]
            ))
        now = app.config["NOW"]()
        stays = saturn_stays(now - REACH, now + REACH)
        signs = []
        for number in range(12):
            cycles = group_stays(stays, signs_around(number))
            signs.append({
                "id": rashi_id(number), "rashi": RASHIS[number],
                "sign": SIGNS[number],
                "short": state_now(number, cycles, now)["short"],
            })
        return render_template(
            "sade_sati_index.html", signs=signs, moves=move_rows(stays, now),
            report=find_report(YEAR_ID),
            year=first_year(now.astimezone(ZONE).date()),
            public_url=site_address(app) + url_for("sade_sati"),
        )

    @app.get("/sade-sati/<rashi>")
    def sade_sati_sign(rashi):
        """Gives the dates of one Moon sign."""
        if rashi not in RASHI_IDS:
            abort(404)
        number = RASHI_IDS.index(rashi)
        now = app.config["NOW"]()
        stays = saturn_stays(now - REACH, now + REACH)
        view = state_now(
            number, group_stays(stays, signs_around(number)), now
        )
        public_url = site_address(app) + url_for("sade_sati_sign", rashi=rashi)
        title = f"Sade Sati for {RASHIS[number]} rashi"
        return render_template(
            "sade_sati_sign.html", title=title, rashi=RASHIS[number],
            sign=SIGNS[number], this_id=rashi, view=view,
            phases=phase_rows(number, view["cycle"], now),
            years=years_text(view["cycle"]),
            before=years_text(view["before"]),
            after=[years_text(cycle) for cycle in view["after"]],
            dhaiya=dhaiya_rows(number, stays, now), dhaiya_line=DHAIYA_LINE,
            background=BACKGROUND, report=find_report(YEAR_ID),
            year=first_year(now.astimezone(ZONE).date()),
            others=[{"id": rashi_id(other), "rashi": RASHIS[other],
                     "current": other == number} for other in range(12)],
            whatsapp=whatsapp_link(
                f"{title}: {view['answer']} {view['text']} {public_url}"
            ),
            public_url=public_url,
        )
