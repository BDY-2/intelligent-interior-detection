import pytest
from PyQt5.QtWidgets import QLabel

from ui_system.app_shell import AppShell, PageSpec
from ui_system.tokens import SIZES


def test_admin_shell_has_fixed_regions(qtbot):
    shell = AppShell("admin", {"username": "admin", "display_name": "管理员"})
    qtbot.addWidget(shell)
    shell.resize(1366, 768)
    shell.show()
    qtbot.wait(20)
    assert shell.top_bar.height() == SIZES.app_bar_height
    assert shell.navigation.width() == SIZES.navigation_width
    assert shell.system_status.height() == SIZES.status_bar_height


def test_page_is_lazy_and_worker_cannot_open_admin_page(qtbot):
    created = []
    shell = AppShell("worker", {"username": "worker"})
    qtbot.addWidget(shell)
    shell.register_page(PageSpec("detection", "实时检测", "detection", lambda: created.append(1) or QLabel("ok"), ("admin", "worker")))
    shell.register_page(PageSpec("users", "用户管理", "users", lambda: QLabel("users"), ("admin",)))
    assert created == []
    shell.show_page("detection")
    assert created == [1]
    with pytest.raises(PermissionError):
        shell.show_page("users")
