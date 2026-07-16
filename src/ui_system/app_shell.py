from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Callable

from PyQt5.QtCore import QTimer, pyqtSignal
from PyQt5.QtWidgets import QButtonGroup, QFrame, QHBoxLayout, QLabel, QMainWindow, QPushButton, QStackedWidget, QVBoxLayout, QWidget

from .icons import icon
from .status_bar import SystemStatusBar
from .tokens import COLORS, SIZES


@dataclass(frozen=True)
class PageSpec:
    key: str
    title: str
    icon_name: str
    factory: Callable[[], QWidget]
    roles: tuple[str, ...] = ("admin", "worker")


class AppShell(QMainWindow):
    logout_requested = pyqtSignal()
    page_changed = pyqtSignal(str)
    request_shutdown = pyqtSignal()

    def __init__(self, role: str, user: dict, parent=None):
        super().__init__(parent)
        if role not in {"admin", "worker"}:
            raise ValueError(role)
        self.role = role; self.user = user; self._specs = {}; self._pages = {}; self._buttons = {}
        self.setWindowTitle("智能内饰识别 · 工业质检工作台")
        self.setMinimumSize(1100, 700)
        self._build()

    def _build(self):
        surface = QWidget(); surface.setObjectName("AppSurface"); self.setCentralWidget(surface)
        root = QVBoxLayout(surface); root.setContentsMargins(0, 0, 0, 0); root.setSpacing(0)
        self.top_bar = QFrame(); self.top_bar.setFixedHeight(SIZES.app_bar_height); self.top_bar.setStyleSheet(f"background:white;border-bottom:1px solid {COLORS.border};")
        top = QHBoxLayout(self.top_bar); top.setContentsMargins(14, 0, 10, 0)
        brand = QLabel("智能内饰识别"); brand.setStyleSheet("font-weight:600"); top.addWidget(brand)
        top.addStretch(); self.user_label = QLabel(f"{self.user.get('display_name') or self.user.get('username','')} · {'管理员' if self.role == 'admin' else '操作员'}"); top.addWidget(self.user_label)
        self.time_label = QLabel(); self.time_label.setProperty("muted", True); top.addWidget(self.time_label)
        logout = QPushButton("退出登录"); logout.setProperty("variant", "danger"); logout.clicked.connect(self.logout_requested); top.addWidget(logout)
        root.addWidget(self.top_bar)

        body = QWidget(); body_layout = QHBoxLayout(body); body_layout.setContentsMargins(0, 0, 0, 0); body_layout.setSpacing(0)
        self.navigation = QFrame(); self.navigation.setFixedWidth(SIZES.navigation_width); self.navigation.setStyleSheet(f"QFrame{{background:{COLORS.sidebar};}} QPushButton{{color:#D8E0E6;background:transparent;border:0;text-align:left;padding-left:14px;}} QPushButton:hover{{background:{COLORS.sidebar_hover};}} QPushButton:checked{{color:white;background:{COLORS.primary};}}")
        self.nav_layout = QVBoxLayout(self.navigation); self.nav_layout.setContentsMargins(0, 12, 0, 12); self.nav_layout.setSpacing(2); self.nav_group = QButtonGroup(self); self.nav_group.setExclusive(True); self.nav_layout.addStretch()
        body_layout.addWidget(self.navigation)
        self.stack = QStackedWidget(); body_layout.addWidget(self.stack, 1); root.addWidget(body, 1)
        self.system_status = SystemStatusBar(); root.addWidget(self.system_status)
        self.timer = QTimer(self); self.timer.timeout.connect(self._update_time); self.timer.start(1000); self._update_time()

    def _update_time(self):
        self.time_label.setText(datetime.now().strftime("%Y-%m-%d  %H:%M:%S"))

    def register_page(self, spec: PageSpec) -> None:
        if spec.key in self._specs:
            raise ValueError(f"Duplicate page key: {spec.key}")
        self._specs[spec.key] = spec
        if self.role not in spec.roles:
            return
        button = QPushButton(spec.title); button.setIcon(icon(spec.icon_name)); button.setCheckable(True); button.clicked.connect(lambda checked=False, key=spec.key: self.show_page(key))
        self.nav_layout.insertWidget(self.nav_layout.count() - 1, button); self.nav_group.addButton(button); self._buttons[spec.key] = button

    def show_page(self, key: str) -> None:
        spec = self._specs.get(key)
        if spec is None:
            raise KeyError(key)
        if self.role not in spec.roles:
            raise PermissionError(key)
        page = self._pages.get(key)
        if page is None:
            page = spec.factory(); self._pages[key] = page; self.stack.addWidget(page)
        self.stack.setCurrentWidget(page); self._buttons[key].setChecked(True); self.page_changed.emit(key)
        refresh = getattr(page, "refresh", None)
        if callable(refresh): refresh()

    def shutdown(self) -> bool:
        ok = True
        for page in self._pages.values():
            stop = getattr(page, "shutdown", None)
            if callable(stop): ok = bool(stop()) and ok
        self.timer.stop()
        return ok

    def closeEvent(self, event):
        self.request_shutdown.emit()
        if self.shutdown(): event.accept()
        else: event.ignore()
