from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QLabel, QVBoxLayout, QWidget

from ..tokens import SPACING, TYPOGRAPHY
from .buttons import SecondaryButton


class EmptyState(QWidget):
    def __init__(
        self,
        title: str = "暂无数据",
        description: str = "当前没有可显示的内容",
        action_text: str = "",
        parent=None,
    ):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(SPACING.xl, SPACING.xl, SPACING.xl, SPACING.xl)
        layout.setSpacing(SPACING.sm)
        layout.addStretch()

        self.title = QLabel(title)
        self.title.setAlignment(Qt.AlignCenter)
        font = self.title.font()
        font.setPointSize(TYPOGRAPHY.section)
        font.setWeight(600)
        self.title.setFont(font)
        layout.addWidget(self.title)

        self.description = QLabel(description)
        self.description.setAlignment(Qt.AlignCenter)
        self.description.setWordWrap(True)
        self.description.setProperty("muted", True)
        layout.addWidget(self.description)

        self.action = SecondaryButton(action_text)
        self.action.setVisible(bool(action_text))
        layout.addWidget(self.action, 0, Qt.AlignHCenter)
        layout.addStretch()

    def set_action(self, text: str, callback=None) -> None:
        self.action.setText(text)
        self.action.setVisible(bool(text))
        if callback is not None:
            self.action.clicked.connect(callback)
