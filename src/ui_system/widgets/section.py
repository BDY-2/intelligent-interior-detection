from PyQt5.QtWidgets import QFrame, QLabel, QVBoxLayout


class Section(QFrame):
    def __init__(self, title: str = "", parent=None):
        super().__init__(parent)
        self.setObjectName("Section")
        self.layout = QVBoxLayout(self); self.layout.setContentsMargins(12, 12, 12, 12); self.layout.setSpacing(8)
        if title:
            label = QLabel(title); label.setStyleSheet("font-weight:600"); self.layout.addWidget(label)
