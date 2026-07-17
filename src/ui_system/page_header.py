from PyQt5.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from .tokens import SPACING, TYPOGRAPHY


class PageHeader(QWidget):
    def __init__(self, title: str, description: str = "", parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(SPACING.lg)

        copy = QVBoxLayout()
        copy.setSpacing(SPACING.xs)
        self.title = QLabel(title)
        font = self.title.font()
        font.setPointSize(TYPOGRAPHY.page)
        font.setWeight(600)
        self.title.setFont(font)
        copy.addWidget(self.title)

        self.description = QLabel(description)
        self.description.setProperty("muted", True)
        self.description.setVisible(bool(description))
        copy.addWidget(self.description)
        layout.addLayout(copy)
        layout.addStretch()

        self.actions = QHBoxLayout()
        self.actions.setSpacing(SPACING.sm)
        layout.addLayout(self.actions)
