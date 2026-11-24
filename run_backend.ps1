# PowerShell script to start backend server
Set-Location -Path $PSScriptRoot

$python = Join-Path $PSScriptRoot "backend\venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    $python = "python"
}

Write-Host "===================================================" -ForegroundColor Cyan
Write-Host "Starting Retail Shelf Monitoring Backend Server..." -ForegroundColor Cyan
Write-Host "===================================================" -ForegroundColor Cyan

& $python (Join-Path $PSScriptRoot "backend\run.py") --demo
