"""Chuyển giọng nói thành chữ, chạy hoàn toàn offline bằng faster-whisper."""
from __future__ import annotations

import os
from dataclasses import asdict, dataclass
from typing import Callable

from .config import MODELS_DIR

ProgressFn = Callable[[float, str], None]


@dataclass
class Segment:
    start: float
    end: float
    text: str
    lang: str = ""


def fmt_time(sec: float) -> str:
    sec = int(sec)
    return f"{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


def segments_to_text(segments: list[Segment], with_time: bool = True) -> str:
    if with_time:
        return "\n".join(f"[{fmt_time(s.start)}] {s.text}" for s in segments)
    return "\n".join(s.text for s in segments)


def segments_to_dicts(segments: list[Segment]) -> list[dict]:
    return [asdict(s) for s in segments]


def segments_from_dicts(items: list[dict]) -> list[Segment]:
    return [Segment(**i) for i in items]


INITIAL_PROMPTS = {
    "vi": "Biên bản cuộc họp. Xin chào mọi người, hôm nay chúng ta họp về kế hoạch dự án.",
    "ja": "会議の議事録です。皆さん、こんにちは。本日はプロジェクトの計画について話し合います。",
}


def _threads() -> int:
    """Dùng hết số nhân CPU thật (mặc định của thư viện chỉ dùng 4 luồng)."""
    try:
        import psutil
        return max(1, psutil.cpu_count(logical=False) or 4)
    except Exception:  # noqa: BLE001
        return 4


def load_model(name: str, device: str, compute: str, progress: ProgressFn | None = None):
    from faster_whisper import WhisperModel

    os.makedirs(MODELS_DIR, exist_ok=True)

    def _load(dev: str, comp: str):
        try:
            return WhisperModel(name, device=dev, compute_type=comp, download_root=MODELS_DIR,
                                local_files_only=True, cpu_threads=_threads())
        except Exception:  # noqa: BLE001 - chưa có model trong máy -> tải (cần mạng lần đầu)
            if progress:
                progress(0.0, f"Đang tải model nhận dạng giọng nói '{name}' (chỉ lần đầu, cần mạng)...")
            return WhisperModel(name, device=dev, compute_type=comp, download_root=MODELS_DIR,
                                cpu_threads=_threads())

    try:
        return _load(device, compute)
    except Exception:  # noqa: BLE001 - lỗi CUDA/cuDNN -> chạy CPU
        if device == "cpu":
            raise
        if progress:
            progress(0.0, "GPU không dùng được, chuyển sang CPU...")
        return _load("cpu", "int8")


def transcribe(*args, **kwargs) -> list[Segment]:
    """Như _transcribe, nhưng nếu GPU lỗi (thiếu cuDNN/cuBLAS...) thì tự chạy lại bằng CPU."""
    try:
        return _transcribe(*args, **kwargs)
    except Exception as e:  # noqa: BLE001
        device = kwargs.get("device", args[2] if len(args) > 2 else "cpu")
        if device == "cpu":
            raise
        progress = kwargs.get("progress")
        if progress:
            progress(0.0, f"GPU lỗi ({e}), chạy lại bằng CPU...")
        kwargs.update(device="cpu", compute="int8")
        return _transcribe(*args[:2], **kwargs)


def _transcribe(
    wav_path: str,
    model_name: str,
    device: str = "cpu",
    compute: str = "int8",
    language: str = "vi+ja",
    hotwords: str = "",
    progress: ProgressFn | None = None,
    should_stop: Callable[[], bool] | None = None,
) -> list[Segment]:
    model = load_model(model_name, device, compute, progress)
    if progress:
        progress(0.0, "Đang chuyển giọng nói thành chữ...")
    multilingual = language == "vi+ja"
    lang = None if multilingual else language
    seg_iter, info = model.transcribe(
        wav_path,
        language=lang,
        multilingual=multilingual,
        beam_size=5,
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": 700},
        condition_on_previous_text=False,  # giảm lặp câu khi đổi ngôn ngữ
        initial_prompt=INITIAL_PROMPTS.get(language, INITIAL_PROMPTS["vi"]),
        hotwords=hotwords or None,
    )
    duration = max(info.duration, 1.0)
    out: list[Segment] = []
    for s in seg_iter:
        text = s.text.strip()
        if text:
            out.append(Segment(round(s.start, 2), round(s.end, 2), text,
                               getattr(s, "language", None) or info.language or ""))
            if progress:
                progress(min(s.end / duration, 1.0), f"[{fmt_time(s.start)}] {text}")
        if should_stop and should_stop():
            break
    return out
