from services.audit_service import AuditService
from services.auth_service import AuthService
from services.detection_service import DetectionService
from services.record_service import RecordService
from services.stats_service import StatsService
from ui.admin_dashboard import AdminDashboard


def test_admin_can_create_every_workspace_offscreen(qtbot, temp_db):
    auth = AuthService(temp_db)
    user, error = auth.create_user("admin", "secure123", "admin", "管理员")
    assert error is None
    window = AdminDashboard(user, temp_db, auth, DetectionService(temp_db), RecordService(temp_db), StatsService(temp_db), AuditService(temp_db))
    qtbot.addWidget(window)
    window.resize(1366, 768); window.show(); qtbot.wait(20)
    for key in ("detection", "data", "statistics", "users", "ai", "knowledge"):
        window.show_page(key)
        assert window.stack.currentWidget() is window._pages[key]
    assert window.shutdown()
