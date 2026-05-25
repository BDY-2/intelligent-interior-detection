import json
import os
import cv2
import numpy as np
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QComboBox, QPushButton, QFileDialog, QGroupBox, QStatusBar,
    QMessageBox, QSizePolicy,
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import (
    QPixmap, QImage, QPainter, QColor, QFont, QPen, QBrush, QRadialGradient,
)
from PyQt5.QtCore import QPointF
from inference_engine import InferenceEngine


class TrafficLight(QWidget):
    """红绿灯结果展示控件"""

    RESULT_NONE = -1
    RESULT_NG = 0   # 不合格 (offset1)
    RESULT_OK = 1   # 合格 (standar1)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.result = self.RESULT_NONE
        self.confidence = 0.0
        self.setMinimumSize(180, 320)
        self.setMaximumSize(180, 320)

    def set_result(self, class_id: int, confidence: float):
        self.result = class_id
        self.confidence = confidence
        self.update()

    def reset(self):
        self.result = self.RESULT_NONE
        self.confidence = 0.0
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # 外壳
        painter.setBrush(QColor(35, 35, 35))
        painter.setPen(QPen(QColor(80, 80, 80), 3))
        housing_rect = self.rect().adjusted(5, 5, -5, -5)
        painter.drawRoundedRect(housing_rect, 25, 25)

        # 红灯
        red_center_y = 85
        if self.result == self.RESULT_NG:
            self._draw_glow_circle(painter, 90, red_center_y, 55, QColor(255, 40, 40))
        else:
            painter.setBrush(QColor(50, 15, 15))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(90 - 48, red_center_y - 48, 96, 96)

        # 绿灯
        green_center_y = 230
        if self.result == self.RESULT_OK:
            self._draw_glow_circle(painter, 90, green_center_y, 55, QColor(40, 255, 40))
        else:
            painter.setBrush(QColor(15, 50, 15))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(90 - 48, green_center_y - 48, 96, 96)

        painter.end()

    def _draw_glow_circle(self, painter, cx, cy, outer_r, color):
        """绘制带发光效果的圆形指示灯"""
        # 外发光
        glow = QRadialGradient(QPointF(cx, cy), outer_r + 10, QPointF(cx, cy), outer_r - 10)
        glow_color = QColor(color.red(), color.green(), color.blue(), 60)
        glow.setColorAt(0.0, glow_color)
        glow.setColorAt(1.0, QColor(color.red(), color.green(), color.blue(), 0))
        painter.setBrush(glow)
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(cx - (outer_r + 15), cy - (outer_r + 15), (outer_r + 15) * 2, (outer_r + 15) * 2)

        # 主体圆
        gradient = QRadialGradient(QPointF(cx - 12, cy - 12), outer_r * 0.3, QPointF(cx, cy), outer_r)
        gradient.setColorAt(0.0, color.lighter(160))
        gradient.setColorAt(1.0, color.darker(120))
        painter.setBrush(gradient)
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(cx - outer_r, cy - outer_r, outer_r * 2, outer_r * 2)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.engine: InferenceEngine | None = None
        self.config: dict = {}
        self.current_image_path: str | None = None
        self.current_image: np.ndarray | None = None
        self._init_ui()
        self._load_config()

    def _init_ui(self):
        self.setWindowTitle("智能内饰识别 - 前端检测验证平台")
        self.setMinimumSize(900, 600)
        self.resize(1000, 650)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(10)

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
        self.label_model_status = QLabel("请选择参数")
        self.label_model_status.setStyleSheet("color: gray;")
        param_layout.addWidget(self.label_model_status)

        param_layout.addStretch()
        main_layout.addWidget(param_group)

        # ── 主内容区：左侧图片 + 右侧结果 ──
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
            "QLabel { border: 2px dashed #aaa; color: #888; font-size: 14px; background: #fafafa; }"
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
        self.btn_detect.setMinimumHeight(36)
        self.btn_detect.setEnabled(False)
        self.btn_detect.setStyleSheet(
            "QPushButton { font-weight: bold; font-size: 14px; }"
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
        self.label_result_text.setStyleSheet("font-size: 18px; font-weight: bold; color: #555;")
        result_layout.addWidget(self.label_result_text)

        self.label_confidence = QLabel("")
        self.label_confidence.setAlignment(Qt.AlignCenter)
        self.label_confidence.setStyleSheet("font-size: 14px; color: #666;")
        result_layout.addWidget(self.label_confidence)

        self.label_inference_time = QLabel("")
        self.label_inference_time.setAlignment(Qt.AlignCenter)
        self.label_inference_time.setStyleSheet("font-size: 12px; color: #999;")
        result_layout.addWidget(self.label_inference_time)

        result_layout.addStretch()
        right_panel.addWidget(result_group)
        content_layout.addLayout(right_panel, 1)

        main_layout.addLayout(content_layout, 1)

        # ── 状态栏 ──
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪")

    # ── 配置加载 ──
    def _load_config(self):
        config_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "config", "model_config.json"
        )
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                self.config = json.load(f)
            vehicles = list(self.config.get("models", {}).keys())
            self.combo_vehicle.addItems(vehicles)
        except Exception as e:
            QMessageBox.critical(self, "错误", f"配置文件加载失败：\n{config_path}\n\n{e}")

    def _on_param_changed(self):
        """车型或加工内容切换时更新可选内容列表并加载模型"""
        vehicle = self.combo_vehicle.currentText()
        # 更新加工内容下拉框
        self.combo_content.blockSignals(True)
        self.combo_content.clear()
        if vehicle and vehicle in self.config.get("models", {}):
            contents = list(self.config["models"][vehicle].keys())
            self.combo_content.addItems(contents)
        self.combo_content.blockSignals(False)

        self._try_load_model()

    def _try_load_model(self):
        """尝试加载模型"""
        vehicle = self.combo_vehicle.currentText()
        content = self.combo_content.currentText()
        if not vehicle or not content:
            return
        model_info = self.config.get("models", {}).get(vehicle, {}).get(content)
        if not model_info:
            self.label_model_status.setText("未找到匹配模型")
            self.label_model_status.setStyleSheet("color: red;")
            return
        model_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            model_info["model_path"]
        )
        if not os.path.exists(model_path):
            self.label_model_status.setText(f"模型文件不存在：{model_path}")
            self.label_model_status.setStyleSheet("color: red;")
            self.engine = None
            return
        try:
            self.engine = InferenceEngine(model_path)
            self.label_model_status.setText("模型已加载")
            self.label_model_status.setStyleSheet("color: green; font-weight: bold;")
            self.btn_detect.setEnabled(True)
            self.status_bar.showMessage(f"模型加载成功：{vehicle} / {content}")
        except Exception as e:
            self.label_model_status.setText(f"加载失败：{e}")
            self.label_model_status.setStyleSheet("color: red;")
            self.engine = None
            self.btn_detect.setEnabled(False)

    # ── 图片选择 ──
    def _select_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择图片", "",
            "图片文件 (*.jpg *.jpeg *.png *.bmp *.tiff);;所有文件 (*.*)"
        )
        if not path:
            return
        self.current_image_path = path
        # 用 np.fromfile + imdecode 替代 imread，避免中文路径乱码
        img_array = np.fromfile(path, dtype=np.uint8)
        img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
        if img is None:
            QMessageBox.warning(self, "错误", f"无法读取图片：\n{path}")
            return
        self.current_image = img
        self._display_image(img)
        self._reset_result()
        h, w = img.shape[:2]
        self.status_bar.showMessage(f"已选择：{os.path.basename(path)}  ({w}×{h})")

    def _display_image(self, img: np.ndarray):
        """在 QLabel 上显示 OpenCV BGR 图片，等比缩放"""
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB).copy()  # .copy() 确保内存连续
        h, w, ch = img_rgb.shape
        bytes_per_line = ch * w
        qimg = QImage(img_rgb.data, w, h, bytes_per_line, QImage.Format_RGB888)

        label_size = self.label_image.size()
        pixmap = QPixmap.fromImage(qimg)
        scaled = pixmap.scaled(
            label_size, Qt.KeepAspectRatio, Qt.SmoothTransformation
        )
        self.label_image.setPixmap(scaled)
        self.label_image.setStyleSheet("QLabel { border: none; background: transparent; }")

    # ── 检测 ──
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
        labels = model_info.get("labels", {})

        try:
            result = self.engine.predict(self.current_image)
        except Exception as e:
            QMessageBox.critical(self, "推理错误", str(e))
            return

        class_id = result["class_id"]
        confidence = result["confidence"]
        elapsed = result["inference_time_ms"]

        # 类别名称
        classes = model_info.get("classes", ["offset1", "standar1"])
        class_name = classes[class_id] if class_id < len(classes) else f"class_{class_id}"
        label_text = labels.get(class_name, class_name)

        # 红绿灯显示
        self.traffic_light.set_result(class_id, confidence)

        # 文字结果
        if class_id == 1:  # standar1 = 合格
            self.label_result_text.setText(label_text)
            self.label_result_text.setStyleSheet(
                "font-size: 22px; font-weight: bold; color: #2ecc71;"
            )
        else:  # offset1 = 不合格
            self.label_result_text.setText(label_text)
            self.label_result_text.setStyleSheet(
                "font-size: 22px; font-weight: bold; color: #e74c3c;"
            )

        self.label_confidence.setText(f"置信度：{confidence * 100:.1f}%")
        self.label_inference_time.setText(f"推理耗时：{elapsed:.1f} ms")

        self.status_bar.showMessage(
            f"检测完成 → {label_text}  |  置信度 {confidence * 100:.1f}%  |  耗时 {elapsed:.1f} ms"
        )

    def _reset_result(self):
        """重置检测结果"""
        self.traffic_light.reset()
        self.label_result_text.setText("等待检测")
        self.label_result_text.setStyleSheet("font-size: 18px; font-weight: bold; color: #555;")
        self.label_confidence.setText("")
        self.label_inference_time.setText("")
