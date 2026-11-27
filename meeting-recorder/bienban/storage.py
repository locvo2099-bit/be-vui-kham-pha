"""Lưu mỗi cuộc họp vào một thư mục riêng: âm thanh, bản ghi, ký lục, file Word."""
from __future__ import annotations

import json
import os
import re
import shutil
from dataclasses import dataclass, field
from datetime import datetime

from .minutes import Minutes
from .transcriber import Segment, segments_from_dicts, segments_to_dicts


def slugify(text: str, max_len: int = 50) -> str:
    text = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", text).strip().rstrip(".")
    return re.sub(r"\s+", " ", text)[:max_len] or "Cuoc hop"


@dataclass
class Meeting:
    folder: str
    title: str = ""
    created: str = ""
    audio: str = ""
    duration: float = 0.0
    segments: list[Segment] = field(default_factory=list)
    minutes: Minutes | None = None
    live: list[dict] = field(default_factory=list)  # phụ đề dịch trực tiếp

    @property
    def json_path(self) -> str:
        return os.path.join(self.folder, "meeting.json")

    def save(self) -> None:
        os.makedirs(self.folder, exist_ok=True)
        data = {
            "title": self.title, "created": self.created, "audio": self.audio, "duration": self.duration,
            "segments": segments_to_dicts(self.segments),
            "minutes": self.minutes.to_dict() if self.minutes else None,
            "live": self.live,
        }
        tmp = self.json_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=1)
        os.replace(tmp, self.json_path)

    @classmethod
    def load(cls, folder: str) -> "Meeting":
        with open(os.path.join(folder, "meeting.json"), encoding="utf-8") as fh:
            d = json.load(fh)
        return cls(folder, d.get("title", ""), d.get("created", ""), d.get("audio", ""),
                   d.get("duration", 0.0), segments_from_dicts(d.get("segments", [])),
                   Minutes.from_dict(d["minutes"]) if d.get("minutes") else None, d.get("live", []))

    @property
    def audio_path(self) -> str:
        return os.path.join(self.folder, self.audio) if self.audio else ""


def new_meeting(root: str, title: str) -> Meeting:
    now = datetime.now()
    title = title.strip() or f"Cuộc họp {now:%d/%m/%Y %H:%M}"
    folder = os.path.join(root, f"{now:%Y-%m-%d_%H%M} {slugify(title)}")
    n = 2
    base = folder
    while os.path.exists(folder):
        folder, n = f"{base} ({n})", n + 1
    m = Meeting(folder, title, now.isoformat(timespec="seconds"))
    m.save()
    return m


def import_audio(m: Meeting, src: str) -> str:
    name = "ghi_am" + os.path.splitext(src)[1].lower()
    shutil.copy2(src, os.path.join(m.folder, name))
    m.audio = name
    m.save()
    return m.audio_path


def list_meetings(root: str) -> list[Meeting]:
    if not os.path.isdir(root):
        return []
    out = []
    for name in sorted(os.listdir(root), reverse=True):
        folder = os.path.join(root, name)
        if os.path.isfile(os.path.join(folder, "meeting.json")):
            try:
                out.append(Meeting.load(folder))
            except (OSError, ValueError, KeyError, TypeError):
                continue
    return out
