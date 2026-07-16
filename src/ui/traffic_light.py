"""红绿灯结果展示控件"""

from PyQt5.QtWidgets import QWidget
from PyQt5.QtCore import Qt, QPointF
from PyQt5.QtGui import QPainter, QColor, QPen, QBrush, QRadialGradient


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
        painter.drawEllipse(
            cx - (outer_r + 15), cy - (outer_r + 15),
            (outer_r + 15) * 2, (outer_r + 15) * 2
        )

        # 主体圆
        gradient = QRadialGradient(
            QPointF(cx - 12, cy - 12), outer_r * 0.3,
            QPointF(cx, cy), outer_r
        )
        gradient.setColorAt(0.0, color.lighter(160))
        gradient.setColorAt(1.0, color.darker(120))
        painter.setBrush(gradient)
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(cx - outer_r, cy - outer_r, outer_r * 2, outer_r * 2)
