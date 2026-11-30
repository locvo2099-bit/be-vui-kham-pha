"""Giao diện chính của BienBan."""
from __future__ import annotations

import os
import queue
import subprocess
import sys
import threading
import traceback
import webbrowser
from datetime import datetime
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import APP_NAME, __version__, claude_bridge, hardware, storage
from .config import Settings
from .minutes import Minutes
from .subtitle import SubtitleWindow
from .summarizer import OllamaClient, summarize_llm, summarize_quick
from .transcriber import fmt_time, segments_to_text, transcribe

WHISPER_MODELS = ["large-v3-turbo", "large-v3", "medium", "small", "base"]
# chỉ liệt kê model có giấy phép Apache 2.0 (dùng được trong công ty)
LLM_MODELS = ["qwen2.5:7b", "qwen2.5:14b", "qwen2.5:1.5b"]
LANGS = {"Tiếng Việt + Nhật (tự nhận)": "vi+ja", "Tiếng Việt": "vi", "Tiếng Nhật": "ja"}
OUT_LANGS = {"Tiếng Việt": "vi", "日本語": "ja", "Song ngữ Việt-Nhật": "vi+ja"}
AUDIO_TYPES = [("File âm thanh/video", "*.wav *.mp3 *.m4a *.aac *.ogg *.flac *.wma *.mp4 *.webm *.mkv"),
               ("Tất cả", "*.*")]


def open_path(path: str) -> None:
    if sys.platform == "win32":
        os.startfile(path)  # type: ignore[attr-defined]
    else:
        subprocess.Popen(["xdg-open" if sys.platform != "darwin" else "open", path])


class App(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"{APP_NAME}  v{__version__}")
        self.geometry("1180x760")
        self.minsize(980, 640)
        self.settings = Settings.load()
        self.events: queue.Queue = queue.Queue()
        self.meeting: storage.Meeting | None = None
        self.recorder = None
        self.busy = False
        self.hw_info = None

        self._style()
        self._build()
        self.refresh_history()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.after(100, self._poll)
        self.run_bg(self._startup_checks)

    # ------------------------------------------------------------------ giao diện
    def _style(self) -> None:
        s = ttk.Style(self)
        if "vista" in s.theme_names():
            s.theme_use("vista")
        base = ("Segoe UI", 10)
        self.option_add("*Font", base)
        s.configure("Title.TLabel", font=("Segoe UI Semibold", 15))
        s.configure("Timer.TLabel", font=("Consolas", 34, "bold"), foreground="#1f4e79")
        s.configure("Hint.TLabel", foreground="#666666")
        s.configure("Big.TButton", font=("Segoe UI Semibold", 11), padding=(14, 8))

    def _build(self) -> None:
        paned = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True)

        # Lịch sử cuộc họp
        side = ttk.Frame(paned, padding=8)
        ttk.Label(side, text="Các cuộc họp", style="Title.TLabel").pack(anchor="w")
        ttk.Button(side, text="+ Cuộc họp mới", command=self.new_meeting).pack(fill=tk.X, pady=(6, 6))
        self.history = tk.Listbox(side, activestyle="none", borderwidth=0, highlightthickness=1)
        self.history.pack(fill=tk.BOTH, expand=True)
        self.history.bind("<<ListboxSelect>>", self.on_history_select)
        ttk.Button(side, text="Mở thư mục lưu", command=lambda: self._open_dir(self.settings.meetings_dir)
                   ).pack(fill=tk.X, pady=(6, 0))
        paned.add(side, weight=1)

        main = ttk.Frame(paned, padding=(4, 8, 8, 4))
        paned.add(main, weight=4)
        bar = ttk.Frame(main)
        bar.pack(side=tk.BOTTOM, fill=tk.X, pady=(6, 0))
        self.progress = ttk.Progressbar(bar, mode="determinate", maximum=1.0, length=260)
        self.progress.pack(side=tk.RIGHT)
        self.status = ttk.Label(bar, text="Sẵn sàng", style="Hint.TLabel")
        self.status.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.nb = ttk.Notebook(main)
        self.nb.pack(fill=tk.BOTH, expand=True)
        self.tab_rec = ttk.Frame(self.nb, padding=14)
        self.tab_tr = ttk.Frame(self.nb, padding=10)
        self.tab_min = ttk.Frame(self.nb, padding=10)
        self.tab_set = ttk.Frame(self.nb, padding=14)
        self.nb.add(self.tab_rec, text="  1. Ghi âm  ")
        self.nb.add(self.tab_tr, text="  2. Bản ghi lời nói  ")
        self.nb.add(self.tab_min, text="  3. Ký lục cuộc họp  ")
        self.nb.add(self.tab_set, text="  Kiểm tra máy & Cài đặt  ")
        self._build_record()
        self._build_transcript()
        self._build_minutes()
        self._build_settings()


    def _build_record(self) -> None:
        f = self.tab_rec
        ttk.Label(f, text="Tên cuộc họp").grid(row=0, column=0, sticky="w")
        self.var_title = tk.StringVar()
        ttk.Entry(f, textvariable=self.var_title, width=60).grid(row=0, column=1, columnspan=3, sticky="we", pady=4)

        ttk.Label(f, text="Micro").grid(row=1, column=0, sticky="w")
        self.var_mic = tk.StringVar()
        self.cb_mic = ttk.Combobox(f, textvariable=self.var_mic, state="readonly", width=58)
        self.cb_mic.grid(row=1, column=1, columnspan=2, sticky="we", pady=4)
        ttk.Button(f, text="Làm mới", command=self.load_devices).grid(row=1, column=3, sticky="w", padx=6)

        self.var_sys = tk.BooleanVar(value=self.settings.record_system_audio)
        ttk.Checkbutton(f, text="Ghi cả âm thanh hệ thống (tiếng người khác trong Zoom / Teams / Meet)",
                        variable=self.var_sys).grid(row=2, column=1, columnspan=3, sticky="w", pady=4)

        ttk.Label(f, text="Ngôn ngữ nói").grid(row=3, column=0, sticky="w")
        self.var_lang = tk.StringVar(value=self._key(LANGS, self.settings.language))
        ttk.Combobox(f, textvariable=self.var_lang, values=list(LANGS), state="readonly", width=30
                     ).grid(row=3, column=1, sticky="w", pady=4)

        live = ttk.Frame(f)
        live.grid(row=4, column=1, columnspan=3, sticky="w", pady=4)
        self.var_live = tk.BooleanVar(value=self.settings.live_translate)
        ttk.Checkbutton(live, text="Bật phụ đề dịch trực tiếp Việt - Nhật", variable=self.var_live
                        ).pack(side=tk.LEFT)
        self.var_tts = tk.BooleanVar(value=self.settings.tts)
        ttk.Checkbutton(live, text="Đọc to bản dịch (nên đeo tai nghe)", variable=self.var_tts
                        ).pack(side=tk.LEFT, padx=18)

        self.lbl_timer = ttk.Label(f, text="00:00:00", style="Timer.TLabel")
        self.lbl_timer.grid(row=4 + 10, column=0, columnspan=4, pady=(24, 6))
        lv = ttk.Frame(f)
        lv.grid(row=15, column=0, columnspan=4)
        ttk.Label(lv, text="Micro").grid(row=0, column=0, padx=4)
        self.lvl_mic = ttk.Progressbar(lv, maximum=1.0, length=260)
        self.lvl_mic.grid(row=0, column=1)
        ttk.Label(lv, text="Hệ thống").grid(row=1, column=0, padx=4)
        self.lvl_sys = ttk.Progressbar(lv, maximum=1.0, length=260)
        self.lvl_sys.grid(row=1, column=1, pady=4)

        btns = ttk.Frame(f)
        btns.grid(row=16, column=0, columnspan=4, pady=18)
        self.btn_rec = ttk.Button(btns, text="●  Bắt đầu ghi âm", style="Big.TButton", command=self.start_record)
        self.btn_pause = ttk.Button(btns, text="❚❚  Tạm dừng", style="Big.TButton", command=self.toggle_pause,
                                    state=tk.DISABLED)
        self.btn_stop = ttk.Button(btns, text="■  Kết thúc & lập ký lục", style="Big.TButton",
                                   command=self.stop_record, state=tk.DISABLED)
        self.btn_import = ttk.Button(btns, text="📂  Nhập file ghi âm có sẵn", style="Big.TButton",
                                     command=self.import_file)
        for b in (self.btn_rec, self.btn_pause, self.btn_stop, self.btn_import):
            b.pack(side=tk.LEFT, padx=6)

        ttk.Label(f, style="Hint.TLabel", justify=tk.LEFT, text=(
            "Mẹo: đặt laptop giữa bàn họp, mở âm lượng loa vừa phải khi họp online.\n"
            "Mọi xử lý (chuyển giọng nói, tóm tắt) đều chạy trên máy này, không gửi dữ liệu ra ngoài."
        )).grid(row=17, column=0, columnspan=4, sticky="w", pady=(10, 0))
        lf = ttk.LabelFrame(f, text="Phụ đề trực tiếp", padding=6)
        lf.grid(row=18, column=0, columnspan=4, sticky="nsew", pady=(10, 0))
        self.lbl_live = ttk.Label(lf, text="Tick 'Bật phụ đề dịch trực tiếp' rồi bấm Bắt đầu ghi âm.",
                                  style="Hint.TLabel")
        self.lbl_live.pack(anchor="w")
        self.txt_live = tk.Text(lf, height=8, wrap="word", font=("Segoe UI", 11), relief=tk.FLAT,
                                background="#f6f8fa", state=tk.DISABLED)
        self.txt_live.tag_configure("src", foreground="#57606a")
        self.txt_live.tag_configure("tr", font=("Segoe UI Semibold", 12), spacing3=6)
        self.txt_live.pack(fill=tk.BOTH, expand=True)
        f.rowconfigure(18, weight=1)
        f.columnconfigure(2, weight=1)
        self.load_devices()

    def _build_transcript(self) -> None:
        f = self.tab_tr
        top = ttk.Frame(f)
        top.pack(fill=tk.X)
        ttk.Label(top, text="Bản ghi lời nói (có thể sửa trực tiếp)", style="Title.TLabel").pack(side=tk.LEFT)
        ttk.Button(top, text="Xuất TXT", command=self.export_txt).pack(side=tk.RIGHT)
        ttk.Button(top, text="Chuyển lại giọng nói", command=self.retranscribe).pack(side=tk.RIGHT, padx=6)
        ttk.Button(top, text="Nghe file ghi âm", command=self.play_audio).pack(side=tk.RIGHT)
        self.txt_tr = self._textbox(f)

    def _build_minutes(self) -> None:
        f = self.tab_min
        info = ttk.LabelFrame(f, text="Thông tin cuộc họp", padding=8)
        info.pack(fill=tk.X)
        self.min_vars: dict[str, tk.StringVar] = {}
        fields = [("title", "Tiêu đề", 0, 0, 3), ("date", "Ngày", 1, 0, 1), ("time", "Thời gian", 1, 2, 1),
                  ("location", "Địa điểm", 2, 0, 1), ("chair", "Chủ trì", 2, 2, 1),
                  ("secretary", "Thư ký", 3, 0, 1), ("participants", "Thành phần", 3, 2, 1)]
        for key, label, r, c, span in fields:
            ttk.Label(info, text=label).grid(row=r, column=c, sticky="w", padx=(0, 6), pady=2)
            v = tk.StringVar()
            ttk.Entry(info, textvariable=v).grid(row=r, column=c + 1, columnspan=span, sticky="we", pady=2,
                                                 padx=(0, 12))
            self.min_vars[key] = v
        info.columnconfigure(1, weight=1)
        info.columnconfigure(3, weight=1)

        bar = ttk.Frame(f)
        bar.pack(fill=tk.X, pady=(8, 0))
        ttk.Button(bar, text="Tóm tắt lại", command=self.resummarize).pack(side=tk.LEFT)
        ttk.Label(bar, text="Ngôn ngữ ký lục").pack(side=tk.LEFT, padx=(14, 4))
        self.var_out_lang = tk.StringVar(value=self._key(OUT_LANGS, self.settings.output_language))
        ttk.Combobox(bar, textvariable=self.var_out_lang, values=list(OUT_LANGS), state="readonly", width=18
                     ).pack(side=tk.LEFT)
        self.var_with_tr = tk.BooleanVar(value=True)
        ttk.Checkbutton(bar, text="Kèm bản ghi lời nói", variable=self.var_with_tr).pack(side=tk.LEFT, padx=14)
        ttk.Button(bar, text="💾  Xuất file Word (.docx)", style="Big.TButton", command=self.export_word
                   ).pack(side=tk.RIGHT)
        cl = ttk.LabelFrame(f, text="Dùng Claude (miễn phí qua gói claude.ai của bạn)", padding=6)
        cl.pack(fill=tk.X, pady=(8, 0))
        ttk.Button(cl, text="📋  1. Gửi sang Claude", command=self.send_to_claude).pack(side=tk.LEFT)
        ttk.Button(cl, text="📥  2. Dán kết quả từ Claude", command=self.paste_from_claude).pack(side=tk.LEFT, padx=8)
        ttk.Label(cl, style="Hint.TLabel", text="Trên claude.ai: Ctrl+V → Enter → bấm Copy dưới câu trả lời → bấm nút 2.").pack(side=tk.LEFT, padx=6)
        ttk.Label(f, text="Nội dung ký lục: sửa trực tiếp bên dưới, giữ nguyên các dòng tiêu đề bắt đầu bằng #",
                  style="Hint.TLabel").pack(anchor="w", pady=(6, 0))
        self.txt_min = self._textbox(f)

    def _build_settings(self) -> None:
        f = self.tab_set
        hw = ttk.LabelFrame(f, text="Cấu hình máy", padding=8)
        hw.grid(row=0, column=0, columnspan=2, sticky="nsew")
        self.txt_hw = tk.Text(hw, height=11, wrap="word", font=("Consolas", 10), relief=tk.FLAT,
                              background="#f6f8fa")
        self.txt_hw.pack(fill=tk.BOTH, expand=True)
        self.txt_hw.insert("1.0", "Đang kiểm tra cấu hình máy...")
        b = ttk.Frame(hw)
        b.pack(fill=tk.X, pady=(6, 0))
        ttk.Button(b, text="Kiểm tra lại", command=lambda: self.run_bg(self._startup_checks)).pack(side=tk.LEFT)
        ttk.Button(b, text="Dùng cấu hình đề xuất", command=self.apply_recommendation).pack(side=tk.LEFT, padx=6)

        st = ttk.LabelFrame(f, text="Cài đặt", padding=8)
        st.grid(row=1, column=0, sticky="nsew", pady=(10, 0))
        self.var_wm = tk.StringVar(value=self.settings.whisper_model)
        self.var_dev = tk.StringVar(value=self.settings.whisper_device)
        self.var_llm = tk.StringVar(value=self.settings.llm_model)
        self.var_use_llm = tk.BooleanVar(value=self.settings.use_llm)
        self.var_hot = tk.StringVar(value=self.settings.hotwords)
        self.var_lwm = tk.StringVar(value=self.settings.live_whisper_model)
        self.var_tm = tk.StringVar(value=self.settings.translate_model)
        self.var_dir = tk.StringVar(value=self.settings.meetings_dir)
        rows = [
            ("Model nhận dạng giọng nói", ttk.Combobox(st, textvariable=self.var_wm, values=WHISPER_MODELS, width=24)),
            ("Chạy trên", ttk.Combobox(st, textvariable=self.var_dev, values=["cpu", "cuda"], state="readonly",
                                       width=24)),
            ("Model AI tóm tắt (Ollama)", ttk.Combobox(st, textvariable=self.var_llm, values=LLM_MODELS, width=24)),
            ("Phụ đề: model nhận dạng", ttk.Combobox(st, textvariable=self.var_lwm, values=WHISPER_MODELS,
                                                     width=24)),
            ("Phụ đề: model dịch (Ollama)", ttk.Combobox(st, textvariable=self.var_tm, values=LLM_MODELS,
                                                         width=24)),
            ("Từ khoá / tên riêng", ttk.Entry(st, textvariable=self.var_hot, width=50)),
            ("Thư mục lưu cuộc họp", ttk.Entry(st, textvariable=self.var_dir, width=50)),
        ]
        for i, (label, w) in enumerate(rows):
            ttk.Label(st, text=label).grid(row=i, column=0, sticky="w", pady=3, padx=(0, 8))
            w.grid(row=i, column=1, sticky="we", pady=3)
        ttk.Button(st, text="Chọn...", command=self.choose_dir).grid(row=6, column=2, padx=4)
        ttk.Checkbutton(st, text="Dùng AI trên máy để tóm tắt (bỏ chọn = chế độ nhanh, không cần Ollama)",
                        variable=self.var_use_llm).grid(row=7, column=0, columnspan=3, sticky="w", pady=3)
        ttk.Label(st, style="Hint.TLabel", text="Từ khoá: tên người, tên dự án... cách nhau bằng dấu phẩy, "
                  "giúp nhận dạng và dịch đúng hơn.").grid(row=8, column=0, columnspan=3, sticky="w")
        sb = ttk.Frame(st)
        sb.grid(row=9, column=1, sticky="w", pady=8)
        ttk.Button(sb, text="Lưu cài đặt", command=self.save_settings).pack(side=tk.LEFT)
        ttk.Button(sb, text="🔤 Thử dịch", command=self.try_translate).pack(side=tk.LEFT, padx=8)
        st.columnconfigure(1, weight=1)

        ol = ttk.LabelFrame(f, text="AI tóm tắt offline (Ollama)", padding=8)
        ol.grid(row=1, column=1, sticky="nsew", pady=(10, 0), padx=(10, 0))
        self.lbl_ollama = ttk.Label(ol, text="Đang kiểm tra...", wraplength=270, justify=tk.LEFT)
        self.lbl_ollama.pack(anchor="w")
        ttk.Button(ol, text="1. Tải & cài Ollama (ollama.com)",
                   command=lambda: webbrowser.open("https://ollama.com/download/windows")).pack(fill=tk.X, pady=(8, 2))
        ttk.Button(ol, text="2. Tải model AI đã chọn (tóm tắt + dịch)", command=self.pull_llm).pack(fill=tk.X, pady=2)
        ttk.Button(ol, text="3. Tải model nhận dạng giọng nói", command=self.download_whisper
                   ).pack(fill=tk.X, pady=2)
        ttk.Button(ol, text="4. Tải model phụ đề trực tiếp", command=lambda: self.download_whisper(live=True)
                   ).pack(fill=tk.X, pady=2)
        ttk.Label(ol, style="Hint.TLabel", wraplength=270, justify=tk.LEFT, text=(
            "Chỉ cần mạng ở lần cài đặt đầu tiên. Sau đó app chạy hoàn toàn offline.")).pack(anchor="w", pady=(6, 0))
        f.columnconfigure(0, weight=3)
        f.columnconfigure(1, weight=2)
        f.rowconfigure(0, weight=1)

    def _textbox(self, parent) -> tk.Text:
        frame = ttk.Frame(parent)
        frame.pack(fill=tk.BOTH, expand=True, pady=(6, 0))
        t = tk.Text(frame, wrap="word", undo=True, font=("Segoe UI", 11), padx=10, pady=8, relief=tk.FLAT,
                    borderwidth=1, highlightthickness=1, highlightcolor="#a0b8d8", highlightbackground="#d0d7de")
        sb = ttk.Scrollbar(frame, command=t.yview)
        t.configure(yscrollcommand=sb.set)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        t.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        return t

    @staticmethod
    def _key(mapping: dict, value: str) -> str:
        return next((k for k, v in mapping.items() if v == value), next(iter(mapping)))

    # ------------------------------------------------------------------ tiện ích luồng
    def run_bg(self, fn, *args) -> None:
        def worker():
            try:
                fn(*args)
            except Exception as e:  # noqa: BLE001
                traceback.print_exc()
                self.events.put(("error", str(e)))
        threading.Thread(target=worker, daemon=True).start()

    def ui(self, fn, *args) -> None:
        self.events.put(("call", (fn, args)))

    def report(self, frac: float | None, msg: str) -> None:
        self.events.put(("progress", (frac, msg)))

    def _poll(self) -> None:
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "call":
                    payload[0](*payload[1])
                elif kind == "progress":
                    frac, msg = payload
                    if frac is not None:
                        self.progress["value"] = frac
                    self.status["text"] = msg[:160]
                elif kind == "error":
                    self.set_busy(False)
                    self.status["text"] = "Có lỗi xảy ra"
                    messagebox.showerror(APP_NAME, payload)
        except queue.Empty:
            pass
        if self.recorder and self.recorder.streams:
            self.lbl_timer["text"] = fmt_time(self.recorder.elapsed())
            lv = self.recorder.levels()
            self.lvl_mic["value"] = min(1.0, (lv.get("Micro", 0) * 10) ** 0.5)
            self.lvl_sys["value"] = min(1.0, (lv.get("Hệ thống", 0) * 10) ** 0.5)
        self.after(100, self._poll)

    def set_busy(self, busy: bool) -> None:
        self.busy = busy
        state = tk.DISABLED if busy else tk.NORMAL
        for b in (self.btn_rec, self.btn_import):
            b["state"] = state
        if not busy:
            self.progress["value"] = 0

    # ------------------------------------------------------------------ kiểm tra máy
    def _startup_checks(self) -> None:
        info = hardware.detect()
        rec = hardware.recommend(info)
        self.hw_info = (info, rec)
        self.ui(self._show_hw, hardware.report(info, rec))
        s = self.settings
        if not all((s.whisper_model, s.llm_model, s.whisper_device, s.live_whisper_model, s.translate_model)):
            self.ui(self.apply_recommendation, False)
        self.check_ollama()

    def _show_hw(self, text: str) -> None:
        self.txt_hw.delete("1.0", tk.END)
        self.txt_hw.insert("1.0", text)

    def apply_recommendation(self, notify: bool = True) -> None:
        if not self.hw_info:
            return
        _, rec = self.hw_info
        self.var_wm.set(rec.whisper_model)
        self.var_dev.set(rec.whisper_device)
        self.var_llm.set(rec.llm_model)
        self.var_lwm.set(rec.live_whisper_model)
        self.var_tm.set(rec.llm_model)
        self.settings.whisper_compute = rec.whisper_compute
        self.save_settings(quiet=not notify)

    def check_ollama(self) -> None:
        client = OllamaClient(self.settings.ollama_url)
        if not client.available():
            msg = ("✗ Chưa thấy Ollama đang chạy.\nCài Ollama (bước 1) để có ký lục chất lượng cao. "
                   "Nếu không, app vẫn tóm tắt được bằng chế độ nhanh.")
        else:
            models = client.models()
            want = self.settings.llm_model
            ok = client.has_model(want)
            msg = (f"✓ Ollama đang chạy. Model đã có: {', '.join(models) or '(chưa có)'}\n"
                   + (f"✓ Sẵn sàng dùng {want}." if ok else f"✗ Chưa có model {want}: bấm bước 2 để tải."))
        self.ui(lambda: self.lbl_ollama.configure(text=msg))

    def pull_llm(self) -> None:
        self.save_settings(quiet=True)
        models = list(dict.fromkeys([self.settings.llm_model, self.settings.translate_model]))
        client = OllamaClient(self.settings.ollama_url)
        if not client.available():
            messagebox.showwarning(APP_NAME, "Ollama chưa chạy. Hãy cài Ollama (bước 1) rồi mở lại app.")
            return
        self.set_busy(True)

        def job():
            for model in models:
                if not client.has_model(model):
                    client.pull(model, self.report)
            self.report(1.0, f"Đã tải xong: {', '.join(models)}")
            self.ui(self.set_busy, False)
            self.check_ollama()
        self.run_bg(job)

    def download_whisper(self, live: bool = False) -> None:
        self.save_settings(quiet=True)
        s = self.settings
        name = s.live_whisper_model if live else s.whisper_model
        self.set_busy(True)

        def job():
            from .transcriber import load_model
            self.report(None, f"Đang tải model {name}... (có thể mất vài phút)")
            load_model(name, s.whisper_device, s.whisper_compute, self.report)
            self.report(1.0, f"Model nhận dạng giọng nói {name} đã sẵn sàng (offline).")
            self.ui(self.set_busy, False)
        self.run_bg(job)

    def choose_dir(self) -> None:
        d = filedialog.askdirectory(initialdir=self.var_dir.get())
        if d:
            self.var_dir.set(d)

    def save_settings(self, quiet: bool = False) -> None:
        s = self.settings
        if self.var_wm.get() != s.whisper_model or self.var_dev.get() != s.whisper_device:
            s.whisper_compute = "float16" if self.var_dev.get() == "cuda" else "int8"
        s.whisper_model = self.var_wm.get().strip()
        s.whisper_device = self.var_dev.get() or "cpu"
        s.llm_model = self.var_llm.get().strip()
        s.use_llm = self.var_use_llm.get()
        s.hotwords = self.var_hot.get().strip()
        s.meetings_dir = self.var_dir.get().strip() or s.meetings_dir
        s.language = LANGS.get(self.var_lang.get(), "vi+ja")
        s.output_language = OUT_LANGS.get(self.var_out_lang.get(), "vi")
        s.record_system_audio = self.var_sys.get()
        s.live_translate = self.var_live.get()
        s.tts = self.var_tts.get()
        s.live_whisper_model = self.var_lwm.get().strip()
        s.translate_model = self.var_tm.get().strip()
        s.save()
        self.refresh_history()
        if not quiet:
            self.status["text"] = "Đã lưu cài đặt"
            self.run_bg(self.check_ollama)

    # ------------------------------------------------------------------ ghi âm
    def _get_recorder(self):
        if self.recorder is None:
            from .recorder import Recorder
            self.recorder = Recorder()
        return self.recorder

    def load_devices(self) -> None:
        try:
            rec = self._get_recorder()
            self.mics = rec.microphones()
        except Exception as e:  # noqa: BLE001
            self.mics = []
            self.status["text"] = f"Không đọc được thiết bị ghi âm: {e}"
        self.cb_mic["values"] = [m.name for m in self.mics] + ["(Không dùng micro)"]
        if self.mics:
            self.cb_mic.current(0)
        else:
            self.var_mic.set("(Không dùng micro)")

    def start_record(self) -> None:
        if self.busy:
            return
        mic = next((m for m in self.mics if m.name == self.var_mic.get()), None)
        try:
            rec = self._get_recorder()
            self.save_settings(quiet=True)
            self.meeting = storage.new_meeting(self.settings.meetings_dir, self.var_title.get())
            tap = self._start_live() if self.var_live.get() else None
            rec.start(mic, self.var_sys.get(), tap, raw_dir=self.meeting.folder)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror(APP_NAME, f"Không bắt đầu ghi âm được:\n{e}")
            return
        if self.var_sys.get() and not any(s.dev.loopback for s in rec.streams):
            self.status["text"] = "Lưu ý: không ghi được âm thanh hệ thống, chỉ ghi micro."
        else:
            self.status["text"] = "Đang ghi âm..."
        self.btn_rec["state"] = self.btn_import["state"] = tk.DISABLED
        self.btn_pause["state"] = self.btn_stop["state"] = tk.NORMAL
        self.btn_pause["text"] = "❚❚  Tạm dừng"
        self.refresh_history()

    def toggle_pause(self) -> None:
        rec = self.recorder
        paused = self.btn_pause["text"].startswith("❚❚")
        rec.pause(paused)
        self.btn_pause["text"] = "▶  Tiếp tục" if paused else "❚❚  Tạm dừng"
        self.status["text"] = "Đã tạm dừng" if paused else "Đang ghi âm..."

    def stop_record(self) -> None:
        if self.btn_pause["text"].startswith("▶"):
            self.recorder.pause(False)
        self.btn_pause["state"] = self.btn_stop["state"] = tk.DISABLED
        self.lvl_mic["value"] = self.lvl_sys["value"] = 0
        m = self.meeting
        m.audio = "ghi_am.wav"
        self.set_busy(True)

        self._stop_live(m)

        def job():
            self.report(None, "Đang ghép và lưu file ghi âm... (họp dài có thể mất 1-2 phút)")
            m.duration = self.recorder.stop(m.audio_path)
            m.save()
            if m.duration < 1:
                raise RuntimeError("File ghi âm trống. Hãy kiểm tra micro / âm thanh hệ thống.")
            self._process(m)
        self.run_bg(job)

    # ------------------------------------------------------------------ phụ đề dịch trực tiếp
    def _start_live(self):
        from .live import LiveSession
        from .translator import OllamaTranslator

        s = self.settings
        self.subtitle_win = SubtitleWindow(self, on_close=lambda: setattr(self, "subtitle_win", None))
        self.subtitle_win.lift()
        self.lbl_live["text"] = "Đang khởi động phụ đề..."
        translator = OllamaTranslator(s.translate_model, s.ollama_url, s.hotwords)
        speaker = None
        if s.tts:
            from .tts import Speaker
            speaker = Speaker()

        def on_line(line):
            if speaker and line.translation:
                from .translator import target_for
                speaker.say(line.translation, target_for(line.lang))
            self.ui(lambda: (self.subtitle_win and self.subtitle_win.update_line(line), self._show_live_lines()))

        def on_status(msg):
            self.report(None, "Phụ đề: " + msg)
            self.ui(lambda: (self.subtitle_win and self.subtitle_win.set_status(msg),
                             self.lbl_live.configure(text=msg)))

        import os as _os
        from .config import CONFIG_PATH
        session = LiveSession(self.recorder, None, translator, s.language, on_line, on_status,
                              log_path=_os.path.join(_os.path.dirname(CONFIG_PATH), "phu_de.log"))
        self.live_session = session

        def load():
            try:
                from .transcriber import load_model
                key = (s.live_whisper_model, s.whisper_device)
                if getattr(self, "_live_model_key", None) != key:
                    on_status(f"Đang nạp model nhận dạng '{s.live_whisper_model}'... (lần đầu sẽ tự tải "
                              "khoảng 0.5 GB, cần mạng, có thể mất vài phút)")
                    self._live_model = load_model(s.live_whisper_model, s.whisper_device, s.whisper_compute,
                                                  lambda f, m: on_status(m))
                    self._live_model_key = key
                session.model = self._live_model
                if not OllamaClient(s.ollama_url).has_model(s.translate_model):
                    session.translator = None
                    on_status(f"Đang nghe - CHƯA DỊCH được: chưa có Ollama hoặc model {s.translate_model} "
                              "(chạy lại CaiDat_O_D.bat)")
                else:
                    on_status("Đang nghe... (phụ đề hiện 1-5 giây sau khi người nói dừng câu)")
                session.start()
            except Exception as e:  # noqa: BLE001
                on_status(f"Lỗi nạp model phụ đề: {e}")
        self.run_bg(load)
        return session.push

    def _show_live_lines(self) -> None:
        session = getattr(self, "live_session", None)
        if session is None:
            return
        t = self.txt_live
        t.configure(state=tk.NORMAL)
        t.delete("1.0", tk.END)
        for x in session.lines[-30:]:
            t.insert(tk.END, f"[{fmt_time(x.t)}] [{x.lang.upper()}] {x.text}\n", "src")
            if x.translation:
                t.insert(tk.END, f"    → {x.translation}\n", "tr")
            elif x.pending:
                t.insert(tk.END, "    → đang dịch...\n", "src")
        t.configure(state=tk.DISABLED)
        t.see(tk.END)

    def _stop_live(self, m: storage.Meeting) -> None:
        session = getattr(self, "live_session", None)
        if session is None:
            return
        from .live import lines_to_dicts
        session.stop()
        m.live = lines_to_dicts(session.lines)
        self.live_session = None

    def try_translate(self) -> None:
        self.save_settings(quiet=True)
        s = self.settings
        win = tk.Toplevel(self)
        win.title("Thử dịch Việt - Nhật")
        win.geometry("640x380")
        ttk.Label(win, text="Nhập câu tiếng Việt hoặc tiếng Nhật (giống văn nói trong họp):", padding=8).pack(anchor="w")
        src = tk.Text(win, height=5, wrap="word", font=("Segoe UI", 11))
        src.pack(fill=tk.X, padx=8)
        src.insert("1.0", "Tuần sau anh Tanaka gửi giúp em bản báo giá mới nhé.")
        out = tk.Text(win, height=6, wrap="word", font=("Segoe UI", 11), background="#f6f8fa")
        status = ttk.Label(win, text=f"Model: {s.translate_model}", style="Hint.TLabel", padding=(8, 4))

        def run():
            text = src.get("1.0", tk.END).strip()
            if not text:
                return
            lang = "ja" if any("\u3040" <= ch <= "\u30ff" or "\u4e00" <= ch <= "\u9fff" for ch in text) else "vi"
            status["text"] = "Đang dịch..."

            def job():
                from .translator import OllamaTranslator
                import time as _t
                t0 = _t.time()
                try:
                    res = OllamaTranslator(s.translate_model, s.ollama_url, s.hotwords).translate(text, lang)
                    msg = f"Model: {s.translate_model} - {_t.time() - t0:.1f} giây"
                except Exception as e:  # noqa: BLE001
                    res, msg = "", f"Lỗi: {e}. Hãy kiểm tra Ollama và model đã tải (bước 1, 2)."
                self.ui(lambda: (out.delete("1.0", tk.END), out.insert("1.0", res), status.configure(text=msg)))
            self.run_bg(job)

        ttk.Button(win, text="Dịch", command=run).pack(anchor="w", padx=8, pady=6)
        out.pack(fill=tk.BOTH, expand=True, padx=8)
        status.pack(anchor="w")

    # ------------------------------------------------------------------ Claude qua claude.ai
    def send_to_claude(self) -> None:
        m = self.meeting
        if not m:
            messagebox.showinfo(APP_NAME, "Hãy ghi âm hoặc chọn một cuộc họp trước.")
            return
        self._collect(m)
        if not m.segments:
            messagebox.showinfo(APP_NAME, "Cuộc họp chưa có bản ghi lời nói.")
            return
        lang = OUT_LANGS.get(self.var_out_lang.get(), "vi")
        prompt = claude_bridge.build_prompt(m.segments, lang, self.min_vars["title"].get() or m.title, m.live)
        self.clipboard_clear()
        self.clipboard_append(prompt)
        self.update()
        webbrowser.open(claude_bridge.CLAUDE_URL)
        self.status["text"] = "Đã copy. Trong claude.ai bấm Ctrl+V rồi Enter, sau đó bấm 'Dán kết quả từ Claude'."

    def paste_from_claude(self) -> None:
        m = self.meeting
        if not m:
            return
        win = tk.Toplevel(self)
        win.title("Dán kết quả từ Claude")
        win.geometry("720x480")
        ttk.Label(win, padding=8, text="Dán (Ctrl+V) toàn bộ câu trả lời của Claude vào ô dưới, rồi bấm Áp dụng:"
                  ).pack(anchor="w")
        box = tk.Text(win, wrap="word", font=("Consolas", 10))
        box.pack(fill=tk.BOTH, expand=True, padx=8)
        try:
            clip = self.clipboard_get()
            if '"summary"' in clip:
                box.insert("1.0", clip)
        except tk.TclError:
            pass

        def apply():
            try:
                new = claude_bridge.parse_reply(box.get("1.0", tk.END))
            except ValueError as e:
                messagebox.showerror(APP_NAME, str(e), parent=win)
                return
            self._collect(m)
            old = m.minutes
            for k in ("date", "time", "location", "chair", "secretary", "participants"):
                setattr(new, k, getattr(old, k, "") if old else "")
            new.title = new.title or (old.title if old else m.title)
            m.minutes = new
            m.save()
            self.show_meeting(m)
            self.nb.select(self.tab_min)
            self.status["text"] = "Đã áp dụng ký lục do Claude lập. Kiểm tra lại rồi bấm Xuất file Word."
            win.destroy()

        ttk.Button(win, text="Áp dụng", style="Big.TButton", command=apply).pack(pady=8)

    def import_file(self) -> None:
        if self.busy:
            return
        path = filedialog.askopenfilename(title="Chọn file ghi âm cuộc họp", filetypes=AUDIO_TYPES)
        if not path:
            return
        self.save_settings(quiet=True)
        title = self.var_title.get().strip() or os.path.splitext(os.path.basename(path))[0]
        m = storage.new_meeting(self.settings.meetings_dir, title)
        self.meeting = m
        self.set_busy(True)

        def job():
            self.report(None, "Đang sao chép file ghi âm...")
            storage.import_audio(m, path)
            self._process(m)
        self.run_bg(job)

    # ------------------------------------------------------------------ xử lý
    def _process(self, m: storage.Meeting, summarize_only: bool = False) -> None:
        s = self.settings
        if not summarize_only:
            self.ui(self.show_meeting, m)
            self.ui(self.nb.select, self.tab_tr)
            self.ui(lambda: self.txt_tr.delete("1.0", tk.END))

            def prog(frac, msg):
                self.report(frac, msg)
                if msg.startswith("["):
                    self.ui(lambda: (self.txt_tr.insert(tk.END, msg + "\n"), self.txt_tr.see(tk.END)))

            m.segments = transcribe(m.audio_path, s.whisper_model, s.whisper_device or "cpu",
                                    s.whisper_compute or "int8", s.language, s.hotwords, prog)
            if not m.duration and m.segments:
                m.duration = m.segments[-1].end
            m.save()
            if not m.segments:
                raise RuntimeError("Không nhận dạng được lời nói nào trong file ghi âm.")
        m.minutes = self._summarize(m)
        m.save()
        self.ui(self.show_meeting, m)
        self.ui(self.nb.select, self.tab_min)
        self.ui(self.set_busy, False)
        self.report(0, f"Xong! Ký lục đã lập ({'AI ' + m.minutes.method[3:] if m.minutes.method.startswith('ai:') else 'chế độ nhanh'}). "
                       "Kiểm tra lại rồi bấm Xuất file Word.")

    def _summarize(self, m: storage.Meeting) -> Minutes:
        s = self.settings
        old = m.minutes
        result = None
        if s.use_llm:
            client = OllamaClient(s.ollama_url)
            if client.available() and client.has_model(s.llm_model):
                try:
                    result = summarize_llm(m.segments, client, s.llm_model, s.output_language, self.report)
                except Exception as e:  # noqa: BLE001
                    self.report(None, f"AI lỗi ({e}), chuyển sang chế độ nhanh...")
            else:
                self.report(None, "Không có Ollama/model AI, dùng chế độ tóm tắt nhanh...")
        if result is None:
            result = summarize_quick(m.segments)
            result.title = m.title
        # giữ thông tin người dùng đã nhập
        created = datetime.fromisoformat(m.created) if m.created else datetime.now()
        result.date = (old.date if old else "") or f"{created:%d/%m/%Y}"
        result.time = (old.time if old else "") or (
            f"{created:%H:%M} ({max(1, round(m.duration / 60))} phút)" if m.duration else f"{created:%H:%M}")
        for k in ("location", "chair", "secretary", "participants"):
            setattr(result, k, getattr(old, k, "") if old else "")
        if old and old.title and old.title != m.title:
            result.title = old.title
        result.title = result.title or m.title
        return result

    def recover_recording(self, m: storage.Meeting) -> None:
        self.set_busy(True)

        def job():
            from .rawaudio import recover
            self.report(None, "Đang khôi phục file ghi âm...")
            m.audio = "ghi_am.wav"
            m.duration = recover(m.folder, m.audio_path)
            m.save()
            self._process(m)
        self.run_bg(job)

    def retranscribe(self) -> None:
        m = self.meeting
        if not m or not m.audio_path or not os.path.exists(m.audio_path) or self.busy:
            messagebox.showinfo(APP_NAME, "Cuộc họp này chưa có file ghi âm.")
            return
        self.save_settings(quiet=True)
        self.set_busy(True)
        self.run_bg(self._process, m)

    def resummarize(self) -> None:
        m = self.meeting
        if not m or self.busy:
            return
        self.save_settings(quiet=True)
        self._collect(m)
        if not m.segments:
            messagebox.showinfo(APP_NAME, "Chưa có bản ghi lời nói để tóm tắt.")
            return
        self.set_busy(True)
        self.run_bg(self._process, m, True)

    # ------------------------------------------------------------------ hiển thị / lưu
    def refresh_history(self) -> None:
        self.meetings = storage.list_meetings(self.settings.meetings_dir)
        self.history.delete(0, tk.END)
        for m in self.meetings:
            when = m.created[:16].replace("T", " ") if m.created else ""
            self.history.insert(tk.END, f" {when}  {m.title}")

    def on_history_select(self, _evt=None) -> None:
        sel = self.history.curselection()
        if not sel or self.busy or (self.recorder and self.recorder.streams):
            return
        if self.meeting:
            self._collect(self.meeting)
            self.meeting.save()
        m = storage.Meeting.load(self.meetings[sel[0]].folder)
        self.meeting = m
        from .rawaudio import raw_files
        if raw_files(m.folder) and not (m.audio_path and os.path.exists(m.audio_path)):
            if messagebox.askyesno(APP_NAME, "Cuộc họp này có bản ghi âm bị dở dang (app bị tắt hoặc lỗi khi lưu).\n"
                                   "Khôi phục file ghi âm và lập ký lục ngay?"):
                self.recover_recording(m)
                return
        self.show_meeting(m)
        self.nb.select(self.tab_min if m.minutes else self.tab_tr)

    def show_meeting(self, m: storage.Meeting) -> None:
        self.txt_tr.delete("1.0", tk.END)
        self.txt_tr.insert("1.0", segments_to_text(m.segments))
        mn = m.minutes or Minutes(title=m.title)
        for k, v in self.min_vars.items():
            v.set(getattr(mn, k, ""))
        self.txt_min.delete("1.0", tk.END)
        if m.minutes:
            self.txt_min.insert("1.0", mn.to_editable_text())

    def _collect(self, m: storage.Meeting) -> None:
        """Lấy nội dung người dùng đã sửa trên giao diện."""
        lines = self.txt_tr.get("1.0", tk.END).splitlines()
        if m.segments and len(lines) >= len(m.segments):
            for seg, line in zip(m.segments, lines):
                text = line.split("] ", 1)[1] if line.startswith("[") and "] " in line else line
                seg.text = text.strip()
        body = self.txt_min.get("1.0", tk.END).strip()
        if m.minutes is None and not body and not any(v.get() for v in self.min_vars.values()):
            return
        m.minutes = m.minutes or Minutes()
        for k, v in self.min_vars.items():
            setattr(m.minutes, k, v.get().strip())
        if body:
            m.minutes.update_from_text(body)

    def export_word(self) -> None:
        m = self.meeting
        if not m:
            messagebox.showinfo(APP_NAME, "Hãy ghi âm hoặc chọn một cuộc họp trước.")
            return
        self._collect(m)
        m.save()
        from .exporter import export_docx
        lang = OUT_LANGS.get(self.var_out_lang.get(), "vi")
        name = f"Ky luc - {storage.slugify(m.minutes.title if m.minutes else m.title)}.docx"
        path = filedialog.asksaveasfilename(initialdir=m.folder, initialfile=name, defaultextension=".docx",
                                            filetypes=[("Word", "*.docx")])
        if not path:
            return
        try:
            export_docx(path, m.minutes or Minutes(title=m.title), m.segments, lang, self.var_with_tr.get(), m.live)
        except PermissionError:
            messagebox.showerror(APP_NAME, "Không ghi được file. Có thể file đang mở trong Word, hãy đóng lại.")
            return
        self.status["text"] = f"Đã xuất: {path}"
        if messagebox.askyesno(APP_NAME, "Đã xuất file Word. Mở file ngay?"):
            open_path(path)

    def export_txt(self) -> None:
        m = self.meeting
        if not m or not m.segments:
            return
        self._collect(m)
        from .exporter import export_txt
        path = filedialog.asksaveasfilename(initialdir=m.folder, initialfile="Ban ghi loi noi.txt",
                                            defaultextension=".txt", filetypes=[("Text", "*.txt")])
        if path:
            export_txt(path, m.segments)
            self.status["text"] = f"Đã xuất: {path}"

    def play_audio(self) -> None:
        if self.meeting and self.meeting.audio_path and os.path.exists(self.meeting.audio_path):
            open_path(self.meeting.audio_path)

    def new_meeting(self) -> None:
        if self.busy or (self.recorder and self.recorder.streams):
            return
        if self.meeting:
            self._collect(self.meeting)
            self.meeting.save()
        self.meeting = None
        self.var_title.set("")
        self.txt_tr.delete("1.0", tk.END)
        self.txt_min.delete("1.0", tk.END)
        for v in self.min_vars.values():
            v.set("")
        self.history.selection_clear(0, tk.END)
        self.nb.select(self.tab_rec)

    def _open_dir(self, path: str) -> None:
        os.makedirs(path, exist_ok=True)
        open_path(path)

    def on_close(self) -> None:
        if self.recorder and self.recorder.streams:
            if not messagebox.askyesno(APP_NAME, "Đang ghi âm. Dừng ghi và lưu file trước khi thoát?"):
                return
            if self.meeting:
                self._stop_live(self.meeting)
                self.meeting.audio = "ghi_am.wav"
                self.meeting.duration = self.recorder.stop(self.meeting.audio_path)
                self.meeting.save()
        elif self.meeting:
            try:
                self._collect(self.meeting)
                self.meeting.save()
            except OSError:
                pass
        if self.recorder:
            self.recorder.close()
        self.destroy()


def main() -> None:
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)  # chữ sắc nét trên màn hình độ phân giải cao
        except (AttributeError, OSError):
            pass
    App().mainloop()


if __name__ == "__main__":
    main()
