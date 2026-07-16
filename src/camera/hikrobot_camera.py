from __future__ import annotations

import time

from .camera_errors import CameraConnectionError, CameraDeviceNotFound, CameraFrameError, CameraStateError, CameraTimeoutError
from .camera_interface import CameraInterface
from .camera_types import CameraDevice, CameraFrame, CameraSettings, CameraState, CameraTransport
from .mvs_loader import load_mvs_sdk


class HikrobotCamera(CameraInterface):
    def __init__(self, bindings=None):
        self.bindings = bindings
        self._handle = None
        self._state = CameraState.CLOSED
        self._settings = CameraSettings()
        self._frame_id = 0

    def _sdk(self):
        if self.bindings is None:
            self.bindings = load_mvs_sdk()
        return self.bindings

    def enumerate_devices(self) -> list[CameraDevice]:
        return [
            CameraDevice(
                item.get("serial") or item.get("ip"),
                f"{item.get('model') or 'HIKROBOT'} · {item.get('serial') or '-'} · {item.get('ip') or '-'}",
                CameraTransport.GIGE,
                item.get("ip", ""), item.get("serial", ""),
            )
            for item in self._sdk().enumerate_gige()
        ]

    def open(self, device_id: str) -> None:
        if self._state != CameraState.CLOSED:
            raise CameraStateError("MVS_ALREADY_OPEN", "相机已经打开")
        sdk = self._sdk()
        raw = next((item for item in sdk.enumerate_gige() if device_id in {item.get("serial"), item.get("ip")}), None)
        if raw is None:
            raise CameraDeviceNotFound("MVS_DEVICE_NOT_FOUND", f"找不到相机：{device_id}")
        try:
            self._handle = sdk.create_handle(raw["raw"])
            sdk.open(self._handle)
            sdk.configure(self._handle, self._settings)
            self._state = CameraState.OPEN
        except Exception as exc:
            self.close()
            raise CameraConnectionError("MVS_OPEN_FAILED", f"打开相机失败：{exc}", "检查网卡、IP、供电和 MVS 配置") from exc

    def configure(self, settings: CameraSettings) -> None:
        if self._state == CameraState.GRABBING:
            raise CameraStateError("MVS_BUSY", "采集中不能修改相机参数")
        self._settings = settings
        if self._handle is not None:
            self._sdk().configure(self._handle, settings)

    def start_grabbing(self) -> None:
        if self._state != CameraState.OPEN:
            raise CameraStateError("MVS_NOT_OPEN", "相机尚未打开")
        self._sdk().start(self._handle)
        self._state = CameraState.GRABBING

    def read_frame(self, timeout_ms: int) -> CameraFrame:
        if self._state != CameraState.GRABBING:
            raise CameraStateError("MVS_NOT_GRABBING", "相机尚未开始采集")
        frame = None
        try:
            frame = self._sdk().get_frame(self._handle, timeout_ms)
            image = self._sdk().to_bgr(frame)
            self._frame_id = int(frame.get("frame_number") or self._frame_id + 1)
            height, width = image.shape[:2]
            return CameraFrame(image, time.time(), self._frame_id, width, height)
        except TimeoutError as exc:
            raise CameraTimeoutError("MVS_TIMEOUT", str(exc), "检查触发模式和网线") from exc
        except Exception as exc:
            raise CameraFrameError("MVS_FRAME_FAILED", f"相机帧转换失败：{exc}") from exc
        finally:
            if frame is not None and callable(frame.get("release")):
                frame["release"]()

    def stop_grabbing(self) -> None:
        if self._state == CameraState.GRABBING and self._handle is not None:
            try:
                self._sdk().stop(self._handle)
            finally:
                self._state = CameraState.OPEN

    def close(self) -> None:
        handle, self._handle = self._handle, None
        if handle is not None:
            try:
                if self._state == CameraState.GRABBING:
                    self._sdk().stop(handle)
            finally:
                try:
                    self._sdk().close(handle)
                finally:
                    self._sdk().destroy(handle)
        self._state = CameraState.CLOSED

    def is_open(self) -> bool:
        return self._handle is not None
