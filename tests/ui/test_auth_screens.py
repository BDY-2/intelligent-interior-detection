from ui.first_run_dialog import FirstRunDialog
from ui.login_dialog import LoginDialog


class FakeAuth:
    def login(self, username, password): return None, "用户名或密码错误"
    def create_user(self, *args): return None, "创建失败"


class AcceptingAuth:
    def __init__(self):
        self.calls = []

    def create_user(self, *args):
        self.calls.append(args)
        return {"id": 1}, None


def test_login_form_is_compact_and_has_inline_error(qtbot):
    dialog = LoginDialog(FakeAuth()); qtbot.addWidget(dialog)
    assert dialog.form_container.maximumWidth() == 480
    assert dialog.error_label.isHidden()


def test_first_run_form_uses_same_compact_width(qtbot):
    dialog = FirstRunDialog(FakeAuth()); qtbot.addWidget(dialog)
    assert dialog.form_container.maximumWidth() == 480


def test_login_form_has_clear_hierarchy_and_keyboard_order(qtbot):
    dialog = LoginDialog(FakeAuth())
    qtbot.addWidget(dialog)
    assert dialog.form_container.maximumWidth() == 480
    assert dialog.title_label.text() == "智能内饰识别"
    assert dialog.username_input.accessibleName() == "用户名"
    assert dialog.password_input.accessibleName() == "密码"
    assert dialog.login_button.property("variant") == "primary"
    assert dialog.error_label.minimumHeight() > 0


def test_first_run_explains_password_rules(qtbot):
    dialog = FirstRunDialog(FakeAuth())
    qtbot.addWidget(dialog)
    assert dialog.form_container.maximumWidth() == 480
    assert "至少 8 位" in dialog.password_hint.text()
    assert dialog.create_button.property("variant") == "primary"


def test_first_run_rejects_password_without_letters_and_numbers(qtbot):
    auth = AcceptingAuth()
    dialog = FirstRunDialog(auth)
    qtbot.addWidget(dialog)
    dialog.input_username.setText("admin")
    dialog.input_password.setText("12345678")
    dialog.input_confirm.setText("12345678")
    dialog._do_create()
    assert "字母和数字" in dialog.error_label.text()
    assert auth.calls == []
