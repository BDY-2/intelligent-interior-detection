from __future__ import annotations

import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Callable

from camera.camera_types import CameraFrame


class LiveDetectionController:
    def __init__(self, engine, inference_fps: float = 1.0, on_result: Callable[[dict], None] | None = None):
        self.engine = engine
        self.on_result = on_result
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="inference")
        self._lock = threading.Lock()
        self._busy = False
        self._last_submit = 0.0
        self.set_inference_fps(inference_fps)

    def set_inference_fps(self, value: float) -> None:
        if value <= 0:
            raise ValueError("inference_fps must be positive")
        self._interval = 1.0 / value

    def submit(self, frame: CameraFrame, *, session_id: int = 0, source_mode: str = "camera") -> bool:
        now = time.monotonic()
        with self._lock:
            if self._busy or now - self._last_submit < self._interval:
                return False
            self._busy = True
            self._last_submit = now
        self._executor.submit(self._predict, frame, session_id, source_mode)
        return True

    def _predict(self, frame: CameraFrame, session_id: int, source_mode: str) -> None:
        try:
            result = dict(self.engine.predict(frame.image))
            result.update(frame_id=frame.frame_id, session_id=session_id, source_mode=source_mode)
            if self.on_result:
                self.on_result(result)
        finally:
            with self._lock:
                self._busy = False

    def shutdown(self, timeout_ms: int = 3000) -> bool:
        self._executor.shutdown(wait=True, cancel_futures=True)
        return True
