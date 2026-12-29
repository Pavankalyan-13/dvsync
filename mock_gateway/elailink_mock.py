#!/usr/bin/env python3
"""Mock ElaiLink gateway (fictional) for Torodo Python Development Task 4.

Serves the readings of 8 leaf-shed monitors over HTTP on 127.0.0.1 only.
It behaves like a real hill-country gateway: some devices are slow, flaky,
rate-limited or offline. See API-SPEC.md. Standard library only.

    python mock_gateway/elailink_mock.py --day 1            # morning of 20 Nov: data up to end of 19 Nov
    python mock_gateway/elailink_mock.py --day 2 --port 8765

Treat this server as a black box. Your sync client must only talk to it over HTTP.
Stop it with Ctrl+C. Every restart resets the fault counters and /__stats.
"""
from __future__ import annotations

import argparse
import base64
import csv
import json
import os
import sys
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
TOKEN = os.environ.get("ELAILINK_MOCK_TOKEN", "")  # supplied only by the local shell environment
DEFAULT_LIMIT, MIN_LIMIT, MAX_LIMIT = 50, 10, 100


class State:
    def __init__(self, day: int):
        self.day = day
        self.lock = threading.Lock()
        self.devices = json.loads((HERE / "devices.json").read_text(encoding="utf-8"))["devices"]
        self.ids = [d["device_id"] for d in self.devices]
        self.centre = {d["device_id"]: d["centre_id"] for d in self.devices}
        self.feed = {}
        for dev in self.ids:
            rows = []
            with open(HERE / "data" / f"{dev}.csv", newline="", encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    if int(r["visible_day"]) <= day:
                        rows.append((int(r["seq"]), {
                            "reading_id": r["reading_id"],
                            "revision": int(r["revision"]),
                            "device_id": dev,
                            "centre_id": self.centre[dev],
                            "ts": r["ts"],
                            "temp_c": float(r["temp_c"]),
                            "load_kg": int(r["load_kg"]),
                            "fan_on": r["fan_on"] == "1",
                            "power": r["power"],
                        }))
            self.feed[dev] = rows
        self.stats = {"day": day, "started_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "requests_total": 0,
                      "devices_list_requests": 0,
                      "by_device": {d: {"requests": 0, "status": {}, "readings_served": 0} for d in self.ids}}
        self.counter = {d: 0 for d in self.ids}
        self.ls03_window = deque()


STATE: State | None = None


def encode_cursor(dev: str, seq: int) -> str:
    return base64.urlsafe_b64encode(f"v1:{dev}:{seq}".encode()).decode().rstrip("=")


def decode_cursor(dev: str, cursor: str) -> int:
    try:
        raw = base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4)).decode()
        version, cdev, seq = raw.split(":")
        if version != "v1" or cdev != dev:
            raise ValueError
        return int(seq)
    except Exception as exc:  # noqa: BLE001
        raise ValueError("bad cursor") from exc


class Handler(BaseHTTPRequestHandler):
    server_version = "ElaiLinkMock/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):  # noqa: D401
        if not getattr(self.server, "quiet", False):
            sys.stderr.write("%s  %s\n" % (time.strftime("%H:%M:%S"), fmt % args))

    # ------------------------------------------------------------------ helpers
    def send_json(self, status: int, payload, extra_headers=None, body_override: bytes | None = None):
        body = json.dumps(payload).encode() if body_override is None else body_override
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            for k, v in (extra_headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def record(self, dev: str | None, status: int, served: int = 0):
        with STATE.lock:
            STATE.stats["requests_total"] += 1
            if dev:
                s = STATE.stats["by_device"][dev]
                s["requests"] += 1
                s["status"][str(status)] = s["status"].get(str(status), 0) + 1
                s["readings_served"] += served

    def authorised(self) -> bool:
        return self.headers.get("Authorization", "") == f"Bearer {TOKEN}"

    # ------------------------------------------------------------------ routes
    def do_GET(self):  # noqa: N802
        url = urlparse(self.path)
        parts = [p for p in url.path.split("/") if p]
        if url.path == "/__health":
            return self.send_json(200, {"ok": True, "day": STATE.day})
        if url.path == "/__stats":
            with STATE.lock:
                return self.send_json(200, STATE.stats)
        if parts[:2] != ["v1", "devices"]:
            self.record(None, 404)
            return self.send_json(404, {"error": "not_found"})
        if not self.authorised():
            self.record(None, 401)
            return self.send_json(401, {"error": "unauthorised"}, {"WWW-Authenticate": "Bearer"})
        if len(parts) == 2:
            with STATE.lock:
                STATE.stats["requests_total"] += 1
                STATE.stats["devices_list_requests"] += 1
            return self.send_json(200, {"devices": STATE.devices})
        if len(parts) != 4 or parts[3] != "readings" or parts[2] not in STATE.feed:
            self.record(None, 404)
            return self.send_json(404, {"error": "unknown_device"})
        return self.readings(parts[2], parse_qs(url.query))

    def readings(self, dev: str, query):
        with STATE.lock:
            STATE.counter[dev] += 1
            n = STATE.counter[dev]
        # ---- query validation
        try:
            limit = int(query.get("limit", [DEFAULT_LIMIT])[0])
        except ValueError:
            limit = -1
        if not MIN_LIMIT <= limit <= MAX_LIMIT:
            self.record(dev, 400)
            return self.send_json(400, {"error": "bad_limit", "detail": f"limit must be {MIN_LIMIT}-{MAX_LIMIT}"})
        cursor = query.get("cursor", [None])[0]
        try:
            after = decode_cursor(dev, cursor) if cursor else 0
        except ValueError:
            self.record(dev, 400)
            return self.send_json(400, {"error": "bad_cursor"})

        # ---- injected faults (deterministic per server process)
        if dev == "LS07" and STATE.day < 3:
            self.record(dev, 502)
            return self.send_json(502, {"error": "gateway_unreachable", "detail": "centre link is down"})
        if dev == "LS02" and n % 3 == 0:
            self.record(dev, 503)
            return self.send_json(503, {"error": "busy"}, {"Retry-After": "2"})
        if dev == "LS03":
            now = time.monotonic()
            with STATE.lock:
                while STATE.ls03_window and now - STATE.ls03_window[0] > 1.0:
                    STATE.ls03_window.popleft()
                limited = len(STATE.ls03_window) >= 2
                if not limited:
                    STATE.ls03_window.append(now)
            if limited:
                self.record(dev, 429)
                return self.send_json(429, {"error": "rate_limited", "detail": "max 2 requests per second"},
                                      {"Retry-After": "1"})

        rows = [(seq, r) for seq, r in STATE.feed[dev] if seq > after][:limit]
        has_more = bool(rows) and any(seq > rows[-1][0] for seq, _ in STATE.feed[dev])
        if rows:
            last = rows[-1][0]
            next_seq = max(after, last - 3) if dev == "LS05" and len(rows) > 3 else last
        else:
            next_seq = after
        payload = {"device_id": dev, "readings": [r for _, r in rows], "next_cursor": encode_cursor(dev, next_seq),
                   "has_more": has_more}

        if dev == "LS04" and n == 2:
            self.record(dev, 200)              # injected fault: readings not counted as served
            time.sleep(8)                      # slow link: longer than a sensible client timeout
            return self.send_json(200, payload)
        if dev == "LS08" and n == 2:
            body = json.dumps(payload).encode()
            self.record(dev, 200)              # injected fault: body cut in half
            return self.send_json(200, None, body_override=body[: len(body) // 2])
        self.record(dev, 200, len(rows))
        return self.send_json(200, payload)


def main(argv=None) -> int:
    global STATE
    p = argparse.ArgumentParser(description="Mock ElaiLink gateway (local practice server).")
    p.add_argument("--day", type=int, choices=(1, 2, 3), required=True,
                   help="1 = data up to end of 19 Nov, 2 = up to 20 Nov, 3 = up to 21 Nov")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--quiet", action="store_true", help="do not print one line per request")
    args = p.parse_args(argv)
    STATE = State(args.day)
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    httpd.daemon_threads = True
    httpd.quiet = args.quiet
    print(f"ElaiLink mock gateway (fictional) - day {args.day} - http://127.0.0.1:{httpd.server_address[1]}",
          flush=True)
    print("Press Ctrl+C to stop.", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
