"""uma-translator 진입점 — 모듈 조립 및 실행."""
from __future__ import annotations

import logging
import sys
import threading
from pathlib import Path

import keyboard
import yaml
from PyQt6.QtWidgets import QApplication

logger = logging.getLogger(__name__)


def _setup_logging() -> None:
    Path("data").mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler("data/translator.log", encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )


def _load_config(path: str = "config.yaml") -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _pipeline(capture, ocr, translator, overlay) -> None:
    """F2 단축키 콜백 — 캡처 → OCR → 번역 → 오버레이."""
    logger.info("단축키 감지 — 캡처 시작")

    # 1. 캡처
    try:
        image = capture.capture_window("ウマ娘")
        if image is None:
            logger.warning("DMM 창 미발견 → 전체 화면 캡처")
            image = capture.capture_fullscreen()
    except Exception as e:
        logger.error("캡처 실패: %s", e)
        return

    # 2. OCR
    try:
        text = ocr.extract_text(image)
        if not text:
            logger.info("OCR 결과 없음 — 건너뜀")
            return
    except Exception as e:
        logger.error("OCR 실패: %s", e)
        return

    # 3. 번역
    try:
        result = translator.translate(text)
    except Exception as e:
        logger.error("번역 실패: %s", e)
        overlay.show_translation(f"[번역 오류] {e}")
        return

    # 4. 오버레이 표시
    display = f"[원문] {result.original}\n{result.translated}"
    if result.cached:
        display += "\n(캐시)"
    overlay.show_translation(display)

    used, limit = translator.get_usage()
    logger.info("DeepL 사용량: %d / %d자 (%.1f%%)", used, limit, used / limit * 100)


def main() -> None:
    _setup_logging()
    cfg = _load_config()

    from core.capture import ScreenCapture
    from core.ocr import OCREngine
    from core.translator import Translator
    from ui.overlay import OverlayWindow

    # 모듈 초기화
    capture = ScreenCapture()
    ocr = OCREngine(device=cfg["ocr"]["device"])
    translator = Translator(monthly_limit=cfg["deepl"]["monthly_limit"])

    # PyQt6 앱 및 오버레이 (메인 스레드에서 생성)
    app = QApplication(sys.argv)
    overlay = OverlayWindow(cfg["overlay"])

    # F2 단축키 — 별도 스레드에서 파이프라인 실행 (Qt 블로킹 방지)
    hotkey = cfg["hotkey"]["capture"]
    keyboard.add_hotkey(
        hotkey,
        lambda: threading.Thread(
            target=_pipeline, args=(capture, ocr, translator, overlay), daemon=True
        ).start(),
    )

    logger.info("준비 완료. %s 를 눌러 번역 시작. Ctrl+C 로 종료.", hotkey)

    try:
        sys.exit(app.exec())
    except KeyboardInterrupt:
        logger.info("종료 요청")


if __name__ == "__main__":
    main()
