from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QFrame, QGridLayout, QLabel, QVBoxLayout

from ui_system.tokens import COLORS


class ResultPanel(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(210); self.setMaximumWidth(320)
        self.setStyleSheet(f"ResultPanel{{background:white;border:1px solid {COLORS.border};}}")
        layout = QVBoxLayout(self); layout.setContentsMargins(16, 16, 16, 16); layout.setSpacing(12)
        title = QLabel("当前判定"); title.setStyleSheet("font-size:16px;font-weight:600"); layout.addWidget(title)
        self.verdict = QLabel(); self.verdict.setAlignment(Qt.AlignCenter); self.verdict.setMinimumHeight(86); layout.addWidget(self.verdict)
        grid = QGridLayout(); self.values = {}
        for row, (key, label) in enumerate((("confidence", "置信度"), ("time", "推理耗时"), ("record", "记录编号"), ("source", "输入来源"))):
            grid.addWidget(QLabel(label), row, 0); value = QLabel("—"); value.setAlignment(Qt.AlignRight); grid.addWidget(value, row, 1); self.values[key] = value
        layout.addLayout(grid)
        hint_title = QLabel("现场提示"); hint_title.setStyleSheet("font-weight:600"); layout.addWidget(hint_title)
        self.hint = QLabel("等待检测"); self.hint.setWordWrap(True); self.hint.setProperty("muted", True); layout.addWidget(self.hint)
        layout.addStretch(); self.clear()

    def clear(self, reason="等待检测"):
        self.state = "waiting"; self.verdict.setText("等待检测"); self.verdict.setStyleSheet(f"font-size:22px;font-weight:600;color:{COLORS.text_secondary};")
        for value in self.values.values(): value.setText("—")
        self.hint.setText(reason)

    def set_result(self, result: dict):
        label = result.get("label_text") or result.get("class_name") or "未知"
        passed = result.get("class_name") in {"standar1", "standard1"} or "合格" in label and "不合格" not in label
        self.state = "pass" if passed else "fail"
        color = COLORS.success if passed else COLORS.danger
        self.verdict.setText(label); self.verdict.setStyleSheet(f"font-size:22px;font-weight:600;color:{color};background:#F7F9FA;border:1px solid {color};")
        self.values["confidence"].setText(f"{float(result.get('confidence',0))*100:.1f}%")
        self.values["time"].setText(f"{float(result.get('inference_time_ms',0)):.1f} ms")
        self.values["record"].setText(str(result.get("record_id", "待保存")))
        self.values["source"].setText(str(result.get("source_mode", "图片")))
        self.hint.setText("继续当前工序" if passed else "请复核缝线位置并隔离该件")
