from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QFrame, QHBoxLayout, QLabel

from ..tokens import COLORS, SPACING


class StatusIndicator(QFrame):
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
        self.setAccessibleName(title)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 3, 8, 3)
        layout.setSpacing(SPACING.xs)

        self.dot = QLabel()
        self.dot.setFixedSize(8, 8)
        layout.addWidget(self.dot, 0, Qt.AlignVCenter)

        self.title = QLabel(title)
        self.title.setProperty("statusTitle", True)
        layout.addWidget(self.title)

        self.detail = QLabel("未检查")
        self.detail.setProperty("statusDetail", True)
        self.detail.setProperty("muted", True)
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
