# dvsync requirements

Written by the factory-office tech team of Devamalai Small Tea Growers' Co-operative (fictional). `R1` to `R11` are must-haves. Section "Nice to have" is optional.

## R1 · A real, installable package

- A Python package named `dvsync`, installable with `pip install -e .` from a `pyproject.toml`.
- Installing it gives a console command `dvsync` with three subcommands:
  - `dvsync sync` — one sync run over all devices.
  - `dvsync excursions` — build the excursion report from the database (see R9).
  - `dvsync status` — one line per device: readings stored, highest revision count, last successful sync, last error.
- Every subcommand accepts `--config PATH` (default `dvsync.ini`).
- Standard library is enough. If you add packages (for example `requests` or `pytest`), list them in `pyproject.toml` and explain why in your README.

## R2 · Configuration

An INI file read with `configparser`. Start from `config/dvsync.example.ini` in the kit.

```ini
[gateway]
base_url = http://127.0.0.1:8765
timeout_seconds = 5
page_limit = 100
max_attempts = 5

[sync]
workers = 4
db_path = dvsync.db
log_path = logs/dvsync.log

[report]
excursions_csv = reports/excursions.csv
```

The token comes **only** from the environment variable `DVSYNC_TOKEN`. If it is missing, print one clear line and exit with code 1.

## R3 · Survive a bad network

- Every HTTP request has a timeout of `timeout_seconds`.
- Retry on: connection errors, timeouts, a body that is not valid JSON, and HTTP `429`, `500`, `502`, `503`, `504`.
- Do not retry on `400`, `401` or `404`.
- Wait before each retry. If the response has a `Retry-After` header (seconds), wait that long. Otherwise use exponential backoff: 0.5 s, 1 s, 2 s, 4 s ... with some random jitter, never more than 8 s.
- Make at most `max_attempts` attempts per request. When they are used up, mark **that device** as failed for this run and carry on with the others.
- A `401` on any request ends the whole run with exit code 1.

## R4 · Work in parallel, politely

- Sync devices in parallel with a thread pool of `workers` threads (or `asyncio`, if you prefer and can explain it).
- Pages of one device are fetched one after another, never in parallel.

## R5 · Incremental and idempotent

- Keep each device's last `next_cursor` in the database. The next run continues from there. Never start from the beginning unless the database is new.
- Save a page's readings **and** the new cursor in the **same database transaction**. If the program crashes between pages, nothing is lost or counted twice.
- Store each reading once per `(device_id, reading_id)`. When a copy arrives:
  - not stored yet → insert it;
  - higher `revision` than the stored one → replace it;
  - same or lower `revision` → ignore it.
- Running `dvsync sync` twice in a row on the same day must add 0 new readings.

## R6 · Database schema

SQLite. Use exactly these table and column names (you may add more tables, columns and indexes). The kit's `tools/check_db.py` relies on them.

```sql
CREATE TABLE readings (
  device_id      TEXT    NOT NULL,
  reading_id     TEXT    NOT NULL,
  revision       INTEGER NOT NULL,
  centre_id      TEXT    NOT NULL,
  ts             TEXT    NOT NULL,   -- exactly as received, e.g. 2026-11-19T00:05:00+05:30
  temp_c         REAL    NOT NULL,
  load_kg       INTEGER NOT NULL,
  fan_on  INTEGER NOT NULL,   -- 0 or 1
  power          TEXT    NOT NULL,
  received_at    TEXT    NOT NULL,   -- when your client stored this revision, UTC ISO 8601
  PRIMARY KEY (device_id, reading_id)
);

CREATE TABLE sync_state (
  device_id        TEXT PRIMARY KEY,
  cursor           TEXT,
  last_success_at  TEXT,
  last_error       TEXT
);

CREATE TABLE sync_runs (
  run_id             TEXT PRIMARY KEY,
  started_at         TEXT NOT NULL,
  finished_at        TEXT,
  exit_code          INTEGER,
  pages              INTEGER,
  readings_received  INTEGER,
  readings_new       INTEGER,
  readings_updated   INTEGER,
  failed_devices     TEXT            -- comma-separated device IDs, empty if none
);
```

## R7 · Logging

- Use the `logging` module. Write to `log_path` and print a short summary to the console.
- Every log line has a timestamp, level, the run ID and, when relevant, the device ID.
- Log every retry: device, attempt number, reason, and how long you will wait.
- Never log the token or the `Authorization` header.

## R8 · Exit codes of `dvsync sync`

| Code | Meaning |
| --- | --- |
| 0 | Every device synced. |
| 2 | At least one device failed after all retries. The others were synced. |
| 1 | Nothing useful could run: missing token, bad config, database not writable, or the gateway answered `401`. |

The console summary at the end lists failed devices by ID.

## R9 · Leaf heating excursion report

The quality rule: green leaf starts to ferment and loses value if the heap heats up. Once the fans have cooled the heap to 24.0 °C or below, it must stay at or below 30.0 °C until the lorry collects it. Warm fresh leaf added to the shed restarts the cooling. A short spike (one or two readings) is not an excursion.

Apply this to each device, using only the **stored** readings (highest revision) sorted by `ts`. Follow the steps in this exact order for every reading `r`:

```
armed = False          # True once the leaf in the shed has been cooled
previous_load = None
run = []               # consecutive warm readings while armed

for r in readings sorted by ts:
    if previous_load is not None and r.load_kg - previous_load > 20:
        armed = False                      # fresh leaf was added
    if r.load_kg < 50:
        armed = False                      # shed is (nearly) empty
    if armed and r.temp_c > 30.0:
        run.append(r)
    else:
        if len(run) >= 3: report the run as one excursion
        run = []
    if r.temp_c <= 24.0 and r.load_kg >= 50:
        armed = True
    previous_load = r.load_kg

after the loop: if len(run) >= 3: report the run as one excursion
```

`dvsync excursions` writes a CSV with the header `device_id,centre_id,start_ts,end_ts,readings,peak_temp_c` (one row per excursion; `start_ts` and `end_ts` are the first and last warm readings; sorted by device, then start) and prints the same as a small table. The report is always rebuilt from the whole database.

## R10 · Tests

At least 10 automated tests (`unittest` or `pytest`), including:

- the backoff calculation, with and without `Retry-After`;
- the revision rule of R5 (new, higher, same, lower);
- saving and resuming a cursor;
- the excursion rule: a run of exactly 3, a run of 2, a run broken by a reading of exactly 30.0, fresh leaf that disarms, an empty shed;
- at least one integration test that starts `mock_gateway/elailink_mock.py --day 1` on a free port in a subprocess, runs one sync into a temporary database, and checks the result. Tip: give the test its own config with a short timeout and fewer attempts so it runs in seconds.

## R11 · Budgets

| What | Limit |
| --- | --- |
| Time for a full day-1 sync | under 60 seconds |
| HTTP requests in a day-1 sync (from `/__stats`) | at most 60 |
| `readings_served` in a day-2 or day-3 sync | at most 10% more than the readings that were new that day |
| Memory | never load a whole device's history into memory to sync it |

## Nice to have

- `dvsync sync --device LS03` to sync one device.
- A `--dry-run` for `excursions` that prints without writing.
- A GitHub Actions workflow that runs the tests.
- `dvsync status --json`.
