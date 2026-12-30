"""The planet positions stay right when the server copies itself.

gunicorn with --preload loads the site once and then copies the process. The
copies would share the open planet files and their reading places, and one of
them would read from where another one stopped.
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

# Opens the files, copies the process four times, and lets all copies read
# many positions at once. It prints a line only for a copy that is wrong.
SCRIPT = """
import os
from vama import ephemeris

DAYS = [2440000.5 + 37 * step for step in range(400)]
PLANETS = ("Sun", "Moon", "Mars", "Jupiter", "Saturn")


def read(days):
    return [ephemeris.longitude_and_speed(day, planet)
            for day in days for planet in PLANETS]


right = read(DAYS)
children = []
for number in range(4):
    child = os.fork()
    if child == 0:
        try:
            shift = 97 * number
            days = DAYS[shift:] + DAYS[:shift]
            cut = 5 * shift
            good = read(days) == right[cut:] + right[:cut]
        except Exception as error:
            print(error, flush=True)
            good = False
        os._exit(0 if good else 1)
    children.append(child)
bad = sum(os.waitpid(child, 0)[1] != 0 for child in children)
print("wrong copies:", bad, flush=True)
"""


@pytest.mark.skipif(not hasattr(os, "fork"), reason="Windows cannot fork")
def test_copies_of_the_process_read_the_right_positions():
    result = subprocess.run(
        [sys.executable, "-W", "ignore", "-c", SCRIPT],
        cwd=Path(__file__).parent.parent, capture_output=True, text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "wrong copies: 0"
