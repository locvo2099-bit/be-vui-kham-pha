import importlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))


def test_setup_uses_bienban_home(tmp_path, monkeypatch):
    monkeypatch.setenv("BIENBAN_HOME", str(tmp_path))
    from bienban import config
    importlib.reload(config)
    assert config.CONFIG_PATH == os.path.join(str(tmp_path), "config.json")
    assert config.Settings().meetings_dir == os.path.join(str(tmp_path), "CuocHop")
    from bienban import setup_cli
    importlib.reload(setup_cli)
    got = []
    import faster_whisper.utils as fu
    monkeypatch.setattr(fu, "download_model", lambda name, cache_dir: got.append((name, cache_dir)))
    assert setup_cli.main() == 0
    assert got and all(c == os.path.join(str(tmp_path), "models") for _, c in got)
    models = open(tmp_path / "ollama_models.txt", encoding="utf-8").read().split()
    assert models and all(m.startswith("qwen2.5") for m in models)
    assert "XONG" in open(tmp_path / "cai_dat.log", encoding="utf-8").read()
    monkeypatch.delenv("BIENBAN_HOME")
    importlib.reload(config)
