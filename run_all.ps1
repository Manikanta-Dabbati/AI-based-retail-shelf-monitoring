# PowerShell script to launch both Backend and Frontend in separate windows
Set-Location -Path $PSScriptRoot

Write-Host "Launching Retail AI Backend..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", (Join-Path $PSScriptRoot "run_backend.ps1")

Write-Host "Launching Retail AI Frontend..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", (Join-Path $PSScriptRoot "run_frontend.ps1")

Write-Host "`nBoth services launched!" -ForegroundColor Yellow
Write-Host "- Backend API: http://127.0.0.1:8000 (Swagger docs: http://127.0.0.1:8000/docs)"
Write-Host "- Frontend UI: http://localhost:5173`n"
