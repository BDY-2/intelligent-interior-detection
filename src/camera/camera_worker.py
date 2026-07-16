from __future__ import annotations

import threading
import time

from PyQt5.QtCore import QObject, QThread, pyqtSignal

from .camera_types import CameraSettings, CameraState


class _AcquisitionThread(QThread):
    frame_ready = pyqtSignal(object)
    state_changed = pyqtSignal(object)
    error_occurred = pyqtSignal(object)
    stats_changed = pyqtSignal(float)

    def __init__(self, camera, device_id: str, settings: CameraSettings):
        super().__init__()
        self.camera = camera
        self.device_id = device_id
        self.settings = settings
        self.stop_event = threading.Event()
        self.pause_event = threading.Event()

    def run(self):
        frames = 0
        started = time.monotonic()
        try:
            self.camera.configure(self.settings)
            self.camera.open(self.device_id)
            self.state_changed.emit(CameraState.OPEN)
            self.camera.start_grabbing()
            self.state_changed.emit(CameraState.GRABBING)
            while not self.stop_event.is_set():
                if self.pause_event.is_set():
                    self.msleep(20)
                    continue
                frame = self.camera.read_frame(self.settings.timeout_ms)
                self.frame_ready.emit(frame)
                frames += 1
                elapsed = time.monotonic() - started
                if elapsed >= 1:
                    self.stats_changed.emit(frames / elapsed)
        except Exception as exc:
            if not self.stop_event.is_set():
                self.state_changed.emit(CameraState.ERROR)
                self.error_occurred.emit(exc)
        finally:
            try:
                self.camera.stop_grabbing()
            finally:
                self.camera.close()
            self.state_changed.emit(CameraState.CLOSED)


class CameraWorker(QObject):
    frame_ready = pyqtSignal(object)
    state_changed = pyqtSignal(object)
    error_occurred = pyqtSignal(object)
    stats_changed = pyqtSignal(float)
    stopped = pyqtSignal()

    def __init__(self, camera):
        super().__init__()
        self.camera = camera
        self._thread: _AcquisitionThread | None = None

    def start(self, device_id: str, settings: CameraSettings) -> None:
        if self._thread and self._thread.isRunning():
            raise RuntimeError("Camera worker is already running")
        thread = _AcquisitionThread(self.camera, device_id, settings)
        thread.frame_ready.connect(self.frame_ready)
        thread.state_changed.connect(self.state_changed)
        thread.error_occurred.connect(self.error_occurred)
        thread.stats_changed.connect(self.stats_changed)
        thread.finished.connect(self.stopped)
        self._thread = thread
        thread.start()

    def pause(self):
        if self._thread:
            self._thread.pause_event.set()
            self.state_changed.emit(CameraState.PAUSED)

    def resume(self):
        if self._thread:
            self._thread.pause_event.clear()
            self.state_changed.emit(CameraState.GRABBING)

    def stop(self, timeout_ms: int = 3000) -> bool:
        if not self._thread:
            return True
        self._thread.stop_event.set()
        finished = self._thread.wait(timeout_ms)
        if finished:
            self._thread = None
        return finished

    def is_running(self) -> bool:
        return bool(self._thread and self._thread.isRunning())
