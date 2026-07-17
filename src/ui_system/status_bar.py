from dataclasses import dataclass
from enum import Enum

from PyQt5.QtWidgets import QFrame, QHBoxLayout, QLabel

from .tokens import COLORS, SIZES, SPACING
from .widgets.status_indicator import StatusIndicator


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
        self.setObjectName("SystemStatusBar")
        self.setFixedHeight(SIZES.status_bar_height)
        self.setStyleSheet(
            f"QFrame#SystemStatusBar{{background:{COLORS.surface_subtle};"
            f"border-top:1px solid {COLORS.separator};}}"
        )
        layout = QHBoxLayout(self)
        layout.setContentsMargins(SPACING.md, 0, SPACING.md, 0)
        layout.setSpacing(SPACING.lg)
        self.indicators = {}
        for key, title in self.COMPONENTS:
            indicator = StatusIndicator(title)
            layout.addWidget(indicator)
            self.indicators[key] = indicator
        self.labels = self.indicators
        layout.addStretch()
        self.message = QLabel("就绪")
        self.message.setProperty("muted", True)
        layout.addWidget(self.message)

    def set_status(self, component: str, state: StatusState, detail: str = ""):
        if component not in self.indicators:
            raise KeyError(component)
        fallback = {
            StatusState.READY: "就绪",
            StatusState.WARNING: "需注意",
            StatusState.ERROR: "异常",
            StatusState.BUSY: "处理中",
            StatusState.UNKNOWN: "未检查",
        }
        self.indicators[component].set_status(state.value, detail or fallback[state])

    def show_message(self, message: str):
        self.message.setText(message)

    def apply_responsive_metrics(self, metrics) -> None:
        self.setFixedHeight(max(SIZES.status_bar_height, metrics.control_height - 4))
