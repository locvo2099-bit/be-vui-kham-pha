@echo off
chcp 65001 >nul
REM Tạo file BienBan.exe trên máy Windows (cần Python 3.11 hoặc 3.12)
cd /d "%~dp0"
python -m venv .venv || goto :err
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt pyinstaller || goto :err
pyinstaller --noconfirm BienBan.spec || goto :err
echo.
echo XONG! Ung dung nam o: dist\BienBan\BienBan.exe
pause
exit /b 0
:err
echo Co loi xay ra, xem thong bao phia tren.
pause
exit /b 1
