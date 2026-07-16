import threading
import time

import numpy as np

from camera.camera_types import CameraFrame
from services.live_detection_controller import LiveDetectionController


class SlowEngine:
    def __init__(self):
        self.entered = threading.Event()
        self.release = threading.Event()
        self.calls = 0

    def predict(self, image):
        self.calls += 1
        self.entered.set()
        self.release.wait(2)
        return {"class_id": 1, "confidence": .9}


def _frame(frame_id):
    return CameraFrame(np.zeros((2, 2, 3), np.uint8), time.time(), frame_id, 2, 2)


def test_controller_drops_frame_while_inference_busy():
    engine = SlowEngine()
    controller = LiveDetectionController(engine, inference_fps=60)
    assert controller.submit(_frame(1)) is True
    assert engine.entered.wait(1)
    assert controller.submit(_frame(2)) is False
    engine.release.set()
    assert controller.shutdown()
    assert engine.calls == 1
