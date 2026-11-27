@echo off
chcp 65001 >nul
echo Cai dat BienBan + Ollama + model AI len o D. Can mang Internet, khoang 10 GB.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0CaiDat_O_D.ps1" %*
echo.
pause
