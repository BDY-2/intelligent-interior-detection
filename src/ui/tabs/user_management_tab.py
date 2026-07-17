"""用户管理 Tab — 添加/编辑/禁用用户"""

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QTableWidgetItem, QHeaderView, QDialog,
    QLineEdit, QComboBox, QFormLayout, QMessageBox, QStackedWidget,
)
from PyQt5.QtCore import Qt, pyqtSignal

from services.auth_service import AuthService
from services.audit_service import AuditService
from ui_system.page_header import PageHeader
from ui_system.responsive import ResponsiveMetrics
from ui_system.responsive_layout import apply_workspace_layout
from ui_system.tokens import SPACING
from ui_system.widgets.buttons import DangerButton, PrimaryButton, SecondaryButton
from ui_system.widgets.data_table import DataTable
from ui_system.widgets.empty_state import EmptyState


class UserEditDialog(QDialog):
    """添加/编辑用户弹窗"""

    def __init__(self, parent=None, user: dict = None):
        super().__init__(parent)
        self.user = user
        self.is_edit = user is not None
        self.result_data = None
        self._init_ui()

    def _init_ui(self):
        title = "编辑用户" if self.is_edit else "添加用户"
        self.setWindowTitle(title)
        self.setFixedSize(480, 360 if self.is_edit else 420)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setSpacing(SPACING.md)
        layout.setContentsMargins(SPACING.xl, SPACING.xl, SPACING.xl, SPACING.lg)

        form = QFormLayout()
        form.setSpacing(SPACING.md)

        self.input_username = QLineEdit()
        if self.is_edit:
            self.input_username.setText(self.user["username"])
            self.input_username.setReadOnly(True)
        else:
            self.input_username.setPlaceholderText("登录用户名")
        form.addRow("用户名：", self.input_username)

        self.input_display = QLineEdit()
        if self.is_edit:
            self.input_display.setText(self.user.get("display_name", ""))
        else:
            self.input_display.setPlaceholderText("显示名称")
        form.addRow("显示名：", self.input_display)

        if not self.is_edit:
            self.input_password = QLineEdit()
            self.input_password.setEchoMode(QLineEdit.Password)
            self.input_password.setPlaceholderText("至少 8 位，包含字母和数字")
            form.addRow("密码：", self.input_password)

        self.combo_role = QComboBox()
        self.combo_role.addItem("工人", "worker")
        self.combo_role.addItem("管理员", "admin")
        if self.is_edit:
            idx = 1 if self.user.get("role") == "admin" else 0
            self.combo_role.setCurrentIndex(idx)
        form.addRow("角色：", self.combo_role)

        layout.addLayout(form)
        layout.addStretch()

        # 按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_cancel = SecondaryButton("取消")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_cancel)

        btn_save = PrimaryButton("保存")
        btn_save.clicked.connect(self._do_save)
        btn_layout.addWidget(btn_save)

        layout.addLayout(btn_layout)

    def _do_save(self):
        self.result_data = {
            "username": self.input_username.text().strip(),
            "display_name": self.input_display.text().strip(),
            "role": self.combo_role.currentData(),
        }
        if not self.is_edit:
            self.result_data["password"] = self.input_password.text()
        self.accept()


class UserManagementTab(QWidget):
    """管理员用户管理页面"""

    user_changed = pyqtSignal()

    def __init__(
        self,
        auth_service: AuthService,
        audit_service: AuditService,
        current_user_id: int,
        parent=None,
    ):
        super().__init__(parent)
        self.auth = auth_service
        self.audit = audit_service
        self.current_user_id = current_user_id
        self._init_ui()
        self._refresh()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        self.root_layout = layout
        layout.setContentsMargins(SPACING.lg, SPACING.md, SPACING.lg, SPACING.md)
        layout.setSpacing(SPACING.md)
        header = PageHeader("用户管理", "管理工作台账号、角色与启用状态")
        self.add_user_button = PrimaryButton("添加用户")
        self.add_user_button.clicked.connect(self._add_user)
        header.actions.addWidget(self.add_user_button)
        layout.addWidget(header)

        self.user_table = DataTable()
        self.table = self.user_table
        self.table.setProperty("inlineActions", True)
        self.user_table.setAccessibleName("用户列表")
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels([
            "ID", "用户名", "显示名", "角色", "状态", "操作"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.setColumnWidth(5, 160)
        self.table_stack = QStackedWidget()
        self.table_stack.addWidget(self.table)
        self.empty_state = EmptyState(
            "暂无用户",
            "添加首个用户后，可在这里分配角色并管理账号状态",
            "添加用户",
        )
        self.empty_state.action.clicked.connect(self._add_user)
        self.table_stack.addWidget(self.empty_state)
        layout.addWidget(self.table_stack, 1)

    def _refresh(self):
        users = self.auth.get_all_users()
        self.table.setRowCount(len(users))
        for i, u in enumerate(users):
            self._set_row(i, u)
        self.table_stack.setCurrentWidget(self.table if users else self.empty_state)

    def _set_row(self, row: int, user: dict):
        texts = [
            str(user["id"]),
            user["username"],
            user.get("display_name", ""),
            "管理员" if user["role"] == "admin" else "工人",
            "正常" if user["is_active"] else "已禁用",
        ]
        for col, text in enumerate(texts):
            item = QTableWidgetItem(text)
            item.setData(Qt.UserRole, user["id"])
            if not user["is_active"]:
                item.setForeground(Qt.gray)
            self.table.setItem(row, col, item)

        # 操作按钮容器
        op_widget = QWidget()
        op_layout = QHBoxLayout(op_widget)
        op_layout.setContentsMargins(4, 3, 4, 3)
        op_layout.setSpacing(6)

        btn_edit = SecondaryButton("编辑")
        btn_edit.setMaximumWidth(76)
        uid = user["id"]
        btn_edit.clicked.connect(lambda checked, u=user: self._edit_user(u))
        op_layout.addWidget(btn_edit)

        if user["is_active"]:
            btn_toggle = DangerButton("禁用")
            btn_toggle.clicked.connect(lambda checked, u=uid: self._disable_user(u))
        else:
            btn_toggle = SecondaryButton("启用")
            btn_toggle.clicked.connect(lambda checked, u=uid: self._enable_user(u))
        btn_toggle.setMaximumWidth(76)
        op_layout.addWidget(btn_toggle)

        self.table.setCellWidget(row, 5, op_widget)

    def apply_responsive_metrics(self, metrics: ResponsiveMetrics) -> None:
        apply_workspace_layout(self.root_layout, metrics)
        self.table.setColumnWidth(5, 190 if metrics.body_font >= 16 else 170)

    # ── 操作 ──────────────────────────────────────────────

    def _add_user(self):
        dlg = UserEditDialog(self)
        if dlg.exec_():
            data = dlg.result_data
            user, err = self.auth.create_user(
                data["username"], data.get("password", ""),
                data["role"], data["display_name"]
            )
            if err:
                QMessageBox.warning(self, "错误", err)
                return
            self.audit.log(self.current_user_id, "create_user", "users", user["id"])
            self.user_changed.emit()
            self._refresh()

    def _edit_user(self, user: dict):
        dlg = UserEditDialog(self, user)
        if dlg.exec_():
            data = dlg.result_data
            err = self.auth.update_user(
                user["id"], data["display_name"], data["role"]
            )
            if err:
                QMessageBox.warning(self, "错误", err)
                return
            self.audit.log(self.current_user_id, "edit_user", "users", user["id"])
            self.user_changed.emit()
            self._refresh()

    def _disable_user(self, user_id: int):
        if user_id == self.current_user_id:
            QMessageBox.warning(self, "错误", "不能禁用自己")
            return

        reply = QMessageBox.question(
            self, "确认", f"确认禁用用户 #{user_id}？",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        err = self.auth.disable_user(user_id)
        if err:
            QMessageBox.warning(self, "错误", err)
            return
        self.audit.log(self.current_user_id, "disable_user", "users", user_id)
        self.user_changed.emit()
        self._refresh()

    def _enable_user(self, user_id: int):
        err = self.auth.enable_user(user_id)
        if err:
            QMessageBox.warning(self, "错误", err)
            return
        self.audit.log(self.current_user_id, "enable_user", "users", user_id)
        self.user_changed.emit()
        self._refresh()

    def refresh(self):
        self._refresh()

    def set_current_user_id(self, uid: int):
        self.current_user_id = uid
