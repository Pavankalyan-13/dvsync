"""Print the mock gateway's request statistics as a table.

Usage:  python tools/show_stats.py [--url http://127.0.0.1:8765]

Paste this output into your run log after each sync run.
"""
from __future__ import annotations

import argparse
import json
import sys
from urllib.request import urlopen


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--url", default="http://127.0.0.1:8765")
    args = p.parse_args(argv)
    try:
        with urlopen(args.url.rstrip("/") + "/__stats", timeout=5) as r:
            s = json.loads(r.read())
    except OSError as exc:
        print(f"Could not reach the mock gateway at {args.url}: {exc}")
        return 1
    print(f"Mock gateway day {s['day']}, started {s['started_at']}")
    print(f"{'device':<8}{'requests':>10}{'readings served':>17}  status codes")
    for dev, d in s["by_device"].items():
        codes = ", ".join(f"{k}x{v}" for k, v in sorted(d["status"].items()))
        print(f"{dev:<8}{d['requests']:>10}{d['readings_served']:>17}  {codes}")
    served = sum(d["readings_served"] for d in s["by_device"].values())
    print(f"{'total':<8}{s['requests_total']:>10}{served:>17}  (includes {s['devices_list_requests']} device-list request(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
