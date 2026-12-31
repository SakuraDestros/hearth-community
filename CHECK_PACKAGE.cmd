@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
    python -I -B check_package.py
) else (
    py -3 -I -B check_package.py
)
set "code=%errorlevel%"
pause
exit /b %code%
