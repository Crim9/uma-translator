"""단축키 리스너."""
from __future__ import annotations
import logging
from typing import Callable
import keyboard

logger = logging.getLogger(__name__)

class HotkeyManager:
    def register(self, key: str, callback: Callable[[], None]) -> None:
        keyboard.add_hotkey(key, callback)
        logger.info(f"단축키 등록: {key}")

    def start(self) -> None:
        logger.info("단축키 리스너 시작")

    def stop(self) -> None:
        keyboard.unhook_all()
