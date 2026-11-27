"""Cửa sổ phụ đề nổi, luôn nằm trên cùng (đè lên Zoom / Teams)."""
from __future__ import annotations

import tkinter as tk

FLAG = {"vi": "VI", "ja": "JA", "en": "EN"}
BG, FG_SRC, FG_TR = "#111418", "#9aa4ae", "#ffffff"


class SubtitleWindow(tk.Toplevel):
    MAX_LINES = 3

    def __init__(self, master, on_close=None):
        super().__init__(master)
        self.title("Phụ đề dịch trực tiếp")
        self.configure(bg=BG)
        self.attributes("-topmost", True)
        try:
            self.attributes("-alpha", 0.92)
        except tk.TclError:
            pass
        sw = self.winfo_screenwidth()
        w = min(1100, sw - 80)
        self.geometry(f"{w}x230+{(sw - w) // 2}+{max(0, self.winfo_screenheight() - 330)}")
        self.size = 15
        self._on_close = on_close
        self.protocol("WM_DELETE_WINDOW", self.close)

        bar = tk.Frame(self, bg=BG)
        bar.pack(fill=tk.X, padx=10, pady=(6, 0))
        self.lbl_status = tk.Label(bar, text="Đang chuẩn bị model nhận dạng...", bg=BG, fg="#6b7785",
                                   font=("Segoe UI", 9))
        self.lbl_status.pack(side=tk.LEFT)
        for text, d in (("A+", 2), ("A−", -2)):
            tk.Button(bar, text=text, command=lambda d=d: self.zoom(d), bg="#2a2f36", fg="white", bd=0,
                      padx=8, activebackground="#3a414a").pack(side=tk.RIGHT, padx=2)
        self.body = tk.Text(self, bg=BG, fg=FG_TR, bd=0, highlightthickness=0, wrap="word", padx=14, pady=6,
                            cursor="arrow")
        self.body.pack(fill=tk.BOTH, expand=True)
        self._apply_fonts()
        self.body.configure(state=tk.DISABLED)
        self.lines: list = []

    def _apply_fonts(self) -> None:
        self.body.tag_configure("src", foreground=FG_SRC, font=("Segoe UI", self.size - 3))
        self.body.tag_configure("tr", foreground=FG_TR, font=("Segoe UI Semibold", self.size), spacing3=8)
        self.body.tag_configure("wait", foreground="#5c6670", font=("Segoe UI", self.size - 3, "italic"),
                                spacing3=8)

    def zoom(self, d: int) -> None:
        self.size = max(10, min(40, self.size + d))
        self._apply_fonts()

    def set_status(self, text: str) -> None:
        self.lbl_status["text"] = text[:120]

    def update_line(self, line) -> None:
        if line not in self.lines:
            self.lines.append(line)
        self.lines = self.lines[-self.MAX_LINES:]
        self.body.configure(state=tk.NORMAL)
        self.body.delete("1.0", tk.END)
        for x in self.lines:
            self.body.insert(tk.END, f"[{FLAG.get(x.lang, x.lang.upper())}] {x.text}\n", "src")
            if x.translation:
                self.body.insert(tk.END, f"{x.translation}\n", "tr")
            elif x.pending:
                self.body.insert(tk.END, "đang dịch...\n", "wait")
        self.body.configure(state=tk.DISABLED)
        self.body.see(tk.END)

    def close(self) -> None:
        if self._on_close:
            self._on_close()
        self.destroy()
