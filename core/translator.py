"""DeepL 번역 모듈."""
from __future__ import annotations
import logging
from dataclasses import dataclass
import deepl
from core.cache import TranslationCache

logger = logging.getLogger(__name__)

@dataclass
class TranslationResult:
    original: str
    translated: str
    cached: bool
    char_count: int

class Translator:
    def __init__(self, api_key: str, monthly_limit: int, cache: TranslationCache) -> None:
        self._client = deepl.Translator(api_key)
        self._monthly_limit = monthly_limit
        self._cache = cache

    def translate(self, text: str) -> TranslationResult:
        if not text.strip():
            return TranslationResult(original=text, translated="", cached=False, char_count=0)
        cached = self._cache.get(text)
        if cached:
            return TranslationResult(original=text, translated=cached, cached=True, char_count=0)
        used, limit = self.get_usage()
        if used + len(text) > limit:
            raise RuntimeError(f"DeepL 월 한도({limit:,}자) 초과 위험. 번역 중단.")
        result = self._client.translate_text(text, source_lang="JA", target_lang="KO")
        self._cache.set(text, result.text)
        return TranslationResult(original=text, translated=result.text,
                                 cached=False, char_count=len(text))

    def get_usage(self) -> tuple[int, int]:
        usage = self._client.get_usage()
        return usage.character.count, self._monthly_limit
