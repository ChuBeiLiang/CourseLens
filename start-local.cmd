@echo off
REM Share the Python >=3.10 runtime check and single FastAPI entry.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0start-backend.ps1"
pause
