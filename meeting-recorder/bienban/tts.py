"""Đọc to bản dịch bằng giọng có sẵn của Windows (SAPI, offline)."""
from __future__ import annotations

import queue
import threading

VOICE_KEYS = {"ja": ("JA-JP", "HARUKA", "AYUMI", "ICHIRO", "SAYAKA", "JAPANESE"),
              "vi": ("VI-VN", "MICROSOFT AN", "VIETNAMESE")}


class Speaker:
    def __init__(self) -> None:
        self.q: queue.Queue = queue.Queue()
        self.missing: set[str] = set()
        threading.Thread(target=self._loop, daemon=True).start()

    def say(self, text: str, lang: str) -> None:
        if text:
            self.q.put((text, lang))

    def _loop(self) -> None:
        try:
            import pyttsx3  # type: ignore
            engine = pyttsx3.init()
        except Exception:  # noqa: BLE001 - không có SAPI / thư viện
            return
        voices = engine.getProperty("voices")

        def find(lang: str):
            for v in voices:
                ident = f"{v.id} {v.name}".upper()
                if any(k in ident for k in VOICE_KEYS.get(lang, ())):
                    return v.id
            return None

        while True:
            text, lang = self.q.get()
            if self.q.qsize() > 2:  # bị dồn thì bỏ câu cũ để không đọc trễ
                continue
            vid = find(lang)
            if not vid:
                self.missing.add(lang)
                continue
            engine.setProperty("voice", vid)
            engine.say(text)
            engine.runAndWait()
