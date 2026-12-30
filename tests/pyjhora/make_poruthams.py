"""Works out the ten poruthams with PyJHora and saves them in poruthams.json.

PyJHora is only a test tool and lives in its own environment (see
make_reference.py). tests/test_milan_poruthams.py reads poruthams.json and
never imports PyJHora.

Run again only after changing this file:
    .venv-pyjhora\\Scripts\\python tests/pyjhora/make_poruthams.py

What is saved: for each porutham one text per pada of the bride (0 to 107),
with one letter per pada of the groom (0 to 107): "1" if PyJHora finds that
the porutham matches, "0" if not. A pada is star * 4 + pada - 1.

PyJHora has a South Indian method for most of them. For Stree Deergha and
Rajju its North Indian method is used, because that is the plain rule of the
Tamil tables (more than 13 stars on; two stars in different rajjus); its
South Indian versions add a rule of their own.
"""

import json
from pathlib import Path

from make_reference import load_pyjhora

FOLDER = Path(__file__).resolve().parent
PORUTHAMS_FILE = FOLDER / "poruthams.json"

ORDER = (
    "dina", "gana", "mahendra", "stree", "yoni", "rasi", "rasi_lord",
    "vasya", "rajju", "vedha",
)


def checks_for(tools, bride: int, groom: int) -> dict[str, bool]:
    """Takes the padas (0 to 107) of the two Moons. Gives PyJHora's ten
    results. PyJHora counts stars from 1 and wants the groom first.
    """
    stars = (groom // 4 + 1, groom % 4 + 1, bride // 4 + 1, bride % 4 + 1)
    south = tools["class"](*stars, method=tools["south"])
    north = tools["class"](*stars, method=tools["north"])
    return {
        "dina": bool(south.dina_porutham_south()),
        "gana": bool(south.gana_porutham_south()),
        "mahendra": bool(south.mahendra_porutham()),
        "stree": bool(north.sthree_dheerga_porutham()),
        "yoni": bool(south.yoni_porutham_south()),
        "rasi": bool(south.raasi_porutham_south()),
        "rasi_lord": bool(south.raasi_adhipathi_porutham_south()),
        "vasya": bool(south.vasiya_porutham_south()),
        "rajju": bool(north.rajju_porutham()),
        "vedha": bool(south.vedha_porutham()),
    }


def main() -> None:
    """Saves the ten results for all 108 x 108 pairs of padas."""
    jhora = load_pyjhora()
    from jhora.horoscope.match.compatibility import Ashtakoota

    style = jhora.const.CHART_STYLE
    tools = {
        "class": Ashtakoota, "south": style.SOUTH_INDIAN_REGULAR,
        "north": style.NORTH_INDIAN,
    }
    tables = {name: [] for name in ORDER}
    for bride in range(108):
        rows = {name: "" for name in ORDER}
        for groom in range(108):
            for name, value in checks_for(tools, bride, groom).items():
                rows[name] += "1" if value else "0"
        for name in ORDER:
            tables[name].append(rows[name])
    PORUTHAMS_FILE.write_text(json.dumps({
        "made_with": "PyJHora 5.0.6; North Indian method for Stree Deergha "
                     "and Rajju, South Indian method for the others",
        "order": ORDER, "tables": tables,
    }, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("saved", PORUTHAMS_FILE)


if __name__ == "__main__":
    main()
