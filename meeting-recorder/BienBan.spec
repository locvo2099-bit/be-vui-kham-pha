# -*- mode: python ; coding: utf-8 -*-
# Đóng gói: pyinstaller BienBan.spec  -> dist/BienBan/BienBan.exe
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

datas = collect_data_files("faster_whisper") + collect_data_files("docx")
binaries = collect_dynamic_libs("ctranslate2") + collect_dynamic_libs("onnxruntime")

a = Analysis(
    ["run_app.py"],
    pathex=["."],
    binaries=binaries,
    datas=datas,
    hiddenimports=["pyaudiowpatch", "bienban.recorder", "bienban.exporter", "bienban.live", "bienban.tts",
                   "bienban.translator", "pyttsx3", "pyttsx3.drivers", "pyttsx3.drivers.sapi5", "comtypes"],
    excludes=["torch", "tensorflow", "matplotlib", "IPython", "pytest"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, [],
    exclude_binaries=True,
    name="BienBan",
    console=False,
    icon="assets/icon.ico" if __import__("os").path.exists("assets/icon.ico") else None,
)
coll = COLLECT(exe, a.binaries, a.datas, name="BienBan")
