# 智能内饰识别 - 前端检测验证平台

基于计算机视觉的汽车内饰加工质量智能评估系统，用于检测双针装饰线加工件的缝线质量。

## 功能

- 车型/加工内容参数选择
- ONNX 模型分类推理
- 红绿灯结果展示（合格/不合格）
- 置信度与推理耗时显示

## 环境要求

- Python 3.10+
- Windows 10/11

## 安装

```bash
pip install -r requirements.txt
```

## 使用

```bash
python main.py
```

1. 选择加工车型（如 520m）和加工内容（如 双装饰线）
2. 加载模型后，选择待检测图片
3. 点击"开始检测"，查看红绿灯结果

## 项目结构

```
├── main.py                 # 程序入口
├── requirements.txt        # 依赖清单
├── config/
│   └── model_config.json   # 参数-模型映射配置
└── src/
    ├── inference_engine.py # ONNX 推理引擎
    └── main_window.py      # PyQt5 主界面
```

## 模型

本项目使用 YOLO11n-cls 分类模型，需将 `.onnx` 文件放入 `models/` 目录，并在 `config/model_config.json` 中配置模型路径。
