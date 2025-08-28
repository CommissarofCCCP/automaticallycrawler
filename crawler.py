import os
import json
import logging
import asyncio
from datetime import datetime
from typing import Dict, Any, Optional

import aiofiles
from firecrawl import Firecrawl

from config import Config

logger = logging.getLogger(__name__)

class CrawlerService:
    def __init__(self) -> None:
        if not Config.FIRECRAWL_API_KEY:
            logger.warning("FIRECRAWL_API_KEY 未设置，Firecrawl 调用可能会失败。")
        # 延迟初始化，避免导入时因缺少 Key 直接崩溃
        self.fc: Optional[Firecrawl] = None

    def _ensure_client(self) -> Optional[Firecrawl]:
        if self.fc is not None:
            return self.fc
        try:
            self.fc = Firecrawl(api_key=Config.FIRECRAWL_API_KEY)
            return self.fc
        except Exception as e:
            logger.error(f"初始化 Firecrawl 失败: {e}")
            return None

    async def crawl_url(self, url: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        使用 Firecrawl.scrape 抓取，并保存为 JSON 文件。
        params 可传:
          - formats: list[str]，例如 ["markdown","html"]
          - 其他 SDK 支持的可选参数
        """
        os.makedirs(Config.RESULTS_DIR, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = url.split("//")[-1].replace("/", "_").replace(":", "_")
        base = f"crawl_{ts}_{safe_name}"
        filepath = os.path.join(Config.RESULTS_DIR, base + ".md")

        logger.info(f"开始爬取: {url}")
        try:
            opts = params or {}
            # 默认同时拿 markdown 和 html
            if "formats" not in opts:
                opts["formats"] = ["markdown"]

            # Firecrawl.scrape 是同步方法，放到后台线程避免阻塞事件循环
            fc = self._ensure_client()
            if not fc:
                return {"ok": False, "error": "Firecrawl API key 未配置或无效"}
            data = await asyncio.to_thread(fc.scrape, url, **opts)

            # 优先输出 Markdown；若无 markdown 则回退为 JSON
            markdown = None
            if hasattr(data, "markdown"):
                markdown = str(getattr(data, "markdown"))
            elif isinstance(data, dict) and "markdown" in data:
                markdown = str(data["markdown"])

            if markdown:
                async with aiofiles.open(filepath, "w", encoding="utf-8") as f:
                    await f.write(markdown)
            else:
                # 回退：序列化为 JSON，并改用 .json 扩展名
                def to_jsonable(obj: Any) -> Any:
                    try:
                        if hasattr(obj, "__dict__"):
                            return {k: to_jsonable(v) for k, v in obj.__dict__.items()}
                        if isinstance(obj, (list, tuple)):
                            return [to_jsonable(x) for x in obj]
                        if isinstance(obj, dict):
                            return {k: to_jsonable(v) for k, v in obj.items()}
                        return obj
                    except Exception:
                        return str(obj)

                result_dict: Dict[str, Any] = to_jsonable(data)
                filepath = os.path.join(Config.RESULTS_DIR, base + ".json")
                async with aiofiles.open(filepath, "w", encoding="utf-8") as f:
                    await f.write(json.dumps(result_dict, ensure_ascii=False, indent=2))

            logger.info(f"爬取完成: {url} -> {filepath}")
            return {"ok": True, "file": filepath}
        except Exception as e:
            logger.exception(f"爬取失败: {url}, 错误: {e}")
            return {"ok": False, "error": str(e)}
