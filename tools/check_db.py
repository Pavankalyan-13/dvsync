"""Check your dvsync SQLite database against the required schema (SYNC-REQUIREMENTS.md, R6).

Usage:  python tools/check_db.py dvsync.db

PASS/FAIL lines are about structure and integrity. The per-device table is
information: you decide whether the numbers make sense.
"""
from __future__ import annotations

import re
import sqlite3
import sys
from datetime import datetime, timedelta

REQUIRED = {
    "readings": ["device_id", "reading_id", "revision", "centre_id", "ts", "temp_c", "load_kg", "fan_on",
                 "power", "received_at"],
    "sync_state": ["device_id", "cursor", "last_success_at", "last_error"],
    "sync_runs": ["run_id", "started_at", "finished_at", "exit_code", "pages", "readings_received", "readings_new",
                  "readings_updated", "failed_devices"],
}
TS = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+05:30$")
failures = 0


def report(ok: bool, msg: str) -> None:
    global failures
    print(("PASS  " if ok else "FAIL  ") + msg)
    failures += 0 if ok else 1


def main(path: str) -> int:
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    for table, cols in REQUIRED.items():
        report(table in tables, f"table {table} exists")
        if table in tables:
            have = [r[1] for r in con.execute(f"PRAGMA table_info({table})")]
            missing = [c for c in cols if c not in have]
            report(not missing, f"{table} has all required columns" + (f" (missing: {', '.join(missing)})" if missing else ""))
    if "readings" not in tables:
        return 1
    pk = [r[1] for r in sorted(con.execute("PRAGMA table_info(readings)"), key=lambda r: r[5]) if r[5] > 0]
    report(pk == ["device_id", "reading_id"], "readings primary key is (device_id, reading_id)")
    nulls = con.execute("SELECT count(*) FROM readings WHERE device_id IS NULL OR reading_id IS NULL OR revision IS NULL "
                        "OR ts IS NULL OR temp_c IS NULL OR load_kg IS NULL OR power IS NULL").fetchone()[0]
    report(nulls == 0, "no NULLs in required reading columns")
    report(con.execute("SELECT count(*) FROM readings WHERE revision < 1").fetchone()[0] == 0, "revisions are >= 1")
    report(con.execute("SELECT count(*) FROM readings WHERE fan_on NOT IN (0, 1)").fetchone()[0] == 0,
           "fan_on is 0 or 1")
    report(con.execute("SELECT count(*) FROM readings WHERE power NOT IN ('grid', 'dg', 'none')").fetchone()[0] == 0,
           "power is grid, dg or none")
    bad_ts = [r[0] for r in con.execute("SELECT ts FROM readings") if not TS.match(r[0] or "")]
    report(not bad_ts, "every ts is stored exactly as received (YYYY-MM-DDTHH:MM:SS+05:30)")
    report(con.execute("SELECT count(*) FROM readings WHERE reading_id NOT LIKE device_id || '-%'").fetchone()[0] == 0,
           "every reading_id belongs to its device")

    print()
    print(f"{'device':<8}{'readings':>10}{'rev 2+':>8}  {'first ts':<26}{'last ts':<26}{'gaps > 5 min':>12}")
    for dev, n, rev2, first, last in con.execute(
            "SELECT device_id, count(*), sum(revision >= 2), min(ts), max(ts) FROM readings GROUP BY device_id "
            "ORDER BY device_id"):
        times = [datetime.fromisoformat(r[0]) for r in
                 con.execute("SELECT ts FROM readings WHERE device_id = ? ORDER BY ts", (dev,))]
        gaps = sum(1 for a, b in zip(times, times[1:]) if b - a > timedelta(minutes=5))
        print(f"{dev:<8}{n:>10}{rev2:>8}  {first:<26}{last:<26}{gaps:>12}")
    total = con.execute("SELECT count(*) FROM readings").fetchone()[0]
    print(f"{'total':<8}{total:>10}")

    if "sync_runs" in tables:
        print("\nLast sync runs:")
        for row in con.execute("SELECT run_id, started_at, exit_code, pages, readings_received, readings_new, "
                               "readings_updated, failed_devices FROM sync_runs ORDER BY started_at DESC LIMIT 5"):
            print("  ", row)
    print()
    print("All structure checks passed." if failures == 0 else f"{failures} check(s) failed.")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
