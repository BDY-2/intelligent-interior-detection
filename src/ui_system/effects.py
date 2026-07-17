from PyQt5.QtCore import QPointF
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import QGraphicsDropShadowEffect


def apply_soft_shadow(widget, *, blur_radius=24, y_offset=6, alpha=28):
    """Apply one restrained elevation effect to a raised surface."""
    effect = QGraphicsDropShadowEffect(widget)
    effect.setBlurRadius(blur_radius)
    effect.setOffset(QPointF(0, y_offset))
    effect.setColor(QColor(30, 43, 57, alpha))
    widget.setGraphicsEffect(effect)
    return effect
