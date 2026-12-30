"""Command line check of a chart.

python -m vama 1947-08-15 00:00 --lat 28.6139 --lon 77.2090
"""

import argparse
import json
import sys
from datetime import datetime

from .chart import DEFAULT_NODE_TYPE, calculate_chart


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m vama")
    parser.add_argument("date", help="birth date, YYYY-MM-DD")
    parser.add_argument("time", help="local birth time, HH:MM (24-hour)")
    parser.add_argument("--lat", type=float, required=True)
    parser.add_argument("--lon", type=float, required=True)
    parser.add_argument("--tz", default="Asia/Kolkata")
    parser.add_argument(
        "--node", choices=("mean", "true"), default=DEFAULT_NODE_TYPE
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    # Windows consoles and pipes may not default to UTF-8 for the degree sign.
    sys.stdout.reconfigure(encoding="utf-8")

    try:
        local = datetime.fromisoformat(f"{args.date}T{args.time}")
        chart = calculate_chart(
            local, args.lat, args.lon, tz=args.tz, node_type=args.node
        )
    except ValueError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2

    data = chart.to_dict()
    if args.json:
        print(json.dumps(data, indent=2))
        return 0

    print(f"Birth (UTC): {data['birth']['utc_time']}")
    print(f"Lahiri ayanamsha: {chart.ayanamsha:.4f}")
    print(f"Rashi: {chart.rashi}   Nakshatra: {chart.nakshatra}\n")
    print(f"{'':8} {'Sign':12} {'Degree':10} {'Ho':>2}  Nakshatra (pada)")
    for p in [data["lagna"], *data["planets"]]:
        retro = "  R" if p["retrograde"] else ""
        print(
            f"{p['name']:8} {p['sign']:12} {p['degree']:10} {p['house']:>2}  "
            f"{p['nakshatra']} ({p['pada']}){retro}"
        )
    print("\nMahadasha")
    for m in data["dasha"]["mahadashas"]:
        print(f"{m['lord']:8} {m['start']} to {m['end']}")
    for warning in data["warnings"]:
        print(f"\nNote: {warning}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
