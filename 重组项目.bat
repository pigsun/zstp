@echo off
chcp 65001 >nul
echo ============================================================
echo 项目文件重组
echo ============================================================
echo.

cd /d C:\Users\20916\PycharmProjects\Knowledge_Graph2

echo 创建目录结构...
if not exist scripts\startup mkdir scripts\startup
if not exist scripts\crawler mkdir scripts\crawler
if not exist scripts\build mkdir scripts\build
if not exist scripts\database mkdir scripts\database
if not exist scripts\utils mkdir scripts\utils
if not exist docs mkdir docs

echo.
echo 移动启动脚本...
if exist 启动服务.bat move 启动服务.bat scripts\startup\
if exist 爬取数据.bat move 爬取数据.bat scripts\startup\
if exist 构建图谱.bat move 构建图谱.bat scripts\startup\
if exist build_with_crawler.bat move build_with_crawler.bat scripts\startup\
if exist check_data.bat move check_data.bat scripts\startup\
if exist install_crawler_deps.bat move install_crawler_deps.bat scripts\startup\

echo.
echo 移动爬虫脚本...
if exist crawler.py move crawler.py scripts\crawler\

echo.
echo 移动构建脚本...
if exist build_from_crawler.py move build_from_crawler.py scripts\build\

echo.
echo 移动数据库脚本...
if exist clear_database.py move clear_database.py scripts\database\

echo.
echo 移动工具脚本...
if exist main.py move main.py scripts\utils\
if exist check_data.py move check_data.py scripts\utils\

echo.
echo 移动文档...
if exist README.md move README.md docs\
if exist QUICKSTART.md move QUICKSTART.md docs\
if exist CRAWLER_GUIDE.md move CRAWLER_GUIDE.md docs\
if exist 使用指南.md move 使用指南.md docs\
if exist 项目完成总结.md move 项目完成总结.md docs\

echo.
echo ============================================================
echo 重组完成！
echo ============================================================
echo.
echo 新的项目结构:
echo   scripts/startup/   - 启动脚本
echo   scripts/crawler/   - 爬虫脚本
echo   scripts/build/     - 构建脚本
echo   scripts/database/  - 数据库脚本
echo   scripts/utils/     - 工具脚本
echo   docs/              - 文档
echo   src/               - 后端源代码
echo   web/               - 前端
echo.
pause

