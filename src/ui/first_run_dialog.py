"""首次运行 — 创建管理员账户"""

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QLineEdit,
    QPushButton, QSpacerItem, QSizePolicy,
)
from PyQt5.QtCore import Qt

from services.auth_service import AuthService
from ui.styles import get_scale


class FirstRunDialog(QDialog):
    """首次运行时创建管理员账户"""

    def __init__(self, auth_service: AuthService, parent=None):
        super().__init__(parent)
        self.auth = auth_service
        self.admin_created = False
        self._init_ui()

    def _init_ui(self):
        s = get_scale()
        w = int(440 * s)
        h = int(400 * s)
        self.setWindowTitle("系统初始化")
        self.setFixedSize(w, h)
        self.setModal(True)

        layout = QVBoxLayout(self)
        margin = int(40 * s)
        layout.setContentsMargins(margin, margin, margin, margin)
        layout.setSpacing(int(14 * s))

        # 标题
        title = QLabel("首次运行 — 创建管理员账户")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet(f"font-size: {int(17*s)}px; font-weight: bold; color: #1a73e8;")
        layout.addWidget(title)

        desc = QLabel("这是系统首次运行，请创建一个管理员账户。\n管理员拥有数据管理、用户管理等全部权限。")
        desc.setAlignment(Qt.AlignCenter)
        desc.setWordWrap(True)
        desc.setStyleSheet(f"font-size: {int(13*s)}px; color: #7f8c8d;")
        layout.addWidget(desc)

        # 用户名
        layout.addWidget(QLabel("管理员用户名"))
        self.input_username = QLineEdit()
        self.input_username.setPlaceholderText("例如：admin")
        layout.addWidget(self.input_username)

        # 显示名
        layout.addWidget(QLabel("显示名称"))
        self.input_display = QLineEdit()
        self.input_display.setPlaceholderText("例如：王厂长")
        layout.addWidget(self.input_display)

        # 密码
        layout.addWidget(QLabel("密码（至少 8 位，包含字母和数字）"))
        self.input_password = QLineEdit()
        self.input_password.setEchoMode(QLineEdit.Password)
        self.input_password.setPlaceholderText("请输入密码")
        layout.addWidget(self.input_password)

        # 确认密码
        layout.addWidget(QLabel("确认密码"))
        self.input_confirm = QLineEdit()
        self.input_confirm.setEchoMode(QLineEdit.Password)
        self.input_confirm.setPlaceholderText("请再次输入密码")
        layout.addWidget(self.input_confirm)

        # 错误
        self.label_error = QLabel("")
        self.label_error.setStyleSheet(f"color: #e74c3c; font-size: {int(13*s)}px;")
        self.label_error.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.label_error)

        layout.addStretch()

        # 按钮
        btn = QPushButton("创建管理员账户")
        btn.setMinimumHeight(int(44 * s))
        btn.clicked.connect(self._do_create)
        layout.addWidget(btn)

        self.input_username.setFocus()

    def _do_create(self):
        username = self.input_username.text().strip()
        display = self.input_display.text().strip()
        password = self.input_password.text()
        confirm = self.input_confirm.text()

        if not username:
            self._error("请输入用户名"); return
        if not password:
            self._error("请输入密码"); return
        if len(password) < 8:
            self._error("密码长度不能少于 8 位，并同时包含字母和数字"); return
        if password != confirm:
            self._error("两次输入的密码不一致"); return

        user, err = self.auth.create_user(username, password, "admin", display or username)
        if err:
            self._error(err)
            return

        self.admin_created = True
        self.accept()

    def _error(self, msg: str):
        self.label_error.setText(msg)
