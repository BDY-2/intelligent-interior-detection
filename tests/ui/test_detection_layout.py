import numpy as np

from ui.detection_workspace import DetectionWorkspace, InputMode
from ui.preview_widget import PreviewWidget
from ui.result_panel import ResultPanel
from ui_system.responsive import metrics_for_width


def test_detection_workspace_uses_80_percent_preview_target(qtbot):
    workspace = DetectionWorkspace()
    qtbot.addWidget(workspace)
    assert workspace.preview_ratio_target == 0.80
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


def test_detection_layout_keeps_preview_dominant_at_1366(qtbot):
    workspace = DetectionWorkspace()
    qtbot.addWidget(workspace)
    workspace.apply_responsive_metrics(metrics_for_width(1366))
    workspace.resize(1180, 696)
    workspace.show()
    qtbot.wait(30)
    sizes = workspace.content_splitter.sizes()
    assert workspace.start_button.isVisible()
    assert workspace.result_panel.isVisible()
    assert 0.78 <= sizes[0] / sum(sizes) <= 0.82
    assert workspace.result_panel.width() == 238


def test_detection_controls_are_grouped_by_purpose(qtbot):
    workspace = DetectionWorkspace()
    qtbot.addWidget(workspace)
    assert workspace.source_group.objectName() == "DetectionSourceGroup"
    assert workspace.context_group.objectName() == "DetectionContextGroup"
    assert workspace.action_group.objectName() == "DetectionActionGroup"


def test_result_panel_exposes_semantic_state(qtbot):
    panel = ResultPanel()
    qtbot.addWidget(panel)
    panel.set_result(
        {"class_name": "standard1", "label_text": "合格", "confidence": .93}
    )
    assert panel.property("state") == "pass"
    assert panel.verdict.text() == "合格"
    panel.clear("输入模式已切换")
    assert panel.property("state") == "waiting"
    assert panel.hint.text() == "输入模式已切换"
