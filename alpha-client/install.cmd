@echo off
setlocal
cd /d "%~dp0" || exit /b 1
where py >nul 2>&1
if errorlevel 1 (
    python -B install_client.py
) else (
    py -3 -B install_client.py
)
set "result=%errorlevel%"
if not "%result%"=="0" echo Installation failed. Check Python 3.11+ with Tk and Node.js 22+.
if not defined CI pause
exit /b %result%
