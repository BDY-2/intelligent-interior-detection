from PyQt5.QtWidgets import QLabel, QLineEdit, QVBoxLayout, QWidget

from ..tokens import COLORS, TYPOGRAPHY


def _refresh_style(widget):
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


class FormField(QWidget):
    def __init__(self, label: str, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self); layout.setContentsMargins(0, 0, 0, 0); layout.setSpacing(4)
        self.label = QLabel(label)
        self.label.setProperty("role", "caption")
        layout.addWidget(self.label)
        self.input = QLineEdit()
        self.input.setAccessibleName(label)
        layout.addWidget(self.input)
        self.error = QLabel()
        self.error.setProperty("role", "caption")
        self.error.setStyleSheet(f"color:{COLORS.danger};font-size:{TYPOGRAPHY.caption}px;")
        self.error.setFixedHeight(max(TYPOGRAPHY.caption + 4, self.error.fontMetrics().height()))
        layout.addWidget(self.error)

    def set_error(self, message: str) -> None:
        self.error.setText(message)
        self.input.setProperty("state", "error" if message else "")
        _refresh_style(self.input)

    def clear_error(self) -> None:
        self.set_error("")
