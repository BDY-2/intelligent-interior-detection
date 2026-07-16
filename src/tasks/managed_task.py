from dataclasses import dataclass
import threading

from PyQt5.QtCore import QObject, QThread, pyqtSignal


@dataclass(frozen=True)
class TaskError:
    code: str
    message: str
    recovery: str = ""


class _Runner(QThread):
    succeeded = pyqtSignal(object); failed = pyqtSignal(object)
    def __init__(self, function, cancel_event): super().__init__(); self.function = function; self.cancel_event = cancel_event
    def run(self):
        try:
            if not self.cancel_event.is_set(): self.succeeded.emit(self.function())
        except Exception as exc:
            self.failed.emit(TaskError("TASK_FAILED", str(exc), "检查网络或配置后重试"))


class ManagedTask(QObject):
    progress = pyqtSignal(object); succeeded = pyqtSignal(object); failed = pyqtSignal(object); finished = pyqtSignal()
    def __init__(self, parent=None): super().__init__(parent); self._runner = None; self._cancel = threading.Event()
    def start(self, function):
        if self._runner and self._runner.isRunning(): raise RuntimeError("task already running")
        self._cancel.clear(); runner = _Runner(function, self._cancel); runner.succeeded.connect(self.succeeded); runner.failed.connect(self.failed); runner.finished.connect(self.finished); runner.finished.connect(lambda: setattr(self, "_runner", None)); self._runner = runner; runner.start()
    def cancel(self): self._cancel.set()
    def shutdown(self, timeout_ms=3000):
        self.cancel()
        return not self._runner or self._runner.wait(timeout_ms)
    @property
    def is_running(self): return bool(self._runner and self._runner.isRunning())
