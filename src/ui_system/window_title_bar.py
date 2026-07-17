from __future__ import annotations

import sys
from ctypes import wintypes

from PyQt5.QtCore import QEvent, QPoint, Qt
from PyQt5.QtGui import QColor, QPainter, QPen
from PyQt5.QtWidgets import QAbstractButton, QFrame, QHBoxLayout, QLabel

from .responsive import ResponsiveMetrics
from .tokens import COLORS, SPACING


class CaptionButton(QAbstractButton):
    """Painted Windows caption control that does not depend on font glyphs."""

    def __init__(self, kind: str, accessible_name: str, parent=None):
        super().__init__(parent)
        if kind not in {"minimize", "maximize", "close"}:
            raise ValueError(kind)
        self.kind = kind
        self.setAccessibleName(accessible_name)
        self.setToolTip(accessible_name)
        self.setFixedWidth(48)

    def set_kind(self, kind: str) -> None:
        if kind not in {"minimize", "maximize", "restore", "close"}:
            raise ValueError(kind)
        self.kind = kind
        self.update()

    def enterEvent(self, event) -> None:
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, False)
        if self.underMouse() or self.isDown():
            if self.kind == "close":
                background = QColor("#C42B1C" if not self.isDown() else "#A51D12")
            else:
                background = QColor("#E1E5EA" if not self.isDown() else "#D3D8DE")
            painter.fillRect(self.rect(), background)

        color = QColor("#FFFFFF" if self.kind == "close" and self.underMouse() else COLORS.text)
        painter.setPen(QPen(color, 1.25))
        center_x = self.width() / 2
        center_y = self.height() / 2
        if self.kind == "minimize":
            painter.drawLine(int(center_x - 5), int(center_y + 3), int(center_x + 5), int(center_y + 3))
        elif self.kind == "maximize":
            painter.drawRect(int(center_x - 5), int(center_y - 5), 10, 10)
        elif self.kind == "restore":
            painter.drawRect(int(center_x - 3), int(center_y - 5), 8, 8)
            painter.drawRect(int(center_x - 5), int(center_y - 3), 8, 8)
        else:
            painter.drawLine(int(center_x - 5), int(center_y - 5), int(center_x + 5), int(center_y + 5))
            painter.drawLine(int(center_x + 5), int(center_y - 5), int(center_x - 5), int(center_y + 5))
        painter.end()


class WindowTitleBar(QFrame):
    """Windows-oriented custom title bar with native move behavior."""

    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.setObjectName("WindowTitleBar")
        self._drag_origin: QPoint | None = None
        self.setFixedHeight(42)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(SPACING.md, 0, 0, 0)
        layout.setSpacing(SPACING.sm)

        mark = QLabel("I")
        mark.setObjectName("WindowTitleMark")
        mark.setAlignment(Qt.AlignCenter)
        mark.setFixedSize(22, 22)
        layout.addWidget(mark)
        self.title_label = QLabel(title)
        self.title_label.setObjectName("WindowTitleText")
        layout.addWidget(self.title_label)
        self.context_label = QLabel("v0.3")
        self.context_label.setObjectName("WindowTitleContext")
        layout.addWidget(self.context_label)
        layout.addStretch()

        self.minimize_button = CaptionButton("minimize", "最小化")
        self.maximize_button = CaptionButton("maximize", "最大化")
        self.close_button = CaptionButton("close", "关闭")
        for button in (self.minimize_button, self.maximize_button, self.close_button):
            button.setFixedHeight(self.height())
            layout.addWidget(button)

        self.minimize_button.clicked.connect(lambda: self.window().showMinimized())
        self.maximize_button.clicked.connect(self.toggle_maximized)
        self.close_button.clicked.connect(lambda: self.window().close())

    def attach_window_state(self) -> None:
        self.window().installEventFilter(self)
        self._sync_maximize_button()

    def eventFilter(self, watched, event):
        if watched is self.window() and event.type() == QEvent.WindowStateChange:
            self._sync_maximize_button()
        return super().eventFilter(watched, event)

    def toggle_maximized(self) -> None:
        window = self.window()
        if window.isMaximized():
            window.showNormal()
        else:
            window.showMaximized()
        self._sync_maximize_button()

    def _sync_maximize_button(self) -> None:
        is_maximized = self.window().isMaximized()
        self.maximize_button.set_kind("restore" if is_maximized else "maximize")
        self.maximize_button.setAccessibleName("还原" if is_maximized else "最大化")
        self.maximize_button.setToolTip(self.maximize_button.accessibleName())

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._drag_origin = event.globalPos() - self.window().frameGeometry().topLeft()
            handle = self.window().windowHandle()
            if handle is not None and handle.startSystemMove():
                self._drag_origin = None
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._drag_origin is not None and event.buttons() & Qt.LeftButton:
            self.window().move(event.globalPos() - self._drag_origin)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        self._drag_origin = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self.toggle_maximized()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def apply_responsive_metrics(self, metrics: ResponsiveMetrics) -> None:
        height = max(40, metrics.control_height)
        self.setFixedHeight(height)
        for button in (self.minimize_button, self.maximize_button, self.close_button):
            button.setFixedHeight(height)


def windows_resize_hit_test(window) -> tuple[bool, int] | None:
    """Return a WM_NCHITTEST resize result for a frameless Windows window."""
    if sys.platform != "win32" or window.isMaximized():
        return None
    try:
        cursor = window.mapFromGlobal(window.cursor().pos())
    except Exception:
        return None
    border = 8
    left = cursor.x() < border
    right = cursor.x() >= window.width() - border
    top = cursor.y() < border
    bottom = cursor.y() >= window.height() - border
    if top and left:
        return True, 13  # HTTOPLEFT
    if top and right:
        return True, 14  # HTTOPRIGHT
    if bottom and left:
        return True, 16  # HTBOTTOMLEFT
    if bottom and right:
        return True, 17  # HTBOTTOMRIGHT
    if left:
        return True, 10  # HTLEFT
    if right:
        return True, 11  # HTRIGHT
    if top:
        return True, 12  # HTTOP
    if bottom:
        return True, 15  # HTBOTTOM
    return None


def is_windows_hit_test(event_type, message) -> bool:
    if sys.platform != "win32":
        return False
    try:
        msg = wintypes.MSG.from_address(int(message))
    except (TypeError, ValueError):
        return False
    return msg.message == 0x0084  # WM_NCHITTEST
