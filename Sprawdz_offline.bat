@echo off
chcp 65001 >nul
cd /d "%~dp0"
title GameLingo - test offline
if not exist ".venv\Scripts\python.exe" (
  echo Najpierw uruchom Zainstaluj.bat oraz Zainstaluj_modele_offline.bat.
  pause
  exit /b 1
)
choice /C TN /M "Sprawdzic GPU CUDA? (N = CPU INT8)"
if errorlevel 2 goto cpu
".venv\Scripts\python.exe" check_offline.py --gpu
goto done
:cpu
".venv\Scripts\python.exe" check_offline.py
:done
pause
