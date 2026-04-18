@echo off
chcp 65001 >nul
echo ============================================================
echo 农业政策知识图谱系统 - 一键启动
echo ============================================================
echo.
echo 正在启动Web服务...
echo.
call C:\Users\20916\anaconda\Scripts\activate.bat zstp
echo [OK] 环境已激活: zstp
echo.
echo 启动Flask服务器...
echo 请在浏览器中访问: http://localhost:5000
echo.
echo 按 Ctrl+C 停止服务
echo ============================================================
echo.
python app.py

