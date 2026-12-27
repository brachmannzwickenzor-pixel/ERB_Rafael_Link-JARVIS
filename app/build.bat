@echo off
cd /d "%~dp0"
py -m pip install pyinstaller -r requirements.txt || exit /b 1
py -m PyInstaller --noconfirm --onefile --windowed --collect-all customtkinter --name ERBRafaelLink app.py || exit /b 1
echo Pronto: dist\ERBRafaelLink.exe
pause
