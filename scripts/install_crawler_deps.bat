@echo off
chcp 65001 >nul
echo ========================================
echo 安装爬虫依赖库
echo ========================================
echo.

REM 激活虚拟环境
call C:\Users\20916\anaconda\envs\zstp\Scripts\activate.bat

echo 正在安装 beautifulsoup4...
pip install beautifulsoup4==4.9.3

echo.
echo 正在安装 lxml...
pip install lxml==4.6.3

echo.
echo 检查 requests 是否已安装...
pip show requests >nul 2>&1
if errorlevel 1 (
    echo 正在安装 requests...
    pip install requests==2.31.0
) else (
    echo requests 已安装
)

echo.
echo ========================================
echo 安装完成！
echo ========================================
echo.
pause

