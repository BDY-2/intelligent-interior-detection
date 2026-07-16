import numpy as np

from ui.detection_workspace import DetectionWorkspace, InputMode
from ui.preview_widget import PreviewWidget


def test_detection_workspace_uses_74_percent_preview_target(qtbot):
    workspace = DetectionWorkspace()
    qtbot.addWidget(workspace)
    assert workspace.preview_ratio_target == 0.74
    assert workspace.result_panel.minimumWidth() >= 210


def test_detection_toolbar_styles_do_not_override_child_buttons(qtbot):
    workspace = DetectionWorkspace()
    qtbot.addWidget(workspace)

    assert workspace.toolbar.objectName() == "DetectionToolbar"
    assert "QFrame#DetectionToolbar" in workspace.toolbar.styleSheet()
    assert workspace.status_strip.objectName() == "DetectionStatusStrip"
    assert "QFrame#DetectionStatusStrip" in workspace.status_strip.styleSheet()


def test_preview_accepts_bgr_and_preserves_source(qtbot):
    preview = PreviewWidget()
    qtbot.addWidget(preview)
    image = np.zeros((100, 200, 3), dtype=np.uint8)
    preview.set_frame(image)
    assert preview.source_size == (200, 100)


def test_switching_mode_clears_stale_result(qtbot):
    workspace = DetectionWorkspace()
    qtbot.addWidget(workspace)
    workspace.result_panel.set_result({"label_text": "合格", "confidence": .9, "inference_time_ms": 12})
    workspace.set_mode(InputMode.MOCK_CAMERA)
    assert workspace.result_panel.state == "waiting"
