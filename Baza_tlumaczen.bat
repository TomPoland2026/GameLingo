@echo off
chcp 65001 >nul
cd /d "%~dp0"
title GameLingo - Baza tlumaczen
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" memory_manager.py
  goto done
)
py -3 -c "import tkinter,sys; assert sys.version_info >= (3,10)" >nul 2>nul
if not errorlevel 1 (
  py -3 memory_manager.py
  goto done
)
python -c "import tkinter,sys; assert sys.version_info >= (3,10)" >nul 2>nul
if not errorlevel 1 (
  python memory_manager.py
  goto done
)
echo Brak Pythona z Tkinterem. Uruchom Zainstaluj.bat.
pause
exit /b 1
:done
if errorlevel 1 pause
