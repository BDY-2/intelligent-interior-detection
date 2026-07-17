"""QPainter 柱状图"""

from PyQt5.QtWidgets import QWidget
from PyQt5.QtCore import Qt, QRectF
from PyQt5.QtGui import QPainter, QColor, QPen, QFont

from ui.charts.chart_style import EMPTY_DESCRIPTION, EMPTY_TITLE, chart_font, paint_empty_state
from ui_system.responsive import ResponsiveMetrics
from ui_system.tokens import COLORS


class BarChart(QWidget):
    """自定义柱状图，支持分组柱"""

    MARGIN_LEFT = 72
    MARGIN_RIGHT = 40
    MARGIN_TOP = 34
    MARGIN_BOTTOM = 80

    def __init__(self, parent=None):
        super().__init__(parent)
        self.empty_title = EMPTY_TITLE
        self.empty_description = EMPTY_DESCRIPTION
        self.title = ""
        self.categories = []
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

    def set_data(self, title: str, categories: list, series: list):
        self.title = title
        self.categories = categories
        self.series = series
        self.update()

    def paintEvent(self, event):
        if not self.categories or not self.series:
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
            font = chart_font(self.font(), self.section_font_size, QFont.DemiBold)
            painter.setFont(font)
            painter.drawText(QRectF(0, 4, w, 24), Qt.AlignCenter, self.title)

        all_values = []
        for _, vals, _ in self.series:
            all_values.extend(vals)
        y_max = max(all_values) if all_values else 1
        y_max = max(y_max, 1)
        if y_max <= 5:
            y_max = y_max + 1
        else:
            mag = 10 ** (len(str(int(y_max))) - 1)
            y_max = ((y_max // mag) + 1) * mag

        n_grid = 5
        painter.setPen(QPen(QColor("#f0f0f0"), 1))
        font_sm = chart_font(self.font(), self.caption_font_size)
        painter.setFont(font_sm)
        for i in range(n_grid + 1):
            y = chart_rect.top() + chart_rect.height() * i / n_grid
            painter.drawLine(int(chart_rect.left()), int(y), int(chart_rect.right()), int(y))
            val = y_max - (y_max * i / n_grid)
            painter.setPen(QColor(COLORS.text_secondary))
            painter.drawText(
                QRectF(chart_rect.left() - 66, y - 10, 60, 20),
                Qt.AlignRight | Qt.AlignVCenter,
                str(int(val))
            )
            painter.setPen(QPen(QColor("#f0f0f0"), 1))

        painter.setPen(QPen(QColor("#dcdde1"), 2))
        painter.drawLine(
            int(chart_rect.left()), int(chart_rect.bottom()),
            int(chart_rect.right()), int(chart_rect.bottom())
        )

        n_cats = len(self.categories)
        n_series = len(self.series)
        group_width = chart_rect.width() / n_cats
        bar_width = group_width / (n_series + 1) * 0.7
        gap = group_width / (n_series + 1) * 0.3 / n_series

        font_x = chart_font(self.font(), self.caption_font_size)
        painter.setFont(font_x)

        for ci, cat in enumerate(self.categories):
            group_left = chart_rect.left() + group_width * ci

            for si, (s_name, s_vals, s_color) in enumerate(self.series):
                val = s_vals[ci] if ci < len(s_vals) else 0
                bar_h = (val / y_max) * chart_rect.height() if y_max > 0 else 0
                bar_left = group_left + group_width * 0.1 + si * (bar_width + gap)
                bar_top = chart_rect.bottom() - bar_h

                painter.setBrush(QColor(s_color))
                painter.setPen(Qt.NoPen)
                painter.drawRoundedRect(
                    QRectF(bar_left, bar_top, bar_width, bar_h), 3, 3
                )

                if val > 0:
                    painter.setPen(QColor(COLORS.text))
                    painter.drawText(
                        QRectF(bar_left, bar_top - 18, bar_width, 16),
                        Qt.AlignCenter, str(int(val))
                    )

            painter.setPen(QColor(COLORS.text))
            label_rect = QRectF(
                group_left, chart_rect.bottom() + 6,
                group_width, 56
            )
            painter.drawText(label_rect, Qt.AlignCenter | Qt.TextWordWrap, cat)

        legend_x = chart_rect.right() - 200
        legend_y = 8
        painter.setFont(chart_font(self.font(), self.caption_font_size))
        for si, (s_name, _, s_color) in enumerate(self.series):
            lx = legend_x + si * 90
            painter.setBrush(QColor(s_color))
            painter.setPen(Qt.NoPen)
            painter.drawRect(int(lx), int(legend_y), 12, 12)
            painter.setPen(QColor(COLORS.text))
            painter.drawText(int(lx + 16), int(legend_y), 70, 16, Qt.AlignLeft, s_name)

        painter.end()
