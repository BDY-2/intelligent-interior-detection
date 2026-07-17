"""QPainter 折线图"""

from PyQt5.QtWidgets import QWidget
from PyQt5.QtCore import Qt, QRectF, QPointF
from PyQt5.QtGui import (
    QPainter, QColor, QPen, QFont, QPainterPath
)

from ui.charts.chart_style import EMPTY_DESCRIPTION, EMPTY_TITLE, chart_font, paint_empty_state
from ui_system.responsive import ResponsiveMetrics
from ui_system.tokens import COLORS


class LineChart(QWidget):
    """自定义折线图，支持多条线"""

    MARGIN_LEFT = 72
    MARGIN_RIGHT = 40
    MARGIN_TOP = 34
    MARGIN_BOTTOM = 80

    def __init__(self, parent=None):
        super().__init__(parent)
        self.empty_title = EMPTY_TITLE
        self.empty_description = EMPTY_DESCRIPTION
        self.title = ""
        self.x_labels = []
        self.series = []
        self.body_font_size = 15
        self.caption_font_size = 13
        self.section_font_size = 17
        self.setMinimumSize(350, 250)

    def apply_responsive_metrics(self, metrics: ResponsiveMetrics) -> None:
        self.body_font_size = metrics.body_font
        self.caption_font_size = metrics.caption_font
        self.section_font_size = metrics.section_font
        self.update()

    def set_data(self, title: str, x_labels: list, series: list):
        self.title = title
        self.x_labels = x_labels
        self.series = series
        self.update()

    def paintEvent(self, event):
        if not self.x_labels or not self.series:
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
        chart_rect = QRectF(
            self.MARGIN_LEFT, self.MARGIN_TOP,
            w - self.MARGIN_LEFT - self.MARGIN_RIGHT,
            h - self.MARGIN_TOP - self.MARGIN_BOTTOM
        )

        painter.fillRect(self.rect(), QColor(COLORS.surface_raised))

        if self.title:
            painter.setPen(QColor(COLORS.text))
            painter.setFont(chart_font(self.font(), self.section_font_size, QFont.DemiBold))
            painter.drawText(QRectF(0, 4, w, 24), Qt.AlignCenter, self.title)

        all_values = []
        for _, vals, _ in self.series:
            all_values.extend(vals)
        y_min = min(all_values) if all_values else 0
        y_max = max(all_values) if all_values else 100
        if y_max == y_min:
            y_max = y_min + 10
        padding = (y_max - y_min) * 0.1
        y_min = max(0, y_min - padding)
        y_max = y_max + padding

        n_grid = 5
        painter.setPen(QPen(QColor("#f0f0f0"), 1))
        painter.setFont(chart_font(self.font(), self.caption_font_size))
        for i in range(n_grid + 1):
            y = chart_rect.top() + chart_rect.height() * i / n_grid
            painter.drawLine(int(chart_rect.left()), int(y), int(chart_rect.right()), int(y))
            val = y_max - (y_max - y_min) * i / n_grid
            painter.setPen(QColor(COLORS.text_secondary))
            painter.drawText(
                QRectF(chart_rect.left() - 66, y - 10, 60, 20),
                Qt.AlignRight | Qt.AlignVCenter,
                f"{val:.1f}"
            )
            painter.setPen(QPen(QColor("#f0f0f0"), 1))

        painter.setPen(QPen(QColor("#dcdde1"), 2))
        painter.drawLine(
            int(chart_rect.left()), int(chart_rect.bottom()),
            int(chart_rect.right()), int(chart_rect.bottom())
        )
        painter.drawLine(
            int(chart_rect.left()), int(chart_rect.top()),
            int(chart_rect.left()), int(chart_rect.bottom())
        )

        n_points = len(self.x_labels)
        point_spacing = chart_rect.width() / (n_points - 1) if n_points > 1 else 0

        def point_x(index: int) -> float:
            if n_points == 1:
                return chart_rect.center().x()
            return chart_rect.left() + point_spacing * index

        for s_name, s_vals, s_color in self.series:
            color = QColor(s_color)
            pen = QPen(color, 2.5)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)

            path = QPainterPath()
            first = True

            for pi in range(min(len(s_vals), n_points)):
                x = point_x(pi)
                y_ratio = (s_vals[pi] - y_min) / (y_max - y_min) if y_max > y_min else 0.5
                y = chart_rect.bottom() - y_ratio * chart_rect.height()

                if first:
                    path.moveTo(x, y)
                    first = False
                else:
                    path.lineTo(x, y)

            painter.drawPath(path)

            painter.setBrush(color.lighter(120))
            painter.setPen(QPen(color.darker(120), 1.5))
            for pi in range(min(len(s_vals), n_points)):
                x = point_x(pi)
                y_ratio = (s_vals[pi] - y_min) / (y_max - y_min) if y_max > y_min else 0.5
                y = chart_rect.bottom() - y_ratio * chart_rect.height()
                painter.drawEllipse(QPointF(x, y), 4, 4)

        painter.setPen(QColor(COLORS.text))
        painter.setFont(chart_font(self.font(), self.caption_font_size))
        for pi, label in enumerate(self.x_labels):
            x = point_x(pi)
            painter.save()
            painter.translate(int(x), int(chart_rect.bottom() + 6))
            painter.rotate(-45)
            painter.drawText(QRectF(-40, 0, 80, 16), Qt.AlignRight, label)
            painter.restore()

        legend_x = chart_rect.right() - 200
        legend_y = 8
        painter.setFont(chart_font(self.font(), self.caption_font_size))
        for si, (s_name, _, s_color) in enumerate(self.series):
            lx = legend_x + si * 90
            painter.setPen(QPen(QColor(s_color), 2.5))
            painter.setBrush(QColor(s_color))
            painter.drawLine(int(lx), int(legend_y + 6), int(lx + 16), int(legend_y + 6))
            painter.drawEllipse(QPointF(lx + 8, legend_y + 6), 3, 3)
            painter.setPen(QColor(COLORS.text))
            painter.drawText(int(lx + 20), int(legend_y), 70, 16, Qt.AlignLeft, s_name)

        painter.end()
