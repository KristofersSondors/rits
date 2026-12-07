"""FastAPI backend for Rīts Daily News Brief."""

import sys
import threading
import webbrowser
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .config import AppConfig
from .db import NewsDB
from .fetcher import fetch_article_preview, fetch_daily_brief

IS_FROZEN = getattr(sys, "frozen", False)
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
BASE_DIR = Path(sys.executable).resolve().parent if IS_FROZEN else Path(__file__).resolve().parent.parent
UI_DIR = RESOURCE_DIR / "ui"
ASSETS_DIR = RESOURCE_DIR / "assets"


class StartupPayload(BaseModel):
    enabled: bool


class FeedTogglePayload(BaseModel):
    id: str
    enabled: bool


class FeedAddPayload(BaseModel):
    name: str
    url: str
    category: str = "world"


class GeminiKeyPayload(BaseModel):
    api_key: str


class SaveArticlePayload(BaseModel):
    url: str
    title: str
    summary: str = ""
    image: str = ""
    source: str = ""
    category: str = "world"
    published: str = ""


class UrlPayload(BaseModel):
    url: str


def create_app() -> FastAPI:
    cfg = AppConfig(BASE_DIR)
    db = NewsDB(BASE_DIR / "rits.db")

    state: Dict[str, Any] = {
        "loading": False,
        "brief": None,
        "lock": threading.Lock(),
    }

    def _run_fetch() -> None:
        with state["lock"]:
            if state["loading"]:
                return
            state["loading"] = True
        try:
            brief = fetch_daily_brief(cfg.get_feeds(), cfg.data.get("gemini_api_key", ""))
            state["brief"] = brief
        finally:
            state["loading"] = False

    # Start fetching today's news immediately on app startup!
    threading.Thread(target=_run_fetch, daemon=True).start()

    app = FastAPI(title="Rīts")

    @app.get("/api/brief")
    def get_brief():
        saved = db.saved_urls()
        brief = state["brief"]
        if brief:
            for s in brief.get("stories", []):
                s["saved"] = s["url"] in saved
        return {
            "loading": state["loading"],
            "brief": brief,
            "saved_count": len(saved),
        }

    @app.post("/api/refresh")
    def refresh_brief():
        if not state["loading"]:
            threading.Thread(target=_run_fetch, daemon=True).start()
        return {"ok": True, "loading": True}

    @app.get("/api/saved")
    def list_saved():
        return {"articles": db.list_saved()}

    @app.post("/api/save")
    def save_article(payload: SaveArticlePayload):
        db.save_article(payload.model_dump())
        return {"ok": True}

    @app.post("/api/unsave")
    def unsave_article(payload: UrlPayload):
        db.unsave_article(payload.url)
        return {"ok": True}

    @app.get("/api/settings")
    def get_settings():
        return {
            "startup_enabled": cfg.is_startup_enabled(),
            "feeds": cfg.get_feeds(),
            "has_gemini_key": bool(cfg.data.get("gemini_api_key")),
        }

    @app.post("/api/startup")
    def toggle_startup(payload: StartupPayload):
        enabled = cfg.set_startup_enabled(payload.enabled)
        return {"ok": True, "startup_enabled": enabled}

    @app.post("/api/feeds/toggle")
    def toggle_feed(payload: FeedTogglePayload):
        ok = cfg.toggle_feed(payload.id, payload.enabled)
        if not ok:
            raise HTTPException(status_code=404, detail="Feed not found")
        return {"ok": True, "feeds": cfg.get_feeds()}

    @app.post("/api/feeds/add")
    def add_feed(payload: FeedAddPayload):
        if not payload.name.strip() or not payload.url.strip().startswith("http"):
            raise HTTPException(status_code=400, detail="Enter a valid name and RSS URL (http/https)")
        created = cfg.add_feed(payload.name, payload.url, payload.category)
        return {"ok": True, "feed": created, "feeds": cfg.get_feeds()}

    @app.delete("/api/feeds/{feed_id}")
    def delete_feed(feed_id: str):
        ok = cfg.delete_feed(feed_id)
        if not ok:
            raise HTTPException(status_code=404, detail="Feed not found")
        return {"ok": True, "feeds": cfg.get_feeds()}

    @app.post("/api/gemini-key")
    def set_gemini_key(payload: GeminiKeyPayload):
        cfg.set_gemini_key(payload.api_key)
        return {"ok": True, "has_gemini_key": bool(payload.api_key.strip())}

    @app.get("/api/article")
    def read_article_preview(url: str = ""):
        if not url.startswith("http"):
            raise HTTPException(status_code=400, detail="Invalid article URL")
        return fetch_article_preview(url)

    @app.post("/api/open-url")
    def open_url(payload: UrlPayload):
        if payload.url.startswith("http"):
            webbrowser.open(payload.url)
            return {"ok": True}
        raise HTTPException(status_code=400, detail="Invalid URL")

    if ASSETS_DIR.exists():
        app.mount("/assets", StaticFiles(directory=str(ASSETS_DIR)), name="assets")
    if UI_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(UI_DIR)), name="static")

    @app.get("/")
    def index():
        return FileResponse(str(UI_DIR / "index.html"))

    return app
