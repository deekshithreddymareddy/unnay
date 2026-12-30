# SPDX-License-Identifier: AGPL-3.0-or-later
"""Start the website and open it in the browser:  python app.py

Only for your own computer. Settings can be put in the .env file next to this
one. Copy .env.example to see which there are.

The site runs in a program of its own. When a file of the site changes, that
program ends and a new one starts. Without this the old program would go on
with old pages and new styles, and every page would look broken.
"""

import os
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

HOST = "127.0.0.1"
PORT = 5000
URL = f"http://{HOST}:{PORT}"
ROOT = Path(__file__).resolve().parent
VENV = ROOT / ".venv"
FOLDERS = ("vama", "vama_web")
WATCHED = {".py", ".html", ".svg", ".css", ".js", ".json", ".tsv"}
PAUSE = 4  # seconds between two looks at the files
CHANGED = 3  # the code with which the site ends when its files have changed


def project_python() -> str:
    """Gives the Python in .venv, where the libraries are, or this one."""
    if sys.platform == "win32":
        python = VENV / "Scripts" / "python.exe"
    else:
        python = VENV / "bin" / "python"
    return str(python) if python.exists() else sys.executable


def files_now() -> set[tuple[str, int, int]]:
    """Gives the name, the time of the last change and the size of every file
    of the site."""
    found = set()
    for folder in FOLDERS:
        for path in (ROOT / folder).rglob("*"):
            if path.suffix not in WATCHED:
                continue
            try:
                state = path.stat()
            except FileNotFoundError:  # just replaced
                continue
            found.add((str(path), state.st_mtime_ns, state.st_size))
    return found


def wait_for_change(seen: set, pause: float = PAUSE) -> None:
    """Takes the files as they were. Comes back once they have changed and
    nothing has been saved for a moment."""
    now = seen
    while now == seen:
        time.sleep(pause)
        now = files_now()
    before = seen
    while now != before:
        before = now
        time.sleep(pause)
        now = files_now()


def keep_site_running() -> None:
    """Starts the site, and starts it again after every change of its files."""
    way = "first"
    while True:
        seen = files_now()
        command = [project_python(), __file__, way]
        try:
            code = subprocess.call(command)
            if code != CHANGED:
                if way == "first" or not code:
                    sys.exit(code)
                print("The new version does not start (see above). Waiting "
                      "for the next change.")
                wait_for_change(seen)
        except KeyboardInterrupt:
            sys.exit(0)
        way = "again"


def is_running(host: str = HOST, port: int = PORT) -> bool:
    """Takes an address. True if a program answers there already.

    Windows lets two programs share a port. The older one would then keep
    answering, with its old code and the new page files, and pages would fail.
    """
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(1)
        return probe.connect_ex((host, port)) == 0


def end_after_change(seen: set) -> None:
    """Takes the files as they were at the start. Ends this program once they
    have changed, so that keep_site_running starts a new one."""
    wait_for_change(seen)
    print("The site has changed. Starting the new version.", flush=True)
    os._exit(CHANGED)


def run_site(way: str) -> None:
    """Takes "first" or "again". Runs the site, and opens the browser one
    second later if this is the first start."""
    seen = files_now()
    watch = threading.Thread(target=end_after_change, args=(seen,), daemon=True)
    watch.start()

    from vama_web import create_app
    from vama_web.payment_watch import start_payment_watch
    from vama_web.settings import DEVELOPMENT, load_env_file, read_setting

    load_env_file()
    if not read_setting("VAMA_ENV"):
        # This site can only be opened on this computer. Without this it would
        # ask for the settings of a public site.
        os.environ["VAMA_ENV"] = DEVELOPMENT
    app = create_app()
    print(f"Website running at {URL}  (press Ctrl+C to stop)")
    payments = app.config["PAYMENTS"]
    if payments and payments.is_test:
        print("Payments: test mode, no real money")
    elif payments:
        print(f"Payments: {app.config['PAYMENT_MODE']}, real payments")
    else:
        print("Payments: off, nothing on sale. Set PAYMENT_MODE=test to try.")
    start_payment_watch(app)
    if way == "first":
        threading.Timer(1, webbrowser.open, [URL]).start()
    app.run(host=HOST, port=PORT)


def main() -> None:
    """Starts the site, unless it is running already."""
    if len(sys.argv) > 1:
        run_site(sys.argv[1])
        return
    if is_running():
        sys.exit(
            f"Unnay is already running at {URL}, maybe with older code.\n"
            "Close its window (or press Ctrl+C in it) and start again. If you "
            "cannot find the window, restart the computer."
        )
    keep_site_running()


if __name__ == "__main__":
    main()
