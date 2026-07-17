from PyQt5.QtWidgets import QFrame, QLabel, QVBoxLayout

from ..tokens import SPACING, TYPOGRAPHY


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
            font = self.title.font()
            font.setPointSize(TYPOGRAPHY.section)
            font.setWeight(600)
            self.title.setFont(font)
            self.content_layout.addWidget(self.title)
