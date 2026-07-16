from ui_system.status_bar import SystemStatusBar
from ui_system.tokens import SIZES
from ui_system.widgets.buttons import PrimaryButton


def test_control_heights_follow_tokens(qtbot):
    button = PrimaryButton("开始检测")
    qtbot.addWidget(button)
    assert button.minimumHeight() == SIZES.control_height


def test_status_bar_has_fixed_height(qtbot):
    bar = SystemStatusBar()
    qtbot.addWidget(bar)
    assert bar.minimumHeight() == bar.maximumHeight() == SIZES.status_bar_height
