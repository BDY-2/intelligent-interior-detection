from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QDialog, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget

from ui_system.tokens import COLORS
from ui_system.widgets.buttons import PrimaryButton


class LoginDialog(QDialog):
    def __init__(self, auth_service, parent=None):
        super().__init__(parent); self.auth = auth_service; self._user = None
        self.setWindowTitle("登录 · 智能内饰识别"); self.setFixedSize(620, 430); self._build()

    def _build(self):
        outer = QHBoxLayout(self); outer.setContentsMargins(40, 36, 40, 36)
        self.form_container = QWidget(); self.form_container.setMaximumWidth(420); layout = QVBoxLayout(self.form_container); layout.setSpacing(10)
        title = QLabel("质检工作台登录"); title.setStyleSheet("font-size:22px;font-weight:600"); layout.addWidget(title)
        subtitle = QLabel("使用已分配的现场账号进入系统"); subtitle.setProperty("muted", True); layout.addWidget(subtitle); layout.addSpacing(16)
        layout.addWidget(QLabel("用户名")); self.input_username = QLineEdit(); self.input_username.setPlaceholderText("请输入用户名"); layout.addWidget(self.input_username)
        layout.addWidget(QLabel("密码")); self.input_password = QLineEdit(); self.input_password.setEchoMode(QLineEdit.Password); self.input_password.setPlaceholderText("请输入密码"); self.input_password.returnPressed.connect(self._do_login); layout.addWidget(self.input_password)
        self.error_label = QLabel(); self.error_label.setStyleSheet(f"color:{COLORS.danger}"); self.error_label.setWordWrap(True); self.error_label.hide(); layout.addWidget(self.error_label)
        self.btn_login = PrimaryButton("登录"); self.btn_login.clicked.connect(self._do_login); layout.addWidget(self.btn_login); layout.addStretch(); outer.addStretch(); outer.addWidget(self.form_container); outer.addStretch(); self.input_username.setFocus()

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

    def _show_error(self, message): self.error_label.setText(message); self.error_label.show()
    def get_user(self): return self._user
