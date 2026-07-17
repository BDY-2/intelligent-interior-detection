from __future__ import annotations

import argparse
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

CAPTURE_PAGES = (
    "detection",
    "data",
    "statistics",
    "users",
    "ai",
    "knowledge",
)


def parse_size(value: str) -> tuple[int, int]:
    try:
        width, height = (int(part) for part in value.lower().split("x", 1))
    except (TypeError, ValueError) as exc:
        raise ValueError("size must use WIDTHxHEIGHT, for example 1920x1080") from exc
    if width <= 0 or height <= 0:
        raise ValueError("width and height must be positive")
    return width, height


def settle_layout(app) -> None:
    app.processEvents()
    app.processEvents()


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--size", default="1920x1080")
    parser.add_argument("--dpi", type=int, default=100)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ["QT_SCALE_FACTOR"] = str(args.dpi / 100)
    from PyQt5.QtCore import Qt
    from PyQt5.QtWidgets import QApplication
    from database.db_manager import DatabaseManager
    from services.audit_service import AuditService
    from services.auth_service import AuthService
    from services.detection_service import DetectionService
    from services.record_service import RecordService
    from services.stats_service import StatsService
    from ui.admin_dashboard import AdminDashboard
    from ui.login_dialog import LoginDialog
    from ui_system.responsive import logical_size, metrics_for_width
    from ui_system.theme import build_stylesheet, install_application_font
    physical_width, physical_height = parse_size(args.size)
    width, height = logical_size(physical_width, physical_height, args.dpi)
    if QApplication.instance() is None:
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app = QApplication.instance() or QApplication([])
    app.setStyle("Fusion")
    install_application_font(app)
    app.setStyleSheet(build_stylesheet(metrics_for_width(width)))
    args.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        db = DatabaseManager(str(Path(temp) / "capture.db"))
        auth = AuthService(db)
        user, _ = auth.create_user(
            "admin", "secure123", "admin", "质量管理员"
        )
        login = LoginDialog(auth)
        login.show()
        settle_layout(app)
        login.grab().save(str(args.output / "login.png"))
        login.close()

        window = AdminDashboard(
            user,
            db,
            auth,
            DetectionService(db),
            RecordService(db),
            StatsService(db),
            AuditService(db),
        )
        window.resize(width, height)
        window.show()
        settle_layout(app)
        for key in CAPTURE_PAGES:
            window.show_page(key)
            settle_layout(app)
            window.grab().save(str(args.output / f"admin-{key}.png"))
        window.shutdown()
        window.close()
        db.close()
    return 0


if __name__ == "__main__": raise SystemExit(main())
