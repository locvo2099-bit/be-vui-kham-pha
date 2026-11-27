"""Cài đặt tự động (gọi từ CaiDat_O_D.bat): chọn model theo cấu hình máy và tải model nhận dạng giọng nói.

Chạy: BienBan.exe --setup   (hoặc python run_app.py --setup)
Ghi tiến trình vào <thư mục dữ liệu>/cai_dat.log và tên model Ollama cần tải vào ollama_models.txt.
"""
from __future__ import annotations

import os
import traceback

from . import config, hardware


def main() -> int:
    data_dir = os.path.dirname(config.CONFIG_PATH)
    os.makedirs(data_dir, exist_ok=True)
    log_path = os.path.join(data_dir, "cai_dat.log")
    with open(log_path, "w", encoding="utf-8") as log:
        def say(msg: str) -> None:
            log.write(msg + "\n")
            log.flush()

        try:
            info = hardware.detect()
            rec = hardware.recommend(info)
            say(hardware.report(info, rec))
            s = config.Settings.load()
            s.fill_defaults()
            s.save()
            with open(os.path.join(data_dir, "ollama_models.txt"), "w", encoding="utf-8") as fh:
                fh.write("\n".join(dict.fromkeys([s.llm_model, s.translate_model])) + "\n")

            from faster_whisper.utils import download_model

            os.makedirs(config.MODELS_DIR, exist_ok=True)
            for name in dict.fromkeys([s.whisper_model, s.live_whisper_model]):
                say(f"Đang tải model nhận dạng giọng nói: {name} ...")
                download_model(name, cache_dir=config.MODELS_DIR)
                say(f"OK: {name}")
            say("XONG")
            return 0
        except Exception:  # noqa: BLE001
            say("LỖI:\n" + traceback.format_exc())
            return 1
