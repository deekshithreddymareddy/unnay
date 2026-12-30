"""Read and check the birth details form."""

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

from vama import Chart, calculate_chart
from vama.birthtime import ClockChangeError
from vama.chart import MAX_LATITUDE

from .places import Place, PlaceIndex
from .plain_digits import plain_digits

DATE_FIELDS = ("day", "month", "year")
FIELDS = (
    "day", "month", "year", "hour", "minute", "ampm", "place", "place_text",
    "place_choice",  # picked from the list shown when the text was unclear
    "latitude", "longitude",  # typed when the town is not in the list
    "clock_town",  # picked when those are near a time zone border
)
FIRST_YEAR = 1900

# Typed coordinates take the time zone of the nearest listed town. Further away
# than this the time zone would be a guess, and a wrong one spoils the lagna.
MAX_TOWN_DISTANCE_KM = 200

# If a town this near keeps another time, the person is asked which one counts.
BORDER_DISTANCE_KM = 50

DECIMAL_NUMBER = re.compile(r"[+-]?[0-9]{1,10}(\.[0-9]{0,10})?")


@dataclass
class BirthForm:
    """What was typed, what is wrong with it, and the chart if all is well."""

    values: dict[str, str]
    errors: dict[str, str] = field(default_factory=dict)
    choices: list[Place] = field(default_factory=list)
    clock_choices: list[Place] = field(default_factory=list)
    local_time: datetime | None = None
    place: Place | None = None
    nearest_town: str = ""  # gave the time zone, if coordinates were typed
    chart: Chart | None = None

    @property
    def born_text(self) -> str:
        """The birth time in words, such as "1 June 1995, 2:30 PM"."""
        time = f"{self.local_time:%I:%M %p}".lstrip("0")
        return f"{self.local_time.day} {self.local_time:%B %Y}, {time}"

    def birth_details(self) -> dict:
        """Gives the checked details to save. Use only when errors is empty.

        Kept in full, so a later change to the place list cannot affect them.
        """
        return {
            "local_time": self.local_time.isoformat(),
            "latitude": self.place.latitude,
            "longitude": self.place.longitude,
            "tz": self.place.tz,
            "born": self.born_text,
            "place": self.place.label,
            "nearest_town": self.nearest_town,
        }


def _number(text: str, low: int, high: int) -> int | None:
    """Takes typed text and a range. Gives the whole number, or None if bad."""
    text = plain_digits(text)
    if not text.isascii() or not text.isdigit():
        return None
    if len(text) > 4:
        return None
    number = int(text)
    if number < low or number > high:
        return None
    return number


def _coordinate(text: str) -> float | None:
    """Takes typed text. Gives the number, or None if it is not a plain one."""
    if not DECIMAL_NUMBER.fullmatch(text):
        return None
    return float(text)


def _read_date(form: BirthForm, today: date) -> date | None:
    """Takes the form. Gives the birth date, or None after noting an error."""
    values = form.values
    day = _number(values["day"], 1, 31)
    month = _number(values["month"], 1, 12)
    year = _number(values["year"], FIRST_YEAR, today.year)

    if year is None and values["year"]:
        # The last year comes from today's date, so it never goes stale.
        form.errors["date"] = (
            f"Enter a 4-digit year from {FIRST_YEAR} to {today.year}."
        )
        return None
    if day is None or month is None or year is None:
        form.errors["date"] = "Enter the day, month and year of birth."
        return None
    try:
        born = date(year, month, day)
    except ValueError:
        form.errors["date"] = "That date does not exist."
        return None
    if born > today:
        form.errors["date"] = "The birth date is in the future."
        return None
    return born


def read_birth_date(
    source: Mapping[str, str], now: datetime
) -> tuple[BirthForm, date | None]:
    """Takes the submitted fields and the time. Reads only the date of birth,
    for a page that needs no more. Gives the form and the date, or None."""
    form = BirthForm({
        name: source.get(name, "").strip()[:80] for name in DATE_FIELDS
    })
    # As in read_form: some places are already one day ahead.
    return form, _read_date(form, now.date() + timedelta(days=1))


def _read_time(form: BirthForm) -> tuple[int, int] | None:
    """Takes the form. Gives the 24-hour hour and minute, or None if bad.

    Nothing is chosen in advance, because someone born in the evening could
    miss a ready-made "AM" and get a wrong chart.
    """
    hour = _number(form.values["hour"], 1, 12)
    minute = _number(form.values["minute"], 0, 59)
    ampm = form.values["ampm"].upper()
    if hour is None or minute is None:
        form.errors["time"] = "Enter an hour 1 to 12, minutes 0 to 59."
        return None
    if ampm not in ("AM", "PM"):
        form.errors["time"] = "Choose AM or PM."
        return None
    if hour == 12:
        hour = 0
    if ampm == "PM":
        hour = hour + 12
    return hour, minute


def _obvious_match(
    text: str, found: list[Place], places: PlaceIndex
) -> Place | None:
    """Takes typed text and the places found for it, best first.

    Gives the place that is clearly meant, or None if the person must choose.
    "Pune" means Pune, even though other names start with the same letters.
    "Calcutta" is an old name of Kolkata and also a town in South Africa, so
    the person must choose.
    """
    if len(found) == 1:
        return found[0]
    for place in found:
        if place.label == text:
            return place
    exact = places.exact_matches(text)
    # The best match must be the same place. Otherwise "Goa" would be a town
    # abroad, although places in India were found first.
    if len(exact) == 1 and found[0] == exact[0]:
        return exact[0]
    return None


def _read_listed_place(
    form: BirthForm, places: PlaceIndex, of_birth: bool = True
) -> None:
    """Takes the form. Sets form.place from the list, or notes an error.

    of_birth is False for a form that asks for another town.
    """
    values = form.values
    text = values["place_text"]
    chosen = places.get(values["place_choice"])
    picked = places.get(values["place"])

    # The typed text wins if it was changed after a place was picked.
    if chosen and text:
        text_is_the_pick = picked is not None and picked.label == text
        if text_is_the_pick or chosen not in places.suggest(text):
            chosen = None

    if chosen:
        form.place = chosen
    elif picked and (not text or picked.label == text):
        form.place = picked
    elif text:
        found = places.search(text)
        offered = places.suggest(text)
        # With other guesses beside it, a match is not certain any more.
        if offered == found:
            form.place = _obvious_match(text, found, places)
        found = offered
        if form.place is None and found:
            form.choices = found
            form.errors["place"] = "Pick the place from the list."
        elif form.place is None and not of_birth:
            form.errors["place"] = (
                "We could not find that place. Type it in English letters "
                "and check the spelling, or type the nearest town."
            )
        elif form.place is None:
            form.errors["place"] = (
                "We could not find that place. Type it in English letters "
                "and check the spelling, type the nearest town, or enter the "
                "latitude and longitude below."
            )
    elif of_birth:
        form.errors["place"] = "Enter the town or city of birth."
    else:
        form.errors["place"] = "Enter the town or city."

    if form.place is None:
        values["place"] = ""
        return
    values["place"] = form.place.id
    values["place_text"] = form.place.label
    if abs(form.place.latitude) > MAX_LATITUDE:
        form.errors["place"] = (
            "Charts this close to the pole are not supported, because "
            "the lagna cannot be worked out reliably there."
        )


def _coordinates_text(latitude: float, longitude: float) -> str:
    """Takes degrees. Gives text such as "19.5004° N, 73.8641° E"."""
    if latitude >= 0:
        north_south = "N"
    else:
        north_south = "S"
    if longitude >= 0:
        east_west = "E"
    else:
        east_west = "W"
    return (
        f"{abs(latitude):.4f}° {north_south}, "
        f"{abs(longitude):.4f}° {east_west}"
    )


def _clock_town(
    form: BirthForm, near: list[tuple[Place, float]]
) -> Place | None:
    """Takes the nearest town of each time zone, nearest first.

    Gives the town whose time counts, or None after asking the person. At
    Attari in Punjab the nearest listed town is across the border in Pakistan,
    where clocks are half an hour behind.
    """
    nearest_distance = near[0][1]
    limit = max(BORDER_DISTANCE_KM, 2 * nearest_distance)
    towns = []
    for town, distance in near:
        if distance <= limit:
            towns.append(town)
    if len(towns) == 1:
        return towns[0]
    for town in towns:
        if town.id == form.values["clock_town"]:
            return town
    form.clock_choices = towns
    form.errors["coordinates"] = (
        "This point is close to a time zone border. Pick a town that kept the "
        "same time as the birth place."
    )
    return None


def _read_typed_coordinates(form: BirthForm, places: PlaceIndex) -> None:
    """Takes the form. Sets form.place from the numbers, or notes an error."""
    latitude = _coordinate(form.values["latitude"])
    longitude = _coordinate(form.values["longitude"])
    if latitude is None or longitude is None:
        form.errors["coordinates"] = (
            "Enter both as plain numbers, such as 19.5004 and 73.8641. To use "
            "a town instead, leave both empty."
        )
        return
    range_errors = []
    if latitude < -90 or latitude > 90:
        range_errors.append("Latitude must be from -90 to 90.")
    if longitude < -180 or longitude > 180:
        range_errors.append("Longitude must be from -180 to 180.")
    if range_errors:
        form.errors["coordinates"] = " ".join(range_errors)
        return
    if abs(latitude) > MAX_LATITUDE:
        form.errors["coordinates"] = (
            "This latitude is too close to the pole for a reliable chart. "
            "Check that latitude and longitude are not swapped."
        )
        return

    near = places.nearest_by_zone(latitude, longitude)
    if near[0][1] > MAX_TOWN_DISTANCE_KM:
        form.errors["coordinates"] = (
            "There is no town in our list near this point, so we cannot tell "
            "its time zone. Check both numbers."
        )
        return
    town = _clock_town(form, near)
    if town is None:
        return

    # The label is only the numbers, never a town's name.
    form.place = Place(
        id="", name=_coordinates_text(latitude, longitude), region="",
        latitude=latitude, longitude=longitude, tz=town.tz,
    )
    form.nearest_town = town.label


def _read_place(form: BirthForm, places: PlaceIndex) -> None:
    """Takes the form. Sets form.place from the town or from the numbers.

    Both together are refused, because we cannot know which one is right.
    """
    values = form.values
    has_town = bool(
        values["place_text"] or values["place"] or values["place_choice"]
    )
    has_coordinates = bool(values["latitude"] or values["longitude"])

    if has_town and has_coordinates:
        form.errors["place"] = (
            "Use either a town or latitude and longitude, not both. Clear the "
            "one you do not want."
        )
        # A hidden id without its text could not be cleared by the person.
        if not values["place_text"]:
            values["place"] = ""
    elif has_coordinates:
        _read_typed_coordinates(form, places)
    else:
        _read_listed_place(form, places)


def read_form(
    source: Mapping[str, str], places: PlaceIndex, now: datetime
) -> BirthForm:
    """Takes the submitted fields, the place list and the current time.

    Gives a BirthForm. Its chart is set only when errors is empty.
    """
    values = {}
    for name in FIELDS:
        values[name] = source.get(name, "").strip()[:80]
    form = BirthForm(values)

    # The date is already one day ahead in some places. The exact moment is
    # checked at the end.
    today = now.date() + timedelta(days=1)
    born = _read_date(form, today)
    time = _read_time(form)
    _read_place(form, places)

    if form.errors:
        return form

    hour, minute = time
    form.local_time = datetime(born.year, born.month, born.day, hour, minute)
    try:
        chart = calculate_chart(
            form.local_time, form.place.latitude, form.place.longitude,
            tz=form.place.tz,
        )
    except ClockChangeError as error:
        if error.repeated:
            form.errors["time"] = (
                "The clocks were set back at this place that night, so this "
                "time happened twice. We cannot tell which one is meant, so "
                "we cannot draw a reliable chart for it."
            )
        else:
            form.errors["time"] = (
                "The clocks were moved forward at this place, so this time "
                "was skipped that day. Check the birth time."
            )
        return form

    if chart.utc_time > now:
        form.errors["date"] = "This birth time is in the future."
        return form
    form.chart = chart
    return form


def read_town(source: Mapping[str, str], places: PlaceIndex) -> BirthForm:
    """Takes a form that only asks for a town. Gives it, checked.

    It is used for a place that has nothing to do with the birth.
    """
    values = {}
    for name in ("place", "place_text", "place_choice"):
        values[name] = source.get(name, "").strip()[:80]
    form = BirthForm(values)
    _read_listed_place(form, places, of_birth=False)
    return form
