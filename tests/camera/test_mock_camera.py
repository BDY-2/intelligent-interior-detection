from pathlib import Path

import cv2
import numpy as np
import pytest

from camera.camera_errors import CameraFrameError, CameraStateError, CameraTimeoutError
from camera.camera_types import CameraSettings
from camera.mock_camera import MockCamera


def _images(path: Path):
    path.mkdir()
    cv2.imwrite(str(path / "b.png"), np.full((12, 16, 3), 200, np.uint8))
    cv2.imwrite(str(path / "a.jpg"), np.full((10, 14, 3), 20, np.uint8))


def test_mock_camera_loops_and_returns_bgr_frames(tmp_path):
    folder = tmp_path / "images"
    _images(folder)
    camera = MockCamera(folder)
    camera.configure(CameraSettings(mock_fps=60))
    camera.open("mock-folder")
    camera.start_grabbing()
    frames = [camera.read_frame(1000) for _ in range(3)]
    assert [frame.frame_id for frame in frames] == [1, 2, 3]
    assert all(frame.image.ndim == 3 and frame.image.shape[2] == 3 for frame in frames)
    camera.stop_grabbing()
    camera.close()


def test_corrupt_image_is_reported_with_path(tmp_path):
    folder = tmp_path / "images"
    folder.mkdir()
    (folder / "corrupt.jpg").write_bytes(b"broken")
    camera = MockCamera(folder)
    camera.open("mock-folder")
    camera.start_grabbing()
    with pytest.raises(CameraFrameError, match="corrupt.jpg"):
        camera.read_frame(1000)


def test_pause_times_out_without_advancing_frame(tmp_path):
    folder = tmp_path / "images"
    _images(folder)
    camera = MockCamera(folder)
    camera.open("mock-folder")
    camera.start_grabbing()
    camera.pause()
    with pytest.raises(CameraTimeoutError):
        camera.read_frame(10)
    camera.resume()
    assert camera.read_frame(1000).frame_id == 1


def test_read_before_start_is_rejected(tmp_path):
    folder = tmp_path / "images"
    _images(folder)
    camera = MockCamera(folder)
    camera.open("mock-folder")
    with pytest.raises(CameraStateError):
        camera.read_frame(10)


def test_mock_camera_reads_chinese_paths(tmp_path):
    folder = tmp_path / "中文图片"
    folder.mkdir()
    image_path = folder / "座椅样张.png"
    cv2.imencode(".png", np.full((10, 14, 3), 80, np.uint8))[1].tofile(str(image_path))
    camera = MockCamera(folder)
    camera.configure(CameraSettings(mock_fps=60))
    camera.open("mock-folder")
    camera.start_grabbing()

    frame = camera.read_frame(1000)

    assert frame.width == 14
    camera.close()
