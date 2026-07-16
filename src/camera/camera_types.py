from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import numpy as np


class CameraTransport(str, Enum):
    MOCK = "mock"
    GIGE = "gige"


class CameraState(str, Enum):
    CLOSED = "closed"
    OPEN = "open"
    GRABBING = "grabbing"
    PAUSED = "paused"
    ERROR = "error"


@dataclass(frozen=True)
class CameraDevice:
    id: str
    display_name: str
    transport: CameraTransport
    ip_address: str = ""
    serial_number: str = ""


@dataclass(frozen=True)
class CameraSettings:
    exposure_us: float | None = None
    gain_db: float | None = None
    pixel_format: str = "BayerGR8"
    trigger_mode: str = "continuous"
    timeout_ms: int = 1000
    mock_fps: float = 5.0

    def __post_init__(self):
        if self.timeout_ms <= 0:
            raise ValueError("timeout_ms must be positive")
        if not 0.1 <= self.mock_fps <= 60:
            raise ValueError("mock_fps must be between 0.1 and 60")
        if self.trigger_mode not in {"continuous", "software"}:
            raise ValueError("trigger_mode must be continuous or software")


@dataclass(frozen=True)
class CameraFrame:
    image: np.ndarray
    timestamp: float
    frame_id: int
    width: int
    height: int
    pixel_format: str = "BGR8"

    def __post_init__(self):
        image = self.image
        if not isinstance(image, np.ndarray) or image.ndim != 3 or image.shape[2] != 3:
            raise ValueError("CameraFrame.image must be a BGR ndarray")
        if image.dtype != np.uint8:
            raise ValueError("CameraFrame.image must use uint8 BGR pixels")
        if image.shape[:2] != (self.height, self.width):
            raise ValueError("CameraFrame dimensions do not match image")
        if not image.flags.c_contiguous:
            object.__setattr__(self, "image", np.ascontiguousarray(image))
