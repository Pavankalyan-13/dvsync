from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCHEMA = """
CREATE TABLE IF NOT EXISTS readings (
    device_id TEXT NOT NULL,
    reading_id TEXT NOT NULL,
    revision INTEGER NOT NULL,
    centre_id TEXT NOT NULL,
    ts TEXT NOT NULL,
    temp_c REAL NOT NULL,
    load_kg INTEGER NOT NULL,
    fan_on INTEGER NOT NULL,
    power TEXT NOT NULL,
    received_at TEXT NOT NULL,
    PRIMARY KEY (device_id, reading_id)
);

CREATE TABLE IF NOT EXISTS sync_state (
    device_id TEXT PRIMARY KEY,
    cursor TEXT,
    last_success_at TEXT,
    last_error TEXT
);

CREATE TABLE IF NOT EXISTS sync_runs (
    run_id TEXT PRIMARY KEY,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    exit_code INTEGER,
    pages INTEGER,
    readings_received INTEGER,
    readings_new INTEGER,
    readings_updated INTEGER,
    failed_devices TEXT
);

CREATE INDEX IF NOT EXISTS idx_readings_device_ts
ON readings(device_id, ts);
"""


def utc_now() -> str:
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z")
    )


def connect(db_path: str | Path) -> sqlite3.Connection:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    con = sqlite3.connect(
        str(path),
        timeout=30,
        isolation_level=None,
    )

    con.row_factory = sqlite3.Row
    con.execute("PRAGMA busy_timeout = 30000")
    con.execute("PRAGMA foreign_keys = ON")

    return con


def initialize(db_path: str | Path) -> None:
    with closing(connect(db_path)) as con:
        con.execute("PRAGMA journal_mode = WAL")
        con.executescript(SCHEMA)


def ensure_devices(
    db_path: str | Path,
    devices: list[dict[str, Any]],
) -> None:

    with closing(connect(db_path)) as con:
        con.execute("BEGIN IMMEDIATE")

        try:
            for device in devices:
                con.execute(
                    """
                    INSERT OR IGNORE INTO sync_state
                    (device_id, cursor, last_success_at, last_error)
                    VALUES (?, NULL, NULL, NULL)
                    """,
                    (device["device_id"],),
                )

            con.commit()

        except Exception:
            con.rollback()
            raise


def get_cursor(
    con: sqlite3.Connection,
    device_id: str,
) -> str | None:

    row = con.execute(
        "SELECT cursor FROM sync_state WHERE device_id = ?",
        (device_id,),
    ).fetchone()

    return row["cursor"] if row else None


def save_page(
    con: sqlite3.Connection,
    device_id: str,
    readings: list[dict[str, Any]],
    next_cursor: str | None,
) -> tuple[int, int, int]:

    received = len(readings)
    new_count = 0
    updated_count = 0
    stored_at = utc_now()

    con.execute("BEGIN IMMEDIATE")

    try:
        for row in readings:

            existing = con.execute(
                """
                SELECT revision
                FROM readings
                WHERE device_id = ? AND reading_id = ?
                """,
                (device_id, row["reading_id"]),
            ).fetchone()

            if existing is None:
                new_count += 1

            elif int(row["revision"]) > int(existing["revision"]):
                updated_count += 1

            con.execute(
                """
                INSERT INTO readings (
                    device_id,
                    reading_id,
                    revision,
                    centre_id,
                    ts,
                    temp_c,
                    load_kg,
                    fan_on,
                    power,
                    received_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

                ON CONFLICT(device_id, reading_id)
                DO UPDATE SET
                    revision = excluded.revision,
                    centre_id = excluded.centre_id,
                    ts = excluded.ts,
                    temp_c = excluded.temp_c,
                    load_kg = excluded.load_kg,
                    fan_on = excluded.fan_on,
                    power = excluded.power,
                    received_at = excluded.received_at

                WHERE excluded.revision > readings.revision
                """,
                (
                    device_id,
                    row["reading_id"],
                    int(row["revision"]),
                    row["centre_id"],
                    row["ts"],
                    float(row["temp_c"]),
                    int(row["load_kg"]),
                    1 if row["fan_on"] else 0,
                    row["power"],
                    stored_at,
                ),
            )

        con.execute(
            """
            UPDATE sync_state
            SET cursor = ?, last_error = NULL
            WHERE device_id = ?
            """,
            (next_cursor, device_id),
        )

        con.commit()

    except Exception:
        con.rollback()
        raise

    return received, new_count, updated_count


def mark_device_success(
    con: sqlite3.Connection,
    device_id: str,
) -> None:

    con.execute(
        """
        UPDATE sync_state
        SET last_success_at = ?, last_error = NULL
        WHERE device_id = ?
        """,
        (utc_now(), device_id),
    )


def mark_device_error(
    con: sqlite3.Connection,
    device_id: str,
    error: str,
) -> None:

    con.execute(
        """
        UPDATE sync_state
        SET last_error = ?
        WHERE device_id = ?
        """,
        (error[:500], device_id),
    )


def start_run(
    db_path: str | Path,
    run_id: str,
) -> str:

    started = utc_now()

    with closing(connect(db_path)) as con:
        con.execute(
            """
            INSERT INTO sync_runs (
                run_id,
                started_at,
                finished_at,
                exit_code,
                pages,
                readings_received,
                readings_new,
                readings_updated,
                failed_devices
            )
            VALUES (?, ?, NULL, NULL, 0, 0, 0, 0, '')
            """,
            (run_id, started),
        )

    return started


def finish_run(
    db_path: str | Path,
    run_id: str,
    exit_code: int,
    pages: int,
    received: int,
    new: int,
    updated: int,
    failed_devices: list[str],
) -> None:

    with closing(connect(db_path)) as con:
        con.execute(
            """
            UPDATE sync_runs
            SET
                finished_at = ?,
                exit_code = ?,
                pages = ?,
                readings_received = ?,
                readings_new = ?,
                readings_updated = ?,
                failed_devices = ?
            WHERE run_id = ?
            """,
            (
                utc_now(),
                exit_code,
                pages,
                received,
                new,
                updated,
                ",".join(sorted(failed_devices)),
                run_id,
            ),
        )