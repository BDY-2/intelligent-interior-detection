from dataclasses import dataclass
from enum import Enum

from PyQt5.QtCore import Qt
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
    COMPONENTS = (
        ("database", "数据库"),
        ("model", "模型"),
        ("camera", "相机"),
        ("mcp", "MCP"),
        ("knowledge", "知识索引"),
    )

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("SystemStatusBar")
        self.setFixedHeight(SIZES.status_bar_height)
        outer = QHBoxLayout(self)
        outer.setContentsMargins(SPACING.md, 5, SPACING.md, 7)
        outer.setSpacing(0)

        self.rail = QFrame()
        self.rail.setObjectName("SystemStatusRail")
        rail_layout = QHBoxLayout(self.rail)
        rail_layout.setContentsMargins(SPACING.sm, 3, SPACING.sm, 3)
        rail_layout.setSpacing(SPACING.xs)

        self.health_mark = QLabel("i")
        self.health_mark.setObjectName("SystemHealthMark")
        self.health_mark.setAlignment(Qt.AlignCenter)
        self.health_mark.setFixedSize(26, 26)
        rail_layout.addWidget(self.health_mark)
        self.health_title = QLabel("系统状态")
        self.health_title.setObjectName("SystemHealthTitle")
        rail_layout.addWidget(self.health_title)

        divider = QFrame()
        divider.setObjectName("SystemStatusDivider")
        divider.setFixedWidth(1)
        divider.setFixedHeight(22)
        rail_layout.addWidget(divider)

        self.indicators = {}
        self._states = {}
        for key, title in self.COMPONENTS:
            indicator = StatusIndicator(title)
            indicator.setObjectName("SystemStatusChip")
            rail_layout.addWidget(indicator)
            self.indicators[key] = indicator
            self._states[key] = StatusState.UNKNOWN
        self.labels = self.indicators
        rail_layout.addStretch()

        self.message = QLabel("就绪")
        self.message.setObjectName("SystemStatusMessage")
        self.message.setAlignment(Qt.AlignCenter)
        rail_layout.addWidget(self.message)
        outer.addWidget(self.rail)

        self.setStyleSheet(
            f"""
            QFrame#SystemStatusBar {{ background: transparent; border: 0; }}
            QFrame#SystemStatusRail {{
                background: rgba(255,255,255,224); border: 1px solid #DCE1E6;
                border-radius: 12px;
            }}
            QLabel#SystemHealthMark {{
                color: white; background: {COLORS.primary}; border-radius: 8px;
                font-weight: 700;
            }}
            QLabel#SystemHealthTitle {{ color: #34404C; font-weight: 600; padding: 0 4px 0 2px; }}
            QFrame#SystemStatusDivider {{ background: #D9DEE4; border: 0; margin: 0 5px; }}
            QFrame#SystemStatusChip {{
                background: #F2F4F7; border: 1px solid transparent; border-radius: 9px;
            }}
            QFrame#SystemStatusChip[state='ready'] {{ background: #ECF6F0; border-color: #D9EDE1; }}
            QFrame#SystemStatusChip[state='busy'] {{ background: #EAF3FD; border-color: #D4E7FB; }}
            QFrame#SystemStatusChip[state='warning'] {{ background: #FFF5E2; border-color: #F5E5C2; }}
            QFrame#SystemStatusChip[state='error'] {{ background: #FCEDEF; border-color: #F3D7DB; }}
            QFrame#SystemStatusChip QLabel {{ background: transparent; border: 0; }}
            QLabel#SystemStatusMessage {{
                color: {COLORS.text_secondary}; background: #EEF1F4;
                border-radius: 8px; padding: 4px 10px;
            }}
            """
        )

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
        self._states[component] = state
        self.indicators[component].set_status(state.value, detail or fallback[state])
        self._update_health_summary()

    def _update_health_summary(self) -> None:
        states = set(self._states.values())
        if StatusState.ERROR in states:
            color, symbol, tooltip = COLORS.danger, "×", "存在异常组件"
        elif StatusState.WARNING in states:
            color, symbol, tooltip = COLORS.warning, "!", "存在需要关注的组件"
        elif StatusState.BUSY in states:
            color, symbol, tooltip = COLORS.primary, "…", "系统正在处理"
        elif states == {StatusState.READY}:
            color, symbol, tooltip = COLORS.success, "✓", "全部组件就绪"
        else:
            color, symbol, tooltip = COLORS.primary, "i", "系统状态"
        self.health_mark.setText(symbol)
        self.health_mark.setStyleSheet(
            f"color:white;background:{color};border-radius:8px;font-weight:700;"
        )
        self.health_mark.setToolTip(tooltip)

    def show_message(self, message: str):
        self.message.setText(message)

    def apply_responsive_metrics(self, metrics) -> None:
        self.setFixedHeight(max(56, metrics.control_height + 16))
