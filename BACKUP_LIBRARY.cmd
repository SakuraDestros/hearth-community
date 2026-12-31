@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python -I -B hearth.py --backup
) else (
  py -3 -I -B hearth.py --backup
)
set "code=%errorlevel%"
if not "%code%"=="0" pause
exit /b %code%
