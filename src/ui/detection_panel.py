"""可复用检测面板 — 供 Worker 和 Admin 共用"""

import os
import json

import cv2
import numpy as np
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QComboBox, QPushButton, QFileDialog, QGroupBox,
    QLineEdit, QSizePolicy, QMessageBox, QStatusBar,
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QPixmap, QImage

from inference_engine import InferenceEngine
from ui.traffic_light import TrafficLight
from ui.styles import get_scale


class DetectionPanel(QWidget):
    """检测面板：参数选择 → 图片加载 → 模型推理 → 结果展示"""

    detection_complete = pyqtSignal(dict)  # 发射完整检测结果

    def __init__(self, parent=None):
        super().__init__(parent)
        self.engine: InferenceEngine | None = None
        self.config: dict = {}
        self.current_image_path: str | None = None
        self.current_image: np.ndarray | None = None
        self._init_ui()
        self._load_config()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        # ── 参数选择区 ──
        param_group = QGroupBox("检测参数")
        param_layout = QHBoxLayout(param_group)

        param_layout.addWidget(QLabel("加工车型："))
        self.combo_vehicle = QComboBox()
        self.combo_vehicle.setMinimumWidth(120)
        self.combo_vehicle.currentTextChanged.connect(self._on_param_changed)
        param_layout.addWidget(self.combo_vehicle)

        param_layout.addSpacing(20)
        param_layout.addWidget(QLabel("加工内容："))
        self.combo_content = QComboBox()
        self.combo_content.setMinimumWidth(160)
        self.combo_content.currentTextChanged.connect(self._on_param_changed)
        param_layout.addWidget(self.combo_content)

        param_layout.addSpacing(20)
        param_layout.addWidget(QLabel("工位："))
        self.input_workstation = QLineEdit()
        self.input_workstation.setPlaceholderText("如: 3号工位-坐垫")
        self.input_workstation.setMinimumWidth(140)
        param_layout.addWidget(self.input_workstation)

        param_layout.addSpacing(20)
        self.label_model_status = QLabel("请选择参数")
        self.label_model_status.setStyleSheet("color: gray;")
        param_layout.addWidget(self.label_model_status)

        param_layout.addStretch()
        layout.addWidget(param_group)

        # ── 主内容区 ──
        content_layout = QHBoxLayout()
        content_layout.setSpacing(12)

        # 左侧：图片区
        left_panel = QVBoxLayout()
        img_group = QGroupBox("待检测图片")
        img_layout = QVBoxLayout(img_group)
        self.label_image = QLabel("请选择图片")
        self.label_image.setAlignment(Qt.AlignCenter)
        self.label_image.setMinimumSize(450, 350)
        self.label_image.setStyleSheet(
            "QLabel { border: 2px dashed #aaa; color: #888; background: #fafafa; }"
        )
        self.label_image.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        img_layout.addWidget(self.label_image)
        left_panel.addWidget(img_group, 1)

        # 按钮行
        btn_layout = QHBoxLayout()
        self.btn_select = QPushButton("选择图片")
        self.btn_select.clicked.connect(self._select_image)
        self.btn_select.setMinimumHeight(36)
        btn_layout.addWidget(self.btn_select)

        self.btn_detect = QPushButton("开始检测")
        self.btn_detect.clicked.connect(self._run_detection)
        self.btn_detect.setMinimumHeight(int(36 * get_scale()))
        self.btn_detect.setEnabled(False)
        s = get_scale()
        self.btn_detect.setStyleSheet(
            "QPushButton { font-weight: bold; }"
        )
        btn_layout.addWidget(self.btn_detect)
        left_panel.addLayout(btn_layout)

        content_layout.addLayout(left_panel, 3)

        # 右侧：结果区
        right_panel = QVBoxLayout()
        result_group = QGroupBox("检测结果")
        result_layout = QVBoxLayout(result_group)
        result_layout.setAlignment(Qt.AlignCenter)

        self.traffic_light = TrafficLight()
        result_layout.addWidget(self.traffic_light, alignment=Qt.AlignCenter)

        self.label_result_text = QLabel("等待检测")
        self.label_result_text.setAlignment(Qt.AlignCenter)
        self.label_result_text.setStyleSheet(
            f"font-size: {int(18*s)}px; font-weight: bold; color: #555;"
        )
        result_layout.addWidget(self.label_result_text)

        self.label_confidence = QLabel("")
        self.label_confidence.setAlignment(Qt.AlignCenter)
        self.label_confidence.setStyleSheet("color: #666;")
        result_layout.addWidget(self.label_confidence)

        self.label_inference_time = QLabel("")
        self.label_inference_time.setAlignment(Qt.AlignCenter)
        self.label_inference_time.setStyleSheet("color: #999;")
        result_layout.addWidget(self.label_inference_time)

        result_layout.addStretch()
        right_panel.addWidget(result_group)
        content_layout.addLayout(right_panel, 1)

        layout.addLayout(content_layout, 1)

    # ── 配置 ──────────────────────────────────────────────

    def _load_config(self):
        project_root = os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        )
        config_path = os.path.join(project_root, "config", "model_config.json")
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                self.config = json.load(f)
            vehicles = list(self.config.get("models", {}).keys())
            self.combo_vehicle.addItems(vehicles)
        except Exception as e:
            QMessageBox.critical(self, "错误", f"配置文件加载失败：\n{config_path}\n\n{e}")

    def _on_param_changed(self):
        vehicle = self.combo_vehicle.currentText()
        self.combo_content.blockSignals(True)
        self.combo_content.clear()
        if vehicle and vehicle in self.config.get("models", {}):
            contents = list(self.config["models"][vehicle].keys())
            self.combo_content.addItems(contents)
        self.combo_content.blockSignals(False)
        self._try_load_model()

    def _try_load_model(self):
        vehicle = self.combo_vehicle.currentText()
        content = self.combo_content.currentText()
        if not vehicle or not content:
            return

        model_info = self.config.get("models", {}).get(vehicle, {}).get(content)
        if not model_info:
            self.label_model_status.setText("未找到匹配模型")
            self.label_model_status.setStyleSheet("color: red;")
            return

        project_root = os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        )
        model_path = os.path.join(project_root, model_info["model_path"])

        if not os.path.exists(model_path):
            self.label_model_status.setText(f"模型文件不存在")
            self.label_model_status.setStyleSheet("color: red;")
            self.engine = None
            return

        try:
            self.engine = InferenceEngine(model_path)
            self.label_model_status.setText("模型已加载")
            self.label_model_status.setStyleSheet("color: green; font-weight: bold;")
            self.btn_detect.setEnabled(True)
        except Exception as e:
            self.label_model_status.setText(f"加载失败：{e}")
            self.label_model_status.setStyleSheet("color: red;")
            self.engine = None
            self.btn_detect.setEnabled(False)

    # ── 图片 ──────────────────────────────────────────────

    def _select_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择图片", "",
            "图片文件 (*.jpg *.jpeg *.png *.bmp *.tiff);;所有文件 (*.*)"
        )
        if not path:
            return
        self.current_image_path = path
        img_array = np.fromfile(path, dtype=np.uint8)
        img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
        if img is None:
            QMessageBox.warning(self, "错误", f"无法读取图片：\n{path}")
            return
        self.current_image = img
        self._display_image(img)
        self._reset_result()

    def _display_image(self, img: np.ndarray):
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB).copy()
        h, w, ch = img_rgb.shape
        bytes_per_line = ch * w
        qimg = QImage(img_rgb.data, w, h, bytes_per_line, QImage.Format_RGB888)

        label_size = self.label_image.size()
        pixmap = QPixmap.fromImage(qimg)
        scaled = pixmap.scaled(label_size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.label_image.setPixmap(scaled)
        self.label_image.setStyleSheet("QLabel { border: none; background: transparent; }")

    # ── 检测 ──────────────────────────────────────────────

    def _run_detection(self):
        if self.engine is None:
            QMessageBox.warning(self, "提示", "请先选择参数并加载模型")
            return
        if self.current_image is None:
            QMessageBox.warning(self, "提示", "请先选择一张图片")
            return

        vehicle = self.combo_vehicle.currentText()
        content = self.combo_content.currentText()
        model_info = self.config.get("models", {}).get(vehicle, {}).get(content, {})
        classes = model_info.get("classes", ["offset1", "standar1"])
        labels = model_info.get("labels", {})

        try:
            result = self.engine.predict(self.current_image)
        except Exception as e:
            QMessageBox.critical(self, "推理错误", str(e))
            return

        class_id = result["class_id"]
        confidence = result["confidence"]
        elapsed = result["inference_time_ms"]

        class_name = classes[class_id] if class_id < len(classes) else f"class_{class_id}"
        label_text = labels.get(class_name, class_name)

        # 红绿灯
        self.traffic_light.set_result(class_id, confidence)

        # 文字结果
        if class_id == 1:
            self.label_result_text.setText(label_text)
            self.label_result_text.setStyleSheet(
                f"font-size: {int(22*get_scale())}px; font-weight: bold; color: #2ecc71;"
            )
        else:
            self.label_result_text.setText(label_text)
            self.label_result_text.setStyleSheet(
                f"font-size: {int(22*get_scale())}px; font-weight: bold; color: #e74c3c;"
            )

        self.label_confidence.setText(f"置信度：{confidence * 100:.1f}%")
        self.label_inference_time.setText(f"推理耗时：{elapsed:.1f} ms")

        # 组装结果并发射信号
        full_result = {
            "class_id": class_id,
            "class_name": class_name,
            "label_text": label_text,
            "confidence": confidence,
            "inference_time_ms": elapsed,
            "vehicle": vehicle,
            "content": content,
            "workstation": self.input_workstation.text().strip(),
            "image_path": self.current_image_path,
        }
        self.detection_complete.emit(full_result)

    def _reset_result(self):
        self.traffic_light.reset()
        self.label_result_text.setText("等待检测")
        self.label_result_text.setStyleSheet(
            f"font-size: {int(18*get_scale())}px; font-weight: bold; color: #555;"
        )
        self.label_confidence.setText("")
        self.label_inference_time.setText("")

    # ── 外部接口 ──────────────────────────────────────────

    def get_selected_vehicle(self) -> str:
        return self.combo_vehicle.currentText()

    def get_selected_content(self) -> str:
        return self.combo_content.currentText()

    def get_workstation(self) -> str:
        return self.input_workstation.text().strip()

    def get_config(self) -> dict:
        return self.config
