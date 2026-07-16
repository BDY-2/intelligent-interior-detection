from pathlib import Path
import tempfile

from PyQt5.QtCore import QLockFile


class SingleInstanceGuard:
    def __init__(self, name="IntelligentInteriorDetection-v0.3", directory=None):
        root = Path(directory or tempfile.gettempdir()); root.mkdir(parents=True, exist_ok=True)
        self.path = root / f"{name}.lock"; self._lock = QLockFile(str(self.path)); self._lock.setStaleLockTime(0); self._owned = False

    def acquire(self) -> bool:
        self._owned = self._lock.tryLock(0)
        return self._owned

    def release(self):
        if self._owned: self._lock.unlock(); self._owned = False
