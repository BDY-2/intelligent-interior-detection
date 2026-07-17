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
        self.setObjectName("InlineFeedback")
        self.setProperty("level", "info")
        layout = QVBoxLayout(self); layout.setContentsMargins(10, 8, 10, 8); layout.setSpacing(2)
        self.title = QLabel(); self.title.setStyleSheet("font-weight:600"); layout.addWidget(self.title)
        self.detail = QLabel(); self.detail.setWordWrap(True); layout.addWidget(self.detail)
        self.recovery = QLabel(); self.recovery.setWordWrap(True); self.recovery.setProperty("muted", True); layout.addWidget(self.recovery)
        self.hide()

    def set_message(self, level: FeedbackLevel, title: str, detail: str = "", recovery: str = ""):
        colors = {FeedbackLevel.INFO: COLORS.primary, FeedbackLevel.SUCCESS: COLORS.success, FeedbackLevel.WARNING: COLORS.warning, FeedbackLevel.ERROR: COLORS.danger}
        backgrounds = {FeedbackLevel.INFO: "#F1F6FC", FeedbackLevel.SUCCESS: "#F0F7F3", FeedbackLevel.WARNING: "#FBF5EC", FeedbackLevel.ERROR: "#FBF1F2"}
        self.setProperty("level", level.value)
        self.setStyleSheet(f"QFrame#InlineFeedback{{background:{backgrounds[level]};border-left:3px solid {colors[level]};border-top:1px solid {COLORS.separator};border-right:1px solid {COLORS.separator};border-bottom:1px solid {COLORS.separator};border-radius:6px;}}")
        self.title.setText(title)
        self.detail.setText(detail)
        self.detail.setVisible(bool(detail))
        self.recovery.setText(recovery)
        self.recovery.setVisible(bool(recovery))
        self.show()

    def clear(self):
        self.title.clear()
        self.detail.clear()
        self.recovery.clear()
        self.hide()
