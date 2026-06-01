"""OCR 모듈 — MangaOCR로 일본어 텍스트 추출."""
from __future__ import annotations

import logging
from typing import Optional

from PIL import Image

logger = logging.getLogger(__name__)


class OCREngine:
    _instance: Optional["OCREngine"] = None
    _ocr = None

    def __new__(cls, device: str = "cpu") -> "OCREngine":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load(device)
        return cls._instance

    def _load(self, device: str) -> None:
        """모델 최초 1회 로딩."""
        logger.info("MangaOCR 로딩 중 (device=%s)...", device)
        try:
            from manga_ocr import MangaOcr
            self._ocr = MangaOcr(
                pretrained_model_name_or_path="kha-white/manga-ocr-base",
                force_cpu=(device == "cpu"),
            )
            logger.info("MangaOCR 로드 완료")
        except Exception as e:
            logger.error("MangaOCR 로드 실패: %s", e)
            self._ocr = None

    def extract_text(self, image: Image.Image) -> str:
        """이미지에서 일본어 텍스트 추출. 실패 시 빈 문자열 반환."""
        if self._ocr is None:
            logger.error("OCR 엔진이 초기화되지 않음")
            return ""
        try:
            return self._ocr(image).strip()
        except Exception as e:
            logger.error("OCR 실패: %s", e)
            return ""
