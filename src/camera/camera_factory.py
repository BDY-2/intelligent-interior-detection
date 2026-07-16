from __future__ import annotations

from .camera_interface import CameraInterface


def create_camera(kind: str, **kwargs) -> CameraInterface:
    if kind == "mock":
        from .mock_camera import MockCamera
        return MockCamera(**kwargs)
    if kind == "hikrobot":
        from .hikrobot_camera import HikrobotCamera
        return HikrobotCamera(**kwargs)
    raise ValueError(f"Unsupported camera kind: {kind}")
