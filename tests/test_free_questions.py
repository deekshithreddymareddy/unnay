"""The three free questions: dasha meaning, strongest planet, Manglik dosha.

The golden chart is a made-up birth: 6 September 1989, 8:40 AM IST, Mysuru.

Plain Python. Run it alone with:  python tests/test_free_questions.py
It prints the full point table, so that it can be checked by hand.
"""

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from vama import calculate_chart  # noqa: E402
from vama.constants import SIGNS  # noqa: E402
from vama.planet_rules import (  # noqa: E402
    COMBUST_WITHIN, degrees_apart, dignity, friendship,
)
from vama.question_dasha import answer_dasha  # noqa: E402
from vama.question_manglik import (  # noqa: E402
    CANCELLED, MILD, MILD_CANCELLED, NOT_MANGLIK, PRESENT, answer_manglik,
    manglik_level,
)
from vama.question_strength import (  # noqa: E402
    DIGNITY_POINTS, HOUSE_POINTS, SCORED_PLANETS, answer_strength,
    explain_planet, place_in_ranking,
)
from vama_web.kundli_view import bar_view  # noqa: E402
from vama_web.places import default_index  # noqa: E402

NOW = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)

# Worked out by hand from the positions, not copied from the program.
# Planet: (points for each part in order, total)
EXPECTED_POINTS = {
    "Mercury": ([4, 3, 2], 9),  # Virgo, moolatrikona; 1st; best direction
    "Moon": ([0, 1, 2], 3),     # Libra, neutral; 2nd; D9 Taurus, exalted
    "Saturn": ([0, 3], 3),      # Sagittarius, neutral; 4th
    "Sun": ([4, -2], 2),        # Leo, moolatrikona; 12th
    "Jupiter": ([-2, 3, -2], -1),  # Gemini, enemy; 10th; D9 debilitated
    # Virgo, debilitated; 1st; D9 also Virgo, so vargottama and debilitated
    "Venus": ([-5, 3, 3, -2], -1),
    "Mars": ([2, -2, -3], -3),  # Leo, friend; 12th; 8 degrees from the Sun
}

WORDS_NEVER_USED = (
    "death", "die", "illness", "disease", "accident", "danger", "doomed",
    "divorce", "widow", "curse", "gemstone", "remedy", "guarantee",
    "will happen", "certain",
)


def golden_chart():
    """Gives the golden chart, with Mysuru from the site's own list."""
    mysuru = default_index().search("Mysuru")[0]
    assert mysuru.label == "Mysuru, Karnataka, India"
    return calculate_chart(
        datetime(1989, 9, 6, 8, 40),
        mysuru.latitude,
        mysuru.longitude,
        tz=mysuru.tz,
    )


def many_charts():
    """Gives 400 charts spread over 90 years and all times of day."""
    charts = []
    for number in range(400):
        born = datetime(1930, 1, 1) + timedelta(days=83 * number,
                                                hours=7 * number)
        charts.append(calculate_chart(born, 17.385, 78.4867,
                                      tz="Asia/Kolkata"))
    return charts


def point_table(chart) -> str:
    """Takes a chart. Gives the full point table of question 2 as text."""
    lines = ["", "Question 2, point table for 6 Sep 1989, 8:40 AM, Mysuru"]
    for score in answer_strength(chart)["scores"]:
        lines.append(f"{score['name']:<8} total {score['total_text']:>3}")
        for part in score["parts"]:
            lines.append(f"{part['points_text']:>14}  {part['reason']}")
    return "\n".join(lines)


# --- Question 1 ------------------------------------------------------------

def test_golden_dasha():
    """Mercury until 27 Apr 2036, the Moon until 27 Oct 2027, then Mars."""
    answer = answer_dasha(golden_chart(), NOW)
    assert answer["maha"]["lord"] == "Mercury"
    assert answer["maha"]["start"] == "28 Apr 2019"
    assert answer["maha"]["end"] == "27 Apr 2036"
    assert answer["antar"]["lord"] == "Moon"
    assert answer["antar"]["end"] == "27 Oct 2027"
    assert answer["next"]["lord"] == "Mars"
    assert answer["next"]["start"] == "27 Oct 2027"

    mercury, moon = answer["facts"]
    assert mercury["rules"] == "1st and 10th"
    assert mercury["sits_in"] == "1st"
    assert mercury["sign"] == "Virgo, moolatrikona sign"
    assert moon["rules"] == "11th"
    assert moon["sits_in"] == "2nd"
    assert moon["sign"] == "Libra, neutral sign"
    assert "Mercury is unfriendly to the Moon" in answer["sentences"][-1]
    assert "the Moon is friendly to Mercury" in answer["sentences"][-1]


def test_dasha_answer_in_every_period():
    """Each antardasha of a life gives 4 to 6 sentences and the right next."""
    for chart in many_charts()[::40]:
        periods = []
        for maha in chart.dasha.mahadashas:
            for antar in maha.antardashas:
                periods.append((maha, antar))
        for number, (maha, antar) in enumerate(periods):
            middle = antar.start + (antar.end - antar.start) / 2
            answer = answer_dasha(chart, middle)
            assert 4 <= len(answer["sentences"]) <= 6
            for sentence in answer["sentences"]:
                # One full stop each, so it really is one sentence.
                assert sentence.endswith(".")
                assert sentence.count(".") == 1, sentence
            assert answer["antar"]["lord"] == antar.lord
            if number + 1 < len(periods):
                next_maha, next_antar = periods[number + 1]
                assert answer["next"]["lord"] == next_antar.lord
                assert answer["next"]["mahadasha"] == next_maha.lord
            else:
                assert answer["next"] is None


def test_dasha_at_birth_and_after_the_last_period():
    """The first period says "birth", and a very old chart gives no answer."""
    chart = golden_chart()
    at_birth = answer_dasha(chart, chart.utc_time)
    assert at_birth["maha"]["start"] == "birth"
    assert at_birth["antar"]["start"] == "birth"
    assert answer_dasha(chart, chart.dasha.mahadashas[-1].end) is None


# --- Question 2 ------------------------------------------------------------

def check_golden_points():
    """The points are the ones worked out by hand."""
    answer = answer_strength(golden_chart())
    assert len(answer["scores"]) == 7
    for score in answer["scores"]:
        expected_parts, expected_total = EXPECTED_POINTS[score["name"]]
        points = []
        for part in score["parts"]:
            points.append(part["points"])
        assert points == expected_parts, score["name"]
        assert score["total"] == expected_total, score["name"]

    strongest, runner_up, weakest = answer["ranking"]
    assert strongest["planets"] == ["Mercury"]
    assert runner_up["title"] == "Runner-up (tied)"
    assert runner_up["planets"] == ["Moon", "Saturn"]
    assert weakest["planets"] == ["Mars"]
    assert 3 <= len(answer["explanations"][0]) <= 4


def test_golden_strength(capsys):
    """Checks the points, and prints the table even when the test passes."""
    with capsys.disabled():
        print(point_table(golden_chart()))
    check_golden_points()


def test_sign_dignity():
    """Known dignities, with the ends of the moolatrikona parts."""
    known = [
        ("Sun", "Aries", 25, "exalted"),
        ("Sun", "Libra", 5, "debilitated"),
        ("Sun", "Leo", 19.9, "moolatrikona"),
        ("Sun", "Leo", 20, "own"),
        ("Moon", "Taurus", 2.9, "exalted"),
        ("Moon", "Taurus", 3, "moolatrikona"),
        ("Moon", "Taurus", 29.9, "moolatrikona"),
        ("Moon", "Scorpio", 20, "debilitated"),
        ("Moon", "Cancer", 20, "own"),
        ("Mars", "Aries", 5, "moolatrikona"),
        ("Mars", "Scorpio", 5, "own"),
        ("Mars", "Cancer", 5, "debilitated"),
        ("Mercury", "Virgo", 14.9, "exalted"),
        ("Mercury", "Virgo", 15, "moolatrikona"),
        ("Mercury", "Virgo", 20, "own"),
        ("Mercury", "Pisces", 20, "debilitated"),
        ("Mercury", "Gemini", 28, "own"),
        ("Mercury", "Cancer", 1, "enemy"),
        ("Jupiter", "Capricorn", 1, "debilitated"),
        ("Jupiter", "Taurus", 1, "enemy"),
        ("Venus", "Libra", 14, "moolatrikona"),
        ("Saturn", "Aquarius", 21, "own"),
        ("Saturn", "Leo", 21, "enemy"),
    ]
    for planet, sign, degree, expected in known:
        found = dignity(planet, SIGNS.index(sign), degree)
        assert found == expected, (planet, sign, degree)
    assert friendship("Moon", "Mercury") == "friend"
    assert friendship("Mercury", "Moon") == "enemy"


def test_point_tables_are_the_agreed_ones():
    """The numbers the project agreed on. A change here needs a decision."""
    assert list(DIGNITY_POINTS.values()) == [5, 4, 4, 2, 0, -2, -5]
    points = []
    for house in range(1, 13):
        points.append(HOUSE_POINTS[house])
    assert points == [3, 1, 1, 3, 3, -2, 3, -2, 3, 3, 2, -2]


def test_strength_in_many_charts():
    """Totals add up, ranks are in order, and combustion matches the degrees."""
    seen_reasons = set()
    for chart in many_charts():
        answer = answer_strength(chart)
        totals = []
        for score in answer["scores"]:
            total = 0
            reasons = []
            for part in score["parts"]:
                total = total + part["points"]
                reasons.append(part["reason"])
                seen_reasons.add(part["reason"].split(" ")[0])
            assert score["total"] == total
            totals.append(total)

            planet = chart.planets[score["name"]]
            sun = chart.planets["Sun"]
            combust = "combust, close to the Sun" in reasons
            if planet.name == "Sun":
                assert not combust
            elif not planet.retrograde:
                distance = degrees_apart(
                    planet.point.longitude, sun.point.longitude
                )
                assert combust == (distance <= COMBUST_WITHIN[planet.name])
        assert totals == sorted(totals, reverse=True)
        assert answer["ranking"][0]["title"].startswith("Strongest")
        for sentences in answer["explanations"]:
            assert 3 <= len(sentences) <= 4

        for bar in bar_view(answer["scores"])["bars"]:
            assert bar["x"] >= -0.01
            assert bar["x"] + bar["width"] <= 100.02
    # Every rule was used at least once.
    for word in ("directional", "same", "exalted", "own", "debilitated",
                 "combust,"):
        assert word in seen_reasons, word


def test_bars_when_all_scores_are_equal():
    """Seven zeros must not cause a division by zero."""
    scores = []
    for name in SCORED_PLANETS:
        scores.append({"name": name, "total": 0, "total_text": "0"})
    assert bar_view(scores)["bars"][0]["width"] == 0


# --- Question 3 ------------------------------------------------------------

def test_golden_manglik():
    """12th from the lagna and from Venus (yes), 11th from the Moon (no)."""
    answer = answer_manglik(golden_chart())
    found = []
    for row in answer["rows"]:
        found.append((row["from"], row["from_sign"], row["house"],
                      row["manglik"]))
    assert found == [
        ("Lagna", "Virgo", "12th", True),
        ("Moon", "Libra", "11th", False),
        ("Venus", "Virgo", "12th", True),
    ]

    own_sign, jupiter, leo_aquarius = answer["cancellations"]
    assert not own_sign["applies"]
    # Jupiter in Gemini aspects Libra, Sagittarius and Aquarius, not Leo.
    assert not jupiter["applies"]
    # Mars is in Leo in the 12th house.
    assert leo_aquarius["applies"]
    assert answer["result"] == "Present but cancelled"


def test_manglik_levels():
    """The five results."""
    assert manglik_level(0, False) == NOT_MANGLIK
    assert manglik_level(0, True) == NOT_MANGLIK
    assert manglik_level(1, False) == MILD
    assert manglik_level(2, False) == PRESENT
    assert manglik_level(3, False) == PRESENT
    assert manglik_level(1, True) == MILD_CANCELLED
    assert manglik_level(2, True) == CANCELLED
    assert manglik_level(3, True) == CANCELLED


def test_manglik_in_many_charts():
    """Checks every rule again, written in a different way."""
    seen_levels = set()
    seen_mild = set()
    for chart in many_charts():
        answer = answer_manglik(chart)
        seen_levels.add(answer["level"])
        yes_from = []
        for row in answer["rows"]:
            if row["manglik"]:
                yes_from.append(row["from"].lower())
        if answer["level"] == MILD:
            assert len(yes_from) == 1
            result = answer["result"].lower()
            assert result == f"mild (from {yes_from[0]} only)"
            seen_mild.add(answer["result"])
        mars = chart.planets["Mars"]
        jupiter = chart.planets["Jupiter"]
        assert answer["rows"][0]["manglik"] == (
            mars.house in (1, 2, 4, 7, 8, 12)
        )
        own_sign, by_jupiter, leo_aquarius = answer["cancellations"]
        assert own_sign["applies"] == (
            mars.point.sign in ("Aries", "Scorpio", "Capricorn")
        )
        signs_ahead = (mars.point.sign_index - jupiter.point.sign_index) % 12
        assert by_jupiter["applies"] == (signs_ahead in (0, 4, 6, 8))
        assert leo_aquarius["applies"] == (
            mars.point.sign in ("Leo", "Aquarius")
            and mars.house in (1, 4, 7, 8, 12)
        )
    assert seen_levels == {
        NOT_MANGLIK, MILD, MILD_CANCELLED, PRESENT, CANCELLED,
    }
    assert seen_mild == {
        "Mild (from lagna only)", "Mild (from Moon only)",
        "Mild (from Venus only)",
    }


# --- Wording ---------------------------------------------------------------

def test_no_frightening_words():
    """No answer uses a word about harm, remedies or certainty."""
    for chart in many_charts():
        texts = [answer_manglik(chart)["meaning"]]
        for sentences in answer_strength(chart)["explanations"]:
            texts.extend(sentences)
        dasha = answer_dasha(chart, NOW)
        texts.extend(dasha["sentences"])
        all_text = " " + " ".join(texts).lower()
        for word in WORDS_NEVER_USED:
            assert f" {word}" not in all_text, word


def test_one_point_is_not_called_points():
    """The boxes say "+1 point", and the sentences "with 1 point"."""
    expected = {1: "+1 point", -1: "-1 point", 0: "0 points", 2: "+2 points"}
    for total, text in expected.items():
        score = {"name": "Mars", "total": total, "parts": []}
        box = place_in_ranking("Weakest", [score], total)
        assert box["points_text"] == text
    score = {"name": "Mars", "total": 1, "parts": []}
    sentences = explain_planet(next(iter(many_charts())), score, False)
    assert sentences[0].endswith("with 1 point.")


if __name__ == "__main__":
    test_golden_dasha()
    print(point_table(golden_chart()))
    check_golden_points()
    test_golden_manglik()
    print("\nGolden answers passed.")
