from PyQt5.QtCore import Qt, QRectF
from PyQt5.QtGui import QColor, QFont, QPainter

from ui_system.tokens import COLORS


EMPTY_TITLE = "暂无统计数据"
EMPTY_DESCRIPTION = "完成检测后，这里将显示趋势与分布"


def chart_font(base_font: QFont, pixel_size: int, weight: int = QFont.Normal) -> QFont:
    font = QFont(base_font)
    font.setPixelSize(pixel_size)
    font.setWeight(weight)
    return font


def paint_empty_state(
    painter: QPainter,
    rect: QRectF,
    base_font: QFont,
    body_size: int,
    section_size: int,
) -> None:
    painter.fillRect(rect, QColor(COLORS.surface))
    center_y = rect.center().y()
    title_font = chart_font(base_font, section_size, QFont.DemiBold)
    painter.setFont(title_font)
    painter.setPen(QColor(COLORS.text))
    painter.drawText(
        QRectF(rect.left(), center_y - 28, rect.width(), 24),
        Qt.AlignCenter,
        EMPTY_TITLE,
    )
    detail_font = chart_font(base_font, body_size)
    painter.setFont(detail_font)
    painter.setPen(QColor(COLORS.text_secondary))
    painter.drawText(
        QRectF(rect.left(), center_y + 2, rect.width(), 24),
        Qt.AlignCenter,
        EMPTY_DESCRIPTION,
    )
