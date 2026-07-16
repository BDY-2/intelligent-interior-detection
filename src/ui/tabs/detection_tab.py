"""检测 Tab — 嵌入 DetectionPanel"""

from PyQt5.QtWidgets import QWidget, QVBoxLayout
from ui.detection_panel import DetectionPanel


class DetectionTab(QWidget):
    """Admin Dashboard 的检测标签页"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.panel = DetectionPanel()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.panel)

    def get_panel(self) -> DetectionPanel:
        return self.panel
