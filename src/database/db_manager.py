"""SQLite 数据库管理器 — 连接、建表、迁移"""

import os
import sqlite3
import threading
from contextlib import contextmanager


class DatabaseManager:
    """管理 SQLite 数据库连接与 Schema"""

    SCHEMA_SQL = """
    PRAGMA journal_mode=WAL;
    PRAGMA foreign_keys=ON;

    CREATE TABLE IF NOT EXISTS users (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        username        TEXT    NOT NULL UNIQUE,
        password_hash   TEXT    NOT NULL,
        role            TEXT    NOT NULL CHECK(role IN ('admin', 'worker')),
        display_name    TEXT    NOT NULL DEFAULT '',
        is_active       INTEGER NOT NULL DEFAULT 1,
        created_at      TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
        updated_at      TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
    );

    CREATE TABLE IF NOT EXISTS detection_records (
        id                INTEGER PRIMARY KEY AUTOINCREMENT,
        vehicle           TEXT    NOT NULL,
        content           TEXT    NOT NULL,
        workstation       TEXT    NOT NULL DEFAULT '',
        image_path        TEXT    NOT NULL DEFAULT '',
        class_id          INTEGER NOT NULL,
        class_name        TEXT    NOT NULL DEFAULT '',
        label_text        TEXT    NOT NULL DEFAULT '',
        confidence        REAL    NOT NULL,
        inference_time_ms REAL    NOT NULL,
        batch_number      TEXT    NOT NULL,
        operator_id       INTEGER NOT NULL,
        remark            TEXT    NOT NULL DEFAULT '',
        task_type         TEXT    NOT NULL DEFAULT '',
        reviewed_by       INTEGER,
        reviewed_at       TEXT,
        is_deleted        INTEGER NOT NULL DEFAULT 0,
        created_at        TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
        FOREIGN KEY (operator_id) REFERENCES users(id),
        FOREIGN KEY (reviewed_by)  REFERENCES users(id)
    );

    CREATE INDEX IF NOT EXISTS idx_records_batch
        ON detection_records(batch_number);
    CREATE INDEX IF NOT EXISTS idx_records_operator
        ON detection_records(operator_id);
    CREATE INDEX IF NOT EXISTS idx_records_created
        ON detection_records(created_at);
    CREATE INDEX IF NOT EXISTS idx_records_vehicle
        ON detection_records(vehicle);
    CREATE INDEX IF NOT EXISTS idx_records_result
        ON detection_records(class_id);
    CREATE INDEX IF NOT EXISTS idx_records_deleted
        ON detection_records(is_deleted);
    CREATE INDEX IF NOT EXISTS idx_records_workstation
        ON detection_records(workstation);
    CREATE INDEX IF NOT EXISTS idx_records_task_type
        ON detection_records(task_type);

    CREATE TABLE IF NOT EXISTS audit_log (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id     INTEGER NOT NULL,
        action      TEXT    NOT NULL,
        table_name  TEXT,
        record_id   INTEGER,
        details     TEXT    NOT NULL DEFAULT '{}',
        ip_address  TEXT    NOT NULL DEFAULT '',
        created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
        FOREIGN KEY (user_id) REFERENCES users(id)
    );

    CREATE INDEX IF NOT EXISTS idx_audit_user
        ON audit_log(user_id);
    CREATE INDEX IF NOT EXISTS idx_audit_table
        ON audit_log(table_name, record_id);
    CREATE INDEX IF NOT EXISTS idx_audit_action
        ON audit_log(action);
    CREATE INDEX IF NOT EXISTS idx_audit_created
        ON audit_log(created_at);
    """

    def __init__(self, db_path: str = None):
        if db_path is None:
            project_root = os.path.dirname(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            )
            data_dir = os.path.join(project_root, "data")
            os.makedirs(data_dir, exist_ok=True)
            db_path = os.path.join(data_dir, "detection.db")

        self._db_path = db_path
        self._local = threading.local()
        self._init_schema()

    # ── 连接管理 ──────────────────────────────────────────

    def get_connection(self) -> sqlite3.Connection:
        """返回当前线程的数据库连接，自动创建"""
        if not hasattr(self._local, "conn") or self._local.conn is None:
            self._local.conn = sqlite3.connect(self._db_path)
            self._local.conn.row_factory = sqlite3.Row
            self._local.conn.execute("PRAGMA foreign_keys = ON")
            self._local.conn.execute("PRAGMA busy_timeout = 5000")
            self._local.conn.execute("PRAGMA journal_mode = WAL")
        return self._local.conn

    def close(self):
        """关闭当前线程的数据库连接"""
        if hasattr(self._local, "conn") and self._local.conn is not None:
            self._local.conn.close()
            self._local.conn = None

    # ── Schema ────────────────────────────────────────────

    def _init_schema(self):
        """执行建表语句（幂等）"""
        conn = self.get_connection()
        conn.executescript(self.SCHEMA_SQL)
        conn.commit()
        self._migrate()

    def _migrate(self):
        """增量迁移：为旧数据库补充新列"""
        conn = self.get_connection()
        # v1→v2: 添加 workstation 列
        try:
            conn.execute(
                "ALTER TABLE detection_records ADD COLUMN workstation TEXT NOT NULL DEFAULT ''"
            )
            conn.commit()
        except sqlite3.OperationalError as exc:
            if "duplicate column name" not in str(exc).lower():
                raise

        # v2→v3: 添加 task_type 列
        try:
            conn.execute(
                "ALTER TABLE detection_records ADD COLUMN task_type TEXT NOT NULL DEFAULT ''"
            )
            conn.commit()
        except sqlite3.OperationalError as exc:
            if "duplicate column name" not in str(exc).lower():
                raise

    # ── 首次运行检测 ──────────────────────────────────────

    def is_first_run(self) -> bool:
        """users 表中无 admin 记录则为首次运行"""
        row = self.fetch_one(
            "SELECT COUNT(*) AS cnt FROM users WHERE role = 'admin'"
        )
        return row["cnt"] == 0

    # ── 通用查询 ──────────────────────────────────────────

    def execute(self, sql: str, params: tuple = ()) -> sqlite3.Cursor:
        conn = self.get_connection()
        return conn.execute(sql, params)

    def execute_many(self, sql: str, params_list: list) -> sqlite3.Cursor:
        conn = self.get_connection()
        return conn.executemany(sql, params_list)

    def fetch_one(self, sql: str, params: tuple = ()) -> dict | None:
        conn = self.get_connection()
        row = conn.execute(sql, params).fetchone()
        return dict(row) if row else None

    def fetch_all(self, sql: str, params: tuple = ()) -> list[dict]:
        conn = self.get_connection()
        rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    def commit(self):
        self.get_connection().commit()

    @contextmanager
    def transaction(self):
        """Commit a write group atomically and always roll back failures."""
        conn = self.get_connection()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
