@echo off
cd /d "%~dp0"
py -m pip install pyinstaller -r requirements.txt || exit /b 1
py -m PyInstaller --noconfirm --onefile --windowed --collect-all customtkinter --collect-all vosk --collect-all sounddevice --name ERBRafaelLinkJarvis --paths ..\app --paths . --add-data "config.example.json;." principal.py || exit /b 1
echo Pronto: dist\ERBRafaelLinkJarvis.exe
pause
