# 快速开始（v0.3）

1. 运行 `D:\python\python.exe -m pip install -r requirements.txt`。
2. 确认 `models/best.onnx` 存在。
3. 双击 `run.bat`；需要 MCP 时双击 `start_all.bat`。
4. 首次运行创建至少 8 位、同时包含字母和数字的管理员密码。
5. 无真机开发选择“模拟相机”并指定图片目录。
6. 现场选择“海康相机”前安装 MVS，并先运行 `D:\python\python.exe scripts\diagnose_camera.py --list`。

API Key 存储在 Windows 凭据管理器，不使用明文 JSON。详细说明见 `docs/setup/`。
