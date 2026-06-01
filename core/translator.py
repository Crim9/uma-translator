"""DeepL 번역 모듈 — .env에서 API 키 로딩, SQLite 캐시 연동."""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass

import deepl
from dotenv import load_dotenv

from core.cache import TranslationCache

load_dotenv()  # 프로젝트 루트 .env 자동 탐색

logger = logging.getLogger(__name__)


@dataclass
class TranslationResult:
    original: str
    translated: str
    cached: bool
    char_count: int


class Translator:
    def __init__(self, monthly_limit: int = 500_000, db_path: str = "data/cache.db") -> None:
        api_key = os.environ.get("DEEPL_API_KEY", "")
        if not api_key:
            raise ValueError(".env 또는 환경변수에 DEEPL_API_KEY가 없습니다.")

        self._client = deepl.Translator(api_key)
        self._monthly_limit = monthly_limit
        self._cache = TranslationCache(db_path)
        logger.info("Translator 초기화 완료 (월 한도: %d자)", monthly_limit)

    def translate(self, text: str) -> TranslationResult:
        """일본어 → 한국어 번역. 캐시 히트 시 DeepL 미호출."""
        text = text.strip()
        if not text:
            return TranslationResult(original=text, translated="", cached=False, char_count=0)

        cached = self._cache.get(text)
        if cached:
            logger.debug("캐시 히트: %s", text[:30])
            return TranslationResult(original=text, translated=cached, cached=True, char_count=0)

        used, limit = self.get_usage()
        if used + len(text) > limit:
            logger.error("DeepL 월 한도 초과 위험 (사용: %d / 한도: %d)", used, limit)
            raise RuntimeError(f"DeepL 월 한도({limit:,}자) 초과 위험. 번역 중단.")

        try:
            result = self._client.translate_text(text, source_lang="JA", target_lang="KO")
        except deepl.DeepLException as e:
            logger.error("DeepL API 오류: %s", e)
            raise

        self._cache.set(text, result.text)
        logger.info("번역 완료 (%d자): %s", len(text), text[:30])
        return TranslationResult(
            original=text,
            translated=result.text,
            cached=False,
            char_count=len(text),
        )

    def get_usage(self) -> tuple[int, int]:
        """(사용 문자 수, 월 한도) 반환."""
        usage = self._client.get_usage()
        return usage.character.count, self._monthly_limit
