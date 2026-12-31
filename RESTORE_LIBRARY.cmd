@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  python -I -B hearth.py --restore
) else (
  py -3 -I -B hearth.py --restore
)
set "code=%errorlevel%"
if not "%code%"=="0" pause
exit /b %code%
