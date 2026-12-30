"""What a Guna Milan score means: /guna-milan/meaning.

Many families already have a total from another app and want to know what it
says. This page compares it with every pair of Moons there is: 27 birth stars
of 4 padas make 108 Moons, so 108 x 108 = 11,664 pairs. It is the same count
as on every other page (vama/matching.py), done once for all pairs.

It asks for the total only. The shares take every star and pada as equally
common. They describe the points, not how couples live.
"""

import re
from dataclasses import dataclass
from functools import lru_cache

from flask import Flask, render_template, request, url_for

from vama.matching import (
    BHAKOOT_RULES, MOST_POINTS, NADI_RULES, USUAL_MARK, Match,
    match_moons, website_total,
)
from vama.reports import find_report
from vama.reports.book import capital
from vama.reports.milan import mark_place, number_text, total_meaning

from .guna_score import MILAN_ID, first_sentence
from .info_pages import site_address
from .star_ids import moons_by_id, whatsapp_link

# The rows of the table: the first total of each. The borders are our own
# choice: the mark of 18, and 28.5, from where neither Nadi nor Bhakoot is 0.
ROW_STARTS = (0, USUAL_MARK, 21, 25, 28.5)
STEP = 0.5  # the smallest step between two totals
# "22.5", "22,5", "22/36" and "22 out of 36" all mean the same total.
SCORE = re.compile(r"(\d{1,2})(?:[.,](\d)0?)?\s*(?:(?:/|of|out of)\s*36)?")
NOT_A_SCORE = (
    f"Type the total of the 36 gunas, from 0 to {MOST_POINTS}, "
    "such as 22 or 22.5."
)


@dataclass(frozen=True, slots=True)
class Pair:
    """The points of one pair of Moons, as this page needs them."""

    total: float
    other_total: float  # with the Gana table that some apps use
    nadi_zero: bool
    bhakoot_zero: bool
    set_aside: tuple[str, ...]  # "nadi", "bhakoot": the 0 meets an exception


def pair_of(match: Match) -> Pair:
    """Takes a match. Gives its totals and what became of the two big ones."""
    return Pair(
        match.total, website_total(match),
        match.find("nadi").points == 0, match.find("bhakoot").points == 0,
        tuple(rule.koota for rule in match.set_aside),
    )


@lru_cache(maxsize=1)
def all_pairs() -> tuple[Pair, ...]:
    """Gives all 11,664 pairs, bride by bride. It takes half a second, so
    it is done once."""
    moons = moons_by_id().values()
    return tuple(
        pair_of(match_moons(bride, groom))
        for bride in moons for groom in moons
    )


def in_hundred(part: int, whole: int) -> str:
    """Takes a part and the whole. Gives "7 in 100", "none" or "all"."""
    if part == 0:
        return "none"
    if part == whole:
        return "all"
    share = round(100 * part / whole)
    if share == 0:
        return "fewer than 1 in 100"
    if share == 100:
        return "more than 99 in 100"
    return f"{share} in 100"


def percent(part: int, whole: int) -> str:
    """Takes a part and the whole. Gives "7%", for the narrow table."""
    return f"{round(100 * part / whole)}%"


def read_score(text: str) -> float | None:
    """Takes what the visitor typed. Gives the total, or None."""
    found = SCORE.fullmatch(text.strip().lower())
    if not found:
        return None
    score = float(f"{found[1]}.{found[2] or 0}")
    if score > MOST_POINTS or score % STEP:
        return None
    return score


# --- What the page says ------------------------------------------------------

def zero_counts(pairs: list[Pair]) -> tuple[int, int]:
    """Takes some pairs. Gives how many have 0 points for Nadi, and how many
    for Bhakoot."""
    return (sum(pair.nadi_zero for pair in pairs),
            sum(pair.bhakoot_zero for pair in pairs))


@lru_cache(maxsize=1)
def table_rows() -> tuple[dict, ...]:
    """Gives the rows of the table, from the lowest totals to the highest."""
    pairs = all_pairs()
    highest = max(pair.total for pair in pairs)
    rows = []
    for number, start in enumerate(ROW_STARTS):
        end = highest
        if number + 1 < len(ROW_STARTS):
            end = ROW_STARTS[number + 1] - STEP
        inside = [pair for pair in pairs if start <= pair.total <= end]
        name = f"{number_text(start)} to {number_text(end)}"
        if start == 0:
            name = f"Below {USUAL_MARK}"
        nadi, bhakoot = zero_counts(inside)
        rows.append({
            "name": name, "start": start, "end": end,
            "share": percent(len(inside), len(pairs)),
            "nadi": percent(nadi, len(inside)),
            "bhakoot": percent(bhakoot, len(inside)),
        })
    return tuple(rows)


def set_aside_share(koota: str) -> str:
    """Takes "nadi" or "bhakoot". Gives how many of the pairs with 0 points
    there meet an exception, in words."""
    zeros = [pair for pair in all_pairs()
             if getattr(pair, f"{koota}_zero")]
    met = sum(koota in pair.set_aside for pair in zeros)
    return in_hundred(met, len(zeros))


@lru_cache(maxsize=1)
def general_facts() -> dict:
    """Gives what the page says about all pairs, with or without a score."""
    pairs = all_pairs()
    whole = len(pairs)
    moons = len(moons_by_id())
    turned = 0
    for number, pair in enumerate(pairs):
        bride, groom = divmod(number, moons)
        turned += pair.total != pairs[groom * moons + bride].total
    return {
        "rows": table_rows(),
        "reach_mark": in_hundred(
            sum(pair.total >= USUAL_MARK for pair in pairs), whole
        ),
        "pair_count": f"{whole:,}",
        "highest": number_text(max(pair.total for pair in pairs)),
        "nadi_set_aside": set_aside_share("nadi"),
        "bhakoot_set_aside": set_aside_share("bhakoot"),
        "other_gana": in_hundred(
            sum(pair.total != pair.other_total for pair in pairs), whole
        ),
        "turned": in_hundred(turned, whole),
    }


def hidden_line(score: float) -> str:
    """Takes a total. Says whether a 0 for Nadi or Bhakoot can hide in it."""
    same = [pair for pair in all_pairs() if pair.total == score]
    if not same:
        return (
            "With our tables no two Moons have exactly this total. An app "
            "with other tables can still show it, so ask for its list of the "
            "eight kootas."
        )
    nadi, bhakoot = zero_counts(same)
    if not nadi and not bhakoot:
        return (
            "No star pair with this score has 0 for Nadi or Bhakoot, the two "
            "kootas with the most points."
        )
    return (
        "The total alone can hide a 0. Among the star pairs with exactly this "
        f"score, {in_hundred(nadi, len(same))} have 0 for Nadi and "
        f"{in_hundred(bhakoot, len(same))} have 0 for Bhakoot."
    )


def score_facts(score: float) -> dict:
    """Takes a total. Gives what the page says about it."""
    pairs = all_pairs()
    reached = sum(pair.total >= score for pair in pairs)
    share = in_hundred(reached, len(pairs))
    if share == "none":
        common = "No pair of birth stars scores this much with our tables."
    elif share == "all":
        common = "Every pair of birth stars scores this much or more."
    else:
        common = capital(
            f"{share} pairs of birth stars score this much or more."
        )
    return {
        "total": number_text(score),
        "place": f"It is {mark_place(score)} the usual mark of {USUAL_MARK}.",
        "common": common,
        "reading": first_sentence(total_meaning(score)),
        "hidden": hidden_line(score),
    }


# --- The page ----------------------------------------------------------------

def add_guna_meaning(app: Flask) -> None:
    """Takes the app. Adds the page and its address for the sitemap."""
    report = find_report(MILAN_ID)

    def meaning_path() -> list[str]:
        """Gives the address of the page, for the sitemap."""
        return [url_for("guna_meaning")]

    app.extensions.setdefault("sitemap", []).append(meaning_path)

    @app.get("/guna-milan/meaning")
    def guna_meaning():
        """Gives the page. With ?score=22.5 it begins with that total."""
        typed = request.args.get("score", "")[:20]
        score = read_score(typed)
        page = {"typed": typed, "error": "", "answer": None}
        status = 200
        address = site_address(app) + url_for("guna_meaning")
        if score is not None:
            total = number_text(score)
            page |= {
                "typed": total, "answer": score_facts(score), "score": score,
                "whatsapp": whatsapp_link(
                    f"What does a Guna Milan score of {total} mean? "
                    f"{address}?score={total}"
                ),
            }
        elif "score" in request.args:
            page["error"] = NOT_A_SCORE
            status = 400
        if status == 200:
            # One address for search engines, whatever the score.
            page["public_url"] = address
        return render_template(
            "guna_meaning.html", facts=general_facts(), report=report,
            most=MOST_POINTS, usual_mark=USUAL_MARK, nadi_rules=NADI_RULES,
            bhakoot_rules=BHAKOOT_RULES, **page,
        ), status
