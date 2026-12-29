from __future__ import annotations

import configparser
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    base_url: str
    timeout_seconds: float
    page_limit: int
    max_attempts: int
    workers: int
    db_path: str
    log_path: str
    excursions_csv: str


def load_config(path: str | Path) -> Settings:
    parser = configparser.ConfigParser()
    config_path = Path(path)
    if not config_path.is_file():
        raise ValueError(f"configuration file not found: {config_path}")
    try:
        with config_path.open("r", encoding="utf-8") as handle:
            parser.read_file(handle)
        base_url = parser.get("gateway", "base_url").rstrip("/")
        timeout = parser.getfloat("gateway", "timeout_seconds")
        page_limit = parser.getint("gateway", "page_limit")
        attempts = parser.getint("gateway", "max_attempts")
        workers = parser.getint("sync", "workers")
        db_path = parser.get("sync", "db_path")
        log_path = parser.get("sync", "log_path")
        excursions_csv = parser.get("report", "excursions_csv")
    except (configparser.Error, ValueError) as exc:
        raise ValueError(f"invalid configuration: {exc}") from exc

    if not base_url.startswith("http://127.0.0.1:"):
        raise ValueError("base_url must point to the local mock gateway at 127.0.0.1")
    if timeout <= 0:
        raise ValueError("timeout_seconds must be greater than zero")
    if not 10 <= page_limit <= 100:
        raise ValueError("page_limit must be between 10 and 100")
    if attempts < 1 or attempts > 10:
        raise ValueError("max_attempts must be between 1 and 10")
    if workers < 1 or workers > 8:
        raise ValueError("workers must be between 1 and 8")
    return Settings(base_url, timeout, page_limit, attempts, workers, db_path, log_path, excursions_csv)
