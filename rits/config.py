"""Configuration, curated RSS feeds, and Windows Startup toggle."""

import json
import os
import subprocess
from pathlib import Path
from typing import Any, Dict, List

DEFAULT_FEEDS = [
    # Tech & AI
    {"id": "verge", "name": "The Verge", "category": "tech", "url": "https://www.theverge.com/rss/index.xml", "enabled": True},
    {"id": "techcrunch", "name": "TechCrunch", "category": "tech", "url": "https://techcrunch.com/feed/", "enabled": True},
    {"id": "ars", "name": "Ars Technica", "category": "tech", "url": "https://feeds.arstechnica.com/arstechnica/index", "enabled": True},
    {"id": "wired", "name": "WIRED", "category": "tech", "url": "https://www.wired.com/feed/rss", "enabled": True},
    {"id": "mit-tech", "name": "MIT Tech Review", "category": "tech", "url": "https://www.technologyreview.com/feed/", "enabled": True},
    {"id": "engadget", "name": "Engadget", "category": "tech", "url": "https://www.engadget.com/rss.xml", "enabled": True},
    {"id": "hn", "name": "Hacker News", "category": "tech", "url": "https://hnrss.org/frontpage?count=12", "enabled": True},
    # Latvia & Baltics
    {"id": "lsm-en", "name": "LSM.lv (English)", "category": "latvia", "url": "https://eng.lsm.lv/rss/", "enabled": True},
    {"id": "lsm-lv", "name": "LSM.lv Ziņas", "category": "latvia", "url": "https://www.lsm.lv/rss/", "enabled": True},
    {"id": "delfi-lv", "name": "Delfi.lv", "category": "latvia", "url": "https://www.delfi.lv/rss/index.xml", "enabled": True},
    {"id": "tvnet-lv", "name": "TVNET.lv", "category": "latvia", "url": "https://www.tvnet.lv/rss", "enabled": True},
    {"id": "baltic-times", "name": "The Baltic Times", "category": "latvia", "url": "https://www.baltictimes.com/rss/", "enabled": True},
    {"id": "err-baltics", "name": "ERR News", "category": "latvia", "url": "https://news.err.ee/rss", "enabled": True},
    # World News
    {"id": "bbc-world", "name": "BBC World", "category": "world", "url": "https://feeds.bbci.co.uk/news/world/rss.xml", "enabled": True},
    {"id": "guardian-world", "name": "The Guardian", "category": "world", "url": "https://www.theguardian.com/world/rss", "enabled": True},
    {"id": "npr-world", "name": "NPR World", "category": "world", "url": "https://feeds.npr.org/1004/rss.xml", "enabled": True},
    {"id": "aljazeera", "name": "Al Jazeera", "category": "world", "url": "https://www.aljazeera.com/xml/rss/all.xml", "enabled": True},
    {"id": "dw-world", "name": "DW World", "category": "world", "url": "https://rss.dw.com/rdf/rss-en-world", "enabled": True},
    {"id": "france24", "name": "France 24", "category": "world", "url": "https://www.france24.com/en/rss", "enabled": True},
    {"id": "sky-world", "name": "Sky News World", "category": "world", "url": "https://feeds.skynews.com/feeds/rss/world.xml", "enabled": True},
]


class AppConfig:
    def __init__(self, base_dir: Path):
        self.base_dir = base_dir
        self.config_path = base_dir / "config.json"
        self.data: Dict[str, Any] = self._load()

    def _load(self) -> Dict[str, Any]:
        if self.config_path.exists():
            try:
                loaded = json.loads(self.config_path.read_text(encoding="utf-8"))
                loaded.setdefault("feeds", [])
                loaded.setdefault("gemini_api_key", "")
                # Auto-merge any newly added default feeds without overwriting user toggles
                existing_ids = {f.get("id") for f in loaded["feeds"]}
                added = False
                for df in DEFAULT_FEEDS:
                    if df["id"] not in existing_ids:
                        loaded["feeds"].append(dict(df))
                        added = True
                if added:
                    self._save(loaded)
                return loaded
            except Exception:
                pass
        data = {
            "feeds": [dict(f) for f in DEFAULT_FEEDS],
            "gemini_api_key": "",
        }
        self._save(data)
        return data

    def _save(self, data: Dict[str, Any]) -> None:
        self.config_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def save(self) -> None:
        self._save(self.data)

    def get_feeds(self) -> List[Dict[str, Any]]:
        return self.data.get("feeds", [])

    def toggle_feed(self, feed_id: str, enabled: bool) -> bool:
        for f in self.data.get("feeds", []):
            if f.get("id") == feed_id:
                f["enabled"] = bool(enabled)
                self.save()
                return True
        return False

    def add_feed(self, name: str, url: str, category: str) -> Dict[str, Any]:
        slug = "".join(c if c.isalnum() else "-" for c in name.lower()).strip("-") or "feed"
        existing = {f.get("id") for f in self.data.get("feeds", [])}
        fid = slug
        i = 2
        while fid in existing:
            fid = f"{slug}-{i}"
            i += 1
        entry = {
            "id": fid,
            "name": name.strip(),
            "category": category if category in ("tech", "latvia", "world") else "world",
            "url": url.strip(),
            "enabled": True,
        }
        self.data["feeds"].append(entry)
        self.save()
        return entry

    def delete_feed(self, feed_id: str) -> bool:
        feeds = self.data.get("feeds", [])
        next_feeds = [f for f in feeds if f.get("id") != feed_id]
        if len(next_feeds) == len(feeds):
            return False
        self.data["feeds"] = next_feeds
        self.save()
        return True

    def set_gemini_key(self, key: str) -> None:
        self.data["gemini_api_key"] = key.strip()
        self.save()

    @property
    def startup_shortcut_path(self) -> Path:
        appdata = os.environ.get("APPDATA", "")
        return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / "Rīts.lnk"

    def is_startup_enabled(self) -> bool:
        return self.startup_shortcut_path.exists()

    def set_startup_enabled(self, enabled: bool) -> bool:
        lnk = self.startup_shortcut_path
        if not enabled:
            if lnk.exists():
                lnk.unlink(missing_ok=True)
            return False

        pythonw = self.base_dir / ".venv" / "Scripts" / "pythonw.exe"
        main_py = self.base_dir / "main.py"
        icon_ico = self.base_dir / "assets" / "icon.ico"

        ps_cmd = (
            "$wsh = New-Object -ComObject WScript.Shell; "
            f"$sc = $wsh.CreateShortcut('{str(lnk)}'); "
            f"$sc.TargetPath = '{str(pythonw)}'; "
            f"$sc.Arguments = '\"{str(main_py)}\"'; "
            f"$sc.WorkingDirectory = '{str(self.base_dir)}'; "
            f"$sc.IconLocation = '{str(icon_ico)},0'; "
            "$sc.Description = 'Rīts — Daily News Brief'; "
            "$sc.Save()"
        )
        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_cmd],
            capture_output=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return lnk.exists()
