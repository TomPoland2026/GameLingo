@echo off
chcp 65001 >nul
cd /d "%~dp0"
title GameLingo - modele offline
if not exist ".venv\Scripts\python.exe" (
 echo Najpierw uruchom Zainstaluj.bat.
 pause
 exit /b 1
)
echo Instalacja Argos Translate oraz modeli EN-PL i PL-EN.
echo Wymaga internetu podczas pobierania. Pakiety moga zajmowac duzo miejsca.
".venv\Scripts\python.exe" -m pip install "argostranslate>=1.9,<2"
if errorlevel 1 goto fail
choice /C TN /M "Dodac modele EN-ES i ES-EN?"
if errorlevel 2 goto base
".venv\Scripts\python.exe" install_models.py --es
goto done
:base
".venv\Scripts\python.exe" install_models.py
:done
if errorlevel 1 goto fail
echo Gotowe. W aplikacji wybierz Pelne offline - MAX + model (domyslne).
pause
exit /b 0
:fail
echo Blad instalacji. Sprawdz komunikat powyzej.
pause
exit /b 1
