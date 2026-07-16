from abc import ABC, abstractmethod

from .camera_types import CameraDevice, CameraFrame, CameraSettings


class CameraInterface(ABC):
    @abstractmethod
    def enumerate_devices(self) -> list[CameraDevice]: ...

    @abstractmethod
    def open(self, device_id: str) -> None: ...

    @abstractmethod
    def configure(self, settings: CameraSettings) -> None: ...

    @abstractmethod
    def start_grabbing(self) -> None: ...

    @abstractmethod
    def read_frame(self, timeout_ms: int) -> CameraFrame: ...

    @abstractmethod
    def stop_grabbing(self) -> None: ...

    @abstractmethod
    def close(self) -> None: ...

    @abstractmethod
    def is_open(self) -> bool: ...
