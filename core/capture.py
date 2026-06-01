"""화면 캡처 모듈 — mss 기반, 게임 창 또는 전체 화면 캡처."""
from __future__ import annotations
import logging
from typing import Optional
import mss
from PIL import Image

logger = logging.getLogger(__name__)

class CaptureError(Exception):
    pass

class ScreenCapture:
    def capture_window(self, title: str) -> Image.Image:
        import ctypes, ctypes.wintypes
        hwnd = ctypes.windll.user32.FindWindowW(None, title)
        if not hwnd:
            hwnd = self._find_window_partial(title)
        if not hwnd:
            raise CaptureError(f"창을 찾을 수 없음: '{title}'")
        rect = ctypes.wintypes.RECT()
        ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))
        x, y = rect.left, rect.top
        w, h = rect.right - rect.left, rect.bottom - rect.top
        if w <= 0 or h <= 0:
            raise CaptureError(f"창 크기 오류: {w}x{h}")
        return self.capture_region(x, y, w, h)

    def capture_region(self, x: int, y: int, w: int, h: int) -> Image.Image:
        with mss.mss() as sct:
            raw = sct.grab({"top": y, "left": x, "width": w, "height": h})
            return Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")

    def capture_fullscreen(self) -> Image.Image:
        with mss.mss() as sct:
            raw = sct.grab(sct.monitors[1])
            return Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")

    def _find_window_partial(self, partial_title: str) -> Optional[int]:
        import ctypes
        found = []
        @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_int, ctypes.c_int)
        def _cb(hwnd, _):
            n = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
            buf = ctypes.create_unicode_buffer(n + 1)
            ctypes.windll.user32.GetWindowTextW(hwnd, buf, n + 1)
            if partial_title.lower() in buf.value.lower():
                found.append(hwnd)
            return True
        ctypes.windll.user32.EnumWindows(_cb, 0)
        return found[0] if found else None
