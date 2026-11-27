"""Kiểm tra cấu hình máy và đề xuất model AI phù hợp.

Chạy riêng: python -m bienban.hardware
"""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
from dataclasses import dataclass, field


@dataclass
class HardwareInfo:
    os_name: str
    cpu_name: str
    cpu_cores: int
    ram_gb: float
    free_disk_gb: float
    gpu_name: str | None = None
    gpu_vram_gb: float | None = None
    cuda_ok: bool = False


@dataclass
class Recommendation:
    tier: str  # "manh" | "kha" | "yeu"
    whisper_model: str
    whisper_device: str
    whisper_compute: str
    llm_model: str
    live_whisper_model: str = "small"
    notes: list[str] = field(default_factory=list)


def _cpu_name() -> str:
    if platform.system() == "Windows":
        try:
            import winreg  # type: ignore

            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
            )
            return str(winreg.QueryValueEx(key, "ProcessorNameString")[0]).strip()
        except OSError:
            pass
    if os.path.exists("/proc/cpuinfo"):
        with open("/proc/cpuinfo", encoding="utf-8", errors="ignore") as fh:
            for line in fh:
                if line.startswith("model name"):
                    return line.split(":", 1)[1].strip()
    return platform.processor() or "Không rõ"


def _nvidia_gpu() -> tuple[str | None, float | None]:
    exe = shutil.which("nvidia-smi")
    if not exe:
        return None, None
    try:
        out = subprocess.run(
            [exe, "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=10,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ).stdout.strip().splitlines()
        if out:
            name, mem = [p.strip() for p in out[0].split(",")[:2]]
            return name, round(float(mem) / 1024, 1)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return None, None


def _cuda_ok() -> bool:
    try:
        import ctranslate2  # type: ignore

        return ctranslate2.get_cuda_device_count() > 0
    except Exception:  # noqa: BLE001 - thư viện có thể thiếu DLL CUDA
        return False


def detect() -> HardwareInfo:
    import psutil

    gpu, vram = _nvidia_gpu()
    home = os.path.expanduser("~")
    return HardwareInfo(
        os_name=f"{platform.system()} {platform.release()}",
        cpu_name=_cpu_name(),
        cpu_cores=psutil.cpu_count(logical=True) or 1,
        ram_gb=round(psutil.virtual_memory().total / 1024**3, 1),
        free_disk_gb=round(shutil.disk_usage(home).free / 1024**3, 1),
        gpu_name=gpu,
        gpu_vram_gb=vram,
        cuda_ok=_cuda_ok() if gpu else False,
    )


def recommend(hw: HardwareInfo) -> Recommendation:
    """Chọn model nhận dạng giọng nói (Whisper) và model tóm tắt (Ollama) theo cấu hình."""
    notes: list[str] = []
    gpu_ok = hw.cuda_ok and (hw.gpu_vram_gb or 0) >= 4

    if gpu_ok:
        w_model, w_dev, w_comp = "large-v3-turbo", "cuda", "float16"
    elif hw.ram_gb >= 15:
        w_model, w_dev, w_comp = "large-v3-turbo", "cpu", "int8"
        notes.append("Không có GPU NVIDIA: chuyển giọng nói chạy bằng CPU, khoảng 0.5-1x thời lượng ghi âm.")
    elif hw.ram_gb >= 7:
        w_model, w_dev, w_comp = "small", "cpu", "int8"
    else:
        w_model, w_dev, w_comp = "base", "cpu", "int8"

    # Chỉ dùng model có giấy phép cho phép dùng trong công ty (Qwen 2.5 7B / 1.5B: Apache 2.0).
    if hw.ram_gb >= 15 or (gpu_ok and (hw.gpu_vram_gb or 0) >= 8):
        tier, llm = "manh", "qwen2.5:7b"
    elif hw.ram_gb >= 7:
        tier, llm = "kha", "qwen2.5:7b"
        notes.append("RAM 8GB: model AI 7B chạy được nhưng chậm, nên đóng bớt trình duyệt khi dùng.")
    else:
        tier, llm = "yeu", "qwen2.5:1.5b"
        notes.append("RAM thấp: dịch/tóm tắt bằng AI trên máy kém chính xác; nên dùng nút 'Gửi sang Claude'.")

    # Phụ đề trực tiếp cần nhanh: GPU dùng model lớn, CPU dùng model nhỏ
    live_w = "large-v3-turbo" if gpu_ok else ("small" if hw.cpu_cores >= 4 else "base")
    if not gpu_ok:
        notes.append(f"Phụ đề trực tiếp dùng Whisper '{live_w}' cho kịp tốc độ; ký lục sau họp vẫn dùng model lớn.")

    if hw.free_disk_gb < 10:
        notes.append(f"Ổ đĩa chỉ còn {hw.free_disk_gb} GB trống, cần khoảng 6-8 GB cho các model.")
    return Recommendation(tier, w_model, w_dev, w_comp, llm, live_w, notes)


def report(hw: HardwareInfo, rec: Recommendation) -> str:
    tier_name = {"manh": "Mạnh", "kha": "Khá", "yeu": "Yếu"}[rec.tier]
    gpu = f"{hw.gpu_name} ({hw.gpu_vram_gb} GB VRAM)" if hw.gpu_name else "Không có GPU NVIDIA"
    lines = [
        f"Hệ điều hành : {hw.os_name}",
        f"CPU          : {hw.cpu_name} ({hw.cpu_cores} luồng)",
        f"RAM          : {hw.ram_gb} GB",
        f"GPU          : {gpu}{' - CUDA sẵn sàng' if hw.cuda_ok else ''}",
        f"Ổ đĩa trống  : {hw.free_disk_gb} GB",
        "",
        f"Đánh giá máy : {tier_name}",
        f"Nhận dạng giọng nói : Whisper {rec.whisper_model} ({rec.whisper_device}, {rec.whisper_compute})",
        f"Tóm tắt & dịch (Ollama) : {rec.llm_model}",
        f"Phụ đề trực tiếp    : Whisper {rec.live_whisper_model}",
    ]
    lines += [f"- {n}" for n in rec.notes]
    return "\n".join(lines)


if __name__ == "__main__":
    info = detect()
    print(report(info, recommend(info)))
