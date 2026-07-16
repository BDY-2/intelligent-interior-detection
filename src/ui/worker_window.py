"""Operator full-screen detection console."""

from services.audit_service import AuditService
from services.detection_service import DetectionService
from ui.tabs.detection_tab import DetectionTab
from ui_system.app_shell import AppShell, PageSpec
from ui_system.status_bar import StatusState


class WorkerWindow(AppShell):
    def __init__(self, user: dict, db, detection_service: DetectionService, audit_service: AuditService, parent=None):
        self.db = db; self.detection_svc = detection_service; self.audit_svc = audit_service
        super().__init__("worker", user, parent)
        self.register_page(PageSpec("detection", "实时检测", "detection", self._make_detection, ("admin", "worker")))
        self.logout_requested.connect(lambda: self.audit_svc.log(self.user["id"], "logout"))
        self.system_status.set_status("database", StatusState.READY, "已连接")
        self.system_status.set_status("model", StatusState.READY, "已校验")
        self.show_page("detection")

    def _make_detection(self):
        page = DetectionTab(self.detection_svc); page.detection_complete.connect(self._save_result); return page

    def _save_result(self, result):
        try:
            record_id = self.detection_svc.save_record(result, result.get("image_path", ""), self.user["id"], result.get("workstation", ""))
            self.audit_svc.log(self.user["id"], "create_record", "detection_records", record_id, {"result": result["label_text"]})
            self.system_status.show_message(f"记录 #{record_id} 已保存 · {result['label_text']}")
        except Exception as exc:
            self.system_status.show_message(f"保存失败：{exc}")
