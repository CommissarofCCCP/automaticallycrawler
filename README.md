# 网页自动爬虫（Firecrawl + FastAPI）

坚持以人民为中心，服务数据普惠，助力高质量发展。本项目融合 Firecrawl 与 Python Web 控制台，面向基层与团队的实用型网页采集工具。

- 为人民服务：默认一键运行、所见即所得控制台
- 科技向善：支持合规采集、可视化日志与任务调度
- 开源共享：便于二次开发与本地私有化部署

## 功能特色

- 网页控制台（端口 9001），基本身份验证保护
- 立即爬取、定时任务、范围爬取（pattern + 数字区间）
- 左侧“选项卡”式简约 UI，操作亲近用户
- URL 管理：添加/删除/清空、从文本导入
- 从结果文件自动提取 URL 并保存为 TXT（logs/extracted_urls_*.txt）
- 结果默认导出为 Markdown（无 markdown 时回退 JSON）
- Windows 本地自动保存到 D:/results（容器内 /data/results）
- 日志实时查看，APScheduer 定时

## 目录结构

- main.py：FastAPI 服务与路由（含任务、URL 管理、日志）
- crawler.py：Firecrawl 爬虫封装（默认输出 Markdown）
- auth.py：基本身份验证
- config.py：运行与密钥配置（支持内联与环境变量）
- templates/index.html：简约控制台 UI
- Dockerfile：容器化构建
- requirements.txt：依赖清单
- logs/：运行日志、URL 列表与自动提取结果
- D:/results：默认采集结果目录（自动创建）

## 快速开始（本地）

1) 安装依赖
- Windows PowerShell:
  python -m pip install -r requirements.txt

2) 配置 Firecrawl API Key（两种方法，二选一）
- 环境变量（推荐）
  $env:FIRECRAWL_API_KEY="sk-你的KEY"
- 代码内联（仅本机使用，勿提交仓库）
  编辑 config.py，设置 INLINE_FIRECRAWL_API_KEY = "fc-你的KEY"

3) 启动服务
- uvicorn main:app --host 0.0.0.0 --port 9001
- 浏览器访问：http://localhost:9001
- 默认账号/密码：admin / admin123（可用 BASIC_AUTH_USER / BASIC_AUTH_PASS 覆盖）

结果将保存到 D:/results。

## Docker 部署

构建镜像
- docker build -t firecrawl-console .

运行（映射结果与日志）
- Windows 本机映射
  docker run -p 9001:9001 ^
    -e FIRECRAWL_API_KEY=sk-你的KEY ^
    -e BASIC_AUTH_USER=admin -e BASIC_AUTH_PASS=admin123 ^
    -v D:\results:/data/results ^
    -v %cd%\logs:/app/logs ^
    firecrawl-console

容器内默认目录：
- 结果：/data/results（可用 RESULTS_DIR 覆盖）
- 日志：/data/logs（或挂载 /app/logs）

## 使用指南

- 爬取：输入 URL，参数默认 {"formats":["markdown"]}，点击“开始”
- 定时：设置 URL 与 Cron 表达式（如 */10 * * * *），创建任务并在列表查看
- 范围：pattern 使用 {i} 占位（如 https://example.com/cat/{i}），配置起始/结束/步长
- URL 管理：
  - 添加/删除/清空
  - 从文本导入：自动提取 http/https 链接并加入列表
  - 从结果文件提取：扫描最近结果，自动保存 URL 至 logs/extracted_urls_*.txt
- 日志：查看实时运行状态与错误提示

## 配置说明

- 端口：9001（main.py 中 uvicorn 启动参数）
- 认证：BASIC_AUTH_USER / BASIC_AUTH_PASS（或修改 config.py）
- 结果目录：RESULTS_DIR（默认 D:/results；容器内 /data/results）
- 日志目录：LOGS_DIR（默认 logs 或容器 /data/logs）
- Firecrawl Key：FIRECRAWL_API_KEY 或 config.py 内联

## 合规与倡议

- 请遵守网站 robots.txt 与相关法律法规，合理设置频率，避免对站点造成压力
- 尊重知识产权与数据权益，倡导合法、合规、为民、普惠的数据使用
- 鼓励在机关、企事业、学校等场景中推广“可复制、可支撑、可共用”的数据基础设施能力

## 致谢

- Firecrawl 开源生态与社区
- 开源共建者与为人民服务的一线数据工作者

为人民服务，数据赋能。让每一个人都能用得上、用得好。