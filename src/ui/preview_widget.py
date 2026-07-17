from __future__ import annotations

import numpy as np
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtWidgets import QLabel

from ui_system.responsive import STANDARD_METRICS
from ui_system.tokens import COLORS, SIZES


class PreviewWidget(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("LivePreview")
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumSize(480, 320)
        self.setWordWrap(True)
        self.setAccessibleName("实时检测画面")
        self.apply_responsive_metrics(STANDARD_METRICS)
        self._source: QPixmap | None = None
        self.source_size = (0, 0)
        self.setText("尚未连接输入源\n选择图片或连接相机后，这里将显示实时画面")

    def set_frame(self, image: np.ndarray, overlays=None):
        if image.ndim != 3 or image.shape[2] != 3:
            raise ValueError("Preview requires BGR image")
        height, width = image.shape[:2]
        rgb = np.ascontiguousarray(image[:, :, ::-1])
        qimage = QImage(rgb.data, width, height, rgb.strides[0], QImage.Format_RGB888).copy()
        self._source = QPixmap.fromImage(qimage)
        self.source_size = (width, height)
        self._render()

    def clear_frame(self, message="尚未连接输入源\n选择图片或连接相机后，这里将显示实时画面"):
        self._source = None; self.source_size = (0, 0); self.clear(); self.setText(message)

    def _render(self):
        if self._source:
            self.setPixmap(self._source.scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def resizeEvent(self, event):
        super().resizeEvent(event); self._render()

    def apply_responsive_metrics(self, metrics) -> None:
        self.setStyleSheet(
            "QLabel#LivePreview{"
            "background:qradialgradient(cx:0.48,cy:0.42,radius:0.76,"
            f"stop:0 #263542,stop:0.58 {COLORS.preview},stop:1 #070B10);"
            "color:#AEB8C3;border:1px solid #25313D;"
            f"border-radius:{SIZES.radius_panel + 2}px;"
            f"font-size:{metrics.body_font}px;padding:{metrics.content_margin}px;"
            "}"
        )
