"""Đường dẫn lưu trữ và cài đặt người dùng."""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, fields


# Đặt biến môi trường BIENBAN_HOME (vd. D:\\BienBan) để lưu cấu hình, model và cuộc họp trên ổ khác.
HOME = os.environ.get("BIENBAN_HOME", "").strip()


def _appdata() -> str:
    if HOME:
        return HOME
    base = os.environ.get("APPDATA") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "BienBan")


def _localdata() -> str:
    if HOME:
        return HOME
    base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), ".local", "share")
    return os.path.join(base, "BienBan")


def _documents() -> str:
    if HOME:
        return os.path.join(HOME, "CuocHop")
    home = os.path.expanduser("~")
    for name in ("Documents", "Tài liệu"):
        if os.path.isdir(os.path.join(home, name)):
            return os.path.join(home, name, "BienBan")
    return os.path.join(home, "BienBan")


CONFIG_PATH = os.path.join(_appdata(), "config.json")
MODELS_DIR = os.path.join(_localdata(), "models")


@dataclass
class Settings:
    meetings_dir: str = _documents()
    language: str = "vi+ja"          # "vi" | "ja" | "vi+ja"
    output_language: str = "vi"      # ngôn ngữ ký lục: "vi" | "ja" | "vi+ja" (song ngữ)
    whisper_model: str = ""          # rỗng = tự chọn theo cấu hình máy
    whisper_device: str = ""
    whisper_compute: str = ""
    llm_model: str = ""
    ollama_url: str = "http://127.0.0.1:11434"
    use_llm: bool = True
    record_system_audio: bool = True
    live_translate: bool = False     # phụ đề dịch trực tiếp khi ghi âm
    live_whisper_model: str = ""     # model nhận dạng nhanh cho phụ đề
    translate_model: str = ""        # model dịch (Ollama)
    tts: bool = False                # đọc to bản dịch
    hotwords: str = ""               # tên riêng / thuật ngữ hay dùng, giúp nhận dạng đúng hơn

    @classmethod
    def load(cls) -> "Settings":
        try:
            with open(CONFIG_PATH, encoding="utf-8") as fh:
                raw = json.load(fh)
            known = {f.name for f in fields(cls)}
            return cls(**{k: v for k, v in raw.items() if k in known})
        except (OSError, ValueError, TypeError):
            return cls()

    def save(self) -> None:
        os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
        with open(CONFIG_PATH, "w", encoding="utf-8") as fh:
            json.dump(asdict(self), fh, ensure_ascii=False, indent=2)

    def fill_defaults(self) -> None:
        """Điền các giá trị trống bằng đề xuất theo phần cứng."""
        if all((self.whisper_model, self.llm_model, self.whisper_device, self.live_whisper_model,
                self.translate_model)):
            return
        from . import hardware

        rec = hardware.recommend(hardware.detect())
        self.whisper_model = self.whisper_model or rec.whisper_model
        self.whisper_device = self.whisper_device or rec.whisper_device
        self.whisper_compute = self.whisper_compute or rec.whisper_compute
        self.llm_model = self.llm_model or rec.llm_model
        self.live_whisper_model = self.live_whisper_model or rec.live_whisper_model
        self.translate_model = self.translate_model or rec.llm_model
