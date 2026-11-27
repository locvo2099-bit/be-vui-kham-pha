@echo off
chcp 65001 >nul
REM Xem cấu hình máy và model AI được đề xuất
cd /d "%~dp0"
if exist .venv call .venv\Scripts\activate.bat
python -m bienban.hardware
pause
