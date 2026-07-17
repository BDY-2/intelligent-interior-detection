from PyQt5.QtCore import Qt, QRectF
from PyQt5.QtGui import QColor, QFont, QPainter

from ui_system.tokens import COLORS, TYPOGRAPHY


EMPTY_TITLE = "暂无统计数据"
EMPTY_DESCRIPTION = "完成检测后，这里将显示趋势与分布"


def paint_empty_state(painter: QPainter, rect: QRectF) -> None:
    painter.fillRect(rect, QColor(COLORS.surface))
    center_y = rect.center().y()
    title_font = QFont()
    title_font.setPointSize(TYPOGRAPHY.section)
    title_font.setWeight(600)
    painter.setFont(title_font)
    painter.setPen(QColor(COLORS.text))
    painter.drawText(
        QRectF(rect.left(), center_y - 28, rect.width(), 24),
        Qt.AlignCenter,
        EMPTY_TITLE,
    )
    detail_font = QFont()
    detail_font.setPointSize(TYPOGRAPHY.body)
    painter.setFont(detail_font)
    painter.setPen(QColor(COLORS.text_secondary))
    painter.drawText(
        QRectF(rect.left(), center_y + 2, rect.width(), 24),
        Qt.AlignCenter,
        EMPTY_DESCRIPTION,
    )
