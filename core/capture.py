"""화면 캡처 모듈 — win32gui로 창 탐색, mss로 스크린샷."""
from __future__ import annotations

import logging
from typing import Optional

import win32gui
import mss
from PIL import Image

logger = logging.getLogger(__name__)


class ScreenCapture:
    def capture_window(self, title: str) -> Optional[Image.Image]:
        """title이 포함된 윈도우를 찾아 캡처. 못 찾으면 None 반환."""
        hwnd = self._find_window(title)
        if not hwnd:
            logger.warning("창을 찾을 수 없음: '%s'", title)
            return None

        rect = win32gui.GetWindowRect(hwnd)
        x, y, x2, y2 = rect
        w, h = x2 - x, y2 - y

        if w <= 0 or h <= 0:
            logger.warning("창 크기 오류: %dx%d", w, h)
            return None

        return self.capture_region(x, y, w, h)

    def capture_region(self, x: int, y: int, w: int, h: int) -> Image.Image:
        """지정 영역 캡처."""
        with mss.mss() as sct:
            raw = sct.grab({"top": y, "left": x, "width": w, "height": h})
            return Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")

    def capture_fullscreen(self) -> Image.Image:
        """전체 화면 캡처 (폴백)."""
        with mss.mss() as sct:
            raw = sct.grab(sct.monitors[1])
            return Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")

    def _find_window(self, partial_title: str) -> Optional[int]:
        """제목에 partial_title이 포함된 첫 번째 hwnd 반환."""
        found: list[int] = []

        def _callback(hwnd: int, _: None) -> bool:
            if win32gui.IsWindowVisible(hwnd):
                text = win32gui.GetWindowText(hwnd)
                if partial_title.lower() in text.lower():
                    found.append(hwnd)
            return True

        win32gui.EnumWindows(_callback, None)
        return found[0] if found else None
