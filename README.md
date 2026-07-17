# 智能内饰识别 v0.3

面向汽车内饰质检的 Windows 全屏工作台，目标相机为 HIKROBOT MV-CU200-20GC。v0.3 支持图片、模拟相机和 MVS 真机三种输入，共用同一套预览、推理、结果和数据落库流程。界面采用适合 Windows 现场设备的 Apple Design 方向：强调清晰层级、柔和材质、即时反馈与状态确定性，使用微软雅黑、自定义 Windows 标题栏和系统健康栏，不仿制 macOS 窗口，也不使用夸张动效或聊天气泡。

![v0.3 实时检测工作台](artifacts/ui/apple-responsive/1920x1080-100/admin-detection.png)

## 安装与启动

项目固定使用 `D:\python\python.exe`：

```powershell
D:\python\python.exe -m pip install -r requirements.txt
D:\python\python.exe -m pip check
```

- 双击 `run.bat`：只启动工作台。
- 双击 `start_all.bat`：先等待 MCP 服务健康，再启动工作台。
- 开发测试：`D:\python\python.exe -m pip install -r requirements-dev.txt`，然后运行 `D:\python\python.exe -m pytest -q`。

首次运行需要创建管理员账号，密码至少 8 位且同时包含字母和数字。模型文件必须位于 `models/best.onnx`，启动预检会校验其 SHA-256。

## 主要能力

- 全屏工业控制台：低干扰浅色导航、完整 Windows 窗口控制、自定义系统健康栏、统一控件状态，并以 Qt 逻辑像素响应 `1920×1080@100%` 和 `2560×1600@150%` 等显示环境。
- 实时检测：大面积预览、最新帧缓冲、后台采集、1 FPS 推理节流、过期结果丢弃。
- 数据闭环：筛选、分页、导出、编辑、删除、审计和统一统计语义。
- 质量分析：数据/知识证据、工具记录和分析结论分区呈现，不使用聊天气泡。
- 架构边界：`ui_system` 只负责业务无关的设计令牌与公共组件，页面负责组合和事件编排，设备与业务逻辑保留在原服务层。
- 凭据安全：密码使用 bcrypt；质量分析页预填服务地址与模型名，API Key 写入 Windows 凭据管理器；启动时可安全导入 v0.2 的有效密钥，占位符不会被当作有效配置。
- 设备诊断：缺少 MVS 时图片和模拟相机仍可使用；选择海康相机时显示明确错误码和恢复动作。

## 相机接入

开发机没有真机时，使用“模拟相机”选择图片目录。现场安装 MVS 后先执行：

```powershell
D:\python\python.exe scripts\diagnose_camera.py --list
D:\python\python.exe scripts\diagnose_camera.py --device <序列号或IP> --capture artifacts\camera-first-frame.png --duration 30
```

详细步骤见 [MVS 安装说明](docs/setup/hikrobot-mvs.md) 和 [现场验收清单](docs/acceptance/mv-cu200-20gc-checklist.md)。在真机枚举、参数、断线恢复、推理、落库和 30 分钟连续运行全部通过前，版本保持 v0.3，不发布 v1.0。

## 项目结构

```text
main.py                 应用入口
mcp_server.py           MCP 服务
models/                 ONNX 模型
config/                 模型与应用配置
knowledge/              JSON/XLSX/CSV 质量标准
src/camera/             相机抽象、模拟相机和 MVS 适配器
src/runtime/            预检、日志、健康检查和生命周期
src/services/           业务服务
src/ui/                 业务工作台
src/ui_system/          视觉令牌、响应式策略、控件、图标和外壳
scripts/                相机诊断、压测和截图工具
tests/                  自动化测试
artifacts/ui/           多分辨率与 DPI 视觉回归基线
docs/                   安装、运维、验收和发布文档
```

更多信息见 [快速开始](QUICKSTART.md)、[Windows 开发环境](docs/setup/windows-development.md)、[相机故障处理](docs/operations/camera-troubleshooting.md) 和 [v0.3 变更说明](docs/releases/v0.3.md)。
