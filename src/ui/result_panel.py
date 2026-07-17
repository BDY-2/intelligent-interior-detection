from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QVBoxLayout

from ui_system.effects import apply_soft_shadow
from ui_system.icons import icon
from ui_system.responsive import STANDARD_METRICS, ResponsiveMetrics
from ui_system.tokens import COLORS, SIZES, SPACING


class ResultPanel(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("ResultPanel")
        self.setProperty("state", "waiting")
        self.setProperty("panel", True)
        self._metrics = STANDARD_METRICS
        self._build()
        self.apply_responsive_metrics(self._metrics)
        apply_soft_shadow(self, blur_radius=24, y_offset=6, alpha=24)
        self.clear()

    def _build(self) -> None:
        self.root_layout = QVBoxLayout(self)
        self.root_layout.setContentsMargins(
            SPACING.lg, SPACING.lg, SPACING.lg, SPACING.lg
        )
        self.root_layout.setSpacing(SPACING.md)

        header = QHBoxLayout()
        title = QLabel("检测结果")
        title.setProperty("role", "sectionTitle")
        header.addWidget(title)
        header.addStretch()
        self.state_pill = QLabel("等待中")
        self.state_pill.setObjectName("ResultStatePill")
        self.state_pill.setAlignment(Qt.AlignCenter)
        header.addWidget(self.state_pill)
        self.root_layout.addLayout(header)

        self.verdict_card = QFrame()
        self.verdict_card.setObjectName("VerdictCard")
        verdict_layout = QVBoxLayout(self.verdict_card)
        verdict_layout.setContentsMargins(
            SPACING.md, SPACING.lg, SPACING.md, SPACING.lg
        )
        verdict_layout.setSpacing(SPACING.sm)
        verdict_caption = QLabel("当前判定")
        verdict_caption.setAlignment(Qt.AlignCenter)
        verdict_caption.setProperty("muted", True)
        verdict_layout.addWidget(verdict_caption)
        self.verdict_icon = QLabel()
        self.verdict_icon.setAlignment(Qt.AlignCenter)
        verdict_layout.addWidget(self.verdict_icon)
        self.verdict = QLabel()
        self.verdict.setProperty("role", "verdict")
        self.verdict.setAlignment(Qt.AlignCenter)
        self.verdict.setWordWrap(True)
        verdict_layout.addWidget(self.verdict)
        self.root_layout.addWidget(self.verdict_card)

        detail_title = QLabel("本次检测")
        detail_title.setProperty("role", "caption")
        self.root_layout.addWidget(detail_title)
        grid = QGridLayout()
        grid.setHorizontalSpacing(SPACING.md)
        grid.setVerticalSpacing(SPACING.sm)
        self.values = {}
        for row, (key, label) in enumerate(
            (
                ("confidence", "置信度"),
                ("time", "推理耗时"),
                ("record", "记录编号"),
                ("source", "输入来源"),
            )
        ):
            name = QLabel(label)
            name.setProperty("muted", True)
            grid.addWidget(name, row, 0)
            value = QLabel("—")
            value.setAlignment(Qt.AlignRight)
            grid.addWidget(value, row, 1)
            self.values[key] = value
        self.root_layout.addLayout(grid)

        self.hint_box = QFrame()
        self.hint_box.setObjectName("ResultHintBox")
        hint_layout = QVBoxLayout(self.hint_box)
        hint_layout.setContentsMargins(SPACING.md, SPACING.sm, SPACING.md, SPACING.sm)
        hint_layout.setSpacing(SPACING.xs)
        hint_title = QLabel("现场提示")
        hint_title.setProperty("role", "caption")
        hint_layout.addWidget(hint_title)
        self.hint = QLabel("等待检测")
        self.hint.setWordWrap(True)
        self.hint.setProperty("muted", True)
        hint_layout.addWidget(self.hint)
        self.root_layout.addWidget(self.hint_box)
        self.root_layout.addStretch()

    def apply_responsive_metrics(self, metrics: ResponsiveMetrics) -> None:
        self._metrics = metrics
        self.setFixedWidth(metrics.result_panel_width)
        margin = max(SPACING.md, metrics.content_gap)
        self.root_layout.setContentsMargins(margin, margin, margin, margin)
        self.root_layout.setSpacing(metrics.content_gap)
        self.setStyleSheet(
            f"QFrame#ResultPanel{{background:{COLORS.surface};border:1px solid #E2E6EA;"
            f"border-radius:{SIZES.radius_panel + 2}px;}}"
            f"QLabel#ResultStatePill{{color:{COLORS.text_secondary};background:#EEF1F4;"
            "border:0;border-radius:10px;padding:4px 8px;}"
            f"QFrame#ResultHintBox{{background:{COLORS.surface_subtle};border:0;"
            f"border-radius:{SIZES.radius_control}px;}}"
        )

    def clear(self, reason="等待检测"):
        self._set_state("waiting", "info", COLORS.text_secondary, "等待中")
        self.verdict.setText("等待检测")
        for value in self.values.values():
            value.setText("—")
        self.hint.setText(reason)

    def set_result(self, result: dict):
        label = result.get("label_text") or result.get("class_name") or "未知"
        passed = result.get("class_name") in {"standar1", "standard1"} or (
            "合格" in label and "不合格" not in label
        )
        color = COLORS.success if passed else COLORS.danger
        self._set_state(
            "pass" if passed else "fail",
            "check" if passed else "close",
            color,
            "已完成",
        )
        self.verdict.setText(label)
        self.values["confidence"].setText(
            f"{float(result.get('confidence', 0)) * 100:.1f}%"
        )
        self.values["time"].setText(
            f"{float(result.get('inference_time_ms', 0)):.1f} ms"
        )
        self.values["record"].setText(str(result.get("record_id", "待保存")))
        self.values["source"].setText(str(result.get("source_mode", "图片")))
        self.hint.setText(
            "继续当前工序" if passed else "请复核缝线位置并隔离该件"
        )

    def _set_state(
        self, state: str, icon_name: str, color: str, status_text: str
    ) -> None:
        self.state = state
        self.setProperty("state", state)
        self.state_pill.setText(status_text)
        self.verdict_icon.setPixmap(icon(icon_name, color).pixmap(30, 30))
        self.verdict.setStyleSheet(f"color:{color};background:transparent;border:0;")
        background = {
            "pass": "#EEF7F2",
            "fail": "#FCEFF0",
            "waiting": "#F0F2F5",
        }[state]
        self.verdict_card.setStyleSheet(
            f"QFrame#VerdictCard{{background:{background};border:1px solid {color};"
            f"border-radius:{SIZES.radius_control + 3}px;}}"
        )
        self.style().unpolish(self)
        self.style().polish(self)
