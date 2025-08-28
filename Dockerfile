# syntax=docker/dockerfile:1
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    RESULTS_DIR=/data/results \
    LOGS_DIR=/data/logs

WORKDIR /app

# 基础依赖（编译 bcrypt/cryptography 等）
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential curl \
  && rm -rf /var/lib/apt/lists/*

COPY requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app

# 结果与日志目录
RUN mkdir -p ${RESULTS_DIR} ${LOGS_DIR}

EXPOSE 9001

# 运行说明：
# - 需提供 FIRECRAWL_API_KEY（或在 config.py 中内联）
# - 映射本机 D:\results 到容器 /data/results（Windows 示例）：
#   docker run -p 9001:9001 ^
#     -e FIRECRAWL_API_KEY=sk-xxx ^
#     -e BASIC_AUTH_USER=admin -e BASIC_AUTH_PASS=admin123 ^
#     -e RESULTS_DIR=/data/results -e LOGS_DIR=/data/logs ^
#     -v D:\results:/data/results ^
#     -v %cd%\logs:/app/logs ^
#     your-image-name
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "9001"]