@echo off
chcp 65001 >nul
echo ============================================================
echo 爬取农业政策数据
echo ============================================================
echo.
call C:\Users\20916\anaconda\Scripts\activate.bat zstp
python crawler.py
pause

