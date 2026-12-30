"""Build vama/data/old_clocks.json: the clocks before 1970 of the zones that
share a neighbour's clock in the package tzdata (vama/birthtime.py).

    python scripts/build_old_clocks.py /usr/share/zoneinfo

The folder must hold time zone files with the full history, which means built
with "PACKRATDATA=backzone PACKRATLIST=zone.tab" as Debian and Ubuntu do. The
data of the time zone database is in the public domain.
"""

import base64
import json
import sys
from datetime import datetime, timedelta
from io import BytesIO
from pathlib import Path
from zoneinfo import ZoneInfo

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))

from vama.birthtime import OLD_CLOCKS_FILE, SHARED_CLOCKS  # noqa: E402

# In 1945 Sweden had no summer time. A folder without the full history has
# Berlin's clock there.
PROBE = ("Europe/Stockholm", datetime(1945, 6, 15), timedelta(hours=1))


def main() -> None:
    """Takes the folder from the command line. Writes the file."""
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    folder = Path(sys.argv[1])
    name, moment, offset = PROBE
    zone = ZoneInfo.from_file(BytesIO((folder / name).read_bytes()), name)
    if moment.replace(tzinfo=zone).utcoffset() != offset:
        sys.exit(f"{folder} does not hold the full history before 1970.")
    clocks = {}
    for name in sorted(SHARED_CLOCKS):
        data = (folder / name).read_bytes()
        clocks[name] = base64.b64encode(data).decode("ascii")
    OLD_CLOCKS_FILE.write_text(
        json.dumps(clocks, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"{len(clocks)} zones written to {OLD_CLOCKS_FILE}")


if __name__ == "__main__":
    main()
