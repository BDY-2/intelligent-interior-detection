"""登录对话框"""

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QSpacerItem, QSizePolicy,
)
from PyQt5.QtCore import Qt, pyqtSignal

from services.auth_service import AuthService
from ui.styles import get_scale


class LoginDialog(QDialog):
    """用户登录窗口"""

    login_success = pyqtSignal(dict)

    def __init__(self, auth_service: AuthService, parent=None):
        super().__init__(parent)
        self.auth = auth_service
        self.user = None
        self._init_ui()

    def _init_ui(self):
        s = get_scale()
        w = int(420 * s)
        h = int(340 * s)
        self.setWindowTitle("智能内饰识别 — 登录")
        self.setFixedSize(w, h)
        self.setModal(True)

        layout = QVBoxLayout(self)
        margin = int(40 * s)
        layout.setContentsMargins(margin, margin, margin, margin)
        layout.setSpacing(int(16 * s))

        # 标题
        title = QLabel("智能内饰识别平台")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet(f"font-size: {int(22*s)}px; font-weight: bold; color: #1a73e8;")
        layout.addWidget(title)

        sub = QLabel("汽车内饰加工质量智能评估系统")
        sub.setAlignment(Qt.AlignCenter)
        sub.setStyleSheet(f"font-size: {int(13*s)}px; color: #7f8c8d;")
        layout.addWidget(sub)

        layout.addSpacing(int(8 * s))

        # 用户名
        user_label = QLabel("用户名")
        layout.addWidget(user_label)
        self.input_username = QLineEdit()
        self.input_username.setPlaceholderText("请输入用户名")
        layout.addWidget(self.input_username)

        # 密码
        pwd_label = QLabel("密码")
        layout.addWidget(pwd_label)
        self.input_password = QLineEdit()
        self.input_password.setEchoMode(QLineEdit.Password)
        self.input_password.setPlaceholderText("请输入密码")
        self.input_password.returnPressed.connect(self._do_login)
        layout.addWidget(self.input_password)

        # 错误提示
        self.label_error = QLabel("")
        self.label_error.setStyleSheet(f"color: #e74c3c; font-size: {int(13*s)}px;")
        self.label_error.setAlignment(Qt.AlignCenter)
        self.label_error.setVisible(False)
        layout.addWidget(self.label_error)

        layout.addStretch()

        # 登录按钮
        btn_login = QPushButton("登  录")
        btn_login.setMinimumHeight(int(44 * s))
        btn_login.clicked.connect(self._do_login)
        layout.addWidget(btn_login)

        self.input_username.setFocus()

    def _do_login(self):
        username = self.input_username.text().strip()
        password = self.input_password.text()

        if not username or not password:
            self._show_error("请输入用户名和密码")
            return

        user, error = self.auth.login(username, password)
        if error:
            self._show_error(error)
            return

        self.user = user
        self.login_success.emit(user)
        self.accept()

    def _show_error(self, msg: str):
        self.label_error.setText(msg)
        self.label_error.setVisible(True)

    def get_user(self) -> dict | None:
        return self.user
