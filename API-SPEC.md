# ElaiLink gateway API, version 1 (fictional)

Every Devamalai leaf collection centre has a leaf shed where the day's green leaf waits, spread on racks under fans, until the factory lorry collects it at 05:00 the next morning. A small ElaiLink gateway box (a fictional product) reads the shed's sensors every 5 minutes and keeps the readings. The factory office pulls them over the internet. Hill links are slow and often drop.

The kit's `mock_gateway/elailink_mock.py` behaves like the real gateway service. It runs only on your own computer, at `http://127.0.0.1:8765`.

## Authentication

Every `/v1/...` request needs this header:

```
Authorization: Bearer <token>
```

The mock server reads its practice token from `ELAILINK_MOCK_TOKEN`. Your client reads the same value from `DVSYNC_TOKEN`. Keep both values in your local shell environment only; do not put them in client code, configuration files or logs.

A missing or wrong token gets `401 Unauthorized`.

## `GET /v1/devices`

Lists the leaf-shed monitors.

```json
{
  "devices": [
    {"device_id": "LS01", "centre_id": "C01", "centre_name": "Vellaikundu", "capacity_kg": 2000}
  ]
}
```

## `GET /v1/devices/{device_id}/readings`

Returns readings in the order the gateway **published** them. That is usually, but not always, time order.

Query parameters:

| Name | Required | Meaning |
| --- | --- | --- |
| `limit` | no | Page size, 10 to 100. Default 50. Anything else gets `400`. |
| `cursor` | no | The `next_cursor` value from your previous response. Leave it out to start from the very beginning. |

Response:

```json
{
  "device_id": "LS01",
  "readings": [
    {
      "reading_id": "LS01-000001",
      "revision": 1,
      "device_id": "LS01",
      "centre_id": "C01",
      "ts": "2026-11-19T00:00:00+05:30",
      "temp_c": 22.2,
      "load_kg": 1300,
      "fan_on": true,
      "power": "grid"
    }
  ],
  "next_cursor": "djE6TFMwMTo1MA",
  "has_more": true
}
```

| Field | Meaning |
| --- | --- |
| `reading_id` | Stable ID of one 5-minute reading. |
| `revision` | Starts at 1. If the gateway corrects a reading later (for example after a sensor is recalibrated), it sends the same `reading_id` again with a higher revision. **The highest revision is the truth**, whatever order the copies arrive in. |
| `ts` | Time of the reading, ISO 8601, Indian Standard Time. |
| `temp_c` | Temperature inside the leaf heap in °C, 1 decimal. |
| `load_kg` | Green leaf in the shed, kilograms. |
| `fan_on` | Whether the shed fans were running. |
| `power` | `grid`, `dg` (diesel generator) or `none` (power cut). |
| `next_cursor` | Opaque text. Do not decode or build it yourself. Store it and send it back next time. |
| `has_more` | `true` if you should ask for the next page now. |

### How readings are delivered

The gateway promises **at-least-once** delivery:

- You may receive the same reading more than once, on the same day or on a later day.
- Readings buffered during an outage can arrive a day late, with old timestamps.
- A corrected reading (higher `revision`) can arrive days after the original, and an old revision can be re-sent after it.

### Errors

| Status | Meaning | What a good client does |
| --- | --- | --- |
| `400` | Bad `limit` or `cursor` | Fix the request. Do not retry. |
| `401` | Bad token | Stop. Report it. |
| `404` | Unknown device or path | Do not retry. |
| `429` | Too many requests | Wait for the seconds in the `Retry-After` header, then retry. |
| `502` | The gateway cannot reach that centre | Retry with backoff, then give up on that device for this run. |
| `503` | Gateway busy | Wait for `Retry-After`, then retry. |
| Timeout, dropped connection, half a JSON body | Hill network | Retry with backoff. |

## Practice-only endpoints (no token)

| Path | Meaning |
| --- | --- |
| `GET /__health` | `{"ok": true, "day": 1}`. Use it to wait until the server is up. |
| `GET /__stats` | Request counts per device, status codes and `readings_served` since the server started. Reviewers use this as evidence of how polite and efficient your client is. |

## Running the mock server

```
python mock_gateway/elailink_mock.py --day 1
```

`--day` sets how much data exists:

| Day | Meaning |
| --- | --- |
| 1 | It is the morning of 20 Nov. Readings up to the end of 19 Nov exist. |
| 2 | Morning of 21 Nov. Readings up to the end of 20 Nov exist. |
| 3 | Morning of 22 Nov. Readings up to the end of 21 Nov exist. |

To move to the next day, stop the server (Ctrl+C) and start it again with the next `--day`. Keep your own database between days, exactly as the factory office would. Each restart resets `/__stats` and the simulated faults. Other options: `--port 8765` (use `--port 0` to let the system pick a free port; the first line the server prints shows the URL), `--quiet`.
