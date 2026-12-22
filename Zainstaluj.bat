@echo off
chcp 65001 >nul
cd /d "%~dp0"
title GameLingo - instalacja
echo =============================================
echo         GAMELINGO - INSTALACJA OCR
echo =============================================
echo Wymagany Python 3.11 lub 3.12 (64-bit).
echo Instalator pobierze biblioteki OCR i lektora.
echo.
if exist ".venv\Scripts\python.exe" goto install
py -3.12 -c "import sys; assert sys.maxsize > 2**32" >nul 2>nul
if not errorlevel 1 (
  py -3.12 -m venv .venv
  goto check
)
py -3.11 -c "import sys; assert sys.maxsize > 2**32" >nul 2>nul
if not errorlevel 1 (
  py -3.11 -m venv .venv
  goto check
)
python -c "import sys; assert sys.version_info[:2] in [(3,11),(3,12)] and sys.maxsize > 2**32" >nul 2>nul
if not errorlevel 1 (
  python -m venv .venv
  goto check
)
echo Nie znaleziono odpowiedniego Pythona.
echo Zainstaluj Python 3.12 x64 obok obecnej wersji:
echo     winget install -e --id Python.Python.3.12
echo Potem uruchom ponownie ten plik.
goto fail
:check
if errorlevel 1 goto fail
if not exist ".venv\Scripts\python.exe" goto fail
:install
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -c "import mss, PIL, numpy, rapidocr_onnxruntime, pyttsx3, tkinter; print('Importy OK')"
if errorlevel 1 goto fail
echo.
echo Gotowe. Uruchom GameLingo.bat.
pause
exit /b 0
:fail
echo.
echo Instalacja nie zostala zakonczona. Sprawdz komunikat powyzej.
pause
exit /b 1
