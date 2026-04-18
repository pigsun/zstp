@echo off
chcp 65001 >nul
echo ========================================
echo 使用爬虫构建知识图谱
echo ========================================
echo.

REM 激活虚拟环境
call C:\Users\20916\anaconda\Scripts\activate.bat zstp

echo [步骤 1/3] 爬取政策数据...
python crawler.py

echo.
echo [步骤 2/3] 清理数据库...
python clear_database.py

echo.
echo [步骤 3/3] 构建知识图谱...
python build_from_crawler.py

echo.
echo ========================================
echo 完成！
echo ========================================
echo.
echo 运行 check_data.bat 查看数据统计
echo 运行 start_web_zstp.bat 启动Web应用

pause

