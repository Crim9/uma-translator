"""SQLite 번역 캐시."""
from __future__ import annotations

import logging
import sqlite3
from pathlib import Path

logger = logging.getLogger(__name__)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS translations (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    original    TEXT    UNIQUE NOT NULL,
    translated  TEXT    NOT NULL,
    timestamp   DATETIME DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_original ON translations(original);
"""


class TranslationCache:
    def __init__(self, db_path: str = "data/cache.db") -> None:
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._db_path = db_path
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.executescript(_SCHEMA)
        self._conn.commit()
        logger.info("캐시 DB 초기화 완료: %s", db_path)

    def get(self, text: str) -> str | None:
        """캐시 히트 시 번역문 반환, 없으면 None."""
        row = self._conn.execute(
            "SELECT translated FROM translations WHERE original = ?", (text,)
        ).fetchone()
        return row[0] if row else None

    def set(self, original: str, translated: str) -> None:
        """번역 결과 저장. 중복 원문은 무시."""
        try:
            self._conn.execute(
                "INSERT OR IGNORE INTO translations (original, translated) VALUES (?, ?)",
                (original, translated),
            )
            self._conn.commit()
        except sqlite3.Error as e:
            logger.error("캐시 저장 실패: %s", e)

    def get_stats(self) -> dict:
        """{'total': int, 'size_bytes': int} 반환."""
        total = self._conn.execute("SELECT COUNT(*) FROM translations").fetchone()[0]
        size = Path(self._db_path).stat().st_size
        return {"total": total, "size_bytes": size}

    def close(self) -> None:
        self._conn.close()
