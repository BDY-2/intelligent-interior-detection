from PyQt5.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PyQt5.QtCore import Qt

from .tokens import COLORS


NAMES = {"detection", "data", "statistics", "users", "ai", "knowledge", "camera", "image", "settings", "logout", "refresh", "export", "warning", "check", "close", "info", "chevron"}


def icon(name: str, color: str = COLORS.text_secondary) -> QIcon:
    if name not in NAMES:
        raise KeyError(name)
    pixmap = QPixmap(20, 20)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(QColor(color), 1.8))
    if name in {"detection", "camera", "image"}:
        painter.drawRect(3, 5, 14, 10)
        painter.drawEllipse(7, 6, 6, 6)
    elif name in {"data", "knowledge"}:
        painter.drawRect(4, 3, 12, 14)
        painter.drawLine(7, 7, 13, 7); painter.drawLine(7, 11, 13, 11)
    elif name == "statistics":
        painter.drawLine(4, 16, 4, 10); painter.drawLine(9, 16, 9, 6); painter.drawLine(14, 16, 14, 3)
    elif name == "users":
        painter.drawEllipse(6, 3, 8, 8); painter.drawArc(3, 10, 14, 8, 0, 180 * 16)
    elif name == "ai":
        painter.drawRect(4, 5, 12, 10); painter.drawEllipse(7, 8, 2, 2); painter.drawEllipse(11, 8, 2, 2)
    elif name == "check":
        painter.drawLine(4, 10, 8, 14); painter.drawLine(8, 14, 16, 5)
    elif name == "close":
        painter.drawLine(5, 5, 15, 15); painter.drawLine(15, 5, 5, 15)
    elif name == "chevron":
        painter.drawLine(7, 5, 12, 10); painter.drawLine(12, 10, 7, 15)
    elif name == "info":
        painter.drawEllipse(4, 4, 12, 12); painter.drawPoint(10, 7); painter.drawLine(10, 9, 10, 14)
    else:
        painter.drawEllipse(4, 4, 12, 12); painter.drawLine(7, 10, 13, 10)
    painter.end()
    return QIcon(pixmap)
