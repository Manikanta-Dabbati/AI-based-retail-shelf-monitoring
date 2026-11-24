@echo off
cd /d "%~dp0"
echo ===================================================
echo Starting Retail Shelf Monitoring Backend Server...
echo ===================================================

if exist backend\venv\Scripts\python.exe (
    set "PYTHON_EXE=backend\venv\Scripts\python.exe"
) else (
    set "PYTHON_EXE=python"
)

"%PYTHON_EXE%" backend\run.py --demo
pause
