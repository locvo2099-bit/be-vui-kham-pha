"""Cấu trúc dữ liệu ký lục cuộc họp."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class ActionItem:
    task: str
    owner: str = ""
    due: str = ""


@dataclass
class Topic:
    title: str
    points: list[str] = field(default_factory=list)


@dataclass
class Minutes:
    title: str = ""
    date: str = ""
    time: str = ""
    location: str = ""
    chair: str = ""
    secretary: str = ""
    participants: str = ""
    summary: str = ""
    topics: list[Topic] = field(default_factory=list)
    decisions: list[str] = field(default_factory=list)
    action_items: list[ActionItem] = field(default_factory=list)
    open_issues: list[str] = field(default_factory=list)
    method: str = ""  # "ai:<model>" hoặc "nhanh"

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Minutes":
        d = dict(d)
        d["topics"] = [Topic(**t) if isinstance(t, dict) else Topic(str(t)) for t in d.get("topics", [])]
        d["action_items"] = [ActionItem(**a) if isinstance(a, dict) else ActionItem(str(a))
                             for a in d.get("action_items", [])]
        known = cls.__dataclass_fields__.keys()
        return cls(**{k: v for k, v in d.items() if k in known})

    # --- dạng văn bản để người dùng sửa trực tiếp trong app ---------------
    def to_editable_text(self) -> str:
        lines = ["# TÓM TẮT", self.summary.strip(), "", "# NỘI DUNG CHÍNH"]
        for t in self.topics:
            lines.append(f"## {t.title}")
            lines += [f"- {p}" for p in t.points]
        lines += ["", "# QUYẾT ĐỊNH"] + [f"- {d}" for d in self.decisions]
        lines += ["", "# VIỆC CẦN LÀM (việc | người phụ trách | hạn)"]
        lines += [f"- {a.task} | {a.owner} | {a.due}" for a in self.action_items]
        lines += ["", "# VẤN ĐỀ CÒN TỒN ĐỌNG"] + [f"- {o}" for o in self.open_issues]
        return "\n".join(lines).strip() + "\n"

    def update_from_text(self, text: str) -> None:
        section = None
        summary: list[str] = []
        topics: list[Topic] = []
        decisions: list[str] = []
        actions: list[ActionItem] = []
        issues: list[str] = []
        for raw in text.splitlines():
            line = raw.strip()
            if line.startswith("# "):
                head = line[2:].upper()
                section = ("summary" if "TÓM TẮT" in head else "topics" if "NỘI DUNG" in head
                           else "decisions" if "QUYẾT ĐỊNH" in head else "actions" if "VIỆC" in head
                           else "issues" if "TỒN" in head else None)
                continue
            if not line:
                continue
            item = line[1:].strip() if line[0] in "-*•" else line
            if section == "summary":
                summary.append(line)
            elif section == "topics":
                if line.startswith("## "):
                    topics.append(Topic(line[3:].strip()))
                else:
                    if not topics:
                        topics.append(Topic("Nội dung"))
                    topics[-1].points.append(item)
            elif section == "decisions":
                decisions.append(item)
            elif section == "actions":
                parts = [p.strip() for p in item.split("|")] + ["", ""]
                actions.append(ActionItem(parts[0], parts[1], parts[2]))
            elif section == "issues":
                issues.append(item)
        self.summary = "\n".join(summary)
        self.topics, self.decisions, self.action_items, self.open_issues = topics, decisions, actions, issues
