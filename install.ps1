$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

if (-not (Test-Path ".venv")) {
  python -m venv .venv
}

& ".\.venv\Scripts\python.exe" -m pip install --upgrade pip
& ".\.venv\Scripts\python.exe" -m pip install -e .

Write-Host ""
Write-Host "Instalacion completada."
Write-Host "Para abrir el dashboard:"
Write-Host "  .\.venv\Scripts\reel-evaluator-dashboard.exe"
Write-Host ""
Write-Host "Para analizar por terminal:"
Write-Host "  .\.venv\Scripts\reel-evaluator.exe .\video.mp4 --caption `"Caption del post`""
