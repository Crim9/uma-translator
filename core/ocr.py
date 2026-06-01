"""OCR 모듈 — MangaOCR로 일본어 텍스트 추출."""
from __future__ import annotations
import logging
from PIL import Image

logger = logging.getLogger(__name__)

class OCREngine:
    def __init__(self, device: str = "cpu") -> None:
        logger.info(f"MangaOCR 로딩 중 (device={device})...")
        from manga_ocr import MangaOcr
        self._ocr = MangaOcr(pretrained_model_name_or_path="kha-white/manga-ocr-base",
                              force_cpu=(device == "cpu"))
        logger.info("MangaOCR 로드 완료")

    def extract_text(self, image: Image.Image) -> str:
        try:
            text = self._ocr(image)
            return text.strip()
        except Exception as e:
            logger.error(f"OCR 실패: {e}")
            return ""
