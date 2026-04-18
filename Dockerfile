# 使用轻量 Python 3.10 镜像
FROM python:3.10-slim

# 设置工作目录
WORKDIR /app

# 设置环境变量
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 复制精简依赖文件
COPY requirements.docker.txt .

# 安装 Python 依赖
RUN pip install --no-cache-dir --default-timeout=300 \
    -r requirements.docker.txt \
    -i https://mirrors.aliyun.com/pypi/simple/ \
    --trusted-host mirrors.aliyun.com
# 复制项目代码
COPY . .

# 创建必要目录
RUN mkdir -p data output models

# 暴露端口
EXPOSE 5000

# 安装 gunicorn 生产服务器
RUN pip install --no-cache-dir --default-timeout=300 \
    gunicorn \
    -i https://mirrors.aliyun.com/pypi/simple/ \
    --trusted-host mirrors.aliyun.com
# 启动命令（生产模式，2个worker）
CMD ["gunicorn", "-w", "2", "-b", "0.0.0.0:5000", "--timeout", "120", "app:app"]
