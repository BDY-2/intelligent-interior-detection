from ui.first_run_dialog import FirstRunDialog
from ui.login_dialog import LoginDialog


class FakeAuth:
    def login(self, username, password): return None, "用户名或密码错误"
    def create_user(self, *args): return None, "创建失败"


def test_login_form_is_compact_and_has_inline_error(qtbot):
    dialog = LoginDialog(FakeAuth()); qtbot.addWidget(dialog)
    assert dialog.form_container.maximumWidth() == 420
    assert dialog.error_label.isHidden()


def test_first_run_form_uses_same_compact_width(qtbot):
    dialog = FirstRunDialog(FakeAuth()); qtbot.addWidget(dialog)
    assert dialog.form_container.maximumWidth() == 420
