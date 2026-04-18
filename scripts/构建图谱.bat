@echo off
chcp 65001 >nul
echo ============================================================
echo 从爬虫数据构建知识图谱
echo ============================================================
echo.
call C:\Users\20916\anaconda\Scripts\activate.bat zstp
python build_from_crawler.py
pause

