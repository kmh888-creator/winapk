@echo off
rem Build AndVM-Windows.exe (single file)
cd /d "%~dp0"
python -m pip install -r requirements.txt
python -m PyInstaller --noconfirm --clean winapk.spec
echo.
echo Build complete: %~dp0dist\AndVM-Windows.exe
pause
