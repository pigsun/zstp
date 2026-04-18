@echo off
chcp 65001 >nul
cd /d C:\Users\20916\PycharmProjects\Knowledge_Graph2

echo ============================================================
echo 爬取数据前准备
echo ============================================================
echo.

REM 检查是否存在旧数据
if exist data\*.json (
    echo 发现已有数据文件：
    dir /b data\*.json
    echo.
    set /p clear="是否删除旧数据？(y/n): "
    if /i "%clear%"=="y" (
        del /q data\*.json
        echo 已删除旧数据
        echo.
    )
)

call C:\Users\20916\anaconda\Scripts\activate.bat zstp
python scripts\crawler\hebei_crawler.py
pause

