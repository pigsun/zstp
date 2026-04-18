@echo off
chcp 65001 >nul
cd /d C:\Users\20916\PycharmProjects\Knowledge_Graph2
call C:\Users\20916\anaconda\Scripts\activate.bat zstp
python scripts\build\build_from_crawler.py
pause

