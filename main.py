"""uma-translator 진입점 — 모듈 조립 및 실행."""
from __future__ import annotations
import logging
import sys
import threading
from pathlib import Path
import yaml

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler("data/translator.log", encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger(__name__)


def load_config(path: str = "config.yaml") -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def main() -> None:
    cfg = load_config()

    # ── 모듈 초기화 ──────────────────────────────
    from core.cache import TranslationCache
    from core.capture import ScreenCapture, CaptureError
    from core.ocr import OCREngine
    from core.translator import Translator
    from core.hotkey import HotkeyManager
    from ui.overlay import OverlayWindow

    cache = TranslationCache("data/cache.db")
    capture = ScreenCapture()
    ocr = OCREngine(device=cfg["ocr"]["device"])
    translator = Translator(
        api_key=cfg["deepl"]["api_key"],
        monthly_limit=cfg["deepl"]["monthly_limit"],
        cache=cache,
    )
    overlay = OverlayWindow(cfg["overlay"])
    hotkey_mgr = HotkeyManager()

    # ── 오버레이 스레드 시작 ──────────────────────
    overlay_thread = threading.Thread(target=overlay.run, daemon=True)
    overlay_thread.start()

    # ── 캡처→OCR→번역 파이프라인 ─────────────────
    def on_capture_hotkey() -> None:
        logger.info("단축키 감지 — 캡처 시작")
        try:
            # 1. 캡처 (DMM 창 우선, 없으면 전체 화면)
            try:
                image = capture.capture_window("ウマ娘")
            except CaptureError:
                logger.warning("DMM 창 미발견 → 전체 화면 캡처")
                image = capture.capture_fullscreen()

            # 2. OCR
            text = ocr.extract_text(image)
            if not text:
                logger.info("OCR 결과 없음 — 건너뜀")
                return

            # 3. 번역
            result = translator.translate(text)

            # 4. 오버레이 표시
            overlay.show(result.original, result.translated, result.cached)

            used, limit = translator.get_usage()
            logger.info(f"DeepL 사용량: {used:,}/{limit:,}자 ({used/limit*100:.1f}%)")

        except Exception as e:
            logger.error(f"파이프라인 오류: {e}", exc_info=True)
            overlay.show("[오류]", str(e), False)

    # ── 단축키 등록 ──────────────────────────────
    hotkey_key = cfg["hotkey"]["capture"]
    hotkey_mgr.register(hotkey_key, on_capture_hotkey)
    hotkey_mgr.start()

    logger.info(f"준비 완료. {hotkey_key} 를 눌러 번역 시작. Ctrl+C 로 종료.")
    try:
        import keyboard
        keyboard.wait()   # 메인 스레드 블로킹
    except KeyboardInterrupt:
        logger.info("종료 요청")
    finally:
        hotkey_mgr.stop()
        cache.close()


if __name__ == "__main__":
    main()
