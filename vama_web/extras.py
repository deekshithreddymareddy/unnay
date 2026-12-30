"""The extra answers that some reports need besides the birth details.

A report type says in "needs" what it has to know (see vama/reports/base.py):
"partner", "occasion" or "numbers". The order page asks for it. The checked
answers are saved with the order, and nowhere else:

  partner   the partner's birth details, and the side of the old tables
  occasion  what the good dates are for, and in which town; for a wedding
            also the birth star of the other person, if it is known
  numbers   the name to check, whether it is a person's or a business name,
            up to four other spellings to compare, the house number, and of
            the phone number only the sum of its digits and the last two

A report type may also say in "asks" which optional questions it has (see
QUESTIONS below). Their answers are saved with the order as well, under
"answers", and never block the payment or the report.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime

from vama.astro_map import all_cities
from vama.constants import NAKSHATRAS
from vama.muhurta import ACTIVITIES, MEDICAL_NOTE
from vama.numbers import clean_name, house_digits, phone_facts
from vama.reports.base import MINIMUM_AGE, ReportType, is_old_enough
from vama.wedding_year import WEDDING

from .birth_form import BirthForm, read_form, read_town
from .buyer_name import read_name
from .places import PlaceIndex
from .saved_charts import chart_from_birth
from .star_ids import moons_by_id

PERMISSION = "I have this person's permission to use their birth details."
# Someone may choose this in the list of occasions. It never gives dates.
MEDICAL = "medical"
SIDES = ("groom", "bride")
# Whose name the numerology report looks at. "own" when nothing was chosen.
NAME_KINDS = {"own": "My own name", "business": "A business or shop name"}
MOST_SPELLINGS = 4
MOST_CITIES = 3


@dataclass(frozen=True)
class Need:
    """What the order page says about one kind of extra answer."""
    id: str
    heading: str
    why: str
    button: str


NEEDS = {
    "partner": Need(
        # Neutral words: a parent may enter the details of a son's or a
        # daughter's proposed partner.
        "partner", "The second person's birth details",
        "This report compares two charts, so it also needs the birth date, "
        "time and place of the second person: your partner, or the other "
        "half of the couple you are ordering for.",
        "Add the second person's details",
    ),
    "occasion": Need(
        "occasion", "What the dates are for",
        "Good dates depend on what you want to begin and on the town, because "
        "sunrise is different everywhere.",
        "Choose the occasion and town",
    ),
    "numbers": Need(
        "numbers", "The name and numbers to check",
        "This report looks at the spelling of a name. A phone number and a "
        "house number are checked too, if you like.",
        "Add the name and numbers",
    ),
}


@dataclass(frozen=True)
class Question:
    """One optional question of the order page.

    kind is "choice" (one of choices), "cities" (up to three ids from
    vama/data/cities.json) or "town" (a town from the place list). reports
    are the ids of the reports that ask it in their "asks". The order page
    shows a private answer only as "Answered", because a link to an order may
    be shared with the family.
    """
    id: str
    reports: tuple[str, ...]
    label: str
    kind: str
    hint: str
    choices: dict[str, str] = field(default_factory=dict)
    private: bool = False


# In the order in which the order page shows them. No question asks for a
# name: the partner's name is never asked, and neither are names of family.
QUESTIONS = {
    "status": Question(
        "status", ("love",), "Are you seeing someone now?", "choice",
        "The report then speaks to your situation in a few places.",
        {
            "single": "Not at the moment",
            "seeing": "Yes, my family has not met them yet",
            "known": "Yes, and my family knows them",
        },
        private=True,
    ),
    "ordered_by": Question(
        "ordered_by", ("milan",), "Who is ordering this report?", "choice",
        "A report for a parent or relative is written about the couple, "
        "with tips for the families.",
        {
            "couple": "One of the two people",
            "family": "A parent or relative",
        },
    ),
    "cities": Question(
        "cities", ("places",), "Up to 3 cities you are thinking about",
        "cities",
        "Each city you choose gets its own card in the first chapter, with "
        "every line near it and the office hours you would share.",
    ),
    "lives_in": Question(
        "lives_in", ("places",), "Where you live now (optional)", "town",
        "Distances and the time difference are then counted from this town. "
        "The lines on the map still come from your birth place.",
        private=True,
    ),
}


@dataclass
class QuestionForm:
    """The typed optional answers, what is wrong, and the answers to save.

    answers holds every question that was shown, with None for one that was
    left empty. It is only set when nothing is wrong.
    """
    values: dict
    errors: dict[str, str] = field(default_factory=dict)
    choices: list = field(default_factory=list)  # towns to pick from
    answers: dict | None = None


@dataclass
class ExtraForm:
    """What was typed, what is wrong with it, and the answers to save."""
    values: dict[str, str]
    errors: dict[str, str] = field(default_factory=dict)
    choices: list = field(default_factory=list)
    clock_choices: list = field(default_factory=list)
    answers: dict | None = None  # only set when nothing is wrong


def from_birth_form(form: BirthForm) -> ExtraForm:
    """Takes a form with a date or a place. Gives it as an ExtraForm."""
    return ExtraForm(
        dict(form.values), dict(form.errors), form.choices, form.clock_choices
    )


def read_partner(
    source: Mapping[str, str], places: PlaceIndex, now: datetime
) -> ExtraForm:
    """Takes the form about the partner. Gives what was typed, checked."""
    birth = read_form(source, places, now)
    form = from_birth_form(birth)
    side = source.get("buyer_is", "")
    form.values["buyer_is"] = side
    form.values["permission"] = source.get("permission", "")
    if side not in SIDES:
        form.errors["side"] = "Choose one of the two."
    if form.values["permission"] != "yes":
        form.errors["permission"] = (
            "We can only use these details if the person agrees."
        )
    if birth.chart is not None and not is_old_enough(birth.chart, now):
        form.errors["date"] = (
            f"Both people have to be {MINIMUM_AGE} or older for this report."
        )
    if not form.errors:
        form.answers = {"birth": birth.birth_details(), "buyer_is": side}
    return form


def read_occasion(
    source: Mapping[str, str], places: PlaceIndex
) -> ExtraForm:
    """Takes the form about the occasion. Gives what was typed, checked."""
    town = read_town(source, places)
    form = from_birth_form(town)
    activity = source.get("activity", "")
    form.values["activity"] = activity
    # The birth star of the other person, only read for a wedding.
    star = source.get("partner_star", "")
    form.values["partner_star"] = star
    if activity != WEDDING:
        star = ""
    if star and star not in moons_by_id():
        form.errors["partner_star"] = "Choose a star from the list."
    if activity == MEDICAL:
        form.errors["activity"] = MEDICAL_NOTE
    elif activity not in ACTIVITIES:
        form.errors["activity"] = "Choose what the dates are for."
    if not form.errors:
        form.answers = {
            "activity": activity,
            "latitude": town.place.latitude,
            "longitude": town.place.longitude,
            "zone": town.place.tz,
            "place": town.place.label,
        }
        if star:
            form.answers["partner_star"] = star
    return form


def read_phone(typed: str) -> tuple[dict | None, str]:
    """Takes a typed phone number. Gives what is kept of it, and an error.

    The number itself is never saved: the report needs the sum of its digits,
    and the last two let the buyer see which number it was. The rules are in
    vama/numbers.py, so the form and the report always agree.
    """
    try:
        return phone_facts(typed), ""
    except ValueError as error:
        return None, str(error)


def all_values(source: Mapping, name: str) -> list[str]:
    """Takes a sent form and a field name. Gives every value of that field.

    A browser sends a field once for each box with that name. A plain dict,
    as in the tests, may hold one text or a list of texts.
    """
    if hasattr(source, "getlist"):
        found = source.getlist(name)
    else:
        found = source.get(name, [])
        if isinstance(found, str):
            found = [found]
    values = []
    for value in found:
        values.append(str(value).strip()[:80])
    return values


def name_key(name: str) -> str:
    """Takes a name. Gives it in a form where two spellings that differ
    only in capitals, spaces or titles are the same."""
    return clean_name(name).casefold()


def read_spellings(
    typed: list[str], main_name: str
) -> tuple[list[str], str]:
    """Takes the typed other spellings and the main name.

    Gives the spellings to save and an error, or "". Empty boxes, repeats and
    the main name itself are left out. Each spelling is checked like the main
    name, with the messages of vama/numbers.py.
    """
    seen = set()
    if main_name:
        try:
            seen.add(name_key(main_name))
        except ValueError:
            pass  # the main name has its own error
    spellings = []
    for text in typed:
        name, problem = read_name(text)
        if problem:
            return [], f"{text[:40]}: {problem}"
        if not name:
            continue
        try:
            key = name_key(name)
        except ValueError as error:
            return [], f"{name}: {error}"
        if key in seen:
            continue
        seen.add(key)
        spellings.append(name)
    if len(spellings) > MOST_SPELLINGS:
        return [], f"Enter up to {MOST_SPELLINGS} other spellings."
    return spellings, ""


def read_numbers(source: Mapping[str, str]) -> ExtraForm:
    """Takes the form about name and numbers. Gives what was typed, checked."""
    values = {}
    for name in ("numbers_name", "phone", "house", "name_kind"):
        values[name] = source.get(name, "").strip()[:80]
    typed_spellings = all_values(source, "spellings")
    values["spellings"] = typed_spellings
    form = ExtraForm(values)

    name = ""
    if not values["numbers_name"]:
        form.errors["numbers_name"] = "Enter the name to check."
    else:
        try:
            clean_name(values["numbers_name"])
        except ValueError as error:
            # The messages of vama/numbers.py are written for visitors. They
            # name what is wrong, such as the "&" in the name of a shop.
            form.errors["numbers_name"] = str(error)
        else:
            name, problem = read_name(values["numbers_name"])
            if problem:
                # This name is needed, so it cannot be left empty.
                form.errors["numbers_name"] = problem.replace(
                    ", or leave it empty", ""
                )
    name_kind = values["name_kind"] or "own"
    if name_kind not in NAME_KINDS:
        form.errors["name_kind"] = "Choose one of the two."
    spellings, problem = read_spellings(typed_spellings, name)
    if problem:
        form.errors["spellings"] = problem
    phone, problem = read_phone(values["phone"])
    if problem:
        form.errors["phone"] = problem
    house = " ".join(values["house"].split())
    try:
        house_digits(house)
    except ValueError as error:
        form.errors["house"] = str(error)
    if not form.errors:
        form.answers = {
            "name": name, "phone": phone, "house": house,
            "kind": name_kind, "spellings": spellings,
        }
    return form


def read_extra(
    need: str, source: Mapping[str, str], places: PlaceIndex, now: datetime
) -> ExtraForm:
    """Takes a kind of answer and its form. Gives what was typed, checked."""
    if need == "partner":
        return read_partner(source, places, now)
    if need == "occasion":
        return read_occasion(source, places)
    return read_numbers(source)


def summary(need: str, answers: dict) -> str:
    """Takes saved answers. Gives them in one line for the order page."""
    if need == "partner":
        birth = answers["birth"]
        side = "groom"
        if answers["buyer_is"] == "groom":
            side = "bride"
        return (
            f"Born {birth['born']}, in {birth['place']}, "
            f"counted as the {side}"
        )
    if need == "occasion":
        line = f"{ACTIVITIES[answers['activity']]}, in {answers['place']}"
        if "partner_star" in answers:
            moon = moons_by_id()[answers["partner_star"]]
            line += (
                f", also for the birth star {NAKSHATRAS[moon.star]}, "
                f"pada {moon.pada}"
            )
        return line
    parts = [answers["name"]]
    if answers.get("kind") == "business":
        parts[0] += " (a business or shop name)"
    if answers["phone"]:
        parts.append(f"a phone number that ends in {answers['phone']['last']}")
    if answers["house"]:
        parts.append(f"house {answers['house']}")
    spellings = answers.get("spellings") or []
    if len(spellings) == 1:
        parts.append("1 other spelling")
    elif spellings:
        parts.append(f"{len(spellings)} other spellings")
    return ", ".join(parts)


def details_for(need: str, extras: dict) -> dict | None:
    """Takes what a report needs and the saved answers of an order.

    Gives the details as calculate() wants them, or None if the report needs
    nothing.
    """
    if not need:
        return None
    answers = extras[need]
    if need == "partner":
        return {
            "chart": chart_from_birth(answers["birth"]),
            "buyer_is": answers["buyer_is"],
        }
    # A copy, so the report cannot change the saved answers.
    details = dict(answers)
    if "partner_star" in details:
        details["partner"] = moons_by_id()[details.pop("partner_star")]
    if need == "numbers":
        # Answers saved before these two were asked.
        details.setdefault("kind", "own")
        details["spellings"] = list(details.get("spellings") or [])
    return details


def report_details(kind: ReportType, extras: dict) -> dict | None:
    """Takes a report type and the saved answers of an order.

    Gives what create_report takes as details: those of details_for, and for
    a report with optional questions also "answers", the saved optional
    answers. create_report passes on only the ones this report asks. Gives
    None for a report that needs and asks nothing.
    """
    details = details_for(kind.needs, extras)
    if not kind.asks:
        return details
    details = dict(details or {})
    details["answers"] = dict(extras.get("answers", {}))
    return details


def partner_chart(extras: dict):
    """Takes the saved answers. Gives the partner's chart, or None."""
    if "partner" not in extras:
        return None
    return chart_from_birth(extras["partner"]["birth"])


def partner_place(extras: dict) -> str:
    """Takes the saved answers. Gives the partner's birth place, or ""."""
    if "partner" not in extras:
        return ""
    return extras["partner"]["birth"].get("place", "")


# --- The optional questions ------------------------------------------------

def city_names() -> dict[str, str]:
    """Gives {city id: "Dubai, United Arab Emirates"} for all our cities."""
    names = {}
    for city in all_cities():
        names[city.id] = f"{city.name}, {city.country}"
    return names


def cities_by_country() -> list[tuple[str, list[tuple[str, str]]]]:
    """Gives the cities for the lists on the page.

    [(country, [(city id, city name), ...]), ...], both from A to Z.
    """
    countries = {}
    for city in all_cities():
        countries.setdefault(city.country, []).append((city.id, city.name))
    grouped = []
    for country in sorted(countries):
        cities = sorted(countries[country], key=lambda pair: pair[1])
        grouped.append((country, cities))
    return grouped


def read_choice(
    question: Question, source: Mapping, form: QuestionForm
) -> None:
    """Takes a question with fixed answers and the sent form.

    Adds the answer to form.answers (None if it was left empty), or an error.
    """
    value = source.get(question.id, "").strip()[:40]
    form.values[question.id] = value
    if not value:
        form.answers[question.id] = None
    elif value in question.choices:
        form.answers[question.id] = value
    else:
        form.errors[question.id] = "Choose one of the answers, or none."


def read_cities(source: Mapping, form: QuestionForm) -> None:
    """Takes the sent form. Adds up to three city ids, or an error.

    Empty boxes and a city chosen twice are left out.
    """
    typed = all_values(source, "cities")
    form.values["cities"] = typed
    known = city_names()
    chosen = []
    for city_id in typed:
        if not city_id or city_id in chosen:
            continue
        if city_id not in known:
            form.errors["cities"] = "Choose the cities from the list."
            return
        chosen.append(city_id)
    if len(chosen) > MOST_CITIES:
        form.errors["cities"] = f"Choose up to {MOST_CITIES} cities."
        return
    form.answers["cities"] = chosen or None


def read_lives_in(
    source: Mapping, places: PlaceIndex, form: QuestionForm
) -> None:
    """Takes the sent form and the place list. Adds the town, or an error.

    A town that was left empty is not an error: the question is optional.
    """
    for name in ("place", "place_text", "place_choice"):
        form.values[name] = source.get(name, "").strip()[:80]
    if not any(form.values[name] for name in ("place", "place_text")):
        form.answers["lives_in"] = None
        return
    town = read_town(source, places)
    form.values.update(town.values)
    if town.errors:
        form.errors["lives_in"] = town.errors["place"]
        form.choices = town.choices
        return
    form.answers["lives_in"] = {
        "latitude": town.place.latitude,
        "longitude": town.place.longitude,
        "zone": town.place.tz,
        "label": town.place.label,
    }


def read_questions(
    source: Mapping, asked: list[str], places: PlaceIndex
) -> QuestionForm:
    """Takes the sent form and the ids of the questions that were shown.

    Gives what was typed, checked. Questions that were not shown are not read.
    """
    form = QuestionForm(values={})
    form.answers = {}
    for question_id in asked:
        question = QUESTIONS[question_id]
        if question.kind == "choice":
            read_choice(question, source, form)
        elif question.kind == "cities":
            read_cities(source, form)
        else:
            read_lives_in(source, places, form)
    if form.errors:
        form.answers = None
    return form


def answer_text(question_id: str, value, shown: bool = True) -> str:
    """Takes a question and its saved answer. Gives the answer in words.

    An empty answer reads "Not answered". If shown is False, a private answer
    only reads "Answered".
    """
    if not value:
        return "Not answered"
    question = QUESTIONS[question_id]
    if question.private and not shown:
        return "Answered"
    if question.kind == "choice":
        return question.choices.get(value, "Not answered")
    if question.kind == "cities":
        known = city_names()
        names = []
        for city_id in value:
            if city_id in known:
                names.append(known[city_id])
        return "; ".join(names) or "Not answered"
    return value["label"]
