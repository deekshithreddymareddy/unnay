"""Birth stars in the lists of forms and in web addresses.

A star with its pada, such as "rohini-2", is shared by millions of people, so
an address that holds two of them says nothing about who they are.
"""

from functools import lru_cache
from urllib.parse import quote

from vama.constants import NAKSHATRAS, RASHIS
from vama.matching import MoonPlace, place_of_pada

PADAS = (1, 2, 3, 4)


def star_id(moon: MoonPlace) -> str:
    """Takes a Moon. Gives its name in an address, such as "rohini-2"."""
    name = NAKSHATRAS[moon.star].lower().replace(" ", "-")
    return f"{name}-{moon.pada}"


@lru_cache(maxsize=1)
def moons_by_id() -> dict[str, MoonPlace]:
    """Gives all 108 star padas by their name in an address."""
    found = {}
    for star in range(len(NAKSHATRAS)):
        for pada in PADAS:
            moon = place_of_pada(star, pada)
            found[star_id(moon)] = moon
    return found


@lru_cache(maxsize=1)
def star_choices() -> tuple[dict, ...]:
    """Gives the 27 stars with their padas, for the lists of the forms."""
    groups = []
    for star, name in enumerate(NAKSHATRAS):
        padas = []
        for pada in PADAS:
            moon = place_of_pada(star, pada)
            padas.append({
                "id": star_id(moon),
                "text": f"{name} pada {pada} ({RASHIS[moon.sign]})",
            })
        groups.append({"name": name, "padas": tuple(padas)})
    return tuple(groups)


def whatsapp_link(text: str) -> str:
    """Takes a text. Gives the address that opens WhatsApp with it. The
    person chooses there who gets it."""
    return f"https://wa.me/?text={quote(text, safe='')}"
