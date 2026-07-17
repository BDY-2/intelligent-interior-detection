"""Administrator full-screen industrial console."""

import json
from pathlib import Path

from database.db_manager import DatabaseManager
from services.audit_service import AuditService
from services.auth_service import AuthService
from services.detection_service import DetectionService
from services.record_service import RecordService
from services.stats_service import StatsService
from ui.tabs.detection_tab import DetectionTab
from ui.ai_analysis_workspace import AIAnalysisWorkspace
from ui.data_management_workspace import DataManagementWorkspace
from ui.knowledge_workspace import KnowledgeWorkspace
from ui.statistics_workspace import StatisticsWorkspace
from ui.user_management_workspace import UserManagementWorkspace
from ui_system.app_shell import AppShell, PageSpec
from ui_system.status_bar import StatusState


class AdminDashboard(AppShell):
    def __init__(self, user: dict, db: DatabaseManager, auth_service: AuthService,
                 detection_service: DetectionService, record_service: RecordService,
                 stats_service: StatsService, audit_service: AuditService,
                 rag_service=None, parent=None):
        self.db = db; self.auth_svc = auth_service; self.detection_svc = detection_service
        self.record_svc = record_service; self.stats_svc = stats_service; self.audit_svc = audit_service; self.rag_service = rag_service
        root = Path(__file__).resolve().parents[2]
        self.model_config = json.loads((root / "config" / "model_config.json").read_text(encoding="utf-8"))
        super().__init__("admin", user, parent)
        self.register_page(PageSpec("detection", "实时检测", "detection", self._make_detection, ("admin", "worker"), "工作区"))
        self.register_page(PageSpec("data", "数据管理", "data", self._make_data, ("admin",), "工作区"))
        self.register_page(PageSpec("statistics", "统计分析", "statistics", lambda: StatisticsWorkspace(self.stats_svc), ("admin",), "工作区"))
        self.register_page(PageSpec("users", "用户管理", "users", lambda: UserManagementWorkspace(self.auth_svc, self.audit_svc, self.user["id"]), ("admin",), "管理"))
        self.register_page(PageSpec("ai", "质量分析", "ai", lambda: AIAnalysisWorkspace(self.db, rag_service=self.rag_service), ("admin",), "管理"))
        self.register_page(PageSpec("knowledge", "知识库", "knowledge", lambda: KnowledgeWorkspace(rag_service=self.rag_service), ("admin",), "管理"))
        self.logout_requested.connect(self._audit_logout)
        self.system_status.set_status("database", StatusState.READY, "已连接")
        self.system_status.set_status("model", StatusState.READY, "已校验")
        self.system_status.set_status("camera", StatusState.UNKNOWN, "未连接")
        self.system_status.set_status("mcp", StatusState.UNKNOWN, "检查中")
        self.system_status.set_status("knowledge", StatusState.READY if rag_service else StatusState.WARNING, "可用" if rag_service else "未配置")
        self.show_page("detection")

    def _make_detection(self):
        page = DetectionTab(self.detection_svc)
        page.detection_complete.connect(self._on_detection_complete)
        return page

    def _make_data(self):
        return DataManagementWorkspace(self.record_svc, self.audit_svc, self.model_config, current_user_id=self.user["id"])

    def _on_detection_complete(self, result: dict):
        try:
            record_id = self.detection_svc.save_record(result, result.get("image_path", ""), self.user["id"], result.get("workstation", ""))
            self.audit_svc.log(self.user["id"], "create_record", "detection_records", record_id, {"vehicle": result["vehicle"], "content": result["content"], "result": result["label_text"]})
            result["record_id"] = record_id
            self.system_status.show_message(f"记录 #{record_id} 已保存 · {result['label_text']} · {result['confidence']*100:.1f}%")
        except Exception as exc:
            self.system_status.show_message(f"记录保存失败：{exc}")

    def _audit_logout(self):
        self.audit_svc.log(self.user["id"], "logout")
