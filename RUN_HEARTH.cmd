@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python -I -B hearth.py
) else (
  py -3 -I -B hearth.py
)
set "code=%errorlevel%"
if not "%code%"=="0" pause
exit /b %code%
