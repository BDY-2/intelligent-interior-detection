"""管理员工作台 — 4-Tab 主窗口"""

from datetime import datetime
import json
import os

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTabWidget, QStatusBar,
    QAction, QActionGroup, QMenuBar,
)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal

from database.db_manager import DatabaseManager
from services.auth_service import AuthService
from services.detection_service import DetectionService
from services.record_service import RecordService
from services.stats_service import StatsService
from services.audit_service import AuditService
from ui.tabs.detection_tab import DetectionTab
from ui.tabs.data_management_tab import DataManagementTab
from ui.tabs.statistics_tab import StatisticsTab
from ui.tabs.user_management_tab import UserManagementTab
from ui.tabs.ai_analysis_tab import AIAnalysisTab
from ui.tabs.knowledge_tab import KnowledgeTab
from ui.styles import set_scale, get_scale


class AdminDashboard(QMainWindow):
    """管理员工作台：检测 | 数据管理 | 统计分析 | 用户管理"""

    logout_requested = pyqtSignal()

    def __init__(
        self,
        user: dict,
        db: DatabaseManager,
        auth_service: AuthService,
        detection_service: DetectionService,
        record_service: RecordService,
        stats_service: StatsService,
        audit_service: AuditService,
        rag_service=None,
        parent=None,
    ):
        super().__init__(parent)
        self.user = user
        self.db = db
        self.auth_svc = auth_service
        self.detection_svc = detection_service
        self.record_svc = record_service
        self.stats_svc = stats_service
        self.audit_svc = audit_service
        self.rag_service = rag_service

        # 加载模型配置供编辑弹窗使用
        project_root = os.path.dirname(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        )
        config_path = os.path.join(project_root, "config", "model_config.json")
        with open(config_path, "r", encoding="utf-8") as f:
            self.model_config = json.load(f)

        self._init_ui()
        self._connect_signals()
        self._setup_scale_menu()

    def _init_ui(self):
        self.setWindowTitle("智能内饰识别 — 管理员工作台")
        self.setMinimumSize(1100, 700)
        self.resize(1200, 750)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ── 顶部信息栏 ──
        header = QWidget()
        header.setStyleSheet(
            "background-color: #ffffff; border-bottom: 1px solid #dcdde1;"
        )
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(16, 8, 16, 8)

        user_info = QLabel(
            f"👤 {self.user.get('display_name', self.user['username'])} "
            f"<span style='color:#1a73e8;font-weight:bold;'>[管理员]</span>"
        )
        user_info.setTextFormat(Qt.RichText)
        user_info.setStyleSheet(f"font-size: {int(13*get_scale())}px; color: #2c3e50;")
        header_layout.addWidget(user_info)

        header_layout.addStretch()

        self.label_time = QLabel()
        self.label_time.setStyleSheet(f"font-size: {int(12*get_scale())}px; color: #7f8c8d;")
        header_layout.addWidget(self.label_time)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._update_time)
        self._timer.start(1000)
        self._update_time()

        btn_logout = QPushButton("退出登录")
        header_s = get_scale()
        btn_logout.setStyleSheet(
            f"QPushButton {{ background-color: transparent; color: #e74c3c; "
            f"border: 1px solid #e74c3c; padding: {int(6*header_s)}px {int(18*header_s)}px; "
            f"font-size: {int(13*header_s)}px; }}"
            f"QPushButton:hover {{ background-color: #fdecea; }}")
        btn_logout.clicked.connect(self._do_logout)
        header_layout.addWidget(btn_logout)

        layout.addWidget(header)

        # ── Tab 页 ──
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)

        # Tab 0: 检测
        self.detection_tab = DetectionTab()
        self.tabs.addTab(self.detection_tab, "🔍 检测")

        # Tab 1: 数据管理
        self.data_tab = DataManagementTab(
            self.record_svc, self.audit_svc, self.model_config,
            current_user_id=self.user["id"],
        )
        self.tabs.addTab(self.data_tab, "📋 数据管理")

        # Tab 2: 统计分析
        self.stats_tab = StatisticsTab(self.stats_svc)
        self.tabs.addTab(self.stats_tab, "📊 统计分析")

        # Tab 3: 用户管理
        self.user_tab = UserManagementTab(
            self.auth_svc, self.audit_svc, self.user["id"]
        )
        self.tabs.addTab(self.user_tab, "👥 用户管理")

        # Tab 4: AI 分析
        self.ai_tab = AIAnalysisTab(
            self.db, rag_service=self.rag_service,
            secret_store=getattr(self.parent(), "secret_store", None),
        )
        self.tabs.addTab(self.ai_tab, "🤖 AI 分析")

        # Tab 5: 知识库
        self.knowledge_tab = KnowledgeTab(rag_service=self.rag_service)
        self.tabs.addTab(self.knowledge_tab, "📚 知识库")

        # 切换 Tab 时自动刷新
        self.tabs.currentChanged.connect(self._on_tab_changed)

        layout.addWidget(self.tabs, 1)

        # ── 状态栏 ──
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪")

    def _update_time(self):
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.label_time.setText(f"📅 {now}")

    # ── 视图菜单 ──────────────────────────────────────────

    def _setup_scale_menu(self):
        """在菜单栏添加「视图 → 字体大小」缩放选择"""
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

    # ── 信号 ──────────────────────────────────────────────

    def _connect_signals(self):
        # 检测完成 → 保存
        panel = self.detection_tab.get_panel()
        panel.detection_complete.connect(self._on_detection_complete)

        # 数据管理变更 → 刷新统计
        self.data_tab.data_changed.connect(lambda: self.stats_tab.refresh())

        # 用户管理变更 → 刷新数据管理（操作员列表可能变化）
        self.user_tab.user_changed.connect(lambda: self.data_tab.refresh())

    def _on_detection_complete(self, result: dict):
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
                },
            )
            self.status_bar.showMessage(
                f"检测记录已保存 #{record_id}  |  "
                f"{result['label_text']}  |  置信度 {result['confidence'] * 100:.1f}%"
            )
        except Exception as e:
            self.status_bar.showMessage(f"保存失败：{e}")

    def _on_tab_changed(self, index: int):
        """切换 Tab 时自动刷新对应页面"""
        if index == 1:
            self.data_tab.refresh()
        elif index == 2:
            self.stats_tab.refresh()
        elif index == 3:
            self.user_tab.refresh()
        elif index == 4:
            self.ai_tab.refresh()
        elif index == 5:
            self.knowledge_tab.refresh()

    def _do_logout(self):
        self.audit_svc.log(self.user["id"], "logout")
        self._timer.stop()
        self.logout_requested.emit()
        self.close()
