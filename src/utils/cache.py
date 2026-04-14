"""
SQLite 缓存管理器
"""
import sqlite3
import json
import time
from pathlib import Path
from typing import Any, Optional

from config.settings import settings


class CacheManager:
    """SQLite 缓存管理器"""

    def __init__(self, db_path: Optional[str] = None):
        if db_path is None:
            db_path = str(settings.data_dir / "cache.db")
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """初始化数据库表"""
        with self._get_conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS cache (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    expire_at REAL NOT NULL,
                    created_at REAL NOT NULL
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_cache_expire ON cache(expire_at)
            """)

    def _get_conn(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def get(self, key: str) -> Optional[Any]:
        """获取缓存，过期返回 None"""
        with self._get_conn() as conn:
            cursor = conn.execute(
                "SELECT value, expire_at FROM cache WHERE key = ?",
                (key,)
            )
            row = cursor.fetchone()
            if row is None:
                return None
            value, expire_at = row
            if time.time() > expire_at:
                # 过期，删除
                conn.execute("DELETE FROM cache WHERE key = ?", (key,))
                return None
            return json.loads(value)

    def set(self, key: str, value: Any, ttl: int = 3600):
        """设置缓存，ttl 单位秒"""
        now = time.time()
        expire_at = now + ttl
        with self._get_conn() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO cache (key, value, expire_at, created_at)
                   VALUES (?, ?, ?, ?)""",
                (key, json.dumps(value, ensure_ascii=False), expire_at, now)
            )

    def delete(self, key: str):
        """删除缓存"""
        with self._get_conn() as conn:
            conn.execute("DELETE FROM cache WHERE key = ?", (key,))

    def clear_expired(self):
        """清理所有过期缓存"""
        with self._get_conn() as conn:
            conn.execute("DELETE FROM cache WHERE expire_at < ?", (time.time(),))

    def clear_all(self):
        """清空所有缓存"""
        with self._get_conn() as conn:
            conn.execute("DELETE FROM cache")


# 全局缓存实例
cache = CacheManager()
