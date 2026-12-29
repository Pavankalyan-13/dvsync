from __future__ import annotations

import concurrent.futures
import logging
import os
import sqlite3
import threading
import uuid
from dataclasses import dataclass
from typing import Any

from .db import (connect, ensure_devices, finish_run, get_cursor, initialize,
                 mark_device_error, mark_device_success, save_page, start_run)
from .http_client import HTTPClient, NonRetryableHTTPError, RequestFailed, UnauthorizedError


@dataclass
class DeviceResult:
    device_id: str
    pages: int = 0
    received: int = 0
    new: int = 0
    updated: int = 0
    error: str | None = None


class RunLogger:
    def __init__(self, logger: logging.Logger, run_id: str):
        self.logger = logger
        self.run_id = run_id

    def _log(self, level: int, message: str, *args: Any) -> None:
        self.logger.log(level, message, *args, extra={"run_id": self.run_id, "device_id": "-"})

    def info(self, message: str, *args: Any) -> None:
        self._log(logging.INFO, message, *args)

    def warning(self, message: str, *args: Any) -> None:
        self._log(logging.WARNING, message, *args)

    def error(self, message: str, *args: Any) -> None:
        self._log(logging.ERROR, message, *args)


class DeviceLogger:
    def __init__(self, logger: RunLogger, device_id: str):
        self.logger = logger
        self.device_id = device_id

    def warning(self, message: str, *args: Any) -> None:
        self.logger.logger.warning(message, *args,
            extra={"run_id": self.logger.run_id, "device_id": self.device_id})

    def info(self, message: str, *args: Any) -> None:
        self.logger.logger.info(message, *args,
            extra={"run_id": self.logger.run_id, "device_id": self.device_id})


def make_logger(log_path: str) -> logging.Logger:
    logger = logging.getLogger("dvsync")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    Path = __import__("pathlib").Path
    path = Path(log_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    formatter = logging.Formatter("%(asctime)s %(levelname)s run_id=%(run_id)s device_id=%(device_id)s %(message)s")

    class Defaults(logging.Filter):
        def filter(self, record: logging.LogRecord) -> bool:
            if not hasattr(record, "run_id"):
                record.run_id = "-"
            if not hasattr(record, "device_id"):
                record.device_id = "-"
            return True

    file_handler = logging.FileHandler(path, encoding="utf-8")
    file_handler.setFormatter(formatter)
    file_handler.addFilter(Defaults())
    logger.addHandler(file_handler)
    return logger


def _sync_one_device(device: dict[str, Any], client: HTTPClient, db_path: str,
                     page_limit: int, run_logger: RunLogger, fatal_event: threading.Event) -> DeviceResult:
    device_id = device["device_id"]
    device_logger = DeviceLogger(run_logger, device_id)
    device_client = HTTPClient(client.base_url, client.token, client.timeout,
                               client.max_attempts, device_logger, client.sleep)
    result = DeviceResult(device_id)
    con = connect(db_path)
    try:
        cursor = get_cursor(con, device_id)
        while True:
            if fatal_event.is_set():
                result.error = "sync stopped after a gateway authorization failure"
                mark_device_error(con, device_id, result.error)
                con.commit()
                return result
            params = {"limit": str(page_limit)}
            if cursor:
                params["cursor"] = cursor
            payload = device_client.get_json(f"/v1/devices/{device_id}/readings", params, device_id)
            readings = payload.get("readings")
            if not isinstance(readings, list) or not isinstance(payload.get("has_more"), bool):
                raise ValueError("gateway response is missing readings or has_more")
            next_cursor = payload.get("next_cursor")
            if not isinstance(next_cursor, str):
                raise ValueError("gateway response is missing next_cursor")
            received, new, updated = save_page(con, device_id, readings, next_cursor)
            result.pages += 1
            result.received += received
            result.new += new
            result.updated += updated
            device_logger.info("saved page=%d received=%d new=%d updated=%d has_more=%s",
                               result.pages, received, new, updated, payload["has_more"])
            cursor = next_cursor
            if not payload["has_more"]:
                break
        mark_device_success(con, device_id)
        con.commit()
    except UnauthorizedError:
        mark_device_error(con, device_id, "gateway returned HTTP 401; run stopped")
        con.commit()
        con.close()
        raise
    except (RequestFailed, NonRetryableHTTPError, ValueError, sqlite3.Error) as exc:
        result.error = str(exc)
        mark_device_error(con, device_id, result.error)
        con.commit()
        device_logger.warning("device sync failed: %s", result.error)
    finally:
        try:
            con.close()
        except Exception:
            pass
    return result


def perform_sync(settings, token: str, device_filter: str | None = None) -> tuple[int, str]:
    run_id = str(uuid.uuid4())
    try:
        initialize(settings.db_path)
        start_run(settings.db_path, run_id)
        logger = make_logger(settings.log_path)
    except (OSError, sqlite3.Error) as exc:
        print(f"Error: database or log path is not writable: {exc}")
        return 1, run_id
    run_logger = RunLogger(logger, run_id)
    client = HTTPClient(settings.base_url, token, settings.timeout_seconds,
                        settings.max_attempts, run_logger)
    try:
        payload = client.get_json("/v1/devices")
        devices = payload.get("devices")
        if not isinstance(devices, list):
            raise ValueError("gateway device list response is invalid")
        if device_filter:
            devices = [d for d in devices if d.get("device_id") == device_filter]
            if not devices:
                raise ValueError(f"unknown device: {device_filter}")
        ensure_devices(settings.db_path, devices)
    except UnauthorizedError as exc:
        finish_run(settings.db_path, run_id, 1, 0, 0, 0, 0, [])
        print(f"Error: {exc}")
        return 1, run_id
    except (RequestFailed, NonRetryableHTTPError, ValueError, OSError, sqlite3.Error) as exc:
        finish_run(settings.db_path, run_id, 1, 0, 0, 0, 0, [])
        print(f"Error: {exc}")
        return 1, run_id

    totals = {"pages": 0, "received": 0, "new": 0, "updated": 0}
    results: list[DeviceResult] = []
    fatal = threading.Event()

    def run_device(device: dict[str, Any]) -> DeviceResult:
        if fatal.is_set():
            return DeviceResult(device["device_id"], error="sync stopped after gateway authorization failure")
        try:
            return _sync_one_device(device, client, settings.db_path, settings.page_limit, run_logger, fatal)
        except UnauthorizedError:
            fatal.set()
            raise

    unauthorized = False
    with concurrent.futures.ThreadPoolExecutor(max_workers=settings.workers) as pool:
        futures = {pool.submit(run_device, d): d for d in devices}
        for future in concurrent.futures.as_completed(futures):
            try:
                results.append(future.result())
            except UnauthorizedError:
                unauthorized = True
            except Exception as exc:  # isolate unexpected device-specific failures
                dev = futures[future]["device_id"]
                results.append(DeviceResult(dev, error=f"unexpected error: {type(exc).__name__}: {exc}"))

    for result in results:
        totals["pages"] += result.pages
        totals["received"] += result.received
        totals["new"] += result.new
        totals["updated"] += result.updated
    failed = sorted(r.device_id for r in results if r.error)
    exit_code = 1 if unauthorized else (2 if failed else 0)
    finish_run(settings.db_path, run_id, exit_code, totals["pages"], totals["received"],
               totals["new"], totals["updated"], failed)
    print(f"Sync run {run_id}")
    print(f"Devices: {len(devices)} | pages: {totals['pages']} | received: {totals['received']} | new: {totals['new']} | corrected: {totals['updated']}")
    print(f"Failed devices: {', '.join(failed) if failed else 'none'}")
    print(f"Exit code: {exit_code}")
    return exit_code, run_id
