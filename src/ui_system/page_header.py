from PyQt5.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from .responsive import ResponsiveMetrics
from .tokens import SPACING


class PageHeader(QWidget):
    def __init__(self, title: str, description: str = "", parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        self.root_layout = layout
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(SPACING.lg)

        copy = QVBoxLayout()
        self.copy_layout = copy
        copy.setSpacing(SPACING.xs)
        self.title = QLabel(title)
        self.title.setProperty("role", "pageTitle")
        copy.addWidget(self.title)

        self.description = QLabel(description)
        self.description.setProperty("muted", True)
        self.description.setWordWrap(True)
        self.description.setVisible(bool(description))
        copy.addWidget(self.description)
        layout.addLayout(copy, 1)

        self.actions = QHBoxLayout()
        self.actions.setSpacing(SPACING.sm)
        layout.addLayout(self.actions)

    def apply_responsive_metrics(self, metrics: ResponsiveMetrics) -> None:
        self.root_layout.setSpacing(metrics.content_gap)
        self.copy_layout.setSpacing(max(4, metrics.content_gap - 10))
        self.actions.setSpacing(max(8, metrics.content_gap - 6))
