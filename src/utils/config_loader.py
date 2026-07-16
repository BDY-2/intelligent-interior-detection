"""模型配置加载器"""

import json
import os


def load_model_config() -> dict:
    """加载 config/model_config.json，返回模型配置字典"""
    project_root = os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    )
    config_path = os.path.join(project_root, "config", "model_config.json")
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_config_path() -> str:
    """返回 config/model_config.json 的绝对路径"""
    project_root = os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    )
    return os.path.join(project_root, "config", "model_config.json")
