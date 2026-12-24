@echo off
rem Build NEXUE-VM.exe (single file)
cd /d "%~dp0"
python -m pip install -r requirements.txt
python -m PyInstaller --noconfirm --clean winapk.spec
echo.
echo Build complete: %~dp0dist\NEXUE-VM.exe
pause
