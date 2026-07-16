"""记录服务 — 检测记录的查询、编辑、删除、导出"""

import csv
import json
import os

from database.db_manager import DatabaseManager
from services.record_filters import RecordFilters
from dataclasses import dataclass


@dataclass(frozen=True)
class RecordPage:
    items: tuple[dict, ...]
    total: int
    page: int
    page_size: int


class RecordService:
    """检测记录管理"""

    def __init__(self, db: DatabaseManager):
        self.db = db

    # ── 查询 ──────────────────────────────────────────────

    def query(
        self,
        *,
        batch_number: str = None,
        vehicle: str = None,
        content: str = None,
        workstation: str = None,
        class_id: int = None,
        operator_id: int = None,
        start_date: str = None,
        end_date: str = None,
        search_text: str = None,
        include_deleted: bool = False,
        limit: int = 500,
        offset: int = 0,
    ) -> list[dict]:
        """向后兼容的筛选查询。"""
        filters = RecordFilters(
            batch_number=batch_number, vehicle=vehicle, content=content,
            workstation=workstation, class_id=class_id, operator_id=operator_id,
            start_date=start_date, end_date=end_date, search_text=search_text,
            include_deleted=include_deleted,
        )
        where, filter_params = filters.to_where_clause()
        sql = f"""SELECT r.*, u.username AS operator_name, u.display_name AS operator_display
                   FROM detection_records r
                   LEFT JOIN users u ON r.operator_id = u.id
                  WHERE {where}
                  ORDER BY r.created_at DESC
                  LIMIT ? OFFSET ?"""
        return self.db.fetch_all(sql, filter_params + (limit, offset))

    def query_page(self, filters: RecordFilters, page: int, page_size: int) -> RecordPage:
        if page < 1:
            raise ValueError("page must be at least 1")
        if not 1 <= page_size <= 500:
            raise ValueError("page_size must be between 1 and 500")
        where, params = filters.to_where_clause()
        total_row = self.db.fetch_one(
            f"SELECT COUNT(*) AS cnt FROM detection_records r WHERE {where}", params
        )
        sql = f"""SELECT r.*, u.username AS operator_name, u.display_name AS operator_display
                    FROM detection_records r
                    LEFT JOIN users u ON r.operator_id = u.id
                    WHERE {where}
                    ORDER BY r.created_at DESC
                    LIMIT ? OFFSET ?"""
        rows = self.db.fetch_all(sql, params + (page_size, (page - 1) * page_size))
        return RecordPage(tuple(rows), int(total_row["cnt"] if total_row else 0), page, page_size)

    def query_for_export(self, filters: RecordFilters) -> list[dict]:
        where, params = filters.to_where_clause()
        return self.db.fetch_all(
            f"""SELECT r.*, u.username AS operator_name, u.display_name AS operator_display
                 FROM detection_records r LEFT JOIN users u ON r.operator_id = u.id
                 WHERE {where} ORDER BY r.created_at DESC""",
            params,
        )

    def get_by_id(self, record_id: int) -> dict | None:
        """获取单条记录"""
        return self.db.fetch_one(
            """SELECT r.*, u.username AS operator_name, u.display_name AS operator_display
                FROM detection_records r
                LEFT JOIN users u ON r.operator_id = u.id
               WHERE r.id = ?""",
            (record_id,),
        )

    def get_count(self, **filters) -> int:
        """获取筛选条件下的记录总数"""
        valid = {name: value for name, value in filters.items() if name in RecordFilters.__dataclass_fields__}
        where, params = RecordFilters(**valid).to_where_clause()
        sql = f"SELECT COUNT(*) AS cnt FROM detection_records r WHERE {where}"
        row = self.db.fetch_one(sql, params)
        return row["cnt"] if row else 0

    # ── 修改 ──────────────────────────────────────────────

    def update_record(
        self, record_id: int, data: dict, user_id: int
    ) -> str | None:
        """
        更新检测记录。data 可包含: vehicle, content, class_id, class_name, remark。
        自动记录审计日志的 old→new 差异。
        """
        old = self.db.fetch_one(
            "SELECT * FROM detection_records WHERE id = ?", (record_id,)
        )
        if old is None:
            return "记录不存在"
        if old["is_deleted"]:
            return "记录已删除，请先恢复"

        allowed = ["vehicle", "content", "class_id", "class_name", "remark"]
        updates = []
        params = []
        old_vals = {}
        new_vals = {}

        for key in allowed:
            if key in data:
                old_vals[key] = old[key]
                new_vals[key] = data[key]
                updates.append(f"{key} = ?")
                params.append(data[key])

        if not updates:
            return None

        # 添加复核信息
        updates.append("reviewed_by = ?")
        params.append(user_id)
        updates.append("reviewed_at = datetime('now', 'localtime')")
        params.append(record_id)

        self.db.execute(
            f"UPDATE detection_records SET {', '.join(updates)} WHERE id = ?",
            tuple(params),
        )
        self.db.commit()

        # 审计日志由调用方写入（或在此处通过 AuditService）
        return None  # 返回 old_vals/new_vals 供调用方写审计

    def get_old_new_diff(self, record_id: int, data: dict) -> tuple[dict, dict]:
        """获取编辑前后的差异（供审计用）"""
        old = self.db.fetch_one(
            "SELECT vehicle, content, class_id, class_name, remark FROM detection_records WHERE id = ?",
            (record_id,),
        )
        if old is None:
            return {}, {}
        allowed = ["vehicle", "content", "class_id", "class_name", "remark"]
        old_vals = {k: old[k] for k in allowed}
        new_vals = {k: data.get(k, old[k]) for k in allowed}
        return old_vals, new_vals

    # ── 软删除 ────────────────────────────────────────────

    def soft_delete(self, record_id: int) -> str | None:
        """软删除记录"""
        old = self.db.fetch_one(
            "SELECT id, is_deleted FROM detection_records WHERE id = ?", (record_id,)
        )
        if old is None:
            return "记录不存在"
        if old["is_deleted"]:
            return "记录已删除"
        self.db.execute(
            "UPDATE detection_records SET is_deleted = 1 WHERE id = ?", (record_id,)
        )
        self.db.commit()
        return None

    def restore(self, record_id: int) -> str | None:
        """恢复软删除记录"""
        old = self.db.fetch_one(
            "SELECT id, is_deleted FROM detection_records WHERE id = ?", (record_id,)
        )
        if old is None:
            return "记录不存在"
        if not old["is_deleted"]:
            return "记录未被删除"
        self.db.execute(
            "UPDATE detection_records SET is_deleted = 0 WHERE id = ?", (record_id,)
        )
        self.db.commit()
        return None

    # ── 导出 ──────────────────────────────────────────────

    def export_to_csv(self, save_path: str, **filters) -> str | None:
        """导出筛选结果为 UTF-8-BOM CSV（Excel 兼容中文）"""
        valid = {name: value for name, value in filters.items() if name in RecordFilters.__dataclass_fields__}
        records = self.query_for_export(RecordFilters(**valid))

        if not records:
            return "没有符合条件的数据"

        try:
            with open(save_path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "ID", "批次号", "车型", "加工内容", "工位", "图片路径",
                    "检测结果", "类别", "置信度", "推理耗时(ms)",
                    "操作员", "备注", "检测时间"
                ])
                for r in records:
                    writer.writerow([
                        r["id"],
                        r["batch_number"],
                        r["vehicle"],
                        r["content"],
                        r.get("workstation", ""),
                        r["image_path"],
                        r["label_text"],
                        r["class_name"],
                        f"{r['confidence'] * 100:.1f}%",
                        r["inference_time_ms"],
                        r.get("operator_display") or r.get("operator_name", ""),
                        r["remark"],
                        r["created_at"],
                    ])
            return None
        except Exception as e:
            return str(e)

    def get_distinct_values(self, column: str) -> list:
        """获取某列的去重值（用于筛选下拉框）"""
        valid_columns = {"vehicle", "content", "batch_number", "class_id", "workstation"}
        if column not in valid_columns:
            return []

        rows = self.db.fetch_all(
            f"SELECT DISTINCT {column} FROM detection_records WHERE is_deleted = 0 ORDER BY {column} DESC"
        )
        return [list(r.values())[0] for r in rows]
