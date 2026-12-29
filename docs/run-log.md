# Three-day sync run log

The mock gateway and sync client were run locally on 127.0.0.1. The practice token was passed only through the shell environment.

ElaiLink mock gateway (fictional) - day 1 - http://127.0.0.1:8765

$ python -m dvsync sync --config dvsync.ini
Sync run 74cedcf1-0c40-403e-a803-d495d2038328
Devices: 8 | pages: 21 | received: 1991 | new: 1985 | corrected: 0
Failed devices: LS07
Exit code: 2
Exit code: 2

Day 1 observed exit code: 2

Stats:
Mock gateway day 1, started 2026-12-29T16:54:00
device    requests  readings served  status codes
LS01             3              288  200x3
LS02             4              288  200x3, 503x1
LS03             4              288  200x3, 429x1
LS04             4              257  200x4
LS05             3              294  200x3
LS06             3              288  200x3
LS07             5                0  502x5
LS08             4              288  200x4
total           31             1991  (includes 1 device-list request(s))

ElaiLink mock gateway (fictional) - day 2 - http://127.0.0.1:8765

$ python -m dvsync sync --config dvsync.ini
Sync run a176bce0-7c9d-4e54-a6d6-7bb101cf1e4d
Devices: 8 | pages: 22 | received: 2050 | new: 2041 | corrected: 0
Failed devices: LS07
Exit code: 2
Exit code: 2

Day 2 observed exit code: 2

Stats:
Mock gateway day 2, started 2026-12-29T16:54:10
device    requests  readings served  status codes
LS01             3              288  200x3
LS02             4              288  200x3, 503x1
LS03             4              288  200x3, 429x1
LS04             5              319  200x5
LS05             3              291  200x3
LS06             3              288  200x3
LS07             5                0  502x5
LS08             4              288  200x4
total           32             2050  (includes 1 device-list request(s))

$ python -m dvsync excursions --config dvsync.ini
Wrote 3 excursions to reports/excursions.csv
DEVICE   CENTRE   START                      END                        READINGS    PEAK
LS02     C02      2026-11-20T02:00:00+05:30  2026-11-20T03:00:00+05:30        13    34.0
LS04     C04      2026-11-19T13:50:00+05:30  2026-11-19T14:50:00+05:30        13    34.1
LS06     C06      2026-11-20T02:30:00+05:30  2026-11-20T04:00:00+05:30        19    30.6
Excursions: 3
Exit code: 0

ElaiLink mock gateway (fictional) - day 3 - http://127.0.0.1:8765

$ python -m dvsync sync --config dvsync.ini
Sync run b3e31768-5b34-4f0d-8a16-0270a634870c
Devices: 8 | pages: 31 | received: 2911 | new: 2880 | corrected: 19
Failed devices: none
Exit code: 0
Exit code: 0

Day 3 observed exit code: 0

Stats:
Mock gateway day 3, started 2026-12-29T16:54:21
device    requests  readings served  status codes
LS01             3              288  200x3
LS02             4              288  200x3, 503x1
LS03             4              288  200x3, 429x1
LS04             4              288  200x4
LS05             3              297  200x3
LS06             4              310  200x4
LS07             9              864  200x9
LS08             4              288  200x4
total           36             2911  (includes 1 device-list request(s))

ElaiLink mock gateway (fictional) - day 3 - http://127.0.0.1:8765

$ python -m dvsync sync --config dvsync.ini
Sync run bcdb80b6-f59b-4179-b1d3-19f438356926
Devices: 8 | pages: 8 | received: 3 | new: 0 | corrected: 0
Failed devices: none
Exit code: 0
Exit code: 0

Day 3 second sync exit code: 0

Stats:
Mock gateway day 3, started 2026-12-29T16:54:28
device    requests  readings served  status codes
LS01             1                0  200x1
LS02             1                0  200x1
LS03             1                0  200x1
LS04             1                0  200x1
LS05             1                3  200x1
LS06             1                0  200x1
LS07             1                0  200x1
LS08             1                0  200x1
total            9                3  (includes 1 device-list request(s))

$ python -m dvsync excursions --config dvsync.ini
Wrote 4 excursions to reports/excursions.csv
DEVICE   CENTRE   START                      END                        READINGS    PEAK
LS02     C02      2026-11-20T02:00:00+05:30  2026-11-20T03:00:00+05:30        13    34.0
LS04     C04      2026-11-19T13:50:00+05:30  2026-11-19T14:50:00+05:30        13    34.1
LS07     C07      2026-11-20T14:50:00+05:30  2026-11-20T16:05:00+05:30        16    35.0
LS08     C08      2026-11-21T13:10:00+05:30  2026-11-21T14:10:00+05:30        13    34.2
Excursions: 4
Exit code: 0

$ python tools/check_db.py dvsync.db
PASS  table readings exists
PASS  readings has all required columns
PASS  table sync_state exists
PASS  sync_state has all required columns
PASS  table sync_runs exists
PASS  sync_runs has all required columns
PASS  readings primary key is (device_id, reading_id)
PASS  no NULLs in required reading columns
PASS  revisions are >= 1
PASS  fan_on is 0 or 1
PASS  power is grid, dg or none
PASS  every ts is stored exactly as received (YYYY-MM-DDTHH:MM:SS+05:30)
PASS  every reading_id belongs to its device

device    readings  rev 2+  first ts                  last ts                   gaps > 5 min
LS01           864       0  2026-11-19T00:00:00+05:30 2026-11-21T23:55:00+05:30            0
LS02           864       0  2026-11-19T00:00:00+05:30 2026-11-21T23:55:00+05:30            0
LS03           864       0  2026-11-19T00:00:00+05:30 2026-11-21T23:55:00+05:30            0
LS04           864       0  2026-11-19T00:00:00+05:30 2026-11-21T23:55:00+05:30            0
LS05           858       0  2026-11-19T00:00:00+05:30 2026-11-21T23:55:00+05:30            1
LS06           864      19  2026-11-19T00:00:00+05:30 2026-11-21T23:55:00+05:30            0
LS07           864       0  2026-11-19T00:00:00+05:30 2026-11-21T23:55:00+05:30            0
LS08           864       0  2026-11-19T00:00:00+05:30 2026-11-21T23:55:00+05:30            0
total         6906

Last sync runs:
   ('bcdb80b6-f59b-4179-b1d3-19f438356926', '2026-12-29T16:54:29Z', 0, 8, 3, 0, 0, '')
   ('b3e31768-5b34-4f0d-8a16-0270a634870c', '2026-12-29T16:54:22Z', 0, 31, 2911, 2880, 19, '')
   ('a176bce0-7c9d-4e54-a6d6-7bb101cf1e4d', '2026-12-29T16:54:11Z', 2, 22, 2050, 2041, 0, 'LS07')
   ('74cedcf1-0c40-403e-a803-d495d2038328', '2026-12-29T16:54:01Z', 2, 21, 1991, 1985, 0, 'LS07')

All structure checks passed.
Exit code: 0

Final database check:

```text
PASS  table readings exists
PASS  readings has all required columns
PASS  table sync_state exists
PASS  sync_state has all required columns
PASS  table sync_runs exists
PASS  sync_runs has all required columns
PASS  readings primary key is (device_id, reading_id)
PASS  no NULLs in required reading columns
PASS  revisions are >= 1
PASS  fan_on is 0 or 1
PASS  power is grid, dg or none
PASS  every ts is stored exactly as received (YYYY-MM-DDTHH:MM:SS+05:30)
PASS  every reading_id belongs to its device

device    readings  rev 2+  first ts                  last ts                   gaps > 5 min
LS01           864       0  2026-11-19T00:00:00+05:30 2026-11-21T23:55:00+05:30            0
LS02           864       0  2026-11-19T00:00:00+05:30 2026-11-21T23:55:00+05:30            0
LS03           864       0  2026-11-19T00:00:00+05:30 2026-11-21T23:55:00+05:30            0
LS04           864       0  2026-11-19T00:00:00+05:30 2026-11-21T23:55:00+05:30            0
LS05           858       0  2026-11-19T00:00:00+05:30 2026-11-21T23:55:00+05:30            1
LS06           864      19  2026-11-19T00:00:00+05:30 2026-11-21T23:55:00+05:30            0
LS07           864       0  2026-11-19T00:00:00+05:30 2026-11-21T23:55:00+05:30            0
LS08           864       0  2026-11-19T00:00:00+05:30 2026-11-21T23:55:00+05:30            0
total         6906

Last sync runs:
   ('bcdb80b6-f59b-4179-b1d3-19f438356926', '2026-12-29T16:54:29Z', 0, 8, 3, 0, 0, '')
   ('b3e31768-5b34-4f0d-8a16-0270a634870c', '2026-12-29T16:54:22Z', 0, 31, 2911, 2880, 19, '')
   ('a176bce0-7c9d-4e54-a6d6-7bb101cf1e4d', '2026-12-29T16:54:11Z', 2, 22, 2050, 2041, 0, 'LS07')
   ('74cedcf1-0c40-403e-a803-d495d2038328', '2026-12-29T16:54:01Z', 2, 21, 1991, 1985, 0, 'LS07')

All structure checks passed.
```
