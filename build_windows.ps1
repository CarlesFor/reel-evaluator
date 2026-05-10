$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

python -m PyInstaller `
  --noconfirm `
  --clean `
  --onedir `
  --name ReelEvaluator `
  --add-data "dashboard.py;." `
  --add-data "LEEME_USUARIOS.txt;." `
  --add-data "reel_evaluator;reel_evaluator" `
  --add-data ".tools\ffmpeg;.tools\ffmpeg" `
  --add-data ".tools\tessdata;.tools\tessdata" `
  --add-data ".tools\Tesseract-OCR;.tools\Tesseract-OCR" `
  --add-data ".tools\whisper;.tools\whisper" `
  --collect-all streamlit `
  --collect-all whisper `
  --collect-all tiktoken `
  --collect-all torch `
  --collect-data cv2 `
  --hidden-import streamlit.web.cli `
  --hidden-import openai `
  --hidden-import pytesseract `
  launcher.py

$releaseDir = Join-Path $root "release"
$zipPath = Join-Path $releaseDir "ReelEvaluator-Windows.zip"
New-Item -ItemType Directory -Force -Path $releaseDir | Out-Null
if (Test-Path $zipPath) {
  Remove-Item $zipPath -Force
}
Compress-Archive -Path (Join-Path $root "dist\ReelEvaluator") -DestinationPath $zipPath -Force
Write-Host "Build creada en: $zipPath"
