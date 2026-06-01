from unittest.mock import MagicMock, patch
from PIL import Image
from core.ocr import OCREngine

def test_success():
    with patch("manga_ocr.MangaOcr") as M:
        m = MagicMock(return_value="テスト")
        M.return_value = m
        e = OCREngine("cpu"); e._ocr = m
        assert e.extract_text(Image.new("RGB", (200,100))) == "テスト"

def test_fail_empty():
    with patch("manga_ocr.MangaOcr") as M:
        m = MagicMock(side_effect=RuntimeError("err"))
        M.return_value = m
        e = OCREngine("cpu"); e._ocr = m
        assert e.extract_text(Image.new("RGB", (200,100))) == ""
