from camera.camera_errors import CameraConnectionError, CameraFrameError
from scripts.diagnose_camera import exit_code_for_error


def test_camera_diagnostics_distinguish_connection_and_capture_failures():
    assert exit_code_for_error(CameraConnectionError("OPEN", "failed")) == 4
    assert exit_code_for_error(CameraFrameError("FRAME", "failed")) == 5
