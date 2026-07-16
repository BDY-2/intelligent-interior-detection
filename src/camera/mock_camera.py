from __future__ import annotations

import time
from pathlib import Path
from typing import Callable

import cv2

from .camera_errors import CameraDeviceNotFound, CameraFrameError, CameraStateError, CameraTimeoutError
from .camera_interface import CameraInterface
from .camera_types import CameraDevice, CameraFrame, CameraSettings, CameraState, CameraTransport


class MockCamera(CameraInterface):
    EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}

    def __init__(self, image_dir: str | Path, clock: Callable[[], float] = time.monotonic, sleeper: Callable[[float], None] = time.sleep):
        self.image_dir = Path(image_dir)
        self._clock = clock
        self._sleep = sleeper
        self._settings = CameraSettings()
        self._state = CameraState.CLOSED
        self._files: list[Path] = []
        self._index = 0
        self._frame_id = 0
        self._next_at: float | None = None

    def enumerate_devices(self) -> list[CameraDevice]:
        if not self.image_dir.is_dir():
            return []
        return [CameraDevice("mock-folder", f"模拟相机 · {self.image_dir.name}", CameraTransport.MOCK)]

    def configure(self, settings: CameraSettings) -> None:
        if self._state == CameraState.GRABBING:
            raise CameraStateError("MOCK_BUSY", "采集中不能修改模拟相机设置")
        self._settings = settings

    def open(self, device_id: str) -> None:
        if device_id != "mock-folder":
            raise CameraDeviceNotFound("MOCK_NOT_FOUND", f"模拟设备不存在：{device_id}")
        self._files = sorted(
            (path for path in self.image_dir.iterdir() if path.suffix.lower() in self.EXTENSIONS),
            key=lambda path: path.name.lower(),
        ) if self.image_dir.is_dir() else []
        if not self._files:
            raise CameraDeviceNotFound("MOCK_EMPTY", f"目录中没有可读取图片：{self.image_dir}")
        self._state = CameraState.OPEN

    def start_grabbing(self) -> None:
        if self._state != CameraState.OPEN:
            raise CameraStateError("MOCK_NOT_OPEN", "模拟相机尚未打开")
        self._state = CameraState.GRABBING
        self._next_at = self._clock()

    def pause(self) -> None:
        if self._state != CameraState.GRABBING:
            raise CameraStateError("MOCK_NOT_GRABBING", "模拟相机未在采集")
        self._state = CameraState.PAUSED

    def resume(self) -> None:
        if self._state != CameraState.PAUSED:
            raise CameraStateError("MOCK_NOT_PAUSED", "模拟相机未暂停")
        self._state = CameraState.GRABBING
        self._next_at = self._clock()

    def read_frame(self, timeout_ms: int) -> CameraFrame:
        if self._state == CameraState.PAUSED:
            raise CameraTimeoutError("MOCK_PAUSED", "模拟相机已暂停")
        if self._state != CameraState.GRABBING:
            raise CameraStateError("MOCK_NOT_GRABBING", "模拟相机未开始采集")
        now = self._clock()
        wait = max(0.0, (self._next_at or now) - now)
        if wait * 1000 > timeout_ms:
            raise CameraTimeoutError("MOCK_TIMEOUT", "等待下一帧超时")
        if wait:
            self._sleep(wait)
        path = self._files[self._index]
        image = cv2.imread(str(path), cv2.IMREAD_COLOR)
        if image is None:
            raise CameraFrameError("MOCK_CORRUPT", f"无法读取图片：{path.name}", "删除或替换损坏图片")
        self._index = (self._index + 1) % len(self._files)
        self._frame_id += 1
        self._next_at = (self._next_at or now) + 1.0 / self._settings.mock_fps
        height, width = image.shape[:2]
        return CameraFrame(image, time.time(), self._frame_id, width, height)

    def stop_grabbing(self) -> None:
        if self._state in {CameraState.GRABBING, CameraState.PAUSED}:
            self._state = CameraState.OPEN
        self._next_at = None

    def close(self) -> None:
        self.stop_grabbing()
        self._state = CameraState.CLOSED
        self._files = []

    def is_open(self) -> bool:
        return self._state != CameraState.CLOSED
