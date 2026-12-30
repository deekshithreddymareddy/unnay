"""The PDF files are laid out several times. The layouts that nobody sees are
cheap, and they put everything where the finished file has it."""

import sys
from datetime import date

import pytest
from book_checks import make_report, random_charts
from reportlab.lib import rl_accel

from vama.reports import find_report
from vama_web.exports import lines, pages
from vama_web.exports.blocks import (
    HAIR, column_widths, height_of, text, wanted_widths,
)
from vama_web.exports.look import styles
from vama_web.exports.report_file import report_pdf

DAY = date(2026, 12, 29)


def made(kind="numerology", **more):
    """Gives the PDF of a report about a random chart."""
    chart = random_charts(1, seed=3)[0]
    report = make_report(find_report(kind), chart, 0)
    return report_pdf([report], chart, "", DAY, **more)


@pytest.mark.parametrize("layout", ["a4", "phone"])
def test_a_trial_puts_every_heading_on_its_real_page(monkeypatch, layout):
    rounds = []
    real = pages.build_file

    def build(details, first, blocks, change, total, known, trial=False):
        """Lays each round out both ways."""
        both = [real(details, first, blocks, change, total, known, way)
                for way in (True, False)]
        assert both[0][1:] == both[1][1:]
        assert both[0][0] == b"" and both[1][0].startswith(b"%PDF")
        rounds.append(trial)
        return both[0 if trial else 1]

    monkeypatch.setattr(pages, "build_file", build)
    assert made(layout=layout).startswith(b"%PDF")
    assert rounds[0] is True and rounds[-1] is False
    assert rounds.count(False) <= 2


def test_a_text_is_broken_into_lines_once_for_each_width(monkeypatch):
    asked = []
    real = lines.Paragraph.breakLines
    monkeypatch.setattr(
        lines.Paragraph, "breakLines",
        lambda self, width: asked.append(1) or real(self, width),
    )
    words = "Saturn asks for patience and gives a steady hand in return."
    with lines.remembered_lines():
        first = text(words)
        height = height_of(first, 120)
        assert height_of(first, 120) == height_of(text(words), 120) == height
        assert len(asked) == 1
        assert height_of(first, 60) > height == height_of(first, 120)
        assert len(asked) == 2
        assert height_of(text(words, "note"), 120) != height
    # Nothing is kept after the file, so memory does not grow.
    assert lines._known is None


def test_no_word_breaks_in_a_column_made_for_it():
    head = ["Planet", "No.", "What it asks for"]
    rows = [[name, "12", "a long text about patience and work " * 5]
            for name in ("Saturn", "Saturn-Jupiter", "Moon")]
    widths = column_widths(head, rows, 300)
    cell = styles()["strong cell"]
    for row in rows:
        # 7 and 6 points of space inside the first cell.
        block = text(row[0], "strong cell")
        assert height_of(block, widths[0] - 13) == cell.leading
    assert wanted_widths(["A"], [["Saturn"]])[0] > 19 + HAIR


def test_pictures_are_not_written_as_letters():
    assert b"ASCII85Decode" not in made()


def test_the_fast_part_of_reportlab_is_in_use():
    """rl_accel is in requirements.txt. Without it the site works, slower."""
    pytest.importorskip("_rl_accel")
    assert not rl_accel.fp_str.__name__.startswith("_py"), sys.version
