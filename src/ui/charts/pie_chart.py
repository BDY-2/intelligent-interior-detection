"""QPainter 饼图"""

import math
from PyQt5.QtWidgets import QWidget
from PyQt5.QtCore import Qt, QRectF, QPointF
from PyQt5.QtGui import (
    QPainter, QColor, QPen, QFont, QPainterPath
)

from ui.charts.chart_style import EMPTY_DESCRIPTION, EMPTY_TITLE, chart_font, paint_empty_state
from ui_system.responsive import ResponsiveMetrics
from ui_system.tokens import COLORS


class PieChart(QWidget):
    """自定义饼图"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.empty_title = EMPTY_TITLE
        self.empty_description = EMPTY_DESCRIPTION
        self.title = ""
        self.slices = []
        self.body_font_size = 15
        self.caption_font_size = 13
        self.section_font_size = 17
        self.setMinimumSize(300, 250)

    def apply_responsive_metrics(self, metrics: ResponsiveMetrics) -> None:
        self.body_font_size = metrics.body_font
        self.caption_font_size = metrics.caption_font
        self.section_font_size = metrics.section_font
        self.update()

    def set_data(self, title: str, slices: list):
        self.title = title
        self.slices = slices
        self.update()

    def paintEvent(self, event):
        total = sum(s[1] for s in self.slices)
        if total == 0 or not self.slices:
            painter = QPainter(self)
            paint_empty_state(
                painter, QRectF(self.rect()), self.font(),
                self.body_font_size, self.section_font_size,
            )
            painter.end()
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()
        painter.fillRect(self.rect(), QColor(COLORS.surface_raised))

        if self.title:
            painter.setPen(QColor(COLORS.text))
            painter.setFont(chart_font(self.font(), self.section_font_size, QFont.DemiBold))
            painter.drawText(QRectF(0, 4, w, 24), Qt.AlignCenter, self.title)

        pie_size = min(w - 40, h - 60) * 0.65
        pie_x = (w - pie_size) / 2 - 30
        pie_y = (h - pie_size) / 2 + 10
        pie_rect = QRectF(pie_x, pie_y, pie_size, pie_size)

        start_angle = 90
        for name, value, color in self.slices:
            if value == 0:
                continue
            span = (value / total) * 360 * 16

            painter.setBrush(QColor(color))
            painter.setPen(QPen(Qt.white, 2))
            painter.drawPie(pie_rect, int(start_angle), int(span))

            pct = value / total * 100
            if pct >= 5:
                mid_angle_deg = start_angle / 16 + span / 32
                mid_angle_rad = math.radians(mid_angle_deg)
                label_r = pie_size / 2 * 0.6
                cx = pie_rect.center().x() + label_r * math.cos(mid_angle_rad)
                cy = pie_rect.center().y() - label_r * math.sin(mid_angle_rad)

                painter.setPen(QColor("#ffffff"))
                painter.setFont(chart_font(self.font(), self.caption_font_size, QFont.DemiBold))
                painter.drawText(
                    QRectF(cx - 30, cy - 12, 60, 24),
                    Qt.AlignCenter,
                    f"{pct:.1f}%"
                )

            start_angle += span

        legend_x = pie_rect.right() + 20
        legend_y = pie_rect.top() + 10
        painter.setFont(chart_font(self.font(), self.caption_font_size))
        for i, (name, value, color) in enumerate(self.slices):
            ly = legend_y + i * 32
            painter.setBrush(QColor(color))
            painter.setPen(Qt.NoPen)
            painter.drawRect(int(legend_x), int(ly), 16, 16)
            painter.setPen(QColor(COLORS.text))
            pct = value / total * 100 if total > 0 else 0
            painter.drawText(
                int(legend_x + 22), int(ly), 150, 20,
                Qt.AlignLeft,
                f"{name}: {value} ({pct:.1f}%)"
            )

        painter.end()
