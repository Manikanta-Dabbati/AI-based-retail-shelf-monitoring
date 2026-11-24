@echo off
cd /d "%~dp0"
echo ===============================================================
echo Launching AI Retail Shelf Monitoring (Backend and Frontend)...
echo ===============================================================

start "Retail AI Backend" cmd /k "run_backend.bat"
start "Retail AI Frontend" cmd /k "run_frontend.bat"

echo.
echo Both servers are launching in separate terminal windows:
echo - Backend API:  http://127.0.0.1:8000 (Docs: http://127.0.0.1:8000/docs)
echo - Frontend UI:  http://localhost:5173
echo.
