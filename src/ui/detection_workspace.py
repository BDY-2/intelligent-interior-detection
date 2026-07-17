from __future__ import annotations

import os
from enum import Enum
from pathlib import Path

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from camera.camera_factory import create_camera
from camera.camera_types import CameraFrame, CameraSettings
from camera.camera_worker import CameraWorker
from services.live_detection_controller import LiveDetectionController
from ui.camera_settings_dialog import CameraSettingsDialog
from ui.preview_widget import PreviewWidget
from ui.result_panel import ResultPanel
from ui_system.effects import apply_soft_shadow
from ui_system.feedback import FeedbackLevel, InlineFeedback
from ui_system.page_header import PageHeader
from ui_system.responsive import STANDARD_METRICS, ResponsiveMetrics
from ui_system.tokens import COLORS, SIZES, SPACING
from ui_system.widgets.buttons import GhostButton, PrimaryButton, SecondaryButton
from utils.config_loader import load_model_config
from utils.image_io import read_bgr


class InputMode(str, Enum):
    IMAGE = "image"
    MOCK_CAMERA = "mock_camera"
    HIKROBOT_CAMERA = "hikrobot_camera"


class DetectionWorkspace(QWidget):
    detection_complete = pyqtSignal(dict)
    _inference_ready = pyqtSignal(dict)
    preview_ratio_target = 0.80

    def __init__(self, detection_service=None, parent=None):
        super().__init__(parent)
        self.detection_service = detection_service
        self.model_config = load_model_config()
        self.mode = InputMode.IMAGE
        self.settings = CameraSettings()
        self._metrics = STANDARD_METRICS
        self.camera_worker = None; self.controller = None; self.engine = None
        self._session_id = 0; self._selected_image = None; self._selected_path = ""; self._mock_dir = None; self._device_id = None
        self._build_ui(); self._inference_ready.connect(self._apply_inference)

    def _build_ui(self):
        root = QVBoxLayout(self)
        self.root_layout = root
        root.setContentsMargins(
            self._metrics.content_margin,
            self._metrics.content_margin,
            self._metrics.content_margin,
            self._metrics.content_margin,
        )
        root.setSpacing(self._metrics.content_gap)
        self.page_header = PageHeader(
            "实时检测", "连接相机或选择图片，完成内饰质量判定"
        )
        root.addWidget(self.page_header)
        root.addWidget(self._build_command_area())
        root.addWidget(self._build_status_strip())
        self.feedback = InlineFeedback()
        root.addWidget(self.feedback)
        root.addWidget(self._build_content_area(), 1)
        self._sync_mode_ui()

    def _build_command_area(self) -> QFrame:
        toolbar = QFrame()
        toolbar.setObjectName("DetectionToolbar")
        toolbar.setProperty("panel", True)
        toolbar.setStyleSheet(
            f"QFrame#DetectionToolbar{{background:{COLORS.surface};"
            f"border:1px solid #E2E6EA;border-radius:{SIZES.radius_panel}px;}}"
            "QFrame#DetectionToolbar QFrame[commandGroup='true']{background:transparent;border:0;}"
        )
        self.toolbar = toolbar
        controls = QHBoxLayout(toolbar)
        self.command_layout = controls
        controls.setContentsMargins(SPACING.md, SPACING.sm, SPACING.md, SPACING.sm)
        controls.setSpacing(SPACING.lg)

        self.source_group = QFrame()
        self.source_group.setObjectName("DetectionSourceGroup")
        self.source_group.setProperty("commandGroup", True)
        source_layout = QVBoxLayout(self.source_group)
        source_layout.setContentsMargins(0, 0, 0, 0)
        source_layout.setSpacing(SPACING.xs)
        source_layout.addWidget(self._group_title("输入源"))
        source_controls = QHBoxLayout()
        source_controls.setSpacing(SPACING.sm)
        self.mode_combo = QComboBox()
        self.mode_combo.setMinimumWidth(112)
        self.mode_combo.addItem("图片文件", InputMode.IMAGE)
        self.mode_combo.addItem("模拟相机", InputMode.MOCK_CAMERA)
        self.mode_combo.addItem("海康相机", InputMode.HIKROBOT_CAMERA)
        self.mode_combo.currentIndexChanged.connect(
            lambda: self.set_mode(self.mode_combo.currentData())
        )
        source_controls.addWidget(self.mode_combo)
        self.select_button = SecondaryButton("选择图片")
        self.select_button.clicked.connect(self._select_source)
        source_controls.addWidget(self.select_button)
        source_layout.addLayout(source_controls)
        controls.addWidget(self.source_group)

        self.context_group = QFrame()
        self.context_group.setObjectName("DetectionContextGroup")
        self.context_group.setProperty("commandGroup", True)
        context_layout = QVBoxLayout(self.context_group)
        context_layout.setContentsMargins(0, 0, 0, 0)
        context_layout.setSpacing(SPACING.xs)
        context_layout.addWidget(self._group_title("检测上下文"))
        context_controls = QHBoxLayout()
        context_controls.setSpacing(SPACING.sm)
        self.vehicle_combo = QComboBox()
        self.vehicle_combo.setAccessibleName("车型")
        self.vehicle_combo.addItems(self.model_config.get("models", {}).keys())
        self.vehicle_combo.currentTextChanged.connect(self._load_contents)
        context_controls.addWidget(self.vehicle_combo)
        self.content_combo = QComboBox()
        self.content_combo.setAccessibleName("检测内容")
        self.content_combo.setMinimumWidth(112)
        context_controls.addWidget(self.content_combo)
        self.workstation = QLineEdit()
        self.workstation.setAccessibleName("工位")
        self.workstation.setPlaceholderText("工位，例如 3号-A座垫")
        self.workstation.setMinimumWidth(150)
        context_controls.addWidget(self.workstation)
        context_layout.addLayout(context_controls)
        controls.addWidget(self.context_group, 1)
        self._load_contents()

        self.action_group = QFrame()
        self.action_group.setObjectName("DetectionActionGroup")
        self.action_group.setProperty("commandGroup", True)
        action_layout = QVBoxLayout(self.action_group)
        action_layout.setContentsMargins(0, 0, 0, 0)
        action_layout.setSpacing(SPACING.xs)
        action_layout.addWidget(self._group_title("运行"))
        action_controls = QHBoxLayout()
        action_controls.setSpacing(SPACING.xs)
        self.settings_button = GhostButton("相机设置")
        self.settings_button.clicked.connect(self._show_settings)
        action_controls.addWidget(self.settings_button)
        self.start_button = PrimaryButton("开始检测")
        self.start_button.clicked.connect(self.start)
        action_controls.addWidget(self.start_button)
        self.pause_button = SecondaryButton("暂停")
        self.pause_button.clicked.connect(self.pause)
        self.pause_button.setEnabled(False)
        action_controls.addWidget(self.pause_button)
        self.stop_button = SecondaryButton("停止")
        self.stop_button.clicked.connect(self.stop)
        self.stop_button.setEnabled(False)
        action_controls.addWidget(self.stop_button)
        action_layout.addLayout(action_controls)
        controls.addWidget(self.action_group)
        apply_soft_shadow(toolbar, blur_radius=22, y_offset=5, alpha=22)
        return toolbar

    def _build_status_strip(self) -> QFrame:
        status = QFrame()
        status.setObjectName("DetectionStatusStrip")
        status.setFixedHeight(max(SIZES.status_bar_height, self._metrics.control_height - 4))
        status.setStyleSheet(
            f"QFrame#DetectionStatusStrip{{background:{COLORS.surface_subtle};"
            f"border:1px solid {COLORS.separator};border-radius:{SIZES.radius_control}px;}}"
        )
        self.status_strip = status
        status_layout = QHBoxLayout(status)
        self.status_layout = status_layout
        status_layout.setContentsMargins(SPACING.md, 0, SPACING.md, 0)
        status_layout.setSpacing(SPACING.lg)
        self.device_status = QLabel("输入：图片文件")
        self.fps_status = QLabel("FPS：—")
        self.parameter_status = QLabel("曝光：自动 · 增益：自动")
        self.model_status = QLabel("模型：就绪")
        for label in (
            self.device_status,
            self.fps_status,
            self.parameter_status,
            self.model_status,
        ):
            status_layout.addWidget(label)
        status_layout.addStretch()
        return status

    def _build_content_area(self) -> QSplitter:
        splitter = QSplitter(Qt.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(self._metrics.content_gap)
        self.content_splitter = splitter
        self.preview = PreviewWidget()
        splitter.addWidget(self.preview)

        self.result_container = QWidget()
        result_layout = QHBoxLayout(self.result_container)
        result_layout.setContentsMargins(0, 0, 0, 0)
        result_layout.setSpacing(0)
        result_layout.addStretch()
        self.result_panel = ResultPanel()
        result_layout.addWidget(self.result_panel)
        result_layout.addStretch()
        splitter.addWidget(self.result_container)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 0)
        self.result_container.setFixedWidth(self._metrics.result_panel_width)
        splitter.setSizes([800, self._metrics.result_panel_width])
        return splitter

    @staticmethod
    def _group_title(text: str) -> QLabel:
        label = QLabel(text)
        label.setProperty("role", "caption")
        return label

    def apply_responsive_metrics(self, metrics: ResponsiveMetrics) -> None:
        self._metrics = metrics
        self.root_layout.setContentsMargins(
            metrics.content_margin,
            metrics.content_margin,
            metrics.content_margin,
            metrics.content_margin,
        )
        self.root_layout.setSpacing(metrics.content_gap)
        self.command_layout.setSpacing(metrics.content_gap)
        self.status_layout.setSpacing(metrics.content_gap)
        self.status_strip.setFixedHeight(
            max(SIZES.status_bar_height, metrics.control_height - 4)
        )
        self.content_splitter.setHandleWidth(metrics.content_gap)
        self.result_container.setFixedWidth(metrics.result_panel_width)
        self.result_panel.apply_responsive_metrics(metrics)
        self.preview.apply_responsive_metrics(metrics)
        self._resize_content_splitter()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._resize_content_splitter()

    def _resize_content_splitter(self) -> None:
        if not hasattr(self, "content_splitter"):
            return
        total = max(1, self.content_splitter.width() - self.content_splitter.handleWidth())
        result_width = min(self._metrics.result_panel_width, max(1, total - 1))
        self.content_splitter.setSizes([max(1, total - result_width), result_width])

    def _load_contents(self):
        vehicle = self.vehicle_combo.currentText(); self.content_combo.clear(); self.content_combo.addItems(self.model_config.get("models", {}).get(vehicle, {}).keys())

    def set_mode(self, mode: InputMode):
        mode = InputMode(mode)
        if mode == self.mode and self.result_panel.state == "waiting":
            self._sync_mode_ui(); return
        self.stop(); self._session_id += 1; self.mode = mode; self.result_panel.clear("输入模式已切换"); self.preview.clear_frame(); self.feedback.clear()
        index = self.mode_combo.findData(mode)
        if index >= 0 and self.mode_combo.currentIndex() != index:
            self.mode_combo.blockSignals(True); self.mode_combo.setCurrentIndex(index); self.mode_combo.blockSignals(False)
        self._sync_mode_ui()

    def _sync_mode_ui(self):
        labels = {InputMode.IMAGE: ("选择图片", "输入：图片文件"), InputMode.MOCK_CAMERA: ("选择图片目录", "输入：模拟相机"), InputMode.HIKROBOT_CAMERA: ("选择设备", "输入：海康相机")}
        text, status = labels[self.mode]; self.select_button.setText(text); self.device_status.setText(status); self.settings_button.setEnabled(self.mode != InputMode.IMAGE)

    def _select_source(self):
        if self.mode == InputMode.IMAGE:
            path, _ = QFileDialog.getOpenFileName(self, "选择检测图片", "", "图片 (*.jpg *.jpeg *.png *.bmp)")
            if path:
                image = read_bgr(path)
                if image is None: self.feedback.set_message(FeedbackLevel.ERROR, "图片无法读取", path, "请选择未损坏的图片"); return
                self._selected_path = path; self._selected_image = image; self.preview.set_frame(image); self.result_panel.clear("图片已就绪")
        elif self.mode == InputMode.MOCK_CAMERA:
            path = QFileDialog.getExistingDirectory(self, "选择模拟相机图片目录")
            if path: self._mock_dir = Path(path); self.device_status.setText(f"模拟相机：{self._mock_dir.name}")
        else:
            try:
                devices = create_camera("hikrobot").enumerate_devices()
                if not devices: raise RuntimeError("未发现 GigE 相机")
                self._device_id = devices[0].id; self.device_status.setText(devices[0].display_name)
            except Exception as exc: self.feedback.set_message(FeedbackLevel.ERROR, "海康相机不可用", str(exc), getattr(exc, "recovery", "检查 MVS、网线和相机 IP"))

    def _show_settings(self):
        dialog = CameraSettingsDialog(self.settings, self)
        if dialog.exec_(): self.settings = dialog.settings(); self.parameter_status.setText(f"曝光：{self.settings.exposure_us or '自动'}  增益：{self.settings.gain_db or '自动'}")

    def _ensure_engine(self):
        if self.engine is not None: return True
        try:
            from inference_engine import InferenceEngine
            info = self.model_config["models"][self.vehicle_combo.currentText()][self.content_combo.currentText()]
            root = Path(__file__).resolve().parents[2]; self.engine = InferenceEngine(str(root / info["model_path"]))
            self.controller = LiveDetectionController(self.engine, inference_fps=1.0, on_result=self._inference_ready.emit)
            return True
        except Exception as exc:
            self.feedback.set_message(FeedbackLevel.ERROR, "模型加载失败", str(exc), "检查 models/best.onnx 与运行依赖")
            return False

    def start(self):
        self.feedback.clear()
        if not self._ensure_engine(): return
        self._session_id += 1
        if self.mode == InputMode.IMAGE:
            if self._selected_image is None: self.feedback.set_message(FeedbackLevel.WARNING, "尚未选择图片"); return
            height, width = self._selected_image.shape[:2]
            frame = CameraFrame(self._selected_image, 0.0, 1, width, height)
            self.controller.submit(frame, session_id=self._session_id, source_mode=self.mode.value); self.start_button.setEnabled(False)
            return
        try:
            if self.mode == InputMode.MOCK_CAMERA:
                if self._mock_dir is None: self.feedback.set_message(FeedbackLevel.WARNING, "尚未选择模拟图片目录"); return
                camera = create_camera("mock", image_dir=self._mock_dir); device_id = "mock-folder"
            else:
                if not self._device_id: self._select_source()
                if not self._device_id: return
                camera = create_camera("hikrobot"); device_id = self._device_id
            self.camera_worker = CameraWorker(camera); self.camera_worker.frame_ready.connect(self._on_frame); self.camera_worker.stats_changed.connect(lambda fps: self.fps_status.setText(f"FPS：{fps:.1f}")); self.camera_worker.error_occurred.connect(self._on_camera_error); self.camera_worker.start(device_id, self.settings)
            self.start_button.setEnabled(False); self.pause_button.setEnabled(True); self.stop_button.setEnabled(True)
        except Exception as exc: self._on_camera_error(exc)

    def _on_frame(self, frame):
        self.preview.set_frame(frame.image)
        if self.controller: self.controller.submit(frame, session_id=self._session_id, source_mode=self.mode.value)

    def _apply_inference(self, result):
        if result.get("session_id") != self._session_id: return
        vehicle, content = self.vehicle_combo.currentText(), self.content_combo.currentText(); info = self.model_config["models"][vehicle][content]
        class_id = int(result["class_id"]); classes = info.get("classes", [])
        class_name = classes[class_id] if class_id < len(classes) else f"class_{class_id}"
        result.update(vehicle=vehicle, content=content, class_name=class_name, normalized_class_name="standard1" if class_name == "standar1" else class_name, label_text=info.get("labels", {}).get(class_name, class_name), workstation=self.workstation.text().strip(), image_path=self._selected_path)
        self.result_panel.set_result(result); self.detection_complete.emit(result); self.start_button.setEnabled(True)

    def _on_camera_error(self, error):
        self.feedback.set_message(FeedbackLevel.ERROR, "相机采集失败", str(error), getattr(error, "recovery", "检查设备后重试")); self.stop()

    def pause(self):
        if self.camera_worker: self.camera_worker.pause(); self.pause_button.setText("继续"); self.pause_button.clicked.disconnect(); self.pause_button.clicked.connect(self.resume)

    def resume(self):
        if self.camera_worker: self.camera_worker.resume(); self.pause_button.setText("暂停"); self.pause_button.clicked.disconnect(); self.pause_button.clicked.connect(self.pause)

    def stop(self):
        if self.camera_worker: self.camera_worker.stop(); self.camera_worker = None
        self.start_button.setEnabled(True); self.pause_button.setEnabled(False); self.stop_button.setEnabled(False); self.fps_status.setText("FPS：—")

    def shutdown(self):
        self.stop()
        if self.controller: self.controller.shutdown(); self.controller = None
        return True
