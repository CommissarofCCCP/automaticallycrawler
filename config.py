import os
import json
import bcrypt

class Config:
    HOST = "0.0.0.0"
    PORT = 9001

    # 默认保存到运行目录 ./results（可用环境变量覆盖，跨平台）
    RESULTS_DIR = os.getenv("RESULTS_DIR") or os.path.join(os.getcwd(), "results")
    LOGS_DIR = os.getenv("LOGS_DIR", "logs")

    # 基本身份验证，支持环境变量覆盖
    USERNAME = os.getenv("BASIC_AUTH_USER", "admin")
    _DEFAULT_PASS = os.getenv("BASIC_AUTH_PASS", "admin123")
    # 默认根据 BASIC_AUTH_PASS 生成一次哈希；可被 settings.json 覆盖
    PASSWORD_HASH = bcrypt.hashpw(_DEFAULT_PASS.encode(), bcrypt.gensalt()).decode()

    # Firecrawl API Key（环境变量优先，其次内联，最终可被 settings.json 覆盖）
    INLINE_FIRECRAWL_API_KEY = "fc-xxxxxxxx"  # TODO: 本地替换为你的真实 Key（勿提交仓库）
    FIRECRAWL_API_KEY = os.getenv("FIRECRAWL_API_KEY") or INLINE_FIRECRAWL_API_KEY

    # 本地可持久化的设置文件（跨平台）
    SETTINGS_FILE = os.getenv("SETTINGS_FILE") or os.path.join(os.getcwd(), "settings.json")

    @staticmethod
    def load_settings() -> dict:
        try:
            if not os.path.exists(Config.SETTINGS_FILE):
                return {}
            with open(Config.SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    @staticmethod
    def save_settings(settings: dict) -> None:
        try:
            with open(Config.SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(settings or {}, f, ensure_ascii=False, indent=2)
        except Exception:
            # 忽略保存异常以避免影响主流程
            pass

    @classmethod
    def apply_settings(cls, settings: dict) -> None:
        if not isinstance(settings, dict):
            return
        # 覆盖密码哈希
        ph = settings.get("password_hash")
        if isinstance(ph, str) and ph:
            cls.PASSWORD_HASH = ph
        # 覆盖 API Key（允许为空字符串表示清空）
        ak = settings.get("firecrawl_api_key")
        if isinstance(ak, str):
            cls.FIRECRAWL_API_KEY = ak

    @classmethod
    def verify_password(cls, plain: str) -> bool:
        try:
            return bcrypt.checkpw(plain.encode(), cls.PASSWORD_HASH.encode())
        except Exception:
            return False

    @classmethod
    def set_password(cls, current_password: str, new_password: str) -> bool:
        if not cls.verify_password(current_password):
            return False
        try:
            new_hash = bcrypt.hashpw(new_password.encode(), bcrypt.gensalt()).decode()
            settings = cls.load_settings()
            settings["password_hash"] = new_hash
            cls.save_settings(settings)
            cls.PASSWORD_HASH = new_hash
            return True
        except Exception:
            return False

    @classmethod
    def set_firecrawl_api_key(cls, api_key: str) -> None:
        settings = cls.load_settings()
        settings["firecrawl_api_key"] = api_key if isinstance(api_key, str) else ""
        cls.save_settings(settings)
        cls.FIRECRAWL_API_KEY = settings["firecrawl_api_key"]

# 导入时应用本地持久化设置
try:
    Config.apply_settings(Config.load_settings())
except Exception:
    pass