from __future__ import annotations

import os
from enum import Enum
from pathlib import Path

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import QComboBox, QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QSplitter, QVBoxLayout, QWidget

from camera.camera_factory import create_camera
from camera.camera_types import CameraFrame, CameraSettings
from camera.camera_worker import CameraWorker
from services.live_detection_controller import LiveDetectionController
from ui.camera_settings_dialog import CameraSettingsDialog
from ui.preview_widget import PreviewWidget
from ui.result_panel import ResultPanel
from ui_system.feedback import FeedbackLevel, InlineFeedback
from ui_system.tokens import COLORS
from ui_system.widgets.buttons import PrimaryButton, SecondaryButton
from utils.config_loader import load_model_config
from utils.image_io import read_bgr


class InputMode(str, Enum):
    IMAGE = "image"
    MOCK_CAMERA = "mock_camera"
    HIKROBOT_CAMERA = "hikrobot_camera"


class DetectionWorkspace(QWidget):
    detection_complete = pyqtSignal(dict)
    _inference_ready = pyqtSignal(dict)
    preview_ratio_target = 0.74

    def __init__(self, detection_service=None, parent=None):
        super().__init__(parent)
        self.detection_service = detection_service
        self.model_config = load_model_config()
        self.mode = InputMode.IMAGE
        self.settings = CameraSettings()
        self.camera_worker = None; self.controller = None; self.engine = None
        self._session_id = 0; self._selected_image = None; self._selected_path = ""; self._mock_dir = None; self._device_id = None
        self._build_ui(); self._inference_ready.connect(self._apply_inference)

    def _build_ui(self):
        root = QVBoxLayout(self); root.setContentsMargins(12, 10, 12, 10); root.setSpacing(8)
        toolbar = QFrame(); toolbar.setObjectName("DetectionToolbar"); toolbar.setStyleSheet(f"QFrame#DetectionToolbar{{background:white;border:1px solid {COLORS.border};}}")
        self.toolbar = toolbar
        controls = QHBoxLayout(toolbar); controls.setContentsMargins(10, 6, 10, 6); controls.setSpacing(8)
        controls.addWidget(QLabel("输入")); self.mode_combo = QComboBox()
        self.mode_combo.addItem("图片文件", InputMode.IMAGE); self.mode_combo.addItem("模拟相机", InputMode.MOCK_CAMERA); self.mode_combo.addItem("海康相机", InputMode.HIKROBOT_CAMERA)
        self.mode_combo.currentIndexChanged.connect(lambda: self.set_mode(self.mode_combo.currentData())); controls.addWidget(self.mode_combo)
        controls.addWidget(QLabel("车型")); self.vehicle_combo = QComboBox(); self.vehicle_combo.addItems(self.model_config.get("models", {}).keys()); self.vehicle_combo.currentTextChanged.connect(self._load_contents); controls.addWidget(self.vehicle_combo)
        controls.addWidget(QLabel("检测内容")); self.content_combo = QComboBox(); controls.addWidget(self.content_combo); self._load_contents()
        controls.addWidget(QLabel("工位")); self.workstation = QLineEdit(); self.workstation.setPlaceholderText("例如 3号工位-A座垫"); self.workstation.setMinimumWidth(170); controls.addWidget(self.workstation)
        self.select_button = SecondaryButton("选择图片"); self.select_button.clicked.connect(self._select_source); controls.addWidget(self.select_button)
        self.settings_button = SecondaryButton("相机设置"); self.settings_button.clicked.connect(self._show_settings); controls.addWidget(self.settings_button)
        self.start_button = PrimaryButton("开始检测"); self.start_button.clicked.connect(self.start); controls.addWidget(self.start_button)
        self.pause_button = SecondaryButton("暂停"); self.pause_button.clicked.connect(self.pause); self.pause_button.setEnabled(False); controls.addWidget(self.pause_button)
        self.stop_button = SecondaryButton("停止"); self.stop_button.clicked.connect(self.stop); self.stop_button.setEnabled(False); controls.addWidget(self.stop_button)
        root.addWidget(toolbar)

        status = QFrame(); status.setObjectName("DetectionStatusStrip"); status.setFixedHeight(34); status.setStyleSheet(f"QFrame#DetectionStatusStrip{{background:#EEF2F5;border:1px solid {COLORS.border};}}")
        self.status_strip = status
        status_layout = QHBoxLayout(status); status_layout.setContentsMargins(10, 0, 10, 0)
        self.device_status = QLabel("输入：图片文件"); self.fps_status = QLabel("FPS：—"); self.parameter_status = QLabel("曝光：自动  增益：自动"); self.model_status = QLabel("模型：就绪")
        for label in (self.device_status, self.fps_status, self.parameter_status, self.model_status): status_layout.addWidget(label)
        status_layout.addStretch(); root.addWidget(status)

        self.feedback = InlineFeedback(); root.addWidget(self.feedback)
        splitter = QSplitter(Qt.Horizontal); self.content_splitter = splitter
        self.preview = PreviewWidget(); splitter.addWidget(self.preview)
        self.result_panel = ResultPanel(); splitter.addWidget(self.result_panel)
        splitter.setStretchFactor(0, 74); splitter.setStretchFactor(1, 26); splitter.setSizes([1000, 260]); root.addWidget(splitter, 1)
        self._sync_mode_ui()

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
