@echo off
setlocal
set ROOT=%~dp0

if not exist "%ROOT%ollama\ollama.exe" (
    echo Noch nicht eingerichtet. Bitte zuerst einmalig mit Internet ausfuehren:
    echo   powershell -ExecutionPolicy Bypass -File setup.ps1
    pause
    exit /b 1
)

set OLLAMA_MODELS=%ROOT%models

echo Starte Ollama ...
start "ollama" /min "%ROOT%ollama\ollama.exe" serve

timeout /t 3 /nobreak >nul

echo Oeffne Handschrift -^> LaTeX im Browser ...
start "" http://127.0.0.1:8765

"%ROOT%python-embed\python.exe" "%ROOT%app\server.py"
