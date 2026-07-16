from dataclasses import dataclass
from enum import Enum

from PyQt5.QtWidgets import QFrame, QHBoxLayout, QLabel

from .tokens import COLORS, SIZES


class StatusState(str, Enum):
    UNKNOWN = "unknown"
    READY = "ready"
    WARNING = "warning"
    ERROR = "error"
    BUSY = "busy"


@dataclass(frozen=True)
class ComponentStatus:
    state: StatusState
    detail: str = ""


class SystemStatusBar(QFrame):
    COMPONENTS = (("database", "数据库"), ("model", "模型"), ("camera", "相机"), ("mcp", "MCP"), ("knowledge", "知识索引"))

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(SIZES.status_bar_height)
        self.setStyleSheet(f"background:#EEF2F5;border-top:1px solid {COLORS.border};")
        layout = QHBoxLayout(self); layout.setContentsMargins(12, 0, 12, 0); layout.setSpacing(18)
        self.labels = {}
        for key, title in self.COMPONENTS:
            label = QLabel(f"{title}  未检查"); label.setProperty("muted", True); layout.addWidget(label); self.labels[key] = label
        layout.addStretch()
        self.message = QLabel("就绪"); layout.addWidget(self.message)

    def set_status(self, component: str, state: StatusState, detail: str = ""):
        if component not in self.labels:
            raise KeyError(component)
        color = {StatusState.READY: COLORS.success, StatusState.WARNING: COLORS.warning, StatusState.ERROR: COLORS.danger, StatusState.BUSY: COLORS.primary, StatusState.UNKNOWN: COLORS.text_secondary}[state]
        title = dict(self.COMPONENTS)[component]
        self.labels[component].setText(f"{title}  {detail or state.value}")
        self.labels[component].setStyleSheet(f"color:{color};")

    def show_message(self, message: str):
        self.message.setText(message)
