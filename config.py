import os
import bcrypt

class Config:
    HOST = "0.0.0.0"
    PORT = 9001

    # 支持容器内通过 RESULTS_DIR 环境变量覆盖，默认写入 Windows 的 D:/results
    RESULTS_DIR = os.getenv("RESULTS_DIR", "D:/results")
    LOGS_DIR = os.getenv("LOGS_DIR", "logs")

    # 基本身份验证，支持环境变量覆盖
    USERNAME = os.getenv("BASIC_AUTH_USER", "admin")
    _DEFAULT_PASS = os.getenv("BASIC_AUTH_PASS", "admin123")
    PASSWORD_HASH = bcrypt.hashpw(_DEFAULT_PASS.encode(), bcrypt.gensalt()).decode()

    # Firecrawl API Key
    # 直接在此写入你的 Key（仅限本地，不要提交到仓库/镜像）：例如 "sk-xxxxx"
    INLINE_FIRECRAWL_API_KEY = "fc-xxxxxxxx"  # TODO: 在本地替换为你的真实 Key

    # 优先使用环境变量，其次使用内联 Key
    FIRECRAWL_API_KEY = os.getenv("FIRECRAWL_API_KEY") or INLINE_FIRECRAWL_API_KEY
