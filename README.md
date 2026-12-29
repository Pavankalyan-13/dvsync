# Task 4: Incremental Sync Service

A Python command-line service that incrementally synchronizes eight fictional ElaiLink leaf-shed monitors into SQLite. It handles unreliable network requests, page cursors, duplicate deliveries, corrected sensor revisions and leaf-heating excursion reports.

## 1. Project overview

The Devamalai Small Tea Growers' Co-operative (a fictional training scenario) keeps leaf in collection-centre sheds before the factory lorry collects it. Each gateway records temperature, shed load, fan state and power source every five minutes. `dvsync` collects those readings without double-counting them, keeps the newest revision and identifies sustained heating after a shed has cooled.

The client communicates with the mock gateway over HTTP only. It does not read `mock_gateway/data/` directly.

## 2. Features

- Installable Python package with `dvsync sync`, `dvsync status` and `dvsync excursions` commands.
- INI configuration, with the client token read only from the `DVSYNC_TOKEN` environment variable.
- HTTP timeouts, JSON validation, retries, `Retry-After` support and bounded exponential backoff with jitter.
- Parallel syncing across devices and sequential pagination within each device.
- SQLite page transactions: readings and the next cursor are saved together.
- Revision-aware upsert: unseen rows insert, a higher revision replaces, and same/lower revisions are ignored.
- Run-level counters, per-device sync status and log entries containing UTC time, level, run ID and device ID.
- Full-database leaf-heating excursion reporting.

## 3. Requirements and installation

- Python 3.9 or newer.
- Git.
- No runtime third-party dependencies; the package uses the Python standard library.

From the repository root, create and activate a virtual environment if desired, then install the package:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -e .
Copy-Item config/dvsync.example.ini dvsync.ini
```

Edit `dvsync.ini` only if you need to change the local URL, timeouts, page limit, worker count, database path, log path or report path. Do not put a token in the INI file.

## 4. Start the local practice gateway

Open a first PowerShell terminal. Use a local practice value of your choice and set it in the environment before starting the server:

```powershell
$env:ELAILINK_MOCK_TOKEN = "choose-a-local-practice-token"
py mock_gateway/elailink_mock.py --day 1
```

The mock gateway listens only on `127.0.0.1`. The `--day` value is 1, 2 or 3. To simulate the next day, stop the server with `Ctrl+C` and restart it with the next day number. The database must be kept between days.

In a second PowerShell terminal, set the same value for the client:

```powershell
$env:DVSYNC_TOKEN = "choose-a-local-practice-token"
```

The token is not stored in client source, configuration, SQLite, logs or this repository. The mock server's practice token is supplied through `ELAILINK_MOCK_TOKEN` at runtime.

Optional manual API checks while the server is running:

```powershell
curl.exe http://127.0.0.1:8765/__health
curl.exe http://127.0.0.1:8765/v1/devices
curl.exe -H "Authorization: Bearer $env:ELAILINK_MOCK_TOKEN" http://127.0.0.1:8765/v1/devices
curl.exe -H "Authorization: Bearer $env:ELAILINK_MOCK_TOKEN" "http://127.0.0.1:8765/v1/devices/LS01/readings?limit=5"
```

The first endpoint is practice-only and requires no token. The unauthenticated API call returns 401. The final call demonstrates the API's invalid-limit response (400).

## 5. Command-line usage

Show help:

```powershell
dvsync --help
```

Recorded help output:

```text
usage: dvsync [-h] {sync,excursions,status} ...

Incrementally sync ElaiLink leaf-shed readings into SQLite.

positional arguments:
  {sync,excursions,status}
    sync                sync all devices (or one device) from the local gateway
    excursions          rebuild the leaf-heating excursion report from SQLite
    status              show the stored reading and sync status for each device

options:
  -h, --help            show this help message and exit
```

Sync all devices:

```powershell
dvsync sync --config dvsync.ini
```

Sync one device (optional feature):

```powershell
dvsync sync --config dvsync.ini --device LS03
```

View device status:

```powershell
dvsync status --config dvsync.ini
```

Rebuild the excursion CSV from the complete database:

```powershell
dvsync excursions --config dvsync.ini
```

Print without writing the CSV:

```powershell
dvsync excursions --config dvsync.ini --dry-run
```

Every subcommand accepts `--config PATH`. The default is `dvsync.ini` in the current directory.

## 6. Three-day run results

A fresh local database was used for the recorded three-day run. The full console summaries, exit codes, `/__stats` output after each sync and final `check_db.py` output are saved in [`docs/run-log.md`](docs/run-log.md).

| Run | Exit code | Pages | Readings received | New readings | Corrected | Failed devices | Gateway requests |
|---|---:|---:|---:|---:|---:|---|---:|
| Day 1 | 2 | 21 | 1,991 | 1,985 | 0 | LS07 | 31 |
| Day 2 | 2 | 22 | 2,050 | 2,041 | 0 | LS07 | 32 |
| Day 3 | 0 | 31 | 2,911 | 2,880 | 19 | none | 36 |
| Day 3 second sync | 0 | 8 | 3 | 0 | 0 | none | 9 |

- Day 1 used 31 gateway requests, below the 60-request budget.
- Day 2 served 2,050 readings for 2,041 new rows (0.44% more than new rows).
- Day 3's first sync served 2,911 readings for 2,880 new rows (1.08% more). The second day-3 sync inserted 0 new rows. It received 3 duplicate rows from the gateway's deliberate LS05 cursor overlap; the primary key/revision rule ignored them. Combined day-3 served readings were 2,914 versus 2,880 new rows (1.18% overhead).
- Day 1 completed in approximately 10 seconds in the recorded run, below the 60-second budget.

The exit code is 2 on days 1 and 2 because LS07 is deliberately offline in the mock gateway and its five attempts are exhausted. The other devices still sync. On day 3 LS07 is reachable and the complete run returns exit code 0.

## 7. Database verification

The final `tools/check_db.py dvsync.db` run passed every schema and integrity check. It reported 6,906 readings in total:

| Device | Stored readings | Revision 2+ |
|---|---:|---:|
| LS01 | 864 | 0 |
| LS02 | 864 | 0 |
| LS03 | 864 | 0 |
| LS04 | 864 | 0 |
| LS05 | 858 | 0 |
| LS06 | 864 | 19 |
| LS07 | 864 | 0 |
| LS08 | 864 | 0 |
| **Total** | **6,906** | **19** |

The 19 higher revisions belong to LS06 and were correctly applied on day 3. The database has the required primary key `(device_id, reading_id)`, stored timestamps exactly as received, and valid fan/power values.

The database file, SQLite WAL files, local INI file and logs are excluded by `.gitignore`. The database is generated locally by the runbook and is not committed.

## 8. Excursion reports and day-2/day-3 difference

The quality rule is implemented exactly as specified in `SYNC-REQUIREMENTS.md` R9. A device becomes armed after a reading at or below 24.0 °C while at least 50 kg remains. It is disarmed by a load increase greater than 20 kg or a load below 50 kg. An excursion is a run of at least three consecutive armed readings strictly above 30.0 °C; a reading at exactly 30.0 °C breaks the run.

The reports are:

- [`reports/excursions_day2.csv`](reports/excursions_day2.csv): 3 excursions (LS02, LS04 and LS06).
- [`reports/excursions_day3.csv`](reports/excursions_day3.csv): 4 excursions (LS02, LS04, LS07 and LS08).

The reports differ because the report is rebuilt from the whole database, not just the latest page. Day 3 delivers 19 corrected LS06 readings; those higher revisions change the historical temperature sequence so its day-2 run no longer qualifies as an excursion. LS07 was offline on days 1 and 2, then its historical readings arrived on day 3 and revealed an excursion. LS08's newly available third-day readings add another excursion. A whole-database rebuild is necessary to include late readings and to remove runs invalidated by corrections.

## 9. Retry and crash-safety decisions

- Each HTTP request uses the configured timeout and no more than `max_attempts` attempts.
- HTTP 429/500/502/503/504, network faults, timeouts and invalid JSON are retried. HTTP 400/401/404 are not retried. A 401 stops the complete run with exit code 1.
- `Retry-After` is honoured when present. Otherwise the delay is 0.5, 1, 2, 4 seconds and so on, plus up to 0.25 seconds of jitter, capped at 8 seconds.
- An offline device receives five requests when `max_attempts=5`: one initial attempt plus four retries. The fallback waits total approximately 7.5 to 8.5 seconds when no `Retry-After` is supplied (jitter dependent). For LS07 the mock returns 502 on every attempt and the client moves on after the fifth.
- A page's rows and its `next_cursor` are saved in one SQLite transaction. If stopped before commit, that page is fetched again; committed earlier pages remain safe. If stopped after commit, the next run resumes at the stored cursor.
- If revision 2 is stored and revision 1 arrives later, revision 2 remains because updates are accepted only when the incoming revision is strictly greater.
- The sync path holds only one API page per device at a time; it does not load a device's full history into memory.

## 10. Tests

The project has 14 automated `unittest` tests, including backoff, revision rules, cursor persistence, excursion edge cases and an integration test that starts the local mock server in a subprocess on a free port.

Run them with:

```powershell
python -m unittest discover -s tests -v
```

Full recorded output:

```text
test_cursor_and_reading_are_saved_together (test_database.DatabaseRevisionTests.test_cursor_and_reading_are_saved_together) ... ok
test_higher_revision_replaces_previous (test_database.DatabaseRevisionTests.test_higher_revision_replaces_previous) ... ok
test_lower_revision_does_not_replace_newer (test_database.DatabaseRevisionTests.test_lower_revision_does_not_replace_newer) ... ok
test_new_reading_is_inserted (test_database.DatabaseRevisionTests.test_new_reading_is_inserted) ... ok
test_same_revision_is_ignored (test_database.DatabaseRevisionTests.test_same_revision_is_ignored) ... ok
test_empty_shed_disarms (test_excursions.ExcursionTests.test_empty_shed_disarms) ... ok
test_exactly_thirty_degrees_breaks_run (test_excursions.ExcursionTests.test_exactly_thirty_degrees_breaks_run) ... ok
test_fresh_leaf_addition_disarms_until_cooled (test_excursions.ExcursionTests.test_fresh_leaf_addition_disarms_until_cooled) ... ok
test_report_uses_highest_revision_rows_supplied (test_excursions.ExcursionTests.test_report_uses_highest_revision_rows_supplied) ... ok
test_three_consecutive_warm_readings_are_excursion (test_excursions.ExcursionTests.test_three_consecutive_warm_readings_are_excursion) ... ok
test_two_warm_readings_are_not_excursion (test_excursions.ExcursionTests.test_two_warm_readings_are_not_excursion) ... ok
test_exponential_backoff_with_jitter (test_http_client.RetryDelayTests.test_exponential_backoff_with_jitter) ... ok
test_retry_after_takes_precedence (test_http_client.RetryDelayTests.test_retry_after_takes_precedence) ... ok
test_day_one_sync_saves_pages_and_continues_after_offline_device (test_integration.MockGatewayIntegrationTests.test_day_one_sync_saves_pages_and_continues_after_offline_device) ... ok

----------------------------------------------------------------------
Ran 14 tests in 4.371s

OK
```

## 11. What I would do next

1. Add structured JSON logs and a small log-rotation policy for long-running deployments.
2. Add an operational dashboard showing sync health, device freshness and excursion trends.
3. Add a configurable alert destination for new excursions and devices that repeatedly fail.
4. Add database backup/restore commands and a documented retention policy.
5. Extend integration tests to simulate process interruption between page commits and verify clean resume behavior.

## 12. Security and data notice

The gateway, co-operative, centres, sensor readings and banking/company details in the training kit are fictional. The mock service listens only on `127.0.0.1`. Do not point this client at another server. Set the token in the local environment; never commit it. Before committing, search the repository and log files for your chosen local token and confirm it is absent.

## 13. Internship presentation attachments

- `internship_report.md` — editable report draft. Fill in the roll number, internship ID, dates and final public project links. Review every project description so it accurately reflects your own contribution.
- `internship_slides.pdf` — eight-slide presentation for a short talk.
- `internship_slides.pptx` — editable PowerPoint source for the slides.
- `viva_answers.md` — sample answers and Task 4 technical review questions. Practise explaining them in your own words.

The report and slides are working drafts. In particular, reproduce the Task 4 setup and test commands on your laptop before presenting the Task 4 verification results as your own local run.
