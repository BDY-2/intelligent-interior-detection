"""检测服务 — 推理编排与记录保存"""

import os
from datetime import date

import numpy as np

from database.db_manager import DatabaseManager
from inference_engine import InferenceEngine


class DetectionService:
    """检测业务逻辑：推理 + 持久化"""

    def __init__(self, db: DatabaseManager):
        self.db = db

    def run_detection(
        self,
        engine: InferenceEngine,
        image: np.ndarray,
        vehicle: str,
        content: str,
        model_config: dict,
    ) -> dict:
        """
        执行推理并返回完整结果字典。
        """
        result = engine.predict(image)
        class_id = result["class_id"]
        confidence = result["confidence"]
        elapsed = result["inference_time_ms"]

        model_info = model_config.get("models", {}).get(vehicle, {}).get(content, {})
        classes = model_info.get("classes", ["offset1", "standar1"])
        labels = model_info.get("labels", {})

        class_name = classes[class_id] if class_id < len(classes) else f"class_{class_id}"
        label_text = labels.get(class_name, class_name)

        return {
            "class_id": class_id,
            "class_name": class_name,
            "label_text": label_text,
            "confidence": confidence,
            "inference_time_ms": elapsed,
            "vehicle": vehicle,
            "content": content,
        }

    def save_record(
        self,
        result: dict,
        image_path: str,
        operator_id: int,
        workstation: str = "",
    ) -> int:
        """
        将检测结果存入 detection_records 表。
        batch_number 自动取当天日期 YYYY-MM-DD。
        返回新记录的 ID。
        """
        batch_number = date.today().isoformat()
        cursor = self.db.execute(
            """INSERT INTO detection_records
               (vehicle, content, workstation, image_path, class_id, class_name, label_text,
                confidence, inference_time_ms, batch_number, operator_id)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                result["vehicle"],
                result["content"],
                workstation,
                image_path,
                result["class_id"],
                result["class_name"],
                result["label_text"],
                result["confidence"],
                result["inference_time_ms"],
                batch_number,
                operator_id,
            ),
        )
        self.db.commit()
        return cursor.lastrowid
