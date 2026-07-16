from PyQt5.QtWidgets import QDialog, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget

from ui_system.tokens import COLORS
from ui_system.widgets.buttons import PrimaryButton


class FirstRunDialog(QDialog):
    def __init__(self, auth_service, parent=None):
        super().__init__(parent); self.auth = auth_service; self.setWindowTitle("系统初始化"); self.setFixedSize(620, 540); self._build()

    def _build(self):
        outer = QHBoxLayout(self); outer.setContentsMargins(40, 30, 40, 30); self.form_container = QWidget(); self.form_container.setMaximumWidth(420); layout = QVBoxLayout(self.form_container); layout.setSpacing(8)
        title = QLabel("创建首个管理员"); title.setStyleSheet("font-size:22px;font-weight:600"); layout.addWidget(title)
        hint = QLabel("该账号用于用户管理、审计和系统配置。密码至少 8 位，并同时包含字母和数字。"); hint.setWordWrap(True); hint.setProperty("muted", True); layout.addWidget(hint); layout.addSpacing(10)
        self.input_username = self._field(layout, "用户名", "例如 admin")
        self.input_display = self._field(layout, "显示名称", "例如 质量管理员")
        self.input_password = self._field(layout, "密码", "至少 8 位，包含字母和数字", True)
        self.input_confirm = self._field(layout, "确认密码", "再次输入密码", True)
        self.error_label = QLabel(); self.error_label.setStyleSheet(f"color:{COLORS.danger}"); self.error_label.setWordWrap(True); self.error_label.hide(); layout.addWidget(self.error_label)
        self.button = PrimaryButton("创建管理员"); self.button.clicked.connect(self._do_create); layout.addWidget(self.button); outer.addStretch(); outer.addWidget(self.form_container); outer.addStretch()

    def _field(self, layout, label, placeholder, password=False):
        layout.addWidget(QLabel(label)); field = QLineEdit(); field.setPlaceholderText(placeholder)
        if password: field.setEchoMode(QLineEdit.Password)
        layout.addWidget(field); return field

    def _do_create(self):
        username, display, password, confirm = self.input_username.text().strip(), self.input_display.text().strip(), self.input_password.text(), self.input_confirm.text()
        if not username: self._error("请输入用户名"); return
        if len(password) < 8: self._error("密码长度不能少于 8 位，并同时包含字母和数字"); return
        if password != confirm: self._error("两次输入的密码不一致"); return
        self.button.setEnabled(False)
        try:
            user, error = self.auth.create_user(username, password, "admin", display or username)
            if error: self._error(error); return
            self.accept()
        finally: self.button.setEnabled(True)

    def _error(self, message): self.error_label.setText(message); self.error_label.show()
