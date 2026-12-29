from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
from pathlib import Path

from .config import load_config
from .db import connect
from .excursions import build_report, print_report
from .sync import perform_sync


def _add_config(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--config", default="dvsync.ini", help="INI configuration file (default: dvsync.ini)")


def _status(settings, as_json: bool = False) -> int:
    if not Path(settings.db_path).exists():
        print(f"Database not found: {settings.db_path}")
        return 1
    con = connect(settings.db_path)
    try:
        devices = con.execute(
            """SELECT s.device_id, s.cursor, s.last_success_at, s.last_error,
                      COUNT(r.reading_id) AS readings,
                      COALESCE(SUM(CASE WHEN r.revision >= 2 THEN 1 ELSE 0 END), 0) AS higher_revisions
               FROM sync_state s LEFT JOIN readings r ON r.device_id = s.device_id
               GROUP BY s.device_id, s.cursor, s.last_success_at, s.last_error
               ORDER BY s.device_id"""
        ).fetchall()
    finally:
        con.close()
    records = [dict(r) for r in devices]
    if as_json:
        print(json.dumps(records, indent=2))
    else:
        for r in records:
            print(f"{r['device_id']}: readings={r['readings']} revision_2+={r['higher_revisions']} "
                  f"last_success={r['last_success_at'] or 'never'} last_error={r['last_error'] or 'none'}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="dvsync", description="Incrementally sync ElaiLink leaf-shed readings into SQLite.")
    sub = parser.add_subparsers(dest="command", required=True)

    sync_parser = sub.add_parser("sync", help="sync all devices (or one device) from the local gateway")
    _add_config(sync_parser)
    sync_parser.add_argument("--device", help="sync only this device ID")

    excursion_parser = sub.add_parser("excursions", help="rebuild the leaf-heating excursion report from SQLite")
    _add_config(excursion_parser)
    excursion_parser.add_argument("--dry-run", action="store_true", help="print the report without writing the CSV")

    status_parser = sub.add_parser("status", help="show the stored reading and sync status for each device")
    _add_config(status_parser)
    status_parser.add_argument("--json", action="store_true", help="print status as JSON")
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        settings = load_config(args.config)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.command == "status":
        return _status(settings, args.json)
    if args.command == "excursions":
        if not Path(settings.db_path).exists():
            print(f"Error: database not found: {settings.db_path}", file=sys.stderr)
            return 1
        if args.dry_run:
            import sqlite3
            con = sqlite3.connect(settings.db_path)
            con.row_factory = sqlite3.Row
            try:
                from .excursions import find_excursions
                rows = [dict(r) for r in con.execute("SELECT device_id, centre_id, ts, temp_c, load_kg FROM readings ORDER BY device_id, ts, reading_id")]
            finally:
                con.close()
            report = find_excursions(rows)
        else:
            report = build_report(settings.db_path, settings.excursions_csv)
            print(f"Wrote {len(report)} excursions to {settings.excursions_csv}")
        print_report(report)
        return 0

    token = os.environ.get("DVSYNC_TOKEN", "").strip()
    if not token:
        print("Error: DVSYNC_TOKEN is not set; set it in your environment before syncing.", file=sys.stderr)
        return 1
    code, _run_id = perform_sync(settings, token, args.device)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
