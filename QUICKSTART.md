# 快速开始

## 1. 配置 API Key
编辑 `config/api_key.json`：
- `deepseek_api_key`: DeepSeek Chat API Key（https://platform.deepseek.com）
- `embedding_api_key`: SiliconFlow API Key（https://siliconflow.cn）

## 2. 安装依赖
```bash
pip install -r requirements.txt
```

## 3. 启动
```bash
start_all.bat
```
或分步启动：
```bash
python mcp_server.py --port 5070    # 先启动 MCP Server
python main.py                       # 再启动桌面软件
```

## 4. 首次运行
首次启动时会弹出系统初始化对话框，创建管理员账户后即可登录。
数据库已预置 60 条模拟检测数据供测试使用。
