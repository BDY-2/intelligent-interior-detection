from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QHBoxLayout, QLabel, QWidget

from ..tokens import COLORS, SPACING, TYPOGRAPHY


class StatusIndicator(QWidget):
    COLORS_BY_STATE = {
        "unknown": COLORS.text_tertiary,
        "ready": COLORS.success,
        "warning": COLORS.warning,
        "error": COLORS.danger,
        "busy": COLORS.primary,
    }

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.setProperty("state", "unknown")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(SPACING.xs)

        self.dot = QLabel()
        self.dot.setFixedSize(8, 8)
        layout.addWidget(self.dot, 0, Qt.AlignVCenter)

        self.title = QLabel(title)
        layout.addWidget(self.title)

        self.detail = QLabel("未检查")
        self.detail.setProperty("muted", True)
        detail_font = self.detail.font()
        detail_font.setPointSize(TYPOGRAPHY.caption)
        self.detail.setFont(detail_font)
        layout.addWidget(self.detail)
        self._paint_dot("unknown")

    def set_status(self, state: str, detail: str) -> None:
        if state not in self.COLORS_BY_STATE:
            raise ValueError(state)
        self.setProperty("state", state)
        self.detail.setText(detail)
        self._paint_dot(state)
        self.style().unpolish(self)
        self.style().polish(self)

    def _paint_dot(self, state: str) -> None:
        color = self.COLORS_BY_STATE[state]
        self.dot.setStyleSheet(f"background:{color};border-radius:4px;")
