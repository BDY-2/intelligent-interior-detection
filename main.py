"""智能内饰识别平台 — 应用入口"""

import sys
import os
import json

# 将 src 目录加入搜索路径
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

# 必须最先加载 onnxruntime
__import__("inference_engine")

from PyQt5.QtWidgets import QApplication, QMessageBox
from PyQt5.QtCore import Qt

from database.db_manager import DatabaseManager
from services.audit_service import AuditService
from services.auth_service import AuthService
from services.detection_service import DetectionService
from services.record_service import RecordService
from services.stats_service import StatsService

from services.rag_service import RAGService
from runtime.paths import RuntimePaths
from runtime.preflight import run_preflight
from runtime.logging_config import configure_logging
from security.secret_store import SecretStore
from runtime.app_instance import SingleInstanceGuard

from ui.styles import get_stylesheet, set_scale, get_scale, set_scale_callback
from ui.login_dialog import LoginDialog
from ui.first_run_dialog import FirstRunDialog
from ui.worker_window import WorkerWindow
from ui.admin_dashboard import AdminDashboard
from ui_system.theme import install_application_font

# ── 缩放配置 ──────────────────────────────────────────
CONFIG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config")
SCALE_CONFIG_PATH = os.path.join(CONFIG_DIR, "app_config.json")


def _load_saved_scale() -> float:
    """从配置文件读取用户保存的缩放偏好"""
    try:
        if os.path.exists(SCALE_CONFIG_PATH):
            with open(SCALE_CONFIG_PATH, "r", encoding="utf-8") as f:
                cfg = json.load(f)
                scale = float(cfg.get("font_scale", 0))
                if 0.8 <= scale <= 2.4:
                    return scale
    except Exception:
        pass
    return 0  # 0 表示未设置


def _save_scale(scale: float):
    """保存缩放偏好到配置文件"""
    os.makedirs(CONFIG_DIR, exist_ok=True)
    cfg = {}
    if os.path.exists(SCALE_CONFIG_PATH):
        try:
            with open(SCALE_CONFIG_PATH, "r", encoding="utf-8") as f:
                cfg = json.load(f)
        except Exception:
            pass
    cfg["font_scale"] = scale
    with open(SCALE_CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def _detect_scale(app: QApplication) -> float:
    """根据屏幕 DPI 推算最佳缩放因子"""
    saved = _load_saved_scale()
    if saved > 0:
        return saved

    try:
        screen = app.primaryScreen()
        if screen:
            dpi = screen.logicalDotsPerInch()
            # 96 = 100%, 125%=120dpi, 150%=144dpi, 175%=168dpi, 200%=192dpi
            scale = dpi / 96.0
            scale = max(0.8, min(2.4, scale))
            return round(scale, 1)
    except Exception:
        pass
    return 1.0


# ═══════════════════════════════════════════════════════════

class AppController:
    """应用流程控制器：管理登录 → 工作 → 登出循环"""

    def __init__(self, app=None):
        self.app = app or QApplication.instance() or QApplication(sys.argv)
        self.app.setStyle("Fusion")
        install_application_font(self.app)
        self.runtime_paths = RuntimePaths.from_root(os.path.dirname(os.path.abspath(__file__)))
        configure_logging(self.runtime_paths.logs_dir)
        self.secret_store = SecretStore()
        self.secret_store.migrate_plaintext(self.runtime_paths.config_dir / "api_key.json")

        # 缩放系统
        self._current_scale = _detect_scale(self.app)
        set_scale(self._current_scale)
        self.app.setStyleSheet(get_stylesheet(self._current_scale))
        set_scale_callback(self._on_scale_changed)

        # 数据层
        self.db = DatabaseManager()

        # 服务层
        self.audit_svc = AuditService(self.db)
        self.auth_svc = AuthService(self.db)
        self.detection_svc = DetectionService(self.db)
        self.record_svc = RecordService(self.db)
        self.stats_svc = StatsService(self.db)

        # RAG 知识检索服务
        self._init_rag_service()

        self.current_window = None

    def _on_scale_changed(self, new_scale: float):
        """缩放变更 → 刷新样式 + 持久化"""
        self.app.setStyleSheet(get_stylesheet(new_scale))
        _save_scale(new_scale)

    def _init_rag_service(self):
        """初始化 RAG 知识检索服务，从 config 加载 API Key"""
        project_root = os.path.dirname(os.path.abspath(__file__))
        chroma_path = os.path.join(project_root, "data", "chroma_db")

        embed_key = self.secret_store.get("embedding_api_key") or ""

        self.rag_service = RAGService(
            persist_dir=chroma_path,
            api_key=embed_key,
        )

        # 后台建索引（不阻塞 UI 启动）
        if self.rag_service.is_ready():
            import threading
            def _build_index():
                try:
                    stats = self.rag_service.rebuild_index()
                    print(f"[RAG] 初始索引完成: {stats['total_chunks']} 块, "
                          f"{stats['files_processed']} 文件")
                    if stats.get("errors"):
                        for e in stats["errors"]:
                            print(f"[RAG] 警告: {e}")
                except Exception as e:
                    print(f"[RAG] 索引构建失败: {e}")
            threading.Thread(target=_build_index, daemon=True).start()

    def run(self):
        # 首次运行 → 创建管理员
        if self.db.is_first_run():
            if not self._show_first_run():
                return 1

        while True:
            user = self._show_login()
            if user is None:
                break

            self.audit_svc.log(user["id"], "login")

            if user["role"] == "admin":
                window = AdminDashboard(
                    user, self.db, self.auth_svc,
                    self.detection_svc, self.record_svc,
                    self.stats_svc, self.audit_svc,
                    rag_service=self.rag_service,
                )
            else:
                window = WorkerWindow(
                    user, self.db,
                    self.detection_svc, self.audit_svc,
                )

            window.logout_requested.connect(self._on_logout)
            self.current_window = window
            window.showMaximized()
            self.app.exec_()

            if not hasattr(self, "_relogin") or not self._relogin:
                break
            self._relogin = False

        self.db.close()
        return 0

    def _show_first_run(self) -> bool:
        dlg = FirstRunDialog(self.auth_svc)
        if dlg.exec_():
            user = self.auth_svc.get_active_users(role="admin")
            if user:
                self.audit_svc.log(
                    user[0]["id"], "create_user", "users",
                    details={"action": "system_init", "role": "admin"}
                )
            return True
        return False

    def _show_login(self) -> dict | None:
        dlg = LoginDialog(self.auth_svc)
        if dlg.exec_():
            return dlg.get_user()
        return None

    def _on_logout(self):
        self._relogin = True
        if self.current_window:
            self.current_window.shutdown()
            self.current_window.hide()
        self.app.quit()


def main():
    root = os.path.dirname(os.path.abspath(__file__))
    guard = SingleInstanceGuard()
    app = QApplication.instance() or QApplication(sys.argv)
    if not guard.acquire():
        QMessageBox.warning(None, "程序已在运行", "检测到另一个智能内饰识别实例。请切换到已打开的窗口。")
        return 3
    report = run_preflight(RuntimePaths.from_root(root), mode="base")
    if not report.ok:
        QMessageBox.critical(None, "启动检查失败", report.format_for_user())
        guard.release()
        return 2
    try:
        controller = AppController(app)
        return controller.run()
    finally:
        guard.release()


if __name__ == "__main__":
    sys.exit(main())
