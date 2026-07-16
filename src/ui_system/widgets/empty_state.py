from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QLabel


class EmptyState(QLabel):
    def __init__(self, text="暂无数据", parent=None):
        super().__init__(text, parent)
        self.setAlignment(Qt.AlignCenter)
        self.setProperty("muted", True)
