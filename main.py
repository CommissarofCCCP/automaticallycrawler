import asyncio
import logging
import os
import json
import re
from datetime import datetime
from collections import deque
from typing import Any, Deque, Dict, List, Optional

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from auth import verify_credentials
from config import Config
from crawler import CrawlerService

# 日志到文件 + 内存缓冲
os.makedirs(Config.LOGS_DIR, exist_ok=True)
log_path = os.path.join(Config.LOGS_DIR, "app.log")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(log_path, encoding="utf-8"),
        logging.StreamHandler()
    ],
)
logger = logging.getLogger("app")

class InMemoryLogHandler(logging.Handler):
    def __init__(self, maxlen: int = 1000) -> None:
        super().__init__()
        self.buffer: Deque[str] = deque(maxlen=maxlen)
        self.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))

    def emit(self, record: logging.LogRecord) -> None:
        try:
            self.buffer.append(self.format(record))
        except Exception:
            pass

mem_handler = InMemoryLogHandler(maxlen=1000)
logging.getLogger().addHandler(mem_handler)

app = FastAPI(title=" (Firecrawl)", version="1.0.0")
templates = Jinja2Templates(directory=".")
crawler = CrawlerService()
scheduler = BackgroundScheduler()
scheduler_started = False

def _run_crawl_sync(url: str, params: Optional[Dict[str, Any]] = None) -> None:
    # APScheduler 线程中执行异步方法
    asyncio.run(crawler.crawl_url(url, params=params))

@app.on_event("startup")
def on_startup() -> None:
    global scheduler_started
    os.makedirs(Config.RESULTS_DIR, exist_ok=True)
    logger.info(f"结果目录: {Config.RESULTS_DIR}")
    if not scheduler_started:
        scheduler.start()
        scheduler_started = True
        logger.info("调度器已启动")

@app.on_event("shutdown")
def on_shutdown() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("调度器已停止")

@app.get("/", response_class=HTMLResponse)
def index(request: Request, _: str = Depends(verify_credentials)):
    return templates.TemplateResponse("index.html", {"request": request, "results_dir": Config.RESULTS_DIR})

@app.post("/api/crawl")
async def api_crawl(payload: Dict[str, Any], _: str = Depends(verify_credentials)):
    url = payload.get("url")
    params = payload.get("params") or {}
    if not url:
        raise HTTPException(status_code=400, detail="缺少 url")
    res = await crawler.crawl_url(url, params)
    return JSONResponse(res)

@app.post("/api/schedule")
def api_schedule(payload: Dict[str, Any], _: str = Depends(verify_credentials)):
    url = payload.get("url")
    cron = payload.get("cron")  # 5 字段 crontab 表达式，如 "*/5 * * * *"
    params = payload.get("params") or {}
    if not url or not cron:
        raise HTTPException(status_code=400, detail="缺少 url 或 cron")

    try:
        trigger = CronTrigger.from_crontab(cron)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"无效的 cron: {e}")

    job = scheduler.add_job(_run_crawl_sync, trigger=trigger, args=[url], kwargs={"params": params}, name=f"crawl:{url}", replace_existing=False)
    logger.info(f"已创建任务 {job.id}: {url} @ {cron}")
    return {"ok": True, "job_id": job.id}

@app.get("/api/jobs")
def api_jobs(_: str = Depends(verify_credentials)):
    items: List[Dict[str, Any]] = []
    for job in scheduler.get_jobs():
        items.append({
            "id": job.id,
            "name": job.name,
            "next_run_time": job.next_run_time.isoformat() if job.next_run_time else None,
        })
    return {"jobs": items}

@app.delete("/api/jobs/{job_id}")
def api_delete_job(job_id: str, _: str = Depends(verify_credentials)):
    try:
        scheduler.remove_job(job_id)
        logger.info(f"已删除任务 {job_id}")
        return {"ok": True}
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"删除失败: {e}")

@app.get("/api/logs")
def api_logs(limit: int = 200, _: str = Depends(verify_credentials)):
    buf = list(mem_handler.buffer)
    if limit > 0:
        buf = buf[-min(limit, len(buf)):]
    return {"lines": buf, "file": log_path}

# URL 列表存储
URLS_FILE = os.path.join(Config.LOGS_DIR, "urls.json")

def _load_urls() -> List[str]:
    try:
        if not os.path.exists(URLS_FILE):
            return []
        with open(URLS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                return [str(x) for x in data]
            return []
    except Exception:
        return []

def _save_urls(urls: List[str]) -> None:
    os.makedirs(Config.LOGS_DIR, exist_ok=True)
    with open(URLS_FILE, "w", encoding="utf-8") as f:
        json.dump(urls, f, ensure_ascii=False, indent=2)

@app.get("/api/urls")
def api_get_urls(_: str = Depends(verify_credentials)):
    return {"urls": _load_urls()}

@app.post("/api/urls")
def api_add_url(payload: Dict[str, Any], _: str = Depends(verify_credentials)):
    url = (payload.get("url") or "").strip()
    if not url:
        raise HTTPException(status_code=400, detail="缺少 url")
    urls = _load_urls()
    if url not in urls:
        urls.append(url)
        _save_urls(urls)
    return {"ok": True, "urls": urls}

@app.delete("/api/urls")
def api_delete_url(payload: Dict[str, Any], _: str = Depends(verify_credentials)):
    url = (payload.get("url") or "").strip()
    urls = _load_urls()
    if url in urls:
        urls.remove(url)
        _save_urls(urls)
        return {"ok": True, "urls": urls}
    raise HTTPException(status_code=404, detail="URL 不存在")

@app.delete("/api/urls/clear")
def api_clear_urls(_: str = Depends(verify_credentials)):
    _save_urls([])
    return {"ok": True, "urls": []}

# 从文本中提取 URL
_URL_RE = re.compile(r"https?://[^\s\)\]\}>\"']+")

def _extract_urls_from_text(text: str) -> List[str]:
    return list({m.group(0).rstrip(".,;:") for m in _URL_RE.finditer(text or "")})

def _list_result_files(limit: int = 50) -> List[str]:
    if not os.path.isdir(Config.RESULTS_DIR):
        return []
    files = []
    for name in os.listdir(Config.RESULTS_DIR):
        p = os.path.join(Config.RESULTS_DIR, name)
        if os.path.isfile(p):
            try:
                files.append((p, os.path.getmtime(p)))
            except Exception:
                files.append((p, 0))
    files.sort(key=lambda x: x[1], reverse=True)
    return [p for p, _ in files[:max(0, limit)]]

@app.post("/api/urls/import_text")
def api_import_urls_from_text(payload: Dict[str, Any], _: str = Depends(verify_credentials)):
    text = payload.get("text") or ""
    found = _extract_urls_from_text(text)
    if not found:
        return {"ok": True, "imported": 0, "urls": _load_urls()}
    urls = _load_urls()
    new_set = set(urls)
    before = len(new_set)
    for u in found:
        new_set.add(u)
    merged = sorted(new_set)
    if len(merged) != before:
        _save_urls(merged)
    return {"ok": True, "imported": len(merged) - before, "urls": merged}

@app.post("/api/urls/import_from_results")
def api_import_urls_from_results(payload: Dict[str, Any] = None, _: str = Depends(verify_credentials)):
    payload = payload or {}
    limit = int(payload.get("limit") or 50)
    files = _list_result_files(limit=limit)
    collected: List[str] = []
    for fp in files:
        try:
            with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                txt = f.read()
            collected.extend(_extract_urls_from_text(txt))
        except Exception:
            continue

    unique_urls = sorted({u.strip() for u in collected if u.strip()})
    os.makedirs(Config.LOGS_DIR, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    save_path = os.path.join(Config.LOGS_DIR, f"extracted_urls_{ts}.txt")
    try:
        with open(save_path, "w", encoding="utf-8") as f:
            f.write("\n".join(unique_urls))
        return {"ok": True, "files_scanned": len(files), "saved": save_path, "count": len(unique_urls)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"保存失败: {e}")

@app.post("/api/crawl_range")
async def api_crawl_range(payload: Dict[str, Any], _: str = Depends(verify_credentials)):
    pattern = (payload.get("pattern") or "").strip()
    start = payload.get("start")
    end = payload.get("end")
    step = payload.get("step")
    params = payload.get("params") or {}

    if "{i}" not in pattern:
        raise HTTPException(status_code=400, detail="pattern 必须包含 {i}")
    try:
        start = int(start)
        end = int(end)
        if step is None or step == 0:
            step = 1 if end >= start else -1
        step = int(step)
        if step == 0:
            raise ValueError("step 不能为 0")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"范围参数错误: {e}")

    # 生成包含端点的范围
    if step > 0:
        rng = range(start, end + 1, step)
    else:
        rng = range(start, end - 1, step)

    max_pages = 1000
    count = len(list(rng))
    if count > max_pages:
        raise HTTPException(status_code=400, detail=f"范围过大: {count} > {max_pages}")

    files, errors = [], []
    # 重新生成迭代器（前面 len(list(rng)) 已消耗）
    if step > 0:
        rng = range(start, end + 1, step)
    else:
        rng = range(start, end - 1, step)

    for i in rng:
        url = pattern.replace("{i}", str(i))
        res = await crawler.crawl_url(url, params)
        if res.get("ok"):
            files.append(res.get("file"))
        else:
            errors.append({"i": i, "url": url, "error": res.get("error")})

    return {
        "ok": True,
        "total": len(files) + len(errors),
        "ok_count": len(files),
        "err_count": len(errors),
        "files": files,
        "errors": errors[:20],
    }

# 设置与账户
@app.post("/api/change_password")
def api_change_password(payload: Dict[str, Any], _: str = Depends(verify_credentials)):
    cur = (payload.get("current_password") or "").strip()
    new = (payload.get("new_password") or "").strip()
    if not cur or not new:
        raise HTTPException(status_code=400, detail="缺少 current_password 或 new_password")
    if len(new) < 8:
        raise HTTPException(status_code=400, detail="weak_password")
    ok = Config.set_password(cur, new)
    if not ok:
        raise HTTPException(status_code=403, detail="invalid_current")
    return {"ok": True}

@app.post("/api/set_api_key")
def api_set_api_key(payload: Dict[str, Any], _: str = Depends(verify_credentials)):
    key = (payload.get("api_key") or "").strip()
    Config.set_firecrawl_api_key(key)
    return {"ok": True}

# 运行提示
logger.info(f"服务将运行在 http://{Config.HOST}:{Config.PORT}，受基本认证保护。")
