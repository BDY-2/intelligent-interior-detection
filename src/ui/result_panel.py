from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QVBoxLayout

from ui_system.icons import icon
from ui_system.tokens import COLORS, SIZES, SPACING, TYPOGRAPHY


class ResultPanel(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("ResultPanel")
        self.setMinimumWidth(232)
        self.setMaximumWidth(300)
        self.setProperty("state", "waiting")
        self.setStyleSheet(
            f"QFrame#ResultPanel{{background:{COLORS.surface};border:1px solid {COLORS.separator};"
            f"border-radius:{SIZES.radius_panel}px;}}"
            f"QFrame#VerdictCard{{background:{COLORS.surface_subtle};border:1px solid {COLORS.separator};"
            f"border-radius:{SIZES.radius_control}px;}}"
        )
        layout = QVBoxLayout(self)
        layout.setContentsMargins(SPACING.lg, SPACING.lg, SPACING.lg, SPACING.lg)
        layout.setSpacing(SPACING.md)
        title = QLabel("当前判定")
        title_font = title.font()
        title_font.setPointSize(TYPOGRAPHY.section)
        title_font.setWeight(600)
        title.setFont(title_font)
        layout.addWidget(title)

        self.verdict_card = QFrame()
        self.verdict_card.setObjectName("VerdictCard")
        verdict_layout = QVBoxLayout(self.verdict_card)
        verdict_layout.setContentsMargins(SPACING.md, SPACING.lg, SPACING.md, SPACING.lg)
        verdict_layout.setSpacing(SPACING.sm)
        self.verdict_icon = QLabel()
        self.verdict_icon.setAlignment(Qt.AlignCenter)
        verdict_layout.addWidget(self.verdict_icon)
        self.verdict = QLabel()
        self.verdict.setAlignment(Qt.AlignCenter)
        verdict_font = self.verdict.font()
        verdict_font.setPointSize(TYPOGRAPHY.verdict)
        verdict_font.setWeight(600)
        self.verdict.setFont(verdict_font)
        verdict_layout.addWidget(self.verdict)
        layout.addWidget(self.verdict_card)

        grid = QGridLayout()
        grid.setHorizontalSpacing(SPACING.md)
        grid.setVerticalSpacing(SPACING.sm)
        self.values = {}
        for row, (key, label) in enumerate((("confidence", "置信度"), ("time", "推理耗时"), ("record", "记录编号"), ("source", "输入来源"))):
            name = QLabel(label)
            name.setProperty("muted", True)
            grid.addWidget(name, row, 0)
            value = QLabel("—")
            value.setAlignment(Qt.AlignRight)
            grid.addWidget(value, row, 1)
            self.values[key] = value
        layout.addLayout(grid)
        hint_title = QLabel("现场提示")
        hint_title.setStyleSheet("font-weight:600")
        layout.addWidget(hint_title)
        self.hint = QLabel("等待检测")
        self.hint.setWordWrap(True)
        self.hint.setProperty("muted", True)
        layout.addWidget(self.hint)
        layout.addStretch()
        self.clear()

    def clear(self, reason="等待检测"):
        self._set_state("waiting", "info", COLORS.text_secondary)
        self.verdict.setText("等待检测")
        for value in self.values.values():
            value.setText("—")
        self.hint.setText(reason)

    def set_result(self, result: dict):
        label = result.get("label_text") or result.get("class_name") or "未知"
        passed = result.get("class_name") in {"standar1", "standard1"} or "合格" in label and "不合格" not in label
        color = COLORS.success if passed else COLORS.danger
        self._set_state("pass" if passed else "fail", "check" if passed else "close", color)
        self.verdict.setText(label)
        self.values["confidence"].setText(f"{float(result.get('confidence',0))*100:.1f}%")
        self.values["time"].setText(f"{float(result.get('inference_time_ms',0)):.1f} ms")
        self.values["record"].setText(str(result.get("record_id", "待保存")))
        self.values["source"].setText(str(result.get("source_mode", "图片")))
        self.hint.setText("继续当前工序" if passed else "请复核缝线位置并隔离该件")

    def _set_state(self, state: str, icon_name: str, color: str) -> None:
        self.state = state
        self.setProperty("state", state)
        self.verdict_icon.setPixmap(icon(icon_name, color).pixmap(28, 28))
        self.verdict.setStyleSheet(f"color:{color};background:transparent;border:0;")
        self.verdict_card.setStyleSheet(
            f"QFrame#VerdictCard{{background:{COLORS.surface_subtle};border:1px solid {color};"
            f"border-radius:{SIZES.radius_control}px;}}"
        )
        self.style().unpolish(self)
        self.style().polish(self)
