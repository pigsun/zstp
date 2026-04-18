@echo off
echo ========================================
echo 检查数据库内容
echo ========================================
echo.

REM 激活虚拟环境
call C:\Users\20916\anaconda\Scripts\activate.bat zstp

REM 运行检查
python check_data.py

