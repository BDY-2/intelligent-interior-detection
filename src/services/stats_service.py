"""统计服务 — 检测数据聚合分析"""

from database.db_manager import DatabaseManager
from services.result_semantics import PASS_SQL


class StatsService:
    """统计分析：合格率、趋势、车型/操作员维度"""

    def __init__(self, db: DatabaseManager):
        self.db = db

    # ── KPI 概览 ──────────────────────────────────────────

    def get_summary(self, start_date: str = None, end_date: str = None) -> dict:
        """返回指定日期范围内的总数、合格数、不合格数、合格率"""
        conditions = ["is_deleted = 0"]
        params = []

        if start_date:
            conditions.append("created_at >= ?")
            params.append(start_date)
        if end_date:
            conditions.append("created_at <= ?")
            params.append(end_date + " 23:59:59")

        where = " AND ".join(conditions)
        row = self.db.fetch_one(
            f"""SELECT
                    COUNT(*) AS total,
                    SUM(CASE WHEN {PASS_SQL} THEN 1 ELSE 0 END) AS pass,
                    SUM(CASE WHEN NOT ({PASS_SQL}) THEN 1 ELSE 0 END) AS fail
                FROM detection_records
                WHERE {where}""",
            tuple(params),
        )

        total = row["total"] or 0
        pass_count = row["pass"] or 0
        fail_count = row["fail"] or 0
        pass_rate = (pass_count / total * 100) if total > 0 else 0.0

        return {
            "total": total,
            "pass": pass_count,
            "fail": fail_count,
            "pass_rate": round(pass_rate, 1),
            "pass_rate_pct": f"{pass_rate:.1f}%",
        }

    # ── 每日趋势 ──────────────────────────────────────────

    def get_daily_trend(
        self, start_date: str = None, end_date: str = None
    ) -> list[dict]:
        """每日检测趋势"""
        conditions = ["is_deleted = 0"]
        params = []

        if start_date:
            conditions.append("created_at >= ?")
            params.append(start_date)
        if end_date:
            conditions.append("created_at <= ?")
            params.append(end_date + " 23:59:59")

        where = " AND ".join(conditions)
        return self.db.fetch_all(
            f"""SELECT
                    batch_number AS date,
                    COUNT(*) AS total,
                    SUM(CASE WHEN {PASS_SQL} THEN 1 ELSE 0 END) AS pass,
                    SUM(CASE WHEN NOT ({PASS_SQL}) THEN 1 ELSE 0 END) AS fail,
                    ROUND(
                        CAST(SUM(CASE WHEN {PASS_SQL} THEN 1 ELSE 0 END) AS REAL)
                        / COUNT(*) * 100, 1
                    ) AS pass_rate
                FROM detection_records
                WHERE {where}
                GROUP BY batch_number
                ORDER BY batch_number ASC""",
            tuple(params),
        )

    # ── 车型维度 ──────────────────────────────────────────

    def get_vehicle_breakdown(
        self, start_date: str = None, end_date: str = None
    ) -> list[dict]:
        """按车型统计"""
        conditions = ["is_deleted = 0"]
        params = []

        if start_date:
            conditions.append("created_at >= ?")
            params.append(start_date)
        if end_date:
            conditions.append("created_at <= ?")
            params.append(end_date + " 23:59:59")

        where = " AND ".join(conditions)
        return self.db.fetch_all(
            f"""SELECT
                    vehicle,
                    COUNT(*) AS total,
                    SUM(CASE WHEN {PASS_SQL} THEN 1 ELSE 0 END) AS pass,
                    SUM(CASE WHEN NOT ({PASS_SQL}) THEN 1 ELSE 0 END) AS fail
                FROM detection_records
                WHERE {where}
                GROUP BY vehicle
                ORDER BY total DESC""",
            tuple(params),
        )

    # ── 操作员维度 ────────────────────────────────────────

    def get_operator_stats(
        self, start_date: str = None, end_date: str = None
    ) -> list[dict]:
        """按操作员统计"""
        conditions = ["r.is_deleted = 0"]
        params = []

        if start_date:
            conditions.append("r.created_at >= ?")
            params.append(start_date)
        if end_date:
            conditions.append("r.created_at <= ?")
            params.append(end_date + " 23:59:59")

        where = " AND ".join(conditions)
        return self.db.fetch_all(
            f"""SELECT
                    u.display_name AS operator_name,
                    u.username,
                    COUNT(*) AS total,
                    SUM(CASE WHEN {PASS_SQL.replace('class_name', 'r.class_name')} THEN 1 ELSE 0 END) AS pass,
                    SUM(CASE WHEN NOT ({PASS_SQL.replace('class_name', 'r.class_name')}) THEN 1 ELSE 0 END) AS fail
                FROM detection_records r
                JOIN users u ON r.operator_id = u.id
                WHERE {where}
                GROUP BY r.operator_id
                ORDER BY total DESC""",
            tuple(params),
        )

    # ── 小时分布 ──────────────────────────────────────────

    def get_hourly_distribution(self, date_str: str = None) -> list[dict]:
        """某天的小时分布"""
        if date_str is None:
            from datetime import date
            date_str = date.today().isoformat()

        return self.db.fetch_all(
            """SELECT
                    CAST(strftime('%H', created_at) AS INTEGER) AS hour,
                    COUNT(*) AS total,
                    SUM(CASE WHEN {PASS_SQL} THEN 1 ELSE 0 END) AS pass,
                    SUM(CASE WHEN NOT ({PASS_SQL}) THEN 1 ELSE 0 END) AS fail
                FROM detection_records
                WHERE is_deleted = 0 AND batch_number = ?
                GROUP BY hour
                ORDER BY hour ASC""",
            (date_str,),
        )
