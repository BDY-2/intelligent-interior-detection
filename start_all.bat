@echo off
cd /d "%~dp0"
chcp 65001 >nul
echo ========================================
echo   Autodetect 智能质检系统
echo ========================================
echo.

echo [1/2] 启动 MCP Server (端口 5070)...
start "MCP-Server" /MIN cmd /c "python mcp_server.py --port 5070"
timeout /t 3 /nobreak >nul
echo MCP Server 已启动

echo [2/2] 启动工程软件...
start "Autodetect" /MIN cmd /c "python main.py"
timeout /t 2 /nobreak >nul
echo 工程软件已启动

echo.
echo ========================================
echo   全部启动完成！
echo   关闭本窗口不会影响运行中的程序
echo ========================================
pause
