@echo off
rem Handschrift -> LaTeX: App auf den neuesten Stand bringen (portable Windows)
rem
rem Laedt nur die zwei App-Dateien (app\index.html, app\server.py) neu von
rem GitHub (Branch main). Python, Ollama, das Modell und dein Dokument
rem (app\dokument.json, app\autosaves\) bleiben unangetastet.
rem Braucht Internet, dauert nur ein paar Sekunden.

setlocal
set ROOT=%~dp0
set BASE=https://raw.githubusercontent.com/Sausagedev07/handwriting-to-latex/main/portable-windows/app

echo == Handschrift -^> LaTeX: Update ==
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ErrorActionPreference='Stop';" ^
  "[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12;" ^
  "$app=Join-Path '%ROOT%' 'app';" ^
  "foreach($f in 'index.html','server.py'){" ^
  "  Write-Host ('Lade ' + $f + ' ...');" ^
  "  $tmp=Join-Path $app ($f + '.neu');" ^
  "  Invoke-WebRequest -UseBasicParsing -Uri ('%BASE%/' + $f) -OutFile $tmp;" ^
  "  if((Get-Item $tmp).Length -lt 1000){ throw ($f + ' sieht unvollstaendig aus') };" ^
  "}" ^
  "foreach($f in 'index.html','server.py'){ Move-Item -Force (Join-Path $app ($f + '.neu')) (Join-Path $app $f) }"

if errorlevel 1 (
    echo.
    echo Update fehlgeschlagen - die alte Version ist unveraendert geblieben.
    del /q "%ROOT%app\*.neu" 2>nul
    pause
    exit /b 1
)

echo.
echo Fertig. Falls start.bat gerade laeuft: Fenster schliessen und neu starten,
echo danach die Seite im Browser neu laden.
echo Built by Paul
pause
