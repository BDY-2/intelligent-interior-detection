@echo off
cd /d "%~dp0"
chcp 65001 >nul
echo ========================================
echo   Autodetect 智能质检系统
echo ========================================
echo.

echo [1/2] 启动 MCP Server (端口 5070)...
start "MCP-Server" /MIN cmd /c "D:\python\python.exe mcp_server.py --port 5070"
powershell -NoProfile -Command "$deadline=(Get-Date).AddSeconds(10); do { try { $c=New-Object Net.Sockets.TcpClient('127.0.0.1',5070); $c.Close(); exit 0 } catch { Start-Sleep -Milliseconds 200 } } while((Get-Date)-lt $deadline); exit 1"
if errorlevel 1 (
  echo [错误] MCP Server 未在 10 秒内就绪，请检查端口 5070 和日志。
) else (
  echo MCP Server 已就绪
)

echo [2/2] 启动工程软件...
start "Autodetect" /MIN cmd /c "D:\python\python.exe main.py"
echo 工程软件已启动

echo.
echo ========================================
echo   全部启动完成！
echo   关闭本窗口不会影响运行中的程序
echo ========================================
pause
