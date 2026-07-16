from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import socket
import time


class StatusState(str, Enum):
    UNKNOWN = "unknown"; READY = "ready"; WARNING = "warning"; ERROR = "error"; BUSY = "busy"


@dataclass(frozen=True)
class HealthResult:
    state: StatusState
    detail: str
    checked_at: datetime = field(default_factory=datetime.now)
    error_code: str = ""


def wait_until_healthy(probe, timeout_s=10.0, interval_s=.2):
    deadline = time.monotonic() + timeout_s; last = HealthResult(StatusState.UNKNOWN, "尚未检查")
    while time.monotonic() < deadline:
        last = probe()
        if last.state is StatusState.READY: return last
        time.sleep(interval_s)
    return HealthResult(StatusState.ERROR, last.detail or "服务启动超时", datetime.now(), "HEALTH_TIMEOUT")


def probe_tcp(host="127.0.0.1", port=5070, timeout=.5):
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return HealthResult(StatusState.READY, f"{host}:{port}", datetime.now())
    except OSError as exc:
        return HealthResult(StatusState.BUSY, str(exc), datetime.now(), "PORT_NOT_READY")
