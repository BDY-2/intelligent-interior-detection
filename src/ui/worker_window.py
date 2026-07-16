"""工人窗口 — 纯检测界面"""

from datetime import datetime

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QStatusBar, QSpacerItem, QSizePolicy,
    QAction, QActionGroup,
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal

from database.db_manager import DatabaseManager
from services.detection_service import DetectionService
from services.audit_service import AuditService
from ui.detection_panel import DetectionPanel
from ui.styles import set_scale, get_scale


class WorkerWindow(QMainWindow):
    """工人操作窗口：仅检测功能"""

    logout_requested = pyqtSignal()

    def __init__(
        self,
        user: dict,
        db: DatabaseManager,
        detection_service: DetectionService,
        audit_service: AuditService,
        parent=None,
    ):
        super().__init__(parent)
        self.user = user
        self.db = db
        self.detection_svc = detection_service
        self.audit_svc = audit_service
        self._init_ui()
        self._connect_signals()
        self._setup_scale_menu()

    def _init_ui(self):
        self.setWindowTitle("智能内饰识别 - 前端检测验证平台")
        self.setMinimumSize(900, 600)
        self.resize(1000, 650)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ── 顶部信息栏 ──
        header = QWidget()
        header.setStyleSheet("background-color: #ffffff; border-bottom: 1px solid #dcdde1;")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(16, 8, 16, 8)

        # 用户信息
        role_badge = "管理员" if self.user["role"] == "admin" else "工人"
        role_color = "#1a73e8" if self.user["role"] == "admin" else "#f39c12"
        user_info = QLabel(
            f"👤 {self.user.get('display_name', self.user['username'])} "
            f"<span style='color:{role_color};font-weight:bold;'>[{role_badge}]</span>"
        )
        user_info.setTextFormat(Qt.RichText)
        s_h = get_scale()
        user_info.setStyleSheet(f"font-size: {int(13*s_h)}px; color: #2c3e50;")
        header_layout.addWidget(user_info)

        header_layout.addStretch()

        # 当前时间
        self.label_time = QLabel()
        self.label_time.setStyleSheet(f"font-size: {int(12*s_h)}px; color: #7f8c8d;")
        header_layout.addWidget(self.label_time)

        # 更新时间的定时器
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._update_time)
        self._timer.start(1000)
        self._update_time()

        # 退出登录
        btn_logout = QPushButton("退出登录")
        btn_logout.setStyleSheet(
            f"QPushButton {{ background-color: transparent; color: #e74c3c; "
            f"border: 1px solid #e74c3c; padding: {int(6*s_h)}px {int(18*s_h)}px; "
            f"font-size: {int(13*s_h)}px; }}"
            f"QPushButton:hover {{ background-color: #fdecea; }}")
        btn_logout.clicked.connect(self._do_logout)
        header_layout.addWidget(btn_logout)

        layout.addWidget(header)

        # ── 检测面板 ──
        self.detection_panel = DetectionPanel()
        layout.addWidget(self.detection_panel, 1)

        # ── 状态栏 ──
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪")

    def _update_time(self):
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.label_time.setText(f"📅 {now}")

    # ── 视图菜单 ──────────────────────────────────────────

    def _setup_scale_menu(self):
        s = get_scale()
        mb = self.menuBar()
        mb.setStyleSheet(f"QMenuBar {{ font-size: {int(14*s)}px; }}")

        view_menu = mb.addMenu("视图")
        font_menu = view_menu.addMenu("字体大小")

        group = QActionGroup(self)
        group.setExclusive(True)

        scales = [("较小", 0.9), ("标准", 1.0), ("中等", 1.2), ("较大", 1.5), ("特大", 1.8)]
        current = get_scale()

        for label, scale in scales:
            from ui.styles import BASE_FONT
            action = QAction(f"{label}  ({int(BASE_FONT * scale)}px)", self)
            action.setCheckable(True)
            action.setChecked(abs(current - scale) < 0.05)
            action.triggered.connect(lambda checked, s=scale: set_scale(s))
            font_menu.addAction(action)
            group.addAction(action)

    def _connect_signals(self):
        # 检测完成 → 自动保存
        self.detection_panel.detection_complete.connect(self._on_detection_complete)

    def _on_detection_complete(self, result: dict):
        """检测完成回调：保存记录 + 审计日志"""
        try:
            record_id = self.detection_svc.save_record(
                result=result,
                image_path=result.get("image_path", ""),
                operator_id=self.user["id"],
                workstation=result.get("workstation", ""),
            )
            self.audit_svc.log(
                self.user["id"],
                "create_record",
                "detection_records",
                record_id,
                {
                    "vehicle": result["vehicle"],
                    "content": result["content"],
                    "result": result["label_text"],
                    "confidence": result["confidence"],
                },
            )
            self.status_bar.showMessage(
                f"检测记录已保存 #{record_id}  |  "
                f"{result['label_text']}  |  置信度 {result['confidence'] * 100:.1f}%"
            )
        except Exception as e:
            self.status_bar.showMessage(f"保存失败：{e}")

    def _do_logout(self):
        self.audit_svc.log(self.user["id"], "logout")
        self._timer.stop()
        self.logout_requested.emit()
        self.close()
