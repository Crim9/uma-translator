"""번역 오버레이 창 — PyQt6 기반, 항상 최상단 반투명 창."""
from __future__ import annotations

import logging

from PyQt6.QtCore import Qt, QPoint, pyqtSignal, QObject
from PyQt6.QtGui import QColor, QFont, QKeyEvent
from PyQt6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget

logger = logging.getLogger(__name__)


class _Signals(QObject):
    update_text = pyqtSignal(str)


class OverlayWindow(QWidget):
    def __init__(self, config: dict) -> None:
        app = QApplication.instance() or QApplication([])
        super().__init__()

        self._config = config
        self._drag_pos: QPoint | None = None
        self._signals = _Signals()
        self._signals.update_text.connect(self._set_text)

        self._build_ui()

    def _build_ui(self) -> None:
        alpha = int(self._config.get("alpha", 0.85) * 255)
        font_size = self._config.get("font_size", 14)
        max_width = self._config.get("max_width", 600)

        # 창 플래그: 프레임 없음 + 항상 최상단 + 작업표시줄 제외
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        # 배경 패널
        self._panel = QWidget(self)
        self._panel.setObjectName("panel")
        self._panel.setStyleSheet(
            f"QWidget#panel {{"
            f"  background-color: rgba(0, 0, 0, {alpha});"
            f"  border-radius: 8px;"
            f"}}"
        )

        # 번역 텍스트 레이블
        self._label = QLabel("", self._panel)
        self._label.setWordWrap(True)
        self._label.setMaximumWidth(max_width)
        self._label.setFont(QFont("Malgun Gothic", font_size))
        self._label.setStyleSheet("color: white; padding: 12px;")
        self._label.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)

        layout = QVBoxLayout(self._panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._label)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self._panel)

        self.adjustSize()
        self._move_to_default()
        self.hide()

    def _move_to_default(self) -> None:
        """config.position 값에 따라 초기 위치 설정."""
        screen = QApplication.primaryScreen()
        if not screen:
            return
        sg = screen.availableGeometry()
        pos = self._config.get("position", "top-right")
        margin = 20
        w, h = self.width() or 300, self.height() or 80

        positions = {
            "top-right":    (sg.right() - w - margin, sg.top() + margin),
            "top-left":     (sg.left() + margin, sg.top() + margin),
            "bottom-right": (sg.right() - w - margin, sg.bottom() - h - margin),
            "bottom-left":  (sg.left() + margin, sg.bottom() - h - margin),
        }
        x, y = positions.get(pos, positions["top-right"])
        self.move(x, y)

    # ── 공개 API ──────────────────────────────────────────

    def show_translation(self, text: str) -> None:
        """스레드 안전. 번역 텍스트를 업데이트하고 창을 표시."""
        self._signals.update_text.emit(text)

    def _set_text(self, text: str) -> None:
        self._label.setText(text)
        self._label.adjustSize()
        self._panel.adjustSize()
        self.adjustSize()
        self.show()
        self.raise_()

    # ── 드래그 이동 ───────────────────────────────────────

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event) -> None:
        if self._drag_pos and event.buttons() == Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)

    def mouseReleaseEvent(self, event) -> None:
        self._drag_pos = None

    # ── 단축키 ────────────────────────────────────────────

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.hide()
        else:
            super().keyPressEvent(event)
