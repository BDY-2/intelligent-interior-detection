from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main(argv=None):
    parser = argparse.ArgumentParser(); parser.add_argument("--size", default="1920x1080"); parser.add_argument("--dpi", type=int, default=100); parser.add_argument("--output", type=Path, required=True); args = parser.parse_args(argv)
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen"); os.environ["QT_SCALE_FACTOR"] = str(args.dpi / 100)
    from PyQt5.QtWidgets import QApplication
    from database.db_manager import DatabaseManager
    from services.audit_service import AuditService
    from services.auth_service import AuthService
    from services.detection_service import DetectionService
    from services.record_service import RecordService
    from services.stats_service import StatsService
    from ui.admin_dashboard import AdminDashboard
    from ui.login_dialog import LoginDialog
    from ui_system.theme import build_stylesheet, install_application_font
    width, height = map(int, args.size.lower().split("x")); app = QApplication.instance() or QApplication([]); install_application_font(app); app.setStyleSheet(build_stylesheet(args.dpi / 100)); args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        db = DatabaseManager(str(Path(temp) / "capture.db")); auth = AuthService(db); user, _ = auth.create_user("admin", "secure123", "admin", "质量管理员")
        login = LoginDialog(auth); login.show(); app.processEvents(); login.grab().save(str(args.output / "login.png")); login.close()
        window = AdminDashboard(user, db, auth, DetectionService(db), RecordService(db), StatsService(db), AuditService(db)); window.resize(width, height); window.show(); app.processEvents()
        for key in ("detection", "data", "statistics", "users", "ai", "knowledge"):
            window.show_page(key); app.processEvents(); window.grab().save(str(args.output / f"admin-{key}.png"))
        window.shutdown(); window.close(); db.close()
    return 0


if __name__ == "__main__": raise SystemExit(main())
