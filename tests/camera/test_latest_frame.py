import numpy as np

from camera.camera_types import CameraFrame
from camera.latest_frame import LatestFrameBuffer


def _frame(frame_id):
    return CameraFrame(np.zeros((2, 2, 3), np.uint8), float(frame_id), frame_id, 2, 2)


def test_latest_frame_replaces_instead_of_queueing():
    buffer = LatestFrameBuffer()
    for frame_id in range(1, 101):
        buffer.publish(_frame(frame_id))
    assert buffer.take_after(0).frame_id == 100
    assert buffer.take_after(100) is None
