from PyQt5.QtWidgets import QDialog, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget

from ui_system.tokens import COLORS, SPACING, TYPOGRAPHY
from ui_system.widgets.buttons import PrimaryButton


class FirstRunDialog(QDialog):
    def __init__(self, auth_service, parent=None):
        super().__init__(parent)
        self.auth = auth_service
        self.setWindowTitle("系统初始化")
        self.setFixedSize(620, 580)
        self._build()

    def _build(self):
        outer = QHBoxLayout(self)
        outer.setContentsMargins(48, 32, 48, 32)
        self.form_container = QWidget()
        self.form_container.setMinimumWidth(380)
        self.form_container.setMaximumWidth(420)
        layout = QVBoxLayout(self.form_container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(SPACING.sm)
        self.title_label = QLabel("创建首个管理员")
        title_font = self.title_label.font()
        title_font.setPointSize(TYPOGRAPHY.page)
        title_font.setWeight(600)
        self.title_label.setFont(title_font)
        layout.addWidget(self.title_label)
        self.password_hint = QLabel(
            "该账号用于用户管理、审计和系统配置。密码至少 8 位，并同时包含字母和数字。"
        )
        self.password_hint.setWordWrap(True)
        self.password_hint.setProperty("muted", True)
        layout.addWidget(self.password_hint)
        layout.addSpacing(SPACING.sm)
        self.input_username = self._field(layout, "用户名", "例如 admin")
        self.input_display = self._field(layout, "显示名称", "例如 质量管理员")
        self.input_password = self._field(layout, "密码", "至少 8 位，包含字母和数字", True)
        self.input_confirm = self._field(layout, "确认密码", "再次输入密码", True)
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
        self.create_button = PrimaryButton("创建管理员")
        self.button = self.create_button
        self.create_button.clicked.connect(self._do_create)
        layout.addWidget(self.create_button)
        outer.addStretch()
        outer.addWidget(self.form_container)
        outer.addStretch()
        self.setTabOrder(self.input_username, self.input_display)
        self.setTabOrder(self.input_display, self.input_password)
        self.setTabOrder(self.input_password, self.input_confirm)
        self.setTabOrder(self.input_confirm, self.create_button)

    def _field(self, layout, label, placeholder, password=False):
        layout.addWidget(QLabel(label))
        field = QLineEdit()
        field.setAccessibleName(label)
        field.setPlaceholderText(placeholder)
        if password:
            field.setEchoMode(QLineEdit.Password)
        layout.addWidget(field)
        return field

    def _do_create(self):
        username, display, password, confirm = self.input_username.text().strip(), self.input_display.text().strip(), self.input_password.text(), self.input_confirm.text()
        if not username: self._error("请输入用户名"); return
        has_letter = any(character.isalpha() for character in password)
        has_number = any(character.isdigit() for character in password)
        if len(password) < 8 or not has_letter or not has_number:
            self._error("密码至少 8 位，并同时包含字母和数字")
            return
        if password != confirm: self._error("两次输入的密码不一致"); return
        self.button.setEnabled(False)
        try:
            user, error = self.auth.create_user(username, password, "admin", display or username)
            if error: self._error(error); return
            self.accept()
        finally: self.button.setEnabled(True)

    def _error(self, message):
        self.error_label.setText(message)
        self.error_label.show()
