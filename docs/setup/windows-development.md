# Windows 开发环境

1. 使用 64 位 Python 3.10–3.13，项目解释器固定为 `D:\python\python.exe`。
2. 执行 `D:\python\python.exe -m pip install -r requirements.txt`。
3. 开发环境再执行 `D:\python\python.exe -m pip install -r requirements-dev.txt`。
4. `D:\python\python.exe -m pip check` 必须显示 `No broken requirements found.`。
5. `models/best.onnx` 的 SHA-256 必须为 `C0E23A5D5987D2E484B79284F4551979639E77C86ACC6051F5B0F8CA919B62FB`。
6. 使用 `run.bat` 启动；同时需要 MCP 时使用 `start_all.bat`。

日志位于 `logs/app.log`，数据库位于 `data/detection.db`。API Key 保存在 Windows 凭据管理器的 `IntelligentInteriorDetection/v0.3` 服务下。
