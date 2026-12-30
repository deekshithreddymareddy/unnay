"""Build vama_web/data/places.tsv from GeoNames files (CC BY 4.0).

Download these from https://download.geonames.org/export/dump/ into a folder,
and unzip the two zip files:
    cities500.zip, IN.zip, admin1CodesASCII.txt, admin2Codes.txt,
    countryInfo.txt

python scripts/build_places.py <folder>

The list holds:
1. Every Indian place in cities500.
2. The main town of every Indian mandal, tehsil, taluk or block. cities500
   leaves out many of these, such as Akole and Akkalkot, because GeoNames
   has no population for them. They come from the full India file, IN.txt.
3. Towns of 15,000 people or more in other countries.
"""

import csv
import re
import sys
from collections import Counter
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))

from vama_web.places import distance_km, search_key  # noqa: E402

OUTPUT = PROJECT / "vama_web" / "data" / "places.tsv"
MIN_POPULATION_ABROAD = 15_000

# City districts duplicate the city itself; the rest no longer exist.
SKIP_FEATURES = {"PPLX", "PPLQ", "PPLH", "PPLW"}

# Other spellings people may type, such as Bangalore for Bengaluru.
OTHER_NAME = re.compile(r"[A-Z][a-z]+(?: [A-Z][a-z]+)*")

# A town this close to the middle of its mandal, with the same name, is taken
# to be its main town.
SAME_TOWN_KM = 40

# Words that describe the area and are not part of the town's name. Without
# them "Nashik Rural" is Nashik, which is already in the list.
AREA_WORDS = re.compile(
    r"(?: \(?(?:Taluka?|Tah?e?sil|Mandal|Block|Circle|District|SDO|EAC|ADC|HQ"
    r"|Sadar|Rural|Urban|Gramin|North|South|East|West|Central|I{1,3})\)?)+$"
)

# All of India keeps one time. GeoNames gives a few areas at the border the
# time zone of the neighbouring country, which would spoil the lagna.
INDIAN_TIME = "Asia/Kolkata"

# India counts these areas as its own, and a map or list that shows them as
# another country's can be an offence there. So they stand without a country.
# Their clocks do run on Pakistan's time, which the lagna needs.
WITHOUT_COUNTRY = {
    "Azad Kashmir, Pakistan": "Kashmir",
    "Gilgit-Baltistan, Pakistan": "Gilgit-Baltistan",
}

# Column numbers in the GeoNames files.
ID, NAME, OTHER_NAMES, LATITUDE, LONGITUDE = 0, 2, 3, 4, 5
FEATURE_CLASS, FEATURE, COUNTRY = 6, 7, 8
STATE, DISTRICT, POPULATION, TIMEZONE = 10, 11, 14, 17


def read_rows(path: Path):
    """Takes a GeoNames file. Gives its rows one by one, as lists of text."""
    with path.open(encoding="utf-8", newline="") as file:
        yield from csv.reader(file, delimiter="\t", quoting=csv.QUOTE_NONE)


def position(row: list[str]) -> tuple[float, float]:
    """Takes a GeoNames row. Gives its latitude and longitude as numbers."""
    return float(row[LATITUDE]), float(row[LONGITUDE])


def other_names(row: list[str]) -> list[str]:
    """Takes a GeoNames row. Gives its other spellings in plain letters."""
    found = set()
    for other in row[OTHER_NAMES].split(","):
        if len(other) < 4 or other == row[NAME]:
            continue
        if OTHER_NAME.fullmatch(other):
            found.add(other)
    return sorted(found)


def read_cities(path: Path) -> list[list[str]]:
    """Takes cities500.txt. Gives the rows to keep from it."""
    kept = []
    for row in read_rows(path):
        if row[FEATURE] in SKIP_FEATURES or not row[TIMEZONE]:
            continue
        is_indian = row[COUNTRY] == "IN"
        if not is_indian and int(row[POPULATION]) < MIN_POPULATION_ABROAD:
            continue
        kept.append(row)
    return kept


def nearest_within(
    middle: tuple[float, float], rows: list[list[str]]
) -> list[str] | None:
    """Takes a point and rows. Gives the nearest row within SAME_TOWN_KM."""
    best = None
    best_distance = SAME_TOWN_KM
    for row in rows:
        distance = distance_km(*middle, *position(row))
        if distance <= best_distance:
            best = row
            best_distance = distance
    return best


def read_missing_towns(
    path: Path, cities: list[list[str]]
) -> list[list[str]]:
    """Takes IN.txt and the rows already kept.

    Gives one row for every mandal or tehsil whose town is not in the list. If
    GeoNames has no town of that name, the row is the middle of the area. That
    is close enough: 10 km east or west moves the lagna by about 0.1 degree.
    """
    listed: dict[str, list[list[str]]] = {}
    # Name, state and district of every listed place, to avoid doubles.
    taken = set()
    for row in cities:
        if row[COUNTRY] != "IN":
            continue
        names = {search_key(row[NAME])}
        for other in row[OTHER_NAMES].split(","):
            names.add(search_key(other))
        for name in names:
            listed.setdefault(name, []).append(row)
            taken.add((name, row[STATE], row[DISTRICT]))

    towns: dict[str, list[list[str]]] = {}
    areas = []
    for row in read_rows(path):
        if not row[TIMEZONE]:
            continue
        if row[FEATURE_CLASS] == "P" and row[FEATURE] not in SKIP_FEATURES:
            towns.setdefault(search_key(row[NAME]), []).append(row)
        elif row[FEATURE] == "ADM3":
            areas.append(row)

    missing = []
    for area in areas:
        area_name = AREA_WORDS.sub("", area[NAME])
        key = search_key(area_name)
        if len(key) < 3:
            continue
        # The middle of a large area can be far from its town, so the name and
        # district are compared as well as the distance.
        if (key, area[STATE], area[DISTRICT]) in taken:
            continue
        middle = position(area)
        if nearest_within(middle, listed.get(key, [])):
            continue
        town = nearest_within(middle, towns.get(key, []))
        if town is None:
            town = list(area)
            town[NAME] = area_name
        else:
            town = list(town)
        # An area's population is not the town's. Zero sorts it after the
        # towns whose size is known.
        town[POPULATION] = "0"
        town[TIMEZONE] = INDIAN_TIME
        missing.append(town)
        # Two areas can share one town, such as Urban and Rural.
        listed.setdefault(key, []).append(town)
        taken.add((key, area[STATE], area[DISTRICT]))
        taken.add((key, town[STATE], town[DISTRICT]))
    return missing


def main(folder: Path) -> None:
    """Takes the folder with the downloads. Writes places.tsv."""
    states = {}
    for row in read_rows(folder / "admin1CodesASCII.txt"):
        states[row[0]] = row[2]
    districts = {}
    for row in read_rows(folder / "admin2Codes.txt"):
        districts[row[0]] = row[2]
    countries = {}
    for row in read_rows(folder / "countryInfo.txt"):
        if not row[0].startswith("#"):
            countries[row[0]] = row[4]

    cities = read_cities(folder / "cities500.txt")
    missing = read_missing_towns(folder / "IN.txt", cities)

    places = []
    for row in cities + missing:
        name = row[NAME]
        state_code = f"{row[COUNTRY]}.{row[STATE]}"
        region = []
        for part in (states.get(state_code, ""), countries[row[COUNTRY]]):
            if part and part != name:
                region.append(part)
        district = districts.get(f"{state_code}.{row[DISTRICT]}", "")
        district = district.removeprefix("District ")
        district = district.removesuffix(" District")
        places.append({
            "id": row[ID],
            "name": name,
            "region": WITHOUT_COUNTRY.get(
                ", ".join(region), ", ".join(region)
            ),
            "district": district,
            "latitude": row[LATITUDE],
            "longitude": row[LONGITUDE],
            "tz": row[TIMEZONE],
            "population": int(row[POPULATION]),
            "others": "|".join(other_names(row)),
        })

    # Show the district only where two places would otherwise look the same.
    same = Counter((p["name"], p["region"]) for p in places)
    for place in places:
        district = place.pop("district")
        if same[place["name"], place["region"]] > 1 and district:
            place["region"] = f"{district} district, {place['region']}"

    places.sort(key=lambda p: (-p["population"], p["name"], p["id"]))
    OUTPUT.parent.mkdir(exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(
            file, places[0].keys(), delimiter="\t", lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(places)
    print(f"{len(cities)} from cities500, {len(missing)} more Indian towns")
    print(f"{len(places)} places written to {OUTPUT}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
