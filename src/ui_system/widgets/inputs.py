from PyQt5.QtWidgets import QLabel, QLineEdit, QVBoxLayout, QWidget

from ..tokens import COLORS


class FormField(QWidget):
    def __init__(self, label: str, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self); layout.setContentsMargins(0, 0, 0, 0); layout.setSpacing(4)
        layout.addWidget(QLabel(label))
        self.input = QLineEdit(); layout.addWidget(self.input)
        self.error = QLabel(); self.error.setStyleSheet(f"color:{COLORS.danger}"); self.error.hide(); layout.addWidget(self.error)

    def set_error(self, message: str):
        self.error.setText(message); self.error.setVisible(bool(message))
