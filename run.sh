#!/usr/bin/env bash
set -euo pipefail

# 可在 .env 中放置 BASIC_AUTH_*、FIRECRAWL_API_KEY、RESULTS_DIR 等
# 若未设置 RESULTS_DIR，程序将默认保存到运行目录的 ./results
uvicorn main:app --host 0.0.0.0 --port 9001 --env-file .env