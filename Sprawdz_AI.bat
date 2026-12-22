@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
title GameLingo - test lokalnego AI
set "PYTHONIOENCODING=utf-8"
echo 1. TranslateGemma 4B
echo 2. TranslateGemma 12B
echo 3. Qwen3 0.6B
echo 4. Qwen3 1.7B
choice /C 1234 /N /M "Model do sprawdzenia [1-4]: "
if errorlevel 4 goto qwen17
if errorlevel 3 goto qwen06
if errorlevel 2 goto gemma12
set "MODEL=translategemma:4b"
goto test
:gemma12
set "MODEL=translategemma:12b"
goto test
:qwen06
set "MODEL=qwen3:0.6b"
goto test
:qwen17
set "MODEL=qwen3:1.7b"
:test
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" check_ai.py "%MODEL%"
) else (
  py -3 check_ai.py "%MODEL%"
)
set "RC=%ERRORLEVEL%"
pause
exit /b %RC%
