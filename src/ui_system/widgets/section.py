from PyQt5.QtWidgets import QFrame, QLabel, QVBoxLayout

from ..tokens import SPACING


class Section(QFrame):
    def __init__(self, title: str = "", parent=None):
        super().__init__(parent)
        self.setObjectName("Section")
        self.setProperty("panel", True)
        self.content_layout = QVBoxLayout(self)
        self.content_layout.setContentsMargins(
            SPACING.lg, SPACING.lg, SPACING.lg, SPACING.lg
        )
        self.content_layout.setSpacing(SPACING.sm)
        self.layout = self.content_layout
        self.title = None
        if title:
            self.title = QLabel(title)
            self.title.setProperty("role", "sectionTitle")
            self.content_layout.addWidget(self.title)
