"""Phụ đề dịch trực tiếp: lấy âm thanh đang ghi, tách câu, nhận dạng, rồi dịch."""
from __future__ import annotations

import queue
import threading
import time
from dataclasses import asdict, dataclass
from typing import Callable

import numpy as np

from . import audio

SR = audio.TARGET_SR

# Câu "ảo" Whisper hay tự sinh khi gặp tiếng ồn / im lặng
HALLUCINATIONS = (
    "hẹn gặp lại các bạn", "cảm ơn các bạn đã theo dõi", "đăng ký kênh", "subscribe",
    "ご視聴ありがとうございました", "チャンネル登録", "字幕", "おやすみなさい", "thank you for watching",
)


@dataclass
class LiveLine:
    t: float
    lang: str
    text: str
    translation: str = ""
    pending: bool = True  # còn chờ dịch


def lines_to_dicts(lines: list[LiveLine]) -> list[dict]:
    return [asdict(x) for x in lines]


def is_hallucination(text: str) -> bool:
    low = text.lower().strip()
    return len(low) < 2 or any(h in low for h in HALLUCINATIONS)


class UtteranceSegmenter:
    """Tách câu theo năng lượng âm thanh: kết thúc câu khi im lặng đủ lâu hoặc câu quá dài."""

    def __init__(self, sr: int = SR, frame_s: float = 0.03, end_silence_s: float = 0.5,
                 max_len_s: float = 7.0, min_speech_s: float = 0.4, preroll_s: float = 0.3):
        self.sr = sr
        self.frame = int(sr * frame_s)
        self.end_frames = int(end_silence_s / frame_s)
        self.max_frames = int(max_len_s / frame_s)
        self.min_speech = int(min_speech_s / frame_s)
        self.preroll = int(preroll_s / frame_s)
        self.floor = 0.003
        self._buf = np.zeros(0, np.float32)
        self._pre: list[np.ndarray] = []
        self._cur: list[np.ndarray] = []
        self._speech = 0
        self._silence = 0

    def feed(self, samples: np.ndarray) -> list[np.ndarray]:
        out = []
        self._buf = np.concatenate([self._buf, samples.astype(np.float32)])
        while self._buf.size >= self.frame:
            f, self._buf = self._buf[: self.frame], self._buf[self.frame:]
            rms = float(np.sqrt(np.mean(f * f)))
            self.level = 0.9 * getattr(self, "level", 0.0) + 0.1 * rms
            # ngưỡng tự thích nghi theo tiếng ồn nền, để micro nhỏ vẫn tách được câu
            self.threshold = max(0.0015, self.floor * 3)
            is_speech = rms > self.threshold
            if not self._cur:
                if is_speech:
                    self._cur = self._pre + [f]
                    self._pre, self._speech, self._silence = [], 1, 0
                else:
                    self.floor = 0.98 * self.floor + 0.02 * rms
                    self._pre = (self._pre + [f])[-self.preroll:]
                continue
            self._cur.append(f)
            if is_speech:
                self._speech += 1
                self._silence = 0
            else:
                self._silence += 1
            if self._silence >= self.end_frames or len(self._cur) >= self.max_frames:
                if self._speech >= self.min_speech:
                    out.append(np.concatenate(self._cur))
                self._cur, self._speech, self._silence = [], 0, 0
        return out


def render_window(chunks: list[tuple[float, np.ndarray]], t0: float, t1: float, sr: int = SR) -> np.ndarray:
    """Đặt các đoạn (thời điểm kết thúc, mẫu 16 kHz) vào khung [t0, t1]."""
    n = max(0, int(round((t1 - t0) * sr)))
    out = np.zeros(n, np.float32)
    for t_end, c in chunks:
        end = int(round((t_end - t0) * sr))
        start = end - c.size
        a, b = max(start, 0), min(end, n)
        if a < b:
            out[a:b] += c[a - start: b - start]
    return out


class LiveSession:
    """Chạy 2 luồng: nhận dạng (Whisper) và dịch (Ollama), kết quả đẩy qua on_line()."""

    def __init__(self, recorder, model, translator, language: str, on_line: Callable[[LiveLine], None],
                 on_status: Callable[[str], None] | None = None, log_path: str = ""):
        self.rec = recorder
        self.model = model
        self.translator = translator
        self.language = language
        self.on_line = on_line
        self.on_status = on_status or (lambda m: None)
        self.lines: list[LiveLine] = []
        self.tap: queue.Queue = queue.Queue()
        self._tq: queue.Queue = queue.Queue()
        self._stop = threading.Event()
        self._pending: dict[int, list[tuple[float, np.ndarray]]] = {}
        self.log_path = log_path
        self.stats = {"audio_s": 0.0, "utt": 0, "ok": 0, "skip": 0, "err": 0, "asr_s": 0.0, "tr_s": 0.0}

    # gọi từ luồng âm thanh
    def push(self, source: int, t_end: float, mono: np.ndarray, rate: int) -> None:
        self.tap.put((source, t_end, mono, rate))

    def start(self) -> None:
        threading.Thread(target=self._asr_loop, daemon=True).start()
        threading.Thread(target=self._translate_loop, daemon=True).start()

    def stop(self) -> None:
        self._stop.set()

    def _collect(self, t0: float, t1: float) -> np.ndarray:
        while True:
            try:
                src, t_end, mono, rate = self.tap.get_nowait()
            except queue.Empty:
                break
            self._pending.setdefault(src, []).append((t_end, audio.resample(mono, rate)))
        mixed = np.zeros(max(0, int(round((t1 - t0) * SR))), np.float32)
        for src, chunks in self._pending.items():
            ready = [c for c in chunks if c[0] <= t1]
            self._pending[src] = [c for c in chunks if c[0] > t1]
            win = render_window(ready, t0, t1)
            peak = float(np.max(np.abs(win))) if win.size else 0.0
            mixed[: win.size] += win / peak * 0.5 if peak > 0.05 else win
        return mixed

    def _log(self, msg: str) -> None:
        if self.log_path:
            try:
                with open(self.log_path, "a", encoding="utf-8") as fh:
                    fh.write(f"{time.strftime('%H:%M:%S')} {msg}\n")
            except OSError:
                pass

    def _asr_loop(self) -> None:
        seg = UtteranceSegmenter()
        last = 0.0
        last_beat = 0.0
        self._log("bắt đầu nghe")
        while not self._stop.is_set():
            time.sleep(0.4)
            try:
                now = self.rec.elapsed() - 0.25
                if now <= last:
                    continue
                window = self._collect(last, now)
                self.stats["audio_s"] += window.size / SR
                for utt in seg.feed(window):
                    self.stats["utt"] += 1
                    start_t = max(0.0, now - utt.size / SR)
                    t0 = time.time()
                    try:
                        self._recognize(utt, start_t)
                    except Exception as e:  # noqa: BLE001
                        self.stats["err"] += 1
                        self._log(f"lỗi nhận dạng: {e!r}")
                        self.on_status(f"Lỗi nhận dạng trực tiếp: {e}")
                    self.stats["asr_s"] = time.time() - t0
                    self._log(f"câu {self.stats['utt']}: {utt.size / SR:.1f}s, nhận dạng {self.stats['asr_s']:.1f}s")
                last = now
                if time.time() - last_beat > 2:
                    last_beat = time.time()
                    st = self.stats
                    self.on_status(
                        f"Đang nghe • âm lượng {getattr(seg, 'level', 0):.4f} / ngưỡng "
                        f"{getattr(seg, 'threshold', 0):.4f} • đã nghe {st['audio_s']:.0f}s • tách {st['utt']} câu"
                        f" • ra chữ {st['ok']} • bỏ {st['skip']} • lỗi {st['err']}"
                        f" • nhận dạng {st['asr_s']:.1f}s/câu • dịch {st['tr_s']:.1f}s/câu")
            except Exception as e:  # noqa: BLE001 - không để luồng chết im lặng
                self.stats["err"] += 1
                self._log(f"lỗi vòng nghe: {e!r}")
                self.on_status(f"Lỗi phụ đề: {e}")
                last = self.rec.elapsed() - 0.25

    def _recognize(self, utt: np.ndarray, t: float) -> None:
        peak = float(np.max(np.abs(utt))) if utt.size else 0.0
        if 0 < peak < 0.5:  # micro nhỏ: khuếch đại cho Whisper nghe rõ hơn
            utt = utt / peak * 0.8
        lang = self.language
        if lang == "vi+ja":
            _, _, probs = self.model.detect_language(utt)
            p = dict(probs)
            lang = "ja" if p.get("ja", 0) > p.get("vi", 0) else "vi"
        t_asr = time.time()
        segs, _ = self.model.transcribe(utt, language=lang, beam_size=1, vad_filter=False,
                                        condition_on_previous_text=False, without_timestamps=True)
        segs = list(segs)
        text = " ".join(s.text.strip() for s in segs if s.no_speech_prob < 0.6).strip()
        if not text or is_hallucination(text):
            self.stats["skip"] += 1
            raw = " | ".join(f"{s.text.strip()} (no_speech={s.no_speech_prob:.2f})" for s in segs)
            self._log(f"bỏ qua [{lang}]: {raw or '(rỗng)'}")
            return
        self.stats["ok"] += 1
        self._log(f"[{lang}] ({time.time() - t_asr:.1f}s) {text}")
        line = LiveLine(round(t, 1), lang, text)
        self.lines.append(line)
        self.on_line(line)
        self._tq.put(line)

    def _translate_loop(self) -> None:
        while not self._stop.is_set():
            try:
                line = self._tq.get(timeout=0.5)
            except queue.Empty:
                continue
            if self.translator is None:
                line.pending = False
                self.on_line(line)
                continue
            ctx = [x.text for x in self.lines if x is not line][-3:]
            try:
                t0 = time.time()
                line.translation = self.translator.translate(line.text, line.lang, ctx)
                self.stats["tr_s"] = time.time() - t0
                self._log(f"dịch {self.stats['tr_s']:.1f}s: {line.translation}")
            except Exception as e:  # noqa: BLE001
                line.translation = ""
                self._log(f"lỗi dịch: {e!r}")
                self.on_status(f"Không dịch được (Ollama): {e}")
            line.pending = False
            self.on_line(line)
