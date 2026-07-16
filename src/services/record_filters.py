from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RecordFilters:
    batch_number: str | None = None
    vehicle: str | None = None
    content: str | None = None
    workstation: str | None = None
    class_id: int | None = None
    operator_id: int | None = None
    start_date: str | None = None
    end_date: str | None = None
    search_text: str | None = None
    include_deleted: bool = False

    def to_where_clause(self, alias: str = "r") -> tuple[str, tuple]:
        conditions: list[str] = []
        params: list[object] = []
        prefix = f"{alias}." if alias else ""
        if not self.include_deleted:
            conditions.append(f"{prefix}is_deleted = 0")
        for field in ("batch_number", "vehicle", "content", "workstation"):
            value = getattr(self, field)
            if value:
                conditions.append(f"{prefix}{field} = ?")
                params.append(value)
        if self.class_id is not None:
            conditions.append(f"{prefix}class_id = ?")
            params.append(self.class_id)
        if self.operator_id is not None:
            conditions.append(f"{prefix}operator_id = ?")
            params.append(self.operator_id)
        if self.start_date:
            conditions.append(f"{prefix}created_at >= ?")
            params.append(self.start_date)
        if self.end_date:
            conditions.append(f"{prefix}created_at <= ?")
            params.append(f"{self.end_date} 23:59:59")
        if self.search_text:
            like = f"%{self.search_text}%"
            conditions.append(
                f"({prefix}image_path LIKE ? OR {prefix}label_text LIKE ? OR {prefix}remark LIKE ?)"
            )
            params.extend((like, like, like))
        return (" AND ".join(conditions) if conditions else "1=1", tuple(params))
