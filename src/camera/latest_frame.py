import threading

from .camera_types import CameraFrame


class LatestFrameBuffer:
    def __init__(self):
        self._lock = threading.Lock()
        self._frame: CameraFrame | None = None

    def publish(self, frame: CameraFrame) -> None:
        with self._lock:
            self._frame = frame

    def take_after(self, frame_id: int) -> CameraFrame | None:
        with self._lock:
            if self._frame is None or self._frame.frame_id <= frame_id:
                return None
            return self._frame
