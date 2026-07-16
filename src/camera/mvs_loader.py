from __future__ import annotations

import ctypes
import importlib
import os
import socket
import sys
from pathlib import Path

import cv2
import numpy as np

from .camera_errors import CameraDependencyError, CameraFrameError


def find_mvs_sdk() -> Path | None:
    candidates = []
    if os.environ.get("MVCAM_COMMON_RUNENV"):
        candidates.append(Path(os.environ["MVCAM_COMMON_RUNENV"]))
    candidates.extend([
        Path(r"C:\Program Files (x86)\MVS\Development\Samples\Python"),
        Path(r"C:\Program Files\MVS\Development\Samples\Python"),
    ])
    for root in candidates:
        if (root / "MvImport").is_dir():
            return root / "MvImport"
        if (root / "MvCameraControl_class.py").is_file():
            return root
    return None


def _decode(value) -> str:
    raw = bytes(value).split(b"\0", 1)[0]
    return raw.decode("utf-8", errors="ignore") or raw.decode("gbk", errors="ignore")


class MvsBindings:
    """Small high-level wrapper around HIKROBOT's generated Python binding."""

    def __init__(self, module):
        self.m = module

    def enumerate_gige(self):
        device_list = self.m.MV_CC_DEVICE_INFO_LIST()
        rc = self.m.MvCamera.MV_CC_EnumDevices(self.m.MV_GIGE_DEVICE, device_list)
        if rc != 0:
            raise CameraFrameError("MVS_ENUM", f"枚举相机失败 0x{rc & 0xFFFFFFFF:08X}")
        devices = []
        for index in range(device_list.nDeviceNum):
            info = device_list.pDeviceInfo[index].contents
            special = info.SpecialInfo.stGigEInfo
            ip = socket.inet_ntoa(int(special.nCurrentIp).to_bytes(4, "big"))
            devices.append({
                "model": _decode(special.chModelName),
                "serial": _decode(special.chSerialNumber),
                "ip": ip,
                "raw": info,
            })
        return devices

    def create_handle(self, raw):
        camera = self.m.MvCamera()
        rc = camera.MV_CC_CreateHandle(raw)
        if rc != 0:
            raise RuntimeError(f"MV_CC_CreateHandle: 0x{rc & 0xFFFFFFFF:08X}")
        return camera

    def open(self, camera):
        rc = camera.MV_CC_OpenDevice(self.m.MV_ACCESS_Exclusive, 0)
        if rc != 0:
            raise RuntimeError(f"MV_CC_OpenDevice: 0x{rc & 0xFFFFFFFF:08X}")
        packet = camera.MV_CC_GetOptimalPacketSize()
        if packet > 0:
            camera.MV_CC_SetIntValue("GevSCPSPacketSize", packet)

    def configure(self, camera, settings):
        trigger_off = getattr(self.m, "MV_TRIGGER_MODE_OFF", 0)
        trigger_on = getattr(self.m, "MV_TRIGGER_MODE_ON", 1)
        camera.MV_CC_SetEnumValue("TriggerMode", trigger_off if settings.trigger_mode == "continuous" else trigger_on)
        if settings.exposure_us is not None:
            camera.MV_CC_SetFloatValue("ExposureTime", float(settings.exposure_us))
        if settings.gain_db is not None:
            camera.MV_CC_SetFloatValue("Gain", float(settings.gain_db))

    def start(self, camera):
        rc = camera.MV_CC_StartGrabbing()
        if rc != 0:
            raise RuntimeError(f"MV_CC_StartGrabbing: 0x{rc & 0xFFFFFFFF:08X}")

    def stop(self, camera): camera.MV_CC_StopGrabbing()
    def close(self, camera): camera.MV_CC_CloseDevice()
    def destroy(self, camera): camera.MV_CC_DestroyHandle()

    def get_frame(self, camera, timeout_ms):
        frame = self.m.MV_FRAME_OUT()
        ctypes.memset(ctypes.byref(frame), 0, ctypes.sizeof(frame))
        rc = camera.MV_CC_GetImageBuffer(frame, timeout_ms)
        if rc != 0:
            raise TimeoutError(f"MV_CC_GetImageBuffer: 0x{rc & 0xFFFFFFFF:08X}")
        info = frame.stFrameInfo
        data = np.frombuffer(ctypes.string_at(frame.pBufAddr, info.nFrameLen), dtype=np.uint8).copy()
        return {
            "data": data,
            "width": int(info.nWidth),
            "height": int(info.nHeight),
            "pixel_type": int(info.enPixelType),
            "frame_number": int(info.nFrameNum),
            "release": lambda: camera.MV_CC_FreeImageBuffer(frame),
        }

    def to_bgr(self, frame):
        data, width, height = frame["data"], frame["width"], frame["height"]
        if data.size == width * height * 3:
            return data.reshape(height, width, 3)
        if data.size == width * height:
            mono = data.reshape(height, width)
            return cv2.cvtColor(mono, cv2.COLOR_BAYER_GR2BGR)
        raise ValueError(f"Unsupported MVS frame length: {data.size}")


def load_mvs_sdk() -> MvsBindings:
    root = find_mvs_sdk()
    if root is None:
        raise CameraDependencyError(
            "MVS_MISSING", "未检测到海康 MVS SDK",
            "安装 HIKROBOT MVS；安装前可继续使用图片或模拟相机",
        )
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    try:
        return MvsBindings(importlib.import_module("MvCameraControl_class"))
    except Exception as exc:
        raise CameraDependencyError("MVS_IMPORT_FAILED", f"MVS SDK 加载失败：{exc}", "检查 MVS 位数与 Python 位数一致") from exc
