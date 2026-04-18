@echo off
chcp 65001 >nul
echo ========================================
echo 启动农业政策智能问答系统
echo ========================================
echo.

cd /d C:\Users\20916\PycharmProjects\Knowledge_Graph2

echo 激活虚拟环境...
call C:\Users\20916\anaconda\Scripts\activate.bat zstp

echo.
echo 启动Web服务...
echo 访问地址: http://localhost:5000
echo 按 Ctrl+C 停止服务
echo.

python app.py

echo.
echo 服务已停止
pause

