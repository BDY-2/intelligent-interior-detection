import numpy as np
import pytest

from camera.camera_types import CameraFrame, CameraSettings


def test_frame_rejects_non_bgr_array():
    with pytest.raises(ValueError, match="BGR"):
        CameraFrame(np.zeros((20, 30), dtype=np.uint8), 1.0, 1, 30, 20)


def test_frame_makes_bgr_memory_contiguous():
    sliced = np.zeros((20, 60, 3), dtype=np.uint8)[:, ::2]
    frame = CameraFrame(sliced, 1.0, 1, 30, 20)
    assert frame.image.flags.c_contiguous


def test_settings_reject_invalid_timeout_and_fps():
    with pytest.raises(ValueError, match="timeout_ms"):
        CameraSettings(timeout_ms=0)
    with pytest.raises(ValueError, match="mock_fps"):
        CameraSettings(mock_fps=100)
