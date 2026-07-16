# Autodetect 智能内饰质检系统

汽车内饰加工件智能瑕疵检测平台。支持双针装饰线偏移、单针偏移、孔径分析三类质检任务，内置 AI 分析 Agent。

## 环境要求

- Python 3.10+
- Windows 10/11

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 确认 Python 可用
python --version

# 3. 启动（先 MCP Server，再工程软件）
# 方式一：一键启动
双击 D:\Autodetect\start_all.bat

# 方式二：手动分别启动
cd D:\Autodetect
python mcp_server.py --port 5070    # 终端1

cd D:\Autodetect\intelligent-interior-detection-master
python main.py                      # 终端2
```

## 首次使用

1. 登录：管理员 `您的手机号` / `您的密码`
2. AI 分析需先配 API Key（菜单栏「API Key」按钮，需 DeepSeek Key）
3. 知识库标准可在「📚 知识库」Tab 自定义，支持 JSON/CSV/XLSX 导入

## 功能模块

| Tab | 功能 |
|-----|------|
| 🔍 检测 | 图片检测、ONNX 模型推理、红绿灯结果 |
| 📋 数据管理 | 检测记录增删改查、筛选、导出 CSV |
| 📊 统计分析 | KPI 卡片、每日趋势图、车型/工位维度 |
| 👥 用户管理 | 管理员/工人账号管理 |
| 🤖 AI 分析 | 自然语言质检分析（对接 LLM + MCP Server） |
| 📚 知识库 | 按车型自定义质检标准 |

## 项目结构

```
intelligent-interior-detection-master/
├── main.py                 # 应用入口
├── run.bat                 # 启动脚本
├── requirements.txt        # 依赖清单
├── config/
│   ├── model_config.json   # 模型配置
│   └── api_key.json        # API Key（本地加密存储）
├── knowledge/              # 知识库标准（JSON 文件）
│   ├── 通用.json
│   └── F520M.json
├── data/detection.db       # SQLite 数据库
├── agents/                 # Agent 配置文件
├── logs/                   # 日志
└── src/
    ├── database/           # 数据库层
    ├── services/           # 业务逻辑（Auth, Stats, Agent 等）
    ├── ui/                 # 界面层
    │   ├── charts/         # 自定义图表（柱状/折线/饼图）
    │   └── tabs/           # Tab 页面（检测/数据/统计/AI/知识库）
    └── utils/              # 工具函数

D:\Autodetect\
├── mcp_server.py           # MCP Server（31 个工具，端口 5070）
└── start_all.bat           # 一键启动脚本
```

## 常见问题

**Q: 启动报错 "No module named 'xxx'"**
A: 运行 `pip install -r requirements.txt`。

**Q: AI 分析无法使用**
A: 确认已配置 DeepSeek API Key，且 MCP Server（端口 5070）已启动。

**Q: MCP Server 连接失败**
A: 确保 MCP Server 先于工程软件启动，防火墙放行端口 5070。
