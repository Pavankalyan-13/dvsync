# Task 4: Incremental Sync Service

A Python command-line service that incrementally synchronizes eight fictional ElaiLink leaf-shed monitors into SQLite. It handles unreliable network requests, page cursors, duplicate deliveries, corrected sensor revisions, and leaf-heating excursion reports.

## 1. Project Overview

The Devamalai Small Tea Growers' Co-operative is a fictional training scenario. It stores harvested tea leaves in collection-centre sheds before the factory lorry collects them.

Each gateway records the following information every five minutes:

- Temperature
- Shed load
- Fan state
- Power source

The `dvsync` service collects these readings from the mock gateway and stores them in a local SQLite database.

The service is designed to avoid duplicate readings, preserve the newest available revision, resume synchronization from saved cursors, and identify sustained leaf-heating excursions.

The client communicates with the mock gateway through HTTP. It does not read files from `mock_gateway/data/` directly.

### Technical Design

See [docs/design.md](docs/design.md) for the architecture, module responsibilities, synchronization workflow, SQLite transaction strategy, and cursor-management design.

## 2. Features

- Installable Python package with `dvsync sync`, `dvsync status`, and `dvsync excursions` commands.
- INI-based configuration.
- Client authentication token read from the `DVSYNC_TOKEN` environment variable.
- HTTP timeouts and JSON response validation.
- Retry handling for temporary network and server errors.
- Support for `Retry-After` and exponential backoff with jitter.
- Parallel synchronization across multiple devices.
- Sequential pagination within each device.
- SQLite transactions that save readings and the next cursor together.
- Revision-aware upsert logic:
  - New readings are inserted.
  - A higher revision replaces an older revision.
  - Same or lower revisions are ignored.
- Per-device synchronization status.
- Run-level counters and structured log entries.
- Full-database leaf-heating excursion reports.
- Repeatable synchronization without creating duplicate reading records.

## 3. Requirements and Installation

### Requirements

- Python 3.9 or newer.
- Git.
- Windows, Linux, or macOS.
- No runtime third-party dependencies. The package uses the Python standard library.

### Installation on Windows

Open PowerShell in the repository folder and run:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -e .
Copy-Item config/dvsync.example.ini dvsync.ini
```

The editable installation makes the `dvsync` command available inside the activated virtual environment.

Edit `dvsync.ini` only when you need to change the local gateway URL, timeouts, page limit, worker count, database path, log path, or report path.

Do not store the authentication token in the INI file.

## 4. Start the Local Practice Gateway

The project includes a local mock gateway that simulates eight leaf-shed monitoring devices.

### Terminal 1: Start the gateway

Open a PowerShell terminal in the repository folder.

Set a local practice token and start Day 1:

```powershell
$env:ELAILINK_MOCK_TOKEN = "choose-a-local-practice-token"
py mock_gateway/elailink_mock.py --day 1
```

The mock gateway listens on:

```text
http://127.0.0.1:8765
```

The gateway supports three simulation days:

- Day 1
- Day 2
- Day 3

To simulate the next day, stop the gateway using `Ctrl+C` and restart it with the next day number.

Keep the same SQLite database between days so the service can demonstrate incremental synchronization.

### Terminal 2: Configure the client

Open a second PowerShell terminal in the same repository folder.

Activate the virtual environment and set the same practice token:

```powershell
.\.venv\Scripts\Activate.ps1
$env:DVSYNC_TOKEN = "choose-a-local-practice-token"
```

The token is supplied at runtime through environment variables. It is not stored in the client source code, configuration file, SQLite database, or repository.

### Optional API checks

Check gateway health:

```powershell
curl.exe http://127.0.0.1:8765/__health
```

Check the device endpoint:

```powershell
curl.exe http://127.0.0.1:8765/v1/devices
```

Check the authenticated device endpoint:

```powershell
curl.exe -H "Authorization: Bearer $env:ELAILINK_MOCK_TOKEN" http://127.0.0.1:8765/v1/devices
```

The following command demonstrates an invalid page limit. The API accepts limits from 10 to 100, so a limit of 5 returns HTTP 400:

```powershell
curl.exe -H "Authorization: Bearer $env:ELAILINK_MOCK_TOKEN" "http://127.0.0.1:8765/v1/devices/LS01/readings?limit=5"
```

The health endpoint is practice-only and does not require authentication. The authenticated API endpoints require a valid bearer token.

## 5. Command-Line Usage

### Display help

```powershell
dvsync --help
```

The available commands are:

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

### Synchronize all devices

```powershell
dvsync sync --config dvsync.ini
```

### Synchronize one device

```powershell
dvsync sync --config dvsync.ini --device LS03
```

### Display synchronization status

```powershell
dvsync status --config dvsync.ini
```

### Generate the excursion report

```powershell
dvsync excursions --config dvsync.ini
```

### Preview excursions without writing the CSV

```powershell
dvsync excursions --config dvsync.ini --dry-run
```

Every subcommand accepts `--config PATH`.

The default configuration file is `dvsync.ini` in the current working directory.

## 6. Three-Day Synchronization Results

The service was tested using the three-day mock gateway simulation.

The recorded results demonstrate incremental synchronization, retry handling, duplicate prevention, and revision updates.

The full run information, console summaries, gateway statistics, and database verification output are available in [docs/run-log.md](docs/run-log.md).

### Synchronization Summary

| Run | Exit Code | Pages | Readings Received | New Readings | Corrected Readings | Failed Devices | Gateway Requests |
|---|---:|---:|---:|---:|---:|---|---:|
| Day 1 | 2 | 21 | 1,991 | 1,985 | 0 | LS07 | 31 |
| Day 2 | 2 | 22 | 2,050 | 2,041 | 0 | LS07 | 32 |
| Day 3 | 0 | 31 | 2,911 | 2,880 | 19 | None | 36 |
| Day 3 second sync | 0 | 8 | 3 | 0 | 0 | None | 9 additional |

### Results and Observations

**Day 1**

- 8 devices were processed.
- 21 pages were received.
- 1,991 readings were received.
- 1,985 new readings were stored.
- LS07 was deliberately offline.
- The client exhausted its five attempts for LS07 and continued processing the other devices.
- Exit code: 2.

**Day 2**

- 8 devices were processed.
- 22 pages were received.
- 2,050 readings were received.
- 2,041 new readings were stored.
- LS07 remained offline.
- Temporary HTTP errors were handled using retries.
- Exit code: 2.

**Day 3**

- 8 devices were processed.
- 31 pages were received.
- 2,911 readings were received.
- 2,880 new readings were stored.
- 19 higher-revision readings were applied.
- All devices synchronized successfully.
- Exit code: 0.

**Day 3: Repeat synchronization**

The synchronization command was run again without clearing the database.

- 8 pages were received.
- 3 readings were received from the gateway.
- 0 new readings were inserted.
- 0 readings were corrected.
- No devices failed.
- Exit code: 0.

The three received readings were duplicate deliveries caused by the mock gateway's deliberate LS05 cursor overlap. The database's primary-key and revision rules prevented duplicate records.

### Request Budget

The gateway request counts were:

- Day 1: 31 requests.
- Day 2: 32 requests.
- Day 3: 36 requests.
- Day 3 repeat: 9 additional requests.

The three-day synchronization runs stayed below the 60-request budget per run.

### Why Did Days 1 and 2 Return Exit Code 2?

LS07 is deliberately unavailable in the Day 1 and Day 2 mock gateway simulations.

The client makes five attempts for the unavailable device, records the failure, and continues synchronizing the remaining devices.

On Day 3, LS07 becomes available and synchronization completes successfully with exit code 0.

## 7. Database Verification

The SQLite database was checked using:

```powershell
python tools/check_db.py dvsync.db
```

All schema and data-integrity checks passed.

### Final Database Summary

| Device | Stored Readings | Revision 2 or Higher |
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

### Database Checks

The verification script confirmed:

- The `readings` table exists.
- The `sync_state` table exists.
- The `sync_runs` table exists.
- All required columns are present.
- The primary key is `(device_id, reading_id)`.
- Required reading fields contain no NULL values.
- All revisions are greater than or equal to 1.
- `fan_on` values are valid.
- Power values are `grid`, `dg`, or `none`.
- Timestamps are stored exactly as received.
- Every reading ID belongs to its corresponding device.

### Revision Updates

During Day 3, the service received 19 higher-revision readings for LS06.

The service replaced the older versions with the newer revisions.

The database still contains one record for each device and reading ID. It does not create another row when a corrected revision arrives.

### LS05 Source Data Gap

LS05 contains 858 readings instead of 864.

Database verification identified one 35-minute timestamp gap on 20 November 2026, between:

```text
2026-11-20T09:55:00+05:30
2026-11-20T10:30:00+05:30
```

The supplied LS05 source file contains 858 readings. Reading IDs 409 through 414 are absent from the original mock source data.

These six readings were not lost during synchronization. They are missing from the supplied source fixture itself.

The service preserves the available source readings and does not invent or duplicate missing records.

### Local Database Files

The following files are excluded from Git using `.gitignore`:

- `dvsync.ini`
- `dvsync.db`
- `dvsync.db-wal`
- `dvsync.db-shm`
- Local log files
- `.venv`
- Python cache files
- Environment files

The database is generated locally by the synchronization commands and is not committed to the repository.

## 8. Excursion Reports

The service identifies sustained leaf-heating events using the quality rule specified in `SYNC-REQUIREMENTS.md`, requirement R9.

### Excursion Detection Rule

A device becomes armed when:

- Temperature is less than or equal to 24.0 °C.
- Shed load is at least 50 kg.

The device becomes disarmed when:

- Shed load increases by more than 20 kg, or
- Shed load falls below 50 kg.

An excursion is reported when there are at least three consecutive armed readings strictly above 30.0 °C.

A reading at exactly 30.0 °C breaks the consecutive warm-reading run.

### Day 2 Report

File:

[reports/excursions_day2.csv](reports/excursions_day2.csv)

Day 2 identified three excursions:

- LS02
- LS04
- LS06

### Day 3 Report

File:

[reports/excursions_day3.csv](reports/excursions_day3.csv)

Day 3 identified four excursions:

- LS02
- LS04
- LS07
- LS08

### Why Did the Reports Change?

The excursion report is rebuilt using the complete SQLite database rather than only the latest synchronized page.

The results changed between Day 2 and Day 3 for three reasons:

1. Day 3 delivered 19 corrected LS06 readings. These higher revisions changed the historical temperature sequence, so the earlier LS06 excursion no longer qualified.
2. LS07 was offline during Days 1 and 2. When its historical readings became available on Day 3, they revealed an excursion.
3. LS08's newly available third-day readings added another excursion.

Rebuilding the report from the complete database ensures that late-arriving readings and corrected revisions are included.

## 9. Retry Handling and Crash Safety

### HTTP Retry Handling

Each HTTP request uses the configured timeout and a maximum number of attempts.

The client retries:

- HTTP 429
- HTTP 500
- HTTP 502
- HTTP 503
- HTTP 504
- Network errors
- Request timeouts
- Invalid JSON responses

The client does not retry HTTP 400, 401, or 404 responses.

An HTTP 401 authentication failure stops the complete run with exit code 1.

### Exponential Backoff

The client respects the `Retry-After` response header when it is supplied.

Otherwise, it uses exponential backoff with jitter:

```text
0.5 seconds
1 second
2 seconds
4 seconds
```

The delay increases for subsequent attempts and is capped at 8 seconds. Up to 0.25 seconds of jitter is added.

When `max_attempts=5`, an unavailable device receives one initial request and up to four retries.

For LS07, the mock gateway returns HTTP 502 during the first two days. The client stops retrying after the fifth attempt and continues processing the remaining devices.

### SQLite Transaction Safety

A page's readings and its next cursor are saved together in one SQLite transaction.

This provides the following behavior:

- If the process stops before a page transaction commits, that page is fetched again.
- Previously committed pages remain stored.
- If a page transaction commits successfully, the next run resumes from the saved cursor.
- Repeated page deliveries do not create duplicate reading records.

### Revision Safety

The service accepts an incoming reading only when its revision is strictly higher than the stored revision.

For example:

- Stored revision 1, incoming revision 2: update the record.
- Stored revision 2, incoming revision 1: ignore the older revision.
- Stored revision 2, incoming revision 2: ignore the same revision.

### Memory Usage

The synchronization process handles one API page per device at a time.

It does not load the complete device reading history into memory.

## 10. Automated Tests

The project contains 14 automated `unittest` tests.

The tests cover:

**Database tests**
- New reading insertion.
- Higher-revision replacement.
- Lower-revision rejection.
- Same-revision rejection.
- Atomic cursor and reading persistence.

**Excursion tests**
- Three consecutive warm readings.
- Two warm readings not qualifying as an excursion.
- Exactly 30.0 °C breaking the warm-reading run.
- Fresh leaf addition disarming the device.
- Empty shed disarming the device.
- Highest-revision readings being used in reports.

**HTTP client tests**
- Exponential backoff with jitter.
- `Retry-After` taking precedence.

**Integration test**
- Day 1 synchronization using the local mock gateway.
- Page persistence and continuation after an offline device.

### Run the Tests

Activate the virtual environment and run:

```powershell
python -m unittest discover -s tests -v
```

### Test Result

```text
Ran 14 tests

OK
```

All 14 automated tests passed in the verified test run.

## 11. Future Improvements

Possible improvements for a production-ready version include:

1. Add structured JSON logs and log rotation for long-running deployments.
2. Build an operational dashboard showing synchronization health, device freshness, and excursion trends.
3. Add configurable notifications for new excursions and repeatedly failing devices.
4. Add database backup and restore commands with a documented retention policy.
5. Extend integration tests to simulate process interruption between page commits and verify clean resume behavior.

## 12. Security and Data Notice

This is a training project using a fictional gateway, co-operative, collection centres, sensor readings, and company details.

The mock gateway listens only on:

```text
127.0.0.1
```

The client uses a token supplied through the local environment.

Security precautions:

- Do not commit authentication tokens.
- Do not store tokens in the INI configuration file.
- Do not upload local database files or environment files.
- Keep local secrets out of source code and logs.
- Search the repository for your chosen practice token before pushing changes to GitHub.

The repository's `.gitignore` excludes local configuration, database, environment, virtual-environment, and cache files.

## 13. Internship Presentation Attachments

The repository also includes supporting internship materials:

| File | Description |
|---|---|
| `internship_report.md` | Editable internship report draft |
| `internship_slides.pdf` | Eight-slide presentation in PDF format |
| `internship_slides.pptx` | Editable PowerPoint presentation |
| `viva_answers.md` | Sample viva answers and technical review questions |

Before submitting the internship report:

- Fill in your correct name and roll number.
- Add the actual internship ID and dates.
- Add the final public project links.
- Review the project descriptions and ensure they accurately represent your own work.
- Re-run the setup and test commands on your laptop.
- Practise explaining the synchronization workflow, retry handling, SQLite transactions, revision updates, and excursion detection.

These supporting documents are drafts and should be reviewed before formal submission.

---

## Project Status

**Task 4: Incremental Sync Service**

- Python package: Implemented
- CLI commands: Implemented
- HTTP retry handling: Implemented
- Multi-device synchronization: Implemented
- SQLite storage: Implemented
- Cursor persistence: Implemented
- Revision-aware updates: Implemented
- Excursion detection: Implemented
- Automated tests: 14 passed
- Three-day mock synchronization: Verified
- Database integrity checks: Passed
- GitHub repository: `https://github.com/Pavankalyan-13/dvsync`