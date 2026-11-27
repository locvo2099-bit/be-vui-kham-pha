"""Tóm tắt nội dung thành ký lục cuộc họp.

- Chế độ AI: gọi Ollama chạy trên máy (http://127.0.0.1:11434), không cần Internet.
- Chế độ nhanh: thuật toán trích câu quan trọng, dùng khi máy không có Ollama.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from typing import Callable

import requests

from .minutes import ActionItem, Minutes, Topic
from .transcriber import Segment, fmt_time

ProgressFn = Callable[[float, str], None]
CHUNK_CHARS = 6000

OUTPUT_LANG = {"vi": "tiếng Việt", "ja": "tiếng Nhật (日本語)",
               "vi+ja": "song ngữ: mỗi chuỗi gồm câu tiếng Việt, xuống dòng, rồi câu tiếng Nhật tương ứng"}

SCHEMA_HINT = """{
  "title": "tiêu đề ngắn gọn của cuộc họp",
  "summary": "đoạn tóm tắt 3-6 câu",
  "topics": [{"title": "chủ đề", "points": ["ý chính", "..."]}],
  "decisions": ["quyết định đã thống nhất"],
  "action_items": [{"task": "việc cần làm", "owner": "người phụ trách hoặc rỗng", "due": "hạn hoàn thành hoặc rỗng"}],
  "open_issues": ["vấn đề chưa giải quyết"]
}"""


# --------------------------------------------------------------------------- Ollama
class OllamaClient:
    def __init__(self, url: str = "http://127.0.0.1:11434"):
        self.url = url.rstrip("/")

    def available(self) -> bool:
        try:
            return requests.get(f"{self.url}/api/tags", timeout=3).ok
        except requests.RequestException:
            return False

    def models(self) -> list[str]:
        try:
            return [m["name"] for m in requests.get(f"{self.url}/api/tags", timeout=5).json().get("models", [])]
        except (requests.RequestException, ValueError):
            return []

    def has_model(self, name: str) -> bool:
        names = self.models()
        return name in names or f"{name}:latest" in names

    def pull(self, name: str, progress: ProgressFn | None = None) -> None:
        with requests.post(f"{self.url}/api/pull", json={"name": name, "stream": True}, stream=True,
                           timeout=(10, 600)) as r:
            r.raise_for_status()
            for line in r.iter_lines():
                if not line:
                    continue
                msg = json.loads(line)
                if "error" in msg:
                    raise RuntimeError(msg["error"])
                if progress and msg.get("total"):
                    progress(msg.get("completed", 0) / msg["total"], f"Tải {name}: {msg.get('status', '')}")

    def chat_json(self, model: str, system: str, user: str) -> dict:
        r = requests.post(
            f"{self.url}/api/chat",
            json={
                "model": model,
                "stream": False,
                "format": "json",
                "options": {"temperature": 0.2, "num_ctx": 8192},
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            },
            timeout=(10, 1800),
        )
        r.raise_for_status()
        return parse_json(r.json()["message"]["content"])


def parse_json(text: str) -> dict:
    text = text.strip()
    try:
        return json.loads(text)
    except ValueError:
        m = re.search(r"\{.*\}", text, re.S)
        if m:
            return json.loads(m.group(0))
        raise


def chunk_transcript(segments: list[Segment], limit: int | None = None) -> list[str]:
    limit = limit or CHUNK_CHARS
    chunks, cur, size = [], [], 0
    for s in segments:
        line = f"[{fmt_time(s.start)}] {s.text}"
        if cur and size + len(line) > limit:
            chunks.append("\n".join(cur))
            cur, size = [], 0
        cur.append(line)
        size += len(line) + 1
    if cur:
        chunks.append("\n".join(cur))
    return chunks


def _system_prompt(out_lang: str) -> str:
    lang = OUTPUT_LANG.get(out_lang, OUTPUT_LANG["vi"])
    return (
        "Bạn là thư ký chuyên nghiệp, lập ký lục (biên bản) cuộc họp. Bản ghi lời nói có thể lẫn "
        "tiếng Việt và tiếng Nhật, có lỗi nhận dạng giọng nói; hãy hiểu đúng ý và sửa lỗi hiển nhiên. "
        f"Viết toàn bộ kết quả bằng {lang}, văn phong trang trọng, ngắn gọn. Chỉ ghi những gì có trong "
        "bản ghi, không bịa thêm tên người, số liệu hay thời hạn. Trả lời DUY NHẤT một JSON theo mẫu:\n"
        + SCHEMA_HINT
    )


def _normalize(d: dict) -> dict:
    def _strs(v) -> list[str]:
        return [str(x).strip() for x in (v or []) if str(x).strip()] if isinstance(v, list) else []

    topics = []
    for t in d.get("topics") or []:
        if isinstance(t, dict):
            topics.append({"title": str(t.get("title", "")).strip(), "points": _strs(t.get("points"))})
    actions = []
    for a in d.get("action_items") or []:
        if isinstance(a, dict) and str(a.get("task", "")).strip():
            actions.append({k: str(a.get(k) or "").strip() for k in ("task", "owner", "due")})
        elif isinstance(a, str) and a.strip():
            actions.append({"task": a.strip(), "owner": "", "due": ""})
    return {
        "title": str(d.get("title") or "").strip(),
        "summary": str(d.get("summary") or "").strip(),
        "topics": topics,
        "decisions": _strs(d.get("decisions")),
        "action_items": actions,
        "open_issues": _strs(d.get("open_issues")),
    }


def summarize_llm(segments: list[Segment], client: OllamaClient, model: str, out_lang: str = "vi",
                  progress: ProgressFn | None = None) -> Minutes:
    system = _system_prompt(out_lang)
    chunks = chunk_transcript(segments)
    if len(chunks) == 1:
        if progress:
            progress(0.1, f"AI ({model}) đang lập ký lục...")
        data = _normalize(client.chat_json(model, system, "BẢN GHI CUỘC HỌP:\n" + chunks[0]))
    else:
        partials = []
        for i, ch in enumerate(chunks, 1):
            if progress:
                progress((i - 1) / (len(chunks) + 1), f"AI đang đọc phần {i}/{len(chunks)}...")
            partials.append(_normalize(client.chat_json(
                model, system, f"Đây là PHẦN {i}/{len(chunks)} của cuộc họp. BẢN GHI:\n{ch}")))
        if progress:
            progress(len(chunks) / (len(chunks) + 1), "AI đang tổng hợp các phần thành ký lục hoàn chỉnh...")
        merged = json.dumps(partials, ensure_ascii=False)
        data = _normalize(client.chat_json(
            model, system,
            "Dưới đây là ghi chú JSON của từng phần cuộc họp theo thứ tự thời gian. Hãy gộp thành MỘT "
            "ký lục hoàn chỉnh: gộp chủ đề trùng, bỏ ý lặp, giữ đủ quyết định và việc cần làm.\n" + merged))
    m = Minutes.from_dict(data)
    m.method = f"ai:{model}"
    return m


# --------------------------------------------------------------------------- Chế độ nhanh
STOPWORDS = set("""
và là của có cho không được này đó thì mà với các những một như để trong khi đã sẽ ra vào
cũng rất nào gì ở theo lại nhưng nên vì từ về đến bị anh chị em tôi mình bạn chúng ta họ ạ nhé
vâng dạ ừ à ờ thế vậy rồi đây kia làm nói biết thấy muốn còn hay hoặc
""".split())
ACTION_KW = re.compile(
    r"(cần phải|cần|phải|sẽ làm|nhờ|giao cho|phụ trách|chịu trách nhiệm|hạn chót|deadline|trước ngày|"
    r"お願い|してください|までに|担当|対応します|やります|確認します)", re.I)
DECISION_KW = re.compile(r"(quyết định|thống nhất|chốt|đồng ý|phê duyệt|決定|決まり|合意|承認)", re.I)
DUE_RE = re.compile(r"(trước ngày [\w/.-]+|ngày \d{1,2}(?:/\d{1,2})?(?:/\d{2,4})?|thứ \w+ tuần (?:này|sau)|"
                    r"cuối tuần|tuần (?:này|sau)|tháng sau|\d{1,2}月\d{1,2}日|来週|今週|明日|ngày mai)", re.I)


def _tokens(text: str) -> list[str]:
    words = re.findall(r"\w+", text.lower())
    out = [w for w in words if w not in STOPWORDS and len(w) > 1]
    # tiếng Nhật không có dấu cách: dùng bigram ký tự
    for run in re.findall(r"[\u3040-\u30ff\u4e00-\u9fff]+", text):
        out += [run[i:i + 2] for i in range(len(run) - 1)]
    return out


def summarize_quick(segments: list[Segment], max_sentences: int = 8) -> Minutes:
    sents = [s for s in segments if len(s.text) > 15]
    freq = Counter(w for s in sents for w in _tokens(s.text))
    scored = []
    for i, s in enumerate(sents):
        toks = _tokens(s.text)
        if toks:
            scored.append((sum(freq[t] for t in toks) / (len(toks) ** 0.7), i))
    top = sorted(i for _, i in sorted(scored, reverse=True)[:max_sentences])

    # chia cuộc họp thành tối đa 4 phần theo thời gian
    topics: list[Topic] = []
    if sents:
        n_parts = min(4, max(1, len(sents) // 15))
        size = -(-len(sents) // n_parts)
        for p in range(n_parts):
            part = sents[p * size:(p + 1) * size]
            if not part:
                continue
            best = sorted(part, key=lambda s: -sum(freq[t] for t in _tokens(s.text)))[:3]
            best.sort(key=lambda s: s.start)
            topics.append(Topic(f"Phần {p + 1} (từ {fmt_time(part[0].start)})", [s.text for s in best]))

    decisions = [s.text for s in sents if DECISION_KW.search(s.text)][:10]
    actions = []
    for s in sents:
        if ACTION_KW.search(s.text):
            due = DUE_RE.search(s.text)
            actions.append(ActionItem(s.text, "", due.group(0) if due else ""))
    return Minutes(
        title="Cuộc họp",
        summary=" ".join(sents[i].text for i in top),
        topics=topics,
        decisions=decisions,
        action_items=actions[:15],
        method="nhanh",
    )
