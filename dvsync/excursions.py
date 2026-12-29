from __future__ import annotations

import csv
import sqlite3
from pathlib import Path
from typing import Iterable

HEADER = ["device_id", "centre_id", "start_ts", "end_ts", "readings", "peak_temp_c"]


def find_excursions(rows: Iterable[dict]) -> list[dict]:
    """Apply the supplied heating rule to readings already sorted by timestamp."""
    by_device: dict[str, list[dict]] = {}
    for row in rows:
        by_device.setdefault(row["device_id"], []).append(row)

    reports: list[dict] = []
    for device_id in sorted(by_device):
        readings = sorted(by_device[device_id], key=lambda r: r["ts"])
        armed = False
        previous_load = None
        run: list[dict] = []

        def emit() -> None:
            if len(run) >= 3:
                reports.append({
                    "device_id": device_id,
                    "centre_id": run[0]["centre_id"],
                    "start_ts": run[0]["ts"],
                    "end_ts": run[-1]["ts"],
                    "readings": len(run),
                    "peak_temp_c": f"{max(float(x['temp_c']) for x in run):.1f}",
                })

        for r in readings:
            load = int(r["load_kg"])
            temp = float(r["temp_c"])
            if previous_load is not None and load - previous_load > 20:
                armed = False
            if load < 50:
                armed = False
            if armed and temp > 30.0:
                run.append(r)
            else:
                emit()
                run = []
            if temp <= 24.0 and load >= 50:
                armed = True
            previous_load = load
        emit()
    return sorted(reports, key=lambda x: (x["device_id"], x["start_ts"]))


def build_report(db_path: str | Path, output_csv: str | Path) -> list[dict]:
    con = sqlite3.connect(str(db_path))
    con.row_factory = sqlite3.Row
    try:
        rows = [dict(r) for r in con.execute(
            "SELECT device_id, centre_id, ts, temp_c, load_kg FROM readings ORDER BY device_id, ts, reading_id"
        )]
    finally:
        con.close()
    results = find_excursions(rows)
    path = Path(output_csv)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=HEADER)
        writer.writeheader()
        writer.writerows(results)
    return results


def print_report(rows: list[dict]) -> None:
    print(f"{'DEVICE':<8} {'CENTRE':<8} {'START':<26} {'END':<26} {'READINGS':>8} {'PEAK':>7}")
    for r in rows:
        print(f"{r['device_id']:<8} {r['centre_id']:<8} {r['start_ts']:<26} {r['end_ts']:<26} {r['readings']:>8} {r['peak_temp_c']:>7}")
    print(f"Excursions: {len(rows)}")
