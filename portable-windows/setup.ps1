# Handschrift -> LaTeX: einmaliges portables Setup (Windows)
#
# Laedt ein eigenstaendiges Python und Ollama (jeweils als reines ZIP, kein
# Installer) sowie das Vision-Modell in diesen Ordner herunter. Danach laeuft
# alles komplett von hier aus (z. B. von einem USB-Stick) - ohne dass irgendwas
# auf dem PC selbst installiert wird (keine Registry-Eintraege, kein
# Programme-Ordner, kein Systemdienst).
#
# Einmalig mit Internetverbindung ausfuehren:
#   powershell -ExecutionPolicy Bypass -File setup.ps1
#
# Danach reicht start.bat, auch ohne Internet.

$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
$PyDir = Join-Path $Root "python-embed"
$OllamaDir = Join-Path $Root "ollama"
$ModelsDir = Join-Path $Root "models"

Write-Host "== Handschrift -> LaTeX: portables Setup ==" -ForegroundColor Cyan

if (-not (Test-Path $PyDir)) {
    Write-Host "[1/3] Lade portables Python herunter (~11 MB) ..."
    $PyZip = Join-Path $Root "_python-embed.zip"
    Invoke-WebRequest -Uri "https://www.python.org/ftp/python/3.12.8/python-3.12.8-embed-amd64.zip" -OutFile $PyZip
    Expand-Archive -Path $PyZip -DestinationPath $PyDir -Force
    Remove-Item $PyZip
    Write-Host "      fertig."
} else {
    Write-Host "[1/3] Python bereits vorhanden, ueberspringe."
}

if (-not (Test-Path $OllamaDir)) {
    Write-Host "[2/3] Lade Ollama herunter (~1.6 GB, kann dauern) ..."
    $OllamaZip = Join-Path $Root "_ollama.zip"
    Invoke-WebRequest -Uri "https://github.com/ollama/ollama/releases/latest/download/ollama-windows-amd64.zip" -OutFile $OllamaZip
    Expand-Archive -Path $OllamaZip -DestinationPath $OllamaDir -Force
    Remove-Item $OllamaZip
    Write-Host "      fertig."
} else {
    Write-Host "[2/3] Ollama bereits vorhanden, ueberspringe."
}

New-Item -ItemType Directory -Force -Path $ModelsDir | Out-Null

Write-Host "[3/3] Lade das Vision-Modell herunter (qwen2.5vl:7b, ~6 GB) ..."
$env:OLLAMA_MODELS = $ModelsDir
$OllamaExe = Join-Path $OllamaDir "ollama.exe"
$Proc = Start-Process -FilePath $OllamaExe -ArgumentList "serve" -PassThru -WindowStyle Hidden
Start-Sleep -Seconds 3
try {
    & $OllamaExe pull qwen2.5vl:7b
} finally {
    Stop-Process -Id $Proc.Id -Force -ErrorAction SilentlyContinue
}

Write-Host ""
Write-Host "Fertig! Ab jetzt reicht start.bat - auch ohne Internetverbindung." -ForegroundColor Green
