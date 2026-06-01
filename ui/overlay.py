"""번역 오버레이 창 — tkinter 기반."""
from __future__ import annotations
import logging, threading
import tkinter as tk
from tkinter import font as tkfont

logger = logging.getLogger(__name__)
_POS = {
    "top-right":    lambda sw, sh, ww, wh: (sw - ww - 20, 20),
    "top-left":     lambda sw, sh, ww, wh: (20, 20),
    "bottom-right": lambda sw, sh, ww, wh: (sw - ww - 20, sh - wh - 60),
    "bottom-left":  lambda sw, sh, ww, wh: (20, sh - wh - 60),
}

class OverlayWindow:
    def __init__(self, config: dict) -> None:
        self._cfg = config
        self._root: tk.Tk | None = None
        self._ready = threading.Event()

    def run(self) -> None:
        self._root = root = tk.Tk()
        root.title("UmaTranslator")
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.attributes("-alpha", self._cfg.get("alpha", 0.85))
        root.configure(bg="#1a1a2e")
        root.bind("<ButtonPress-1>", lambda e: setattr(self, '_dx', e.x) or setattr(self, '_dy', e.y))
        root.bind("<B1-Motion>", lambda e: root.geometry(
            f"+{root.winfo_x()+e.x-self._dx}+{root.winfo_y()+e.y-self._dy}"))

        frame = tk.Frame(root, bg="#1a1a2e", padx=12, pady=10)
        frame.pack(fill=tk.BOTH, expand=True)
        fs = self._cfg.get("font_size", 14)
        wrap = self._cfg.get("max_width", 580)

        self._lbl_orig = tk.Label(frame, text="", bg="#1a1a2e", fg="#888888",
            font=tkfont.Font(family="Malgun Gothic", size=fs-2, slant="italic"),
            wraplength=wrap, justify=tk.LEFT, anchor="w")
        self._lbl_orig.pack(fill=tk.X)

        self._lbl_trans = tk.Label(frame, text="", bg="#1a1a2e", fg="#e0e0ff",
            font=tkfont.Font(family="Malgun Gothic", size=fs, weight="bold"),
            wraplength=wrap, justify=tk.LEFT, anchor="w")
        self._lbl_trans.pack(fill=tk.X, pady=(4, 0))

        self._lbl_badge = tk.Label(frame, text="", bg="#1a1a2e", fg="#4caf50",
            font=tkfont.Font(family="Malgun Gothic", size=fs-3), anchor="e")
        self._lbl_badge.pack(fill=tk.X)

        tk.Button(frame, text="✕", bg="#1a1a2e", fg="#666",
                  relief=tk.FLAT, cursor="hand2", command=self.hide
                  ).place(relx=1.0, rely=0.0, anchor="ne")

        root.withdraw()
        self._ready.set()
        root.mainloop()

    def show(self, original: str, translated: str, cached: bool) -> None:
        self._ready.wait(timeout=5.0)
        if not self._root:
            return
        def _up():
            self._lbl_orig.config(text=f"[원문] {original}")
            self._lbl_trans.config(text=translated)
            self._lbl_badge.config(text="📦 캐시" if cached else "🌐 DeepL")
            self._root.update_idletasks()
            ww, wh = self._root.winfo_reqwidth(), self._root.winfo_reqheight()
            sw, sh = self._root.winfo_screenwidth(), self._root.winfo_screenheight()
            fn = _POS.get(self._cfg.get("position", "top-right"), _POS["top-right"])
            x, y = fn(sw, sh, ww, wh)
            self._root.geometry(f"+{x}+{y}")
            self._root.deiconify()
        self._root.after(0, _up)

    def hide(self) -> None:
        if self._root:
            self._root.after(0, self._root.withdraw)
