from __future__ import annotations

import logging
from collections.abc import Mapping
from pathlib import Path


SENSITIVE_NAMES = {"api_key", "password", "authorization", "token", "secret"}


def _is_sensitive(name: object) -> bool:
    normalized = str(name).lower().replace("-", "_")
    return any(part in normalized for part in SENSITIVE_NAMES)


def redact_sensitive(value: object) -> object:
    if isinstance(value, Mapping):
        return {
            key: "***REDACTED***" if _is_sensitive(key) else redact_sensitive(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [redact_sensitive(item) for item in value]
    if isinstance(value, tuple):
        return tuple(redact_sensitive(item) for item in value)
    return value


class SensitiveDataFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.args, Mapping):
            record.args = redact_sensitive(record.args)
        elif isinstance(record.args, tuple):
            record.args = tuple(redact_sensitive(value) for value in record.args)
        return True


def configure_logging(log_dir: str | Path) -> Path:
    target = Path(log_dir)
    target.mkdir(parents=True, exist_ok=True)
    log_path = target / "app.log"
    handler = logging.FileHandler(log_path, encoding="utf-8")
    handler.addFilter(SensitiveDataFilter())
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(handler)
    return log_path
