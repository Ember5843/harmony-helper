"""SQLite cache with FTS5 full-text search for HarmonyOS documents."""

from __future__ import annotations

import json
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .config import CACHE_DIR, TTL_DAYS

_DB_NAME = "docs.db"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS docs (
    rowid      INTEGER PRIMARY KEY AUTOINCREMENT,
    slug       TEXT    NOT NULL UNIQUE,
    title      TEXT    NOT NULL DEFAULT '',
    category   TEXT    NOT NULL DEFAULT '',
    markdown   TEXT    NOT NULL DEFAULT '',
    html       TEXT    NOT NULL DEFAULT '',
    source_url TEXT    NOT NULL DEFAULT '',
    navigation TEXT    NOT NULL DEFAULT '',
    api_updated TEXT   NOT NULL DEFAULT '',
    fetched_at REAL    NOT NULL DEFAULT 0,
    fetch_count INTEGER NOT NULL DEFAULT 1
);

CREATE VIRTUAL TABLE IF NOT EXISTS docs_fts USING fts5(
    title,
    markdown,
    content=docs,
    content_rowid=rowid,
    tokenize='unicode61 remove_diacritics 2'
);

-- Triggers to keep FTS5 in sync with the docs table
CREATE TRIGGER IF NOT EXISTS docs_ai AFTER INSERT ON docs BEGIN
    INSERT INTO docs_fts(rowid, title, markdown)
    VALUES (new.rowid, new.title, new.markdown);
END;

CREATE TRIGGER IF NOT EXISTS docs_ad AFTER DELETE ON docs BEGIN
    INSERT INTO docs_fts(docs_fts, rowid, title, markdown)
    VALUES ('delete', old.rowid, old.title, old.markdown);
END;

CREATE TRIGGER IF NOT EXISTS docs_au AFTER UPDATE ON docs BEGIN
    INSERT INTO docs_fts(docs_fts, rowid, title, markdown)
    VALUES ('delete', old.rowid, old.title, old.markdown);
    INSERT INTO docs_fts(rowid, title, markdown)
    VALUES (new.rowid, new.title, new.markdown);
END;
"""


@dataclass
class CachedDoc:
    """A document retrieved from the cache."""

    slug: str
    title: str
    category: str
    markdown: str
    html: str
    source_url: str
    navigation: str
    api_updated: str
    fetched_at: float
    fetch_count: int


@dataclass
class SearchResult:
    """A single search result with snippet."""

    slug: str
    title: str
    category: str
    snippet: str
    score: float
    api_updated: str


class DocCache:
    """SQLite-backed document cache with FTS5 full-text search."""

    def __init__(self, db_path: Path | None = None) -> None:
        if db_path is None:
            CACHE_DIR.mkdir(parents=True, exist_ok=True)
            db_path = CACHE_DIR / _DB_NAME
        else:
            db_path.parent.mkdir(parents=True, exist_ok=True)
        self._db_path = db_path
        self._conn = sqlite3.connect(str(db_path))
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(_SCHEMA)
        self._conn.commit()
        # Check FTS5 availability
        self._fts5_available = self._check_fts5()

    def _check_fts5(self) -> bool:
        try:
            self._conn.execute("SELECT * FROM docs_fts LIMIT 0")
            return True
        except sqlite3.OperationalError:
            return False

    def close(self) -> None:
        self._conn.close()

    def get(self, slug: str, max_age_days: int = TTL_DAYS) -> CachedDoc | None:
        """Return a cached document if present and not stale.

        Args:
            slug: Document slug.
            max_age_days: Maximum age in days before considered stale.

        Returns:
            CachedDoc or None.
        """
        row = self._conn.execute(
            "SELECT * FROM docs WHERE slug = ?", (slug,)
        ).fetchone()
        if row is None:
            return None
        age_days = (time.time() - row["fetched_at"]) / 86400
        if age_days > max_age_days:
            return None
        return CachedDoc(
            slug=row["slug"],
            title=row["title"],
            category=row["category"],
            markdown=row["markdown"],
            html=row["html"],
            source_url=row["source_url"],
            navigation=row["navigation"],
            api_updated=row["api_updated"],
            fetched_at=row["fetched_at"],
            fetch_count=row["fetch_count"],
        )

    def put(
        self,
        slug: str,
        title: str,
        category: str,
        markdown: str,
        html: str = "",
        source_url: str = "",
        navigation: str = "",
        api_updated: str = "",
    ) -> None:
        """Insert or update a document in the cache.

        The FTS5 index is automatically updated via triggers.
        """
        now = time.time()
        existing = self._conn.execute(
            "SELECT fetch_count FROM docs WHERE slug = ?", (slug,)
        ).fetchone()
        count = (existing["fetch_count"] + 1) if existing else 1

        self._conn.execute(
            """INSERT INTO docs (slug, title, category, markdown, html,
                                 source_url, navigation, api_updated,
                                 fetched_at, fetch_count)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(slug) DO UPDATE SET
                   title = excluded.title,
                   category = excluded.category,
                   markdown = excluded.markdown,
                   html = excluded.html,
                   source_url = excluded.source_url,
                   navigation = excluded.navigation,
                   api_updated = excluded.api_updated,
                   fetched_at = excluded.fetched_at,
                   fetch_count = excluded.fetch_count""",
            (slug, title, category, markdown, html, source_url,
             navigation, api_updated, now, count),
        )
        self._conn.commit()

    def search(
        self,
        query: str,
        category: str | None = None,
        limit: int = 10,
    ) -> list[SearchResult]:
        """Full-text search across cached documents.

        Args:
            query: FTS5 query string (supports AND, OR, NOT, prefix*).
            category: Optional category filter.
            limit: Maximum results.

        Returns:
            List of SearchResult with snippets.
        """
        if not self._fts5_available:
            return self._fallback_search(query, category, limit)

        sql = """
            SELECT d.slug, d.title, d.category, d.api_updated,
                   snippet(docs_fts, 1, '**', '**', '...', 40) AS snippet,
                   rank
            FROM docs_fts
            JOIN docs d ON d.rowid = docs_fts.rowid
            WHERE docs_fts MATCH ?
        """
        params: list = [query]
        if category:
            sql += " AND d.category = ?"
            params.append(category)
        sql += " ORDER BY rank LIMIT ?"
        params.append(limit)

        rows = self._conn.execute(sql, params).fetchall()
        return [
            SearchResult(
                slug=r["slug"],
                title=r["title"],
                category=r["category"],
                snippet=r["snippet"],
                score=abs(r["rank"]),
                api_updated=r["api_updated"],
            )
            for r in rows
        ]

    def _fallback_search(
        self, query: str, category: str | None, limit: int
    ) -> list[SearchResult]:
        """LIKE-based fallback when FTS5 is unavailable."""
        pattern = f"%{query}%"
        sql = """
            SELECT slug, title, category, markdown, api_updated
            FROM docs
            WHERE (title LIKE ? OR markdown LIKE ?)
        """
        params: list = [pattern, pattern]
        if category:
            sql += " AND category = ?"
            params.append(category)
        sql += " LIMIT ?"
        params.append(limit)

        rows = self._conn.execute(sql, params).fetchall()
        results = []
        for r in rows:
            md = r["markdown"]
            # Generate a simple snippet
            idx = md.lower().find(query.lower())
            if idx >= 0:
                start = max(0, idx - 60)
                end = min(len(md), idx + len(query) + 60)
                snippet = ("..." if start > 0 else "") + md[start:end] + ("..." if end < len(md) else "")
            else:
                snippet = md[:120] + "..."
            results.append(
                SearchResult(
                    slug=r["slug"],
                    title=r["title"],
                    category=r["category"],
                    snippet=snippet,
                    score=0.0,
                    api_updated=r["api_updated"],
                )
            )
        return results

    def stats(self) -> dict:
        """Return cache statistics."""
        total = self._conn.execute("SELECT COUNT(*) AS c FROM docs").fetchone()["c"]
        categories = self._conn.execute(
            "SELECT category, COUNT(*) AS c FROM docs GROUP BY category ORDER BY c DESC"
        ).fetchall()
        oldest_row = self._conn.execute(
            "SELECT MIN(fetched_at) AS t FROM docs"
        ).fetchone()
        newest_row = self._conn.execute(
            "SELECT MAX(fetched_at) AS t FROM docs"
        ).fetchone()
        return {
            "total_docs": total,
            "db_path": str(self._db_path),
            "fts5_available": self._fts5_available,
            "categories": {r["category"]: r["c"] for r in categories},
            "oldest_fetched": oldest_row["t"] if oldest_row else None,
            "newest_fetched": newest_row["t"] if newest_row else None,
        }

    def clear_stale(self, max_age_days: int = TTL_DAYS) -> int:
        """Delete documents older than ``max_age_days``. Returns count deleted."""
        cutoff = time.time() - (max_age_days * 86400)
        cursor = self._conn.execute("DELETE FROM docs WHERE fetched_at < ?", (cutoff,))
        self._conn.commit()
        return cursor.rowcount

    def clear_category(self, category: str) -> int:
        """Delete all documents in a category. Returns count deleted."""
        cursor = self._conn.execute("DELETE FROM docs WHERE category = ?", (category,))
        self._conn.commit()
        return cursor.rowcount

    def clear_all(self) -> int:
        """Delete all cached documents. Returns count deleted."""
        count = self._conn.execute("SELECT COUNT(*) AS c FROM docs").fetchone()["c"]
        self._conn.execute("DELETE FROM docs")
        self._conn.commit()
        return count
