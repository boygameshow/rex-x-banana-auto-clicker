@echo off
setlocal
cd /d "%~dp0"
py -3 -m pip install --upgrade pyinstaller
if errorlevel 1 (
    echo Could not install PyInstaller.
    pause
    exit /b 1
)
py -3 -m PyInstaller --noconfirm --clean --onefile --windowed --name "REX-X Banana Auto Clicker" main.py
if errorlevel 1 (
    echo Build failed.
    pause
    exit /b 1
)
echo.
echo EXE created in the dist folder.
pause
