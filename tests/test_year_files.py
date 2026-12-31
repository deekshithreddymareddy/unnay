"""The good dates of a city and year that are kept on disk (year_dates.py)."""

import ast
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

from vama.muhurta import Place
from vama_web import create_app, downloads, file_cache, year_dates
from vama_web.file_cache import PROJECT, code_behind, code_version
from vama_web.file_cache import files_in as all_files_in
from vama_web.wedding_season import kept_months

DELHI = Place(28.65195, 77.23149, "Asia/Kolkata", "Delhi")
PUNE = Place(18.51957, 73.85535, "Asia/Kolkata", "Pune")


@pytest.fixture
def folder(tmp_path):
    """A folder for the files, which no other test sees."""
    year_dates.keep_files_in(tmp_path)
    yield tmp_path / year_dates.DATES
    year_dates.keep_files_in(None)


@pytest.fixture
def asked(monkeypatch):
    """Notes each year that is really worked out, with quick made-up rules."""
    asked = []

    def quick_year(place, year):
        asked.append((place.name, year))
        return tuple(((), ("combust",)) for _ in range(12))

    monkeypatch.setattr(year_dates, "PAUSE", 0)
    monkeypatch.setattr(year_dates, "kept_years", {})
    monkeypatch.setattr(year_dates, "wedding_year", quick_year)
    monkeypatch.setattr(year_dates, "good_days", lambda *asked: ())
    monkeypatch.setattr(year_dates, "month_reasons", lambda *asked: [])
    return asked


def start_again(monkeypatch):
    """What a new process knows: nothing but the files."""
    monkeypatch.setattr(year_dates, "kept_years", {})


def files_in(folder):
    return sorted(path.name for path in folder.rglob("*.json"))


def test_a_real_year_comes_back_from_its_file_unchanged(folder, monkeypatch):
    monkeypatch.setattr(year_dates, "kept_years", {})
    first = {name: year_dates.months_of(name, DELHI, 2027)
             for name in (year_dates.WEDDING, *year_dates.ACTIVITIES)}
    assert any(month["rows"] for month in first[year_dates.WEDDING])
    start_again(monkeypatch)

    def never(*asked):
        raise AssertionError("worked out although the file is there")

    monkeypatch.setattr(year_dates, "wedding_year", never)
    monkeypatch.setattr(year_dates, "good_days", never)
    for name, months in first.items():
        assert year_dates.months_of(name, DELHI, 2027) == months


def test_a_site_that_starts_again_works_nothing_out(
    folder, asked, monkeypatch,
):
    assert year_dates.make_dates_ready([DELHI, PUNE], 2026) == 4
    assert len(asked) == 4 and len(files_in(folder)) == 4
    start_again(monkeypatch)
    assert year_dates.read_kept_years([DELHI, PUNE], 2026) == 4
    assert kept_months("home", PUNE, 2027)
    assert year_dates.make_dates_ready([DELHI, PUNE], 2026) == 4
    assert len(asked) == 4


def test_only_what_is_missing_is_worked_out(folder, asked, monkeypatch):
    year_dates.make_dates_ready([DELHI], 2026)
    start_again(monkeypatch)
    assert year_dates.read_kept_years([DELHI, PUNE], 2026) == 2
    year_dates.make_dates_ready([DELHI, PUNE], 2026)
    assert asked == [("Delhi", 2026), ("Delhi", 2027),
                     ("Pune", 2026), ("Pune", 2027)]


@pytest.mark.parametrize("text", [
    "", "{", "[]", "null", "{}", '{"wedding": []}', "\x00\x00",
])
def test_a_damaged_file_is_worked_out_again(folder, asked, monkeypatch, text):
    good = year_dates.months_of("home", DELHI, 2027)
    path = year_dates.year_file(DELHI, 2027)
    path.write_text(text)
    start_again(monkeypatch)
    assert year_dates.read_kept_years([DELHI], 2027) == 0
    assert year_dates.months_of("home", DELHI, 2027) == good
    assert len(asked) == 2
    assert set(json.loads(path.read_text())) == {
        year_dates.WEDDING, *year_dates.ACTIVITIES
    }


def test_files_of_other_rules_and_past_years_go(folder, asked, monkeypatch):
    year_dates.make_dates_ready([DELHI], 2026)
    other = folder / "0123456789ab"
    other.mkdir()
    (other / "2027-abc.json").write_text("{}")
    year_dates.make_dates_ready([DELHI], 2027)
    assert not other.exists()
    assert [name[:4] for name in files_in(folder)] == ["2027", "2028"]


def test_other_rules_never_use_the_old_files(folder, asked, monkeypatch):
    year_dates.months_of("home", DELHI, 2027)
    start_again(monkeypatch)
    monkeypatch.setattr(year_dates, "rules_version", lambda: "new-rules")
    assert year_dates.read_kept_years([DELHI], 2027) == 0
    year_dates.months_of("home", DELHI, 2027)
    assert len(asked) == 2


def test_two_places_never_share_a_file(folder):
    same_name = Place(28.0, 77.0, "Asia/Kolkata", "Delhi")
    names = {year_dates.year_file(place, year)
             for place in (DELHI, PUNE, same_name) for year in (2026, 2027)}
    assert len(names) == 6


def test_the_version_covers_every_rule_that_decides_a_date():
    """rules_version() hashes year_dates.py and what it takes from vama/. If
    year_dates.py takes a rule from elsewhere in vama_web/, the version must
    cover it as well."""
    tree = ast.parse(Path(year_dates.__file__).read_text("utf-8"))
    ours = {node.module for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom) and node.level}
    assert ours == {"file_cache"}
    assert year_dates.rules_version() != code_version()


# Works out one year with the rules that year_dates.py asks, without the rest
# of the site, and prints each file that was read for it.
READ_FOR_A_YEAR = """
import sys
opened = set()
sys.addaudithook(lambda event, args: event == "open"
                 and opened.add(str(args[0])))
from vama.good_days import good_days
from vama.muhurta import Place
from vama.waiting_times import leo_part
from vama.wedding_year import month_reasons, wedding_year
place = Place(28.65195, 77.23149, "Asia/Kolkata", "Delhi")
wedding_year(place, 2027)
day = good_days("home", place, 2027)[0].day
leo_part(place, day)
month_reasons(place, 2027, 8, "home")
opened |= {module.__file__ for name, module in sys.modules.items()
           if name.partition(".")[0] == "vama"}
print("\\n".join(sorted(opened)))
"""


def test_the_version_covers_every_file_that_is_read_for_a_year():
    """The list of files comes from reading the code. Here a real year is
    worked out, and everything it read must be on that list."""
    done = subprocess.run(
        [sys.executable, "-B", "-c", READ_FOR_A_YEAR], cwd=PROJECT,
        capture_output=True, text=True, check=True,
    )
    read = {Path(line).resolve() for line in done.stdout.splitlines()}
    inside = {path for path in read if path.is_relative_to(PROJECT / "vama")
              and path.suffix not in ("", ".pyc")}
    covered = {*code_behind(Path(year_dates.__file__)),
               *all_files_in(*year_dates.DATA_FOLDERS)}
    assert PROJECT / "vama" / "muhurta.py" in inside
    assert inside <= covered


def test_a_new_text_in_a_report_keeps_the_files():
    """Most updates of the site change the reports, and then visitors must
    not wait for dates that are still the same."""
    behind = {path.relative_to(PROJECT).as_posix()
              for path in code_behind(Path(year_dates.__file__))}
    assert {"vama/__init__.py", "vama/good_days.py", "vama/wedding_year.py",
            "vama/sky.py", "vama/ephemeris.py"} <= behind
    assert not [name for name in behind
                if name.startswith(("vama/reports/", "vama/meanings/"))]


@pytest.fixture
def small_project(tmp_path, monkeypatch):
    """A project of a few files, to change one of them."""
    monkeypatch.setattr(file_cache, "PROJECT", tmp_path)
    texts = {
        "vama/__init__.py": "from .first import a",
        "vama/first.py": "a = 1",
        "vama/rules.py": "from . import sky\nfrom .parts.moon import phase",
        "vama/sky.py": "import json\ndef late():\n    import vama.deep",
        "vama/deep.py": "from .rules import nothing",
        "vama/parts/__init__.py": "",
        "vama/parts/moon.py": "from ..first import a\nfrom .sun import b",
        "vama/parts/sun.py": "b = 2",
        "vama/other.py": "from .rules import sky",
        "web/dates.py": "from vama.rules import sky\nfrom .cache import x",
        "web/cache.py": "from vama.other import sky",
    }
    for name, text in texts.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, "utf-8")
    return tmp_path


def test_all_that_a_file_imports_is_found(small_project):
    found = file_cache.code_behind(small_project / "web/dates.py")
    names = [path.relative_to(small_project / "vama").as_posix()
             for path in found]
    assert names == [
        "__init__.py", "deep.py", "first.py", "parts/__init__.py",
        "parts/moon.py", "parts/sun.py", "rules.py", "sky.py",
    ]


@pytest.mark.parametrize("name, changes", [
    ("vama/parts/sun.py", True), ("vama/deep.py", True),
    ("vama/parts/__init__.py", True), ("vama/other.py", False),
])
def test_only_a_file_behind_the_dates_changes_the_version(
    small_project, name, changes,
):
    def version():
        return file_cache.hash_of(
            file_cache.code_behind(small_project / "web/dates.py"))

    before = version()
    path = small_project / name
    path.write_text(path.read_text("utf-8") + "\n# new", "utf-8")
    assert (version() != before) is changes


def test_without_a_folder_nothing_is_written(tmp_path, asked):
    year_dates.keep_files_in(None)
    year_dates.make_dates_ready([DELHI], 2026)
    assert year_dates.year_file(DELHI, 2026) is None
    assert list(tmp_path.iterdir()) == []


def test_visitors_get_dates_if_the_version_cannot_be_told(
    tmp_path, asked, monkeypatch,
):
    def broken():
        raise RuntimeError("no such package")

    monkeypatch.setattr(year_dates, "rules_version", broken)
    with pytest.raises(RuntimeError):
        year_dates.keep_files_in(tmp_path)
    assert year_dates.months_of("home", DELHI, 2027)


def test_visitors_get_dates_if_the_disk_refuses(tmp_path, asked):
    blocked = tmp_path / "file"
    blocked.write_text("not a folder")
    year_dates.keep_files_in(blocked)
    try:
        assert year_dates.months_of("home", DELHI, 2027)
    finally:
        year_dates.keep_files_in(None)


def test_the_server_reads_the_files_before_it_draws_samples(
    database, asked, monkeypatch, tmp_path,
):
    """serve.py starts this thread. The dates of the last run are there
    before the slow drawing of the samples begins."""
    app = create_app({
        "TESTING": True, "ORDERS_DB": database, "FILE_CACHE_FOLDER": tmp_path,
        "NOW": lambda: datetime(2026, 12, 30, 9, tzinfo=timezone.utc),
    })
    places = list(app.extensions["city_places"].values())
    year_dates.keep_files_in(tmp_path)
    year_dates.make_dates_ready(places, 2026)
    start_again(monkeypatch)
    year_dates.keep_files_in(None)
    worked_out = len(asked)
    ready_at_drawing = []

    class Enough(BaseException):
        """Ends the endless thread of the server."""

    def draw(app):
        ready_at_drawing.append(len(year_dates.kept_years))
        raise Enough

    monkeypatch.setattr(downloads, "make_samples_ready", draw)
    monkeypatch.setattr(downloads.threading, "excepthook", lambda args: None)
    try:
        downloads.start_making_samples_ready(app).join(timeout=30)
    finally:
        year_dates.keep_files_in(None)
    assert ready_at_drawing == [2 * len(places)]
    assert len(asked) == worked_out
