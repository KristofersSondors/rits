"""SQLite storage for bookmarked articles and cached daily briefs."""

import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


class NewsDB:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS saved_articles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    url TEXT NOT NULL UNIQUE,
                    title TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    source TEXT NOT NULL,
                    category TEXT NOT NULL,
                    published TEXT NOT NULL,
                    saved_at TEXT NOT NULL
                );
                """
            )

    def save_article(self, article: Dict[str, Any]) -> bool:
        now = datetime.now(timezone.utc).isoformat()
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO saved_articles (url, title, summary, source, category, published, saved_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    article["url"],
                    article["title"],
                    article.get("summary", ""),
                    article.get("source", ""),
                    article.get("category", "world"),
                    article.get("published", ""),
                    now,
                ),
            )
            return True

    def unsave_article(self, url: str) -> bool:
        with self._lock, self._connect() as conn:
            cur = conn.execute("DELETE FROM saved_articles WHERE url = ?", (url,))
            return cur.rowcount > 0

    def list_saved(self) -> List[Dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT * FROM saved_articles ORDER BY id DESC").fetchall()
            return [dict(r) for r in rows]

    def saved_urls(self) -> set:
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT url FROM saved_articles").fetchall()
            return {r["url"] for r in rows}
