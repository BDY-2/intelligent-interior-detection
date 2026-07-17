from PyQt5.QtWidgets import QPushButton

from ..tokens import SIZES


class _Button(QPushButton):
    variant = "secondary"

    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self.setProperty("variant", self.variant)
        self.setMinimumHeight(SIZES.control_height)

    def apply_responsive_metrics(self, metrics) -> None:
        self.setMinimumHeight(metrics.control_height)


class PrimaryButton(_Button):
    variant = "primary"


class SecondaryButton(_Button):
    variant = "secondary"


class DangerButton(_Button):
    variant = "danger"


class GhostButton(_Button):
    variant = "ghost"
