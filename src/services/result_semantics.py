class ResultSemantics:
    PASS_NAMES = {"standar1", "standard1", "ok", "pass", "qualified"}

    def is_pass(self, task_type: str, class_name: str, class_id: int) -> bool:
        return (class_name or "").strip().lower() in self.PASS_NAMES


PASS_SQL = "LOWER(class_name) IN ('standar1','standard1','ok','pass','qualified')"
