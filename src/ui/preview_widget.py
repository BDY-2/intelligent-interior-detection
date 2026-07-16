from __future__ import annotations

import numpy as np
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QImage, QPixmap
from PyQt5.QtWidgets import QLabel

from ui_system.tokens import COLORS


class PreviewWidget(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumSize(480, 320)
        self.setStyleSheet(f"background:{COLORS.preview};color:#AAB4BD;border:1px solid #2D3944;")
        self._source: QPixmap | None = None
        self.source_size = (0, 0)
        self.setText("请选择图片或连接相机")

    def set_frame(self, image: np.ndarray, overlays=None):
        if image.ndim != 3 or image.shape[2] != 3:
            raise ValueError("Preview requires BGR image")
        height, width = image.shape[:2]
        rgb = np.ascontiguousarray(image[:, :, ::-1])
        qimage = QImage(rgb.data, width, height, rgb.strides[0], QImage.Format_RGB888).copy()
        self._source = QPixmap.fromImage(qimage)
        self.source_size = (width, height)
        self._render()

    def clear_frame(self, message="请选择图片或连接相机"):
        self._source = None; self.source_size = (0, 0); self.clear(); self.setText(message)

    def _render(self):
        if self._source:
            self.setPixmap(self._source.scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def resizeEvent(self, event):
        super().resizeEvent(event); self._render()
