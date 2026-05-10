$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

if (-not (Test-Path ".venv")) {
  & ".\install.ps1"
}

& ".\.venv\Scripts\reel-evaluator-dashboard.exe"
