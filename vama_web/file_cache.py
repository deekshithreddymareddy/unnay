"""Finished files kept on disk, so that a PDF is drawn once, not per download.

A report PDF of 70 pages takes seconds to draw, and only one PDF is drawn at
a time (see exports/look.py, pdf_lock). So each finished file is kept in a
folder under instance/ and sent from there the next time.

    samples/<code version>/<day>/<report>-<layout>-<site>.pdf
    orders/<order number>/<code version>-<key>.pdf
    kundli/<hash of the token>/<code version>-<key>.pdf or .png

The key is a hash of everything the file is drawn from (the reports, the
name, the birth details, the layout, the chart style, the site's address and,
for a kundli, the day). So a changed order never gets an old file. The date
printed in a report PDF is the day it was first drawn, and it stays that day
while the file is kept.

A file is written under a temporary name and then renamed, so nobody ever
gets half a file. A lock per key makes sure that two visitors who come at the
same moment do not draw the same file twice. Several processes may each draw
it once; the renaming keeps that safe as well.

Only a few requests may draw (or wait to draw) a file at the same time:
drawing_slots, default 3. The server has only a few threads (serve.py,
VAMA_THREADS), and a request that waits for its turn to draw holds one of
them; without a limit, a crowd of first downloads would leave no thread for
pages and kept files. A request that finds no free slot within slot_wait
seconds gets DrawingBusy, and the app answers with a short page that tries
again by itself (app.py). Background work, such as drawing the samples of
the day (downloads.py), does not use the slots.

Birth details are private (DPDP), so the files of people are not kept for
long: tidy() deletes order files after keep_days and kundli files after the
day they were made or when their chart is deleted. cleanup.py calls it once a
day. Samples of an older code version or of another day go too.
"""

import ast
import hashlib
import json
import logging
import os
import tempfile
import threading
from collections.abc import Callable
from datetime import date, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

log = logging.getLogger(__name__)

INDIA = ZoneInfo("Asia/Kolkata")
SAMPLES = "samples"
ORDERS = "orders"
KUNDLI = "kundli"
TEMPORARY_START = ".part-"
# A temporary file older than this was left by a process that stopped.
TEMPORARY_LIMIT = timedelta(hours=1)
# One lock per stripe. Many keys share a stripe, which only means that two
# different files of one stripe are not drawn at the same moment.
STRIPES = 64
# How many requests may draw a file at the same time, and how long a request
# waits for its turn before the visitor is asked to try again. Only one PDF is
# drawn at a time anyway (exports/look.py, pdf_lock), so a few slots keep the
# drawing busy while most threads stay free for pages and kept files.
DEFAULT_DRAWING_SLOTS = 3
DEFAULT_SLOT_WAIT_SECONDS = 0.5
# The folders whose files decide what a file looks like.
PROJECT = Path(__file__).resolve().parent.parent
CODE_FOLDERS = ("vama", "vama_web")
SKIPPED_PARTS = {"__pycache__", "static", "templates"}


@lru_cache(maxsize=None)
def code_version() -> str:
    """Gives a short hash of the code and data that draw the files.

    It changes with every change to those files, so a new version of the
    site never sends a file drawn by an older one. Worked out once per
    process, which takes a fraction of a second.
    """
    return hash_of(files_in(*CODE_FOLDERS))


def files_in(*folders: str) -> list[Path]:
    """Takes folders of the project. Gives the files of code and data in
    them."""
    return [
        path for folder in folders
        for path in sorted((PROJECT / folder).rglob("*"))
        if path.is_file()
        and not set(path.relative_to(PROJECT).parts) & SKIPPED_PARTS
        and path.suffix not in (".pyc", ".db")
    ]


def code_behind(start: Path) -> list[Path]:
    """Takes a Python file of the project. Gives the files of vama/ that it
    imports, that those import, and so on, and the packages they are in."""
    found: set[Path] = set()
    open_files = [start]
    while open_files:
        path = open_files.pop()
        for node in ast.walk(ast.parse(path.read_text("utf-8"))):
            for imported in imported_files(path, node):
                if imported not in found:
                    found.add(imported)
                    open_files.append(imported)
    return sorted(found)


def imported_files(path: Path, node: ast.AST) -> set[Path]:
    """Takes a file and a piece of its code. Gives the files of vama/ that
    the piece imports, with the __init__.py of each package on the way."""
    if isinstance(node, ast.Import):
        names = [name.name for name in node.names]
    elif isinstance(node, ast.ImportFrom):
        package = path.relative_to(PROJECT).parent.parts
        above = package[:len(package) - node.level + 1] if node.level else ()
        base = ".".join((*above, *([node.module] if node.module else [])))
        # "from . import sky" takes a file, "from .sky import moon" a name.
        names = [base, *(f"{base}.{name.name}" for name in node.names)]
    else:
        return set()
    files = set()
    for name in names:
        parts = name.split(".")
        if parts[0] != "vama":
            continue
        files.add((PROJECT / Path(*parts)).with_suffix(".py"))
        files |= {PROJECT / Path(*parts[:end]) / "__init__.py"
                  for end in range(1, len(parts) + 1)}
    return {file for file in files if file.is_file()}


def hash_of(paths: list[Path], *more: str) -> str:
    """Takes files of the project and more texts. Gives a short hash of all
    of them."""
    digest = hashlib.sha256()
    for text in more:
        digest.update(text.encode() + b"\0")
    for path in paths:
        digest.update(path.relative_to(PROJECT).as_posix().encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()[:12]


def cache_folder(config: dict) -> Path:
    """Takes app.config. Gives the folder for the kept files.

    FILE_CACHE_FOLDER if it is set, otherwise a folder next to the database
    file: instance/orders-files for instance/orders.db.
    """
    if config.get("FILE_CACHE_FOLDER"):
        return Path(config["FILE_CACHE_FOLDER"])
    database = Path(config["ORDERS_DB"])
    return database.with_name(f"{database.stem}-files")


def make_key(*parts) -> str:
    """Takes the things a file is drawn from. Gives a hash to name it by.

    Each part must be text, a number, or something json can write.
    """
    text = json.dumps(parts, sort_keys=True, default=str)
    return hashlib.sha256(text.encode()).hexdigest()[:32]


def token_folder(token: str) -> str:
    """Takes a kundli's secret token. Gives the name of its folder.

    The token itself is never written to the disk.
    """
    return hashlib.sha256(f"kundli {token}".encode()).hexdigest()[:32]


def day_in_india(moment: datetime) -> date:
    """Takes a time. Gives the date that a calendar in India shows."""
    return moment.astimezone(INDIA).date()


class DrawingBusy(Exception):
    """Too many requests are drawing files right now. Try again soon."""


class FileCache:
    def __init__(self, folder: Path | str,
                 drawing_slots: int = DEFAULT_DRAWING_SLOTS,
                 slot_wait: float = DEFAULT_SLOT_WAIT_SECONDS):
        """Takes the folder for the files, which is made when first needed,
        how many requests may draw at the same time, and how many seconds a
        request waits for its turn."""
        self.folder = Path(folder)
        self._locks = [threading.Lock() for _ in range(STRIPES)]
        self._slots = threading.BoundedSemaphore(max(1, drawing_slots))
        self._early = threading.Lock()
        self.slot_wait = slot_wait

    # --- Names --------------------------------------------------------------

    def sample_name(self, report_id: str, layout: str, site: str,
                    day: date) -> str:
        """Takes what a sample PDF is drawn from. Gives its name."""
        site_part = make_key(site)[:8]
        return (f"{SAMPLES}/{code_version()}/{day.isoformat()}/"
                f"{report_id}-{layout}-{site_part}.pdf")

    def order_name(self, number: int, key: str) -> str:
        """Takes an order number and the key of a file. Gives its name."""
        return f"{ORDERS}/{int(number)}/{code_version()}-{key}.pdf"

    def kundli_name(self, token: str, key: str, ending: str) -> str:
        """Takes a kundli token, the key of a file and ".pdf" or ".png"."""
        return f"{KUNDLI}/{token_folder(token)}/{code_version()}-{key}{ending}"

    # --- Reading and writing ------------------------------------------------

    def get_or_make(self, name: str, make: Callable[[], bytes],
                    background: bool = False, early: bool = False) -> bytes:
        """Takes a file's name, a function that draws it, whether this is
        background work rather than a visitor's request, and whether a page
        only wants the file made ready before anyone asks for it. Gives the
        file.

        The file on disk if it is there, otherwise the one drawn now, which
        is then kept. A request that would have to draw it first waits for a
        free drawing slot, and raises DrawingBusy if none comes free in time.
        Early work never holds more than one slot, so the people who tapped a
        button find the others free.
        """
        path = self.folder / name
        kept = read_file(path)
        if kept is not None:
            return kept
        if background:
            return self._draw_and_keep(name, path, make)
        if early:
            if not self._early.acquire(blocking=False):
                raise DrawingBusy(name)
            try:
                return self._draw_in_slot(name, path, make)
            finally:
                self._early.release()
        return self._draw_in_slot(name, path, make)

    def _draw_in_slot(self, name: str, path: Path,
                      make: Callable[[], bytes]) -> bytes:
        """Takes a file's name, its path and a function that draws it. Draws
        it once a slot is free and gives it, or raises DrawingBusy."""
        if not self._slots.acquire(timeout=self.slot_wait):
            raise DrawingBusy(name)
        try:
            return self._draw_and_keep(name, path, make)
        finally:
            self._slots.release()

    def _draw_and_keep(self, name: str, path: Path,
                       make: Callable[[], bytes]) -> bytes:
        """Takes a file's name, its path and a function that draws it.
        Draws it unless someone else has meanwhile, keeps it, and gives it."""
        lock = self._locks[hash(name) % STRIPES]
        with lock:
            # Someone may have drawn it while this request waited.
            kept = read_file(path)
            if kept is not None:
                return kept
            data = make()
            write_whole(path, data)
            return data

    # --- Deleting -----------------------------------------------------------

    def kept_order_numbers(self) -> list[int]:
        """Gives the numbers of the orders that have kept files."""
        numbers = []
        for folder in folders_in(self.folder / ORDERS):
            if folder.name.isdigit():
                numbers.append(int(folder.name))
        return numbers

    def tidy(self, now: datetime, keep_days: int,
             orders: set[int], kundli_tokens: list[str]) -> int:
        """Deletes what is no longer needed. Gives how many files went.

        Takes the time, how many days order files are kept, the numbers of
        all orders and the tokens of all saved kundlis. Goes:
        - samples of another code version or of another day;
        - order files older than keep_days, of another code version, or of
          an order that is no longer there;
        - kundli files made before today, of another code version, or of a
          kundli that is no longer there;
        - temporary files left by a process that stopped.
        """
        deleted = 0
        version = code_version()
        today = day_in_india(now).isoformat()
        oldest_order_file = (now - timedelta(days=keep_days)).timestamp()
        start_of_today = datetime.combine(
            day_in_india(now), datetime.min.time(), INDIA
        ).timestamp()
        oldest_part = (now - TEMPORARY_LIMIT).timestamp()

        samples = self.folder / SAMPLES
        for version_folder in folders_in(samples):
            for day_folder in folders_in(version_folder):
                if version_folder.name != version or day_folder.name != today:
                    deleted += remove_folder(day_folder)
            remove_if_empty(version_folder)

        kept_orders = {str(number) for number in orders}
        for order_folder in folders_in(self.folder / ORDERS):
            if order_folder.name not in kept_orders:
                deleted += remove_folder(order_folder)
                continue
            deleted += remove_files(
                order_folder, version, oldest_order_file, oldest_part
            )
            remove_if_empty(order_folder)

        kept_kundlis = {token_folder(token) for token in kundli_tokens}
        for kundli_folder in folders_in(self.folder / KUNDLI):
            if kundli_folder.name not in kept_kundlis:
                deleted += remove_folder(kundli_folder)
                continue
            deleted += remove_files(
                kundli_folder, version, start_of_today, oldest_part
            )
            remove_if_empty(kundli_folder)
        return deleted


def read_file(path: Path) -> bytes | None:
    """Takes a path. Gives the file's bytes, or None if it is not there."""
    try:
        return path.read_bytes()
    except (FileNotFoundError, PermissionError):
        # PermissionError: Windows, while the file is being deleted.
        return None


def write_whole(path: Path, data: bytes) -> None:
    """Takes a path and bytes. Writes them so nobody sees half a file.

    They go to a temporary file in the same folder first, which is then
    renamed. Renaming is a single step, so a reader finds either no file or
    the whole file. A failure to write is logged; the visitor still gets the
    file that was drawn.
    """
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        handle, temporary = tempfile.mkstemp(
            prefix=TEMPORARY_START, dir=path.parent
        )
        try:
            file = os.fdopen(handle, "wb")
        except BaseException:
            os.close(handle)
            Path(temporary).unlink(missing_ok=True)
            raise
        try:
            with file:
                file.write(data)
            os.replace(temporary, path)
        except BaseException:
            Path(temporary).unlink(missing_ok=True)
            raise
    except PermissionError:
        # Windows: another process renamed its copy there a moment ago and
        # someone is reading it. That copy is just as good.
        if not path.is_file():
            log.exception("A finished file could not be kept")
    except OSError:
        log.exception("A finished file could not be kept")


def folders_in(folder: Path) -> list[Path]:
    """Takes a folder. Gives the folders in it, or [] if it is not there."""
    try:
        return [entry for entry in folder.iterdir() if entry.is_dir()]
    except FileNotFoundError:
        return []


def remove_files(folder: Path, version: str, oldest: float,
                 oldest_part: float) -> int:
    """Deletes the files in a folder that are old or of another version.

    Takes the folder, the current code version, the oldest time a finished
    file may have and the oldest time a temporary one may have. Gives how
    many went.
    """
    deleted = 0
    for path in folder.iterdir():
        if not path.is_file():
            continue
        try:
            made = path.stat().st_mtime
        except FileNotFoundError:
            continue
        if path.name.startswith(TEMPORARY_START):
            old = made < oldest_part
        else:
            old = made < oldest or not path.name.startswith(f"{version}-")
        if old and remove_file(path):
            deleted += 1
    return deleted


def remove_file(path: Path) -> bool:
    """Takes a path. Deletes the file. Gives False if that failed."""
    try:
        path.unlink(missing_ok=True)
        return True
    except OSError:
        # Windows keeps a file that is being sent. The next run deletes it.
        log.warning("A kept file could not be deleted yet")
        return False


def remove_folder(folder: Path) -> int:
    """Takes a folder. Deletes it with its files. Gives how many files went."""
    deleted = 0
    if not folder.is_dir():
        return 0
    for path in sorted(folder.rglob("*"), reverse=True):
        if path.is_dir():
            remove_if_empty(path)
        elif remove_file(path):
            deleted += 1
    remove_if_empty(folder)
    return deleted


def remove_if_empty(folder: Path) -> None:
    """Takes a folder. Deletes it if nothing is left in it."""
    try:
        folder.rmdir()
    except OSError:
        pass  # not empty, or already gone
