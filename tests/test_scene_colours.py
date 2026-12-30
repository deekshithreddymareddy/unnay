"""Text on a yellow shape of a drawing keeps its dark ink on the website.

The website is dark and its usual text is light. vama_web/scenes.py marks
the text that lies on yellow, so that it can still be read.
"""

from vama.drawing import Scene
from vama_web.scenes import scene_svg


def svg_of(scene: Scene) -> str:
    """Takes a drawing. Gives its SVG as the page gets it."""
    graphic = scene.finish("part", "A title", "A note", "What it shows")
    return str(scene_svg(graphic))


def text_tag(svg: str, words: str) -> str:
    """Takes the SVG and a text. Gives the start tag of that text."""
    end = svg.index(">" + words + "</text>")
    start = svg.rindex("<text", 0, end)
    return svg[start:end]


def test_text_on_a_yellow_box_is_marked():
    scene = Scene(100)
    scene.box(10, 10, 100, 30, "marigold")
    scene.words(60, 30, "inside", 14)
    scene.words(200, 30, "outside", 14)
    svg = svg_of(scene)
    assert "on-gold" in text_tag(svg, "inside")
    assert "on-gold" not in text_tag(svg, "outside")


def test_the_side_of_the_text_counts():
    scene = Scene(100)
    scene.box(100, 10, 100, 30, "marigold")
    # The text starts left of the box, but most of it lies on the box.
    scene.words(95, 30, "long words here", 14, side="start")
    # The text ends at the right edge of the box, so it lies on the box.
    scene.words(200, 30, "ends here", 14, side="end")
    # The text starts at the right edge of the box, so it lies beside it.
    scene.words(202, 30, "beside", 14, side="start")
    svg = svg_of(scene)
    assert "on-gold" in text_tag(svg, "long words here")
    assert "on-gold" in text_tag(svg, "ends here")
    assert "on-gold" not in text_tag(svg, "beside")


def test_only_the_shape_right_below_the_text_counts():
    scene = Scene(100)
    scene.box(10, 10, 100, 30, "marigold")
    scene.box(20, 12, 80, 26, "white")
    scene.words(60, 30, "on white", 14)
    scene.box(150, 10, 100, 30, "white")
    scene.box(160, 12, 80, 26, "marigold")
    scene.words(200, 30, "on yellow", 14)
    svg = svg_of(scene)
    assert "on-gold" not in text_tag(svg, "on white")
    assert "on-gold" in text_tag(svg, "on yellow")


def test_a_shape_drawn_after_the_text_does_not_count():
    scene = Scene(100)
    scene.words(60, 30, "first", 14)
    scene.box(10, 10, 100, 30, "marigold")
    assert "on-gold" not in text_tag(svg_of(scene), "first")


def test_light_and_coloured_text_is_left_alone():
    scene = Scene(100)
    scene.box(10, 10, 300, 30, "marigold")
    scene.words(40, 30, "white", 14, "light")
    scene.words(120, 30, "red", 14, "alert")
    scene.words(200, 30, "quiet", 14, "muted")
    svg = svg_of(scene)
    assert "on-gold" not in text_tag(svg, "white")
    assert "on-gold" not in text_tag(svg, "red")
    assert "on-gold" in text_tag(svg, "quiet")


def test_circles_rings_and_closed_outlines_count():
    scene = Scene(300)
    scene.circle(50, 50, 20, "marigold")
    scene.words(50, 55, "7", 14)
    # Only a ring of line, with nothing inside.
    scene.circle(150, 50, 20, "line-marigold")
    scene.words(150, 55, "8", 14)
    # A quarter of a ring, from the top to the right.
    scene.ring(160, 200, 40, 80, 0, 90, "marigold")
    scene.words(202, 163, "in", 14)
    scene.words(118, 163, "no", 14)
    scene.path([(240, 20), (300, 20), (270, 80)], "marigold", closed=True)
    scene.words(270, 45, "tri", 14)
    scene.path([(240, 120), (300, 120), (270, 180)], "line-ink")
    scene.words(270, 145, "open", 14)
    svg = svg_of(scene)
    assert "on-gold" in text_tag(svg, "7")
    assert "on-gold" not in text_tag(svg, "8")
    assert "on-gold" in text_tag(svg, "in")
    assert "on-gold" not in text_tag(svg, "no")
    assert "on-gold" in text_tag(svg, "tri")
    assert "on-gold" not in text_tag(svg, "open")


def test_a_ring_that_passes_the_top_counts():
    scene = Scene(200)
    # From 300 degrees over the top to 30 degrees.
    scene.ring(100, 100, 40, 80, 300, 390, "marigold")
    scene.words(100, 45, "top", 14)
    scene.words(100, 165, "foot", 14)
    svg = svg_of(scene)
    assert "on-gold" in text_tag(svg, "top")
    assert "on-gold" not in text_tag(svg, "foot")


def test_text_on_pale_gold_gets_the_dark_ink():
    """Pale gold is light on the website too, so all text on it is dark."""
    scene = Scene(100)
    scene.box(10, 10, 300, 30, "pale")
    scene.words(60, 30, "quiet", 14, "muted")
    scene.words(200, 30, "plain", 14)
    scene.words(200, 80, "away", 14)
    svg = svg_of(scene)
    assert "on-pale" in text_tag(svg, "quiet")
    assert "on-pale" in text_tag(svg, "plain")
    assert "on-pale" not in text_tag(svg, "away")
    assert "on-gold" not in text_tag(svg, "quiet")
