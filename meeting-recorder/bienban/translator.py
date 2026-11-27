"""Dịch Việt ⇄ Nhật bằng model chạy trên máy qua Ollama (mặc định Qwen 2.5 7B, giấy phép Apache 2.0)."""
from __future__ import annotations

import re

import requests

LANG_NAME = {"vi": "tiếng Việt", "ja": "tiếng Nhật", "en": "tiếng Anh"}


def target_for(src_lang: str) -> str:
    """Người nói tiếng Nhật thì dịch sang tiếng Việt, còn lại dịch sang tiếng Nhật."""
    return "vi" if src_lang == "ja" else "ja"


def _system(target: str, glossary: str) -> str:
    s = (
        "Bạn là phiên dịch viên cho cuộc họp công ty Việt - Nhật. Dịch CÂU CẦN DỊCH sang "
        f"{LANG_NAME.get(target, target)}. Câu là lời nói được nhận dạng tự động nên có thể thiếu dấu, "
        "sai chính tả hoặc bị cắt dở; hãy hiểu theo ngữ cảnh và dịch tự nhiên. Giữ nguyên tên người, "
        "tên công ty, tên dự án. Khi dịch sang tiếng Nhật dùng thể lịch sự です/ます. "
        "CHỈ trả về bản dịch, không giải thích, không thêm ngoặc kép."
    )
    if glossary.strip():
        s += f"\nTên riêng / thuật ngữ cần giữ đúng: {glossary.strip()}"
    return s


def clean_output(text: str) -> str:
    lines = [x for x in text.strip().splitlines() if x.strip()]
    text = lines[0].strip() if lines else ""
    text = re.sub(r"^(bản dịch|translation|訳|翻訳)\s*[:：]\s*", "", text, flags=re.I)
    if len(text) >= 2 and text[0] in "\"'「“" and text[-1] in "\"'」”":
        text = text[1:-1].strip()
    return text


class OllamaTranslator:
    def __init__(self, model: str, url: str = "http://127.0.0.1:11434", glossary: str = ""):
        self.model = model
        self.url = url.rstrip("/")
        self.glossary = glossary

    def translate(self, text: str, src_lang: str, context: list[str] | None = None,
                  target: str | None = None) -> str:
        target = target or target_for(src_lang)
        user = ""
        if context:
            user += "Ngữ cảnh (các câu trước, không cần dịch):\n" + "\n".join(context[-3:]) + "\n\n"
        user += f"CÂU CẦN DỊCH:\n{text}"
        r = requests.post(
            f"{self.url}/api/chat",
            json={
                "model": self.model,
                "stream": False,
                "keep_alive": "30m",
                "options": {"temperature": 0.1, "num_predict": 256, "num_ctx": 2048},
                "messages": [{"role": "system", "content": _system(target, self.glossary)},
                             {"role": "user", "content": user}],
            },
            timeout=(5, 120),
        )
        r.raise_for_status()
        return clean_output(r.json()["message"]["content"])
