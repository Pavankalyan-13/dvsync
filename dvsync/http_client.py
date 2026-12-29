from __future__ import annotations

import json
import random
import socket
import time
from dataclasses import dataclass
from http.client import IncompleteRead
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

RETRYABLE_STATUSES = {429, 500, 502, 503, 504}


class UnauthorizedError(Exception):
    pass


class NonRetryableHTTPError(Exception):
    pass


class RequestFailed(Exception):
    pass


def retry_delay(attempt: int, retry_after: str | None = None,
                random_value: float | None = None) -> float:
    """Return delay before retry; attempt is the failed 1-based attempt."""
    if retry_after is not None:
        try:
            return max(0.0, float(retry_after.strip()))
        except (ValueError, AttributeError):
            pass
    base = min(0.5 * (2 ** max(0, attempt - 1)), 8.0)
    jitter = random.uniform(0.0, 0.25) if random_value is None else max(0.0, min(random_value, 0.25))
    return min(8.0, base + jitter)


@dataclass
class HTTPClient:
    base_url: str
    token: str
    timeout: float
    max_attempts: int
    logger: object
    sleep: Callable[[float], None] = time.sleep

    def get_json(self, path: str, params: dict[str, str] | None = None,
                 device_id: str | None = None) -> dict:
        url = self.base_url.rstrip("/") + path
        if params:
            url += "?" + urlencode(params)
        last_reason = "unknown error"
        for attempt in range(1, self.max_attempts + 1):
            req = Request(url, headers={"Authorization": f"Bearer {self.token}",
                                        "Accept": "application/json", "User-Agent": "dvsync/1.0"})
            retry_after = None
            try:
                with urlopen(req, timeout=self.timeout) as response:
                    body = response.read()
                try:
                    value = json.loads(body.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                    raise ValueError(f"response body is not valid JSON: {exc}") from exc
                if not isinstance(value, dict):
                    raise ValueError("response JSON must be an object")
                return value
            except HTTPError as exc:
                status = int(exc.code)
                retry_after = exc.headers.get("Retry-After") if exc.headers else None
                if status == 401:
                    raise UnauthorizedError("gateway returned HTTP 401; check DVSYNC_TOKEN") from exc
                if status not in RETRYABLE_STATUSES:
                    raise NonRetryableHTTPError(f"gateway returned HTTP {status}") from exc
                last_reason = f"HTTP {status}"
            except (URLError, TimeoutError, socket.timeout, ConnectionError, IncompleteRead, OSError) as exc:
                last_reason = f"network error: {type(exc).__name__}"
            except ValueError as exc:
                last_reason = str(exc)

            if attempt >= self.max_attempts:
                raise RequestFailed(f"request failed after {self.max_attempts} attempts: {last_reason}")
            delay = retry_delay(attempt, retry_after)
            self.logger.warning("retry device=%s attempt=%d/%d reason=%s wait=%.2fs",
                                device_id or "-", attempt + 1, self.max_attempts, last_reason, delay)
            self.sleep(delay)
        raise RequestFailed(f"request failed: {last_reason}")
