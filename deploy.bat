@echo off
chcp 65001 >nul
echo ========================================
echo  农业政策知识图谱系统 - Docker 部署
echo ========================================
echo.

REM 检查 Docker 是否安装
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未检测到 Docker，请先安装 Docker Desktop
    echo 下载地址: https://www.docker.com/products/docker-desktop
    pause
    exit /b 1
)

REM 检查 .env 文件
if not exist .env (
    echo [提示] 未找到 .env 文件，正在从模板创建...
    copy .env.example .env
    echo [提示] 请编辑 .env 文件填入你的 DeepSeek API Key（可选）
    echo.
)

echo [1/3] 构建 Docker 镜像...
docker-compose build

echo.
echo [2/3] 启动服务（Neo4j + Flask）...
docker-compose up -d

echo.
echo [3/3] 等待服务就绪...
timeout /t 20 /nobreak >nul

echo.
echo ========================================
echo  部署完成！
echo ----------------------------------------
echo  Flask 应用:    http://localhost:5000
echo  Neo4j 管理台:  http://localhost:7474
echo  Neo4j 账号:    neo4j / 12345Liu!!
echo ========================================
echo.
echo 查看日志: docker-compose logs -f
echo 停止服务: docker-compose down
echo.
pause


