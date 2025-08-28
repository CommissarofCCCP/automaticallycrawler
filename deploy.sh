#!/bin/bash
set -e

# 颜色定义
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${GREEN}===== Firecrawl 部署脚本 =====${NC}"

# 设置 Docker Compose 命令
if command -v docker compose &> /dev/null; then
    COMPOSE_CMD="docker compose"
else
    COMPOSE_CMD="docker-compose"
fi

# 检查 .env 文件
if [ ! -f .env ]; then
    echo -e "${YELLOW}未找到 .env 文件. 从模板创建...${NC}"
    if [ -f .env.example ]; then
        cp .env.example .env
        echo -e "${YELLOW}请编辑 .env 文件并设置您的 API 密钥和其他配置.${NC}"
        echo -e "${YELLOW}执行: nano .env${NC}"
        exit 1
    else
        echo -e "${RED}错误: .env.example 模板文件未找到.${NC}"
        exit 1
    fi
fi

# 创建必要的目录
echo -e "${GREEN}创建必要的目录...${NC}"
mkdir -p logs results
chmod -R 0775 logs results

# 构建并启动容器
echo -e "${GREEN}构建并启动 Firecrawl...${NC}"
$COMPOSE_CMD up -d --build

# 检查容器状态
echo -e "${GREEN}检查容器状态...${NC}"
$COMPOSE_CMD ps

echo -e "${GREEN}部署完成! 服务应该在 http://localhost:9001 上运行${NC}"
echo -e "${GREEN}查看日志: ${YELLOW}docker logs -f firecrawl${NC}"
echo -e "${GREEN}重启服务: ${YELLOW}docker compose restart${NC}"
echo -e "${GREEN}停止服务: ${YELLOW}docker compose down${NC}"