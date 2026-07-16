"""审计日志服务"""

import json
from database.db_manager import DatabaseManager


class AuditService:
    """审计追踪：记录所有关键操作"""

    def __init__(self, db: DatabaseManager):
        self.db = db

    def log(
        self,
        user_id: int,
        action: str,
        table_name: str = None,
        record_id: int = None,
        details: dict = None,
    ) -> None:
        """记录一条审计日志；审计失败必须由调用方处理。"""
        if user_id <= 0 or self.db.fetch_one("SELECT id FROM users WHERE id = ?", (user_id,)) is None:
            raise ValueError("审计日志必须关联有效用户")
        with self.db.transaction() as conn:
            conn.execute(
                """INSERT INTO audit_log (user_id, action, table_name, record_id, details)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    user_id,
                    action,
                    table_name,
                    record_id,
                    json.dumps(details or {}, ensure_ascii=False),
                ),
            )

    def query(
        self,
        user_id: int = None,
        action: str = None,
        start_date: str = None,
        end_date: str = None,
        limit: int = 200,
    ) -> list[dict]:
        """查询审计日志"""
        conditions = []
        params = []

        if user_id is not None:
            conditions.append("a.user_id = ?")
            params.append(user_id)
        if action:
            conditions.append("a.action = ?")
            params.append(action)
        if start_date:
            conditions.append("a.created_at >= ?")
            params.append(start_date)
        if end_date:
            conditions.append("a.created_at <= ?")
            params.append(end_date + " 23:59:59")

        where = " AND ".join(conditions) if conditions else "1=1"
        sql = f"""SELECT a.*, u.username, u.display_name
                   FROM audit_log a
                   LEFT JOIN users u ON a.user_id = u.id
                  WHERE {where}
                  ORDER BY a.created_at DESC
                  LIMIT ?"""
        params.append(limit)
        return self.db.fetch_all(sql, tuple(params))
