# PowerShell script to start frontend Vite server
Set-Location -Path (Join-Path $PSScriptRoot "frontend")

Write-Host "===================================================" -ForegroundColor Cyan
Write-Host "Starting Retail Shelf Monitoring Frontend (Vite)..." -ForegroundColor Cyan
Write-Host "===================================================" -ForegroundColor Cyan

npm run dev
