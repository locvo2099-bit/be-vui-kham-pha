"""Dùng Claude miễn phí qua claude.ai: tạo câu lệnh để dán vào Claude và đọc kết quả dán về."""
from __future__ import annotations

from .minutes import Minutes
from .summarizer import SCHEMA_HINT, _normalize, parse_json
from .transcriber import Segment, fmt_time

CLAUDE_URL = "https://claude.ai/new"

OUT_RULES = {
    "vi": "Viết toàn bộ nội dung bằng tiếng Việt.",
    "ja": "Viết toàn bộ nội dung bằng tiếng Nhật (日本語, văn phong 議事録 lịch sự).",
    "vi+ja": ("Viết SONG NGỮ: mỗi chuỗi văn bản gồm bản tiếng Việt, sau đó xuống dòng và bản tiếng Nhật "
              "tương ứng (ví dụ: \"Chọn nhà cung cấp ABC\\nABC社をサプライヤーに選定\")."),
}


def build_prompt(segments: list[Segment], out_lang: str = "vi", title: str = "",
                 live_lines: list[dict] | None = None) -> str:
    transcript = "\n".join(f"[{fmt_time(s.start)}] {s.text}" for s in segments)
    parts = [
        "Bạn là thư ký chuyên nghiệp. Hãy lập KÝ LỤC CUỘC HỌP từ bản ghi lời nói bên dưới.",
        "",
        "Yêu cầu:",
        "- Bản ghi được nhận dạng tự động, có thể lẫn tiếng Việt và tiếng Nhật và có lỗi nhận dạng; "
        "hãy hiểu đúng ý theo ngữ cảnh và sửa lỗi hiển nhiên.",
        "- Chỉ ghi những gì có trong bản ghi, không bịa tên người, số liệu hay thời hạn.",
        "- Gộp ý trùng lặp; nêu rõ ai phụ trách việc gì và hạn chót nếu bản ghi có nhắc.",
        f"- {OUT_RULES.get(out_lang, OUT_RULES['vi'])}",
        "- Trả lời DUY NHẤT một khối ```json theo đúng mẫu sau, không viết gì thêm:",
        "```json",
        SCHEMA_HINT,
        "```",
    ]
    if title:
        parts += ["", f"Tên cuộc họp: {title}"]
    parts += ["", "BẢN GHI LỜI NÓI:", transcript]
    if live_lines:
        dịch = [f"[{fmt_time(x['t'])}] {x['text']} → {x.get('translation', '')}" for x in live_lines
                if x.get("translation")]
        if dịch:
            parts += ["", "THAM KHẢO - bản dịch trực tiếp trong cuộc họp (có thể chưa chính xác):", *dịch]
    return "\n".join(parts)


def parse_reply(text: str) -> Minutes:
    """Đọc câu trả lời của Claude (có thể kèm chữ thừa quanh khối JSON)."""
    if not text.strip():
        raise ValueError("Chưa dán nội dung.")
    try:
        data = parse_json(text)
    except ValueError as e:
        raise ValueError("Không tìm thấy khối JSON trong nội dung đã dán. Hãy copy TOÀN BỘ câu trả lời "
                         "của Claude (bấm nút Copy dưới câu trả lời).") from e
    if not isinstance(data, dict):
        raise ValueError("Nội dung JSON không đúng mẫu ký lục.")
    m = Minutes.from_dict(_normalize(data))
    m.method = "ai:Claude"
    return m
