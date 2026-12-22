@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
title GameLingo - instalacja lokalnego AI
echo === GameLingo: lokalne modele tlumaczen ===
set "OLLAMA_HOST=127.0.0.1:11434"
set "OLLAMA=ollama"
where ollama >nul 2>nul
if errorlevel 1 (
    if exist "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" (
        set "OLLAMA=%LOCALAPPDATA%\Programs\Ollama\ollama.exe"
    ) else (
        echo Najpierw zainstaluj Ollama dla Windows z oficjalnej strony.
        start "" "https://ollama.com/download/windows"
        echo Po instalacji uruchom Ollama i ponownie uruchom ten skrypt.
        pause
        exit /b 1
    )
)
"%OLLAMA%" list >nul 2>nul
if errorlevel 1 (
    start "Ollama Local" /min "%OLLAMA%" serve
    timeout /t 5 /nobreak >nul
)
echo.
echo Wybierz model do pobrania - tylko wybrany model zostanie pobrany:
echo 1. TranslateGemma 4B  - polecany EN-PL, 3.3 GB
echo 2. TranslateGemma 12B - wyzsza jakosc, 8.1 GB, wolniejszy
echo 3. Qwen3 0.6B         - najszybszy, ok. 523 MB
echo 4. Qwen3 1.7B         - ok. 1.4 GB
choice /C 1234 /N /M "Model [1-4]: "
if errorlevel 4 goto qwen17
if errorlevel 3 goto qwen06
if errorlevel 2 goto gemma12
set "MODEL=translategemma:4b"
goto download
:gemma12
set "MODEL=translategemma:12b"
goto download
:qwen06
set "MODEL=qwen3:0.6b"
goto download
:qwen17
set "MODEL=qwen3:1.7b"
:download
echo Pobieram %MODEL% ...
"%OLLAMA%" pull %MODEL%
if errorlevel 1 goto failed
echo.
echo Gotowe. W GameLingo zaznacz Korekta lokalna AI i wybierz %MODEL%.
echo Do sprawdzenia dzialania uzyj Sprawdz_AI.bat.
pause
exit /b 0
:failed
echo Nie udalo sie pobrac modelu. Sprawdz Ollama i polaczenie internetowe.
pause
exit /b 1
