@echo off
cd /d "%~dp0"
py -m pip install pyinstaller -r requirements.txt || exit /b 1
py -m PyInstaller --noconfirm --onefile --windowed --icon ..\app\logo.ico --add-data "..\app\logo.png;." --add-data "..\app\logo.ico;." --collect-all keyring --collect-all customtkinter --collect-all vosk --collect-all sounddevice --name ERBRafaelLinkJarvis --paths ..\app --paths . --add-data "config.example.json;." principal.py || exit /b 1
echo Pronto: dist\ERBRafaelLinkJarvis.exe
pause
