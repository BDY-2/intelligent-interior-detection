from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QDialog, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget

from ui_system.tokens import COLORS, SPACING, TYPOGRAPHY
from ui_system.widgets.buttons import PrimaryButton


class LoginDialog(QDialog):
    def __init__(self, auth_service, parent=None):
        super().__init__(parent)
        self.auth = auth_service
        self._user = None
        self.setWindowTitle("登录 · 智能内饰识别")
        self.setFixedSize(620, 440)
        self._build()

    def _build(self):
        outer = QHBoxLayout(self)
        outer.setContentsMargins(48, 40, 48, 40)
        self.form_container = QWidget()
        self.form_container.setMinimumWidth(380)
        self.form_container.setMaximumWidth(420)
        layout = QVBoxLayout(self.form_container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(SPACING.sm)

        self.title_label = QLabel("智能内饰识别")
        title_font = self.title_label.font()
        title_font.setPointSize(TYPOGRAPHY.page)
        title_font.setWeight(600)
        self.title_label.setFont(title_font)
        layout.addWidget(self.title_label)
        subtitle = QLabel("登录工业质检工作台")
        subtitle.setProperty("muted", True)
        layout.addWidget(subtitle)
        layout.addSpacing(SPACING.lg)

        layout.addWidget(QLabel("用户名"))
        self.username_input = QLineEdit()
        self.input_username = self.username_input
        self.username_input.setAccessibleName("用户名")
        self.username_input.setPlaceholderText("请输入用户名")
        layout.addWidget(self.username_input)

        layout.addWidget(QLabel("密码"))
        self.password_input = QLineEdit()
        self.input_password = self.password_input
        self.password_input.setAccessibleName("密码")
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setPlaceholderText("请输入密码")
        self.password_input.returnPressed.connect(self._do_login)
        layout.addWidget(self.password_input)

        error_container = QWidget()
        error_container.setFixedHeight(38)
        error_layout = QVBoxLayout(error_container)
        error_layout.setContentsMargins(0, SPACING.xs, 0, 0)
        self.error_label = QLabel()
        self.error_label.setMinimumHeight(30)
        self.error_label.setStyleSheet(f"color:{COLORS.danger};")
        self.error_label.setWordWrap(True)
        self.error_label.hide()
        error_layout.addWidget(self.error_label)
        layout.addWidget(error_container)

        self.login_button = PrimaryButton("登录")
        self.btn_login = self.login_button
        self.login_button.clicked.connect(self._do_login)
        layout.addWidget(self.login_button)
        layout.addStretch()
        outer.addStretch()
        outer.addWidget(self.form_container)
        outer.addStretch()
        self.setTabOrder(self.username_input, self.password_input)
        self.setTabOrder(self.password_input, self.login_button)
        self.username_input.setFocus()

    def _do_login(self):
        username, password = self.input_username.text().strip(), self.input_password.text()
        if not username or not password: self._show_error("请输入用户名和密码"); return
        self.btn_login.setEnabled(False); self.btn_login.setText("正在验证…")
        try:
            user, error = self.auth.login(username, password)
            if error: self._show_error(error); return
            self._user = user; self.accept()
        finally:
            self.btn_login.setEnabled(True); self.btn_login.setText("登录")

    def _show_error(self, message):
        self.error_label.setText(message)
        self.error_label.show()

    def get_user(self):
        return self._user
