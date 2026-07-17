from ui_system.feedback import FeedbackLevel, InlineFeedback
from ui_system.page_header import PageHeader
from ui_system.status_bar import SystemStatusBar
from ui_system.tokens import SIZES
from ui_system.widgets.buttons import (
    DangerButton,
    GhostButton,
    PrimaryButton,
    SecondaryButton,
)
from ui_system.widgets.empty_state import EmptyState
from ui_system.widgets.inputs import FormField
from ui_system.widgets.status_indicator import StatusIndicator


def test_control_heights_follow_tokens(qtbot):
    button = PrimaryButton("开始检测")
    qtbot.addWidget(button)
    assert button.minimumHeight() == SIZES.control_height


def test_status_bar_has_fixed_height(qtbot):
    bar = SystemStatusBar()
    qtbot.addWidget(bar)
    assert bar.minimumHeight() == bar.maximumHeight() == SIZES.status_bar_height


def test_button_variants_and_dimensions_follow_tokens(qtbot):
    buttons = (
        PrimaryButton("主操作"),
        SecondaryButton("次操作"),
        DangerButton("删除"),
        GhostButton("更多"),
    )
    for button, variant in zip(buttons, ("primary", "secondary", "danger", "ghost")):
        qtbot.addWidget(button)
        assert button.property("variant") == variant
        assert button.minimumHeight() == SIZES.control_height


def test_form_field_exposes_error_state_without_changing_layout(qtbot):
    field = FormField("工位")
    qtbot.addWidget(field)
    original_hint = field.sizeHint().height()
    field.set_error("请输入工位")
    assert field.input.property("state") == "error"
    assert field.error.text() == "请输入工位"
    assert field.sizeHint().height() == original_hint


def test_empty_state_explains_reason_and_next_action(qtbot):
    state = EmptyState("暂无检测记录", "完成一次检测后，记录将显示在这里", "开始检测")
    qtbot.addWidget(state)
    assert state.title.text() == "暂无检测记录"
    assert state.description.text() == "完成一次检测后，记录将显示在这里"
    assert state.action.text() == "开始检测"


def test_status_indicator_and_feedback_are_semantic(qtbot):
    status = StatusIndicator("相机")
    feedback = InlineFeedback()
    qtbot.addWidget(status)
    qtbot.addWidget(feedback)
    status.set_status("ready", "已连接")
    feedback.set_message(FeedbackLevel.ERROR, "连接失败", "未找到设备", "检查网线后重试")
    assert status.property("state") == "ready"
    assert status.detail.text() == "已连接"
    assert feedback.property("level") == "error"
    assert feedback.recovery.text() == "检查网线后重试"


def test_page_header_uses_page_type_scale(qtbot):
    header = PageHeader("数据管理", "查询、复核与导出检测记录")
    qtbot.addWidget(header)
    assert header.title.property("role") == "pageTitle"


def test_page_header_copy_uses_available_full_screen_width(qtbot):
    header = PageHeader("实时检测", "连接相机或选择图片，完成内饰质量判定")
    qtbot.addWidget(header)
    header.resize(900, 90)
    header.show()
    qtbot.wait(10)
    assert header.description.width() > 500
