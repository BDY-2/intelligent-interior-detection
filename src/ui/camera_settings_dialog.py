from PyQt5.QtWidgets import QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout

from camera.camera_types import CameraSettings


class CameraSettingsDialog(QDialog):
    def __init__(self, settings=CameraSettings(), parent=None):
        super().__init__(parent); self.setWindowTitle("相机参数"); layout = QFormLayout(self)
        self.exposure = QDoubleSpinBox(); self.exposure.setRange(0, 1_000_000); self.exposure.setValue(settings.exposure_us or 0); layout.addRow("曝光时间 (μs)", self.exposure)
        self.gain = QDoubleSpinBox(); self.gain.setRange(0, 48); self.gain.setValue(settings.gain_db or 0); layout.addRow("增益 (dB)", self.gain)
        self.trigger = QComboBox(); self.trigger.addItem("连续采集", "continuous"); self.trigger.addItem("软件触发", "software"); layout.addRow("触发模式", self.trigger)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel); buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject); layout.addRow(buttons)

    def settings(self):
        return CameraSettings(exposure_us=self.exposure.value() or None, gain_db=self.gain.value() or None, trigger_mode=self.trigger.currentData())
