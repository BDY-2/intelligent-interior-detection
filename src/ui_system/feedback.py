from enum import Enum

from PyQt5.QtWidgets import QFrame, QLabel, QVBoxLayout

from .tokens import COLORS


class FeedbackLevel(str, Enum):
    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"


class InlineFeedback(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self); layout.setContentsMargins(10, 8, 10, 8); layout.setSpacing(2)
        self.title = QLabel(); self.title.setStyleSheet("font-weight:600"); layout.addWidget(self.title)
        self.detail = QLabel(); self.detail.setWordWrap(True); layout.addWidget(self.detail)
        self.hide()

    def set_message(self, level: FeedbackLevel, title: str, detail: str = "", recovery: str = ""):
        colors = {FeedbackLevel.INFO: COLORS.primary, FeedbackLevel.SUCCESS: COLORS.success, FeedbackLevel.WARNING: COLORS.warning, FeedbackLevel.ERROR: COLORS.danger}
        self.setStyleSheet(f"InlineFeedback{{background:white;border-left:3px solid {colors[level]};border-top:1px solid {COLORS.border};border-right:1px solid {COLORS.border};border-bottom:1px solid {COLORS.border};}}")
        self.title.setText(title)
        self.detail.setText("\n".join(part for part in (detail, recovery) if part))
        self.show()

    def clear(self):
        self.hide()
