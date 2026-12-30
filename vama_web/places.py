"""Offline search over the bundled list of birth places."""

import csv
import math
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .place_scripts import (
    AS_IN_TAMIL, in_indian_script, in_tamil, sounds_of_english,
    sounds_of_indian,
)

PLACES_FILE = Path(__file__).parent / "data" / "places.tsv"
EARTH_RADIUS_KM = 6371.0
# The list is sorted by population. A city abroad this near its top comes
# before Indian villages of the same name: "Dubai" means the city.
FAMOUS_CITIES = 2000

# How people write the state or country after a town, and the words for it in
# our list. The old states count too: Hyderabad was in Andhra Pradesh until
# 2014, and birth certificates say so.
REGION_WORDS = {
    "ap": "andhra pradesh", "ts": "telangana", "tg": "telangana",
    "tn": "tamil nadu", "ka": "karnataka", "kl": "kerala",
    "mh": "maharashtra", "gj": "gujarat", "rj": "rajasthan",
    "up": "uttar pradesh", "mp": "madhya pradesh", "wb": "west bengal",
    "pb": "punjab", "hr": "haryana", "hp": "himachal pradesh",
    "jk": "jammu and kashmir", "uk": "uttarakhand", "jh": "jharkhand",
    "cg": "chhattisgarh", "od": "odisha", "orissa": "odisha",
    "uttaranchal": "uttarakhand", "tamilnadu": "tamil nadu",
    "br": "bihar", "as": "assam", "bharat": "india",
    "usa": "united states", "us": "united states",
    "uae": "united arab emirates", "england": "united kingdom",
}
SECOND_MEANINGS = {"uk": "united kingdom"}
OLD_STATES = {
    "telangana": "andhra pradesh", "uttarakhand": "uttar pradesh",
    "jharkhand": "bihar", "chhattisgarh": "madhya pradesh",
    "ladakh": "jammu and kashmir",
}
# Words around a town's name that say nothing about which town it is.
EMPTY_WORDS = {
    "city", "town", "village", "district", "dist", "state", "near", "rural",
    "urban", "the", "and", "ncr",
}
# Shorter names are too alike to guess a spelling mistake.
SHORTEST_GUESS = 5


@dataclass(frozen=True)
class Place:
    id: str
    name: str
    region: str
    latitude: float
    longitude: float
    tz: str

    @property
    def label(self) -> str:
        """The full name shown to people, such as "Pune, Maharashtra, India"."""
        if self.region:
            return f"{self.name}, {self.region}"
        return self.name


def search_key(text: str) -> str:
    """Takes any text. Gives it in lower case, without accents or punctuation."""
    text = unicodedata.normalize("NFKD", text)
    kept = []
    for character in text:
        if unicodedata.combining(character):
            continue
        if character.isalnum():
            kept.append(character)
        else:
            kept.append(" ")
    return " ".join("".join(kept).lower().split())


def distance_km(
    latitude_1: float, longitude_1: float,
    latitude_2: float, longitude_2: float,
) -> float:
    """Takes two points in degrees. Gives the distance over the ground in km."""
    north_1 = math.radians(latitude_1)
    north_2 = math.radians(latitude_2)
    half_north = (north_2 - north_1) / 2
    half_east = math.radians(longitude_2 - longitude_1) / 2
    part = (
        math.sin(half_north) ** 2
        + math.cos(north_1) * math.cos(north_2) * math.sin(half_east) ** 2
    )
    # Rounding can push this a hair above 1 for opposite sides of the Earth.
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(min(1.0, part)))


def is_one_slip(typed: str, name: str) -> bool:
    """Takes two texts. Gives True if one letter was left out, added or
    changed, or two neighbours were swapped."""
    if typed == name:
        return False
    start = 0
    shorter = min(len(typed), len(name))
    while start < shorter and typed[start] == name[start]:
        start += 1
    rest, other = typed[start:], name[start:]
    return (
        rest[1:] == other or rest == other[1:] or rest[1:] == other[1:]
        or (rest[:2] == other[1::-1] and rest[2:] == other[2:])
    )


def region_fits(words: list[str], label: str) -> bool:
    """Takes the words typed after a town, and a place's label as a search
    key. Gives True if every word belongs to the state or country."""
    known = set(label.split())
    for state, before in OLD_STATES.items():
        if state in known:
            known |= set(before.split())
    for word in words:
        meanings = [word]
        for short_names in (REGION_WORDS, SECOND_MEANINGS):
            if word in short_names:
                meanings.append(short_names[word])
        fits = word in EMPTY_WORDS or any(
            set(meaning.split()) <= known for meaning in meanings
        )
        if not fits and len(word) >= SHORTEST_GUESS:
            fits = any(is_one_slip(word, right) for right in known)
        if not fits:
            return False
    return True


class PlaceIndex:
    """The whole list in memory, with search by name and by position."""

    def __init__(self, path: Path = PLACES_FILE) -> None:
        """Takes the list file and reads it."""
        self._by_id: dict[str, Place] = {}
        self._heard: dict[bool, dict[str, list[Place]]] = {}
        self._search: list[tuple[Place, bool, str, str, tuple[str, ...]]] = []
        with path.open(encoding="utf-8", newline="") as file:
            # The file is sorted by population, largest first.
            for row in csv.DictReader(file, delimiter="\t"):
                place = Place(
                    row["id"], row["name"], row["region"],
                    float(row["latitude"]), float(row["longitude"]), row["tz"],
                )
                self._by_id[place.id] = place
                others = []
                for other in row["others"].split("|"):
                    if other:
                        others.append(search_key(other))
                self._search.append((
                    place,
                    place.region.endswith("India"),
                    search_key(place.name),
                    search_key(place.label),
                    tuple(others),
                ))

    def get(self, place_id: str) -> Place | None:
        """Takes a place id. Gives the place, or None if there is no such id."""
        return self._by_id.get(place_id)

    def nearest_by_zone(
        self, latitude: float, longitude: float
    ) -> list[tuple[Place, float]]:
        """Takes a point. Gives the nearest place of each time zone.

        Each comes with its distance in km, and the nearest of all is first.
        """
        best: dict[str, tuple[Place, float]] = {}
        for place in self._by_id.values():
            distance = distance_km(
                latitude, longitude, place.latitude, place.longitude
            )
            if place.tz not in best or distance < best[place.tz][1]:
                best[place.tz] = (place, distance)
        return sorted(best.values(), key=lambda item: item[1])

    def exact_matches(self, text: str) -> list[Place]:
        """Takes typed text. Gives places with exactly this name or spelling."""
        query = search_key(text[:80])
        found = []
        for place, _indian, name, label, others in self._search:
            if query == name or query == label or query in others:
                found.append(place)
        return found

    def search(self, text: str, limit: int = 8) -> list[Place]:
        """Takes typed text. Gives the best matches, best first.

        Large cities of exactly this name come first, then Indian places
        before others, then larger places before smaller. "Bangalore,
        Karnataka" and "Hyderabad, India" are found by the name in front.
        """
        query = search_key(text[:80])
        if len(query) < 2:
            return []
        found = []
        for order, (place, indian, name, label, others) in enumerate(
            self._search
        ):
            if name == query or label == query:
                rank = 0
            elif query in others:
                rank = 1
            elif name.startswith(query) or label.startswith(query):
                rank = 2
            elif any(other.startswith(query) for other in others):
                rank = 3
            else:
                continue
            famous = rank == 0 and order < FAMOUS_CITIES
            group = 0 if famous else 1 if indian else 2
            found.append((group, rank, order, place))
        if not found:
            return self._search_with_region(query)[:limit]
        found.sort(key=lambda item: item[:3])
        best = found[:limit]
        # A town abroad with exactly this name must not drop out of the list
        # because many Indian names start like it ("Male").
        if not any(item[1] == 0 for item in best):
            exact = [item for item in found if item[1] == 0][:1]
            best = best[:limit - len(exact)] + exact
        return [item[3] for item in best]

    def _search_with_region(self, query: str) -> list[Place]:
        """Takes a search key that no place starts with. Gives the places
        whose name is its beginning and whose state or country is the rest."""
        words = query.split()
        while words and words[0] in EMPTY_WORDS:
            words = words[1:]
        for size in range(len(words), 0, -1):
            town, region = " ".join(words[:size]), words[size:]
            found = [
                place for place, _indian, name, label, others in self._search
                if (name == town or town in others)
                and region_fits(region, label)
            ]
            if found:
                return found
        return []

    def suggest(self, text: str, limit: int = 8) -> list[Place]:
        """Takes typed text. Gives what search finds. If nothing in India
        starts like it and no place has this name, places whose name is one
        slip away come first, such as "Banglore". Those are guesses, so the
        person must pick one. A name in an Indian script is found by ear."""
        if in_indian_script(text):
            return self._by_ear(text[:80])[:limit]
        found = self.search(text, limit)
        if any(place.region.endswith("India") for place in found):
            return found
        if found and self.exact_matches(text):
            return found
        guesses = self._one_slip_away(search_key(text[:80]).split())
        if found:
            # Something abroad starts like it, so only Indian guesses count.
            guesses = [
                place for place in guesses if place.region.endswith("India")
            ]
        found = [place for place in found if place not in guesses]
        return (guesses + found)[:limit]

    def _by_ear(self, text: str) -> list[Place]:
        """Takes a town in an Indian script, perhaps with its state after a
        comma. Gives the Indian places that sound like it, largest first."""
        town = text.split(",")[0]
        by_sound = self._sounds(in_tamil(town))
        found = []
        for nasal in "nm":
            wanted = sounds_of_indian(town, nasal)
            if in_tamil(town):
                wanted = wanted.translate(AS_IN_TAMIL)
            # One consonant, as in "Goa", fits too many places.
            if len(wanted) > 1:
                found += [place for place in by_sound.get(wanted, [])
                          if place not in found]
        return found

    def _sounds(self, tamil: bool) -> dict[str, list[Place]]:
        """Takes whether the sounds are those that Tamil writes. Gives the
        Indian places by their sounds. Made when first needed, then kept."""
        if tamil not in self._heard:
            by_sound: dict[str, list[Place]] = {}
            for place, indian, name, _label, others in self._search:
                if not indian:
                    continue
                keys = {sounds_of_english(known) for known in (name, *others)
                        if known.isascii()}
                if tamil:
                    keys = {key.translate(AS_IN_TAMIL) for key in keys}
                for key in keys:
                    by_sound.setdefault(key, []).append(place)
            self._heard[tamil] = by_sound
        return self._heard[tamil]

    def _one_slip_away(self, words: list[str]) -> list[Place]:
        """Takes the typed words. Gives the places whose name is one slip
        away from them, or from the words before the state or country."""
        for size in range(len(words), 0, -1):
            town, region = " ".join(words[:size]), words[size:]
            if len(town) < SHORTEST_GUESS:
                break
            # With one slip, the first or the second half is still right.
            half = len(town) // 2
            first, second = town[:half], town[half + 1:]
            lengths = range(len(town) - 1, len(town) + 2)
            guesses = []
            for place, indian, name, label, others in self._search:
                for known in (name, *others):
                    if (
                        len(known) in lengths
                        and (known.startswith(first) or known.endswith(second))
                        and is_one_slip(town, known)
                        and region_fits(region, label)
                    ):
                        guesses.append((not indian, len(guesses), place))
                        break
            if guesses:
                guesses.sort(key=lambda item: item[:2])
                return [item[2] for item in guesses]
        return []


@lru_cache(maxsize=1)
def default_index() -> PlaceIndex:
    """Gives the bundled list, read from disk only the first time."""
    return PlaceIndex()
