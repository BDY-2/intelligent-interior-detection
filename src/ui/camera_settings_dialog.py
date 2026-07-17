from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QVBoxLayout,
)

from camera.camera_types import CameraSettings
from ui_system.tokens import SPACING, TYPOGRAPHY


class CameraSettingsDialog(QDialog):
    def __init__(self, settings=CameraSettings(), parent=None):
        super().__init__(parent)
        self.setWindowTitle("相机参数")
        self.setMinimumWidth(440)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(SPACING.xl, SPACING.xl, SPACING.xl, SPACING.lg)
        layout.setSpacing(SPACING.md)

        title = QLabel("采集参数")
        title_font = title.font()
        title_font.setPointSize(TYPOGRAPHY.section)
        title_font.setWeight(600)
        title.setFont(title_font)
        layout.addWidget(title)
        hint = QLabel("数值为 0 时由相机自动控制；实际可用范围由设备能力决定。")
        hint.setWordWrap(True)
        hint.setProperty("muted", True)
        layout.addWidget(hint)

        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        form.setHorizontalSpacing(SPACING.lg)
        form.setVerticalSpacing(SPACING.md)
        self.exposure = QDoubleSpinBox()
        self.exposure.setRange(0, 1_000_000)
        self.exposure.setValue(settings.exposure_us or 0)
        self.exposure.setSpecialValueText("自动")
        form.addRow("曝光时间 (μs)", self.exposure)
        self.gain = QDoubleSpinBox()
        self.gain.setRange(0, 48)
        self.gain.setValue(settings.gain_db or 0)
        self.gain.setSpecialValueText("自动")
        form.addRow("增益 (dB)", self.gain)
        self.trigger = QComboBox()
        self.trigger.addItem("连续采集", "continuous")
        self.trigger.addItem("软件触发", "software")
        form.addRow("触发模式", self.trigger)
        layout.addLayout(form)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Save).setText("保存设置")
        buttons.button(QDialogButtonBox.Save).setProperty("variant", "primary")
        buttons.button(QDialogButtonBox.Cancel).setProperty("variant", "secondary")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def settings(self):
        return CameraSettings(exposure_us=self.exposure.value() or None, gain_db=self.gain.value() or None, trigger_mode=self.trigger.currentData())
