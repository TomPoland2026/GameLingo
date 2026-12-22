@echo off
chcp 65001 >nul
cd /d "%~dp0"
title GameLingo - 0.9 TRANSLATE AI
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" gamelingo.py
  goto done
)
py -3 -c "import tkinter,sys; assert sys.version_info >= (3,10)" >nul 2>nul
if not errorlevel 1 (
  py -3 gamelingo.py
  goto done
)
python -c "import tkinter,sys; assert sys.version_info >= (3,10)" >nul 2>nul
if not errorlevel 1 (
  python gamelingo.py
  goto done
)
echo Brak Pythona z Tkinterem. Uruchom Zainstaluj.bat.
pause
exit /b 1
:done
if errorlevel 1 pause
