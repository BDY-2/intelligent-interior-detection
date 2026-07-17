from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Callable

from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .icons import icon
from .responsive import ResponsiveMetrics, metrics_for_width
from .status_bar import SystemStatusBar
from .theme import build_stylesheet
from .tokens import COLORS, SPACING
from .window_title_bar import WindowTitleBar, is_windows_hit_test, windows_resize_hit_test


@dataclass(frozen=True)
class PageSpec:
    key: str
    title: str
    icon_name: str
    factory: Callable[[], QWidget]
    roles: tuple[str, ...] = ("admin", "worker")
    section: str = "工作区"


class AppShell(QMainWindow):
    logout_requested = pyqtSignal()
    page_changed = pyqtSignal(str)
    request_shutdown = pyqtSignal()
    responsive_metrics_changed = pyqtSignal(object)

    def __init__(self, role: str, user: dict, parent=None):
        super().__init__(parent)
        if role not in {"admin", "worker"}:
            raise ValueError(role)
        self.role = role
        self.user = user
        self._specs = {}
        self._pages = {}
        self._buttons = {}
        self._nav_sections = set()
        self._metrics = metrics_for_width(1920)
        self.setWindowTitle("智能内饰识别 · 质量工作台")
        self.setWindowFlag(Qt.FramelessWindowHint, True)
        self.setMinimumSize(1180, 720)
        self._build()
        self._apply_responsive_metrics(self._metrics, force=True)

    @property
    def responsive_metrics(self) -> ResponsiveMetrics:
        return self._metrics

    def _build(self) -> None:
        surface = QWidget()
        surface.setObjectName("AppSurface")
        self.setCentralWidget(surface)
        root = QVBoxLayout(surface)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.title_bar = WindowTitleBar(self.windowTitle())
        root.addWidget(self.title_bar)

        body = QFrame()
        body.setObjectName("AppBody")
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)
        root.addWidget(body, 1)

        self.navigation = QFrame()
        self.navigation.setObjectName("AppNavigation")
        nav = QVBoxLayout(self.navigation)
        nav.setContentsMargins(SPACING.md, SPACING.lg, SPACING.md, SPACING.md)
        nav.setSpacing(SPACING.xs)
        self.nav_layout = nav
        nav.addWidget(self._build_brand())

        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        self.nav_insert_index = nav.count()
        nav.addStretch()
        nav.addWidget(self._build_profile_card())
        body_layout.addWidget(self.navigation)

        content = QFrame()
        content.setObjectName("AppContent")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)
        self.stack = QStackedWidget()
        content_layout.addWidget(self.stack, 1)
        self.system_status = SystemStatusBar()
        content_layout.addWidget(self.system_status)
        body_layout.addWidget(content, 1)

        self.title_bar.attach_window_state()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._update_time)
        self.timer.start(1000)
        self._update_time()

    def _build_brand(self) -> QWidget:
        brand = QFrame()
        brand.setObjectName("AppBrand")
        layout = QHBoxLayout(brand)
        layout.setContentsMargins(SPACING.sm, 0, SPACING.sm, SPACING.lg)
        layout.setSpacing(SPACING.sm)
        mark = QLabel("I")
        mark.setObjectName("AppBrandMark")
        mark.setAlignment(Qt.AlignCenter)
        mark.setFixedSize(34, 34)
        layout.addWidget(mark)
        copy = QVBoxLayout()
        copy.setSpacing(1)
        title = QLabel("智能内饰识别")
        title.setObjectName("AppBrandTitle")
        subtitle = QLabel("质量工作台")
        subtitle.setObjectName("AppBrandSubtitle")
        copy.addWidget(title)
        copy.addWidget(subtitle)
        layout.addLayout(copy, 1)
        return brand

    def _build_profile_card(self) -> QWidget:
        card = QFrame()
        card.setObjectName("AppProfileCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(SPACING.sm, SPACING.sm, SPACING.sm, SPACING.sm)
        layout.setSpacing(SPACING.xs)
        display_name = self.user.get("display_name") or self.user.get("username", "")
        role_name = "管理员" if self.role == "admin" else "操作员"
        self.user_label = QLabel(display_name)
        self.user_label.setObjectName("AppProfileName")
        self.role_label = QLabel(role_name)
        self.role_label.setObjectName("AppProfileRole")
        self.time_label = QLabel()
        self.time_label.setObjectName("AppProfileTime")
        logout = QPushButton("退出登录")
        logout.setProperty("variant", "danger")
        logout.setObjectName("AppLogoutButton")
        logout.clicked.connect(self.logout_requested)
        layout.addWidget(self.user_label)
        layout.addWidget(self.role_label)
        layout.addWidget(self.time_label)
        layout.addWidget(logout)
        return card

    def _update_time(self) -> None:
        self.time_label.setText(datetime.now().strftime("%Y-%m-%d  %H:%M"))

    def register_page(self, spec: PageSpec) -> None:
        if spec.key in self._specs:
            raise ValueError(f"Duplicate page key: {spec.key}")
        self._specs[spec.key] = spec
        if self.role not in spec.roles:
            return
        if spec.section not in self._nav_sections:
            label = QLabel(spec.section)
            label.setProperty("navSection", True)
            self.nav_layout.insertWidget(self.nav_insert_index, label)
            self.nav_insert_index += 1
            self._nav_sections.add(spec.section)
        button = QPushButton(spec.title)
        button.setCheckable(True)
        button.setProperty("navItem", True)
        button.setProperty("current", False)
        button.setMinimumHeight(self._metrics.control_height)
        button.setAccessibleName(spec.title)
        button.clicked.connect(lambda checked=False, key=spec.key: self.show_page(key))
        self.nav_layout.insertWidget(self.nav_insert_index, button)
        self.nav_insert_index += 1
        self.nav_group.addButton(button)
        self._buttons[spec.key] = button
        self._update_navigation_icons()

    def show_page(self, key: str) -> None:
        spec = self._specs.get(key)
        if spec is None:
            raise KeyError(key)
        if self.role not in spec.roles:
            raise PermissionError(key)
        page = self._pages.get(key)
        if page is None:
            page = spec.factory()
            self._pages[key] = page
            self.stack.addWidget(page)
            self._apply_metrics_to_page(page)
        self.stack.setCurrentWidget(page)
        for button_key, button in self._buttons.items():
            is_current = button_key == key
            button.setChecked(is_current)
            button.setProperty("current", is_current)
            button.style().unpolish(button)
            button.style().polish(button)
        self._update_navigation_icons()
        self.page_changed.emit(key)
        refresh = getattr(page, "refresh", None)
        if callable(refresh):
            refresh()

    def _update_navigation_icons(self) -> None:
        for key, button in self._buttons.items():
            spec = self._specs[key]
            color = COLORS.primary if button.property("current") else COLORS.text_secondary
            button.setIcon(icon(spec.icon_name, color))

    def _apply_responsive_metrics(self, metrics: ResponsiveMetrics, *, force=False) -> None:
        if not force and metrics.tier is self._metrics.tier:
            return
        self._metrics = metrics
        self.setProperty("layoutTier", metrics.tier.value)
        self.navigation.setFixedWidth(metrics.navigation_width)
        self.title_bar.apply_responsive_metrics(metrics)
        self.system_status.apply_responsive_metrics(metrics)
        for button in self._buttons.values():
            button.setMinimumHeight(metrics.control_height)
        self.setStyleSheet(build_stylesheet(metrics) + self._shell_stylesheet(metrics))
        for page in self._pages.values():
            self._apply_metrics_to_page(page)
        self.responsive_metrics_changed.emit(metrics)

    def _apply_metrics_to_page(self, page: QWidget) -> None:
        seen = set()
        for widget in (page, *page.findChildren(QWidget)):
            if id(widget) in seen:
                continue
            seen.add(id(widget))
            apply_metrics = getattr(widget, "apply_responsive_metrics", None)
            if callable(apply_metrics):
                apply_metrics(self._metrics)

    @staticmethod
    def _shell_stylesheet(metrics: ResponsiveMetrics) -> str:
        return f"""
        QFrame#AppNavigation {{
            background: {COLORS.sidebar}; border-right: 1px solid #D4DAE1;
        }}
        QFrame#WindowTitleBar {{
            background: rgba(248,250,252,242); border-bottom: 1px solid #D8DDE3;
        }}
        QLabel#WindowTitleMark {{
            color: white; background: {COLORS.primary}; border-radius: 7px;
            font-size: {metrics.caption_font}px; font-weight: 700;
        }}
        QLabel#WindowTitleText {{ font-size: {metrics.caption_font}px; font-weight: 600; color: #27313C; }}
        QLabel#WindowTitleContext {{
            color: {COLORS.text_secondary}; background: #E9EDF2; border-radius: 7px;
            padding: 2px 7px; font-size: {metrics.caption_font}px;
        }}
        QFrame#AppBrand {{ background: transparent; border: 0; }}
        QLabel#AppBrandMark {{
            color: white; background: {COLORS.primary}; border-radius: 10px;
            font-size: {metrics.section_font}px; font-weight: 800;
        }}
        QLabel#AppBrandTitle {{ font-size: {metrics.body_font}px; font-weight: 700; }}
        QLabel#AppBrandSubtitle, QLabel#AppProfileRole, QLabel#AppProfileTime {{
            color: {COLORS.text_secondary}; font-size: {metrics.caption_font}px;
        }}
        QLabel[navSection='true'] {{
            color: {COLORS.text_secondary}; font-size: {metrics.caption_font}px;
            font-weight: 600; padding: 10px 10px 4px 10px;
        }}
        QFrame#AppNavigation QPushButton[navItem='true'] {{
            min-height: {metrics.control_height}px; color: #3F4852; background: transparent;
            border: 0; border-radius: 11px; text-align: left; padding: 0 11px;
            font-size: {metrics.body_font}px; font-weight: 500;
        }}
        QFrame#AppNavigation QPushButton[navItem='true']:hover {{
            background: {COLORS.sidebar_hover}; color: #24303C;
        }}
        QFrame#AppNavigation QPushButton[navItem='true'][current='true'] {{
            background: {COLORS.sidebar_selected}; color: #102B46; font-weight: 600;
            border: 1px solid #DEE3E8;
        }}
        QFrame#AppProfileCard {{
            background: rgba(255,255,255,158); border: 1px solid #DDE2E7;
            border-radius: 12px;
        }}
        QLabel#AppProfileName {{ font-weight: 600; }}
        QPushButton#AppLogoutButton {{ min-height: {max(34, metrics.control_height - 6)}px; }}
        QFrame#AppContent {{ background: transparent; border: 0; }}
        QFrame#AppBody {{ background: transparent; border: 0; }}
        """

    def nativeEvent(self, event_type, message):
        if is_windows_hit_test(event_type, message):
            result = windows_resize_hit_test(self)
            if result is not None:
                return result
        return super().nativeEvent(event_type, message)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._apply_responsive_metrics(metrics_for_width(max(1, event.size().width())))

    def shutdown(self) -> bool:
        ok = True
        for page in self._pages.values():
            stop = getattr(page, "shutdown", None)
            if callable(stop):
                ok = bool(stop()) and ok
        self.timer.stop()
        return ok

    def closeEvent(self, event) -> None:
        self.request_shutdown.emit()
        if self.shutdown():
            event.accept()
        else:
            event.ignore()
