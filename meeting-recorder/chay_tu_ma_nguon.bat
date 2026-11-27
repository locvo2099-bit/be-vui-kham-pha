@echo off
chcp 65001 >nul
REM Chạy app trực tiếp từ mã nguồn (lần đầu sẽ cài thư viện)
cd /d "%~dp0"
if not exist .venv (
  python -m venv .venv
  call .venv\Scripts\activate.bat
  pip install -r requirements.txt
) else (
  call .venv\Scripts\activate.bat
)
start "" pythonw run_app.py
