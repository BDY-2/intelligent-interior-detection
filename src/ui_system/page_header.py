from PyQt5.QtWidgets import QHBoxLayout, QLabel, QWidget


class PageHeader(QWidget):
    def __init__(self, title: str, description: str = "", parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self); layout.setContentsMargins(0, 0, 0, 0)
        title_label = QLabel(title); title_label.setStyleSheet("font-size:18px;font-weight:600"); layout.addWidget(title_label)
        if description:
            detail = QLabel(description); detail.setProperty("muted", True); layout.addWidget(detail)
        layout.addStretch()
        self.actions = layout
