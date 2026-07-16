import numpy as np
import pytest

from camera.camera_errors import CameraFrameError
from camera.hikrobot_camera import HikrobotCamera


class FakeBindings:
    def __init__(self):
        self.open_handles = 0
        self.outstanding_buffers = 0
        self.fail_conversion = False

    def enumerate_gige(self):
        return [{"model": "MV-CU200-20GC", "serial": "SN2000", "ip": "192.168.1.10", "raw": 1}]

    def create_handle(self, raw):
        self.open_handles += 1
        return object()

    def open(self, handle): pass
    def configure(self, handle, settings): pass
    def start(self, handle): pass
    def stop(self, handle): pass
    def close(self, handle): pass
    def destroy(self, handle): self.open_handles -= 1

    def get_frame(self, handle, timeout_ms):
        self.outstanding_buffers += 1
        return {"data": np.zeros((4, 5, 3), np.uint8), "pixel_format": "BGR8", "release": self.release}

    def release(self):
        self.outstanding_buffers -= 1

    def to_bgr(self, frame):
        if self.fail_conversion:
            raise RuntimeError("convert failed")
        return frame["data"]


def test_enumerates_gige_device():
    devices = HikrobotCamera(FakeBindings()).enumerate_devices()
    assert [device.serial_number for device in devices] == ["SN2000"]


def test_buffer_and_handle_are_released_when_conversion_fails():
    bindings = FakeBindings()
    camera = HikrobotCamera(bindings)
    camera.open("SN2000")
    camera.start_grabbing()
    bindings.fail_conversion = True
    with pytest.raises(CameraFrameError):
        camera.read_frame(1000)
    camera.close()
    assert bindings.outstanding_buffers == 0
    assert bindings.open_handles == 0
