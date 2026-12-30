"""Draw the site's picture files from its own SVG art.

It makes:
- vama_web/static/favicon.ico
- vama_web/static/share.png, shown when a link to the site is shared
- vama_web/static/share-<report id>.png, the same for each paid report
- vama_web/exports/art/, the planets and signs for the PDF files and the
  picture that people can download

Only needed again if the logo, the planets, the signs or the list of reports
change. It uses a browser that is already installed:

python -m pip install playwright
python scripts/build_images.py
"""

import re
import struct
import sys
from html import escape
from pathlib import Path

from jinja2 import Template
from playwright.sync_api import Page, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from vama.brand import SITE_NAME  # noqa: E402
from vama.constants import PLANET_NAMES  # noqa: E402
from vama.reports import EVERY_REPORT  # noqa: E402

WEB = Path(__file__).resolve().parent.parent / "vama_web"
STATIC = WEB / "static"
ART = WEB / "exports" / "art"
ICON_SIZES = (16, 32, 48)
PLANET_SIZE = 256
SIGN_SIZE = 96

# Planet, left, top, size, on a picture of 1200 x 630.
PLANETS = (
    ("Sun", 480, 420, 240), ("Mercury", 372, 430, 66), ("Venus", 742, 408, 86),
    ("Moon", 470, 318, 76), ("Mars", 890, 372, 84), ("Rahu", 196, 360, 92),
    ("Jupiter", 1010, 280, 130), ("Saturn", 60, 20, 170),
    ("Ketu", 1030, 470, 92),
)

# The same for the picture of each report. They stand beside its own drawing.
REPORT_PLANETS = {
    "year": (("Sun", 60, 330, 120), ("Moon", 1030, 420, 96),
             ("Saturn", 40, 10, 130), ("Venus", 1080, 20, 84)),
    "spouse": (
        ("Venus", 70, 300, 130), ("Jupiter", 1000, 280, 150),
        ("Moon", 250, 420, 60), ("Mercury", 1060, 500, 60),
        ("Saturn", 40, 10, 130), ("Rahu", 1080, 20, 84),
    ),
    "career": (
        ("Sun", 30, 300, 170), ("Saturn", 1000, 290, 170),
        ("Mercury", 168, 250, 62), ("Moon", 1060, 70, 80),
        ("Ketu", 60, 60, 84),
    ),
    "business": (
        ("Mercury", 390, 456, 92), ("Saturn", 702, 440, 126),
        ("Jupiter", 60, 290, 150), ("Sun", 1000, 300, 150),
        ("Moon", 90, 60, 80), ("Mars", 1070, 90, 70),
    ),
    "love": (
        ("Venus", 468, 376, 140), ("Mars", 596, 392, 132),
        ("Moon", 120, 310, 110), ("Jupiter", 980, 290, 140),
        ("Saturn", 24, 8, 120), ("Mercury", 1090, 60, 64),
    ),
    "yogas": (
        ("Jupiter", 534, 396, 132), ("Moon", 300, 330, 92),
        ("Venus", 812, 336, 92), ("Mars", 170, 480, 84),
        ("Mercury", 954, 490, 76), ("Saturn", 24, 40, 130),
        ("Sun", 1070, 200, 112),
    ),
    "milan": (
        ("Moon", 428, 356, 150), ("Venus", 622, 356, 150),
        ("Jupiter", 60, 300, 150), ("Mars", 1030, 320, 110),
        ("Mercury", 1080, 70, 64), ("Saturn", 24, 20, 120),
    ),
    "harmony": (
        ("Mars", 322, 352, 132), ("Venus", 746, 372, 132),
        ("Moon", 90, 420, 90), ("Jupiter", 1010, 250, 130),
        ("Saturn", 24, 20, 120),
    ),
    "wealth": (
        ("Jupiter", 60, 280, 170), ("Venus", 1000, 300, 140),
        ("Mercury", 250, 250, 70), ("Moon", 1070, 70, 80),
    ),
    "muhurta": (
        ("Sun", 70, 300, 170), ("Moon", 990, 300, 140),
        ("Jupiter", 1060, 60, 90), ("Mercury", 230, 250, 60),
    ),
    "places": (
        ("Sun", 60, 320, 140), ("Venus", 1030, 320, 110),
        ("Jupiter", 40, 40, 110), ("Moon", 1080, 80, 70),
    ),
    "karmic": (
        ("Rahu", 330, 366, 150), ("Ketu", 720, 366, 150),
        ("Sun", 60, 280, 120), ("Moon", 1030, 290, 100),
        ("Saturn", 30, 20, 110),
    ),
    "numerology": (
        ("Mercury", 80, 320, 130), ("Sun", 1000, 310, 150),
        ("Moon", 1080, 80, 70), ("Venus", 50, 60, 90),
    ),
}


def timeline_drawing() -> str:
    """Gives two rings above a timeline with two marked parts."""
    return """
<g fill="none" stroke-width="13">
<circle cx="640" cy="400" r="54" stroke="#fff0c9"/>
<circle cx="560" cy="400" r="54" stroke="#f3b93f"/>
<path d="M613 446.8A54 54 0 0 1 589.9 420.2" stroke="#fff0c9"/>
</g>
<rect x="220" y="512" width="760" height="30" rx="15" fill="#fff"
 fill-opacity=".22"/>
<rect x="520" y="498" width="160" height="58" rx="10" fill="#c81e33"
 stroke="#fff" stroke-width="4"/>
<rect x="790" y="512" width="110" height="30" fill="#f3b93f"/>
"""


def months_drawing() -> str:
    """Gives a row of month bars that go up and down."""
    heights = (
        70, 92, 84, 110, 128, 118, 96, 84, 104, 132, 156, 178, 196, 188, 170,
        146, 128, 120, 138, 160, 150, 134, 122, 140,
    )
    bars = []
    for step, height in enumerate(heights):
        colour = "#8c93b8"
        if 10 <= step <= 15:
            colour = "#f3b93f"
        bars.append(
            f'<rect x="{252 + step * 29}" y="{570 - height}" width="21" '
            f'height="{height}" rx="4" fill="{colour}"/>'
        )
    return (
        "".join(bars)
        + '<path d="M240 572H960" stroke="#fff" stroke-width="4"/>'
    )


def scales_drawing() -> str:
    """Gives a pair of scales. Two planets lie in its pans."""
    return """
<g fill="none" stroke="#f3b93f" stroke-width="9" stroke-linecap="round"
 stroke-linejoin="round">
<path d="M600 338V590M520 592H680M436 372L764 356"/>
<path d="M436 372L372 530M436 372L500 530M764 356L694 530M764 356L834 530"
 stroke-width="5"/>
<path d="M362 530H510C506 580 366 580 362 530Z" fill="#171a45"/>
<path d="M686 530H844C840 580 690 580 686 530Z" fill="#171a45"/>
<circle cx="600" cy="352" r="13" fill="#f3b93f"/>
</g>
"""


def heart_drawing() -> str:
    """Gives a large heart. Two planets stand inside it."""
    return """
<path transform="translate(393 264) scale(17.2)" fill="#c81e33"
 fill-opacity=".28" stroke="#f3b93f" stroke-width=".6" stroke-linejoin="round"
 d="M12 20C5 15 3 12 3 8.5 3 4 9 3 12 7c3-4 9-3 9 1.5 0 3.5-2 6.5-9 11.5z"/>
"""


def sparks_drawing() -> str:
    """Gives lines between the planets, as in a star map, and some sparks."""
    sparks = []
    places = (
        (446, 480, 32), (704, 342, 26), (520, 336, 17), (392, 578, 20),
        (758, 520, 36), (90, 340, 26), (1096, 420, 22),
    )
    for x, y, size in places:
        inner = size * 0.26
        sparks.append(
            f'<path d="M{x} {y - size}L{x + inner} {y - inner}L{x + size} {y}'
            f'L{x + inner} {y + inner}L{x} {y + size}L{x - inner} {y + inner}'
            f'L{x - size} {y}L{x - inner} {y - inner}Z"/>'
        )
    return (
        '<path d="M212 522L346 376L600 462L858 382L992 528" fill="none" '
        'stroke="#f3b93f" stroke-width="4" stroke-dasharray="2 12" '
        'stroke-linecap="round"/>'
        f'<g fill="#f3b93f">{"".join(sparks)}</g>'
    )


def match_drawing() -> str:
    """Gives two large rings that share a part. A planet stands in each."""
    return """
<g fill="#f3b93f" fill-opacity=".12" stroke="#f3b93f" stroke-width="8">
<circle cx="520" cy="432" r="150"/><circle cx="680" cy="432" r="150"/></g>
"""


def talk_drawing() -> str:
    """Gives two speech bubbles. A planet stands in each."""
    return """
<g fill="#c81e33" fill-opacity=".28" stroke="#f3b93f" stroke-width="8"
 stroke-linejoin="round">
<path d="M250 320H560V506H420L360 570V506H250Z"/>
<path d="M640 340H950V526H860V590L800 526H640Z"/></g>
"""


def coins_drawing() -> str:
    """Gives five piles of coins that grow from left to right."""
    piles = []
    for step, count in enumerate((2, 3, 5, 6, 8)):
        x = 390 + step * 105
        for coin in range(count):
            y = 576 - coin * 27
            piles.append(
                f'<ellipse cx="{x}" cy="{y}" rx="44" ry="16" fill="#f3b93f" '
                'stroke="#171a45" stroke-width="4"/>'
            )
    return "".join(piles)


def calendar_drawing() -> str:
    """Gives the sheet of a calendar with three golden days."""
    squares = []
    for row in range(4):
        for column in range(7):
            colour = "#3d4176"
            if (row, column) in ((0, 4), (1, 2), (2, 5)):
                colour = "#f3b93f"
            squares.append(
                f'<rect x="{366 + column * 68}" y="{320 + row * 66}" '
                f'width="58" height="56" rx="8" fill="{colour}"/>'
            )
    return (
        '<rect x="344" y="276" width="512" height="324" rx="20" '
        'fill="#262a5c"/><rect x="344" y="276" width="512" height="30" '
        'rx="12" fill="#c81e33"/>' + "".join(squares)
    )


def globe_drawing() -> str:
    """Gives a globe with three lines that cross it."""
    return """
<circle cx="600" cy="436" r="158" fill="#262a5c" stroke="#8c93b8"
 stroke-width="4"/>
<g fill="none" stroke="#8c93b8" stroke-width="3"><path d="M442 436H758"/>
<ellipse cx="600" cy="436" rx="80" ry="158"/><path d="M600 278V594"/>
<path d="M466 352H734M466 520H734"/></g>
<g fill="none" stroke="#f3b93f" stroke-width="8" stroke-linecap="round">
<path d="M380 560C520 560 560 320 800 300"/><path d="M520 262V610"/></g>
<path d="M400 320C560 330 640 560 820 570" fill="none" stroke="#c81e33"
 stroke-width="8" stroke-linecap="round"/>
"""


def knot_drawing() -> str:
    """Gives an endless loop. Rahu and Ketu stand in its two ends."""
    return """
<path d="M600 440C520 300 280 300 280 440S520 580 600 440S920 300 920 440
S680 580 600 440Z" fill="none" stroke="#f3b93f" stroke-width="10"/>
"""


def numbers_drawing() -> str:
    """Gives the numbers 1 to 9, one of them golden."""
    numbers = []
    for number in range(1, 10):
        x = 360 + (number - 1) % 5 * 120
        y = 400
        if number > 5:
            x = 420 + (number - 6) * 120
            y = 530
        fill, text_colour = "#262a5c", "#fff"
        if number == 5:
            fill, text_colour = "#f3b93f", "#171a45"
        numbers.append(
            f'<circle cx="{x}" cy="{y}" r="52" fill="{fill}" '
            'stroke="#f3b93f" stroke-width="4"/>'
            f'<text x="{x}" y="{y + 22}" font-size="62" font-weight="600" '
            f'fill="{text_colour}">{number}</text>'
        )
    return "".join(numbers)


def year_drawing() -> str:
    """Gives three rows of twelve month boxes, some of them filled."""
    filled = ((6, 7, 8, 9), (0, 1, 2, 10, 11), (3, 4, 5))
    boxes = []
    for row, months in enumerate(filled):
        for month in range(12):
            look = 'fill="#8c93b8" fill-opacity=".45"'
            if month in months:
                look = 'fill="#f3b93f"'
            boxes.append(
                f'<rect x="{252 + month * 58}" y="{306 + row * 84}" '
                f'width="44" height="62" rx="9" {look}/>'
            )
    return "".join(boxes)


REPORT_DRAWINGS = {
    "year": year_drawing,
    "milan": match_drawing,
    "harmony": talk_drawing,
    "wealth": coins_drawing,
    "muhurta": calendar_drawing,
    "places": globe_drawing,
    "karmic": knot_drawing,
    "numerology": numbers_drawing,
    "spouse": timeline_drawing,
    "career": months_drawing,
    "business": scales_drawing,
    "love": heart_drawing,
    "yogas": sparks_drawing,
}


def read_art(name: str) -> str:
    """Takes "_planets.svg" or "_zodiac.svg". Gives its drawings."""
    text = (WEB / "templates" / name).read_text(encoding="utf-8")
    return Template(text).render()


def placed(planets: tuple) -> str:
    """Takes planets with left, top and size. Gives them as SVG."""
    drawn = []
    for name, left, top, size in planets:
        drawn.append(
            f'<use href="#p-{name}" x="{left}" y="{top}" '
            f'width="{size}" height="{size}"/>'
        )
    return "".join(drawn)


def orbits() -> str:
    """Gives the thin circles in the background."""
    circles = []
    for radius in (220, 340, 460, 580):
        circles.append(f'<circle cx="600" cy="540" r="{radius}"/>')
    return "".join(circles)


def share_page() -> str:
    """Gives the HTML of the picture shown when the site's link is shared."""
    sprite = read_art("_planets.svg")
    font = (STATIC / "fonts" / "eczar-latin.woff2").as_uri()
    small = (STATIC / "fonts" / "mukta-400-latin.woff2").as_uri()
    return f"""<!doctype html><meta charset="utf-8"><style>
@font-face {{ font-family: B; src: url({font}); font-weight: 400 800; }}
@font-face {{ font-family: M; src: url({small}); }}
body {{ margin: 0; background: #1b1845; }}
.sprite {{ position: absolute; }}
text {{ font-family: B; text-anchor: middle; }}
</style>{sprite}
<svg width="1200" height="630" style="display:block">
<g fill="none" stroke="#fff" stroke-opacity=".2" stroke-width="2">
{orbits()}</g>{placed(PLANETS)}
<text x="600" y="150" font-size="120" font-weight="600" fill="#f3b93f">{SITE_NAME}</text>
<text x="600" y="236" font-size="46" style="font-family: M" fill="#fff">Your free kundli, drawn from the real sky</text>
</svg>"""


def report_page(report) -> str:
    """Takes a paid report. Gives the HTML of the picture for its links."""
    sprite = read_art("_planets.svg")
    font = (STATIC / "fonts" / "eczar-latin.woff2").as_uri()
    small = (STATIC / "fonts" / "mukta-400-latin.woff2").as_uri()
    drawing = REPORT_DRAWINGS[report.id]()
    title_size = 74
    if len(report.title) > 22:
        title_size = 62
    title = escape(report.title)
    promise = escape(report.promise)
    planets = placed(REPORT_PLANETS[report.id])
    return f"""<!doctype html><meta charset="utf-8"><style>
@font-face {{ font-family: B; src: url({font}); font-weight: 400 800; }}
@font-face {{ font-family: M; src: url({small}); }}
body {{ margin: 0; background: #1b1845; }}
.sprite {{ position: absolute; }}
text {{ font-family: B; text-anchor: middle; }}
</style>{sprite}
<svg width="1200" height="630" style="display:block">
<g fill="none" stroke="#fff" stroke-opacity=".14" stroke-width="2">
{orbits()}</g>{drawing}{planets}
<text x="600" y="84" font-size="52" font-weight="600" fill="#f3b93f">{SITE_NAME}</text>
<text x="600" y="172" font-size="{title_size}" font-weight="600" fill="#fff">{title}</text>
<text x="600" y="232" font-size="{min(36, 2250 // len(report.promise))}" style="font-family: M" fill="#d4d8f3">{promise}</text>
</svg>"""


def single_page(sprite: str, drawing_id: str, size: int) -> str:
    """Takes one drawing of a sprite. Gives a page with only that drawing."""
    look = ""
    if drawing_id.startswith("z-"):
        # The signs are lines. The planets bring their own colours.
        look = (
            'fill="none" stroke="#f3b93f" stroke-width="1.7" '
            'stroke-linecap="round" stroke-linejoin="round"'
        )
    return f"""<!doctype html><meta charset="utf-8"><style>
body {{ margin: 0; }}
.sprite {{ position: absolute; }}
</style>{sprite}
<svg width="{size}" height="{size}" style="display:block" {look}>
<use href="#{drawing_id}" width="{size}" height="{size}"/></svg>"""


def icon_file(pictures: list[bytes]) -> bytes:
    """Takes PNG pictures in the order of ICON_SIZES. Gives an .ico file."""
    header = struct.pack("<HHH", 0, 1, len(pictures))
    entries = b""
    offset = len(header) + 16 * len(pictures)
    for size, picture in zip(ICON_SIZES, pictures):
        entries += struct.pack(
            "<BBBBHHII", size, size, 0, 0, 1, 32, len(picture), offset
        )
        offset += len(picture)
    return header + entries + b"".join(pictures)


def draw_share_pictures(page: Page) -> None:
    """Takes a browser page. Draws share.png and one picture per report."""
    # A file inside the static folder, because only then the font may load.
    page_file = STATIC / "share-page.tmp.html"
    page.set_viewport_size({"width": 1200, "height": 630})
    try:
        page_file.write_text(share_page(), encoding="utf-8")
        page.goto(page_file.as_uri())
        page.evaluate("document.fonts.ready")
        page.screenshot(path=STATIC / "share.png")
        for report in EVERY_REPORT:
            page_file.write_text(report_page(report), encoding="utf-8")
            page.goto(page_file.as_uri())
            page.evaluate("document.fonts.ready")
            page.screenshot(path=STATIC / f"share-{report.id}.png")
    finally:
        page_file.unlink()


def draw_icon(page: Page) -> None:
    """Takes a browser page. Draws the small icon of the browser tab."""
    pictures = []
    for size in ICON_SIZES:
        page.set_viewport_size({"width": size, "height": size})
        page.goto((STATIC / "icon.svg").as_uri())
        pictures.append(page.screenshot(omit_background=True))
    (STATIC / "favicon.ico").write_bytes(icon_file(pictures))


def draw_art(page: Page) -> None:
    """Takes a browser page. Draws the planets and signs for PDF files."""
    ART.mkdir(parents=True, exist_ok=True)
    # Away from the icon, because an SVG file cannot be replaced by a page.
    page.goto("about:blank")
    # Without the soft light around the planets, which would make every PDF
    # file about 100 KB larger.
    planets = re.sub(
        r'<circle [^>]*fill="url\(#h-[a-z]+\)"/>', "", read_art("_planets.svg")
    )
    page.set_viewport_size({"width": PLANET_SIZE, "height": PLANET_SIZE})
    for name in PLANET_NAMES:
        html = single_page(planets, f"p-{name}", PLANET_SIZE)
        page.set_content(html)
        page.screenshot(path=ART / f"{name}.png", omit_background=True)
    signs = read_art("_zodiac.svg")
    page.set_viewport_size({"width": SIGN_SIZE, "height": SIGN_SIZE})
    for number in range(12):
        html = single_page(signs, f"z-{number}", SIGN_SIZE)
        page.set_content(html)
        page.screenshot(path=ART / f"sign-{number}.png", omit_background=True)


def main() -> None:
    """Draws all files."""
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge")
        page = browser.new_page()
        draw_share_pictures(page)
        draw_icon(page)
        draw_art(page)
        browser.close()


if __name__ == "__main__":
    main()
