# dvsync design

## Purpose

`dvsync` incrementally copies readings from the local ElaiLink HTTP gateway into SQLite. It is designed for at-least-once delivery, late readings, corrected revisions, slow links and device outages. The gateway is accessed only over HTTP; the client never reads the mock gateway's CSV data directly.

## Modules

- `dvsync.config`: loads and validates the INI configuration. The API token is read only from `DVSYNC_TOKEN`.
- `dvsync.http_client`: sends authenticated GET requests with timeouts, JSON validation, retryable-status handling, `Retry-After` and bounded exponential backoff.
- `dvsync.db`: creates the required SQLite tables, stores page data, applies the revision-aware upsert and saves cursors atomically.
- `dvsync.sync`: fetches the device list, runs one sequential page loop per device in a thread pool, writes run totals and sets exit codes.
- `dvsync.excursions`: rebuilds the heating report using all stored latest-revision readings.
- `dvsync.cli`: exposes `sync`, `excursions` and `status` commands.

## Page flow

```text
                 DVSYNC_TOKEN (environment)
                           |
                           v
CLI -> INI config -> HTTP client -> GET /v1/devices
                                    |
                           ThreadPoolExecutor
                          /   /   |   ...   \
                       LS01 LS02 LS03       LS08
                        |    |    |           |
                  sequential page requests per device
                        |    |    |           |
                        v    v    v           v
                   JSON page + next_cursor response
                           |
                           v
                  BEGIN IMMEDIATE transaction
                    - insert unseen readings
                    - replace only higher revisions
                    - ignore same/lower revisions
                    - update device cursor
                           |
                         COMMIT
                           |
                           v
                  SQLite readings + sync_state
                           |
             +-------------+----------------+
             |                              |
             v                              v
      sync_runs + status             full DB excursion scan
                                            |
                                            v
                                      CSV excursion report
```

## Cursor and transaction safety

Each device has one `sync_state` row. Its opaque `cursor` is read before requesting that device's next page. For each response, the readings and returned `next_cursor` are written in one `BEGIN IMMEDIATE`/`COMMIT` transaction. If a process stops before the commit, neither the page nor its cursor update is kept; the gateway sends that page again. If it stops after commit, the next run starts from the saved cursor. The primary key `(device_id, reading_id)` prevents duplicate rows, and the SQL upsert changes a stored row only when the incoming revision is higher.

## Concurrency and failure handling

Different devices run in a thread pool. Pages for one device are requested sequentially. HTTP 429/500/502/503/504, network faults, timeouts and invalid JSON are retried up to `max_attempts`; `Retry-After` takes precedence over exponential backoff. A device that exhausts attempts is recorded as failed, while the other devices continue. HTTP 401 stops the run with exit code 1. Each log entry includes a UTC timestamp, level, run ID and device ID where relevant.

## Excursion report

The report reads the complete stored readings table, which already contains only the highest revision for each `(device_id, reading_id)`. It sorts readings by timestamp per device and applies R9 in the exact specified order. The report is rebuilt from the full database on every invocation so a late reading or correction can add, remove or change an excursion that began before the latest sync.

## Tests

Unit tests cover retry timing, revision ordering, cursor persistence, excursion edge cases and a subprocess integration test which starts the mock gateway on a free port and runs a day-1 sync into a temporary database.
