# Firecrawl Docker 部署指南

本指南提供在Linux服务器上使用Docker部署Firecrawl的详细步骤。

## 前提条件

- Linux服务器（Ubuntu、Debian、CentOS等）
- 已安装Docker和Docker Compose
- 基本的Linux命令行知识

## 快速部署

### 1. 准备环境

确保已安装Docker和Docker Compose：

```bash
# 检查Docker版本
docker --version

# 检查Docker Compose版本
docker compose version
```

如果未安装，请参考[Docker官方文档](https://docs.docker.com/engine/install/)进行安装。

### 2. 配置环境变量

复制示例环境变量文件并编辑：

```bash
cp .env.example .env
nano .env
```

必须设置的环境变量：
- `FIRECRAWL_API_KEY`：你的API密钥

### 3. 使用部署脚本

我们提供了一个自动化部署脚本：

```bash
# 添加执行权限
chmod +x deploy.sh

# 运行部署脚本
./deploy.sh
```

脚本会自动：
- 检查必要的依赖
- 创建所需目录
- 设置正确的权限
- 构建并启动Docker容器

### 4. 手动部署（如果不使用脚本）

如果你不想使用部署脚本，可以手动执行以下步骤：

```bash
# 创建必要的目录
mkdir -p logs results
chmod -R 0775 logs results

# 构建并启动容器
docker compose up -d --build
```

## 服务管理

### 查看容器状态

```bash
docker compose ps
```

### 查看日志

```bash
# 查看实时日志
docker logs -f firecrawl

# 查看最近100行日志
docker logs --tail 100 firecrawl
```

### 重启服务

```bash
docker compose restart
```

### 停止服务

```bash
docker compose down
```

### 更新应用

当有新版本时，拉取最新代码并重新构建：

```bash
git pull
docker compose up -d --build
```

## 设置为系统服务（开机自启）

要将Firecrawl设置为系统服务，实现开机自启：

1. 编辑服务文件，设置正确的工作目录：

```bash
nano firecrawl.service
# 修改 WorkingDirectory=/path/to/firecrawl 为实际路径
```

2. 复制服务文件到systemd目录：

```bash
sudo cp firecrawl.service /etc/systemd/system/
```

3. 启用并启动服务：

```bash
sudo systemctl daemon-reload
sudo systemctl enable firecrawl
sudo systemctl start firecrawl
```

4. 检查服务状态：

```bash
sudo systemctl status firecrawl
```

## 访问应用

服务启动后，可通过以下地址访问：

- 主页：http://your-server-ip:9001
- API文档：http://your-server-ip:9001/docs（如果有FastAPI文档）

## 数据持久化

所有数据都会持久化保存在以下目录：

- 结果数据：`./results`（映射到容器的`/app/results`）
- 日志数据：`./logs`（映射到容器的`/app/logs`）

## 故障排除

### 容器无法启动

检查日志：

```bash
docker logs firecrawl
```

### 权限问题

确保目录权限正确：

```bash
sudo chown -R $(whoami):$(whoami) logs results
chmod -R 0775 logs results
```

### 端口冲突

如果9001端口被占用，可以在`docker-compose.yml`中修改端口映射：

```yaml
ports:
  - "另一个端口:9001"
```

### SELinux问题

如果服务器启用了SELinux，可能需要调整卷标签：

```bash
# 临时关闭SELinux检查
sudo setenforce 0

# 或者为目录添加正确的上下文
sudo chcon -Rt svirt_sandbox_file_t logs results